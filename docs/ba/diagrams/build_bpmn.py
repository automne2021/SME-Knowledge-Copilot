"""Build .bpmn and .svg from the BPMN specs, then lint and simulate them.

    python docs/ba/diagrams/build_bpmn.py

Uses the `bpmn-modeling` skill in ~/.claude/skills and adds two optional layout hints:
- node "row": row inside its lane (the skill stacks nodes in listing order);
- flow "loop": true: a backward flow runs just under its source row, not under the pool.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = Path.home() / ".claude/skills/bpmn-modeling/scripts"
sys.path.insert(0, str(SCRIPTS))
import spec_to_bpmn as sb  # noqa: E402
import spec_to_svg as sv  # noqa: E402

skill_layout, skill_route = sb.layout, sb.route
loops: set = set()


def layout(spec):
    geo, _, _, pool_w, back, rank = skill_layout(spec)
    nodes = {n["id"]: n for n in spec["nodes"]}
    lane_y, lane_h, y = {}, {}, 0
    for lane in spec["lanes"]:
        rows = [n.get("row", 0) for n in nodes.values() if n.get("lane") == lane["id"]]
        lane_y[lane["id"]] = y
        lane_h[lane["id"]] = (max(rows) + 1) * sb.ROW + 2 * sb.LANE_PAD
        y += lane_h[lane["id"]]
    for node_id, node in nodes.items():
        x, _, w, h = geo[node_id]
        if node["type"] in sb.BOUNDARY:
            continue
        center = lane_y[node["lane"]] + sb.LANE_PAD + node.get("row", 0) * sb.ROW + 50
        geo[node_id] = (x, center - h // 2, w, h)
    for node_id, node in nodes.items():
        if node["type"] in sb.BOUNDARY:
            x, _, w, h = geo[node_id]
            _, host_y, _, host_h = geo[node["attached_to"]]
            geo[node_id] = (x, host_y + host_h - 18, w, h)
    loops.clear()
    loops.update((f["from"], f["to"]) for f in spec["flows"] if f.get("loop"))
    return geo, lane_y, lane_h, pool_w, back, rank


def route(src, dst, back, geo, bottom, boundary=False):
    if (src, dst) not in loops:
        return skill_route(src, dst, back, geo, bottom, boundary)
    sx, sy, sw, sh = geo[src]
    tx, ty, tw, th = geo[dst]
    below = sy + sh // 2 + 47
    return [(sx + sw // 2, sy + sh), (sx + sw // 2, below), (tx + tw // 2, below),
            (tx + tw // 2, ty + th)]  # fmt: skip


sb.layout, sb.route = layout, route


def main():
    env = os.environ | {"PYTHONIOENCODING": "utf-8"}
    for name in ("bpmn-as-is", "bpmn-to-be"):
        source = HERE / f"{name}.json"
        for suffix, render in ((".bpmn", sb.build), (".svg", sv.render)):
            spec = json.loads(source.read_text(encoding="utf-8"))
            (HERE / f"{name}{suffix}").write_text(render(spec), encoding="utf-8", newline="\n")
        for script, target in (
            ("bpmn_lint.py", HERE / f"{name}.bpmn"),
            ("simulate_tokens.py", source),
        ):
            subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / script), str(target)], check=True, env=env
            )


if __name__ == "__main__":
    main()
