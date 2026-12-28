"""Write the tables that let a reader rerun the analysis without Elicit's raw outputs.

    python scripts/02_build_tables.py
    python scripts/11_publish_checks.py

Elicit's raw outputs (data/raw/) and the lookup of titles (data/private/) stay on the
author's computer, because they can contain abstracts. The analysis takes three things
from them. Each is a table of identifiers and counts, and is published with the
run-level tables:

  data/derived/replay_checks.json   For every completed run, what report.check_replays
                                    found: which run first sent its question and criteria,
                                    whether its result is identical to that run's, and how
                                    many of Elicit's reasoning texts it shares with the
                                    closest earlier run. Written here.
  data/derived/dois.csv             The DOI of each paper in the tables, for the check that
                                    treats records sharing a DOI as one paper. Written here.
  data/derived/repeats_by_paper.csv The requests sent again, paper by paper. Written by
                                    scripts/09_additions.py.

Where data/raw/ is absent, scripts/08_main_report.py and scripts/09_additions.py read
these tables and write the same reports. No title, no abstract and no text from Elicit
is in them.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro import main_study  # noqa: E402
from screenrepro.report import check_replays  # noqa: E402
from screenrepro.versions import stored_runs  # noqa: E402

ABOUT = ("What report.check_replays found for every completed run, label by label. Written by "
         "scripts/11_publish_checks.py where Elicit's raw outputs are kept, for readers who do not have them. "
         "Run numbers, times and counts only.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--labels", nargs="+", help="the labels to check (default: every label with a completed run)")
    parser.add_argument("--id-column", default="Paper ID", help="the column of Elicit's files that identifies a paper")
    args = parser.parse_args(argv)

    data = Path(args.data)
    derived, raw, papers = data / "derived", data / "raw", data / "private" / "papers.csv"
    if not raw.exists():
        print(f"No raw outputs found in {raw}. This script is run where the raw outputs are kept.")
        return 2
    if not (derived / "decisions.csv").exists():
        print(f"No tables in {derived}. Run scripts/02_build_tables.py first.")
        return 2

    labels = args.labels or sorted({r["label"] for r in stored_runs(raw) if r["meta"].get("status") == "completed"})
    checks = {label: check_replays(raw, label, id_column=args.id_column) for label in labels}
    out = derived / main_study.PUBLISHED_CHECKS
    content = main_study.plain({"about": ABOUT, "id_column": args.id_column, "labels": checks})
    out.write_text(json.dumps(content, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{out}: {sum(len(rows) for rows in checks.values())} runs under {len(labels)} labels")

    if papers.exists():
        keys = set(pd.read_csv(derived / "decisions.csv", usecols=["key"], dtype=str)["key"])
        if (derived / "candidates.csv").exists():
            keys |= set(pd.read_csv(derived / "candidates.csv", usecols=["key"], dtype=str)["key"])
        lookup = pd.read_csv(papers, dtype=str, keep_default_na=False)
        dois = lookup.loc[lookup["key"].isin(keys), ["key", "doi"]].sort_values("key")
        dois.to_csv(derived / "dois.csv", index=False)
        print(f"{derived / 'dois.csv'}: {len(dois):,} papers, {int((dois['doi'] != '').sum()):,} with a DOI")
    else:
        print(f"No lookup in {papers}, so {derived / 'dois.csv'} was not written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
