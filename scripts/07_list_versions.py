"""List the versions of each request: what they are, their order, and which have been sent.

    python scripts/07_list_versions.py
    python scripts/07_list_versions.py --config protocol/pilot.yaml

An arm with versions sends a different version of its request on each run.
For every such arm in the config this script writes out the question and the
criteria once, and then every version in the order in which the versions are
used, saying for each one which final punctuation marks it keeps and whether
it has already been sent. It also names the versions the next batch would
send. Where the config asks for `balance: question mark`, a batch takes as
many versions that keep the question mark as versions that drop it, so the
next batch is not simply the next rows of the table.

The listing is saved next to the config, as protocol/versions_<config>.md.
Nothing is sent to Elicit.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro import versions  # noqa: E402
from screenrepro.report import md_table  # noqa: E402
from screenrepro.runner import Guard, load_config, plan_runs  # noqa: E402


def listing(cfg, data_root, runs):
    """Markdown for every arm with versions, and the next batch of each as {arm: [names]}."""
    raw_root = Path(data_root) / "raw"
    sent = {}
    for r in versions.stored_runs(raw_root):                       # oldest first
        sent.setdefault(versions.text_key(r["body"]), r)
    out = [f"# Versions of the requests in `{Path(cfg['_path']).name}`", "",
           "Each run sends one version. Every version has the same words. A version differs from the "
           "others only in whether the question and each criterion keep their final punctuation mark.", "",
           f"A batch takes versions that have never been sent, in the order below. With `--runs {runs}`, "
           f"a batch sends {runs} of them, once each. Where a question is balanced on the question mark, "
           "half of a batch's versions keep the question mark and half drop it: the batch takes the next "
           "ones of each kind, so it can pass over a row and come back to it in a later batch.", ""]
    upcoming = {}
    for name, arm in cfg["arms"].items():
        if "versions" not in arm:
            continue
        body = arm["body"]
        criteria = body["abstractScreening"]["criteria"]
        made = versions.all_versions(arm)
        try:                                                       # what a new batch would send
            planned = [version for version, _ in plan_runs(cfg, name, runs, "a-batch-not-yet-made", data_root)]
        except Guard:
            planned = []
        balanced = bool(arm["versions"].get("balance"))
        out += [f"## `{name}`" + (" (still marked as a draft)" if arm.get("draft") else ""), "",
                f"**Question.** {body['researchQuestion']}", "", "**Criteria.**", ""]
        out += [f"{i}. **{c.get('name')}.** {c.get('instructions')}" for i, c in enumerate(criteria, 1)]
        out += ["", f"**The {len(made)} versions, in the order they are used.** "
                    '"yes" means the final mark is kept, "no" that it is dropped.'
                    + (" Each batch is balanced on the question mark." if balanced else ""), ""]
        rows, unsent = [], []
        for i, (version, version_body) in enumerate(made, 1):
            first = sent.get(versions.text_key(version_body))
            if first:
                when = (first["meta"].get("started_utc") or "")[:10]
                status = f"sent {when} (`{first['label']}/{first['arm']}` run {first['run']})"
            else:
                unsent.append(version)
                status = f"next batch, run {planned.index(version) + 1}" if version in planned else ""
            marks = version.split("-")
            if version.startswith("m") and len(marks) == 2 and len(marks[1]) == len(criteria):
                cells = ["yes" if bit == "1" else "no" for bit in marks[0][1:] + marks[1]]
            else:
                cells = ["written out in the config"] + [""] * len(criteria)
            rows.append([i, f"`{version}`", *cells, status])
        out += [md_table(["#", "Version", "Question mark", *[f"Criterion {i}" for i in range(1, len(criteria) + 1)],
                          "Status"], rows), ""]
        upcoming[name] = planned
        out += [f"Sent so far: {len(made) - len(unsent)} of {len(made)}. Not yet sent: {len(unsent)}.", ""]
    return "\n".join(out), upcoming


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=str(ROOT / "protocol" / "main.yaml"))
    parser.add_argument("--runs", type=int, default=10, help="runs per batch (default 10)")
    parser.add_argument("--data", default=str(ROOT / "data"))
    parser.add_argument("--out", help="where to save the listing (default: next to the config)")
    args = parser.parse_args(argv)
    try:
        cfg = load_config(args.config)
    except (Guard, OSError) as err:
        print(f"Stopped: {err}")
        return 2
    text, upcoming = listing(cfg, Path(args.data), args.runs)
    if not upcoming:
        print(f"No arm in {args.config} has versions.")
        return 2
    out = Path(args.out) if args.out else Path(args.config).with_name(f"versions_{Path(args.config).stem}.md")
    out.write_text(text + "\n", encoding="utf-8")
    for name, names in upcoming.items():
        print(f"{name}: the next batch of {args.runs} would send {len(names)} version(s):")
        print("   " + ", ".join(names))
    print(f"\nThe full listing, with the text of each request, is in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
