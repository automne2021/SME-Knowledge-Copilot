"""Answering v2 runner: plan/approval/scoring units plus real PostgreSQL/Qdrant passes.

The integration passes use a labelled fake embedder and a fake provider: they prove the
harness, ledger and cleanup, NOT answer quality. No Gemini call is made here.
"""

import json
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.core.errors import AppError
from eval import answering_v2 as av
from eval.final_budget import fingerprint
from eval.tests.test_regression_sql import fake_runtime
from tests.test_answering import FakeProvider, output

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "eval/snapshots/reviewed-v2"
HYBRID = ROOT / "eval/configs/answering-v2-hybrid.json"
DENSE = ROOT / "eval/configs/answering-v2-dense.json"


def approval_for(plan, **change):
    return {
        "plan_sha256": fingerprint(plan),
        "free_tier_confirmed": True,
        "quota_confirmed": True,
        "budget_usd": 0,
        "approved_by": "test",
    } | change


def test_plan_counts_scored_questions_and_caps():
    plan = av.build_plan(HYBRID, DATASET, "test2")
    assert len(plan["question_ids"]) == 39 and len(plan["excluded_questions"]) == 4
    # M1 bound (one repair per question) plus 5 run-wide overload retries per action.
    assert plan["caps"] == {"generateContent": 83, "countTokens": 278}
    assert plan["per_question_caps"] == {"generateContent": 2, "countTokens": 7}
    assert plan["retry_batch_caps"] == {"generateContent": 5, "countTokens": 5}
    assert plan["overload_retry"]["reason"] == "overloaded"
    assert plan["retrieval_mode"] == "hybrid" and plan["budget_usd"] == 0
    dense = av.build_plan(DENSE, DATASET, "dev2")
    assert len(dense["question_ids"]) == 25 and dense["retrieval_mode"] == "dense"
    assert fingerprint(dense) != fingerprint(plan)


@pytest.mark.parametrize("config", [DENSE, HYBRID])
@pytest.mark.parametrize("split", ["test2", "dev2"])
def test_full_size_plan_grant_is_accepted_by_the_ledger(tmp_path, config, split):
    # The 4-question live runs cannot see this: caps must also add up for the whole split.
    plan = av.build_plan(config, DATASET, split)
    grant = av.build_grant("full-size", plan, plan["question_ids"])
    ledger = av.RequestLedger.create(tmp_path / "requests.sqlite", grant)
    for action, cap in plan["caps"].items():
        assert sum(batch[action] for batch in ledger.grant["batches"].values()) == cap


@pytest.mark.parametrize(
    "change,message",
    [
        ({"plan_sha256": "0" * 64}, "does not match"),
        ({"free_tier_confirmed": False}, "free tier"),
        ({"quota_confirmed": "yes"}, "free tier"),
        ({"budget_usd": 1}, "0 USD"),
        ({"approved_by": " "}, "approved_by"),
    ],
)
def test_approval_is_pinned_to_plan_and_day_confirmation(change, message):
    plan = av.build_plan(DENSE, DATASET, "dev2")
    av.check_approval(approval_for(plan), plan)
    with pytest.raises(ValueError, match=message):
        av.check_approval(approval_for(plan, **change), plan)


GROUPS = {"g1": [[{"block_id": "b", "char_start": 0, "char_end": 10}]]}
SPANS = {"c1": [{"block_id": "b", "char_start": 0, "char_end": 10}], "c2": []}


def test_scores_grounded_answer_with_gold_citation():
    q = {"expected_answer_status": "grounded"}
    data = {"answer_status": "grounded", "citations": [{"chunk_id": "c1"}]}
    scores = av.score_answer(q, data, GROUPS, SPANS)
    assert scores["status_match"] == 1 and scores["false_abstention"] == 0
    assert scores["citation_recall"] == 1 and scores["citations_valid"] == 1
    assert scores["correct_abstention"] is None


def test_scores_wrong_citation_false_abstention_and_failure():
    q = {"expected_answer_status": "grounded"}
    off_gold = av.score_answer(
        q, {"answer_status": "partial", "citations": [{"chunk_id": "c2"}]}, GROUPS, SPANS
    )
    assert off_gold["status_match"] == 0 and off_gold["citation_recall"] == 0
    unknown = av.score_answer(
        q, {"answer_status": "grounded", "citations": [{"chunk_id": "zz"}]}, GROUPS, SPANS
    )
    assert unknown["citations_valid"] == 0
    abstain = av.score_answer(
        q, {"answer_status": "insufficient_evidence", "citations": []}, GROUPS, SPANS
    )
    assert abstain["false_abstention"] == 1 and abstain["citation_hit"] == 0
    failed = av.score_answer(q, None, GROUPS, SPANS)
    assert failed["status_match"] == 0 and failed["citation_recall"] == 0  # zero, not dropped


def test_unanswerable_abstention_scores():
    q = {"expected_answer_status": "insufficient_evidence"}
    right = av.score_answer(q, {"answer_status": "insufficient_evidence"}, {}, SPANS)
    wrong = av.score_answer(q, {"answer_status": "grounded", "citations": []}, {}, SPANS)
    assert right["correct_abstention"] == 1 and wrong["correct_abstention"] == 0
    assert (
        right["citation_recall"] is None
        and av.score_answer(q, None, {}, SPANS)["correct_abstention"] == 0
    )


def row(qid, status="grounded", recall=1.0, ok=True, slice_name="text"):
    return {
        "id": qid,
        "slice": slice_name,
        "question": "q",
        "expected_answer": "a",
        "expected_answer_status": "grounded",
        "status": "completed" if ok else "failed",
        "latency_ms": 10.0,
        "answer_status": status,
        "answer": "x",
        "scores": {
            "status_match": int(status == "grounded"),
            "correct_abstention": None,
            "false_abstention": int(status == "insufficient_evidence"),
            "citations_valid": 1,
            "citation_recall": recall,
            "citation_hit": int(recall > 0),
        },
    }


def run_record(rows, mode, split="test2"):
    manifest = {
        "dataset_manifest_sha256": "h",
        "split": split,
        "prompt_version": "p",
        "llm_model": "m",
        "retrieval_mode": mode,
    }
    return {"name": mode, "manifest": manifest, "rows": rows, "metrics": av.aggregate(rows)}


def test_compare_lists_only_differing_questions_and_sheet_is_write_once(tmp_path):
    base = run_record([row("q1"), row("q2"), row("q3", recall=0.5)], "dense")
    cand = run_record(
        [row("q1"), row("q2", status="insufficient_evidence", recall=0), row("q3")], "hybrid"
    )
    result = av.compare_runs(base, cand)
    assert result["differing"] == ["q2", "q3"]
    sheet = tmp_path / "sheet.csv"
    assert av.write_sheet(sheet, result) == 2
    text = sheet.read_text(encoding="utf-8-sig")
    assert "base_correct" in text and "q2" in text and "q1" not in text.splitlines()[1]
    with pytest.raises(FileExistsError):
        av.write_sheet(sheet, result)
    assert "Câu khác nhau (cần người chấm): 2" in av.compare_markdown(base, cand, result)
    with pytest.raises(ValueError, match="split"):
        av.compare_runs(base, run_record([row("q1")], "hybrid", split="dev2"))


QUESTIONS = ["v2q008", "v2q041", "v2q049", "v2q054"]


def live(tmp_path, provider, config=HYBRID, sleeps=None):
    plan = av.build_plan(config, DATASET, "dev2")
    return av.run(
        config,
        DATASET,
        "dev2",
        approval_for(plan),
        output_root=tmp_path,
        runtime_factory=fake_runtime,
        provider_factory=lambda settings: provider,
        provider_kind="fake-test-provider",
        pace=False,
        check_frozen=False,
        question_ids=QUESTIONS,
        document_ids={"D09", "D11"},
        retry_sleep=(sleeps.append if sleeps is not None else lambda seconds: None),
    )


def test_hybrid_chat_run_reserves_every_call_and_cleans_up(tmp_path):
    provider = FakeProvider([output("grounded", ["E1"])])
    out = live(tmp_path, provider)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["cleanup_completed"]
    assert manifest["retrieval_mode"] == "hybrid" and manifest["provider_kind"] != "native_gemini"
    used = manifest["ledger"]["total"]
    assert used["generateContent"] == len(provider.calls) == len(QUESTIONS)
    assert used["countTokens"] == len(provider.counts) <= 7 * len(QUESTIONS)
    rows = [json.loads(x) for x in (out / "per_question.jsonl").open(encoding="utf-8")]
    assert [r["id"] for r in rows] == QUESTIONS
    assert all(r["status"] == "completed" and r["scores"]["citations_valid"] for r in rows)
    unanswerable = next(r for r in rows if r["id"] == "v2q041")
    assert unanswerable["scores"]["correct_abstention"] == 0  # the fake always answers
    assert (out / "summary.md").exists() and (out / "requests.sqlite").exists()
    assert get_settings().lexical_index_enabled is False
    assert not (ROOT / "backend/.cache/regression" / out.name[-8:]).exists()


def test_provider_failure_stops_the_run_and_is_not_abstention(tmp_path):
    provider = FakeProvider([AppError(503, "model_unavailable", "fake outage")])
    out = live(tmp_path, provider, config=DENSE)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "stopped_on_error" and manifest["cleanup_completed"]
    assert manifest["stopped_after"] == QUESTIONS[0]
    assert manifest["not_asked"] == QUESTIONS[1:]
    rows = [json.loads(x) for x in (out / "per_question.jsonl").open(encoding="utf-8")]
    assert len(rows) == 1 and rows[0]["status"] == "failed"
    assert rows[0]["scores"]["status_match"] == 0 and "answer_status" not in rows[0]
    with pytest.raises(ValueError, match="did not finish"):
        av.load_run(out)


def test_run_refuses_without_matching_approval(tmp_path):
    plan = av.build_plan(DENSE, DATASET, "dev2")
    with pytest.raises(ValueError, match="does not match"):
        av.run(
            DENSE,
            DATASET,
            "test2",  # approval was for dev2
            approval_for(plan),
            output_root=tmp_path,
            runtime_factory=fake_runtime,
            provider_factory=lambda settings: FakeProvider(),
            pace=False,
            check_frozen=False,
        )
    assert not any(tmp_path.iterdir())  # nothing created before the gate


# ---------------------------------------------------------------- overload retry (K-134)


def overloaded():
    return AppError(503, "model_unavailable", "fake overload", {"reason": "overloaded"})


class Flaky:
    """Raises the queued errors in order, then answers; counts every call."""

    def __init__(self, *errors):
        self.errors, self.calls = list(errors), []

    def _call(self, name):
        self.calls.append(name)
        if self.errors:
            raise self.errors.pop(0)
        return "ok"

    def generate(self, payload, deadline):
        return self._call("generate")

    def count_tokens(self, payload, deadline):
        return self._call("count_tokens")


def retry_state(**change):
    return {"query_id": "q1", "question_left": 1, "run_left": 5, "log": []} | change


def wrap(provider, state, sleeps, now=0.0):
    return av.OverloadRetry(provider, provider, state, sleep=sleeps.append, clock=lambda: now)


@pytest.mark.parametrize("method", ["generate", "count_tokens"])
def test_overload_is_retried_once_after_the_wait(method):
    provider, state, sleeps = Flaky(overloaded()), retry_state(), []
    assert getattr(wrap(provider, state, sleeps), method)({}, deadline=100.0) == "ok"
    assert provider.calls == [method, method] and sleeps == [30]
    assert (state["question_left"], state["run_left"]) == (0, 4)
    assert state["log"] == [{"query_id": "q1", "method": method}]


def test_second_overload_fails_without_a_third_call():
    provider, state, sleeps = Flaky(overloaded(), overloaded()), retry_state(), []
    with pytest.raises(AppError):
        wrap(provider, state, sleeps).generate({}, deadline=100.0)
    assert len(provider.calls) == 2 and sleeps == [30]


@pytest.mark.parametrize(
    "error,state,deadline",
    [
        # Quota, rejected and outage-without-reason are never retried.
        (AppError(503, "model_unavailable", "q", {"reason": "quota"}), retry_state(), 100.0),
        (AppError(503, "model_unavailable", "r", {"reason": "rejected"}), retry_state(), 100.0),
        (AppError(503, "model_unavailable", "no reason"), retry_state(), 100.0),
        (AppError(504, "model_timeout", "t"), retry_state(), 100.0),
        # Allowance spent for the question or for the whole run.
        (overloaded(), retry_state(question_left=0), 100.0),
        (overloaded(), retry_state(run_left=0), 100.0),
        # Not enough deadline left for the 30 s wait plus 20 s of work.
        (overloaded(), retry_state(), 50.0),
    ],
)
def test_overload_retry_refuses_other_errors_spent_allowance_and_tight_deadline(
    error, state, deadline
):
    provider, sleeps = Flaky(error), []
    with pytest.raises(AppError):
        wrap(provider, state, sleeps).generate({}, deadline=deadline)
    assert len(provider.calls) == 1 and sleeps == [] and state["log"] == []


def test_live_run_recovers_from_one_overload_and_reserves_the_retry(tmp_path):
    provider = FakeProvider([overloaded(), output("grounded", ["E1"])])
    sleeps = []
    out = live(tmp_path, provider, config=DENSE, sleeps=sleeps)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["cleanup_completed"]
    assert sleeps == [30] and len(manifest["overload_retries"]) == 1
    # The retry went through the guard: one extra generateContent in the ledger.
    assert manifest["ledger"]["total"]["generateContent"] == len(provider.calls)
    assert len(provider.calls) == len(QUESTIONS) + 1
    assert manifest["ledger"]["batches"][av.RETRY_BATCH]["generateContent"] == 1
    rows = [json.loads(x) for x in (out / "per_question.jsonl").open(encoding="utf-8")]
    assert [r["overload_retries"] for r in rows] == [1, 0, 0, 0]
    assert all(r["status"] == "completed" for r in rows)
    assert "overload retries: 1" in (out / "summary.md").read_text(encoding="utf-8")


def test_live_run_still_stops_when_the_retry_fails_too(tmp_path):
    provider = FakeProvider([overloaded()])  # every generate call is overloaded
    sleeps = []
    out = live(tmp_path, provider, config=DENSE, sleeps=sleeps)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "stopped_on_error" and manifest["cleanup_completed"]
    assert manifest["stopped_after"] == QUESTIONS[0] and manifest["not_asked"] == QUESTIONS[1:]
    assert sleeps == [30] and len(provider.calls) == 2
    rows = [json.loads(x) for x in (out / "per_question.jsonl").open(encoding="utf-8")]
    assert rows[0]["status"] == "failed" and rows[0]["overload_retries"] == 1
