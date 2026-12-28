"""Compare what two different requests included, for example the thorough and
the fast screening, or a probe and the request it was derived from.

    python scripts/04_compare_requests.py --a pilot-A:review_keyword_thorough --b pilot-0:review_keyword_fast

Each side is written as  label:arm.  The comparison is printed with paper
titles, when the local title lookup exists, and saved without titles in
reports/.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.report import compare_arms, render_arm_comparison  # noqa: E402


def side(text):
    label, _, arm = text.partition(":")
    if not label or not arm:
        raise argparse.ArgumentTypeError("write each side as label:arm, for example pilot-A:review_keyword_thorough")
    return label, arm


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, type=side, help="first request, as label:arm")
    parser.add_argument("--b", required=True, type=side, help="second request, as label:arm")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports"))
    args = parser.parse_args(argv)

    data = Path(args.data)
    if not (data / "derived" / "runs.csv").exists():
        print("No tables found. Run scripts/02_build_tables.py first.")
        return 2
    try:
        result = compare_arms(data / "derived", args.a, args.b)
    except ValueError as err:
        print(f"Cannot compare: {err}. Check the labels and arm names against data/derived/runs.csv.")
        return 2

    titles = {}
    lookup = data / "private" / "papers.csv"
    if lookup.exists():
        papers = pd.read_csv(lookup, dtype=str, keep_default_na=False)
        titles = dict(zip(papers["key"], papers["title"]))
    print(render_arm_comparison(result, titles))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"compare__{args.a[0]}__{args.a[1]}__vs__{args.b[0]}__{args.b[1]}.md"
    (out / name).write_text(render_arm_comparison(result), encoding="utf-8")
    print(f"Saved without titles to {out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
