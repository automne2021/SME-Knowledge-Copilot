"""Offline regression/compare logic: selection, v2 mapping adapter, metrics, comparison."""

import json
import math

import pytest

from eval import compare as cmp
from eval import regression as rg

DATASET = rg.ROOT / "eval/snapshots/reviewed-v2"


@pytest.fixture(scope="module")
def snapshot():
    return rg.load_snapshot(DATASET)


def test_dev2_selection_excludes_scan_and_keeps_the_rest(snapshot):
    scored, excluded = rg.select_questions(snapshot["questions"], snapshot["manifest"], "dev2")
    assert len(scored) + len(excluded) == 29
    assert {e["reason"] for e in excluded} == {"pending_ocr"}
    assert {e["id"] for e in excluded} == {"v2q061", "v2q062", "v2q063", "v2q064"}
    assert all(q["slice"] != "scan" and q["split"] == "dev2" for q in scored)
    with pytest.raises(ValueError, match="outside split"):
        rg.select_questions(snapshot["questions"], snapshot["manifest"], "dev2", ["v2q001"])


def test_loader_mapping_shapes_v2_like_the_v1_canonical_mapping(snapshot):
    scored, _ = rg.select_questions(snapshot["questions"], snapshot["manifest"], "dev2")
    shaped = rg.loader_mapping(snapshot["manifest"], snapshot["mapping"], scored)
    assert set(shaped["documents"]) == {f"D{n:02d}" for n in range(1, 13)}
    assert all(set(doc) == {"sha256", "blocks", "chunks"} for doc in shaped["documents"].values())
    by_id = {q["id"]: q for q in scored}
    for item in shaped["questions"]:
        gold = by_id[item["id"]]["gold_evidence"]
        assert [e["quote"] for e in item["evidence"]] == [g["quote"] for g in gold]
        assert all(e["parser_spans"] for e in item["evidence"])


def test_scan_evidence_cannot_be_scored(snapshot):
    scan = [q for q in snapshot["questions"] if q["slice"] == "scan"][:1]
    with pytest.raises(ValueError, match="must be mapped"):
        rg.loader_mapping(snapshot["manifest"], snapshot["mapping"], scan)


def test_snapshot_tampering_is_detected(tmp_path):
    import shutil

    copy = tmp_path / "reviewed-v2"
    shutil.copytree(DATASET, copy)
    (copy / "questions.jsonl").write_bytes(b"{}\n")
    with pytest.raises(ValueError, match="Snapshot changed"):
        rg.load_snapshot(copy)


def test_ndcg_matches_hand_computed_values():
    value = rg.ndcg_at_k({"a", "b"}, [{"a"}, set(), {"b"}], 5)
    assert value == pytest.approx((1 + 1 / 2) / (1 + 1 / math.log2(3)))
    assert rg.ndcg_at_k({"a"}, [{"a"}], 5) == 1
    assert rg.ndcg_at_k({"a"}, [set()] * 5 + [{"a"}], 5) == 0
    assert rg.ndcg_at_k(set(), [{"a"}], 5) is None


def row(qid, slice_name, groups, ranks, status="completed", latency=10.0, hits=3):
    data = {
        "id": qid,
        "slice": slice_name,
        "required_groups": groups,
        "ranked_group_hits": ranks,
        "status": status,
        "latency_ms": latency,
        "hit_count": hits,
    }
    data["scores"] = rg.question_scores(data)
    return data


def test_technical_failure_scores_zero_not_dropped():
    failed = row("q1", "text", ["g1"], [["g1"]], status="failed")
    assert failed["scores"]["recall@5"] == 0 and failed["scores"]["hit@5"] == 0


def test_aggregate_by_slice_keeps_denominators():
    rows = [
        row("q1", "text", ["g1"], [["g1"]], latency=10),
        row("q2", "text", ["g1", "g2"], [[], ["g1"]], latency=30),
        row("q3", "table", ["g3"], [[], [], [], [], [], ["g3"]], latency=20),
        row("q4", "unanswerable", [], [], latency=40),
    ]
    metrics = rg.aggregate_by_slice(rows)
    overall = metrics["overall"]
    assert (overall["questions"], overall["answerable"], overall["unanswerable"]) == (4, 3, 1)
    assert overall["unanswerable_with_hits"] == 1
    assert overall["recall@5"] == pytest.approx((1 + 0.5 + 0) / 3)
    assert overall["recall@1"] == pytest.approx(1 / 3)
    assert overall["latency_ms"] == {"p50": 25.0, "p95_nearest_rank": 40}
    assert metrics["slices"]["text"]["mrr@5"] == pytest.approx((1 + 0.5) / 2)
    assert metrics["slices"]["unanswerable"]["recall@5"] is None
    text = rg.summary_markdown(
        {
            "run_id": "r",
            "dataset": "d",
            "split": "dev2",
            "config_id": "c",
            "embedder": "fake",
            "llm_calls": 0,
            "status": "completed",
            "excluded_questions": [{"id": "x", "reason": "pending_ocr"}],
        },
        metrics,
    )
    assert "| **Tổng** | 4 | 3 |" in text and "pending_ocr" in text


def report(name, rows, dataset="h", split="dev2", status="completed"):
    return {
        "name": name,
        "manifest": {
            "dataset_manifest_sha256": dataset,
            "split": split,
            "config_id": name,
            "status": status,
        },
        "metrics": rg.aggregate_by_slice(rows),
        "rows": rows,
    }


def test_compare_lists_improved_and_regressed_questions():
    base = report("a", [row("q1", "text", ["g"], [[], ["g"]]), row("q2", "text", ["g"], [["g"]])])
    cand = report("b", [row("q1", "text", ["g"], [["g"]]), row("q2", "text", ["g"], [[]] * 6)])
    result = cmp.compare(base, cand)
    assert [e["id"] for e in result["improved"]] == ["q1"]
    assert [e["id"] for e in result["regressed"]] == ["q2"]
    assert result["slices"]["overall"]["recall@5"]["delta"] == pytest.approx(-0.5)
    text = cmp.to_markdown(base, cand, result)
    assert "Tốt lên (1)" in text and "Kém đi (1)" in text


@pytest.mark.parametrize(
    "change,message",
    [
        ({"dataset": "other"}, "dataset_manifest_sha256"),
        ({"split": "test2"}, "split"),
    ],
)
def test_compare_refuses_different_dataset_or_split(change, message):
    rows = [row("q1", "text", ["g"], [["g"]])]
    with pytest.raises(ValueError, match=message):
        cmp.compare(report("a", rows), report("b", rows, **change))


def test_compare_refuses_different_question_sets():
    with pytest.raises(ValueError, match="different questions"):
        cmp.compare(
            report("a", [row("q1", "text", ["g"], [["g"]])]),
            report("b", [row("q2", "text", ["g"], [["g"]])]),
        )


def test_load_report_rejects_unclean_runs(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"status": "failed"}), encoding="utf-8")
    with pytest.raises(ValueError, match="not a clean run"):
        cmp.load_report(tmp_path)
