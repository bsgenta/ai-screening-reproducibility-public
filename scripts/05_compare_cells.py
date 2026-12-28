"""Compare two screening runs cell by cell, to see whether one replays the other.

    python scripts/05_compare_cells.py --a pilot-A:review_keyword_thorough:1 --b pilot-A:review_keyword_thorough:2

Each side is written as  label:arm:run  (the run number may be left out, and
is then 1). The script reads the two result files in data/raw/ and counts,
column by column, the papers whose cell holds exactly the same text in both.

A replay agrees in every cell, including the wording of Elicit's reasoning.
A fresh judgment agrees on the facts about each paper and on few of the
reasoning texts.

The table is printed and saved in reports/. It holds counts only.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.parse import ParseError  # noqa: E402
from screenrepro.report import compare_cells, render_cells  # noqa: E402


def side(text):
    parts = text.split(":")
    if len(parts) not in (2, 3) or not all(parts):
        raise argparse.ArgumentTypeError(
            "write each side as label:arm:run, for example pilot-A:review_keyword_thorough:1")
    try:
        run = int(parts[2]) if len(parts) == 3 else 1
    except ValueError:
        raise argparse.ArgumentTypeError(f"the run must be a number, not '{parts[2]}'")
    return parts[0], parts[1], run


def describe(raw, who, stage):
    label, arm, run = who
    run_dir = raw / label / arm / f"run-{run:03d}"
    name = f"`{label}/{arm}` run {run}"
    meta_path = run_dir / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        took = meta.get("duration_s")
        name += f", started {meta.get('started_utc')}"
        if took is not None:
            name += f", took {float(took):.0f} seconds"
    return run_dir / "exports" / f"{stage}.csv", name


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--a", required=True, type=side, help="first run, as label:arm:run")
    parser.add_argument("--b", required=True, type=side, help="second run, as label:arm:run")
    parser.add_argument("--stage", default="screen", choices=("screen", "search"),
                        help="which result file to compare (default: the screening file)")
    parser.add_argument("--id-column", default="Paper ID", help="the column that identifies a paper")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", default=str(ROOT / "reports"))
    args = parser.parse_args(argv)

    raw = Path(args.data) / "raw"
    path_a, name_a = describe(raw, args.a, args.stage)
    path_b, name_b = describe(raw, args.b, args.stage)
    try:
        result = compare_cells(path_a, path_b, id_column=args.id_column)
    except (ParseError, ValueError) as err:
        print(f"Cannot compare: {err}")
        return 2

    text = render_cells(result, name_a, name_b)
    print(text)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tag = lambda who: f"{who[0]}__{who[1]}__run{who[2]}"  # noqa: E731
    name = f"cells__{tag(args.a)}__vs__{tag(args.b)}.md"
    (out / name).write_text(text + "\n", encoding="utf-8")
    print(f"Saved to {out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
