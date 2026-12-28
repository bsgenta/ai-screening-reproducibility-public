"""Send one arm's request several times and store what comes back.

    python scripts/01_run_batch.py --arm search_semantic --runs 5 --label pilot-A
    python scripts/01_run_batch.py --arm review_keyword_thorough --runs 5 --label pilot-A --confirm-spend

An arm with versions sends a different version of its request on each run,
each one a request that has never been sent, so that Elicit judges it afresh:

    python scripts/01_run_batch.py --arm fresh_marks --runs 10 --label fresh-A --confirm-spend

--resend sends an earlier batch's versions again, under a new label, to see
whether Elicit still returns its stored answers:

    python scripts/01_run_batch.py --arm fresh_marks --resend fresh-A --label fresh-A-again --confirm-spend

--dry-run prints what would be sent and contacts nobody.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.elicit import canonical_json, make_client  # noqa: E402
from screenrepro.runner import DEFAULT_LIMITS, Guard, load_config, plan_runs, run_batch, sha256, timing_of  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=str(ROOT / "protocol" / "pilot.yaml"))
    parser.add_argument("--arm", required=True)
    parser.add_argument("--runs", type=int, default=None,
                        help="number of runs (default 1; with --resend, as many as the config allows at once)")
    parser.add_argument("--resend", metavar="LABEL",
                        help="for an arm with versions: send again the versions completed under this label")
    parser.add_argument("--label", required=True, help="name of this batch, e.g. pilot-A")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--confirm-spend", action="store_true",
                        help="required for review arms, which draw on your Elicit usage")
    parser.add_argument("--dry-run", action="store_true", help="show the request; send nothing")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.label):
        print("The label may contain only letters, digits, '-' and '_'.")
        return 2
    try:
        cfg = load_config(args.config)
        if args.arm not in cfg["arms"]:
            raise Guard(f"unknown arm '{args.arm}'. Arms in the config: {', '.join(cfg['arms'])}")
        arm = cfg["arms"][args.arm]
        limit = {**DEFAULT_LIMITS, **(cfg.get("limits") or {})}["max_runs_per_invocation"]
        runs = args.runs if args.runs is not None else (limit if args.resend else 1)
        plan = plan_runs(cfg, args.arm, runs, args.label, args.data, args.resend)
        if args.dry_run:
            target = "search/papers" if arm["kind"] == "search" else "sessions/systematic-reviews"
            body = canonical_json(plan[0][1])
            if "versions" in arm:
                what = (f"a version that was sent under '{args.resend}' and would now be sent again"
                        if args.resend else "a version of the request that has never been sent")
                print(f"Arm {args.arm} would POST {len(plan)} request(s) to /{target}, one per run. Each is {what}:\n")
                for i, (name, version_body) in enumerate(plan, 1):
                    print(f"  {i:>2}. version {name}   request sha256 {sha256(canonical_json(version_body))[:12]}")
                print("\nThe first of them in full:\n")
            else:
                print(f"Arm {args.arm} would POST this to /{target}, {len(plan)} time(s):\n")
            print(body.decode("utf-8"))
            print(f"\nrequest sha256: {sha256(body)}\nNothing was sent.")
            return 0
        if arm.get("draft"):
            raise Guard(f"arm '{args.arm}' is marked `draft: true` in the config: its query or "
                        "criteria are drafts awaiting your check. Check them (protocol/PILOT.md, "
                        "step 4), then delete the draft line.")
        client = make_client(ROOT, min_interval_s=timing_of(cfg)["min_request_interval_s"])
        records = run_batch(client, cfg, args.arm, runs, args.label, out_root=args.data,
                            confirm_spend=args.confirm_spend, resend=args.resend)
    except Guard as err:
        print(f"Not started: {err}")
        return 2

    done = sum(r["status"] == "completed" for r in records)
    print(f"\n{done} of {len(records)} runs completed. Raw outputs are in "
          f"{Path(args.data) / 'raw' / args.label / args.arm}")
    print("Next: python scripts/02_build_tables.py")
    return 0 if done == len(records) == len(plan) else 1


if __name__ == "__main__":
    sys.exit(main())
