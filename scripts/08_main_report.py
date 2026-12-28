"""The main study's report: which runs count, then RQ1 to RQ4 as registered.

    python scripts/02_build_tables.py
    python scripts/08_main_report.py --a main-A --b main-B --again main-A-again

Run it when period B is complete. If a review question has fewer runs than planned in a
period, the script stops before it computes anything that compares the periods. Once the
48 hours for replacing runs have passed, add --closed to analyse the runs there are.

Writes reports/main_study.md and reports/main_study.json. They hold counts, statistics
and run numbers; no titles and no text from Elicit.

Elicit's raw outputs (data/raw/) and the lookup of titles (data/private/) are not
published. Where they are absent, what the analysis takes from them is read from the
tables that scripts/11_publish_checks.py wrote, and the report comes out the same.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro import main_study, rq1  # noqa: E402
from screenrepro.runner import Guard, load_config  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, help="label of period A, e.g. main-A")
    parser.add_argument("--b", required=True, help="label of period B, e.g. main-B")
    parser.add_argument("--again", help="label under which period A's requests were sent again")
    parser.add_argument("--config", default=str(ROOT / "protocol" / "main.yaml"))
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports" / "main_study"),
                        help="where to write the report, without the ending")
    parser.add_argument("--runs", type=int, default=main_study.PLANNED_RUNS,
                        help="runs planned for each review question in each period")
    parser.add_argument("--closed", action="store_true",
                        help="the time for replacing runs has passed: analyse the runs there are")
    parser.add_argument("--id-column", default="Paper ID", help="the column of Elicit's files that identifies a paper")
    args = parser.parse_args(argv)

    data = Path(args.data)
    derived, raw, papers = data / "derived", data / "raw", data / "private" / "papers.csv"
    if not (derived / "runs.csv").exists():
        print(f"No tables in {derived}. Run scripts/02_build_tables.py first.")
        return 2
    try:
        cfg = load_config(args.config)
        if not papers.exists():                      # without the private lookup: the published DOIs
            papers = derived / "dois.csv"
        dois = rq1.doi_identity(pd.read_csv(papers, dtype=str, keep_default_na=False)) if papers.exists() else None
        result = main_study.analyse(derived, raw, cfg, args.a, args.b, args.again, dois=dois, planned=args.runs,
                                    closed=args.closed, id_column=args.id_column)
    except (Guard, main_study.Incomplete) as err:
        print(f"Stopped: {err}")
        return 2

    text = main_study.render(result)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text(text + "\n", encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(text)
    print(f"\nSaved to {out.with_suffix('.md')} and {out.with_suffix('.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
