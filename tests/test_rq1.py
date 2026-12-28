import math

import numpy as np
import pandas as pd
import pytest

from screenrepro import measures as m
from screenrepro import rq1
from screenrepro.parse import Batch

MARKS = ["m1-000", "m1-001", "m1-010", "m0-000", "m0-001"]      # three keep the question mark, two drop it


def batch(label, sets, universe, versions=MARKS, arm="q"):
    """A batch in which every run screened the papers of `universe` and included those of its set."""
    runs = list(range(1, len(sets) + 1))
    table = pd.DataFrame([{"label": label, "arm": arm, "run": run, "key": key, "key_linked": key,
                           "included": int(key in included)}
                          for run, included in zip(runs, sets) for key in universe])
    info = pd.DataFrame({"label": label, "arm": arm, "run": runs, "status": "completed",
                         "version": list(versions)[:len(runs)]})
    return Batch(label, arm, runs, table, info)


def candidates(label, lists, arm="q"):
    return pd.DataFrame([{"label": label, "arm": arm, "run": run, "key": key, "rank": rank, "included": 1}
                         for run, keys in enumerate(lists, start=1)
                         for rank, key in enumerate(sorted(keys), start=1)],
                        columns=["label", "arm", "run", "key", "rank", "included"])


def paper_x_is_missing_from_period_b():
    """Period A: every run has the candidates a, b, c, x and includes a, b, x.
    Period B: the search no longer returns x; every run includes a, b."""
    a = batch("A", [{"a", "b", "x"}] * 5, ["a", "b", "c", "x"])
    b = batch("B", [{"a", "b"}] * 5, ["a", "b", "c"])
    return a, b, candidates("A", [{"a", "b", "c", "x"}] * 5), candidates("B", [{"a", "b", "c"}] * 5)


# --------------------------------------------------------------------------
# Holm's correction
# --------------------------------------------------------------------------
def test_holm_on_worked_examples():
    assert rq1.holm([0.004, 0.02, 0.30]) == pytest.approx([0.012, 0.04, 0.30])
    assert rq1.holm([0.03, 0.04, 0.20]) == pytest.approx([0.09, 0.09, 0.20])     # 0.04 * 2 is raised to 0.09
    assert rq1.holm([0.20, 0.03, 0.04]) == pytest.approx([0.20, 0.09, 0.09])     # the order given is kept
    assert rq1.holm([0.6, 0.5]) == pytest.approx([1.0, 1.0])                     # never above 1
    assert rq1.holm([0.01, 0.01], family=3) == pytest.approx([0.03, 0.03])       # a third test was planned
    assert rq1.holm([]) == []
    with pytest.raises(ValueError):
        rq1.holm([0.1, 0.2], family=1)


def test_holm_agrees_with_the_step_down_thresholds():
    rng = np.random.default_rng(0)
    for _ in range(300):
        p = list(rng.random(3) * 0.1)
        passed = [c <= 0.05 for c in rq1.holm(p)]
        expected, alive = [False] * 3, True
        for rank, i in enumerate(sorted(range(3), key=lambda i: p[i])):     # 0.05/3, then 0.05/2, then 0.05
            alive = alive and p[i] <= 0.05 / (3 - rank)                      # stop at the first failure
            expected[i] = alive
        assert passed == expected


# --------------------------------------------------------------------------
# the sets the checks are made on
# --------------------------------------------------------------------------
def test_included_sets_with_nothing_changed_are_the_batch_sets():
    a, _, _, _ = paper_x_is_missing_from_period_b()
    assert rq1.included_sets(a) == a.sets() == [{"a", "b", "x"}] * 5
    assert rq1.included_sets(a, keep={"a", "c"}) == [{"a"}] * 5
    assert rq1.included_sets(a, identity={"a": "A", "b": "A"}) == [{"A", "x"}] * 5


def test_doi_identity_joins_records_that_share_a_doi():
    papers = pd.DataFrame({"key": ["elicit:1", "elicit:2", "elicit:3", "elicit:4", "elicit:5"],
                           "doi": ["10.1/X", "https://doi.org/10.1/x", "", float("nan"), "10.2/y"]})
    assert rq1.doi_identity(papers) == {"elicit:1": "doi:10.1/x", "elicit:2": "doi:10.1/x", "elicit:3": "elicit:3",
                                        "elicit:4": "elicit:4", "elicit:5": "doi:10.2/y"}


# --------------------------------------------------------------------------
# check 1: the papers that were candidates in every run
# --------------------------------------------------------------------------
def test_check_on_common_candidates_when_the_lists_differ():
    a, b, ca, cb = paper_x_is_missing_from_period_b()
    result = rq1.rq1(a, b, ca, cb)
    # the test itself: x is in every run of A and in none of B
    assert result["tested"] and result["primary"]["REP"] == pytest.approx(2 / 3)
    assert result["primary"]["within_groups"] and result["primary"]["n_splits"] == math.comb(6, 3) * math.comb(4, 2)
    assert result["primary"]["p_value"] == pytest.approx(2 / 120)      # only the split observed and its mirror
    # the check: x was not a candidate in period B, so it does not count
    check = result["checks"]["common_candidates"]
    assert check["done"] and check["candidates_in_every_run"] == 3 and check["candidates_in_any_run"] == 4
    assert check["REP"] == 1.0 and check["p_value"] == 1.0 and check["papers"] == 2
    assert check["within_groups"] and check["n_splits"] == 120


def test_check_on_common_candidates_is_not_made_when_every_run_had_the_same():
    a, b, ca, _ = paper_x_is_missing_from_period_b()
    same = rq1.checks(a, b, ca, candidates("B", [{"a", "b", "c", "x"}] * 5))["common_candidates"]
    assert same == {"done": False, "why": "every run had the same candidates", "candidates": 4}
    missing = rq1.checks(a, b, ca, candidates("B", []))["common_candidates"]
    assert not missing["done"] and "not in the tables" in missing["why"]


# --------------------------------------------------------------------------
# check 2: records that share a DOI
# --------------------------------------------------------------------------
def test_check_that_treats_records_sharing_a_doi_as_one_paper():
    universe = ["elicit:1", "elicit:2", "elicit:3"]
    a = batch("A", [{"elicit:1", "elicit:3"}] * 5, universe)        # period A got one record of the paper,
    b = batch("B", [{"elicit:2", "elicit:3"}] * 5, universe)        # period B another record of the same paper
    cands = candidates("A", [set(universe)] * 5), candidates("B", [set(universe)] * 5)
    dois = rq1.doi_identity(pd.DataFrame({"key": universe + ["elicit:9"],
                                          "doi": ["10.1/X", "https://doi.org/10.1/x", "", "10.1/x"]}))
    result = rq1.rq1(a, b, *cands, dois=dois)
    assert result["primary"]["REP"] == pytest.approx(1 / 3)
    check = result["checks"]["shared_doi"]
    assert check["done"] and check["REP"] == 1.0 and check["p_value"] == 1.0 and check["papers"] == 2
    assert (check["records"], check["dois_shared"], check["records_sharing_a_doi"]) == (3, 1, 2)

    assert rq1.checks(a, b, *cands)["shared_doi"] == {"done": False, "why": "no table of DOIs was given"}
    del dois["elicit:3"]
    stale = rq1.checks(a, b, *cands, dois=dois)["shared_doi"]
    assert not stale["done"] and stale["why"].startswith("the table of DOIs lacks 1 of the records")


# --------------------------------------------------------------------------
# check 3: relabelling without regard to the question mark
# --------------------------------------------------------------------------
def test_check_that_ignores_the_question_mark():
    # runs that drop the question mark include q as well; period A holds four of them, period B one
    drop, keep = {"a", "q"}, {"a"}
    a = batch("A", [drop] * 4 + [keep], ["a", "q"], ["m0-000", "m0-001", "m0-010", "m0-011", "m1-000"])
    b = batch("B", [keep] * 4 + [drop], ["a", "q"], ["m1-001", "m1-010", "m1-011", "m1-100", "m0-100"])
    cands = candidates("A", [{"a", "q"}] * 5), candidates("B", [{"a", "q"}] * 5)
    result = rq1.rq1(a, b, *cands)
    # within the groups every relabelling gives the same batches, so the test sees no difference
    assert result["primary"]["REP"] == pytest.approx(1.2 / 1.8)
    assert result["primary"]["within_groups"] and result["primary"]["n_splits"] == 25
    assert result["primary"]["p_value"] == 1.0
    # without the groups, the uneven mix of versions looks like a difference between the periods
    check = result["checks"]["ignoring_question_mark"]
    assert check["done"] and not check["within_groups"] and check["method"] == "exact"
    assert check["n_splits"] == math.comb(10, 5) and check["p_value"] == pytest.approx(52 / 252)
    XA, XB, _ = m.align(a.sets(), b.sets())
    plain = m.permutation_test(XA, XB, n_perm=rq1.N_PERM, seed=rq1.SEED)
    assert {k: check[k] for k in plain} == plain

    # more relabellings than n_perm: that many are drawn at random, and the seed fixes them
    few = rq1.checks(a, b, *cands, n_perm=50, seed=3)["ignoring_question_mark"]
    again = rq1.checks(a, b, *cands, n_perm=50, seed=3)["ignoring_question_mark"]
    assert few["method"] == "monte_carlo" and few["n_splits"] == 50 and few == again


def test_runs_that_did_not_send_final_mark_versions_are_relabelled_freely():
    a, b, ca, cb = paper_x_is_missing_from_period_b()
    a.info["version"] = None
    result = rq1.rq1(a, b, ca, cb)
    assert not result["primary"]["within_groups"] and not result["checks"]["common_candidates"]["within_groups"]
    assert result["primary"]["n_splits"] == math.comb(10, 5)


# --------------------------------------------------------------------------
# the rule on few runs, the correction across questions, and the whole from stored tables
# --------------------------------------------------------------------------
def test_a_question_with_fewer_than_five_runs_in_a_period_is_not_tested():
    a, b, ca, cb = paper_x_is_missing_from_period_b()
    short = batch("B", [{"a", "b"}] * 4, ["a", "b", "c"])
    result = rq1.rq1(a, short, ca, cb)
    assert result == {"arm": "q", "label_A": "A", "label_B": "B", "n_A": 5, "n_B": 4, "tested": False,
                      "why": "fewer than 5 runs in a period"}
    assert "not tested: fewer than 5 runs in a period" in rq1.render(rq1.across_questions([result]))


def test_holm_across_the_review_questions_counts_a_question_that_was_not_tested():
    def results(p_values):
        return [{"arm": f"q{i}", "tested": True, "primary": {"p_value": p}} for i, p in enumerate(p_values, 1)] \
            + [{"arm": "q3", "tested": False, "why": "fewer than 5 runs in a period"}]

    done = rq1.across_questions(results([0.004, 0.02]))
    assert [r.get("p_holm") for r in done] == pytest.approx([0.012, 0.04, None])
    assert [r.get("periods_differ") for r in done] == [True, True, None]
    # three questions were planned: 0.02 is set against 0.05/3, not 0.05/2
    done = rq1.across_questions(results([0.02, 0.03]))
    assert [r.get("p_holm") for r in done[:2]] == pytest.approx([0.06, 0.06])
    assert [r.get("periods_differ") for r in done] == [False, False, None]
    assert [r["periods_differ"] for r in rq1.across_questions(results([0.02, 0.03]), family=2)[:2]] == [True, True]


def test_from_stored_tables_with_an_excluded_run(tmp_path):
    a, b, ca, cb = paper_x_is_missing_from_period_b()
    extra = batch("B", [{"a", "b"}] * 5 + [set()], ["a", "b", "c"], MARKS + ["m1-011"])   # run 6 will be excluded
    cb = candidates("B", [{"a", "b", "c"}] * 6)
    runs = pd.concat([a.info, extra.info])
    decisions = pd.concat([a.table, extra.table]).assign(rank=1, score="", decision_raw="x")
    derived = tmp_path / "derived"
    derived.mkdir()
    runs.to_csv(derived / "runs.csv", index=False)
    decisions.to_csv(derived / "decisions.csv", index=False)
    pd.concat([ca, cb]).drop(columns="included").to_csv(derived / "candidates.csv", index=False)

    batch_a, cand_a = rq1.load(derived, "A", "q")
    batch_b, cand_b = rq1.load(derived, "B", "q", drop=[6])
    assert batch_a.runs == [1, 2, 3, 4, 5] and batch_b.runs == [1, 2, 3, 4, 5]
    assert rq1.load(derived, "B", "q")[0].runs == [1, 2, 3, 4, 5, 6]
    dois = rq1.doi_identity(pd.DataFrame({"key": ["a", "b", "c", "x"], "doi": ["10.1/a", "10.1/b", "", ""]}))
    result = rq1.rq1(batch_a, batch_b, cand_a, cand_b, dois=dois)
    assert result["n_B"] == 5 and result["primary"]["REP"] == pytest.approx(2 / 3)
    assert result["checks"]["common_candidates"]["REP"] == 1.0
    assert result["checks"]["shared_doi"]["REP"] == pytest.approx(2 / 3)          # no two records share a DOI
    assert result["checks"]["shared_doi"]["records_sharing_a_doi"] == 0
    assert result["checks"]["ignoring_question_mark"]["p_value"] == pytest.approx(2 / 252)

    text = rq1.render(rq1.across_questions([result]))
    assert "| `q` | 5 | 5 | 0.667 |" in text and "| 0.0167 | 0.0167 | yes |" in text
    assert "| `q` | Candidates in every run | 2 | 1.000 |" in text and "3 of 4 candidates were in every run" in text
    assert "0 of 4 records share a DOI with another record" in text
    assert "| `q` | Ignoring the question mark | 3 | 0.667 |" in text and "252, all" in text
