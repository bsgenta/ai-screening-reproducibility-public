"""RQ1: do the fresh judgments of the two periods differ by more than the fresh judgments
of one period differ among themselves?

The registered test for a review question is report.compare: REP between the runs of the
two periods, set against the REP of every relabelling of the runs in which each period keeps
as many runs with and without the question mark as it had.

This module holds what the plan asks for around that test:

  * Holm's correction of the p-values across the review questions;
  * the rule that a review question with fewer than five runs in a period is not tested;
  * three checks, each of which repeats the test with one thing changed:
      1. only the papers that were candidates in every run count, when the candidate
         lists of the runs differ;
      2. records that share a DOI are treated as the same paper;
      3. the runs are relabelled without regard to the question mark.

Which runs are analysed is decided before this module is called: pass batches that hold
the runs left after the plan's exclusions (see `load`).
"""
from __future__ import annotations

from dataclasses import replace

from . import measures as m
from .parse import load_batch, paper_key
from .report import _f, compare, md_table, question_mark_groups

MIN_RUNS = 5        # with fewer runs than this in a period, a review question is not tested
N_PERM = 99999      # every relabelling if there are no more than this many, else this many at random
SEED = 20261111     # for the random relabellings
LEVEL = 0.05


def holm(p_values, family=None):
    """Holm's correction. Returns the corrected p-values in the order given.

    The smallest p-value is multiplied by the number of tests in the family, the next
    smallest by one fewer, and so on. A corrected value is never smaller than the one
    before it and never above 1. A test passes at a level when its corrected p-value is
    at or below that level.

    `family` is the number of tests planned, for the case where some could not be made.
    """
    p_values = [float(p) for p in p_values]
    family = len(p_values) if family is None else int(family)
    if family < len(p_values):
        raise ValueError("the family cannot be smaller than the number of p-values")
    corrected, floor = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(sorted(range(len(p_values)), key=lambda i: p_values[i])):
        floor = max(floor, min(1.0, (family - rank) * p_values[i]))
        corrected[i] = floor
    return corrected


def load(derived_dir, label, arm, drop=()):
    """The batch of one label and arm, and the rows of candidates.csv for it.

    `drop` lists the numbers of the runs that the plan's exclusions leave out.
    """
    batch = load_batch(derived_dir, label, arm)
    dropped = set(drop)
    batch = replace(batch, runs=[r for r in batch.runs if r not in dropped])
    return batch, load_batch(derived_dir, label, arm, table="candidates").table


def included_sets(batch, identity=None, keep=None):
    """One set of included papers per run of a batch.

    identity: {key: identity} to use in place of the keys (check 2). A key it does not
              hold stands for itself.
    keep:     a set of keys; papers outside it do not count (check 1).

    With neither, this is batch.sets().
    """
    by_run = {r: set() for r in batch.runs}
    if len(batch.table):
        inc = batch.table[batch.table["included"].astype(int) == 1]
        for run, key in zip(inc["run"], inc["key"]):
            if run in by_run and (keep is None or key in keep):
                by_run[run].add(identity.get(key, key) if identity else key)
    return [by_run[r] for r in batch.runs]


def candidate_sets(batch, candidates):
    """The candidates of each run of a batch, from that batch's rows of candidates.csv."""
    by_run = {r: set() for r in batch.runs}
    for run, key in zip(candidates["run"], candidates["key"]):
        if run in by_run:
            by_run[run].add(key)
    return [by_run[r] for r in batch.runs]


def doi_identity(papers):
    """{key: identity} for every record of a table with the columns `key` and `doi`.

    A record that carries a DOI gets the identity "doi:<the DOI>", so that records sharing
    a DOI share an identity. A record without a DOI keeps its own key. The DOI is written
    as parse.paper_key writes it: lower case, without the address of the DOI resolver.
    """
    return {str(key): (paper_key(doi=doi) or str(key)) for key, doi in zip(papers["key"], papers["doi"])}


def _groups(batch_a, batch_b):
    groups_a, groups_b = question_mark_groups(batch_a), question_mark_groups(batch_b)
    return (groups_a, groups_b) if groups_a is not None and groups_b is not None else (None, None)


def _test(sets_a, sets_b, groups_a, groups_b, n_perm, seed):
    XA, XB, keys = m.align(sets_a, sets_b)
    result = m.permutation_test(XA, XB, n_perm=n_perm, seed=seed, groups_a=groups_a, groups_b=groups_b)
    result["papers"] = len(keys)
    return result


def checks(batch_a, batch_b, candidates_a, candidates_b, dois=None, n_perm=N_PERM, seed=SEED):
    """The three checks on the test for one review question.

    Each entry has `done`. A check that was made also has the REP, the mean REP of the
    relabellings and the p-value, as measures.permutation_test returns them, and `papers`,
    the number of papers included at least once. A check that was not made says `why`.

    dois: what doi_identity() returns, for check 2.
    """
    groups_a, groups_b = _groups(batch_a, batch_b)
    out = {}

    # 1. the papers that were candidates in every run
    lists = candidate_sets(batch_a, candidates_a) + candidate_sets(batch_b, candidates_b)
    if not lists or any(not c for c in lists):
        out["common_candidates"] = {"done": False, "why": "the candidates of at least one run are not in the tables"}
    elif all(c == lists[0] for c in lists):
        out["common_candidates"] = {"done": False, "why": "every run had the same candidates",
                                    "candidates": len(lists[0])}
    else:
        common = set.intersection(*lists)
        out["common_candidates"] = {
            "done": True, "candidates_in_every_run": len(common), "candidates_in_any_run": len(set.union(*lists)),
            **_test(included_sets(batch_a, keep=common), included_sets(batch_b, keep=common),
                    groups_a, groups_b, n_perm, seed)}

    # 2. records that share a DOI are the same paper
    records = set()
    for batch in (batch_a, batch_b):
        if len(batch.table):
            records |= set(batch.table.loc[batch.table["run"].isin(batch.runs), "key"])
    if dois is None:
        out["shared_doi"] = {"done": False, "why": "no table of DOIs was given"}
    elif records - set(dois):
        out["shared_doi"] = {"done": False, "why": f"the table of DOIs lacks {len(records - set(dois))} of the "
                                                   "records; build the tables again"}
    else:
        members = {}
        for key in records:
            members.setdefault(dois[key], set()).add(key)
        shared = [keys for keys in members.values() if len(keys) > 1]
        identity = {key: dois[key] for key in records}
        out["shared_doi"] = {
            "done": True, "records": len(records), "dois_shared": len(shared),
            "records_sharing_a_doi": sum(len(keys) for keys in shared),
            **_test(included_sets(batch_a, identity=identity), included_sets(batch_b, identity=identity),
                    groups_a, groups_b, n_perm, seed)}

    # 3. relabelling without regard to the question mark
    out["ignoring_question_mark"] = {
        "done": True, **_test(included_sets(batch_a), included_sets(batch_b), None, None, n_perm, seed)}
    return out


def rq1(batch_a, batch_b, candidates_a, candidates_b, dois=None, n_perm=N_PERM, seed=SEED):
    """The registered test for one review question, with its three checks."""
    out = {"arm": batch_a.arm, "label_A": batch_a.label, "label_B": batch_b.label,
           "n_A": len(batch_a.runs), "n_B": len(batch_b.runs)}
    if min(out["n_A"], out["n_B"]) < MIN_RUNS:
        out.update(tested=False, why=f"fewer than {MIN_RUNS} runs in a period")
        return out
    primary = compare(batch_a, batch_b, n_perm=n_perm, seed=seed)
    primary.pop("pooled_frequencies", None)
    out.update(tested=True, primary=primary,
               checks=checks(batch_a, batch_b, candidates_a, candidates_b, dois, n_perm, seed))
    return out


def across_questions(results, family=None, level=LEVEL):
    """Add Holm's correction to the results of rq1() for the review questions.

    The family is every review question passed in, tested or not, unless `family` says
    otherwise. Each tested question gains `p_holm` and `periods_differ`.
    """
    tested = [r for r in results if r.get("tested")]
    corrected = holm([r["primary"]["p_value"] for r in tested], len(results) if family is None else family)
    for result, p in zip(tested, corrected):
        result["p_holm"] = p
        result["periods_differ"] = bool(p <= level + 1e-12)
    return results


CHECK_NAMES = {
    "common_candidates": "Candidates in every run",
    "shared_doi": "Shared DOI = same paper",
    "ignoring_question_mark": "Ignoring the question mark",
}


def _relabellings(result):
    return f"{result['n_splits']}" + (", all" if result["method"] == "exact" else ", at random")


def render(results, level=LEVEL):
    """Markdown for the results of across_questions(). It holds counts and statistics only."""
    out = ["## RQ1: do the two periods differ?", "",
           "REP between the two periods, next to the REP of the relabellings in which each period keeps as "
           "many runs with and without the question mark as it had. The p-value is the share of relabellings "
           "whose REP is at or below the observed REP.", ""]
    rows = []
    for r in results:
        if not r.get("tested"):
            rows.append([f"`{r['arm']}`", r["n_A"], r["n_B"], "", "", "", "", "", f"not tested: {r['why']}"])
            continue
        p = r["primary"]
        rows.append([f"`{r['arm']}`", r["n_A"], r["n_B"], _f(p["REP"]), _f(p["null_mean"]), _relabellings(p),
                     _f(p["p_value"], 4), _f(r["p_holm"], 4) if "p_holm" in r else "",
                     ("yes" if r["periods_differ"] else "no") if "periods_differ" in r else ""])
    out.append(md_table(["Review question", "Runs A", "Runs B", "REP", "Mean REP of relabellings", "Relabellings",
                         "p", "p after Holm", f"Periods differ at {level:g}"], rows))
    rows = []
    for r in results:
        for name, title in CHECK_NAMES.items():
            c = (r.get("checks") or {}).get(name)
            if c is None:
                continue
            if not c["done"]:
                rows.append([f"`{r['arm']}`", title, "", "", "", "", "", f"not made: {c['why']}"])
                continue
            note = ""
            if name == "common_candidates":
                note = f"{c['candidates_in_every_run']} of {c['candidates_in_any_run']} candidates were in every run"
            elif name == "shared_doi":
                note = f"{c['records_sharing_a_doi']} of {c['records']} records share a DOI with another record"
            rows.append([f"`{r['arm']}`", title, c["papers"], _f(c["REP"]), _f(c["null_mean"]), _relabellings(c),
                         _f(c["p_value"], 4), note])
    if rows:
        out += ["", "### Checks", "",
                "Each check repeats the test with one thing changed. Its p-value is not corrected and decides "
                "nothing; it is there to be read next to the test above.", "",
                md_table(["Review question", "Check", "Papers ever included", "REP", "Mean REP of relabellings",
                          "Relabellings", "p", "Note"], rows)]
    return "\n".join(out)
