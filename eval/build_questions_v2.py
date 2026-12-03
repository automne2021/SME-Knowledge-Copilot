"""Build an offline, unreviewed v2 packet; never publish, infer, or fabricate OCR."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from app.services.chunking import (
    CHUNKER_VERSION,
    E5_MODEL,
    E5_REVISION,
    ChunkConfig,
    split_document,
)
from app.services.parsing import PARSER_VERSION, ParseError, normalize, parse_file
from eval.parser_mapping import map_quote
from eval.validate_dataset import QUESTION_SLICES, require, safe_path, validate_questions

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "eval/seeds/questions_v2.json"
CORPUS_SEED = ROOT / "eval/seeds/corpus_v2.json"
CORPUS_MANIFEST = ROOT / "eval/datasets/corpus_v2_manifest.json"
OUTPUT = ROOT / "eval/datasets/draft-v2"
# Exported as pending, then edited by people: --verify only requires them to exist.
REVIEW_FILES = frozenset({"human_review.csv", "reviewer-a.csv", "reviewer-b.csv"})


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def block_text(block, row=None):
    if block["type"] == "table":
        require(type(row) is int and 0 <= row <= len(block["rows"]), "Table row required")
        return normalize(" | ".join(block["header"] if row == 0 else block["rows"][row - 1]))
    require(row is None, "Row on non-table source")
    return normalize(" ".join(block["lines"]) if block["type"] == "signature" else block["text"])


def source_matches(blocks, text):
    """Resolve exact seed text, including PDF paragraphs split over physical blocks."""
    matches = []
    for block in blocks:
        if text in block["normalized_text"]:
            matches.append(map_quote(blocks, text, block["location"]))
    if not matches:
        pages = sorted(
            {b["location"]["page_start"] for b in blocks if "page_start" in b["location"]}
        )
        for page in pages:
            try:
                matches.append(map_quote(blocks, text, {"kind": "pdf_page", "page_start": page}))
            except ValueError:
                continue
    require(len(matches) == 1, "Seed quote missing or ambiguous in production parser")
    return matches[0]


def choose_splits(questions):
    """Keep fact families, physical blocks and scan pages together; target 40% dev."""
    parent = list(range(len(questions)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, question in enumerate(questions):
        keys = [("family", question["family_id"])]
        keys += [("fact", f) for f in question["fact_ids"] + question.get("history_fact_ids", [])]
        for gold in question["gold_evidence"]:
            keys.append(("block", gold["source_block_id"]))
            if question["slice"] == "scan":
                keys.append(("scan_page", gold["document_id"], gold["location"]["page_start"]))
        for key in keys:
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    groups = {}
    for i in range(len(questions)):
        groups.setdefault(find(i), []).append(i)
    # Reserve one absent-topic family in each split, independently of the balancing target.
    absent = [g for g in groups.values() if all(questions[i]["expected_abstain"] for i in g)]
    require(len(absent) >= 2, "Need independent absent-topic families")
    fixed_dev, fixed_test = absent[0], absent[-1]
    names = sorted(QUESTION_SLICES)

    def mask(group):
        return sum(
            1 << i
            for i, name in enumerate(names)
            if any(questions[j]["slice"] == name for j in group)
        )

    possibilities = {
        (len(fixed_dev), mask(fixed_dev), mask(fixed_test), len(fixed_dev)): set(fixed_dev)
    }
    for group in groups.values():
        if group is fixed_dev or group is fixed_test:
            continue
        next_states = {}
        bits = mask(group)
        absent_count = sum(questions[i]["expected_abstain"] for i in group)
        for (size, dev_mask, test_mask, absent_dev), selected in possibilities.items():
            next_states.setdefault((size, dev_mask, test_mask | bits, absent_dev), selected)
            next_states.setdefault(
                (size + len(group), dev_mask | bits, test_mask, absent_dev + absent_count),
                selected | set(group),
            )
        possibilities = next_states
    target = round(len(questions) * 0.4)
    best = min(
        possibilities,
        key=lambda state: (
            2 * len(names) - state[1].bit_count() - state[2].bit_count(),
            abs(state[0] - target),
            abs(state[3] - round(sum(q["expected_abstain"] for q in questions) * 0.4)),
            state[0],
        ),
    )
    selected = possibilities[best]
    for i, question in enumerate(questions):
        question["split"] = "dev2" if i in selected else "test2"


def csv_bytes(questions, independent=False):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    fields = ["question_id", "split", "status", "annotator", "reviewer", "notes"]
    if independent:
        fields = ["question_id", "split", "status", "reviewer", "rewritten_question", "notes"]
    writer.writerow(fields)
    writer.writerows([q["id"], q["split"], "pending", "", "", ""] for q in questions)
    return stream.getvalue().encode("utf-8")


def compile_packet(seed, counter):
    corpus = json.loads(CORPUS_SEED.read_text(encoding="utf-8"))
    manifest = json.loads(CORPUS_MANIFEST.read_text(encoding="utf-8"))
    require(digest(CORPUS_SEED.read_bytes()) == manifest["corpus_seed_sha256"], "Corpus seed drift")
    registry = (ROOT / "docs/roadmap/01-corpus-v2-spec.md").read_text(encoding="utf-8")
    known_facts = set(re.findall(r"^\| (F-[A-Z]+-\d{2}) \|", registry, re.M))
    authored = {d["document_id"]: d for d in corpus["documents"]}
    documents, files, parsed, source_blocks = {}, {}, {}, {}
    for entry in manifest["documents"]:
        doc_id = entry["document_id"]
        data = safe_path(ROOT / "eval/datasets", entry["path"]).read_bytes()
        require(digest(data) == entry["sha256"], "Corpus artifact checksum mismatch")
        path = "corpus/" + Path(entry["path"]).name
        files[path] = data
        record = {**entry, "path": path, "version": entry["sha256"], "block_count": 0}
        documents[doc_id] = record
        try:
            actual = parse_file(
                safe_path(ROOT / "eval/datasets", entry["path"]),
                "pdf" if entry["format"] == "scan" else entry["format"],
            )
        except ParseError as exc:
            require(
                doc_id in {"D13", "D14"} and exc.code == "needs_ocr", "Unexpected parse failure"
            )
            parsed[doc_id] = {"status": "needs_ocr", "blocks": [], "chunks": []}
        else:
            require(doc_id not in {"D13", "D14"}, "Scan unexpectedly has parsed text")
            require(not actual.warnings, "Corpus parser warnings")
            parsed[doc_id] = {
                "status": "parsed",
                "blocks": [asdict(b) for b in actual.blocks],
                "chunks": [asdict(c) for c in split_document(actual, counter)],
            }
    questions, mapping, provenance = [], [], []
    for draft in seed:
        require(type(draft.get("fact_ids")) is list, "Fact IDs required")
        require(len(draft["fact_ids"]) == len(set(draft["fact_ids"])), "Duplicate fact ID")
        require(set(draft["fact_ids"]) <= known_facts, "Unknown fact ID")
        require(set(draft.get("history_fact_ids", [])) <= known_facts, "Unknown history fact ID")
        require(set(draft.get("related_fact_ids", [])) <= known_facts, "Unknown related fact ID")
        require(
            ("history_fact_ids" in draft) == (draft["slice"] == "follow_up"),
            "History provenance only for follow_up",
        )
        require(
            ("related_fact_ids" in draft) == (draft["slice"] == "unanswerable"),
            "Related facts only for absent topics",
        )
        refs = draft["evidence"]
        require(bool(refs) == bool(draft["fact_ids"]), "Facts/evidence mismatch")
        question = {k: v for k, v in draft.items() if k != "evidence"}
        question.update(
            dataset_version="v2",
            expected_abstain=not refs,
            expected_answer_status="grounded" if refs else "insufficient_evidence",
            gold_evidence=[],
        )
        used_facts, mapped = set(), []
        for ref in refs:
            doc_id, index = ref["document_id"], ref["seed_block"]
            require(doc_id in authored, "Unknown source document")
            require(
                type(index) is int and 0 <= index < len(authored[doc_id]["blocks"]),
                "Bad seed block",
            )
            block = authored[doc_id]["blocks"][index]
            require(bool(block.get("facts")), "Evidence lacks registry provenance")
            used_facts.update(block["facts"])
            text = block_text(block, ref.get("row"))
            quote = normalize(ref.get("quote", text))
            require(bool(quote) and text.count(quote) == 1, "Quote missing or ambiguous in seed")
            scan = parsed[doc_id]["status"] == "needs_ocr"
            require(scan == (draft["slice"] == "scan"), "Scan evidence outside scan slice")
            if scan:
                canonical_id = f"v2:{doc_id}:seed:{index}:row:{ref.get('row', '-')}"
                canonical = {
                    "source_block_id": canonical_id,
                    "ref": canonical_id,
                    "document_id": doc_id,
                    "document_version": documents[doc_id]["version"],
                    "text": text,
                    "location": {"kind": "pdf_page", "page_start": 1, "page_end": 1},
                    "provenance": "author_seed_pending_visual_human_review_not_ocr",
                }
                spans = [(canonical, text.index(quote), text.index(quote) + len(quote), [])]
            else:
                resolved = source_matches(parsed[doc_id]["blocks"], quote)
                spans = []
                by_id = {b["block_id"]: b for b in parsed[doc_id]["blocks"]}
                for span in resolved:
                    physical = by_id[span["block_id"]]
                    canonical_id = f"v2:{doc_id}:{span['block_id']}"
                    canonical = {
                        "source_block_id": canonical_id,
                        "ref": canonical_id,
                        "document_id": doc_id,
                        "document_version": documents[doc_id]["version"],
                        "text": physical["normalized_text"],
                        "location": physical["location"],
                        "provenance": "production_parser",
                    }
                    spans.append((canonical, span["char_start"], span["char_end"], [span]))
            for canonical, start, end, parser_spans in spans:
                canonical_id = canonical["source_block_id"]
                if canonical_id in source_blocks:
                    require(source_blocks[canonical_id] == canonical, "Canonical source drift")
                source_blocks[canonical_id] = canonical
                gold = {
                    "evidence_id": f"{draft['id']}:e{len(question['gold_evidence']) + 1:02}",
                    "evidence_group_id": canonical["ref"],
                    "document_id": doc_id,
                    "document_version": canonical["document_version"],
                    "source_block_id": canonical_id,
                    "char_start": start,
                    "char_end": end,
                    "quote": canonical["text"][start:end],
                    "location": canonical["location"],
                }
                question["gold_evidence"].append(gold)
                coverage, hits = set(), []
                for chunk in parsed[doc_id]["chunks"]:
                    touched = False
                    for span in chunk["source_spans"]:
                        for wanted in parser_spans:
                            if span["role"] == "content" and span["block_id"] == wanted["block_id"]:
                                overlap = range(
                                    max(start, span["char_start"]), min(end, span["char_end"])
                                )
                                coverage.update(overlap)
                                touched |= bool(overlap)
                    if touched:
                        hits.append(chunk["chunk_index"])
                require(scan or len(coverage) == end - start, "Chunk coverage lost gold evidence")
                mapped.append(
                    {
                        "evidence_id": gold["evidence_id"],
                        "status": "pending_ocr" if scan else "mapped",
                        "parser_spans": parser_spans,
                        "chunk_indices": hits,
                    }
                )
            provenance.append({"question_id": draft["id"], **ref, "source_facts": block["facts"]})
        require(set(draft["fact_ids"]) <= used_facts, "Claimed fact missing from evidence")
        require(not refs or set(draft["fact_ids"]), "Answer requires fact IDs")
        if draft["slice"] == "multi_doc":
            require(
                len({g["document_id"] for g in question["gold_evidence"]}) >= 2,
                "multi_doc needs two sources",
            )
        questions.append(question)
        mapping.append({"id": draft["id"], "evidence": mapped})
    require(60 <= len(questions) <= 80, "Expected 60-80 v2 questions")
    slices = Counter(q["slice"] for q in questions)
    for name in QUESTION_SLICES:
        require(slices[name] >= (6 if name in {"scan", "follow_up"} else 8), "Slice coverage")
    choose_splits(questions)
    blocks = sorted(source_blocks.values(), key=lambda b: b["source_block_id"])
    validate_questions(questions, blocks, list(documents.values()))
    for document in documents.values():
        document["block_count"] = sum(b["document_id"] == document["document_id"] for b in blocks)
    questions_data = ("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions)).encode(
        "utf-8"
    )
    files.update(
        {
            "questions.jsonl": questions_data,
            "source_blocks.json": json_bytes(blocks),
            "author_provenance.json": json_bytes(provenance),
            "human_review.csv": csv_bytes(questions),
            "reviewer-a.csv": csv_bytes(questions, independent=True),
            "reviewer-b.csv": csv_bytes(questions, independent=True),
        }
    )
    files["mapping.json"] = json_bytes(
        {
            "mapping_version": "draft-v2-source-v1-e5-350-v1",
            "label_status": "draft_pending_independent_human_review",
            "questions_sha256": digest(questions_data),
            "parser_version": PARSER_VERSION,
            "chunker_version": CHUNKER_VERSION,
            "chunk_config": asdict(ChunkConfig()),
            "tokenizer": {"model": E5_MODEL, "revision": E5_REVISION, "offline": True},
            "documents": parsed,
            "questions": mapping,
        }
    )
    files["worksheet.md"] = worksheet(questions)
    files["corpus_manifest.json"] = json_bytes(
        {
            "dataset_version": "draft-v2",
            "synthetic": True,
            "label_status": "draft_pending_independent_human_review",
            "question_seed_sha256": digest(json_bytes(seed)),
            "parent_corpus_manifest_sha256": digest(CORPUS_MANIFEST.read_bytes()),
            "question_count": len(questions),
            "slices": dict(sorted(slices.items())),
            "splits": dict(Counter(q["split"] for q in questions)),
            "documents": list(documents.values()),
            "artifact_sha256": {name: digest(data) for name, data in sorted(files.items())},
        }
    )
    return files


def worksheet(questions):
    count = len(questions)
    rewritten_minimum = (3 * count + 9) // 10
    lines = [
        "# Gói duyệt nhãn v2 — DRAFT / chưa được duyệt",
        "",
        f"{count} câu giả lập; đáp án tham chiếu do Codex draft, chưa phải benchmark.",
        "Hai người đọc độc lập và điền reviewer-a.csv / reviewer-b.csv với mã reviewer khác nhau.",
        "Đọc câu hỏi, đáp án và tài liệu gốc; "
        "kiểm tra điều kiện, số liệu, ngày hiệu lực và vị trí.",
        "Mỗi người dùng pending / approved / changes_requested; ghi lý do và bất đồng trong notes.",
        "Hai người đối chiếu rồi ghi kết luận vào human_review.csv; "
        "dùng đủ hai mã annotator/reviewer.",
        "Bất đồng chưa giải quyết giữ changes_requested, "
        "ghi cả hai ý kiến và lý do kết luận trong notes.",
        f"Ít nhất 30% ({rewritten_minimum}/{count}) câu cần được người duyệt viết lại "
        "như người dùng thật hỏi.",
        "Ghi cách hỏi mới vào rewritten_question. Không sửa gold/ID/split/hashes trong gói này.",
        "Đề nghị sửa nhãn hoặc câu hỏi cần được áp dụng và kiểm chứng lại ở đợt được xác nhận.",
        "Không chạy publisher v1; T4 sẽ áp dụng review, remap và publish v2 khi đủ điều kiện.",
        "Gold scan là trích seed tại trang ảnh để con người kiểm tra, "
        "chưa là OCR/parser spans/chunks.",
        "History là fixture draft do tác giả viết, không phải output model; "
        "kiểm tra không lộ đáp án.",
        "Không dùng test2 để tune. Kiểm tra phần mềm không thay human review; "
        "Codex không tự approve.",
        "",
        "| Slice | dev2 | test2 | Tổng |",
        "|---|---:|---:|---:|",
    ]
    for name in sorted(QUESTION_SLICES):
        counts = Counter(q["split"] for q in questions if q["slice"] == name)
        lines.append(f"| {name} | {counts['dev2']} | {counts['test2']} | {sum(counts.values())} |")
    for q in questions:
        lines += [
            "",
            f"## {q['id']} · {q['split']} · {q['slice']}",
            "",
            f"**Câu hỏi:** {q['question']}",
        ]
        for turn in q.get("history", []):
            lines.append(f"- History {turn['role']}: {turn['content']}")
        lines += [
            "",
            f"**Đáp án draft:** {q['expected_answer']}",
            f"**Fact:** {', '.join(q['fact_ids']) or 'Không có gold; chủ đề vắng mặt'}",
            f"**Family / loại:** {q['family_id']} / {q['question_type']}",
        ]
        if q.get("related_fact_ids"):
            lines.append(
                "**Fact gần chủ đề (không phải gold):** " + ", ".join(q["related_fact_ids"])
            )
        for gold in q["gold_evidence"]:
            lines += [
                "",
                f"- {gold['document_id']} · `{gold['source_block_id']}` · "
                f"offsets [{gold['char_start']}, {gold['char_end']}) · "
                f"`{json.dumps(gold['location'], ensure_ascii=False)}`",
                f"  > {gold['quote']}",
            ]
        if q["slice"] == "scan":
            lines.append(
                "**CHỜ OCR:** mở ảnh trang 1 và đối chiếu; không có mapping/chunk production."
            )
        for doc_id in sorted({g["document_id"] for g in q["gold_evidence"]}):
            manifest = json.loads(CORPUS_MANIFEST.read_text(encoding="utf-8"))
            name = next(
                Path(d["path"]).name for d in manifest["documents"] if d["document_id"] == doc_id
            )
            lines.append(f"[Mở {doc_id}](corpus/{name})")
        lines.append("**Review:** pending; ghi góp ý vào phiếu cá nhân.")
    return ("\n".join(lines) + "\n").encode("utf-8")


def build(output, counter, seed_path=SEED, verify=False):
    seed = json.loads(seed_path.read_text(encoding="utf-8"))
    files = compile_packet(seed, counter)
    # Preflight every artifact before any mutation; protect review edits on rerun.
    for name, data in files.items():
        path = safe_path(output, name)
        require(not verify or path.is_file(), f"Missing artifact: {name}")
        if path.exists() and not (verify and name in REVIEW_FILES):
            require(path.read_bytes() == data, f"Artifact differs; use a new output: {name}")
    if not verify:
        for name, data in files.items():
            path = safe_path(output, name)
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(data)
    return json.loads(files["corpus_manifest.json"])


def main():
    from app.core.config import get_settings
    from app.services.chunking import E5TokenCounter

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--seed", type=Path, default=SEED)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    manifest = build(
        args.output, E5TokenCounter(get_settings().hf_home / "hub"), args.seed, args.verify
    )
    print(
        json.dumps({k: manifest[k] for k in ("question_count", "slices", "splits", "label_status")})
    )


if __name__ == "__main__":
    main()
