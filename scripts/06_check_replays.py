"""Check whether requests that were sent again got Elicit's stored answer back.

    python scripts/06_check_replays.py --label pilot-B
    python scripts/06_check_replays.py --label fresh-A-again --arm fresh_marks

For every completed run under the label, the script finds the first result
ever obtained for the same question and criteria (for a search: the same
request) and compares the two. A replay is the same in every cell, down to
the wording of Elicit's reasoning.

A screening run whose text had never been sent before should be a fresh
judgment. The script checks that too: it compares the run's reasoning texts
with those of every earlier run of the same search, and says so if Elicit
replayed an earlier answer although the text was new.

    python scripts/06_check_replays.py --label main-A

The table is printed and saved in reports/. It holds counts and times only.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.parse import ParseError  # noqa: E402
from screenrepro.report import check_replays, render_replays  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True, help="the batch whose runs are checked")
    parser.add_argument("--arm", help="limit to this arm")
    parser.add_argument("--id-column", default="Paper ID", help="the column that identifies a paper")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports"))
    args = parser.parse_args(argv)

    try:
        rows = check_replays(Path(args.data) / "raw", args.label, args.arm, id_column=args.id_column)
    except (ParseError, ValueError) as err:
        print(f"Cannot compare: {err}")
        return 2
    if not rows:
        print(f"No completed runs were found under the label '{args.label}'.")
        return 2
    text = render_replays(rows, args.label)
    print(text)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"replays__{args.label}" + (f"__{args.arm}" if args.arm else "") + ".md"
    (out / name).write_text(text + "\n", encoding="utf-8")
    print(f"\nSaved to {out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
