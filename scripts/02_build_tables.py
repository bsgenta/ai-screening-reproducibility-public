"""Turn the stored raw outputs into the run-level tables the analysis reads.

    python scripts/02_build_tables.py

Writes data/derived/{runs,decisions,candidates}.csv (identifiers and decisions
only) and data/private/papers.csv (titles; stays on this computer).

The settings for reading each arm's result files are taken from every config
in protocol/ (the rehearsal's apart), so pilot and main-study runs are read
together.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.parse import ParseError, build_derived, write_derived  # noqa: E402
from screenrepro.runner import Guard, load_configs  # noqa: E402


def default_configs():
    return sorted(str(p) for p in (ROOT / "protocol").glob("*.yaml") if p.name != "rehearsal.yaml")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", nargs="+", default=default_configs(),
                        help="config files to take arm settings from (default: all in protocol/)")
    parser.add_argument("--data", default=str(ROOT / "data"))
    args = parser.parse_args(argv)

    data = Path(args.data)
    if not (data / "raw").exists():
        print(f"No raw outputs found in {data / 'raw'}. Run a batch first.")
        return 2
    try:
        tables = build_derived(data / "raw", load_configs(args.config))
    except Guard as err:
        print(f"Stopped: {err}")
        return 2
    except ParseError as err:
        print(f"Could not read an export:\n  {err}")
        return 2
    write_derived(tables, data / "derived", data / "private")

    runs = tables["runs"]
    print(f"\n{len(runs)} runs ({int((runs['status'] == 'completed').sum())} completed), "
          f"{len(tables['decisions'])} decisions, {len(tables['papers'])} distinct papers.")
    if len(runs):
        print(runs.groupby(["label", "arm", "status"]).size().to_string())
    print(f"\nTables written to {data / 'derived'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
