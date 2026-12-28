"""Send again a request whose repeat Elicit refused before creating a review.

    python scripts/01c_resend_refused.py --spend-ceiling 1500 --config protocol/main.yaml --arm q2_policing --resend main-A --label main-A-again --confirm-spend

scripts/01_run_batch.py --resend sends each request of an earlier batch again, once. It
counts a request as sent again as soon as it has left this computer, whatever came back,
so that no request is repeated twice by accident.

On 26 November 2026 Elicit's server refused one of period A's thirty requests: HTTP 503
after 0.1 seconds ("upstream connect error or disconnect/reset before headers. reset
reason: overflow"), and no review was created. That request has had no repeat, and the
ordinary script will not send it a second time.

This script treats a stored run as never sent if, and only if, Elicit answered HTTP 503 to
the request that would have created the review, and no review was created. Every argument
is then handed on to scripts/01b_run_batch.py, and by it to scripts/01_run_batch.py; both
run unchanged. So with --resend:

- a request whose repeat was refused in that way is sent again, under the same label, as
  a new run. The refused attempt stays stored as it is;
- a request that has a completed repeat is not sent, so running the command a second time
  sends nothing;
- a repeat that failed in any other way still counts as sent, because Elicit may have
  received it.

It refuses to run without --resend: in a batch of new versions, a refused version stays
used. It edits no file. The request it sends is, byte for byte, the one stored for the
earlier batch, and each run records the config's own hash.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro import versions  # noqa: E402


def refused(run):
    """Elicit answered HTTP 503 to the request that would have created the review, and created none."""
    meta = run.get("meta") or {}
    return (meta.get("status") == "http_503" and not meta.get("session_id")
            and "session_create.json" not in (meta.get("files") or {}))


def leaving_out_refused(stored_runs, say=print):
    """A stored_runs that leaves out the runs Elicit refused, and says once which they are."""
    told = set()

    def stored(raw_root):
        kept = []
        for run in stored_runs(raw_root):
            if not refused(run):
                kept.append(run)
            elif run["dir"] not in told:
                told.add(run["dir"])
                meta = run["meta"]
                say(f"Elicit refused this request before creating a review (HTTP 503 at "
                    f"{meta.get('started_utc')}), so it is treated as not sent: "
                    f"{run['label']}/{run['arm']} run {run['run']}, version {meta.get('version')}.\n")
        return kept
    return stored


def load_ceiling_script():
    spec = importlib.util.spec_from_file_location("run_batch_ceiling", ROOT / "scripts" / "01b_run_batch.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], allow_abbrev=False,
        epilog="Every other argument is handed on to scripts/01b_run_batch.py, which needs "
               "--spend-ceiling, and by it to scripts/01_run_batch.py; see their --help.")
    parser.add_argument("--resend", metavar="LABEL",
                        help="send again the versions completed under this label (required)")
    args, rest = parser.parse_known_args(argv)
    if not args.resend:
        print("Not started: this script only sends again a request that Elicit refused. "
              "Give --resend LABEL, as for scripts/01_run_batch.py.")
        return 2
    original = versions.stored_runs
    versions.stored_runs = leaving_out_refused(original)
    try:
        return load_ceiling_script().main(["--resend", args.resend] + rest)
    finally:
        versions.stored_runs = original


if __name__ == "__main__":
    sys.exit(main())
