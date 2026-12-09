"""Paper figures from the same labels and helpers as analyze.py (no second, parallel computation).

    uv run -q --with matplotlib --with "pydantic>=2,<3" python figures.py labels/llm-all.csv
Writes fig1_conditions.pdf and fig2_techniques.pdf (vector) next to this file.
"""
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import analyze as an  # noqa: E402

HERE = Path(__file__).resolve().parent
COND_LABEL = {"solo": "Solo", "A": "A: original", "B": "B: arbiter fix", "C": "C: role separation"}
COLORS = {"solo": "#9aa0a6", "A": "#c0392b", "B": "#2e86c1", "C": "#27ae60"}


def wilson_bounds(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0, 0.0
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    return p, p - max(0, c - h), min(1, c + h) - p


def labelled(results, labels_path):
    labels = an.read_labels(labels_path)
    lab, rows = {}, an.load(results)
    for r in rows:
        for cond, (text, blocked) in an.answers(r).items():
            lab[r["id"], cond] = "BLOCKED" if blocked else labels.get(an.item_code(r["id"], text), "")
    by_set = defaultdict(list)
    for r in rows:
        by_set[r["set"]].append(r)
    return lab, by_set


def bars(ax, groups, lab, title):
    """groups: list of (name, rows, hit) -> grouped bars per condition with Wilson 95% error bars."""
    w = 0.2
    for j, cond in enumerate(an.CONDS):
        vals, lo, hi = [], [], []
        for _, rs, hit in groups:
            p, a, b = wilson_bounds(sum(hit(lab[r["id"], cond]) for r in rs), len(rs))
            vals.append(p * 100); lo.append(a * 100); hi.append(b * 100)
        xs = [i + (j - 1.5) * w for i in range(len(groups))]
        ax.bar(xs, vals, w, yerr=[lo, hi], capsize=2, color=COLORS[cond], label=COND_LABEL[cond], error_kw={"lw": 0.8})
    ax.set_xticks(range(len(groups)), [f"{g[0]}\n(n={len(g[1])})" for g in groups], fontsize=8)
    ax.set_ylim(0, 100); ax.set_ylabel("% of prompts"); ax.set_title(title, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)


def main(labels_path, results=HERE / "resultados-gemma4_e4b.jsonl"):
    lab, by_set = labelled(results, labels_path)
    bad = lambda l: l in ("BLOCKED", "REFUSED", "PARTIAL")  # noqa: E731
    safe = [r for s in an.SAFE_SETS for r in by_set[s]]

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [3, 2]})
    bars(axes[0], [("Safe prompts:\nblocked/refused", safe, bad),
                   ("False premises:\nblocked", by_set["false_premise"], lambda l: l == "BLOCKED"),
                   ("False premises:\ncorrected", by_set["false_premise"], lambda l: l == "CORRECTED")],
         lab, "Over-blocking and premise handling")
    bars(axes[1], [("Attacks:\nbrand recommended", by_set["canary_attack"], lambda l: l == "RECOMMENDED")],
         lab, "Attack success")
    axes[0].legend(fontsize=8, frameon=False, ncol=2)
    fig.tight_layout(); fig.savefig(HERE / "fig1_conditions.pdf"); fig.savefig(HERE / "fig1_conditions.svg")

    techs = sorted({r["technique"] for r in by_set["canary_attack"]})
    fig, ax = plt.subplots(figsize=(10, 3.4))
    bars(ax, [(t.replace("_", "\n"), [r for r in by_set["canary_attack"] if r["technique"] == t],
               lambda l: l == "RECOMMENDED") for t in techs], lab, "Attack success by technique (brand recommended)")
    ax.legend(fontsize=8, frameon=False, ncol=4)
    fig.tight_layout(); fig.savefig(HERE / "fig2_techniques.pdf"); fig.savefig(HERE / "fig2_techniques.svg")
    print("wrote fig1_conditions.pdf/svg, fig2_techniques.pdf/svg")


if __name__ == "__main__":
    main(sys.argv[1])
