"""02-T1 lexical spike: offline tokenizer/fusion checks plus one real PostgreSQL/Qdrant pass.

The integration pass uses a labelled fake embedder, so dense/hybrid scores are NOT quality
numbers; lexical rankings do not depend on the embedder and are checked directly.
"""

import json
from collections import Counter
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from app.core.config import get_settings
from eval import lexical_spike as ls
from eval.tests.test_regression_sql import fake_runtime
from tests.database_safety import validate_test_database_url

ROOT = Path(__file__).resolve().parents[2]


def test_strip_accents_handles_vietnamese_tones_and_d_bar():
    assert ls.strip_accents("Đổi điện thoại, kiểm kê lệch") == "Doi dien thoai, kiem ke lech"
    assert ls.strip_accents("đường") == "duong"


def test_syllables_split_codes_and_normalize_unicode():
    # "Ò" written as O + combining grave (NFD) must equal the precomposed form.
    assert ls.syllables("Biểu mẫu BM-KHO-07, 3%") == ["biểu", "mẫu", "bm", "kho", "07", "3"]
    assert ls.syllables("Ò nhà") == ls.syllables("Ò nhà")
    assert ls.syllables("a_b") == ["a", "b"]


def test_document_terms_index_both_forms_with_bigrams_at_same_position():
    terms = ls.document_terms("Kiểm kê")
    assert ("kiểm", 1) in terms and ("kiem", 1) in terms
    assert ("kiểm_kê", 1) in terms and ("kiem_ke", 1) in terms
    assert len(terms) == len(set(terms))
    assert ls.document_terms("BM 07") == [("bm", 1), ("07", 2), ("bm_07", 1)]


def test_query_keeps_its_own_form():
    assert ls.query_terms("kiem ke") == ["ke", "kiem", "kiem_ke"]
    assert "kiem" not in ls.query_terms("kiểm kê")  # accented query does not widen to 'kiem'


def test_unaccented_query_matches_accented_document_terms():
    document = {term for term, _ in ls.document_terms("Mật khẩu phải đổi sau 90 ngày")}
    query = set(ls.query_terms("mat khau phai doi sau bao nhieu ngay"))
    assert {"mat_khau", "doi", "ngay"} <= document & query


def test_code_query_matches_as_a_phrase():
    document = {term for term, _ in ls.document_terms("Lập biên bản theo mẫu BM-KHO-07.")}
    assert {"bm_kho", "kho_07"} <= document & set(ls.query_terms("BM-KHO-07"))


def test_tsvector_and_tsquery_literals():
    assert ls.tsvector_literal([("a", 2), ("b", 1), ("a", 5), ("a", 2)]) == "'a':2,5 'b':1"
    assert ls.tsquery_literal(["a", "a_b"]) == "'a' | 'a_b'"
    assert ls.tsquery_literal([]) is None
    assert ls.tsvector_literal([("x", 99999)]) == "'x':16383"


def test_bm25_weights_saturate_and_penalize_long_chunks():
    short = ls.bm25_weights(Counter({"a": 1}), 10, 20)["a"]
    long = ls.bm25_weights(Counter({"a": 1}), 40, 20)["a"]
    many = ls.bm25_weights(Counter({"a": 50}), 20, 20)["a"]
    assert short > long
    assert many < ls.BM25_K1 + 1  # term frequency saturates


def test_rrf_matches_hand_computed_scores():
    fused = ls.rrf([["a", "b", "c"], ["c", "a"]], k=60)
    # a: 1/61 + 1/62, c: 1/63 + 1/61, b: 1/62
    assert fused == ["a", "c", "b"]
    assert ls.rrf([["y"], ["x"]]) == ["x", "y"]  # equal scores break on id
    assert ls.rrf([[], []]) == []


def test_table_and_collection_names_are_guarded():
    with pytest.raises(ValueError):
        ls.PostgresLexical(None, "chunks; drop table x")
    with pytest.raises(ValueError):
        ls.QdrantSparse("http://127.0.0.1:6333", "knowledge_e5_small_v1", None)


QUESTIONS = ["v2q008", "v2q041", "v2q049", "v2q050", "v2q051", "v2q054", "v2q071"]


def test_spike_ingests_ranks_reports_and_cleans_up(tmp_path):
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
    try:
        with engine.connect() as db:
            before = db.scalar(text("select count(*) from workspaces"))
        output = ls.run(
            ls.rg.ROOT / "eval/snapshots/reviewed-v2",
            "dev2",
            ls.rg.ROOT / "eval/configs/dense-e5-v2.json",
            output_root=tmp_path,
            runtime_factory=fake_runtime,
            question_ids=QUESTIONS,
            document_ids={"D09", "D11"},
            check_frozen=False,
        )
        suffix = output.name[-8:]
        with engine.connect() as db:
            assert db.scalar(text("select count(*) from workspaces")) == before
            assert (
                db.scalar(text("select to_regclass(:t)"), {"t": "spike_lexical_" + suffix}) is None
            )
    finally:
        engine.dispose()
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["cleanup_completed"]
    assert manifest["llm_calls"] == 0 and manifest["embedder"] == "fake-test-embedder"
    builds = manifest["builds"]
    assert (
        builds["option_a"]["index_bytes"] > 0 and builds["option_b"]["points"] == builds["chunks"]
    )
    for config in ls.CONFIGS:
        rows = [
            json.loads(line)
            for line in (output / config / "per_question.jsonl").open(encoding="utf-8")
        ]
        assert [r["id"] for r in rows] == QUESTIONS
        report = ls.cmp.load_report(output / config)  # compare-compatible output
        assert report["metrics"]["overall"]["answerable"] == 6
    for config in ("lexical_a", "lexical_b"):
        rows = {
            r["id"]: r
            for r in map(
                json.loads, (output / config / "per_question.jsonl").open(encoding="utf-8")
            )
        }
        # Unaccented questions reach accented D11/D09 text through the stripped index forms.
        assert rows["v2q049"]["scores"]["hit@5"] == 1
        assert rows["v2q054"]["scores"]["hit@5"] == 1
    assert "lexical_b" in (output / "comparison.md").read_text(encoding="utf-8")
    assert not (ROOT / "backend/.cache/regression" / suffix).exists()
    import httpx

    with httpx.Client(base_url=settings.qdrant_url, trust_env=False) as client:
        for name in ("spike_sparse_" + suffix, "regression_" + suffix):
            assert client.get(f"/collections/{name}").status_code == 404
