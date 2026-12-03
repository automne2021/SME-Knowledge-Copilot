"""Keyword (BM25 sparse) layer, 02-T2: tokenizer units plus real PostgreSQL/Qdrant contracts.

Dense vectors here are labelled test fakes; keyword ranking does not depend on them.
"""

import hashlib
import threading
import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import update

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import Document
from app.services import lexical
from app.services.embeddings import apply_lexical, content_hash
from app.services.retrieval import check_mode, rrf_fuse, search
from app.services.vectors import QdrantIndex
from app.services.worker_errors import WorkerError
from app.worker import IngestionWorker

CONFIG = {
    "version": lexical.LEXICAL_VERSION,
    "vector_name": "text",
    "modifier": "idf",
    "term_hash": "blake2b-32",
    "k1": 1.2,
    "b": 0.75,
    "avg_chunk_tokens": 170,
}

# ---------------------------------------------------------------- units


def test_accents_syllables_and_bigrams():
    assert lexical.strip_accents("Đổi mật khẩu") == "Doi mat khau"
    assert lexical.syllables("Mẫu BM-KHO-07, 3%") == ["mẫu", "bm", "kho", "07", "3"]
    assert lexical.syllables("Ò nhà") == lexical.syllables("Ò nhà")  # NFD == NFC
    counts = lexical.document_terms("Kiểm kê")
    assert counts == {"kiểm": 1, "kê": 1, "kiểm_kê": 1, "kiem": 1, "ke": 1, "kiem_ke": 1}
    assert lexical.document_terms("BM 07") == {"bm": 1, "07": 1, "bm_07": 1}


def test_query_keeps_its_own_form():
    assert lexical.query_terms("kiem ke") == ["ke", "kiem", "kiem_ke"]
    assert "kiem" not in lexical.query_terms("kiểm kê")


def test_term_hash_is_stable_across_processes():
    # Pinned value: worker and API must agree without sharing a vocabulary.
    assert lexical.term_index("mật_khẩu") == lexical.term_index("mật_khẩu")
    assert lexical.term_index("bm") == int.from_bytes(
        hashlib.blake2b(b"bm", digest_size=4).digest(), "big"
    )
    assert 0 <= lexical.term_index("x") < 2**32


def test_document_vector_is_sorted_unique_and_length_normalised():
    vector = lexical.document_vector("Kiểm kê kho hàng hàng hàng", CONFIG)
    assert vector["indices"] == sorted(set(vector["indices"]))
    assert len(vector["indices"]) == len(vector["values"])
    short = lexical.document_vector("kho", CONFIG)["values"][0]
    long = lexical.document_vector("kho " + "khác " * 400, CONFIG)
    weight = dict(zip(long["indices"], long["values"], strict=True))[lexical.term_index("kho")]
    assert short > weight  # same tf, longer chunk -> lower BM25 term weight
    assert all(v < CONFIG["k1"] + 1 for v in vector["values"])  # tf saturates


def test_query_vector_empty_for_punctuation_only():
    assert lexical.query_vector("?!") is None
    assert lexical.query_vector("BM-09")["values"] == [1.0, 1.0, 1.0]  # bm, 09, bm_09


def test_lexical_off_keeps_profile_and_index_version_unchanged():
    settings = get_settings().model_copy(update={"lexical_index_enabled": False})
    profile = {"index_version": "dense-v", "embedding_hash": "h"}
    assert apply_lexical(profile, settings) is profile
    assert lexical.lexical_config(settings) is None


def test_lexical_on_changes_index_identity():
    settings = get_settings().model_copy(update={"lexical_index_enabled": True})
    profile = apply_lexical({"index_version": "dense-v", "embedding_hash": "h"}, settings)
    assert profile["lexical"] == lexical.lexical_config(settings)
    assert profile["index_version"] not in {"dense-v", None}
    other = apply_lexical(
        {"index_version": "dense-v", "embedding_hash": "h"},
        settings.model_copy(update={"lexical_avg_chunk_tokens": 99}),
    )
    assert other["index_version"] != profile["index_version"]


# ---------------------------------------------------------------- real SQL/Qdrant


@pytest.fixture
def lexical_env(worker_env):
    env = worker_env
    settings = env.settings.model_copy(update={"lexical_index_enabled": True})
    profile = apply_lexical(env.profile, settings)
    env.vector._request("DELETE", allow_missing=True)  # fixture made a dense-only collection
    env.vector.ensure_collection(profile["embedding_hash"], profile["lexical"])
    env.profile, env.settings = profile, settings
    env.worker = lambda: IngestionWorker(env.queue, env.vector, env.embedder, env.counter, profile)
    env.runtime = SimpleNamespace(profile=profile, vector=env.vector)

    def ingest(body):
        uploaded = env.upload(body.encode("utf-8"))
        assert env.worker().run_once()["status"] == "completed"
        return str(uploaded["document_id"])

    def find(query, user=None):
        with env.sessions() as db:
            return lexical.lexical_search(
                db, user or env.user, query, settings, lambda: env.runtime
            )

    env.ingest, env.find = ingest, find
    return env


def test_unaccented_query_finds_accented_chunk(lexical_env):
    env = lexical_env
    wanted = env.ingest("Mật khẩu phải đổi sau 90 ngày và dài tối thiểu 12 ký tự.")
    env.ingest("Nhân viên được nghỉ phép năm theo sổ tay.")
    result = env.find("mat khau phai doi sau bao nhieu ngay")
    assert result["hits"][0]["document_id"] == wanted
    assert result["hits"][0]["score_type"] == "bm25"
    assert result["trace"]["sql_rejected_count"] == 0


def test_form_code_is_found(lexical_env):
    env = lexical_env
    wanted = env.ingest("Khi lệch kho vượt 2% phải lập biên bản theo mẫu BM-09.")
    env.ingest("Mẫu BM-07 dùng cho phiếu đề nghị thanh toán chi phí.")
    hits = env.find("BM-09")["hits"]
    assert hits[0]["document_id"] == wanted


def test_deleting_document_is_not_returned(lexical_env):
    env = lexical_env
    gone = env.ingest("Quy trình bảo hành máy in đa năng trong 12 tháng.")
    kept = env.ingest("Quy trình bảo hành linh kiện thay thế trong 3 tháng.")
    with env.sessions() as db:
        db.execute(
            update(Document)
            .where(Document.id == uuid.UUID(gone))
            .values(status="deleting", lifecycle_version=Document.lifecycle_version + 1)
        )
        db.commit()
    hits = env.find("quy trình bảo hành")["hits"]
    assert [hit["document_id"] for hit in hits] == [kept]  # Qdrant still has the points


def test_other_workspace_sees_nothing(lexical_env):
    env = lexical_env
    doc = env.ingest("Tổng đài nhận cuộc gọi thứ Bảy từ 8 giờ đến 12 giờ.")
    stranger = SimpleNamespace(id=uuid.uuid4(), workspace_id=uuid.uuid4())
    result = env.find("tổng đài thứ Bảy", user=stranger)
    assert result["hits"] == [] and result["reason_code"] == "no_ready_documents"
    # The Qdrant filter alone also scopes by workspace, independent of the SQL snapshot.
    with env.sessions() as db:
        generation = db.get(Document, uuid.UUID(doc)).active_generation_id
    own = env.vector.query_sparse(
        lexical.query_vector("tổng đài"),
        env.user.workspace_id,
        [generation],
        env.profile["index_version"],
        10,
    )
    assert own  # same filter with the owner's workspace does find it
    assert (
        env.vector.query_sparse(
            lexical.query_vector("tổng đài"),
            stranger.workspace_id,
            [generation],
            env.profile["index_version"],
            10,
        )
        == []
    )


def test_old_generation_is_not_returned(lexical_env):
    env = lexical_env
    doc = env.ingest("Phụ cấp công tác được tạm ứng trước 3 ngày làm việc.")
    with env.sessions() as db:
        db.execute(
            update(Document)
            .where(Document.id == uuid.UUID(doc))
            .values(active_generation_id=uuid.uuid4())
        )
        db.commit()
    assert env.find("tạm ứng công tác")["hits"] == []


def test_dense_search_still_works_on_hybrid_collection(lexical_env):
    env = lexical_env
    doc = env.ingest("Chính sách làm việc từ xa cần kết nối VPN trước khi mở ERP.")

    class Embedder:
        def encode_query(self, text):
            return [1.0] + [0.0] * 383

    runtime = SimpleNamespace(
        profile=env.profile,
        vector=env.vector,
        embedder=Embedder(),
        counter=SimpleNamespace(count_query=len),
        lock=threading.Lock(),
    )
    payload = SimpleNamespace(
        query="VPN", top_k=5, mode="dense", filters=SimpleNamespace(document_ids=[], folder_ids=[])
    )
    with env.sessions() as db:
        result = search(db, env.user, payload, env.settings, lambda: runtime)
    assert [hit["document_id"] for hit in result["hits"]] == [doc]


def test_verify_rejects_point_without_keyword_vector(lexical_env):
    env = lexical_env
    point_id, generation = str(uuid.uuid4()), uuid.uuid4()
    payload = {"generation_id": str(generation)}
    env.vector.upsert([{"id": point_id, "payload": payload, "vector": {"": [1.0] + [0.0] * 383}}])
    with pytest.raises(WorkerError, match="vector_manifest_mismatch"):
        env.vector.verify(generation, {point_id: payload}, sparse={point_id: [1, 2]})
    env.vector.verify(generation, {point_id: payload})  # dense-only manifest still matches


def test_dense_only_collection_is_rejected_for_lexical_profile(worker_env):
    env = worker_env  # its collection was created without the sparse vector
    settings = env.settings.model_copy(update={"lexical_index_enabled": True})
    profile = apply_lexical(env.profile, settings)
    with pytest.raises(WorkerError, match="vector_fingerprint_mismatch"):
        env.vector.check_collection(profile["embedding_hash"], lexical=profile["lexical"])
    changed = {**profile["lexical"], "k1": 2.0}
    other = QdrantIndex(env.settings.qdrant_url, env.settings.qdrant_collection + "x", 2)
    try:
        other.ensure_collection(profile["embedding_hash"], profile["lexical"])
        with pytest.raises(WorkerError, match="vector_fingerprint_mismatch"):
            other.check_collection(profile["embedding_hash"], lexical=changed)
        assert content_hash(changed) != content_hash(profile["lexical"])
    finally:
        other._request("DELETE", allow_missing=True)
        other.close()


def test_lexical_search_requires_lexical_profile(worker_env):
    env = worker_env
    runtime = SimpleNamespace(profile=env.profile, vector=env.vector)
    with env.sessions() as db, pytest.raises(AppError) as error:
        lexical.lexical_search(db, env.user, "x", env.settings, lambda: runtime)
    assert error.value.status_code == 503


def test_worker_without_lexical_writes_dense_only_points(worker_env):
    env = worker_env
    env.upload(b"Dense only policy text.")
    assert env.worker().run_once()["status"] == "completed"
    points = list(env.vector.scroll(with_vector=True))
    assert "lexical" not in env.profile
    assert points and all(isinstance(p["vector"], list) for p in points)


# ---------------------------------------------------------------- 02-T3: fusion and mode=hybrid


def test_rrf_fuse_matches_hand_computed_scores_and_keeps_source_ranks():
    fused = rrf_fuse({"dense": ["a", "b", "c"], "lexical": ["c", "a"]}, k=60)
    assert [item for item, _, _ in fused] == ["a", "c", "b"]
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62)
    assert fused[1][2] == {"dense": 3, "lexical": 1}
    assert fused[2][2] == {"dense": 2, "lexical": None}
    assert [item for item, _, _ in rrf_fuse({"dense": ["y"], "lexical": ["x"]}, 60)] == ["x", "y"]
    assert rrf_fuse({"dense": [], "lexical": []}, 60) == []


def test_check_mode_rejects_unknown_and_hybrid_without_keyword_index():
    off = get_settings().model_copy(update={"lexical_index_enabled": False})
    on = off.model_copy(update={"lexical_index_enabled": True})
    assert check_mode("dense", off) == "dense" and check_mode("hybrid", on) == "hybrid"
    for mode, settings in [("sparse", on), ("HYBRID", on), (None, on), ("hybrid", off)]:
        with pytest.raises(AppError) as error:
            check_mode(mode, settings)
        assert (error.value.status_code, error.value.code) == (422, "unsupported_retrieval_mode")


class ConstantEmbedder:
    """Labelled fake: every query/passage gets the same vector, so dense order is arbitrary."""

    def encode_query(self, text, deadline=None):
        return [1.0] + [0.0] * 383


def hybrid(env, query, mode="hybrid", top_k=5):
    runtime = SimpleNamespace(
        profile=env.profile,
        vector=env.vector,
        embedder=ConstantEmbedder(),
        counter=SimpleNamespace(count_query=len),
        lock=threading.Lock(),
    )
    payload = SimpleNamespace(
        query=query,
        top_k=top_k,
        mode=mode,
        filters=SimpleNamespace(document_ids=[], folder_ids=[]),
    )
    with env.sessions() as db:
        return search(db, env.user, payload, env.settings, lambda: runtime)


def test_hybrid_fuses_keyword_rank_into_dense_order(lexical_env):
    env = lexical_env
    target = env.ingest("Làm việc từ xa phải bật VPN trước khi mở hệ thống ERP.")
    for text in ["Nhân viên được nghỉ phép năm.", "Bảo hành máy in mười hai tháng."]:
        env.ingest(text)
    result = hybrid(env, "o nha mo ERP thi bat VPN")
    hits, trace = result["hits"], result["trace"]
    assert hits[0]["document_id"] == target and hits[0]["score_type"] == "rrf"
    assert trace["mode"] == "hybrid" and trace["fusion"] == {"method": "rrf", "k": 60}
    assert trace["lexical_candidate_count"] >= 1 and trace["lexical_sql_rejected_count"] == 0
    ranks = trace["source_ranks"]
    assert ranks[0]["chunk_id"] == hits[0]["chunk_id"] and ranks[0]["lexical"] == 1
    assert [r["chunk_id"] for r in ranks] == [h["chunk_id"] for h in hits]
    assert all(set(r) == {"chunk_id", "dense", "lexical"} for r in ranks)  # IDs/ranks, no text
    assert "lexical_retrieval" in result["timings_ms"]
    dense = hybrid(env, "o nha mo ERP thi bat VPN", mode="dense")
    assert "fusion" not in dense["trace"] and "lexical_retrieval" not in dense["timings_ms"]
    assert {h["score_type"] for h in dense["hits"]} == {"cosine_similarity"}


def test_hybrid_respects_top_k(lexical_env):
    env = lexical_env
    for n in range(3):
        env.ingest(f"Quy định kho số {n}: kiểm kê hàng tháng.")
    assert len(hybrid(env, "kiem ke kho", top_k=2)["hits"]) == 2


def test_hybrid_revalidates_both_branches_in_sql(lexical_env, monkeypatch):
    env = lexical_env
    doc = env.ingest("Biên bản BM-KHO-07 lập khi kiểm kê lệch trên 2%.")
    original = env.vector.query_sparse

    def delete_after_query(*args, **kwargs):
        result = original(*args, **kwargs)
        with env.sessions() as db:
            document = db.get(Document, uuid.UUID(doc))
            document.status, document.lifecycle_version = "deleting", document.lifecycle_version + 1
            db.commit()
        return result

    monkeypatch.setattr(env.vector, "query_sparse", delete_after_query)
    result = hybrid(env, "BM-KHO-07")
    assert result["hits"] == [] and result["reason_code"] == "no_retrieval_hits"
    assert result["trace"]["sql_rejected_count"] == 1  # dense candidate rejected
    assert result["trace"]["lexical_sql_rejected_count"] == 1  # keyword candidate rejected


def test_hybrid_vector_failure_is_an_error_not_empty_success(lexical_env, monkeypatch):
    env = lexical_env
    env.ingest("Tổng đài nhận cuộc gọi thứ Bảy.")

    def fail(*args, **kwargs):
        raise WorkerError("vector_timeout", True)

    monkeypatch.setattr(env.vector, "query_sparse", fail)
    with pytest.raises(AppError) as error:
        hybrid(env, "tong dai")
    assert (error.value.status_code, error.value.code) == (503, "retrieval_unavailable")
