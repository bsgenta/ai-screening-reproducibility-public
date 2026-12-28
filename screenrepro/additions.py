"""Analyses added after the plan was registered on 15 November 2026. None of them is in the plan.

They read the runs that the registered analysis reads (main_study.period decides which
runs count) and leave the registered analysis and its report as they are.

1. agreement      percent agreement, next to the Jaccard index and REP
2. rep_by_runs    REP between k runs of one period and k runs of the other, for every k
3. repeats        the requests that were sent again, paper by paper
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd

from . import main_study
from . import measures as m
from .parse import read_export_table
from .report import PAPER_FACTS, check_replays, md_table

CITATIONS = "Citation count"
PUBLISHED_REPEATS = "repeats_by_paper.csv"    # the paper-by-paper table, for readers without the raw outputs


def spread(values):
    values = [float(v) for v in values]
    if not values:
        return {"n": 0, "mean": None, "min": None, "max": None}
    return {"n": len(values), "mean": float(np.mean(values)), "min": min(values), "max": max(values)}


# --------------------------------------------------------------------------
# 1. percent agreement
# --------------------------------------------------------------------------
def screened_sets(batch):
    """The papers that each run of a batch gave a decision on: one set of keys per run."""
    by_run = {r: set() for r in batch.runs}
    for run, key in zip(batch.table["run"], batch.table["key"]):
        if run in by_run:
            by_run[run].add(key)
    return [by_run[r] for r in batch.runs]


def percent_agreement(included_x, included_y, screened_x, screened_y):
    """Two runs: the share of the papers that both screened on which their decisions are the same.

    A paper that both runs excluded counts as an agreement, like a paper that both included.
    """
    both = set(screened_x) & set(screened_y)
    if not both:
        raise ValueError("the two runs screened no paper in common")
    return 1.0 - len((set(included_x) ^ set(included_y)) & both) / len(both)


def batch_agreement(included_a, included_b, screened_a, screened_b):
    """Two batches: one minus the mean absolute difference between their inclusion frequencies,
    over the papers that every run of both batches screened.

    With one run in each batch this is percent_agreement. The total difference, the sum of
    |a - b| over the papers, is also what separates REP from 1: REP = 1 - sum |a - b| / sum max(a, b).
    Percent agreement divides the same total by the number of screened papers.
    """
    if not included_a or not included_b:
        raise ValueError("a batch needs at least one run")
    papers = set.intersection(*(set(s) for s in list(screened_a) + list(screened_b)))
    if not papers:
        raise ValueError("no paper was screened by every run of both batches")

    def counts(runs):
        """In how many of the runs each paper was included."""
        n = {}
        for included in runs:
            for key in set(included) & papers:
                n[key] = n.get(key, 0) + 1
        return n

    a, b, runs_a, runs_b = counts(included_a), counts(included_b), len(included_a), len(included_b)
    # whole numbers until the last step, so that the result does not depend on the order of the papers
    difference = sum(abs(a.get(key, 0) * runs_b - b.get(key, 0) * runs_a) for key in set(a) | set(b)) / (runs_a * runs_b)
    return {"agreement": 1.0 - difference / len(papers), "papers": len(papers), "total_difference": float(difference)}


def agreement(batch_a, batch_b):
    """Percent agreement wherever the registered analysis gives a Jaccard index or REP for the two periods."""
    Ia, Ib, Sa, Sb = batch_a.sets(), batch_b.sets(), screened_sets(batch_a), screened_sets(batch_b)

    def within(included, screened):
        return spread(percent_agreement(included[i], included[j], screened[i], screened[j])
                      for i, j in itertools.combinations(range(len(included)), 2))

    return {
        "two_runs_one_from_each_period": spread(percent_agreement(x, y, sx, sy)
                                                for x, sx in zip(Ia, Sa) for y, sy in zip(Ib, Sb)),
        "the_two_batches": batch_agreement(Ia, Ib, Sa, Sb),
        "two_runs_of_one_period": {"A": within(Ia, Sa), "B": within(Ib, Sb)},
        "screened_per_run": spread(len(s) for s in Sa + Sb),
    }


# --------------------------------------------------------------------------
# 2. REP by the number of runs taken from each period
# --------------------------------------------------------------------------
def _frequencies_of_every_choice(X, k):
    """The inclusion frequencies of every choice of k of the runs in X: one row per choice."""
    n = X.shape[0]
    choices = list(itertools.combinations(range(n), k))
    pick = np.zeros((len(choices), n))
    for i, rows in enumerate(choices):
        pick[i, list(rows)] = 1.0
    return pick @ X / k, choices


def _rep_of_every_pair(FA, FB):
    """REP of every row of FA with every row of FB (1 where neither row includes anything)."""
    out = np.ones((FA.shape[0], FB.shape[0]))
    for i, a in enumerate(FA):
        top, bottom = np.minimum(a, FB).sum(axis=1), np.maximum(a, FB).sum(axis=1)
        np.divide(top, bottom, out=out[i], where=bottom > 0)
    return out


def _summary(k, values):
    values = np.asarray(values, dtype=float)
    return {"runs": k, "choices": int(values.size), "mean": float(values.mean()),
            "min": float(values.min()), "max": float(values.max())}


def rep_by_runs(sets_a, sets_b):
    """REP between k runs of period A and k runs of period B, for every k and every choice of the runs.

    One entry for each k from 1 to the smaller number of runs. `choices` is the number of
    ways to choose k runs of A times the number of ways to choose k runs of B; `mean`,
    `min` and `max` are taken over the REP of all of them. Nothing is drawn at random.

    For one choice, a paper's frequency on each side is the share of the k chosen runs
    that included it, and REP is the sum of the smaller frequencies over the sum of the
    larger ones.

    k = 1 gives the Jaccard index of two single runs, one from each period, over every
    pair. When k is the number of runs in both periods there is one choice, and its REP
    is the REP between the two batches.
    """
    if not sets_a or not sets_b:
        raise ValueError("each period needs at least one run")
    XA, XB, _ = m.align(sets_a, sets_b)
    out = []
    for k in range(1, min(len(sets_a), len(sets_b)) + 1):
        FA, _ = _frequencies_of_every_choice(XA, k)
        FB, _ = _frequencies_of_every_choice(XB, k)
        out.append(_summary(k, _rep_of_every_pair(FA, FB)))
    return out


def rep_by_runs_within(sets):
    """The same with both sets of k runs taken from one period.

    Over every two sets of k runs that have no run in common, so k goes up to half the
    number of runs. k = 1 gives the Jaccard index of two runs of the period, over every pair.
    """
    X, _, _ = m.align(sets, [])
    out = []
    for k in range(1, len(sets) // 2 + 1):
        F, choices = _frequencies_of_every_choice(X, k)
        R = _rep_of_every_pair(F, F)
        apart = [(i, j) for i, j in itertools.combinations(range(len(choices)), 2)
                 if not set(choices[i]) & set(choices[j])]
        out.append(_summary(k, [R[i, j] for i, j in apart]))
    return out


# --------------------------------------------------------------------------
# 3. the requests that were sent again, paper by paper
# --------------------------------------------------------------------------
def _name(column):
    return "changed_" + column.lower().replace(" ", "_")


def compare_records(first_csv, again_csv, id_column="Paper ID"):
    """A request sent again, paper by paper: one row per paper.

    record_changed          what Elicit lists about the paper differs between the two files, in any
                            column that describes the paper other than the citation count
                            (title, abstract, authors, DOI, venue, year)
    citation_count_changed  the citation count differs
    judged_again            at least one cell that Elicit wrote about the paper differs: its decision,
                            a score or a reasoning text
    cells_changed           how many of those cells differ
    changed_<column>        that column of the record differs
    """
    tables = []
    for path in (first_csv, again_csv):
        df = read_export_table(path)
        if id_column not in df.columns:
            raise ValueError(f"{path} has no column '{id_column}'; its columns are {list(df.columns)}")
        if df[id_column].duplicated().any():
            raise ValueError(f"{path} lists the same '{id_column}' more than once")
        tables.append(df.set_index(id_column))
    a, b = tables
    if list(a.columns) != list(b.columns):
        raise ValueError(f"{first_csv} and {again_csv} do not have the same columns")
    if len(a) != len(b) or set(a.index) != set(b.index):
        raise ValueError(f"{first_csv} and {again_csv} do not list the same papers")
    b = b.loc[a.index]
    record = [c for c in a.columns if c in PAPER_FACTS and c != CITATIONS]
    elicit = [c for c in a.columns if c not in PAPER_FACTS]
    differs = pd.DataFrame(a.to_numpy() != b.to_numpy(), columns=a.columns)
    out = pd.DataFrame({"paper": list(a.index)})
    out["record_changed"] = differs[record].any(axis=1).astype(int)
    out["citation_count_changed"] = differs[CITATIONS].astype(int) if CITATIONS in differs else 0
    out["judged_again"] = differs[elicit].any(axis=1).astype(int)
    out["cells_changed"] = differs[elicit].sum(axis=1).astype(int)
    for column in record:
        out[_name(column)] = differs[column].astype(int)
    return out


def repeats_by_paper(raw_root, replay_rows, label, id_column="Paper ID"):
    """Every screening request under `label` that repeats an earlier one: one row per paper and repeat.

    replay_rows: what report.check_replays returns for the label; it says which run sent each text first.
    """
    raw_root, frames = Path(raw_root), []

    def export(lab, arm, run):
        return raw_root / lab / arm / f"run-{int(run):03d}" / "exports" / "screen.csv"

    for row in replay_rows:
        first = row["first"]
        if first is None or row.get("kind") != "review":
            continue
        table = compare_records(export(first["label"], first["arm"], first["run"]),
                                export(label, row["arm"], row["run"]), id_column)
        for position, (name, value) in enumerate((("label", label), ("arm", row["arm"]), ("run", int(row["run"])),
                                                  ("first_label", first["label"]), ("first_run", int(first["run"])))):
            table.insert(position, name, value)
        frames.append(table)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def summarise_repeats(table):
    """What the paper-by-paper table says about the repeats of one review question."""
    if table.empty:
        return {"repeats": 0}
    per_run = {int(run): t for run, t in table.groupby("run")}
    runs = sorted(per_run)

    def papers(run, condition):
        t = per_run[run]
        return set(t.loc[condition(t), "paper"])

    judged = {r: papers(r, lambda t: t["judged_again"] == 1) for r in runs}
    changed = {r: papers(r, lambda t: t["record_changed"] == 1) for r in runs}
    cited = {r: papers(r, lambda t: (t["citation_count_changed"] == 1) & (t["record_changed"] == 0)) for r in runs}
    fields = [c for c in table.columns if c.startswith("changed_")]
    return {
        "repeats": len(runs),
        "papers": spread(len(per_run[r]) for r in runs),
        "judged_again": spread(len(judged[r]) for r in runs),
        "returned_word_for_word": spread(len(per_run[r]) - len(judged[r]) for r in runs),
        "record_changed": spread(len(changed[r]) for r in runs),
        "repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed":
            sum(judged[r] == changed[r] for r in runs),
        "judged_again_with_no_change_in_the_record": sum(len(judged[r] - changed[r]) for r in runs),
        "record_changed_and_not_judged_again": sum(len(changed[r] - judged[r]) for r in runs),
        "the_same_papers_judged_again_in_every_repeat": all(judged[r] == judged[runs[0]] for r in runs),
        "the_same_records_changed_in_every_repeat": all(changed[r] == changed[runs[0]] for r in runs),
        "only_the_citation_count_changed": spread(len(cited[r]) for r in runs),
        "only_the_citation_count_changed_and_judged_again": sum(len(cited[r] & judged[r]) for r in runs),
        "records_changed_by_column": {c[len("changed_"):]: spread(int(per_run[r][c].sum()) for r in runs)
                                      for c in fields},
    }


def published_repeats(derived_dir, label, arm):
    """The rows of the published paper-by-paper table for one label and review question.

    For readers without Elicit's raw outputs. scripts/09_additions.py wrote the table where
    the raw outputs are kept, and it is published with the run-level tables.
    """
    path = Path(derived_dir) / PUBLISHED_REPEATS
    if not path.exists():
        raise main_study.Incomplete(f"neither the raw outputs nor {path.name} is here, so the requests sent "
                                    "again cannot be compared paper by paper")
    table = pd.read_csv(path, dtype={"label": str, "arm": str, "first_label": str, "paper": str})
    table = table[(table["label"] == label) & (table["arm"] == arm)].reset_index(drop=True)
    table = table.dropna(axis=1, how="all")           # a column that this review question's files do not have
    counts = [c for c in table.columns if c not in ("label", "arm", "first_label", "paper")]
    return table.astype({c: int for c in counts})


def repeats(decisions, raw_root, label, arm, id_column="Paper ID", derived_dir=None):
    """The repeats of one review question: the summary, and the paper-by-paper table behind it.

    Without the folder of raw outputs, what the comparison found where they are kept is read
    from the published tables (main_study.replay_checks and published_repeats).
    """
    raw_root = Path(raw_root)
    derived_dir = raw_root.parent / "derived" if derived_dir is None else Path(derived_dir)
    if raw_root.exists():
        found = check_replays(raw_root, label, arm, id_column=id_column)
    else:
        found = main_study.replay_checks(raw_root, label, arm, id_column, derived_dir)
    rows = [row for row in found if row["first"] is not None and row.get("kind") == "review"]
    if raw_root.exists():
        table = repeats_by_paper(raw_root, rows, label, id_column)
    else:
        table = published_repeats(derived_dir, label, arm) if rows else pd.DataFrame()
    summary = summarise_repeats(table)

    def sets(lab, a, run):
        mine = decisions[(decisions["label"] == lab) & (decisions["arm"] == a) & (decisions["run"] == run)]
        return set(mine.loc[mine["included"].astype(int) == 1, "key"]), set(mine["key"])

    agreements, jaccards, flipped = [], [], []
    for row in rows:
        now, now_screened = sets(label, arm, row["run"])
        was, was_screened = sets(row["first"]["label"], row["first"]["arm"], row["first"]["run"])
        agreements.append(percent_agreement(now, was, now_screened, was_screened))
        jaccards.append(1.0 if not (now or was) else len(now & was) / len(now | was))
        flipped.append(len((now ^ was) & now_screened & was_screened))
    summary.update(percent_agreement_with_the_first_result=spread(agreements),
                   jaccard_with_the_first_result=spread(jaccards), decisions_changed=spread(flipped))
    return summary, table


# --------------------------------------------------------------------------
# everything, and the report
# --------------------------------------------------------------------------
def analyse(derived_dir, raw_root, cfg, label_a, label_b, label_again=None, planned=main_study.PLANNED_RUNS,
            closed=False, id_column="Paper ID"):
    """The three additions for every review question.

    Returns (numbers, table): plain numbers and strings, and the paper-by-paper table of
    the repeats (None without label_again). Like the registered analysis, it stops if the
    tables are out of date or a period lacks runs, unless `closed`.
    """
    derived_dir, raw_root = Path(derived_dir), Path(raw_root)
    labels = [label for label in (label_a, label_b, label_again) if label]
    if not main_study.tables_are_current(derived_dir, raw_root, labels):
        raise main_study.Incomplete("the run-level tables do not list the runs that are stored: "
                                    "run scripts/02_build_tables.py")
    questions = main_study.review_questions(cfg)
    periods = {arm: {"A": main_study.period(derived_dir, raw_root, cfg, label_a, arm, id_column),
                     "B": main_study.period(derived_dir, raw_root, cfg, label_b, arm, id_column)} for arm in questions}
    short = [f"{arm}, period {name}: {p['analysed']} of {planned}" for arm, both in periods.items()
             for name, p in both.items() if p["analysed"] < planned]
    if short and not closed:
        raise main_study.Incomplete("not every review question has its planned runs (" + "; ".join(short) + ").")

    decisions = pd.read_csv(derived_dir / "decisions.csv", dtype={"key": str, "key_linked": str, "decision_raw": str})
    out, tables = [], []
    for arm in questions:
        A, B = periods[arm]["A"]["batch"], periods[arm]["B"]["batch"]
        sets_a, sets_b = A.sets(), B.sets()
        XA, XB, _ = m.align(sets_a, sets_b)
        entry = {
            "arm": arm,
            "runs": {"A": len(sets_a), "B": len(sets_b)},
            "registered": {"REP_between_the_batches": m.rep(XA, XB),
                           "jaccard_two_runs_one_from_each_period": main_study.rq2(A, B),
                           "jaccard_two_runs_of_one_period": {"A": main_study.rq3(A)["jaccard"],
                                                              "B": main_study.rq3(B)["jaccard"]}},
            "percent_agreement": agreement(A, B),
            "rep_by_runs": {"between_the_periods": rep_by_runs(sets_a, sets_b),
                            "same_period": {"A": rep_by_runs_within(sets_a), "B": rep_by_runs_within(sets_b)}},
            "repeats": None,
        }
        if label_again:
            entry["repeats"], table = repeats(decisions, raw_root, label_again, arm, id_column, derived_dir)
            if not table.empty:
                tables.append(table)
        out.append(entry)
    numbers = main_study.plain({"labels": {"A": label_a, "B": label_b, "again": label_again},
                                "planned_runs": planned, "closed": bool(closed), "questions": out})
    return numbers, (pd.concat(tables, ignore_index=True) if tables else None)


def _f(x, digits=3):
    return "n/a" if x is None else f"{x:.{digits}f}"


def _mr(s, digits=3):
    return "n/a" if not s or s.get("mean") is None else f"{_f(s['mean'], digits)} ({_f(s['min'], digits)} to {_f(s['max'], digits)})"


def _range(s):
    if not s or s.get("mean") is None:
        return "n/a"
    low, high = int(s["min"]), int(s["max"])
    return f"{low}" if low == high else f"{low} to {high}"


def render(result):
    """The report in Markdown: for each addition, how it is computed and what it gives."""
    qs = result["questions"]
    lines = ["# Additions to the registered analysis", "",
             "None of this is in the plan registered on 15 November 2026. It uses the runs of the registered "
             "analysis and changes nothing in `reports/main_study.md`. "
             f"Period A is `{result['labels']['A']}`, period B is `{result['labels']['B']}`"
             + (f", and period A's requests sent again are `{result['labels']['again']}`." if result["labels"]["again"]
                else "."), ""]

    # ---- 1
    lines += ["## 1. Percent agreement, next to the Jaccard index and REP", "",
              "How it is computed. For two runs: the number of papers on which the two runs made the same decision "
              "(both included it, or both excluded it), divided by the number of papers that both runs screened. "
              "The Jaccard index of the same two runs counts only papers that at least one of them included: "
              "papers included by both, divided by papers included by either.", "",
              "For the two batches: one minus the mean, over the papers screened by every run, of the absolute "
              "difference between the paper's inclusion frequency in period A and in period B. With one run in each "
              "batch this is the percent agreement of the two runs. It and REP are built from the same total "
              "difference, the sum of |a - b| over the papers: percent agreement divides it by the number of "
              "screened papers, REP by the sum of max(a, b).", ""]
    lines += [md_table(
        ["Review question", "Papers screened", "Two runs, one from each period: Jaccard index",
         "Two runs, one from each period: percent agreement", "The two batches: REP",
         "The two batches: percent agreement"],
        [[f"`{q['arm']}`", _range(q["percent_agreement"]["screened_per_run"]),
          _mr(q["registered"]["jaccard_two_runs_one_from_each_period"]),
          _mr(q["percent_agreement"]["two_runs_one_from_each_period"]),
          _f(q["registered"]["REP_between_the_batches"]),
          _f(q["percent_agreement"]["the_two_batches"]["agreement"])] for q in qs]), "",
        "Mean (smallest to largest) over the pairs of runs. Within one period:", "",
        md_table(["Review question", "Period", "Two runs: Jaccard index", "Two runs: percent agreement"],
                 [[f"`{q['arm']}`", name, _mr(q["registered"]["jaccard_two_runs_of_one_period"][name]),
                   _mr(q["percent_agreement"]["two_runs_of_one_period"][name])] for q in qs for name in ("A", "B")]),
        ""]

    # ---- 2
    lines += ["## 2. REP by the number of runs taken from each period", "",
              "No run was added: every value comes from the runs of the registered analysis. "
              "How it is computed, for one review question and one number of runs k:", "",
              "1. Choose k of the runs of period A and k of the runs of period B.",
              "2. For each paper, a is the share of the k chosen runs of period A that included it, and b is the "
              "share of the k chosen runs of period B that included it.",
              "3. The REP of this choice is the sum over the papers of the smaller of a and b, divided by the sum "
              "over the papers of the larger of a and b. A paper that none of the chosen runs included adds nothing "
              "to either sum.",
              "4. Steps 1 to 3 are repeated for every possible choice. The table gives the mean of the REP values, "
              "and the smallest and the largest. Nothing is drawn at random.", "",
              "With k = 1, a choice is two single runs, one from each period, and its REP is their Jaccard index: "
              "the mean is the registered answer to RQ2. When k is the number of runs in each period, there is one "
              "choice, all runs against all runs: the registered REP between the periods.", "",
              "\"Same period\" is the same calculation with both sets of k runs taken from one period, over every "
              "two sets that have no run in common, which is possible up to half the number of runs. The value is "
              "the mean of period A's and period B's.", ""]
    for q in qs:
        between = q["rep_by_runs"]["between_the_periods"]
        same = {name: {e["runs"]: e for e in q["rep_by_runs"]["same_period"][name]} for name in ("A", "B")}
        rows = []
        for e in between:
            k = e["runs"]
            both = [same[name][k] for name in ("A", "B") if k in same[name]]
            rows.append([k, f"{e['choices']:,}", _f(e["mean"]), f"{_f(e['min'])} to {_f(e['max'])}",
                         _f(np.mean([s["mean"] for s in both])) if len(both) == 2 else "",
                         f"{both[0]['choices']:,}" if len(both) == 2 else ""])
        lines += [f"`{q['arm']}`", "",
                  md_table(["Runs from each period (k)", "Choices", "REP between the periods: mean",
                            "Smallest to largest", "Same period: mean REP", "Choices in each period"], rows), ""]

    # ---- 3
    if any(q["repeats"] and q["repeats"]["repeats"] for q in qs):
        lines += ["## 3. The requests that were sent again, paper by paper", "",
                  "How it is computed. Each request sent again is set beside the first result for the same request, "
                  "paper by paper, from the two result files that Elicit returned. A paper was **judged again** if at "
                  "least one cell that Elicit wrote about it differs between the two files: its decision, a score or "
                  "a reasoning text. Otherwise its answer came back word for word. A paper's **record changed** if "
                  "what Elicit lists about the paper differs between the two files in any column that describes the "
                  "paper other than the citation count: title, abstract, authors, DOI, venue or year.", ""]
        with_repeats = [q for q in qs if q["repeats"] and q["repeats"]["repeats"]]
        lines += [md_table(
            ["Review question", "Repeats", "Papers", "Judged again", "Returned word for word", "Record changed",
             "Repeats in which the papers judged again are exactly the papers whose record changed",
             "Only the citation count changed", "of which judged again"],
            [[f"`{q['arm']}`", q["repeats"]["repeats"], _range(q["repeats"]["papers"]),
              _range(q["repeats"]["judged_again"]), _range(q["repeats"]["returned_word_for_word"]),
              _range(q["repeats"]["record_changed"]),
              f"{q['repeats']['repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed']} of "
              f"{q['repeats']['repeats']}",
              _range(q["repeats"]["only_the_citation_count_changed"]),
              q["repeats"]["only_the_citation_count_changed_and_judged_again"]] for q in with_repeats]), "",
            "Counts are per repeat; a range is given where the repeats differ.", "",
            md_table(["Review question", "Records that changed, by column",
                      "The same papers judged again in every repeat", "Decisions changed per repeat: mean (range)",
                      "Jaccard index with the first result", "Percent agreement with the first result"],
                     [[f"`{q['arm']}`",
                       ", ".join(f"{name.replace('_', ' ')} {_range(s)}"
                                 for name, s in q["repeats"]["records_changed_by_column"].items()),
                       "yes" if q["repeats"]["the_same_papers_judged_again_in_every_repeat"] else "no",
                       f"{_f(q['repeats']['decisions_changed']['mean'], 1)} ({_range(q['repeats']['decisions_changed'])})",
                       _mr(q["repeats"]["jaccard_with_the_first_result"]),
                       _mr(q["repeats"]["percent_agreement_with_the_first_result"])] for q in with_repeats]), "",
            "The paper-by-paper table is `data/derived/repeats_by_paper.csv`: one row per paper and repeat, with "
            "Elicit's paper ID and these flags, and no text.", ""]
    return "\n".join(lines).rstrip()
