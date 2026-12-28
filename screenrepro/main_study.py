"""The analysis of the main study, as registered: which runs count, then RQ1 to RQ4.

Runs left out of the analysis of fresh runs (the plan's "Data inclusion and exclusion"):
a run that did not complete; a run in which Elicit screened fewer than 95% of the papers
its search returned; a run that is a replay; a run whose request is not one of the
registered versions. No run is left out because of which papers it includes.

RQ1  Do the fresh judgments of the two periods differ by more than the fresh judgments of
     one period differ among themselves?  The test, Holm's correction across the review
     questions and the three checks are in rq1.py.
RQ2  REP between two single runs, one from each period (the Jaccard index of their sets),
     next to REP between the two batches.
RQ3  Within each period: papers included per run, agreement between two runs, papers
     included at least once and by every run.
RQ4  Period A's requests sent again in period B: is the result identical to the first one?
     A result that is not identical is a new judgment. It is reported here and is not
     added to period B's runs.

Nothing that compares the two periods is computed unless every review question has the
planned number of runs in both periods, or the caller says that the periods are closed.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import measures as m
from . import rq1
from .elicit import canonical_json
from .report import _f, check_replays, md_table, question_mark_groups
from .runner import sha256
from .versions import all_versions, stored_runs

MIN_SCREENED = 0.95      # a run that screened a smaller share of its candidates is left out
PLANNED_RUNS = 10        # per review question and period
PUBLISHED_CHECKS = "replay_checks.json"    # what check_replays found, for readers without the raw outputs


class Incomplete(RuntimeError):
    """A period does not have its planned runs, and the caller has not said it is closed."""


def replay_checks(raw_root, label, arm=None, id_column="Paper ID", derived_dir=None):
    """report.check_replays for a label and arm, or what it found on the author's computer.

    Elicit's raw outputs are not published, because they can contain abstracts. Where the
    folder of raw outputs is absent, the rows that check_replays returned where they are
    kept are read from PUBLISHED_CHECKS, which scripts/11_publish_checks.py writes into the
    folder of run-level tables. Those rows hold run numbers, times and counts, and no text.
    """
    raw_root = Path(raw_root)
    if raw_root.exists():
        return check_replays(raw_root, label, arm, id_column=id_column)
    path = (raw_root.parent / "derived" if derived_dir is None else Path(derived_dir)) / PUBLISHED_CHECKS
    if not path.exists():
        raise Incomplete(f"neither the raw outputs ({raw_root}) nor {path.name} is here, so the runs cannot be "
                         "checked for replays")
    published = json.loads(path.read_text(encoding="utf-8"))["labels"]
    if label not in published:
        raise Incomplete(f"{path.name} holds no checks for the label {label}")
    rows = [row for row in published[label] if arm is None or row["arm"] == arm]
    return sorted(rows, key=lambda row: (row["arm"], row["run"]))


def registered_requests(arm):
    """{SHA-256 of the request: name of the version}, for every version of an arm of the config."""
    return {sha256(canonical_json(body)): name for name, body in all_versions(arm)}


def review_questions(cfg):
    """The arms of a config that are review questions sent as versions, in the config's order."""
    return [name for name, arm in cfg["arms"].items() if arm.get("kind") == "review" and "versions" in arm]


def runs_left_out(runs, replay_rows, registered):
    """The completed runs of one label and arm that the plan leaves out, as {run: reason}.

    runs:        that label and arm's rows of runs.csv
    replay_rows: report.check_replays() for the same label and arm
    registered:  registered_requests() of the arm
    """
    checked = {int(row["run"]): row for row in replay_rows}
    out = {}
    for r in runs.itertuples():
        if r.status != "completed":
            continue
        reasons = []
        if registered.get(r.request_sha256) is None or registered[r.request_sha256] != r.version:
            reasons.append("its request is not one of the registered versions")
        listed, candidates = r.n_listed, r.n_candidates
        if pd.isna(candidates) or pd.isna(listed) or candidates <= 0:
            reasons.append("the number of candidates or of screened papers could not be read")
        elif listed < MIN_SCREENED * candidates:
            reasons.append(f"Elicit screened {int(listed)} of its {int(candidates)} candidates, fewer than "
                           f"{MIN_SCREENED:.0%}")
        row = checked.get(int(r.run))
        if row is None:
            reasons.append("its stored files could not be checked for a replay")
        elif row["first"] is not None:
            f = row["first"]
            reasons.append(f"its question and criteria had been sent before, as {f['label']}/{f['arm']} run {f['run']}")
        elif row.get("replay_of_other_text"):
            best = row["closest"]
            reasons.append(f"replay of {best['label']}/{best['arm']} run {best['run']}: {best['same']} of "
                           f"{best['compared']} reasoning texts the same")
        if reasons:
            out[int(r.run)] = "; ".join(reasons)
    return out


def period(derived_dir, raw_root, cfg, label, arm_name, id_column="Paper ID"):
    """One period of one review question: the runs that count, and the record of the others."""
    runs = pd.read_csv(Path(derived_dir) / "runs.csv")
    mine = runs[(runs["label"] == label) & (runs["arm"] == arm_name)]
    replay_rows = replay_checks(raw_root, label, arm_name, id_column, derived_dir)
    left_out = runs_left_out(mine, replay_rows, registered_requests(cfg["arms"][arm_name]))
    replays = sum(1 for row in replay_rows if row["first"] is not None or row.get("replay_of_other_text"))
    batch, candidates = rq1.load(derived_dir, label, arm_name, drop=left_out)
    done = mine[mine["status"] == "completed"]
    groups = question_mark_groups(batch)
    shares = [row["closest"]["same"] / row["closest"]["compared"] for row in replay_rows
              if row["first"] is None and row.get("closest")]
    return {
        "label": label, "arm": arm_name, "batch": batch, "candidates": candidates,
        "attempted": int(len(mine)), "completed": int(len(done)), "analysed": len(batch.runs),
        "not_completed": {int(r.run): str(r.status) for r in mine.itertuples() if r.status != "completed"},
        "left_out": left_out, "replays": int(replays),
        "started_utc": None if done.empty else str(done["started_utc"].min()),
        "finished_utc": None if done.empty else str(done["finished_utc"].max()),
        "config_sha256": sorted(set(done["config_sha256"].dropna().astype(str))),
        "kept_question_mark": None if groups is None else groups.count("m1"),
        "dropped_question_mark": None if groups is None else groups.count("m0"),
        "largest_share_of_reasoning_texts_shared_with_an_earlier_run": max(shares) if shares else None,
    }


def _jaccard(x, y):
    return 1.0 if not (x or y) else len(x & y) / len(x | y)


def _spread(values):
    values = [float(v) for v in values]
    if not values:
        return {"n": 0, "mean": None, "min": None, "max": None}
    return {"n": len(values), "mean": float(np.mean(values)), "min": min(values), "max": max(values)}


def rq2(batch_a, batch_b):
    """REP between two single runs is the Jaccard index of their sets of included papers.
    Here: over every pair made of one run from each period."""
    return _spread(_jaccard(x, y) for x in batch_a.sets() for y in batch_b.sets())


def rq3(batch):
    """Within one period: papers per run, agreement between two runs, papers ever and always included."""
    sets = batch.sets()
    return {
        "runs": len(sets),
        "included": _spread(len(s) for s in sets),
        "jaccard": _spread(_jaccard(x, y) for x, y in itertools.combinations(sets, 2)),
        "included_at_least_once": len(set().union(*sets)) if sets else 0,
        "included_by_every_run": len(set.intersection(*sets)) if sets else 0,
    }


def rq4(decisions, raw_root, label, arm_name, id_column="Paper ID", derived_dir=None):
    """The runs under `label` that sent again a question and criteria sent before.

    decisions: decisions.csv, to compare the papers included now and the first time.
    """
    def included(lbl, arm, run):
        rows = decisions[(decisions["label"] == lbl) & (decisions["arm"] == arm) & (decisions["run"] == run)
                         & (decisions["included"].astype(int) == 1)]
        return set(rows["key"])

    again, never_sent = [], []
    for row in replay_checks(raw_root, label, arm_name, id_column, derived_dir):
        f = row["first"]
        if f is None:
            never_sent.append(int(row["run"]))
            continue
        now, then = included(label, arm_name, row["run"]), included(f["label"], f["arm"], f["run"])
        again.append({
            "run": int(row["run"]), "version": row.get("version"),
            "first": f"{f['label']}/{f['arm']} run {f['run']}", "hours_later": row.get("hours_since_first"),
            "seconds_first": f.get("duration_s"), "seconds": row.get("duration_s"),
            "identical": bool(row["identical"]),
            "cells_same": row.get("cells_same"), "cells_compared": row.get("cells_compared"),
            "reasons_same": row.get("reasons_same"), "reasons_compared": row.get("reasons_compared"),
            "included": len(now), "included_first": len(then), "jaccard_with_first": _jaccard(now, then),
        })
    new = [r for r in again if not r["identical"]]
    return {
        "label": label, "sent_again": len(again), "identical": len(again) - len(new), "not_identical": len(new),
        "hours_later": _spread(r["hours_later"] for r in again if r["hours_later"] is not None),
        "new_judgments_jaccard_with_first": _spread(r["jaccard_with_first"] for r in new),
        "runs": again, "runs_whose_text_was_never_sent": never_sent,
    }


def tables_are_current(derived_dir, raw_root, labels):
    """True if runs.csv lists exactly the completed runs stored under the labels.

    Without the folder of raw outputs there is nothing to compare the tables with: a reader
    of the published tables has the tables only, and they are taken as they are.
    """
    if not Path(raw_root).exists():
        return True
    runs = pd.read_csv(Path(derived_dir) / "runs.csv")
    listed = {(r.label, r.arm, int(r.run)) for r in runs.itertuples() if r.label in labels and r.status == "completed"}
    stored = {(r["label"], r["arm"], r["run"]) for r in stored_runs(raw_root)
              if r["label"] in labels and r["meta"].get("status") == "completed"}
    return listed == stored


def analyse(derived_dir, raw_root, cfg, label_a, label_b, label_again=None, dois=None, planned=PLANNED_RUNS,
            closed=False, id_column="Paper ID", n_perm=rq1.N_PERM, seed=rq1.SEED):
    """Everything the plan asks for. Returns a structure of plain numbers and strings.

    closed: the 48 hours for replacing runs have passed, so a period with fewer runs than
            planned is analysed with the runs it has. Without it, such a period stops the
            analysis before anything that compares the periods is computed.
    """
    derived_dir, raw_root = Path(derived_dir), Path(raw_root)
    labels = [label for label in (label_a, label_b, label_again) if label]
    if not tables_are_current(derived_dir, raw_root, labels):
        raise Incomplete("the run-level tables do not list the runs that are stored: run scripts/02_build_tables.py")
    questions = review_questions(cfg)
    periods = {arm: {"A": period(derived_dir, raw_root, cfg, label_a, arm, id_column),
                     "B": period(derived_dir, raw_root, cfg, label_b, arm, id_column)} for arm in questions}
    short = [f"{arm}, period {name}: {p['analysed']} of {planned}" for arm, both in periods.items()
             for name, p in both.items() if p["analysed"] < planned]
    if short and not closed:
        raise Incomplete("not every review question has its planned runs (" + "; ".join(short) + "). "
                         "Nothing that compares the periods was computed.")

    decisions = pd.read_csv(derived_dir / "decisions.csv", dtype={"key": str, "key_linked": str, "decision_raw": str})
    out, tests = [], []
    for arm in questions:
        A, B = periods[arm]["A"], periods[arm]["B"]
        blocked = [name for name, p in (("A", A), ("B", B)) if p["completed"] and p["replays"] > p["completed"] / 2]
        if blocked:
            test = {"arm": arm, "label_A": label_a, "label_B": label_b, "n_A": A["analysed"], "n_B": B["analysed"],
                    "tested": False,
                    "why": "more than half of the runs of period " + " and ".join(blocked) + " came back as replays"}
        else:
            test = rq1.rq1(A["batch"], B["batch"], A["candidates"], B["candidates"], dois, n_perm=n_perm, seed=seed)
        tests.append(test)
        if test.get("tested"):
            rep = test["primary"]["REP"]
        elif A["analysed"] and B["analysed"]:
            XA, XB, _ = m.align(A["batch"].sets(), B["batch"].sets())
            rep = m.rep(XA, XB)
        else:
            rep = None
        lists = rq1.candidate_sets(A["batch"], A["candidates"]) + rq1.candidate_sets(B["batch"], B["candidates"])
        out.append({
            "arm": arm,
            "periods": {name: {k: v for k, v in p.items() if k not in ("batch", "candidates")}
                        for name, p in (("A", A), ("B", B))},
            "candidates": {"per_run": _spread(len(c) for c in lists),
                           "same_list_in_every_run": bool(lists) and all(c == lists[0] for c in lists)},
            "rq1": test,
            "rq2": {"REP_between_the_batches": rep, "jaccard_of_two_runs_one_from_each_period":
                    rq2(A["batch"], B["batch"])},
            "rq3": {"A": rq3(A["batch"]), "B": rq3(B["batch"])},
            "rq4": rq4(decisions, raw_root, label_again, arm, id_column, derived_dir) if label_again else None,
        })
    rq1.across_questions(tests)
    return plain({"labels": {"A": label_a, "B": label_b, "again": label_again}, "planned_runs": planned,
                  "closed": bool(closed), "questions": out})


def plain(value):
    """The same structure with numpy numbers turned into Python's, and NaN into None."""
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------
def _range(s, digits=3):
    if not s["n"]:
        return ""
    return f"{_f(s['mean'], digits)} ({_f(s['min'], digits)} to {_f(s['max'], digits)})"


def _counts(s):
    return "" if not s["n"] else f"{s['min']:.0f} to {s['max']:.0f} ({s['mean']:.1f})"


def render(result):
    """Markdown for analyse(). It holds counts, statistics and run numbers only."""
    L = result["labels"]
    out = ["# Main study", "",
           f"Period A is `{L['A']}`, period B is `{L['B']}`"
           + (f", and period A's requests sent again are `{L['again']}`." if L["again"] else "."), ""]

    out += ["## Runs", ""]
    rows, notes = [], []
    for q in result["questions"]:
        for name in ("A", "B"):
            p = q["periods"][name]
            balance = "" if p["kept_question_mark"] is None else f"{p['kept_question_mark']} and {p['dropped_question_mark']}"
            share = p["largest_share_of_reasoning_texts_shared_with_an_earlier_run"]
            rows.append([f"`{q['arm']}`", name, p["attempted"], p["completed"], len(p["left_out"]), p["analysed"],
                         balance, "" if share is None else f"{share:.1%}", p["started_utc"] or "", p["finished_utc"] or ""])
            notes += [f"- `{q['arm']}`, period {name}, run {run}: did not complete ({status})."
                      for run, status in p["not_completed"].items()]
            notes += [f"- `{q['arm']}`, period {name}, run {run}: left out, because {reason}."
                      for run, reason in p["left_out"].items()]
    out.append(md_table(["Review question", "Period", "Attempted", "Completed", "Left out", "Analysed",
                         "With and without the question mark", "Most reasoning texts shared with an earlier run",
                         "First run started (UTC)", "Last run finished (UTC)"], rows))
    out += ["", "Runs that did not complete or were left out:" if notes else "No run failed and none was left out."]
    out += notes
    rows = [[f"`{q['arm']}`", _counts(q["candidates"]["per_run"]),
             "yes" if q["candidates"]["same_list_in_every_run"] else "no"] for q in result["questions"]]
    out += ["", md_table(["Review question", "Candidates per run", "Same list in every run of both periods"], rows)]

    out += ["", rq1.render([q["rq1"] for q in result["questions"]])]
    rows = [[f"`{q['arm']}`", _f(1 - p["REP"]), _f(p["dropped"]), _f(p["gained"]), _f(p["swap"]), _f(p["volume"]),
             f"{p['yield_A']:.1f}", f"{p['yield_B']:.1f}"]
            for q in result["questions"] if q["rq1"].get("tested") for p in [q["rq1"]["primary"]]]
    if rows:
        out += ["", "### What the gap between REP and 1 is made of", "",
                "The gap is split in two ways. Inclusion lost and inclusion gained between the periods add up to "
                "it, and so do the change in which papers are included and the change in how many.", "",
                md_table(["Review question", "1 - REP", "Inclusion lost", "Inclusion gained",
                          "Change in which papers", "Change in how many", "Mean papers per run, A",
                          "Mean papers per run, B"], rows)]

    out += ["", "## RQ2: single runs against batches", "",
            "REP between two single runs is the Jaccard index of their sets of included papers. The middle column "
            "is over every pair made of one run from each period.", ""]
    rows = [[f"`{q['arm']}`", "" if q["rq2"]["REP_between_the_batches"] is None else _f(q["rq2"]["REP_between_the_batches"]),
             _range(q["rq2"]["jaccard_of_two_runs_one_from_each_period"]),
             q["rq2"]["jaccard_of_two_runs_one_from_each_period"]["n"]] for q in result["questions"]]
    out.append(md_table(["Review question", "REP between the two batches",
                         "REP between two single runs: mean (range)", "Pairs"], rows))

    out += ["", "## RQ3: within a period", ""]
    rows = []
    for q in result["questions"]:
        for name in ("A", "B"):
            d = q["rq3"][name]
            rows.append([f"`{q['arm']}`", name, d["runs"], _counts(d["included"]), _range(d["jaccard"]),
                         d["included_at_least_once"], d["included_by_every_run"]])
    out.append(md_table(["Review question", "Period", "Runs", "Included per run: range (mean)",
                         "Jaccard index of two runs: mean (range)", "Included at least once",
                         "Included by every run"], rows))

    if L["again"]:
        out += ["", "## RQ4: period A's requests, sent again", "",
                "A result is identical when every cell that Elicit wrote is the same as the first time. A result "
                "that is not identical is a new judgment; it is not added to period B's runs.", ""]
        rows, notes = [], []
        for q in result["questions"]:
            d = q["rq4"]
            hours = d["hours_later"]
            rows.append([f"`{q['arm']}`", d["sent_again"], d["identical"], d["not_identical"],
                         "" if not hours["n"] else f"{hours['min']:.1f} to {hours['max']:.1f}",
                         _range(d["new_judgments_jaccard_with_first"])])
            for r in d["runs"]:
                if not r["identical"]:
                    notes.append(f"- `{q['arm']}` run {r['run']} ({r['version']}), first sent as {r['first']}: "
                                 f"{r['cells_same']} of {r['cells_compared']} of Elicit's cells the same, "
                                 f"{r['reasons_same']} of {r['reasons_compared']} reasoning texts the same; "
                                 f"{r['included']} papers included now and {r['included_first']} the first time, "
                                 f"Jaccard index {_f(r['jaccard_with_first'])}.")
            if d["runs_whose_text_was_never_sent"]:
                notes.append(f"- `{q['arm']}`: runs {d['runs_whose_text_was_never_sent']} sent a text that had "
                             "never been sent, so they are not repeats.")
        out.append(md_table(["Review question", "Sent again", "Identical to the first result", "Not identical",
                             "Hours after the first sending", "New judgments: Jaccard index with the first "
                             "result, mean (range)"], rows))
        out += [""] + notes if notes else []
    return "\n".join(out)
