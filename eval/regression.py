"""Retrieval regression on a reviewed-v2 snapshot: ingest -> production search API, zero LLM calls.

Config `mode` selects dense (default) or hybrid (02-T4: keyword index enabled on the throwaway
collection, RRF constant and candidate depth from the config).

Run from the repo root (PowerShell: $env:PYTHONPATH='backend;.'):
    python -B -m eval.regression --dataset eval/snapshots/reviewed-v2 --split dev2 \
        --config eval/configs/dense-e5-v2.json

Ingests into the *_test database and a throwaway Qdrant collection, then removes them.
The harness mirrors run_retrieval_eval.py (frozen for reviewed-v1) instead of refactoring it.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from eval import harness
from eval.metrics import retrieval_scores
from eval.validate_dataset import require

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "eval/reports"
PASSWORD = harness.PASSWORD


def digest_bytes(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- dataset selection


def load_snapshot(dataset: Path) -> dict:
    manifest = read_json(dataset / "corpus_manifest.json")
    require(manifest.get("dataset_version") == "reviewed-v2", "Regression needs reviewed-v2")
    for name, expected in manifest["artifact_sha256"].items():
        data = (dataset / name).read_bytes()
        require(digest_bytes(data) == expected, f"Snapshot changed: {name}")
    questions = [
        json.loads(line)
        for line in (dataset / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    return {
        "manifest": manifest,
        "manifest_sha256": digest_bytes((dataset / "corpus_manifest.json").read_bytes()),
        "mapping": read_json(dataset / "mapping.json"),
        "questions": questions,
    }


def select_questions(questions, manifest, split, question_ids=None):
    """Return (scored, excluded); excluded questions stay visible in the report, not dropped."""
    excluded_ids = {
        qid: reason
        for item in manifest.get("excluded_from_primary_score", {}).values()
        for qid in item["question_ids"]
        for reason in [item["reason"]]
    }
    in_split = [q for q in questions if q["split"] == split]
    require(bool(in_split), f"No questions in split {split}")
    if question_ids is not None:
        known = {q["id"] for q in in_split}
        require(set(question_ids) <= known, "Requested question outside split")
        in_split = [q for q in in_split if q["id"] in set(question_ids)]
    scored = [q for q in in_split if q["id"] not in excluded_ids]
    excluded = [
        {"id": q["id"], "reason": excluded_ids[q["id"]]}
        for q in in_split
        if q["id"] in excluded_ids
    ]
    return scored, excluded


def loader_mapping(manifest, mapping, questions):
    """Shape the v2 packet mapping like the v1 canonical mapping that retrieval_gold reads."""
    sha = {d["document_id"]: d["sha256"] for d in manifest["documents"]}
    documents = {
        ref: {"sha256": sha[ref], "blocks": doc["blocks"], "chunks": doc["chunks"]}
        for ref, doc in mapping["documents"].items()
        if doc["status"] == "parsed"
    }
    by_id = {item["id"]: item for item in mapping["questions"]}
    shaped = []
    for question in questions:
        mapped = by_id.get(question["id"])
        require(mapped is not None, "Question missing from mapping")
        require(len(mapped["evidence"]) == len(question["gold_evidence"]), "Question mapping drift")
        evidence = []
        for gold, item in zip(question["gold_evidence"], mapped["evidence"], strict=True):
            require(gold["evidence_id"] == item["evidence_id"], "Evidence identity drift")
            require(item["status"] == "mapped", "Scored evidence must be mapped to parser spans")
            evidence.append(
                {
                    "evidence_id": gold["evidence_id"],
                    "evidence_group_id": gold["evidence_group_id"],
                    "document_id": gold["document_id"],
                    "quote": gold["quote"],
                    "parser_spans": item["parser_spans"],
                }
            )
        shaped.append({"id": question["id"], "evidence": evidence})
    return {
        "parser_version": mapping["parser_version"],
        "documents": documents,
        "questions": shaped,
    }


# ---------------------------------------------------------------- metrics


def ndcg_at_k(required: set, ranked_hits: list[set], k: int) -> float | None:
    """Binary relevance per evidence group; a group gains once, at the rank it is first covered."""
    if not required:
        return None
    dcg = sum(
        len(required & hits) / math.log2(rank + 1) for rank, hits in enumerate(ranked_hits[:k], 1)
    )
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(len(required), k) + 1))
    return dcg / ideal


def question_scores(row: dict) -> dict:
    required = set(row["required_groups"])
    ranked = [set(groups) for groups in row.get("ranked_group_hits", [])]
    if row["status"] != "completed":
        ranked = []  # strict: a technical failure scores zero, it is not dropped
    at1, at5 = retrieval_scores(required, ranked, 1), retrieval_scores(required, ranked, 5)
    return {
        "recall@1": at1["recall"],
        "recall@5": at5["recall"],
        "mrr@5": at5["mrr"],
        "ndcg@5": ndcg_at_k(required, ranked, 5),
        "hit@5": at5["hit"],
    }


METRICS = ("recall@1", "recall@5", "mrr@5", "ndcg@5", "hit@5")


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[math.ceil(fraction * len(ordered)) - 1] if ordered else None


def summarize(rows: list[dict]) -> dict:
    answerable = [row for row in rows if row["required_groups"]]
    unanswerable = [row for row in rows if not row["required_groups"]]
    block = {
        "questions": len(rows),
        "answerable": len(answerable),
        "unanswerable": len(unanswerable),
        "technical_failures": sum(row["status"] != "completed" for row in rows),
        "unanswerable_with_hits": sum(
            row["status"] == "completed" and row.get("hit_count", 0) > 0 for row in unanswerable
        ),
    }
    for name in METRICS:
        values = [row["scores"][name] for row in answerable]
        block[name] = statistics.mean(values) if values else None
    latencies = [row["latency_ms"] for row in rows if row["status"] == "completed"]
    block["latency_ms"] = {
        "p50": statistics.median(latencies) if latencies else None,
        "p95_nearest_rank": percentile(latencies, 0.95),
    }
    return block


def aggregate_by_slice(rows: list[dict]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row["slice"]].append(row)
    return {
        "overall": summarize(rows),
        "slices": {name: summarize(items) for name, items in sorted(groups.items())},
    }


def fmt(value, digits=3):
    if value is None:
        return "—"
    return f"{value:.{digits}f}" if isinstance(value, float) else str(value)


def summary_markdown(report: dict, metrics: dict) -> str:
    lines = [
        f"# Regression {report['run_id']}",
        "",
        f"- Dataset `{report['dataset']}` · split `{report['split']}` · config "
        f"`{report['config_id']}` · embedder `{report['embedder']}`",
        f"- LLM calls: {report['llm_calls']} · status: {report['status']}",
        f"- Excluded from score: {len(report['excluded_questions'])} "
        f"({', '.join(sorted({e['reason'] for e in report['excluded_questions']})) or 'none'})",
        f"- Ingest {fmt(report.get('ingest_seconds'), 1)} s · "
        f"total {fmt(report.get('run_seconds'), 1)} s",
        "",
        "| Slice | Câu | Có đáp án | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    rows = [("**Tổng**", metrics["overall"])] + list(metrics["slices"].items())
    for name, block in rows:
        lines.append(
            f"| {name} | {block['questions']} | {block['answerable']} | "
            + " | ".join(fmt(block[m]) for m in METRICS)
            + f" | {fmt(block['latency_ms']['p50'], 1)}"
            + f" | {fmt(block['latency_ms']['p95_nearest_rank'], 1)} |"
        )
    overall = metrics["overall"]
    lines += [
        "",
        f"Câu không trả lời được có kết quả trả về: {overall['unanswerable_with_hits']}/"
        f"{overall['unanswerable']} (chưa có ngưỡng score, nên mọi truy vấn đều có hit).",
        "Follow-up chỉ gửi câu hỏi cuối, không kèm lịch sử (search API chưa nhận history).",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- live harness


def real_runtime(settings):
    from app.services.chunking import E5TokenCounter
    from app.services.embeddings import LocalEmbedder, frozen_profile

    profile = frozen_profile(settings)
    return SimpleNamespace(
        kind="real-e5",
        profile=profile,
        embedder=LocalEmbedder(profile, settings),
        counter=E5TokenCounter(settings.hf_home / "hub"),
    )


def run(
    dataset: Path,
    split: str,
    config_path: Path,
    *,
    output_root: Path = REPORTS,
    runtime_factory=real_runtime,
    question_ids=None,
    document_ids=None,
    check_frozen=True,
) -> Path:
    from app.core.config import get_settings
    from eval.retrieval_gold import load_active_mapping, question_groups
    from eval.span_metrics import ranked_group_hits
    from tests.database_safety import validate_test_database_url

    started_run = time.perf_counter()
    config = read_json(config_path)
    snapshot = load_snapshot(dataset)
    manifest = snapshot["manifest"]
    questions, excluded = select_questions(snapshot["questions"], manifest, split, question_ids)
    mapping = loader_mapping(manifest, snapshot["mapping"], questions)
    corpus = harness.select_corpus(manifest, mapping, document_ids)
    for question in mapping["questions"]:
        require(
            {e["document_id"] for e in question["evidence"]} <= set(mapping["documents"]),
            "Scored question needs a document outside this run",
        )
    skipped_documents = [
        {"document_id": ref, "reason": doc["status"]}
        for ref, doc in snapshot["mapping"]["documents"].items()
        if doc["status"] != "parsed"
    ]

    settings = get_settings()
    validate_test_database_url(settings.test_database_url, settings.database_url)
    run_id = (
        datetime.now(UTC).strftime(f"regression_{config['baseline_id']}_%Y%m%dT%H%M%SZ_")
        + uuid.uuid4().hex[:8]
    )
    output = output_root / run_id
    output.mkdir(parents=True, exist_ok=False)
    mode = config.get("mode", "dense")
    require(mode in {"dense", "hybrid"}, "Unknown retrieval mode in config")
    overrides = {
        "storage_dir": harness.SCRATCH / run_id[-8:],
        "qdrant_collection": "regression_" + run_id[-8:],
        "llm_api_key": None,  # retrieval only: no model call is possible
        "llm_base_url": None,
        # The throwaway collection is built for exactly this config; nothing else reads it.
        "lexical_index_enabled": mode == "hybrid",
        "retrieval_rrf_k": config.get("rrf_k", settings.retrieval_rrf_k),
        "retrieval_candidate_k": config["candidate_k"],
    }
    with harness.overridden_settings(settings, **overrides):
        runtime = runtime_factory(settings)
        profile = runtime.profile
        if check_frozen:
            require(
                profile["index_version"] == config["expected_index_version"]
                and settings.retrieval_candidate_k == config["candidate_k"]
                and settings.retrieval_top_k == config["production_top_k"]
                and settings.retrieval_score_threshold == config["score_threshold"],
                "Runtime differs from the frozen config; version the config first",
            )
        report = {
            "run_id": run_id,
            "dataset": harness.dataset_label(dataset),
            "dataset_manifest_sha256": snapshot["manifest_sha256"],
            "split": split,
            "config_id": config["baseline_id"],
            "config_sha256": digest_bytes(config_path.read_bytes()),
            "embedder": runtime.kind,
            "retrieval_mode": mode,
            "rrf_k": settings.retrieval_rrf_k if mode == "hybrid" else None,
            "candidate_k": settings.retrieval_candidate_k,
            "profile_index_version": profile["index_version"],
            "llm_calls": 0,
            "api_model_spend_usd": 0,
            "follow_up_query": "question_only_no_history",
            "excluded_questions": excluded,
            "skipped_documents": skipped_documents,
            **harness.git_state(),
            "cleanup_completed": False,
            "status": "running",
        }
        (output / "config.json").write_bytes(config_path.read_bytes())
        rows, ingestion, metrics = [], [], None
        try:
            workspace = harness.SyntheticWorkspace(
                settings,
                runtime,
                report,
                name="Synthetic regression " + run_id[-8:],
                username_prefix="rg.",
                roles=("knowledge_admin", "member"),
            )
            with workspace as ws, ws.client() as client:
                admin_auth = ws.login(client, "knowledge_admin")
                member_auth = ws.login(client, "member")
                uploaded, ingestion, report["ingest_seconds"] = ws.ingest(
                    client, admin_auth, dataset, corpus
                )
                with ws.sessions() as db:
                    loaded = load_active_mapping(db, ws.workspace_id, uploaded, mapping, profile)
                mapped = {q["id"]: q for q in mapping["questions"]}
                for question in questions:
                    groups = question_groups(question, mapped[question["id"]], loaded)
                    began = time.perf_counter()
                    result = client.post(
                        "/api/v1/search",
                        headers=member_auth,
                        json={
                            "query": question["question"],
                            "top_k": config["evaluation_top_k"],
                            "mode": mode,
                        },
                    )
                    row = {
                        "id": question["id"],
                        "slice": question["slice"],
                        "question_type": question["question_type"],
                        "query": question["question"],
                        "required_groups": sorted(groups),
                        "http_status": result.status_code,
                        "latency_ms": round((time.perf_counter() - began) * 1000, 3),
                    }
                    if result.status_code != 200:
                        row.update(status="failed", error_code=result.json()["error"]["code"])
                    else:
                        hits = result.json()["data"]["hits"]
                        for hit in hits:
                            require(
                                loaded["chunk_text"].get(hit["chunk_id"]) == hit["excerpt"],
                                "Search text differs from canonical active source",
                            )
                        ranks = ranked_group_hits(
                            groups, [loaded["chunk_spans"][hit["chunk_id"]] for hit in hits]
                        )
                        row.update(
                            status="completed",
                            hit_count=len(hits),
                            hits=[
                                {"rank": i, "chunk_id": h["chunk_id"], "score": h.get("score")}
                                for i, h in enumerate(hits, 1)
                            ],
                            ranked_group_hits=[sorted(found) for found in ranks],
                        )
                    row["scores"] = question_scores(row)
                    rows.append(row)
            metrics = aggregate_by_slice(rows)
            report["status"] = (
                "completed"
                if metrics["overall"]["technical_failures"] == 0
                else "completed_with_errors"
            )
        except Exception as exc:
            report["status"], report["error_type"] = "failed", type(exc).__name__
            metrics = aggregate_by_slice(rows) if rows else None
            raise
        finally:
            report["run_seconds"] = round(time.perf_counter() - started_run, 3)
            write = lambda name, value: (output / name).write_text(  # noqa: E731
                json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            write("manifest.json", report)
            write("ingestion.json", ingestion)
            if metrics is not None:
                write("metrics.json", metrics)
                (output / "summary.md").write_text(
                    summary_markdown(report, metrics), encoding="utf-8"
                )
            (output / "per_question.jsonl").write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=ROOT / "eval/snapshots/reviewed-v2")
    parser.add_argument("--split", default="dev2")
    parser.add_argument("--config", type=Path, default=ROOT / "eval/configs/dense-e5-v2.json")
    parser.add_argument(
        "--confirm-test2",
        action="store_true",
        help="test2 is held out: run once per frozen config, only after a user-approved batch",
    )
    args = parser.parse_args()
    require(
        args.split == "dev2" or (args.split == "test2" and args.confirm_test2),
        "test2 needs --confirm-test2 (one run per frozen config, user-approved batch)",
    )
    if args.split == "test2":
        config_id = read_json(args.config)["baseline_id"]
        earlier = [
            path.name
            for path in REPORTS.glob(f"regression_{config_id}_*")
            if (path / "manifest.json").exists()
            and read_json(path / "manifest.json").get("split") == "test2"
        ]
        require(not earlier, f"test2 already ran for this config: {earlier}")
    output = run(args.dataset.resolve(), args.split, args.config.resolve())
    metrics = read_json(output / "metrics.json")
    print(
        json.dumps(
            {"report": str(output.relative_to(ROOT)), "overall": metrics["overall"]}, indent=2
        )
    )


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    main()
