"""Summarise the pilot: stability within each batch, REP between two batches,
and how many runs per period the main study needs.

    python scripts/03_pilot_report.py --a pilot-A --b pilot-B
    python scripts/03_pilot_report.py --a pilot-A                 (one batch only)
    python scripts/03_pilot_report.py --a pilot-A --b pilot-B --arm search_semantic
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.report import build_report  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, help="label of the first batch")
    parser.add_argument("--b", help="label of the second batch")
    parser.add_argument("--arm", action="append", help="limit to this arm (repeatable)")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports"))
    parser.add_argument("--no-power", action="store_true", help="skip the runs-per-period simulation")
    parser.add_argument("--ns", type=int, nargs="+", default=[5, 10, 20, 30])
    parser.add_argument("--sims", type=int, default=200)
    args = parser.parse_args(argv)

    derived = Path(args.data) / "derived"
    if not (derived / "runs.csv").exists():
        print("No tables found. Run scripts/02_build_tables.py first.")
        return 2
    text, numbers = build_report(derived, args.a, args.b, args.arm, not args.no_power,
                                 tuple(args.ns), args.sims)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = args.a + (f"_vs_{args.b}" if args.b else "")
    (out / f"{stem}.md").write_text(text, encoding="utf-8")
    (out / f"{stem}.json").write_text(json.dumps(numbers, indent=2, default=float), encoding="utf-8")
    print(text)
    print(f"\nSaved to {out / (stem + '.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
