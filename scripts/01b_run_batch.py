"""scripts/01_run_batch.py, with a higher ceiling on extra-usage spend.

    python scripts/01b_run_batch.py --spend-ceiling 1500 --config protocol/main.yaml --arm q1_ageing --runs 10 --label main-B --confirm-spend

A config can hold a ceiling, `stop_if_extra_usage_spent_usd_above`: a batch stops once
Elicit reports more extra-usage spend than that. protocol/main.yaml, the file attached to
the registration, says $750. Period A cost about $370 of extra usage, and period B falls
in the same billing period, so that ceiling would stop period B before its end.

This script replaces that one number, for the command it runs, by the amount given with
--spend-ceiling. Every other argument is handed on to scripts/01_run_batch.py, which runs
unchanged.

It edits no file. The requests, the versions, the settings, and the hash of the config
that each run records are the same as with scripts/01_run_batch.py.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

KEY = "stop_if_extra_usage_spent_usd_above"


def load_batch_script():
    spec = importlib.util.spec_from_file_location("run_batch_script", ROOT / "scripts" / "01_run_batch.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def with_ceiling(load_config, ceiling, say=print):
    """A load_config that returns the same config with the ceiling replaced."""
    def load(path):
        cfg = load_config(path)
        limits = dict(cfg.get("limits") or {})
        said = limits.get(KEY)
        limits[KEY] = ceiling
        cfg["limits"] = limits
        say(f"Spending ceiling for this command: ${ceiling:,.2f} of extra usage "
            f"({Path(path).name} says {'none' if said is None else f'${said:,.2f}'}). "
            "Nothing else is changed.\n")
        return cfg
    return load


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], allow_abbrev=False,
        epilog="Every other argument is handed on to scripts/01_run_batch.py; see its --help.")
    parser.add_argument("--spend-ceiling", type=float, required=True, metavar="USD",
                        help="stop the batch once Elicit reports more extra-usage spend than this")
    args, rest = parser.parse_known_args(argv)
    if not args.spend_ceiling > 0:
        print("The ceiling must be an amount above 0.")
        return 2
    script = load_batch_script()
    script.load_config = with_ceiling(script.load_config, args.spend_ceiling)
    return script.main(rest)


if __name__ == "__main__":
    sys.exit(main())
