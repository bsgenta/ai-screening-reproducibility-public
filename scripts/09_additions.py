"""Three analyses added after the plan was registered. None of them is in the registered plan.

    python scripts/02_build_tables.py
    python scripts/09_additions.py --a main-A --b main-B --again main-A-again

1. Percent agreement, next to the Jaccard index and REP.
2. REP by the number of runs taken from each period, over every choice of the runs.
3. The requests that were sent again, paper by paper: which papers Elicit judged again,
   and whether those are the papers whose record changed.

It reads the runs of the registered analysis and does not touch reports/main_study.md.
Like scripts/08_main_report.py, it stops if a review question lacks runs in a period;
add --closed to analyse the runs there are.

Writes reports/additions.md and reports/additions.json (counts and statistics), and
data/derived/repeats_by_paper.csv (Elicit's paper IDs with yes/no flags). No titles and
no text from Elicit. scripts/10_figure_rep_by_runs.py draws the figure of part 2.

Where Elicit's raw outputs (data/raw/) are absent, as they are for a reader of the
published files, part 3 is read from the published data/derived/repeats_by_paper.csv and
from the table that scripts/11_publish_checks.py wrote, and the report comes out the same.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro import additions, main_study  # noqa: E402
from screenrepro.runner import Guard, load_config  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, help="label of period A, e.g. main-A")
    parser.add_argument("--b", required=True, help="label of period B, e.g. main-B")
    parser.add_argument("--again", help="label under which period A's requests were sent again")
    parser.add_argument("--config", default=str(ROOT / "protocol" / "main.yaml"))
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports" / "additions"),
                        help="where to write the report, without the ending")
    parser.add_argument("--runs", type=int, default=main_study.PLANNED_RUNS,
                        help="runs planned for each review question in each period")
    parser.add_argument("--closed", action="store_true",
                        help="the time for replacing runs has passed: analyse the runs there are")
    parser.add_argument("--id-column", default="Paper ID", help="the column of Elicit's files that identifies a paper")
    args = parser.parse_args(argv)

    data = Path(args.data)
    derived, raw = data / "derived", data / "raw"
    if not (derived / "runs.csv").exists():
        print(f"No tables in {derived}. Run scripts/02_build_tables.py first.")
        return 2
    try:
        numbers, table = additions.analyse(derived, raw, load_config(args.config), args.a, args.b, args.again,
                                           planned=args.runs, closed=args.closed, id_column=args.id_column)
    except (Guard, main_study.Incomplete) as err:
        print(f"Stopped: {err}")
        return 2

    text = additions.render(numbers)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text(text + "\n", encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(numbers, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(text)
    print(f"\nSaved to {out.with_suffix('.md')} and {out.with_suffix('.json')}")
    if table is not None and raw.exists():
        table.to_csv(derived / "repeats_by_paper.csv", index=False)
        print(f"Paper-by-paper table: {derived / 'repeats_by_paper.csv'} ({len(table):,} rows)")
    elif table is not None:                           # without the raw outputs the table is read, not written
        print(f"Paper-by-paper table: read from {derived / 'repeats_by_paper.csv'} ({len(table):,} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
