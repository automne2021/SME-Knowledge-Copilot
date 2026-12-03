"""reviewed-v2 publisher: applies the recorded sign-off, fails closed, never edits the draft."""

import csv
import io
import json
import shutil

import pytest

from eval import publish_questions_v2 as publisher


@pytest.fixture
def draft(tmp_path):
    copy = tmp_path / "draft-v2"
    shutil.copytree(publisher.DRAFT, copy)
    return copy


def snapshot_hashes(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def edit_csv(path, change):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    change(rows)
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(out.getvalue(), encoding="utf-8", newline="")


def load(output, name="questions.jsonl"):
    return [json.loads(line) for line in (output / name).read_text(encoding="utf-8").splitlines()]


def test_publish_applies_rewrites_override_and_scan_exclusion(draft, tmp_path):
    before = snapshot_hashes(draft)
    output = tmp_path / "snapshots" / "reviewed-v2"
    result = publisher.publish(draft, output)
    assert result["question_count"] == 72
    assert result["rewritten"] == 24
    assert result["excluded_from_primary_score"] == {"scan": 8}
    manifest = json.loads((output / "corpus_manifest.json").read_text(encoding="utf-8"))
    assert manifest["label_status"] == "human_signoff_ai_prereviewed"
    assert manifest["review_basis"] == publisher.REVIEW_BASIS
    assert manifest["excluded_from_primary_score"]["scan"]["question_ids"] == [
        f"v2q0{n}" for n in range(57, 65)
    ]
    questions = {q["id"]: q for q in load(output)}
    assert questions["v2q020"]["question"] == "Kiểm kê lệch 3% thì phải lập biểu mẫu nào?"
    assert questions["v2q020"]["expected_answer"].startswith("Lập biên bản BM-KHO-07")
    draft_questions = {q["id"]: q for q in load(draft)}
    assert (
        questions["v2q020"]["draft_expected_answer"] == draft_questions["v2q020"]["expected_answer"]
    )
    assert sum("draft_question" in q for q in questions.values()) == 24
    unchanged = questions["v2q002"]
    assert "draft_question" not in unchanged and "draft_expected_answer" not in unchanged
    # Gold evidence is carried over untouched.
    assert all(
        questions[i]["gold_evidence"] == draft_questions[i]["gold_evidence"] for i in questions
    )
    assert snapshot_hashes(draft) == before
    publisher.verify_snapshot(output)


def test_republish_is_idempotent_and_snapshot_is_immutable(draft, tmp_path):
    output = tmp_path / "reviewed-v2"
    publisher.publish(draft, output)
    published = snapshot_hashes(output)
    publisher.publish(draft, output)
    assert snapshot_hashes(output) == published
    (output / "questions.jsonl").write_bytes(b"{}\n")
    with pytest.raises(ValueError, match="Snapshot changed"):
        publisher.publish(draft, output)


def test_changed_review_cannot_overwrite_existing_snapshot(draft, tmp_path):
    output = tmp_path / "reviewed-v2"
    publisher.publish(draft, output)

    def note(rows):
        rows[0]["notes"] = "late change"

    edit_csv(draft / "human_review.csv", note)
    with pytest.raises(ValueError, match="snapshot differs"):
        publisher.publish(draft, output)


def test_tampered_draft_artifact_is_refused(draft, tmp_path):
    path = draft / "source_blocks.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Draft artifact changed: source_blocks.json"):
        publisher.publish(draft, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "name,change,message",
    [
        ("human_review.csv", lambda rows: rows[3].update(status="pending"), "incomplete"),
        (
            "human_review.csv",
            lambda rows: rows[0].update(annotator="nhan", reviewer="NHAN"),
            "must differ",
        ),
        ("human_review.csv", lambda rows: rows[0].update(reviewer=""), "two people"),
        (
            "reviewer-b.csv",
            lambda rows: [r.update(reviewer="nhan") for r in rows],
            "different reviewers",
        ),
        (
            "reviewer-b.csv",
            lambda rows: rows[0].update(rewritten_question="Một cách hỏi khác?"),
            "rewrites disagree",
        ),
    ],
)
def test_invalid_signoff_fails_closed(draft, tmp_path, name, change, message):
    edit_csv(draft / name, change)
    with pytest.raises(ValueError, match=message):
        publisher.publish(draft, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_too_few_human_rewrites_is_refused(draft, tmp_path):
    def clear(rows):
        kept = 0
        for row in rows:
            if row["rewritten_question"] and kept >= publisher.MIN_REWRITES - 1:
                row["rewritten_question"] = ""
            elif row["rewritten_question"]:
                kept += 1

    edit_csv(draft / "reviewer-a.csv", clear)
    edit_csv(draft / "reviewer-b.csv", clear)
    with pytest.raises(ValueError, match="at least 22"):
        publisher.publish(draft, tmp_path / "out")


def test_answer_override_requires_an_accepted_rewrite(draft, tmp_path):
    overrides = {"v2q002": {"expected_answer": "Khác.", "reason": "no rewrite"}}
    (draft / "answer_overrides.json").write_text(json.dumps(overrides), encoding="utf-8")
    with pytest.raises(ValueError, match="needs an accepted rewrite"):
        publisher.publish(draft, tmp_path / "out")


def test_output_inside_draft_is_refused(draft):
    with pytest.raises(ValueError, match="outside draft"):
        publisher.publish(draft, draft / "published")


def test_checked_in_snapshot_matches_checked_in_draft():
    assert publisher.OUTPUT.is_dir(), "Run python -m eval.publish_questions_v2 first"
    result = publisher.publish(publisher.DRAFT, publisher.OUTPUT)
    assert result["dataset_version"] == "reviewed-v2"
