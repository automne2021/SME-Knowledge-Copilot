"""02-T1 spike: PostgreSQL full-text (A) vs Qdrant sparse BM25 (B), alone and fused with dense.

Measurement only; nothing here is wired into the production search path.
Run from the repo root (PowerShell: $env:PYTHONPATH='backend;.'):
    python -B -m eval.lexical_spike --dataset eval/snapshots/reviewed-v2 --split dev2

The ingest/cleanup harness mirrors eval/regression.py on purpose (same pipeline, same
throwaway workspace + Qdrant collection in the *_test database); a shared harness is a
refactor for 02-T2/T3 once one option is chosen.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import threading
import time
import unicodedata
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from eval import compare as cmp
from eval import regression as rg
from eval.validate_dataset import require

RRF_K = 60
CANDIDATES = 20  # per source, same as production retrieval_candidate_k
BM25_K1, BM25_B = 1.2, 0.75
CONFIGS = ("dense", "lexical_a", "lexical_b", "hybrid_a", "hybrid_b")

# ---------------------------------------------------------------- tokenization (no dependencies)

_WORD = re.compile(r"[^\W_]+")


def strip_accents(text: str) -> str:
    """Vietnamese tone/diacritic removal; đ is a separate letter, not a combining mark."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize(
        "NFC", "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    )


def syllables(text: str) -> list[str]:
    """Lowercased NFC syllables; punctuation splits, so BM-KHO-07 -> bm, kho, 07."""
    return _WORD.findall(unicodedata.normalize("NFC", text).lower())


def surface_terms(tokens: list[str]) -> list[tuple[str, int]]:
    """Syllables plus adjacent-syllable bigrams (a cheap proxy for Vietnamese compounds)."""
    terms = [(token, i) for i, token in enumerate(tokens, 1)]
    terms += [(f"{a}_{b}", i) for i, (a, b) in enumerate(zip(tokens, tokens[1:], strict=False), 1)]
    return terms


def document_terms(text: str) -> list[tuple[str, int]]:
    """Index both the accented surface form and the accent-stripped form at the same position."""
    tokens = syllables(text)
    stripped = [strip_accents(token) for token in tokens]
    terms = surface_terms(tokens)
    if stripped != tokens:
        seen = set(terms)
        terms += [term for term in surface_terms(stripped) if term not in seen]
    return terms


def query_terms(text: str) -> list[str]:
    """A query keeps its own form: an unaccented query hits the stripped index entries,
    an accented one hits exact forms only (so 'bán' does not also match 'bạn')."""
    return sorted({term for term, _ in surface_terms(syllables(text))})


def tsvector_literal(terms: list[tuple[str, int]]) -> str:
    positions: dict[str, list[int]] = {}
    for term, position in terms:
        positions.setdefault(term, []).append(min(position, 16383))
    return " ".join(
        f"'{term}':{','.join(map(str, sorted(set(found))))}"
        for term, found in sorted(positions.items())
    )


def tsquery_literal(terms: list[str]) -> str | None:
    return " | ".join(f"'{term}'" for term in terms) or None


def bm25_weights(counts: Counter, length: int, average: float) -> dict[str, float]:
    """Document-side BM25 term weight; Qdrant's `modifier: idf` multiplies in the IDF."""
    norm = BM25_K1 * (1 - BM25_B + BM25_B * length / average)
    return {term: tf * (BM25_K1 + 1) / (tf + norm) for term, tf in counts.items()}


def rrf(rankings: list[list[str]], k: int = RRF_K) -> list[str]:
    """Reciprocal Rank Fusion; ranks only, raw scores never mix. Ties break on id."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))


# ---------------------------------------------------------------- the two lexical layers


def valid_chunks_sql(table_alias: str = "c") -> str:
    """Same eligibility rules as production revalidation: ready doc, active revision/generation."""
    a = table_alias
    return f"""
        join document_revisions r on r.id = {a}.revision_id
        join documents d on d.id = r.document_id
        where d.workspace_id = :workspace and d.status = 'ready' and r.status = 'ready'
          and d.active_revision_id = {a}.revision_id
          and d.active_generation_id = {a}.generation_id
    """


class PostgresLexical:
    """Option A: a side table chunk_id -> tsvector (+GIN), ranked by ts_rank_cd, filtered in SQL."""

    def __init__(self, engine, table: str):
        require(re.fullmatch(r"spike_lexical_[0-9a-f]{8}", table) is not None, "Bad table name")
        self.engine, self.table = engine, table

    def build(self, chunks: list[dict]) -> dict:
        from sqlalchemy import text

        started = time.perf_counter()
        rows = [
            {"chunk_id": c["id"], "tsv": tsvector_literal(document_terms(c["text"]))}
            for c in chunks
        ]
        with self.engine.begin() as db:
            db.execute(
                text(
                    f"create table {self.table} (chunk_id uuid primary key, tsv tsvector not null)"
                )
            )
            db.execute(
                text(f"insert into {self.table} values (:chunk_id, cast(:tsv as tsvector))"), rows
            )
            db.execute(text(f"create index {self.table}_gin on {self.table} using gin (tsv)"))
            db.execute(text(f"analyze {self.table}"))
            size = db.scalar(text(f"select pg_total_relation_size('{self.table}')"))
            lexemes = db.scalar(text(f"select sum(length(tsv)) from {self.table}"))
        return {
            "build_seconds": round(time.perf_counter() - started, 3),
            "index_bytes": size,
            "postings": lexemes,
        }

    def search(self, workspace_id, query: str, limit: int = CANDIDATES) -> list[str]:
        from sqlalchemy import text

        tsquery = tsquery_literal(query_terms(query))
        if tsquery is None:
            return []
        statement = text(
            f"""
            select c.id::text from {self.table} t join chunks c on c.id = t.chunk_id
            {valid_chunks_sql()}
              and t.tsv @@ cast(:q as tsquery)
            order by ts_rank_cd(t.tsv, cast(:q as tsquery)) desc, c.id
            limit :limit
            """
        )
        with self.engine.connect() as db:
            return list(
                db.scalars(statement, {"q": tsquery, "workspace": workspace_id, "limit": limit})
            )

    def drop(self):
        from sqlalchemy import text

        with self.engine.begin() as db:
            db.execute(text(f"drop table if exists {self.table}"))


class QdrantSparse:
    """Option B: named sparse vector with modifier idf; doc values are BM25 tf parts, then
    candidate IDs are revalidated in SQL exactly like dense candidates."""

    def __init__(self, url: str, collection: str, engine):
        import httpx

        require(re.fullmatch(r"spike_sparse_[0-9a-f]{8}", collection) is not None, "Bad name")
        self.engine, self.collection = engine, collection
        self.client = httpx.Client(base_url=url.rstrip("/"), timeout=30, trust_env=False)
        self.vocabulary: dict[str, int] = {}

    def _call(self, method, suffix="", **kwargs):
        response = self.client.request(method, f"/collections/{self.collection}{suffix}", **kwargs)
        response.raise_for_status()
        return response.json()["result"]

    def build(self, chunks: list[dict]) -> dict:
        started = time.perf_counter()
        counted = [Counter(term for term, _ in document_terms(c["text"])) for c in chunks]
        lengths = [len(syllables(c["text"])) or 1 for c in chunks]
        average = sum(lengths) / len(lengths)
        for counts in counted:
            for term in sorted(counts):
                self.vocabulary.setdefault(term, len(self.vocabulary))
        self._call("PUT", json={"sparse_vectors": {"text": {"modifier": "idf"}}})
        points = []
        for chunk, counts, length in zip(chunks, counted, lengths, strict=True):
            weights = bm25_weights(counts, length, average)
            indices = sorted(self.vocabulary[term] for term in weights)
            by_index = {self.vocabulary[term]: value for term, value in weights.items()}
            points.append(
                {
                    "id": chunk["id"],
                    "vector": {
                        "text": {"indices": indices, "values": [by_index[i] for i in indices]}
                    },
                    "payload": {
                        "workspace_id": chunk["workspace_id"],
                        "generation_id": chunk["generation_id"],
                    },
                }
            )
        for start in range(0, len(points), 128):
            self._call("PUT", "/points?wait=true", json={"points": points[start : start + 128]})
        return {
            "build_seconds": round(time.perf_counter() - started, 3),
            "vocabulary": len(self.vocabulary),
            "postings": sum(len(p["vector"]["text"]["indices"]) for p in points),
            "points": len(points),
        }

    def search(self, workspace_id, generations: list[str], query: str, limit: int = CANDIDATES):
        from sqlalchemy import text

        indices = sorted(
            {self.vocabulary[term] for term in query_terms(query) if term in self.vocabulary}
        )
        if not indices:
            return []
        found = self._call(
            "POST",
            "/points/query",
            json={
                "query": {"indices": indices, "values": [1.0] * len(indices)},
                "using": "text",
                "limit": limit,
                "filter": {
                    "must": [
                        {"key": "workspace_id", "match": {"value": str(workspace_id)}},
                        {"key": "generation_id", "match": {"any": generations}},
                    ]
                },
            },
        )["points"]
        ranked = [str(point["id"]) for point in found]
        if not ranked:
            return []
        statement = text(
            f"select c.id::text from chunks c {valid_chunks_sql()}"
            " and c.id = any(cast(:ids as uuid[]))"
        )
        with self.engine.connect() as db:
            valid = set(db.scalars(statement, {"workspace": workspace_id, "ids": ranked}))
        return [chunk_id for chunk_id in ranked if chunk_id in valid]

    def drop(self):
        try:
            response = self.client.delete(f"/collections/{self.collection}")
            require(response.status_code in {200, 404}, "Sparse collection cleanup failed")
        finally:
            self.client.close()


# ---------------------------------------------------------------- report helpers


def score_row(question, groups, ranked_ids, chunk_spans, latency_ms, top_k):
    from eval.span_metrics import ranked_group_hits

    ranked_ids = ranked_ids[:top_k]
    ranks = ranked_group_hits(groups, [chunk_spans[chunk_id] for chunk_id in ranked_ids])
    row = {
        "id": question["id"],
        "slice": question["slice"],
        "question_type": question["question_type"],
        "query": question["question"],
        "required_groups": sorted(groups),
        "status": "completed",
        "latency_ms": round(latency_ms, 3),
        "hit_count": len(ranked_ids),
        "hits": [{"rank": i, "chunk_id": c} for i, c in enumerate(ranked_ids, 1)],
        "ranked_group_hits": [sorted(found) for found in ranks],
    }
    row["scores"] = rg.question_scores(row)
    return row


def write_config_report(folder: Path, base_manifest: dict, name: str, rows: list[dict]) -> dict:
    folder.mkdir(parents=True)
    metrics = rg.aggregate_by_slice(rows)
    manifest = {**base_manifest, "run_id": f"{base_manifest['run_id']}/{name}", "config_id": name}
    write_json(folder / "manifest.json", manifest)
    write_json(folder / "metrics.json", metrics)
    (folder / "per_question.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    (folder / "summary.md").write_text(rg.summary_markdown(manifest, metrics), encoding="utf-8")
    return {"name": name, "manifest": manifest, "metrics": metrics, "rows": rows}


def write_json(path: Path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def comparison_markdown(reports: dict, builds: dict) -> str:
    fmt = rg.fmt
    slices = sorted(reports["dense"]["metrics"]["slices"])
    lines = [
        "# 02-T1 lexical spike — so sánh cấu hình",
        "",
        "## Recall@5 theo slice (mẫu số = số câu có đáp án)",
        "",
        "| Slice | n | " + " | ".join(CONFIGS) + " |",
        "|---|---:|" + "---:|" * len(CONFIGS),
    ]
    for name in ["overall", *slices]:
        pick = (
            (lambda r: r["metrics"]["overall"])
            if name == "overall"
            else (lambda r, n=name: r["metrics"]["slices"][n])
        )
        n = pick(reports["dense"])["answerable"]
        if not n:
            continue
        lines.append(
            f"| {name} | {n} | "
            + " | ".join(fmt(pick(reports[c])["recall@5"]) for c in CONFIGS)
            + " |"
        )
    lines += [
        "",
        "## Tổng (overall)",
        "",
        "| Config | R@1 | R@5 | MRR@5 | nDCG@5 | Hit@5 | p50 ms | p95 ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for config in CONFIGS:
        block = reports[config]["metrics"]["overall"]
        lines.append(
            f"| {config} | "
            + " | ".join(fmt(block[m]) for m in rg.METRICS)
            + f" | {fmt(block['latency_ms']['p50'], 1)}"
            + f" | {fmt(block['latency_ms']['p95_nearest_rank'], 1)} |"
        )
    lines += ["", "## Câu thay đổi so với dense (theo Recall@5, hòa thì MRR@5)", ""]
    for config in CONFIGS[1:]:
        result = cmp.compare(reports["dense"], reports[config])
        better = ", ".join(f"{e['id']} ({e['slice']})" for e in result["improved"]) or "—"
        worse = ", ".join(f"{e['id']} ({e['slice']})" for e in result["regressed"]) or "—"
        lines.append(
            f"- **{config}**: tốt lên {len(result['improved'])}: {better}; "
            f"kém đi {len(result['regressed'])}: {worse}"
        )
    lines += ["", "## Chỉ mục", "", "```json", json.dumps(builds, indent=2), "```", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- live harness


def run(
    dataset: Path,
    split: str,
    config_path: Path,
    *,
    output_root: Path = rg.REPORTS,
    runtime_factory=rg.real_runtime,
    question_ids=None,
    document_ids=None,
    check_frozen=True,
) -> Path:
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, delete, select, text, update
    from sqlalchemy.engine import URL
    from sqlalchemy.orm import sessionmaker

    from app.core.config import get_settings
    from app.core.db import get_db
    from app.core.security import hash_password
    from app.main import create_app
    from app.models import (
        AuthToken,
        Chunk,
        Document,
        DocumentRevision,
        ProcessingJob,
        SourceBlock,
        User,
        Workspace,
    )
    from app.services import retrieval
    from app.services.jobs import JobQueue
    from app.services.vectors import QdrantIndex
    from app.worker import IngestionWorker
    from eval.ingestion_smoke import MIMES
    from eval.retrieval_gold import load_active_mapping, question_groups
    from tests.database_safety import validate_test_database_url

    started_run = time.perf_counter()
    config = rg.read_json(config_path)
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

    settings = get_settings()
    target = validate_test_database_url(settings.test_database_url, settings.database_url)
    suffix = uuid.uuid4().hex[:8]
    run_id = datetime.now(UTC).strftime("lexical_spike_%Y%m%dT%H%M%SZ_") + suffix
    output = output_root / run_id
    output.mkdir(parents=True, exist_ok=False)
    storage = rg.ROOT / "backend/.cache/regression" / suffix
    saved = (
        settings.storage_dir,
        settings.qdrant_collection,
        settings.llm_api_key,
        settings.llm_base_url,
    )
    settings.storage_dir, settings.qdrant_collection = storage, "regression_" + suffix
    settings.llm_api_key = settings.llm_base_url = None
    runtime = runtime_factory(settings)
    profile = runtime.profile
    if check_frozen:
        require(
            profile["index_version"] == config["expected_index_version"]
            and settings.retrieval_candidate_k == config["candidate_k"] == CANDIDATES,
            "Runtime differs from the frozen config; version the config first",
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
    lexical_a = PostgresLexical(engine, "spike_lexical_" + suffix)
    lexical_b = QdrantSparse(settings.qdrant_url, "spike_sparse_" + suffix, engine)
    report = {
        "run_id": run_id,
        "dataset": str(dataset.relative_to(rg.ROOT))
        if dataset.is_relative_to(rg.ROOT)
        else str(dataset),
        "dataset_manifest_sha256": snapshot["manifest_sha256"],
        "split": split,
        "config_id": "lexical_spike",
        "dense_config_id": config["baseline_id"],
        "config_sha256": rg.digest_bytes(config_path.read_bytes()),
        "embedder": runtime.kind,
        "profile_index_version": profile["index_version"],
        "llm_calls": 0,
        "api_model_spend_usd": 0,
        "follow_up_query": "question_only_no_history",
        "excluded_questions": excluded,
        "spike": {
            "tokenizer": "nfc-lower syllables + adjacent bigrams; doc indexes accented and "
            "accent-stripped forms; query keeps its own form",
            "option_a": "postgres side table tsvector + GIN, ts_rank_cd(normalization 0), OR query",
            "option_b": f"qdrant sparse modifier=idf, doc BM25 tf k1={BM25_K1} b={BM25_B}, "
            "query weights 1, SQL revalidation",
            "fusion": f"RRF k={RRF_K}, top-{CANDIDATES} per source",
            "scored_top_k": config["evaluation_top_k"],
            "latency_note": "hybrid latency = dense + lexical + fusion measured sequentially; "
            "dense is the in-process retrieval service (no HTTP)",
        },
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=rg.ROOT, text=True
        ).strip(),
        "working_tree_dirty": bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=rg.ROOT, text=True
            ).strip()
        ),
        "cleanup_completed": False,
        "status": "running",
    }
    rows = {name: [] for name in CONFIGS}
    builds: dict = {}
    workspace_id, admin_id = uuid.uuid4(), uuid.uuid4()
    keys = []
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
            require(busy is None, "Run the spike in isolation; unrelated active jobs exist")
        vector.ensure_collection(profile["embedding_hash"])
        worker = IngestionWorker(
            JobQueue(sessions, settings), vector, runtime.embedder, runtime.counter, profile
        )
        app = create_app()

        def db_dependency():
            with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_dependency
        with sessions() as db:
            db.add(Workspace(id=workspace_id, name="Synthetic lexical spike " + suffix))
            db.flush()
            db.add(
                User(
                    id=admin_id,
                    workspace_id=workspace_id,
                    username="ls." + admin_id.hex,
                    email=admin_id.hex + "@example.invalid",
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
                json={"username": "ls." + admin_id.hex, "password": rg.PASSWORD},
            )
            require(login.status_code == 200, "Synthetic login failed")
            admin_auth = {"Authorization": "Bearer " + login.json()["data"]["access_token"]}
            began = time.perf_counter()
            for entry in corpus:
                path = dataset / entry["path"]
                result = client.post(
                    "/api/v1/documents",
                    headers=admin_auth,
                    files={"file": (path.name, path.read_bytes(), MIMES[entry["format"]])},
                )
                require(result.status_code == 202, f"Upload failed: {entry['document_id']}")
                terminal = worker.run_once()
                require(
                    terminal and terminal["status"] == "completed",
                    f"Ingest failed: {entry['document_id']}",
                )
                uploaded[entry["document_id"]] = uuid.UUID(result.json()["data"]["document_id"])
            report["ingest_seconds"] = round(time.perf_counter() - began, 3)

        with sessions() as db:
            loaded = load_active_mapping(db, workspace_id, uploaded, mapping, profile)
            active = (
                db.execute(
                    text(
                        f"select c.id::text as id, c.text, c.generation_id::text as generation_id "
                        f"from chunks c {valid_chunks_sql()} order by c.id"
                    ),
                    {"workspace": workspace_id},
                )
                .mappings()
                .all()
            )
        chunks = [{**row, "workspace_id": str(workspace_id)} for row in active]
        generations = sorted({c["generation_id"] for c in chunks})
        require(set(loaded["chunk_text"]) == {c["id"] for c in chunks}, "Chunk set drift")
        builds["chunks"] = len(chunks)
        builds["option_a"] = lexical_a.build(chunks)
        builds["option_b"] = lexical_b.build(chunks)

        user = SimpleNamespace(workspace_id=workspace_id)
        search_runtime = SimpleNamespace(
            profile=profile,
            vector=vector,
            embedder=runtime.embedder,
            counter=runtime.counter,
            lock=threading.Lock(),
        )
        mapped = {q["id"]: q for q in mapping["questions"]}
        top_k = config["evaluation_top_k"]
        for question in questions:
            groups = question_groups(question, mapped[question["id"]], loaded)
            payload = SimpleNamespace(
                query=question["question"],
                top_k=CANDIDATES,
                mode="dense",
                filters=SimpleNamespace(document_ids=[], folder_ids=[]),
            )
            began = time.perf_counter()
            with sessions() as db:
                dense_hits = retrieval.search(db, user, payload, settings, lambda: search_runtime)[
                    "hits"
                ]
            dense_ms = (time.perf_counter() - began) * 1000
            for hit in dense_hits:
                require(
                    loaded["chunk_text"].get(hit["chunk_id"]) == hit["excerpt"], "Dense text drift"
                )
            dense = [hit["chunk_id"] for hit in dense_hits]
            began = time.perf_counter()
            from_a = lexical_a.search(workspace_id, question["question"])
            a_ms = (time.perf_counter() - began) * 1000
            began = time.perf_counter()
            from_b = lexical_b.search(workspace_id, generations, question["question"])
            b_ms = (time.perf_counter() - began) * 1000
            began = time.perf_counter()
            fused_a = rrf([dense, from_a])
            fuse_a_ms = (time.perf_counter() - began) * 1000
            began = time.perf_counter()
            fused_b = rrf([dense, from_b])
            fuse_b_ms = (time.perf_counter() - began) * 1000
            spans = loaded["chunk_spans"]
            for name, ranked, ms in [
                ("dense", dense, dense_ms),
                ("lexical_a", from_a, a_ms),
                ("lexical_b", from_b, b_ms),
                ("hybrid_a", fused_a, dense_ms + a_ms + fuse_a_ms),
                ("hybrid_b", fused_b, dense_ms + b_ms + fuse_b_ms),
            ]:
                rows[name].append(score_row(question, groups, ranked, spans, ms, top_k))
        report["status"] = "completed"
    except Exception as exc:
        report["status"], report["error_type"] = "failed", type(exc).__name__
        raise
    finally:
        closer = getattr(runtime.embedder, "close", None)
        if closer:
            closer()
        try:
            lexical_a.drop()
            lexical_b.drop()
            vector._request("DELETE", allow_missing=True)
            with sessions() as db:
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
                users = select(User.id).where(User.workspace_id == workspace_id)
                db.execute(delete(AuthToken).where(AuthToken.user_id.in_(users)))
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
            report["cleanup_completed"] = True
        finally:
            vector.close()
            engine.dispose()
            (
                settings.storage_dir,
                settings.qdrant_collection,
                settings.llm_api_key,
                settings.llm_base_url,
            ) = saved
            report["run_seconds"] = round(time.perf_counter() - started_run, 3)
            report["builds"] = builds
            write_json(output / "manifest.json", report)
            (output / "config.json").write_bytes(config_path.read_bytes())
    if report["status"] == "completed":
        reports = {
            name: write_config_report(output / name, report, name, rows[name]) for name in CONFIGS
        }
        (output / "comparison.md").write_text(
            comparison_markdown(reports, builds), encoding="utf-8"
        )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=rg.ROOT / "eval/snapshots/reviewed-v2")
    parser.add_argument("--split", default="dev2")
    parser.add_argument("--config", type=Path, default=rg.ROOT / "eval/configs/dense-e5-v2.json")
    args = parser.parse_args()
    require(args.split == "dev2", "Spike tunes on dev2 only; test2 needs a separate approval")
    output = run(args.dataset.resolve(), args.split, args.config.resolve())
    print(output.relative_to(rg.ROOT))
    print((output / "comparison.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    main()
