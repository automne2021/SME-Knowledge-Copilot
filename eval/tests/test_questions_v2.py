"""Real local parser/tokenizer gold checks; draft review never counts as approval."""

import copy
import csv
import io
import json
from collections import Counter

import pytest

from app.core.config import get_settings
from app.services.chunking import E5TokenCounter
from app.services.parsing import ParsedBlock, ParsedDocument, ParseError
from eval import build_questions_v2 as builder
from eval.validate_dataset import QUESTION_SLICES, QUESTION_TYPES, validate_questions


@pytest.fixture(scope="module")
def seed():
    return json.loads(builder.SEED.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def counter():
    return E5TokenCounter(get_settings().hf_home / "hub")


@pytest.fixture(scope="module")
def packet(seed, counter):
    return builder.compile_packet(seed, counter)


@pytest.fixture
def replay_parser(packet, monkeypatch):
    """Replay the real parser fixture for corruption cases, without 14 subprocesses each."""
    mapping = json.loads(packet["mapping.json"])
    manifest = json.loads(packet["corpus_manifest.json"])
    by_name = {d["path"].split("/")[-1]: d["document_id"] for d in manifest["documents"]}

    def parse(path, _format):
        doc = mapping["documents"][by_name[path.name]]
        if doc["status"] == "needs_ocr":
            raise ParseError("needs_ocr")
        return ParsedDocument([ParsedBlock(**b) for b in copy.deepcopy(doc["blocks"])])

    monkeypatch.setattr(builder, "parse_file", parse)


def load_questions(packet):
    return [json.loads(line) for line in packet["questions.jsonl"].decode().splitlines()]


def test_complete_draft_preserves_pending_review_and_counts(packet):
    questions = load_questions(packet)
    manifest = json.loads(packet["corpus_manifest.json"])
    blocks = json.loads(packet["source_blocks.json"])
    validate_questions(questions, blocks, manifest["documents"])
    assert len(questions) == 72
    assert Counter(q["slice"] for q in questions) == dict.fromkeys(QUESTION_SLICES, 8)
    assert Counter(q["split"] for q in questions) == {"dev2": 29, "test2": 43}
    assert {q["question_type"] for q in questions} == QUESTION_TYPES
    assert all(q["dataset_version"] == "v2" for q in questions)
    assert manifest["label_status"] == "draft_pending_independent_human_review"
    assert len(manifest["documents"]) == 14
    for name in ("human_review.csv", "reviewer-a.csv", "reviewer-b.csv"):
        rows = list(csv.DictReader(io.StringIO(packet[name].decode())))
        assert len(rows) == 72
        assert all(row["status"] == "pending" and not row["reviewer"] for row in rows)
        assert all(not row.get("annotator") and not row.get("rewritten_question") for row in rows)
    for name, expected in manifest["artifact_sha256"].items():
        assert builder.digest(packet[name]) == expected


def test_checked_in_packet_reproduces_from_seed(packet):
    # Review sheets were exported pending and then filled by people (01-T4); they must exist,
    # while every generated artifact must still match the seed byte for byte.
    for name, data in packet.items():
        path = builder.OUTPUT / name
        if name in builder.REVIEW_FILES:
            assert path.is_file()
        else:
            assert path.read_bytes() == data


def test_verify_ignores_filled_review_sheets_but_not_generated_artifacts(
    tmp_path, packet, monkeypatch
):
    monkeypatch.setattr(builder, "compile_packet", lambda *args: packet)
    builder.build(tmp_path, None)
    (tmp_path / "human_review.csv").write_bytes(b"filled by people\n")
    builder.build(tmp_path, None, verify=True)
    with pytest.raises(ValueError, match="Artifact differs"):
        builder.build(tmp_path, None)
    (tmp_path / "mapping.json").write_bytes(b"{}\n")
    with pytest.raises(ValueError, match="Artifact differs"):
        builder.build(tmp_path, None, verify=True)


def test_no_fact_family_physical_block_or_scan_page_leaks(packet):
    questions = load_questions(packet)
    seen = {}
    for q in questions:
        keys = [("family", q["family_id"])]
        keys += [("fact", f) for f in q["fact_ids"] + q.get("history_fact_ids", [])]
        for gold in q["gold_evidence"]:
            keys.append(("block", gold["source_block_id"]))
            if q["slice"] == "scan":
                keys.append(("scan_page", gold["document_id"], gold["location"]["page_start"]))
        for key in keys:
            assert seen.setdefault(key, q["split"]) == q["split"]
    for name in QUESTION_SLICES:
        assert {q["split"] for q in questions if q["slice"] == name} == {"dev2", "test2"}


def test_gold_uses_real_table_rows_and_exact_content_spans(packet):
    questions = load_questions(packet)
    mapping = json.loads(packet["mapping.json"])
    by_question = {q["id"]: q for q in questions}
    kinds = set()
    for question in mapping["questions"]:
        gold_by_id = {g["evidence_id"]: g for g in by_question[question["id"]]["gold_evidence"]}
        for evidence in question["evidence"]:
            gold = gold_by_id[evidence["evidence_id"]]
            doc = mapping["documents"][gold["document_id"]]
            if evidence["status"] == "pending_ocr":
                assert doc["status"] == "needs_ocr"
                assert not doc["blocks"] and not doc["chunks"]
                assert not evidence["parser_spans"] and not evidence["chunk_indices"]
                continue
            assert evidence["status"] == "mapped"
            assert evidence["parser_spans"] and evidence["chunk_indices"]
            kinds.add(gold["location"]["kind"])
            for span in evidence["parser_spans"]:
                block = next(b for b in doc["blocks"] if b["block_id"] == span["block_id"])
                assert (
                    block["normalized_text"][span["char_start"] : span["char_end"]] == gold["quote"]
                )
                assert block["location"] == gold["location"]
                covered = set()
                for chunk in doc["chunks"]:
                    for actual in chunk["source_spans"]:
                        if actual["role"] == "content" and actual["block_id"] == span["block_id"]:
                            covered.update(
                                range(
                                    max(actual["char_start"], span["char_start"]),
                                    min(actual["char_end"], span["char_end"]),
                                )
                            )
                assert covered == set(range(span["char_start"], span["char_end"]))
    assert kinds == {"pdf_page", "docx_block", "docx_table", "line_range"}
    for q in questions:
        if q["slice"] == "table":
            assert any(g["location"].get("table") for g in q["gold_evidence"])
        if q["slice"] == "multi_doc":
            assert len({g["document_id"] for g in q["gold_evidence"]}) >= 2
        if q["slice"] == "unanswerable":
            assert not q["fact_ids"] and not q["gold_evidence"] and q["related_fact_ids"]
        if q["slice"] == "no_diacritics":
            assert q["question"].isascii()
        if q["slice"] == "follow_up":
            assert q["history"][-1]["role"] == "assistant" and q["history_fact_ids"]


def test_rebuild_is_byte_identical_without_network(
    seed, counter, packet, replay_parser, monkeypatch
):
    import httpx

    def forbidden(*args, **kwargs):
        raise AssertionError("Draft builder must not access network or call a model")

    monkeypatch.setattr(httpx.Client, "send", forbidden)
    assert builder.compile_packet(seed, counter) == packet


@pytest.mark.parametrize(
    "case,message",
    [
        ("unknown_fact", "Unknown fact"),
        ("wrong_fact", "Claimed fact missing"),
        ("missing_quote", "Quote missing"),
        ("bad_row", "Table row required"),
        ("scan_slice", "Scan evidence outside"),
        ("missing_history", "follow_up requires"),
        ("single_document", "multi_doc needs two"),
        ("duplicate_id", "Duplicate question ID"),
        ("empty_gold", "Facts/evidence mismatch"),
    ],
)
def test_corrupt_labels_fail_closed(case, message, seed, counter, replay_parser):
    changed = copy.deepcopy(seed)
    if case == "unknown_fact":
        changed[0]["fact_ids"] = ["F-FAKE-99"]
    elif case == "wrong_fact":
        changed[0]["fact_ids"] = ["F-IT-01"]
    elif case == "missing_quote":
        changed[0]["evidence"][0]["quote"] = "Not in the frozen corpus"
    elif case == "bad_row":
        changed[8]["evidence"][0]["row"] = 99
    elif case == "scan_slice":
        changed[56]["slice"] = "text"
    elif case == "missing_history":
        changed[64].pop("history")
    elif case == "single_document":
        changed[24]["evidence"] = [changed[24]["evidence"][1]]
    elif case == "duplicate_id":
        changed[1]["id"] = changed[0]["id"]
    elif case == "empty_gold":
        changed[0]["evidence"] = []
    with pytest.raises(ValueError, match=message):
        builder.compile_packet(changed, counter)


def test_missing_chunk_coverage_is_not_silently_skipped(seed, counter, replay_parser, monkeypatch):
    monkeypatch.setattr(builder, "split_document", lambda *args: [])
    with pytest.raises(ValueError, match="Chunk coverage lost"):
        builder.compile_packet(seed, counter)


@pytest.mark.parametrize(
    "name", ["human_review.csv", "reviewer-a.csv", "mapping.json", "questions.jsonl"]
)
def test_preflight_protects_review_edits_before_any_write(tmp_path, packet, monkeypatch, name):
    monkeypatch.setattr(builder, "compile_packet", lambda *args: packet)
    target = tmp_path / name
    target.write_bytes(b"human edit must survive\n")
    with pytest.raises(ValueError, match="Artifact differs"):
        builder.build(tmp_path, None)
    assert list(tmp_path.iterdir()) == [target]
    assert target.read_bytes() == b"human edit must survive\n"


def test_build_and_verify_missing_artifacts_do_not_mutate(tmp_path, packet, monkeypatch):
    monkeypatch.setattr(builder, "compile_packet", lambda *args: packet)
    missing = tmp_path / "missing"
    with pytest.raises(ValueError, match="Missing artifact"):
        builder.build(missing, None, verify=True)
    assert not missing.exists()
    builder.build(tmp_path, None)
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in tmp_path.rglob("*") if p.is_file()}
    builder.build(tmp_path, None, verify=True)
    builder.build(tmp_path, None)
    assert before == {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before}


def test_source_resolution_rejects_missing_or_ambiguous_quotes():
    blocks = [
        {
            "block_id": "a",
            "normalized_text": "same",
            "location": {"kind": "docx_block", "block_start": 1},
        },
        {
            "block_id": "b",
            "normalized_text": "same",
            "location": {"kind": "docx_block", "block_start": 2},
        },
    ]
    with pytest.raises(ValueError, match="missing or ambiguous"):
        builder.source_matches(blocks, "same")
    with pytest.raises(ValueError, match="missing or ambiguous"):
        builder.source_matches(blocks, "missing")
