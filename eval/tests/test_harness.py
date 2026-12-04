"""Shared eval harness: settings restore, corpus selection and real PostgreSQL/Qdrant cleanup.

Uses the labelled fake embedder; no model call. Each live test checks the database, the
collection and the scratch folder are back to where they were.
"""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from app.core.config import get_settings
from app.services.vectors import QdrantIndex
from eval import harness
from eval import regression as rg
from eval.tests.test_regression_sql import fake_runtime

DATASET = rg.ROOT / "eval/snapshots/reviewed-v2"


def test_overridden_settings_restores_values_even_on_error():
    settings = SimpleNamespace(storage_dir="keep", qdrant_collection="prod", lexical=False)
    with pytest.raises(RuntimeError):
        with harness.overridden_settings(settings, storage_dir="tmp", lexical=True):
            assert (settings.storage_dir, settings.lexical) == ("tmp", True)
            raise RuntimeError("boom")
    assert (settings.storage_dir, settings.qdrant_collection, settings.lexical) == (
        "keep",
        "prod",
        False,
    )


def test_select_corpus_keeps_manifest_order_and_narrows_mapping():
    manifest = {"documents": [{"document_id": d} for d in ["D1", "D2", "D3"]]}
    mapping = {"documents": {"D3": {"x": 3}, "D1": {"x": 1}}}
    corpus = harness.select_corpus(manifest, mapping)
    assert [d["document_id"] for d in corpus] == ["D1", "D3"]
    narrowed = harness.select_corpus(manifest, mapping, document_ids={"D3"})
    assert [d["document_id"] for d in narrowed] == ["D3"]
    assert mapping["documents"] == {"D3": {"x": 3}}


@pytest.fixture
def scratch():
    """Temporary storage/collection exactly like a runner sets them, restored afterwards."""
    settings = get_settings()
    suffix = uuid.uuid4().hex[:8]
    with harness.overridden_settings(
        settings,
        storage_dir=harness.SCRATCH / suffix,
        qdrant_collection="harness_" + suffix,
        llm_api_key=None,
        llm_base_url=None,
    ):
        yield settings, suffix


def corpus_entry(reference="D11"):
    manifest = rg.load_snapshot(DATASET)["manifest"]
    return [d for d in manifest["documents"] if d["document_id"] == reference]


def counts(ws_engine_settings):
    engine = harness.open_test_engine(ws_engine_settings)
    try:
        with engine.connect() as db:
            return {
                table: db.scalar(text(f"select count(*) from {table}"))  # noqa: S608
                for table in ("workspaces", "users", "documents", "chunks", "processing_jobs")
            }
    finally:
        engine.dispose()


def collection_exists(settings, name):
    vector = QdrantIndex(settings.qdrant_url, name, 5)
    try:
        return vector._request("GET", allow_missing=True) is not None
    finally:
        vector.close()


def workspace(settings, report, suffix):
    return harness.SyntheticWorkspace(
        settings,
        fake_runtime(settings),
        report,
        name="Harness test " + suffix,
        username_prefix="ht.",
    )


def test_cleanup_runs_when_the_run_body_fails(scratch):
    settings, suffix = scratch
    before = counts(settings)
    report = {"cleanup_completed": False}
    with pytest.raises(RuntimeError, match="body failed"):
        with workspace(settings, report, suffix) as ws, ws.client() as client:
            uploaded, records, _ = ws.ingest(client, ws.login(client), DATASET, corpus_entry())
            assert set(uploaded) == {"D11"} and records[0]["seconds"] >= 0
            assert counts(settings)["chunks"] > before["chunks"]
            raise RuntimeError("body failed")
    assert report["cleanup_completed"] is True
    assert counts(settings) == before
    assert not collection_exists(settings, settings.qdrant_collection)
    assert not settings.storage_dir.exists()


def test_refuses_to_run_next_to_an_active_ingest_job(scratch):
    settings, suffix = scratch
    before = counts(settings)
    outer_report, inner_report = {}, {}
    with workspace(settings, outer_report, suffix) as outer, outer.client() as client:
        entry = corpus_entry()[0]
        path = DATASET / entry["path"]
        from eval.ingestion_smoke import MIMES

        uploaded = client.post(
            "/api/v1/documents",
            headers=outer.login(client),
            files={"file": (path.name, path.read_bytes(), MIMES[entry["format"]])},
        )
        assert uploaded.status_code == 202  # job stays queued: no worker run
        inner_suffix = uuid.uuid4().hex[:8]
        with harness.overridden_settings(
            settings,
            storage_dir=harness.SCRATCH / inner_suffix,
            qdrant_collection="harness_" + inner_suffix,
        ):
            with pytest.raises(ValueError, match="isolation"):
                with workspace(settings, inner_report, inner_suffix):
                    pass
            # The refused workspace still cleaned up after itself.
            assert inner_report["cleanup_completed"] is True
            assert not collection_exists(settings, settings.qdrant_collection)
    assert outer_report["cleanup_completed"] is True
    assert counts(settings) == before


def test_failing_runner_hook_still_removes_shared_rows(scratch):
    settings, suffix = scratch
    before = counts(settings)
    report = {"cleanup_completed": False}
    dropped = []

    def broken_drop():
        raise OSError("side index drop failed")

    with pytest.raises(OSError, match="side index"):
        with workspace(settings, report, suffix) as ws:
            ws.on_cleanup(broken_drop)
            ws.on_cleanup(lambda: dropped.append("second hook still ran"))
    assert dropped == ["second hook still ran"]
    assert report["cleanup_completed"] is False  # honest: one hook failed
    assert counts(settings) == before
    assert not collection_exists(settings, settings.qdrant_collection)
