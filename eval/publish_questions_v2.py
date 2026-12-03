"""Publish reviewed-v2 from the signed-off draft-v2 packet; never edit the draft.

Review basis differs from reviewed-v1: questions were AI-drafted, AI pre-reviewed
(ai-prereview.*), then signed off by people in human_review.csv. The manifest says so
instead of claiming independent dual human review.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from eval.validate_dataset import require, safe_path, validate_questions

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "eval/datasets/draft-v2"
OUTPUT = ROOT / "eval/snapshots/reviewed-v2"

REVIEW_FILES = ("human_review.csv", "reviewer-a.csv", "reviewer-b.csv")
EXTRA_FILES = ("ai-prereview.csv", "ai-prereview.md", "answer_overrides.json")
CARRIED_FILES = ("source_blocks.json", "mapping.json", "author_provenance.json")
REVIEW_BASIS = (
    "AI-drafted, source-verified questions with human review of flagged items "
    "and a random audit sample."
)
MIN_REWRITES = 22
# Decision D1 (03/12/2026): scan questions stay labelled for the future OCR feature but
# are excluded from the primary regression score until the pipeline can read scans.
EXCLUDED_SLICES = {"scan": "pending_ocr"}
HUMAN_HEADER = ["question_id", "split", "status", "annotator", "reviewer", "notes"]
PERSONAL_HEADER = ["question_id", "split", "status", "reviewer", "rewritten_question", "notes"]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_rows(path: Path, header: list[str]) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == header, f"Unexpected columns in {path.name}")
        rows = list(reader)
    for row in rows:
        require(None not in row and None not in row.values(), f"Malformed row in {path.name}")
    return rows


def check_draft(draft: Path) -> dict:
    """Every generated artifact must still match the hash the builder recorded."""
    manifest = json.loads((draft / "corpus_manifest.json").read_text(encoding="utf-8"))
    require(manifest["dataset_version"] == "draft-v2", "Not a draft-v2 packet")
    for name, expected in manifest["artifact_sha256"].items():
        path = safe_path(draft, name)
        require(path.is_file(), f"Missing draft artifact: {name}")
        if name not in REVIEW_FILES:
            require(digest(path.read_bytes()) == expected, f"Draft artifact changed: {name}")
    for name in EXTRA_FILES:
        require(safe_path(draft, name).is_file(), f"Missing review artifact: {name}")
    return manifest


def check_reviews(draft: Path, questions: list[dict]) -> dict[str, str]:
    """Return accepted rewrites after checking the human sign-off."""
    by_split = {q["id"]: q["split"] for q in questions}
    human = read_rows(draft / "human_review.csv", HUMAN_HEADER)
    require([r["question_id"] for r in human] == list(by_split), "Review rows do not match")
    for row in human:
        require(row["split"] == by_split[row["question_id"]], "Review split mismatch")
        require(row["status"] == "approved", "Human review is incomplete")
        annotator, reviewer = row["annotator"].strip(), row["reviewer"].strip()
        require(bool(annotator) and bool(reviewer), "Approved review needs two people")
        require(annotator.casefold() != reviewer.casefold(), "Annotator and reviewer must differ")

    sheets = [read_rows(draft / name, PERSONAL_HEADER) for name in REVIEW_FILES[1:]]
    codes = []
    for rows in sheets:
        require([r["question_id"] for r in rows] == list(by_split), "Review rows do not match")
        sheet_codes = {r["reviewer"].strip() for r in rows if r["status"] != "pending"}
        require(len(sheet_codes) == 1 and "" not in sheet_codes, "One reviewer code per sheet")
        codes.append(sheet_codes.pop().casefold())
    require(codes[0] != codes[1], "Personal sheets need different reviewers")

    rewrites = {}
    for row_a, row_b in zip(*sheets, strict=True):
        text_a, text_b = row_a["rewritten_question"].strip(), row_b["rewritten_question"].strip()
        require(not (text_a and text_b) or text_a == text_b, "Reviewer rewrites disagree")
        if text_a or text_b:
            rewrites[row_a["question_id"]] = text_a or text_b
    require(len(rewrites) >= MIN_REWRITES, f"Need at least {MIN_REWRITES} human rewrites")
    return rewrites


def apply_review(questions, rewrites, overrides):
    require(set(overrides) <= set(rewrites), "Answer override needs an accepted rewrite")
    reviewed = []
    for source in questions:
        question = dict(source)
        if question["id"] in rewrites:
            question["draft_question"] = question["question"]
            question["question"] = rewrites[question["id"]]
        if question["id"] in overrides:
            override = overrides[question["id"]]
            require(set(override) == {"expected_answer", "reason"}, "Bad answer override")
            require(bool(override["reason"].strip()), "Answer override needs a reason")
            question["draft_expected_answer"] = question["expected_answer"]
            question["expected_answer"] = override["expected_answer"]
        reviewed.append(question)
    return reviewed


def compile_snapshot(draft: Path) -> tuple[dict[str, bytes], dict]:
    draft_manifest = check_draft(draft)
    questions_bytes = (draft / "questions.jsonl").read_bytes()
    questions = [json.loads(line) for line in questions_bytes.decode("utf-8").splitlines()]
    rewrites = check_reviews(draft, questions)
    overrides = json.loads((draft / "answer_overrides.json").read_text(encoding="utf-8"))
    reviewed = apply_review(questions, rewrites, overrides)
    blocks = json.loads((draft / "source_blocks.json").read_text(encoding="utf-8"))
    validate_questions(reviewed, blocks, draft_manifest["documents"])

    files = {
        entry["path"]: safe_path(draft, entry["path"]).read_bytes()
        for entry in draft_manifest["documents"]
    }
    for name in CARRIED_FILES + REVIEW_FILES + EXTRA_FILES:
        files[name] = safe_path(draft, name).read_bytes()
    files["questions.jsonl"] = "".join(
        json.dumps(q, ensure_ascii=False) + "\n" for q in reviewed
    ).encode("utf-8")
    manifest = {
        "dataset_version": "reviewed-v2",
        "synthetic": True,
        "label_status": "human_signoff_ai_prereviewed",
        "review_basis": REVIEW_BASIS,
        "parent_dataset_version": draft_manifest["dataset_version"],
        "parent_manifest_sha256": digest((draft / "corpus_manifest.json").read_bytes()),
        # mapping.json keeps the draft questions hash: gold spans and chunk mapping are
        # unchanged, only question text and one answer differ.
        "draft_questions_sha256": digest(questions_bytes),
        "question_count": len(reviewed),
        "slices": dict(sorted(Counter(q["slice"] for q in reviewed).items())),
        "splits": dict(Counter(q["split"] for q in reviewed)),
        "rewritten_question_ids": sorted(rewrites),
        "answer_override_ids": sorted(overrides),
        "excluded_from_primary_score": {
            name: {
                "reason": reason,
                "question_ids": sorted(q["id"] for q in reviewed if q["slice"] == name),
            }
            for name, reason in EXCLUDED_SLICES.items()
        },
        "documents": draft_manifest["documents"],
        "artifact_sha256": {name: digest(data) for name, data in sorted(files.items())},
    }
    return files, manifest


def verify_snapshot(output: Path) -> dict:
    manifest = json.loads((output / "corpus_manifest.json").read_text(encoding="utf-8"))
    require(manifest.get("label_status") == "human_signoff_ai_prereviewed", "Not reviewed-v2")
    for name, expected in manifest["artifact_sha256"].items():
        path = safe_path(output, name)
        require(
            path.is_file() and digest(path.read_bytes()) == expected, f"Snapshot changed: {name}"
        )
    return manifest


def summary(manifest: dict) -> dict:
    keys = ("dataset_version", "label_status", "question_count", "splits")
    result = {key: manifest[key] for key in keys}
    result["rewritten"] = len(manifest["rewritten_question_ids"])
    result["excluded_from_primary_score"] = {
        name: len(item["question_ids"])
        for name, item in manifest["excluded_from_primary_score"].items()
    }
    return result


def publish(draft: Path = DRAFT, output: Path = OUTPUT) -> dict:
    require(not output.resolve().is_relative_to(draft.resolve()), "Output must be outside draft")
    files, manifest = compile_snapshot(draft)
    if output.exists():
        # Snapshots are immutable: a rerun may only confirm the same content.
        old = verify_snapshot(output)
        expected = {key: value for key, value in old.items() if key != "published_at"}
        require(expected == manifest, "Existing reviewed-v2 snapshot differs; use a new version")
        return summary(old)
    manifest["published_at"] = datetime.now(UTC).isoformat()
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.parent / f".{output.name}.staging-{uuid.uuid4().hex}"
    staging.mkdir()
    try:
        for name, data in files.items():
            path = safe_path(staging, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (staging / "corpus_manifest.json").write_bytes(json_bytes(manifest))
        verify_snapshot(staging)
        staging.rename(output)
    finally:
        if staging.exists():
            require(
                staging.resolve().parent == output.parent.resolve(),
                "Refusing cleanup outside the snapshot parent",
            )
            shutil.rmtree(staging)
    return summary(manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, default=DRAFT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(publish(args.draft, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
