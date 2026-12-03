"""Answering eval on reviewed-v2: production chat API (dense or hybrid) with a guarded Gemini.

Run from the repo root (PowerShell: $env:PYTHONPATH='backend;.'):
    python -B -m eval.answering_v2 plan --config eval/configs/answering-v2-hybrid.json --split test2
    python -B -m eval.answering_v2 run  --config ... --split test2 --approval <approval.json>
    python -B -m eval.answering_v2 compare eval/reports/<dense> eval/reports/<hybrid> --sheet x.csv

`plan` makes no model call and touches no database. `run` needs an approval file that pins the
plan hash and states the free-tier/quota confirmation of that day; every Gemini request is
reserved in a one-shot SQLite ledger (fail closed) and paced like the M1 held-out run.
Automatic scores only: status match, abstention, citation validity and gold coverage.
Answer correctness needs the human sheet written by `compare`.

The ingest/cleanup harness mirrors eval/regression.py on purpose; this is its third copy, so a
shared harness is the next refactor (K-131).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import subprocess
import threading
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from eval import regression as rg
from eval.final_budget import GuardedProvider, RequestLedger, fingerprint, request_bound
from eval.final_pacing import POLICY
from eval.validate_dataset import require

ROOT = rg.ROOT
REPORTS = ROOT / "eval/reports"
TOP_K = 5
ANSWERED = {"grounded", "partial"}

# ---------------------------------------------------------------- plan and approval


def load_config(path: Path) -> dict:
    config = rg.read_json(path)
    require(
        set(config) >= {"answering_id", "retrieval_config", "llm_model", "prompt_version", "top_k"},
        "Answering config is missing fields",
    )
    require(config["top_k"] == TOP_K, "Answering eval is frozen at top_k=5")
    config["retrieval"] = rg.read_json(ROOT / config["retrieval_config"])
    return config


def build_plan(config_path: Path, dataset: Path, split: str) -> dict:
    config = load_config(config_path)
    snapshot = rg.load_snapshot(dataset)
    questions, excluded = rg.select_questions(snapshot["questions"], snapshot["manifest"], split)
    caps = request_bound(len(questions), TOP_K)
    # Expected: one generation and top_k+2 token counts per question; caps allow one repair.
    expected_requests = len(questions) * (1 + TOP_K + 2)
    minutes = expected_requests * POLICY["window_seconds"] / POLICY["max_requests"] / 60
    return {
        "answering_id": config["answering_id"],
        "config_sha256": rg.digest_bytes(config_path.read_bytes()),
        "retrieval_config_id": config["retrieval"]["baseline_id"],
        "retrieval_mode": config["retrieval"].get("mode", "dense"),
        "dataset_manifest_sha256": snapshot["manifest_sha256"],
        "split": split,
        "question_ids": [q["id"] for q in questions],
        "excluded_questions": excluded,
        "llm_model": config["llm_model"],
        "prompt_version": config["prompt_version"],
        "caps": caps,
        "per_question_caps": {"generateContent": 2, "countTokens": TOP_K + 2},
        "expected_requests": expected_requests,
        "estimated_minutes_at_pacing": round(minutes, 1),
        "pacing": POLICY,
        "budget_usd": 0,
    }


def check_approval(approval: dict, plan: dict) -> None:
    """The approval is the user's statement for this plan and day, not a billing check."""
    require(
        approval.get("plan_sha256") == fingerprint(plan),
        "Approval does not match this plan; run `plan` again and re-approve",
    )
    require(
        approval.get("free_tier_confirmed") is True and approval.get("quota_confirmed") is True,
        "Approval must confirm free tier and quota for the run day",
    )
    require(approval.get("budget_usd") == 0, "Budget must be 0 USD")
    require(
        isinstance(approval.get("approved_by"), str) and approval["approved_by"].strip(),
        "Approval needs approved_by",
    )


# ---------------------------------------------------------------- scoring


def score_answer(question, data, groups, chunk_spans) -> dict:
    """Automatic, conservative scores; a technical failure counts as zero, not as abstention."""
    from eval.span_metrics import ranked_group_hits

    expected = question["expected_answer_status"]
    if data is None:
        return {
            "status_match": 0,
            "abstained": None,
            "correct_abstention": 0 if expected == "insufficient_evidence" else None,
            "false_abstention": None,
            "citations_valid": 0,
            "citation_recall": 0.0 if groups else None,
            "citation_hit": 0 if groups else None,
        }
    status = data.get("answer_status")
    cited = [c["chunk_id"] for c in data.get("citations", [])]
    valid = all(chunk_id in chunk_spans for chunk_id in cited)
    scores = {
        "status_match": int(status == expected),
        "abstained": int(status == "insufficient_evidence"),
        "correct_abstention": int(status == "insufficient_evidence")
        if expected == "insufficient_evidence"
        else None,
        "false_abstention": int(status == "insufficient_evidence")
        if expected != "insufficient_evidence"
        else None,
        "citations_valid": int(valid),
        "citation_recall": None,
        "citation_hit": None,
    }
    if groups:
        spans = [chunk_spans[c] for c in cited if c in chunk_spans]
        covered = set().union(*ranked_group_hits(groups, spans)) if spans else set()
        scores["citation_recall"] = len(covered) / len(groups)
        scores["citation_hit"] = int(bool(covered))
    return scores


ANSWER_METRICS = (
    "status_match",
    "correct_abstention",
    "false_abstention",
    "citations_valid",
    "citation_recall",
    "citation_hit",
)


def summarize(rows: list[dict]) -> dict:
    block = {
        "questions": len(rows),
        "answerable": sum(row["expected_answer_status"] != "insufficient_evidence" for row in rows),
        "technical_failures": sum(row["status"] != "completed" for row in rows),
    }
    for name in ANSWER_METRICS:
        values = [row["scores"][name] for row in rows if row["scores"][name] is not None]
        block[name] = statistics.mean(values) if values else None
    latencies = [row["latency_ms"] for row in rows if row["status"] == "completed"]
    block["latency_ms"] = {
        "p50": statistics.median(latencies) if latencies else None,
        "p95_nearest_rank": rg.percentile(latencies, 0.95),
    }
    return block


def aggregate(rows: list[dict]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row["slice"]].append(row)
    return {
        "overall": summarize(rows),
        "slices": {name: summarize(items) for name, items in sorted(groups.items())},
    }


def summary_markdown(manifest: dict, metrics: dict) -> str:
    fmt = rg.fmt
    lines = [
        f"# Answering v2 {manifest['run_id']}",
        "",
        f"- Split `{manifest['split']}` · mode `{manifest['retrieval_mode']}` · provider "
        f"`{manifest['provider_kind']}` · status {manifest['status']}",
        f"- Requests used: {json.dumps(manifest.get('ledger', {}).get('total', {}))} "
        f"· human review: {manifest['human_review']}",
        "",
        "| Slice | Câu | Có đáp án | Status khớp | Từ chối đúng | Từ chối sai | Citation hợp lệ "
        "| Citation recall | Citation hit | Lỗi | p50 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, block in [("**Tổng**", metrics["overall"]), *metrics["slices"].items()]:
        lines.append(
            f"| {name} | {block['questions']} | {block['answerable']} | "
            + " | ".join(fmt(block[m]) for m in ANSWER_METRICS)
            + f" | {block['technical_failures']} | {fmt(block['latency_ms']['p50'], 1)} |"
        )
    lines += [
        "",
        "Điểm tự động không chấm đúng/sai nội dung câu trả lời;"
        " xem phiếu người chấm của `compare`.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- live harness


def real_runtime(settings):
    return rg.real_runtime(settings)


def gemini_factory(settings):
    from app.services.gemini import GeminiProvider

    return GeminiProvider(settings)


def run(
    config_path: Path,
    dataset: Path,
    split: str,
    approval: dict,
    *,
    output_root: Path = REPORTS,
    runtime_factory=real_runtime,
    provider_factory=gemini_factory,
    provider_kind="native_gemini",
    pace=True,
    check_frozen=True,
    question_ids=None,
    document_ids=None,
) -> Path:
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, delete, select, update
    from sqlalchemy.engine import URL
    from sqlalchemy.orm import sessionmaker

    from app.core.config import get_settings
    from app.core.db import get_db
    from app.core.security import hash_password
    from app.main import create_app
    from app.models import (
        AnswerCitation,
        AuthToken,
        ChatMessage,
        ChatSession,
        Chunk,
        Document,
        DocumentRevision,
        ProcessingJob,
        QueryRun,
        SourceBlock,
        User,
        Workspace,
    )
    from app.services.answering import PROMPT_VERSION
    from app.services.jobs import JobQueue
    from app.services.vectors import QdrantIndex
    from app.worker import IngestionWorker
    from eval.final_pacing import native_pacing
    from eval.ingestion_smoke import MIMES
    from eval.retrieval_gold import load_active_mapping, question_groups
    from tests.database_safety import validate_test_database_url

    started_run = time.perf_counter()
    plan = build_plan(config_path, dataset, split)
    check_approval(approval, plan)
    config = load_config(config_path)
    retrieval = config["retrieval"]
    mode = retrieval.get("mode", "dense")
    snapshot = rg.load_snapshot(dataset)
    manifest = snapshot["manifest"]
    questions, excluded = rg.select_questions(snapshot["questions"], manifest, split, question_ids)
    mapping = rg.loader_mapping(manifest, snapshot["mapping"], questions)
    corpus = [
        d
        for d in manifest["documents"]
        if d["document_id"] in mapping["documents"]
        and (document_ids is None or d["document_id"] in document_ids)
    ]
    mapping["documents"] = {
        d["document_id"]: mapping["documents"][d["document_id"]] for d in corpus
    }
    if check_frozen:
        require(question_ids is None and document_ids is None, "Frozen runs score the full split")
        require(PROMPT_VERSION == config["prompt_version"], "Prompt differs from frozen config")

    settings = get_settings()
    target = validate_test_database_url(settings.test_database_url, settings.database_url)
    suffix = uuid.uuid4().hex[:8]
    run_id = (
        datetime.now(UTC).strftime(f"answering_{config['answering_id']}_%Y%m%dT%H%M%SZ_") + suffix
    )
    output = output_root / run_id
    output.mkdir(parents=True, exist_ok=False)
    storage = ROOT / "backend/.cache/regression" / suffix
    saved = (
        settings.storage_dir,
        settings.qdrant_collection,
        settings.lexical_index_enabled,
        settings.retrieval_rrf_k,
        settings.retrieval_candidate_k,
    )
    settings.storage_dir, settings.qdrant_collection = storage, "answering_" + suffix
    settings.lexical_index_enabled = mode == "hybrid"
    settings.retrieval_rrf_k = retrieval.get("rrf_k", settings.retrieval_rrf_k)
    settings.retrieval_candidate_k = retrieval["candidate_k"]
    if check_frozen:
        require(
            settings.llm_model == config["llm_model"]
            and settings.retrieval_top_k == TOP_K
            and settings.retrieval_score_threshold == retrieval["score_threshold"],
            "Runtime differs from the frozen answering config",
        )
    grant = {
        "scope_id": run_id,
        "protocol_sha256": fingerprint(plan),
        "total": request_bound(len(questions), TOP_K),
        "batches": {q["id"]: plan["per_question_caps"] for q in questions},
    }
    ledger = RequestLedger.create(output / "requests.sqlite", grant)
    rg_report = {
        "run_id": run_id,
        "dataset": str(dataset.relative_to(ROOT)) if dataset.is_relative_to(ROOT) else str(dataset),
        "dataset_manifest_sha256": snapshot["manifest_sha256"],
        "split": split,
        "config_id": config["answering_id"],
        "config_sha256": plan["config_sha256"],
        "plan_sha256": fingerprint(plan),
        "retrieval_config_id": retrieval["baseline_id"],
        "retrieval_mode": mode,
        "provider_kind": provider_kind,
        "llm_model": settings.llm_model,
        "prompt_version": PROMPT_VERSION,
        "budget_usd": 0,
        "approval": {k: approval.get(k) for k in ("approved_by", "approved_at", "note")},
        "excluded_questions": excluded,
        "follow_up_query": "question_only_no_history",
        "human_review": "pending",
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "working_tree_dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()
        ),
        "cleanup_completed": False,
        "status": "running",
    }
    write_json(output / "plan.json", plan)
    runtime = runtime_factory(settings)
    profile = runtime.profile
    if check_frozen:
        require(
            profile["index_version"] == retrieval["expected_index_version"],
            "Index profile differs from the frozen retrieval config",
        )
    engine = create_engine(
        URL.create(
            "postgresql+psycopg",
            username=target.username,
            password=target.password,
            host="127.0.0.1" if target.host == "localhost" else target.host,
            port=target.port,
            database=target.database,
        ),
        connect_args={"connect_timeout": 5},
    )
    sessions = sessionmaker(engine, expire_on_commit=False)
    vector = QdrantIndex(
        settings.qdrant_url, settings.qdrant_collection, settings.vector_timeout_seconds
    )
    rows, keys = [], []
    workspace_id, user_id = uuid.uuid4(), uuid.uuid4()
    current = {"query_id": None}
    try:
        with sessions() as db:
            busy = db.scalar(
                select(ProcessingJob.id)
                .where(
                    ProcessingJob.kind == "ingest",
                    ProcessingJob.status.in_(["queued", "running", "retry_wait"]),
                )
                .limit(1)
            )
            require(busy is None, "Run in isolation; unrelated active jobs exist")
        vector.ensure_collection(profile["embedding_hash"], profile.get("lexical"))
        worker = IngestionWorker(
            JobQueue(sessions, settings), vector, runtime.embedder, runtime.counter, profile
        )
        app = create_app()

        def db_dependency():
            with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_dependency
        app.state.search_runtime = SimpleNamespace(
            profile=profile,
            vector=vector,
            embedder=runtime.embedder,
            counter=runtime.counter,
            lock=threading.Lock(),
            close=lambda: None,
        )
        # Every provider call is reserved against the current question before transport.
        app.state.provider_factory = lambda scoped: GuardedProvider(
            lambda: provider_factory(scoped), ledger, current["query_id"], current["query_id"]
        )
        with sessions() as db:
            db.add(Workspace(id=workspace_id, name="Synthetic answering " + suffix))
            db.flush()
            db.add(
                User(
                    id=user_id,
                    workspace_id=workspace_id,
                    username="av." + user_id.hex,
                    email=user_id.hex + "@example.invalid",
                    display_name="knowledge_admin",
                    role="knowledge_admin",
                    password_hash=hash_password(rg.PASSWORD),
                )
            )
            db.commit()
        uploaded = {}
        with TestClient(app) as client:
            login = client.post(
                "/api/v1/auth/login",
                json={"username": "av." + user_id.hex, "password": rg.PASSWORD},
            )
            require(login.status_code == 200, "Synthetic login failed")
            auth = {"Authorization": "Bearer " + login.json()["data"]["access_token"]}
            began = time.perf_counter()
            for entry in corpus:
                path = dataset / entry["path"]
                result = client.post(
                    "/api/v1/documents",
                    headers=auth,
                    files={"file": (path.name, path.read_bytes(), MIMES[entry["format"]])},
                )
                require(result.status_code == 202, f"Upload failed: {entry['document_id']}")
                terminal = worker.run_once()
                require(
                    terminal and terminal["status"] == "completed",
                    f"Ingest failed: {entry['document_id']}",
                )
                uploaded[entry["document_id"]] = uuid.UUID(result.json()["data"]["document_id"])
            rg_report["ingest_seconds"] = round(time.perf_counter() - began, 3)
            with sessions() as db:
                loaded = load_active_mapping(db, workspace_id, uploaded, mapping, profile)
            mapped = {q["id"]: q for q in mapping["questions"]}
            pacing = native_pacing(output / "pacing.jsonl", POLICY, rg_report) if pace else None
            with pacing if pacing is not None else _null():
                for question in questions:
                    groups = question_groups(question, mapped[question["id"]], loaded)
                    current["query_id"] = question["id"]
                    created = client.post(
                        "/api/v1/chat/sessions", headers=auth, json={"title": question["id"]}
                    )
                    require(created.status_code == 201, "Session create failed")
                    began = time.perf_counter()
                    result = client.post(
                        "/api/v1/chat/query",
                        headers=auth,
                        json={
                            "session_id": created.json()["data"]["id"],
                            "client_request_id": str(uuid.uuid4()),
                            "question": question["question"],
                            "retrieval_mode": mode,
                        },
                    )
                    latency = round((time.perf_counter() - began) * 1000, 3)
                    body = result.json()
                    data = body.get("data") if result.status_code == 200 else None
                    if data is not None and data.get("status") != "completed":
                        data = None
                    row = {
                        "id": question["id"],
                        "slice": question["slice"],
                        "question": question["question"],
                        "expected_answer": question["expected_answer"],
                        "expected_answer_status": question["expected_answer_status"],
                        "required_groups": sorted(groups),
                        "http_status": result.status_code,
                        "latency_ms": latency,
                        "status": "completed" if data is not None else "failed",
                    }
                    if data is None:
                        row["error_code"] = (body.get("error") or {}).get("code") or (
                            body.get("data") or {}
                        ).get("error_code")
                    else:
                        row.update(
                            answer_status=data.get("answer_status"),
                            answer=data.get("answer"),
                            conflict_detected=data.get("conflict_detected"),
                            cited_chunk_ids=[c["chunk_id"] for c in data.get("citations", [])],
                            reason_code=data.get("reason_code"),
                        )
                    row["scores"] = score_answer(question, data, groups, loaded["chunk_spans"])
                    rows.append(row)
                    if data is None:
                        # Like M1: stop at the first failure (quota/provider errors must not
                        # burn more requests). Unasked questions stay listed, never scored.
                        rg_report["stopped_after"] = question["id"]
                        break
        asked = {row["id"] for row in rows}
        rg_report["not_asked"] = [q["id"] for q in questions if q["id"] not in asked]
        failures = sum(row["status"] != "completed" for row in rows)
        rg_report["status"] = "completed" if failures == 0 else "stopped_on_error"
    except Exception as exc:
        rg_report["status"], rg_report["error_type"] = "failed", type(exc).__name__
        raise
    finally:
        closer = getattr(runtime.embedder, "close", None)
        if closer:
            closer()
        try:
            vector._request("DELETE", allow_missing=True)
            with sessions() as db:
                chats = select(ChatSession.id).where(ChatSession.workspace_id == workspace_id)
                messages = select(ChatMessage.id).where(ChatMessage.session_id.in_(chats))
                db.execute(delete(AnswerCitation).where(AnswerCitation.message_id.in_(messages)))
                db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(chats)))
                db.execute(delete(QueryRun).where(QueryRun.session_id.in_(chats)))
                db.execute(delete(ChatSession).where(ChatSession.workspace_id == workspace_id))
                ids = select(Document.id).where(Document.workspace_id == workspace_id)
                revisions = select(DocumentRevision.id).where(DocumentRevision.document_id.in_(ids))
                keys = db.scalars(
                    select(DocumentRevision.storage_key).where(
                        DocumentRevision.document_id.in_(ids)
                    )
                ).all()
                db.execute(
                    update(Document)
                    .where(Document.workspace_id == workspace_id)
                    .values(status="failed", active_revision_id=None, active_generation_id=None)
                )
                db.execute(delete(ProcessingJob).where(ProcessingJob.document_id.in_(ids)))
                db.execute(delete(Chunk).where(Chunk.revision_id.in_(revisions)))
                db.execute(delete(SourceBlock).where(SourceBlock.revision_id.in_(revisions)))
                db.execute(delete(DocumentRevision).where(DocumentRevision.document_id.in_(ids)))
                db.execute(delete(Document).where(Document.workspace_id == workspace_id))
                db.execute(delete(AuthToken).where(AuthToken.user_id == user_id))
                db.execute(delete(User).where(User.workspace_id == workspace_id))
                db.execute(delete(Workspace).where(Workspace.id == workspace_id))
                db.commit()
            for key in keys:
                path = (storage / key).resolve()
                require(path.is_relative_to(storage.resolve()), "Refusing cleanup outside storage")
                path.unlink(missing_ok=True)
            if storage.exists():
                for folder in sorted(storage.rglob("*"), reverse=True):
                    if folder.is_dir():
                        folder.rmdir()
                storage.rmdir()
            rg_report["cleanup_completed"] = True
        finally:
            vector.close()
            engine.dispose()
            (
                settings.storage_dir,
                settings.qdrant_collection,
                settings.lexical_index_enabled,
                settings.retrieval_rrf_k,
                settings.retrieval_candidate_k,
            ) = saved
            rg_report["ledger"] = ledger.snapshot()
            rg_report["run_seconds"] = round(time.perf_counter() - started_run, 3)
            write_json(output / "manifest.json", rg_report)
            (output / "per_question.jsonl").write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
            if rows:
                metrics = aggregate(rows)
                write_json(output / "metrics.json", metrics)
                (output / "summary.md").write_text(
                    summary_markdown(rg_report, metrics), encoding="utf-8"
                )
    return output


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def write_json(path: Path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- compare + human sheet


def load_run(path: Path) -> dict:
    manifest = rg.read_json(path / "manifest.json")
    require(
        manifest.get("status") == "completed",
        f"Run did not finish: {path.name}",
    )
    rows = [
        json.loads(line) for line in (path / "per_question.jsonl").read_text("utf-8").splitlines()
    ]
    return {"name": path.name, "manifest": manifest, "rows": rows, "metrics": aggregate(rows)}


def compare_runs(base: dict, cand: dict) -> dict:
    for key in ("dataset_manifest_sha256", "split", "prompt_version", "llm_model"):
        require(base["manifest"][key] == cand["manifest"][key], f"Runs differ in {key}")
    a = {row["id"]: row for row in base["rows"]}
    b = {row["id"]: row for row in cand["rows"]}
    require(set(a) == set(b), "Runs scored different questions")
    differing = [
        qid
        for qid in sorted(a)
        if a[qid].get("answer_status") != b[qid].get("answer_status")
        or a[qid]["scores"]["citation_recall"] != b[qid]["scores"]["citation_recall"]
        or a[qid]["status"] != b[qid]["status"]
    ]
    return {"differing": differing, "base": a, "candidate": b}


SHEET_FIELDS = [
    "id",
    "slice",
    "question",
    "expected_answer",
    "base_status",
    "base_answer",
    "candidate_status",
    "candidate_answer",
    "base_correct",
    "candidate_correct",
    "reviewer",
    "notes",
]


def write_sheet(path: Path, result: dict) -> int:
    """Human sheet only for questions whose status or citation coverage differs."""
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, SHEET_FIELDS)
        writer.writeheader()
        for qid in result["differing"]:
            a, b = result["base"][qid], result["candidate"][qid]
            writer.writerow(
                {
                    "id": qid,
                    "slice": a["slice"],
                    "question": a["question"],
                    "expected_answer": a["expected_answer"],
                    "base_status": a.get("answer_status") or a.get("error_code"),
                    "base_answer": a.get("answer", ""),
                    "candidate_status": b.get("answer_status") or b.get("error_code"),
                    "candidate_answer": b.get("answer", ""),
                    "base_correct": "",
                    "candidate_correct": "",
                    "reviewer": "",
                    "notes": "",
                }
            )
    return len(result["differing"])


def compare_markdown(base: dict, cand: dict, result: dict) -> str:
    fmt = rg.fmt
    lines = [
        f"# So sánh answering `{base['manifest']['retrieval_mode']}` → "
        f"`{cand['manifest']['retrieval_mode']}` ({base['manifest']['split']})",
        "",
        "| Slice | Câu | " + " | ".join(f"Δ {m}" for m in ANSWER_METRICS) + " |",
        "|---|---:|" + "---:|" * len(ANSWER_METRICS),
    ]
    names = ["overall", *sorted(base["metrics"]["slices"])]
    for name in names:
        x = base["metrics"]["overall"] if name == "overall" else base["metrics"]["slices"][name]
        y = cand["metrics"]["overall"] if name == "overall" else cand["metrics"]["slices"][name]
        deltas = [None if x[m] is None or y[m] is None else y[m] - x[m] for m in ANSWER_METRICS]
        lines.append(f"| {name} | {x['questions']} | " + " | ".join(fmt(d) for d in deltas) + " |")
    lines += ["", f"Câu khác nhau (cần người chấm): {len(result['differing'])}", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "run"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--config", type=Path, required=True)
        cmd.add_argument("--dataset", type=Path, default=ROOT / "eval/snapshots/reviewed-v2")
        cmd.add_argument("--split", choices=["dev2", "test2"], required=True)
        if name == "run":
            cmd.add_argument("--approval", type=Path, required=True)
    cmp_cmd = sub.add_parser("compare")
    cmp_cmd.add_argument("base", type=Path)
    cmp_cmd.add_argument("candidate", type=Path)
    cmp_cmd.add_argument("--sheet", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        plan = build_plan(args.config.resolve(), args.dataset.resolve(), args.split)
        print(json.dumps({"plan_sha256": fingerprint(plan), **plan}, indent=2, ensure_ascii=False))
    elif args.command == "run":
        approval = rg.read_json(args.approval)
        output = run(args.config.resolve(), args.dataset.resolve(), args.split, approval)
        print(output.relative_to(ROOT))
        print((output / "summary.md").read_text(encoding="utf-8"))
    else:
        base, cand = load_run(args.base), load_run(args.candidate)
        result = compare_runs(base, cand)
        print(compare_markdown(base, cand, result))
        if args.sheet:
            print(f"Phiếu chấm: {write_sheet(args.sheet, result)} câu → {args.sheet}")


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    main()
