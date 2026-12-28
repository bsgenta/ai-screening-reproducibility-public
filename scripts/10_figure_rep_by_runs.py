"""Draw the figure of REP by the number of runs taken from each period.

    python scripts/09_additions.py --a main-A --b main-B --again main-A-again
    python scripts/10_figure_rep_by_runs.py

Reads reports/additions.json and writes reports/rep_by_runs.png and reports/rep_by_runs.pdf,
one panel for each review question. In each panel:

- the solid line is the mean REP between k runs of period A and k runs of period B, over
  every choice of the runs, and the band behind it runs from the smallest to the largest
  REP of those choices;
- the dashed line is the same with both sets of k runs taken from one period (the mean of
  period A's and period B's values), which is possible up to half the number of runs.

Not in the registered plan, like the numbers it draws. It needs matplotlib 3.7 or later,
which the other scripts do not: pip install matplotlib
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TITLES = {"q1_ageing": "Question 1: ageing in place",
          "q2_policing": "Question 2: policing of high-crime areas",
          "q3_psa": "Question 3: PSA screening"}
BETWEEN, SAME = "#257de0", "#f47230"          # two hues that stay apart for colour-blind readers
TEXT, QUIET, GRID = "#191919", "#666666", "#e6e6e6"
LABEL_BETWEEN = "One set of runs from each period: mean REP over every choice of the runs"
LABEL_BAND = "Smallest to largest REP over those choices"
LABEL_SAME = "Both sets of runs from the same period: mean REP"


def series(question):
    """The numbers of one panel, from one question of reports/additions.json."""
    between = question["rep_by_runs"]["between_the_periods"]
    same = {name: {e["runs"]: e["mean"] for e in question["rep_by_runs"]["same_period"][name]} for name in ("A", "B")}
    shared = [e["runs"] for e in between if e["runs"] in same["A"] and e["runs"] in same["B"]]
    return {"k": [e["runs"] for e in between], "mean": [e["mean"] for e in between],
            "min": [e["min"] for e in between], "max": [e["max"] for e in between],
            "same_k": shared, "same_mean": [(same["A"][k] + same["B"][k]) / 2 for k in shared]}


def draw(result, out, titles=None):
    """Write <out>.png and <out>.pdf. Returns the two paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    titles = TITLES if titles is None else titles
    panels = [(titles.get(q["arm"], q["arm"]), series(q)) for q in result["questions"]]
    lowest = min(min(s["min"] + s["same_mean"]) for _, s in panels)
    bottom = max(0.0, int(lowest * 20 - 1e-9) / 20)                    # the next 0.05 below the lowest value
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": QUIET,
                         "axes.labelcolor": TEXT, "text.color": TEXT, "xtick.color": QUIET, "ytick.color": QUIET,
                         "xtick.labelcolor": TEXT, "ytick.labelcolor": TEXT, "axes.linewidth": 0.6,
                         "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, len(panels), figsize=(max(2.35 * len(panels) + 0.5, 4.8), 3.5), sharey=True,
                             squeeze=False, layout="constrained")
    for ax, (title, s) in zip(axes[0], panels):
        ax.fill_between(s["k"], s["min"], s["max"], color=BETWEEN, alpha=0.12, linewidth=0, zorder=1)
        ax.plot(s["k"], s["mean"], color=BETWEEN, linewidth=1.8, marker="o", markersize=5.6,
                markeredgecolor="white", markeredgewidth=0.9, zorder=3, solid_capstyle="round",
                solid_joinstyle="round")
        # drawn on top, so that it shows where the two lines run together
        ax.plot(s["same_k"], s["same_mean"], color=SAME, linewidth=1.5, linestyle=(0, (3, 2.2)), marker="s",
                markersize=3.6, markeredgecolor="white", markeredgewidth=0.6, zorder=4)
        for i, shift, align in ((0, (5, -11), "left"), (-1, (0, 7), "center")):   # the two registered values
            ax.annotate(f"{s['mean'][i]:.2f}", (s["k"][i], s["mean"][i]), xytext=shift, textcoords="offset points",
                        ha=align, fontsize=7.5, color=TEXT, zorder=5)
        ax.set_title(title, fontsize=8, color=TEXT, loc="left", pad=6)
        ax.set_xticks(s["k"])
        ax.set_xlim(min(s["k"]) - 0.5, max(s["k"]) + 0.5)
        ax.set_ylim(bottom, 1.0)
        ax.grid(axis="y", color=GRID, linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(length=2.5, width=0.6)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0][0].set_ylabel("REP")
    axes[0][len(panels) // 2].set_xlabel("Number of runs taken from each period (k)")
    handles = [Line2D([], [], color=BETWEEN, linewidth=1.8, marker="o", markersize=5.6, markeredgecolor="white",
                      markeredgewidth=0.9, label=LABEL_BETWEEN),
               Patch(facecolor=BETWEEN, alpha=0.12, linewidth=0, label=LABEL_BAND),
               Line2D([], [], color=SAME, linewidth=1.5, linestyle=(0, (3, 2.2)), marker="s", markersize=3.6,
                      markeredgecolor="white", markeredgewidth=0.6, label=LABEL_SAME)]
    fig.legend(handles=handles, loc="outside lower left", ncol=1, frameon=False, fontsize=7.5, handlelength=2.6,
               labelspacing=0.35)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    paths = [out.with_suffix(".png"), out.with_suffix(".pdf")]
    fig.savefig(paths[0], dpi=300, facecolor="white")
    fig.savefig(paths[1], facecolor="white", metadata={"CreationDate": None})   # no date: the same file every time
    plt.close(fig)
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--numbers", default=str(ROOT / "reports" / "additions.json"),
                        help="the file written by scripts/09_additions.py")
    parser.add_argument("--out", default=str(ROOT / "reports" / "rep_by_runs"),
                        help="where to write the figure, without the ending")
    args = parser.parse_args(argv)
    numbers = Path(args.numbers)
    if not numbers.exists():
        print(f"{numbers} is missing. Run scripts/09_additions.py first.")
        return 2
    if importlib.util.find_spec("matplotlib") is None:
        print("This script needs matplotlib: pip install matplotlib")
        return 2
    paths = draw(json.loads(numbers.read_text(encoding="utf-8")), args.out)
    print("Saved to " + " and ".join(str(p) for p in paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
