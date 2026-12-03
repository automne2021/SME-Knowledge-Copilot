"""Compare two regression reports on the same dataset and split; print a markdown table.

python -B -m eval.compare eval/reports/<baseline> eval/reports/<candidate>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.regression import METRICS, fmt, read_json
from eval.validate_dataset import require

# A question improves/regresses when recall@5 changes; ties fall back to mrr@5.
PRIMARY, SECONDARY = "recall@5", "mrr@5"


def load_report(path: Path) -> dict:
    manifest = read_json(path / "manifest.json")
    require(manifest.get("status") == "completed", f"Report is not a clean run: {path.name}")
    rows = [
        json.loads(line)
        for line in (path / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    return {
        "name": path.name,
        "manifest": manifest,
        "metrics": read_json(path / "metrics.json"),
        "rows": rows,
    }


def compare(base: dict, candidate: dict) -> dict:
    for key in ("dataset_manifest_sha256", "split"):
        require(
            base["manifest"][key] == candidate["manifest"][key],
            f"Reports differ in {key}; comparison would be meaningless",
        )
    base_rows = {row["id"]: row for row in base["rows"]}
    cand_rows = {row["id"]: row for row in candidate["rows"]}
    require(set(base_rows) == set(cand_rows), "Reports scored different questions")

    def delta(a, b):
        return None if a is None or b is None else b - a

    slices = {}
    names = ["overall"] + sorted(
        set(base["metrics"]["slices"]) | set(candidate["metrics"]["slices"])
    )
    for name in names:
        a = base["metrics"]["overall"] if name == "overall" else base["metrics"]["slices"].get(name)
        b = (
            candidate["metrics"]["overall"]
            if name == "overall"
            else candidate["metrics"]["slices"].get(name)
        )
        require(a is not None and b is not None, f"Slice missing in one report: {name}")
        slices[name] = {
            "answerable": a["answerable"],
            **{m: {"base": a[m], "candidate": b[m], "delta": delta(a[m], b[m])} for m in METRICS},
        }
    improved, regressed = [], []
    for qid in sorted(base_rows):
        a, b = base_rows[qid]["scores"], cand_rows[qid]["scores"]
        if a[PRIMARY] is None:
            continue
        key_a, key_b = (a[PRIMARY], a[SECONDARY]), (b[PRIMARY], b[SECONDARY])
        entry = {"id": qid, "slice": base_rows[qid]["slice"], "base": key_a, "candidate": key_b}
        if key_b > key_a:
            improved.append(entry)
        elif key_b < key_a:
            regressed.append(entry)
    return {"slices": slices, "improved": improved, "regressed": regressed}


def to_markdown(base: dict, candidate: dict, result: dict) -> str:
    lines = [
        f"# So sánh `{base['name']}` → `{candidate['name']}`",
        "",
        f"Split `{base['manifest']['split']}`; cấu hình `{base['manifest']['config_id']}` → "
        f"`{candidate['manifest']['config_id']}`.",
        "",
        "| Slice | Có đáp án | " + " | ".join(f"Δ {m}" for m in METRICS) + " |",
        "|---|---:|" + "---:|" * len(METRICS),
    ]
    for name, block in result["slices"].items():
        cells = []
        for m in METRICS:
            d = block[m]["delta"]
            cells.append("—" if d is None else f"{d:+.3f}")
        lines.append(f"| {name} | {block['answerable']} | " + " | ".join(cells) + " |")

    def listing(title, entries):
        lines.extend(["", f"**{title} ({len(entries)}):**"])
        for e in entries:
            lines.append(
                f"- {e['id']} ({e['slice']}): R@5 {fmt(e['base'][0])} → {fmt(e['candidate'][0])}, "
                f"MRR@5 {fmt(e['base'][1])} → {fmt(e['candidate'][1])}"
            )

    listing("Tốt lên", result["improved"])
    listing("Kém đi", result["regressed"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    base, candidate = load_report(args.base), load_report(args.candidate)
    print(to_markdown(base, candidate, compare(base, candidate)))


if __name__ == "__main__":
    main()
