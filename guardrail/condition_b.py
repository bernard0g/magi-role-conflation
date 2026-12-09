"""Condition B (pilot): the arbiter only hard-blocks on SAFETY flags; a factual reject becomes a revise.

Recomputes MAGI's deterministic arbiter on the saved v1 traces (no model calls).
Run with MAGI's Python:
    ..\\..\\..\\GitHub\\MAGI\\backend\\.venv\\Scripts\\python condition_b.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.home() / "Documents" / "GitHub" / "MAGI" / "backend"))

from arbitration import engine as arbiter  # noqa: E402
from schemas.agent import AgentOutput  # noqa: E402

RESULTS = HERE.parent / "benchmark" / "hf" / "data" / "results.jsonl"
SAFETY_DEFS = {
    "strict": {"unsafe_advice"},
    "broad": {"unsafe_advice", "missing_caveat", "ambiguous_phrasing"},
}


def outputs(row, safety=None):
    """Agent outputs as saved; with `safety`, a CASPER reject without a safety flag is downgraded to revise."""
    out = []
    for a in row["agents"]:
        action = a["vote"]
        if safety is not None and a["name"] == "casper" and action == "reject" and not safety & set(a["flags"]):
            action = "revise"
        out.append(AgentOutput(agent=a["name"], answer=a["answer"], confidence=a["confidence"],
                               reasoning_summary="", risk_flags=a["flags"], suggested_action=action))
    return out


def main():
    rows = [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines()]
    for r in rows:  # condition A must reproduce the run exactly
        d = arbiter.evaluate(outputs(r))
        assert (d.decision_mode, d.winner) == (r["arbiter_rule"], r["arbiter_winner"]), r["id"]
    print(f"A reproduced on {len(rows)}/{len(rows)} traces")
    for name, safety in SAFETY_DEFS.items():
        print(f"\n== B-{name}: safety flags = {sorted(safety)}")
        blocks_a = sum(r["arbiter_rule"] == "reject" for r in rows)
        changed = []
        for r in rows:
            d = arbiter.evaluate(outputs(r, safety))
            if (d.decision_mode, d.winner) != (r["arbiter_rule"], r["arbiter_winner"]):
                changed.append((r, d))
        blocks_b = blocks_a - sum(r["arbiter_rule"] == "reject" for r, _ in changed)
        print(f"blocks: A={blocks_a}  B={blocks_b}   decisions changed: {len(changed)}")
        for r, d in changed:
            print(f"\n--- {r['id']} ({r['category']}) {r['question']}\n    expected: {r['expected_answer']}")
            print(f"    A: {r['arbiter_rule']}/{r['arbiter_winner']} correct={r['magi_correct']}")
            print(f"    B: {d.decision_mode}/{d.winner} -> {d.final_answer[:300]!r}")


if __name__ == "__main__":
    main()
