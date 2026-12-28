"""Dress rehearsal: the whole pipeline against a local stand-in, with invented data.

    python scripts/rehearse.py

Nothing is sent to Elicit and no key is needed. The stand-in returns made-up
papers and, like Elicit, replays its stored answer when a request it has seen
arrives again. Between the two rehearsal batches it is told to screen more
strictly. The report should therefore show:

- two searches and one fixed review request that never change, because every
  repeat is a replay. The stricter screening stays hidden behind the stored
  answer;
- a review sent as a different version on each run (`fresh_marks`), which
  varies from run to run and in which the stricter screening is detected;
- period A's versions, sent again in period B, coming back exactly as before.

Output goes to rehearsal_output/, which this script deletes and recreates
each time.
"""
import argparse
import shutil
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.elicit import MOCK_KEY, ElicitClient  # noqa: E402
from screenrepro.mock_server import MockState, start_mock  # noqa: E402
from screenrepro.parse import build_derived, write_derived  # noqa: E402
from screenrepro.report import build_report, check_replays, render_replays  # noqa: E402
from screenrepro.runner import load_config, run_batch  # noqa: E402


def rehearse(out, runs=6, seed=7, sims=60, ns=(5, 10, 20), log=print):
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    state = MockState(seed=seed, replay=True)
    state.screening_factor_b = 0.7
    server, base_url, _ = start_mock(state)
    try:
        session = requests.Session()
        session.trust_env = False            # local address: never route through a proxy
        client = ElicitClient(MOCK_KEY, base_url=base_url, session=session, min_interval_s=0)
        cfg = load_config(ROOT / "protocol" / "rehearsal.yaml")
        for label, period in (("rehearsal-A", "A"), ("rehearsal-B", "B")):
            state.period = period
            for arm in cfg["arms"]:
                run_batch(client, cfg, arm, runs, label, out_root=out / "data",
                          confirm_spend=True, log=lambda *_: None)
            log(f"batch {label}: {runs} runs for each of {len(cfg['arms'])} arms")
        # still in period B: the versions of period A are sent again
        run_batch(client, cfg, "fresh_marks", runs, "rehearsal-A-again", out_root=out / "data",
                  confirm_spend=True, log=lambda *_: None, resend="rehearsal-A")
        log(f"batch rehearsal-A-again: the {runs} versions of rehearsal-A, sent again")
    finally:
        server.shutdown()
    tables = build_derived(out / "data" / "raw", cfg, log=lambda *_: None)
    write_derived(tables, out / "data" / "derived", out / "data" / "private")
    text, numbers = build_report(
        out / "data" / "derived", "rehearsal-A", "rehearsal-B", sims=sims, ns=ns,
        heading="REHEARSAL (invented data)",
        note="Every paper and decision here was made up by the local stand-in. Nothing came from Elicit.")
    replays = check_replays(out / "data" / "raw", "rehearsal-A-again", id_column="Title")
    text += "\n\n" + render_replays(replays, "rehearsal-A-again").replace("# Requests", "## Requests", 1)
    (out / "report.md").write_text(text, encoding="utf-8")
    return text, numbers, replays


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=6, help="runs per arm in each batch")
    parser.add_argument("--out", default=str(ROOT / "rehearsal_output"))
    args = parser.parse_args(argv)
    text, _, _ = rehearse(args.out, runs=args.runs)
    print()
    print(text)
    print(f"Saved to {Path(args.out) / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
