"""Vietnamese keyword layer: BM25 as a Qdrant sparse vector (IDF applied by Qdrant).

Chosen over PostgreSQL full-text in 02-T1 (docs/hybrid-spike-20261203.md, ADR 0009).
Tokens are NFC-lowercased syllables plus adjacent-syllable bigrams. Documents index both the
accented and the accent-stripped form; a query keeps its own form, so an unaccented query still
reaches accented text while an accented query does not widen ('bán' does not match 'bạn').
Terms hash to stable 32-bit indices, so the worker and the search path share no vocabulary state.
"""

from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from collections import Counter

from app.core.errors import AppError
from app.services.worker_errors import WorkerError

LEXICAL_VERSION = "vi-syllable-bigram-bm25-v1"
VECTOR_NAME = "text"
BM25_K1, BM25_B = 1.2, 0.75

_WORD = re.compile(r"[^\W_]+")


def lexical_config(settings) -> dict | None:
    """Part of the index identity when enabled; None keeps the dense-only index unchanged."""
    if not settings.lexical_index_enabled:
        return None
    return {
        "version": LEXICAL_VERSION,
        "vector_name": VECTOR_NAME,
        "modifier": "idf",
        "term_hash": "blake2b-32",
        "k1": BM25_K1,
        "b": BM25_B,
        "avg_chunk_tokens": settings.lexical_avg_chunk_tokens,
    }


def strip_accents(text: str) -> str:
    """Remove Vietnamese tone/diacritic marks; đ is its own letter, not a combining mark."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize(
        "NFC", "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    )


def syllables(text: str) -> list[str]:
    """Lowercased NFC syllables; punctuation splits, so BM-KHO-07 -> bm, kho, 07."""
    return _WORD.findall(unicodedata.normalize("NFC", text).lower())


def surface_terms(tokens: list[str]) -> list[str]:
    return tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:], strict=False)]


def document_terms(text: str) -> Counter:
    tokens = syllables(text)
    counts = Counter(surface_terms(tokens))
    stripped = [strip_accents(token) for token in tokens]
    if stripped != tokens:
        # Same position, other spelling: count a stripped term only where it differs.
        for original, plain in zip(surface_terms(tokens), surface_terms(stripped), strict=True):
            if plain != original:
                counts[plain] += 1
    return counts


def query_terms(text: str) -> list[str]:
    return sorted(set(surface_terms(syllables(text))))


def term_index(term: str) -> int:
    return int.from_bytes(hashlib.blake2b(term.encode("utf-8"), digest_size=4).digest(), "big")


def document_vector(text: str, config: dict) -> dict:
    """BM25 term-frequency part per hashed term; Qdrant's `modifier: idf` multiplies in IDF."""
    counts = document_terms(text)
    length = len(syllables(text)) or 1
    norm = config["k1"] * (1 - config["b"] + config["b"] * length / config["avg_chunk_tokens"])
    by_index: dict[int, float] = {}
    for term, tf in counts.items():
        # A hash collision merges two terms; with 2^32 buckets that is rare and only adds noise.
        index = term_index(term)
        by_index[index] = by_index.get(index, 0.0) + tf * (config["k1"] + 1) / (tf + norm)
    indices = sorted(by_index)
    return {"indices": indices, "values": [by_index[i] for i in indices]}


def query_vector(text: str) -> dict | None:
    indices = sorted({term_index(term) for term in query_terms(text)})
    return {"indices": indices, "values": [1.0] * len(indices)} if indices else None


def lexical_search(db, user, query, settings, runtime_factory, filters=None, limit=None):
    """Keyword candidates with the same scope/eligibility/SQL revalidation as dense search.

    Not exposed through the API yet (02-T3 adds mode=hybrid and fusion)."""
    from app.services.retrieval import compatible_snapshots, revalidate_candidates

    started = time.perf_counter()
    document_ids = list(getattr(filters, "document_ids", []) or [])
    folder_ids = list(getattr(filters, "folder_ids", []) or [])
    limit = limit or settings.retrieval_candidate_k
    trace = {"mode": "lexical", "candidate_k": limit, "candidate_count": 0}
    try:
        runtime = runtime_factory()
        profile = runtime.profile
        if not profile.get("lexical"):
            raise AppError(503, "retrieval_unavailable", "Index chưa có lớp từ khóa.")
        allowed, snapshots = compatible_snapshots(
            db, user.workspace_id, document_ids, folder_ids, profile
        )
        # End the read transaction before network work, like dense search.
        db.commit()
        if not snapshots:
            return {"hits": [], "reason_code": "no_ready_documents", "trace": trace}
        sparse = query_vector(query)
        if sparse is None:
            return {"hits": [], "reason_code": "no_retrieval_hits", "trace": trace}
        runtime.vector.check_collection(profile["embedding_hash"], lexical=profile["lexical"])
        before = time.perf_counter()
        candidates = runtime.vector.query_sparse(
            sparse,
            user.workspace_id,
            [row["active_generation_id"] for row in allowed.values()],
            profile["index_version"],
            limit,
        )
        retrieval_ms = (time.perf_counter() - before) * 1000
    except WorkerError as exc:
        raise AppError(
            503, "retrieval_unavailable", "Bộ truy xuất tạm thời chưa sẵn sàng."
        ) from exc
    trace["candidate_count"] = len(candidates)
    before = time.perf_counter()
    hits = revalidate_candidates(
        db, user.workspace_id, allowed, profile, candidates, trace, score_type="bm25"
    )
    return {
        "hits": hits,
        "reason_code": None if hits else "no_retrieval_hits",
        "trace": trace,
        "timings_ms": {
            "retrieval": round(retrieval_ms, 3),
            "sql_validation": round((time.perf_counter() - before) * 1000, 3),
            "total": round((time.perf_counter() - started) * 1000, 3),
        },
    }
