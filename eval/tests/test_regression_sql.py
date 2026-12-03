"""One real PostgreSQL/Qdrant pass of eval.regression with a labelled fake embedder.

Proves ingest -> production search -> report -> cleanup; the scores are NOT quality numbers.
"""

import json
from pathlib import Path
from types import SimpleNamespace

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from app.core.config import get_settings
from app.services.chunking import E5TokenCounter
from app.services.embeddings import apply_lexical
from app.services.vectors import QdrantIndex
from eval import regression as rg
from tests.database_safety import validate_test_database_url
from tests.worker_support import FakeEmbedder, fake_profile

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = ["v2q008", "v2q041", "v2q049", "v2q050", "v2q051", "v2q054", "v2q071"]


class QueryFakeEmbedder(FakeEmbedder):
    """Same constant test vectors for passages and queries; ranking is arbitrary by design."""

    def encode_query(self, query, deadline=None):
        return self.encode([query])[0]


def fake_runtime(settings):
    return SimpleNamespace(
        kind="fake-test-embedder",
        # Like frozen_profile: the keyword config joins the identity when the run enables it.
        profile=apply_lexical(fake_profile(settings), settings),
        embedder=QueryFakeEmbedder(),
        counter=E5TokenCounter(settings.hf_home / "hub"),
    )


def test_regression_ingests_searches_reports_and_cleans_up(tmp_path):
    settings = get_settings()
    target = validate_test_database_url(settings.test_database_url, settings.database_url)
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
    cfg = Config(str(ROOT / "backend/alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "backend/alembic"))
    try:
        with engine.connect() as db:
            head = ScriptDirectory.from_config(cfg).get_current_head()
            assert db.scalar(text("select version_num from alembic_version")) == head
            before = db.scalar(text("select count(*) from workspaces"))
        output = rg.run(
            rg.ROOT / "eval/snapshots/reviewed-v2",
            "dev2",
            rg.ROOT / "eval/configs/dense-e5-v2.json",
            output_root=tmp_path,
            runtime_factory=fake_runtime,
            question_ids=QUESTIONS,
            document_ids={"D09", "D11"},
            check_frozen=False,
        )
        with engine.connect() as db:
            assert db.scalar(text("select count(*) from workspaces")) == before
    finally:
        engine.dispose()
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["cleanup_completed"]
    assert manifest["embedder"] == "fake-test-embedder" and manifest["llm_calls"] == 0
    assert {d["document_id"] for d in manifest["skipped_documents"]} == {"D13", "D14"}
    rows = [json.loads(line) for line in (output / "per_question.jsonl").open(encoding="utf-8")]
    assert [r["id"] for r in rows] == QUESTIONS
    assert all(r["status"] == "completed" and r["hit_count"] > 0 for r in rows)
    metrics = json.loads((output / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["overall"]["questions"] == len(QUESTIONS)
    assert metrics["overall"]["unanswerable"] == 1
    assert (output / "summary.md").read_text(encoding="utf-8").startswith("# Regression")
    assert not (ROOT / "backend/.cache/regression" / manifest["run_id"][-8:]).exists()
    collection = "regression_" + manifest["run_id"][-8:]
    vector = QdrantIndex(settings.qdrant_url, collection, 5)
    try:
        assert vector._request("GET", allow_missing=True) is None
    finally:
        vector.close()


def test_hybrid_regression_builds_keyword_index_and_reports_mode(tmp_path):
    config = json.loads((rg.ROOT / "eval/configs/hybrid-e5-bm25-v2.json").read_text("utf-8"))
    path = tmp_path / "hybrid.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    output = rg.run(
        rg.ROOT / "eval/snapshots/reviewed-v2",
        "dev2",
        path,
        output_root=tmp_path,
        runtime_factory=fake_runtime,
        question_ids=["v2q049", "v2q050", "v2q041"],
        document_ids={"D11"},
        check_frozen=False,
    )
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["cleanup_completed"]
    assert (manifest["retrieval_mode"], manifest["rrf_k"]) == ("hybrid", 60)
    rows = {
        row["id"]: row
        for row in map(json.loads, (output / "per_question.jsonl").open(encoding="utf-8"))
    }
    # Plumbing only: hybrid answered over HTTP (it would 422/503 without the keyword index).
    # Fake dense ranks follow random chunk IDs, so ranking quality is asserted
    # deterministically in backend/tests/test_lexical.py, not here.
    assert all(r["status"] == "completed" and r["hit_count"] > 0 for r in rows.values())
    assert get_settings().lexical_index_enabled is False  # global settings restored


def test_test2_needs_confirmation_and_runs_once(tmp_path, monkeypatch):
    import sys

    import pytest

    monkeypatch.setattr(sys, "argv", ["regression", "--split", "test2"])
    with pytest.raises(ValueError, match="confirm-test2"):
        rg.main()
    config = json.loads((rg.ROOT / "eval/configs/dense-e5-v2.json").read_text("utf-8"))
    earlier = tmp_path / f"regression_{config['baseline_id']}_x"
    earlier.mkdir()
    (earlier / "manifest.json").write_text(json.dumps({"split": "test2"}), encoding="utf-8")
    monkeypatch.setattr(rg, "REPORTS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["regression", "--split", "test2", "--confirm-test2"])
    with pytest.raises(ValueError, match="already ran"):
        rg.main()
