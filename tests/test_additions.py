"""screenrepro/additions.py: the three analyses added after the plan was registered."""
import importlib.util
import itertools
import json
import random
import shutil
from math import comb

import numpy as np
import pandas as pd
import pytest

from conftest import ROOT
from screenrepro import additions, main_study
from screenrepro import measures as m
from screenrepro.parse import Batch, build_derived, write_derived
from screenrepro.report import check_replays
from screenrepro.runner import load_config

A, B, AGAIN, ARM = "rehearsal-A", "rehearsal-B", "rehearsal-A-again", "fresh_marks"
PAPERS = {f"p{i}" for i in range(10)}


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def batch(included, screened=None):
    """A batch from one set of included papers per run. Every run screened `screened`
    (one set for all runs, or one set per run); by default the ten PAPERS."""
    screened = PAPERS if screened is None else screened
    per_run = [screened] * len(included) if isinstance(screened, (set, frozenset)) else screened
    rows = [{"label": "x", "arm": "arm", "run": run, "key": key, "included": int(key in inc)}
            for run, (inc, scr) in enumerate(zip(included, per_run), start=1) for key in sorted(scr)]
    return Batch("x", "arm", list(range(1, len(included) + 1)), pd.DataFrame(rows), pd.DataFrame())


def random_runs(rng, n_runs, n_papers=12, share=0.4):
    return [{f"p{j}" for j in range(n_papers) if rng.random() < share} for _ in range(n_runs)]


def rep_of(runs_a, runs_b):
    XA, XB, _ = m.align(runs_a, runs_b)
    return m.rep(XA, XB)


# --------------------------------------------------------------------------
# 1. percent agreement
# --------------------------------------------------------------------------
def test_percent_agreement_of_two_runs():
    x, y = {"p0", "p1", "p2"}, {"p1", "p2", "p3"}
    assert additions.percent_agreement(x, y, PAPERS, PAPERS) == pytest.approx(0.8)      # they differ on p0 and p3
    assert additions.percent_agreement(y, x, PAPERS, PAPERS) == pytest.approx(0.8)
    assert len(x & y) / len(x | y) == 0.5                                               # their Jaccard index
    assert additions.percent_agreement(x, x, PAPERS, PAPERS) == 1.0
    assert additions.percent_agreement(set(), set(), PAPERS, PAPERS) == 1.0             # agreed exclusions count
    assert additions.percent_agreement(x, PAPERS - x, PAPERS, PAPERS) == 0.0
    # only the papers that both runs screened count
    assert additions.percent_agreement(x, y, PAPERS - {"p0"}, PAPERS) == pytest.approx(1 - 1 / 9)
    assert additions.percent_agreement(x, y, {"p0", "p9"}, {"p3", "p9"}) == 1.0
    with pytest.raises(ValueError, match="no paper in common"):
        additions.percent_agreement(x, y, {"p0"}, {"p3"})


def test_percent_agreement_of_two_batches():
    runs_a, runs_b = [{"p0", "p1"}, {"p0"}], [{"p0"}, {"p2"}]
    # frequencies: p0 1 and 0.5, p1 0.5 and 0, p2 0 and 0.5; the differences add up to 1.5 over ten papers
    got = additions.batch_agreement(runs_a, runs_b, [PAPERS] * 2, [PAPERS] * 2)
    assert got["agreement"] == pytest.approx(0.85) and got["papers"] == 10
    assert got["total_difference"] == pytest.approx(1.5)
    assert rep_of(runs_a, runs_b) == pytest.approx(0.25) == pytest.approx(1 - 1.5 / 2.0)   # REP divides by sum max
    assert additions.batch_agreement(runs_b, runs_a, [PAPERS] * 2, [PAPERS] * 2)["agreement"] == pytest.approx(0.85)
    # a paper that one run did not screen is left out altogether: here p1, so 1 of 9 is left to differ
    got = additions.batch_agreement(runs_a, runs_b, [PAPERS, PAPERS - {"p1"}], [PAPERS] * 2)
    assert got["papers"] == 9 and got["agreement"] == pytest.approx(1 - 1.0 / 9)
    with pytest.raises(ValueError, match="at least one run"):
        additions.batch_agreement([], runs_b, [], [PAPERS] * 2)
    with pytest.raises(ValueError, match="every run"):
        additions.batch_agreement(runs_a, runs_b, [{"p0"}, {"p1"}], [PAPERS] * 2)


def test_with_one_run_each_the_batch_measure_is_the_measure_of_two_runs():
    rng = random.Random(3)
    for _ in range(25):
        x, y = random_runs(rng, 2, n_papers=10)
        pair = additions.percent_agreement(x, y, PAPERS, PAPERS)
        assert additions.batch_agreement([x], [y], [PAPERS], [PAPERS])["agreement"] == pytest.approx(pair)


def test_percent_agreement_and_rep_are_built_from_the_same_total_difference():
    rng = random.Random(5)
    for _ in range(25):
        runs_a, runs_b = random_runs(rng, 4, n_papers=10), random_runs(rng, 3, n_papers=10)
        got = additions.batch_agreement(runs_a, runs_b, [PAPERS] * 4, [PAPERS] * 3)
        XA, XB, _ = m.align(runs_a, runs_b)
        largest = np.maximum(m.frequencies(XA), m.frequencies(XB)).sum()
        if largest:
            assert 1 - got["total_difference"] / largest == pytest.approx(rep_of(runs_a, runs_b))
        assert got["agreement"] == pytest.approx(1 - got["total_difference"] / 10)


def test_agreement_for_two_periods():
    rng = random.Random(11)
    runs_a, runs_b = random_runs(rng, 4, n_papers=10), random_runs(rng, 5, n_papers=10)
    got = additions.agreement(batch(runs_a), batch(runs_b))
    between = [additions.percent_agreement(x, y, PAPERS, PAPERS) for x in runs_a for y in runs_b]
    assert got["two_runs_one_from_each_period"]["n"] == 20
    assert got["two_runs_one_from_each_period"]["mean"] == pytest.approx(np.mean(between))
    assert (got["two_runs_one_from_each_period"]["min"], got["two_runs_one_from_each_period"]["max"]) == \
        (pytest.approx(min(between)), pytest.approx(max(between)))
    for name, runs in (("A", runs_a), ("B", runs_b)):
        within = [additions.percent_agreement(x, y, PAPERS, PAPERS) for x, y in itertools.combinations(runs, 2)]
        assert got["two_runs_of_one_period"][name]["n"] == comb(len(runs), 2)
        assert got["two_runs_of_one_period"][name]["mean"] == pytest.approx(np.mean(within))
    assert got["the_two_batches"] == additions.batch_agreement(runs_a, runs_b, [PAPERS] * 4, [PAPERS] * 5)
    assert got["screened_per_run"] == {"n": 9, "mean": 10.0, "min": 10.0, "max": 10.0}
    # a run that included nothing still counts, and so does what it screened
    assert additions.screened_sets(batch([set(), {"p1"}], [{"p0", "p1"}, {"p1", "p2"}])) == [{"p0", "p1"}, {"p1", "p2"}]


# --------------------------------------------------------------------------
# 2. REP by the number of runs
# --------------------------------------------------------------------------
def brute_between(runs_a, runs_b, k):
    return [rep_of(list(ca), list(cb)) for ca in itertools.combinations(runs_a, k)
            for cb in itertools.combinations(runs_b, k)]


def brute_within(runs, k):
    index = range(len(runs))
    return [rep_of([runs[i] for i in ca], [runs[i] for i in cb])
            for ca, cb in itertools.combinations(list(itertools.combinations(index, k)), 2) if not set(ca) & set(cb)]


def test_rep_by_runs_is_the_mean_over_every_choice_of_the_runs():
    rng = random.Random(7)
    runs_a, runs_b = random_runs(rng, 5), random_runs(rng, 4)
    got = additions.rep_by_runs(runs_a, runs_b)
    assert [e["runs"] for e in got] == [1, 2, 3, 4]                       # up to the smaller number of runs
    for e in got:
        k, values = e["runs"], brute_between(runs_a, runs_b, e["runs"])
        assert e["choices"] == comb(5, k) * comb(4, k) == len(values)
        assert (e["mean"], e["min"], e["max"]) == (pytest.approx(np.mean(values)), pytest.approx(min(values)),
                                                   pytest.approx(max(values)))
    assert np.mean(brute_between(runs_a, runs_b, 2)) != pytest.approx(np.median(brute_between(runs_a, runs_b, 2)))


def test_one_run_each_is_the_jaccard_index_and_all_runs_is_rep():
    rng = random.Random(8)
    runs_a, runs_b = random_runs(rng, 6), random_runs(rng, 6)
    got = additions.rep_by_runs(runs_a, runs_b)
    XA, XB, _ = m.align(runs_a, runs_b)
    assert got[0]["choices"] == 36 and got[0]["mean"] == pytest.approx(m.cross_batch_jaccard(XA, XB))
    assert got[0]["mean"] == pytest.approx(main_study.rq2(batch(runs_a, PAPERS | {"p10", "p11"}),
                                                          batch(runs_b, PAPERS | {"p10", "p11"}))["mean"])
    assert got[-1] == {"runs": 6, "choices": 1, "mean": pytest.approx(m.rep(XA, XB)),
                       "min": pytest.approx(m.rep(XA, XB)), "max": pytest.approx(m.rep(XA, XB))}
    assert [e["choices"] for e in got] == [36, 225, 400, 225, 36, 1]
    # ten runs in each period, as in the main study
    ten = additions.rep_by_runs(random_runs(rng, 10), random_runs(rng, 10))
    assert [e["choices"] for e in ten] == [100, 2025, 14400, 44100, 63504, 44100, 14400, 2025, 100, 1]


def test_rep_by_runs_at_the_edges():
    nothing = additions.rep_by_runs([set(), set()], [set(), set()])
    assert [e["mean"] for e in nothing] == [1.0, 1.0]                     # REP is 1 when nothing is included
    apart = additions.rep_by_runs([{"p0"}, {"p0"}], [{"p1"}, {"p1"}])
    assert [(e["mean"], e["min"], e["max"]) for e in apart] == [(0.0, 0.0, 0.0)] * 2
    same = additions.rep_by_runs([{"p0", "p1"}] * 3, [{"p0", "p1"}] * 3)
    assert [e["mean"] for e in same] == [1.0, 1.0, 1.0]
    one_empty = additions.rep_by_runs([set(), {"p0"}], [{"p0"}, {"p0"}])
    assert one_empty[0]["mean"] == pytest.approx(0.5) and one_empty[0]["min"] == 0.0 and one_empty[1]["mean"] == 0.5
    with pytest.raises(ValueError, match="at least one run"):
        additions.rep_by_runs([], [{"p0"}])


def test_the_same_period_reference_uses_sets_of_runs_that_share_no_run():
    rng = random.Random(9)
    runs = random_runs(rng, 6)
    got = additions.rep_by_runs_within(runs)
    assert [e["runs"] for e in got] == [1, 2, 3]                          # up to half the runs
    for e in got:
        values = brute_within(runs, e["runs"])
        assert e["choices"] == len(values)
        assert (e["mean"], e["min"], e["max"]) == (pytest.approx(np.mean(values)), pytest.approx(min(values)),
                                                   pytest.approx(max(values)))
    assert [e["choices"] for e in got] == [15, 45, 10]
    X, _, _ = m.align(runs, [])
    assert got[0]["mean"] == pytest.approx(m.within_batch_jaccard(X))     # one run each: two runs of the period
    assert [e["choices"] for e in additions.rep_by_runs_within(random_runs(rng, 10))] == [45, 630, 2100, 1575, 126]
    assert [e["runs"] for e in additions.rep_by_runs_within(random_runs(rng, 5))] == [1, 2]
    assert additions.rep_by_runs_within([{"p0"}]) == []


# --------------------------------------------------------------------------
# 3. the requests sent again, paper by paper
# --------------------------------------------------------------------------
COLUMNS = ["Paper ID", "Title", "Authors", "DOI", "DOI link", "Venue", "Citation count", "Year", "Abstract",
           "Screening decision", "Screening score", "Reasoning for criterion 1"]


def record(i, **changes):
    row = {"Paper ID": f"ss-{i}", "Title": f"Title {i}", "Authors": f"A. Author{i}; B. Other", "DOI": f"10.1/x{i}",
           "DOI link": f"https://doi.org/10.1/x{i}", "Venue": "Journal", "Citation count": str(10 * i),
           "Year": "2015", "Abstract": f"Abstract {i}.", "Screening decision": "Include", "Screening score": "4.2",
           "Reasoning for criterion 1": f"Because of {i}."}
    row.update(changes)
    return row


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=COLUMNS).to_csv(path, index=False)
    return path


def test_a_request_sent_again_paper_by_paper(tmp_path):
    first = write(tmp_path / "first.csv", [record(i) for i in range(1, 7)])
    again = write(tmp_path / "again.csv", [                                 # in another order, on purpose
        record(5),                                                          # nothing differs
        record(4, Title="Title 4, corrected"),                              # the record only
        record(3, **{"Reasoning for criterion 1": "For another reason."}),  # Elicit's text only
        record(2, **{"Citation count": "21"}),                              # the citation count only
        record(1, Authors="Author1, A.; Other, B.", **{"Screening score": "3.9",
                                                       "Reasoning for criterion 1": "New text."}),
        record(6, DOI="10.1/y6", **{"DOI link": "https://doi.org/10.1/y6", "Year": "2016",
                                    "Screening decision": "Exclude"}),
    ])
    got = additions.compare_records(first, again).set_index("paper")
    assert list(got.index) == [f"ss-{i}" for i in range(1, 7)]                # the first file's order
    assert got["record_changed"].tolist() == [1, 0, 0, 1, 0, 1]
    assert got["judged_again"].tolist() == [1, 0, 1, 0, 0, 1]
    assert got["citation_count_changed"].tolist() == [0, 1, 0, 0, 0, 0]
    assert got["cells_changed"].tolist() == [2, 0, 1, 0, 0, 1]
    assert got["changed_authors"].tolist() == [1, 0, 0, 0, 0, 0] and got["changed_title"].tolist() == [0, 0, 0, 1, 0, 0]
    assert got["changed_doi"].tolist() == got["changed_doi_link"].tolist() == got["changed_year"].tolist() == \
        [0, 0, 0, 0, 0, 1]
    assert got["changed_abstract"].sum() == got["changed_venue"].sum() == 0
    assert "changed_citation_count" not in got.columns                     # it is not part of the record here
    same = additions.compare_records(first, first)
    assert not same[["record_changed", "judged_again", "citation_count_changed", "cells_changed"]].to_numpy().any()

    with pytest.raises(ValueError, match="same papers"):
        additions.compare_records(first, write(tmp_path / "fewer.csv", [record(i) for i in range(1, 6)]))
    with pytest.raises(ValueError, match="same papers"):
        additions.compare_records(first, write(tmp_path / "other.csv", [record(i) for i in range(2, 8)]))
    with pytest.raises(ValueError, match="more than once"):
        additions.compare_records(first, write(tmp_path / "twice.csv", [record(1)] * 2 + [record(i) for i in range(3, 7)]))
    with pytest.raises(ValueError, match="no column"):
        additions.compare_records(first, again, id_column="Elicit ID")
    pd.DataFrame([record(i) for i in range(1, 7)]).drop(columns="Venue").to_csv(tmp_path / "narrow.csv", index=False)
    with pytest.raises(ValueError, match="same columns"):
        additions.compare_records(first, tmp_path / "narrow.csv")


def test_each_repeat_is_set_beside_the_run_that_sent_its_request_first(tmp_path):
    raw = tmp_path / "raw"
    write(raw / "main-A" / "arm" / "run-001" / "exports" / "screen.csv", [record(i) for i in (1, 2, 3)])
    write(raw / "main-A" / "arm" / "run-002" / "exports" / "screen.csv", [record(i) for i in (1, 2, 3)])
    write(raw / "again" / "arm" / "run-002" / "exports" / "screen.csv",
          [record(1), record(2), record(3, Venue="Another journal", **{"Screening score": "1.0"})])
    write(raw / "again" / "arm" / "run-011" / "exports" / "screen.csv",
          [record(1, Year="2014", **{"Screening score": "2.0"}), record(2), record(3)])
    rows = [{"arm": "arm", "run": 2, "kind": "review", "first": {"label": "main-A", "arm": "arm", "run": 2}},
            {"arm": "arm", "run": 11, "kind": "review", "first": {"label": "main-A", "arm": "arm", "run": 1}},
            {"arm": "arm", "run": 12, "kind": "review", "first": None},                    # not a repeat
            {"arm": "arm", "run": 13, "kind": "search", "first": {"label": "main-A", "arm": "arm", "run": 1}}]
    table = additions.repeats_by_paper(raw, rows, "again")
    assert list(table.columns[:6]) == ["label", "arm", "run", "first_label", "first_run", "paper"]
    assert table[["run", "first_run"]].drop_duplicates().values.tolist() == [[2, 2], [11, 1]]
    assert table.loc[table["judged_again"] == 1, ["run", "paper"]].values.tolist() == [[2, "ss-3"], [11, "ss-1"]]
    summary = additions.summarise_repeats(table)
    assert summary["repeats"] == 2 and summary["papers"]["mean"] == 3
    assert (summary["judged_again"]["min"], summary["judged_again"]["max"]) == (1, 1)
    assert summary["returned_word_for_word"]["mean"] == 2
    assert summary["repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed"] == 2
    assert not summary["the_same_papers_judged_again_in_every_repeat"]       # ss-3 in one, ss-1 in the other
    assert not summary["the_same_records_changed_in_every_repeat"]
    assert summary["records_changed_by_column"]["venue"] == {"n": 2, "mean": 0.5, "min": 0.0, "max": 1.0}
    assert additions.summarise_repeats(additions.repeats_by_paper(raw, [], "again")) == {"repeats": 0}


def test_what_the_summary_counts(tmp_path):
    raw = tmp_path / "raw"
    for run in (1, 2):
        write(raw / "first" / "arm" / f"run-00{run}" / "exports" / "screen.csv", [record(i) for i in range(1, 7)])
    write(raw / "again" / "arm" / "run-001" / "exports" / "screen.csv", [
        record(1, Authors="X", **{"Citation count": "1", "Screening score": "1"}),   # record changed and judged again
        record(2, **{"Screening score": "1"}),                              # judged again, record as it was
        record(3, Title="T"),                                               # record changed, not judged again
        record(4, **{"Citation count": "1"}),                               # only the citation count
        record(5, **{"Citation count": "1", "Screening score": "1"}),       # the citation count, and judged again
        record(6)])
    write(raw / "again" / "arm" / "run-002" / "exports" / "screen.csv", [   # judged again: some of the changed records
        record(1, Authors="X", **{"Screening score": "1"}), record(2), record(3, Title="T"), record(4), record(5),
        record(6)])
    rows = [{"arm": "arm", "run": run, "kind": "review", "first": {"label": "first", "arm": "arm", "run": run}}
            for run in (1, 2)]
    table = additions.repeats_by_paper(raw, rows, "again")
    first = additions.summarise_repeats(table[table["run"] == 1])
    assert first["judged_again"]["mean"] == 3 and first["record_changed"]["mean"] == 2
    assert first["returned_word_for_word"]["mean"] == 3
    assert first["repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed"] == 0
    assert first["judged_again_with_no_change_in_the_record"] == 2          # papers 2 and 5
    assert first["record_changed_and_not_judged_again"] == 1               # paper 3
    assert first["only_the_citation_count_changed"]["mean"] == 2           # papers 4 and 5; not paper 1
    assert first["only_the_citation_count_changed_and_judged_again"] == 1  # paper 5
    assert first["the_same_papers_judged_again_in_every_repeat"]
    both = additions.summarise_repeats(table)
    assert both["repeats"] == 2 and (both["judged_again"]["min"], both["judged_again"]["max"]) == (1, 3)
    # in the second repeat the papers judged again are among those whose record changed, but not all of them
    assert both["repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed"] == 0
    assert both["judged_again_with_no_change_in_the_record"] == 2 and both["record_changed_and_not_judged_again"] == 2
    assert not both["the_same_papers_judged_again_in_every_repeat"] and both["the_same_records_changed_in_every_repeat"]


# --------------------------------------------------------------------------
# on the rehearsal: the whole thing, and the scripts
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory):
    """Six runs in each period on the local stand-in, and period A's six requests sent again."""
    out = tmp_path_factory.mktemp("rehearsal")
    load_script("rehearse.py").rehearse(out, runs=6, sims=5, ns=(5,), log=lambda *_: None)
    return out / "data"


@pytest.fixture
def cfg():
    return load_config(ROOT / "protocol" / "rehearsal.yaml")


def test_the_additions_start_from_the_registered_numbers(rehearsal, cfg):
    derived, raw = rehearsal / "derived", rehearsal / "raw"
    registered = main_study.analyse(derived, raw, cfg, A, B, AGAIN, planned=6, id_column="Title")["questions"][0]
    numbers, table = additions.analyse(derived, raw, cfg, A, B, AGAIN, planned=6, id_column="Title")
    json.dumps(numbers)                                                   # plain numbers and strings throughout
    q = numbers["questions"][0]
    assert numbers["labels"] == {"A": A, "B": B, "again": AGAIN} and q["arm"] == ARM and q["runs"] == {"A": 6, "B": 6}
    assert q["registered"]["REP_between_the_batches"] == pytest.approx(registered["rq2"]["REP_between_the_batches"])
    assert q["registered"]["jaccard_two_runs_one_from_each_period"] == \
        registered["rq2"]["jaccard_of_two_runs_one_from_each_period"]
    between = q["rep_by_runs"]["between_the_periods"]
    assert between[0]["mean"] == pytest.approx(registered["rq2"]["jaccard_of_two_runs_one_from_each_period"]["mean"])
    assert between[0]["min"] == pytest.approx(registered["rq2"]["jaccard_of_two_runs_one_from_each_period"]["min"])
    assert between[-1]["mean"] == pytest.approx(registered["rq2"]["REP_between_the_batches"])
    assert [e["runs"] for e in between] == [1, 2, 3, 4, 5, 6]
    for name in ("A", "B"):
        assert q["registered"]["jaccard_two_runs_of_one_period"][name] == registered["rq3"][name]["jaccard"]
        assert q["rep_by_runs"]["same_period"][name][0]["mean"] == pytest.approx(registered["rq3"][name]["jaccard"]["mean"])
    # screening was made stricter in period B: the periods are less alike than two halves of one period
    assert between[2]["mean"] < np.mean([q["rep_by_runs"]["same_period"][name][2]["mean"] for name in ("A", "B")])
    pa = q["percent_agreement"]
    assert pa["screened_per_run"]["min"] == pa["screened_per_run"]["max"] == pa["the_two_batches"]["papers"] == 150
    assert pa["two_runs_one_from_each_period"]["n"] == 36 and pa["two_runs_of_one_period"]["A"]["n"] == 15
    # agreed exclusions count for percent agreement, so it is the higher of the two
    assert pa["two_runs_one_from_each_period"]["mean"] > between[0]["mean"]
    assert pa["the_two_batches"]["agreement"] > between[-1]["mean"]

    # the stand-in returns its stored answer to a request it has seen: nothing is judged again
    r = q["repeats"]
    assert r["repeats"] == 6 and len(table) == 6 * 150 and r["papers"]["mean"] == 150
    assert r["judged_again"]["max"] == 0 and r["record_changed"]["max"] == 0 and r["decisions_changed"]["max"] == 0
    assert r["jaccard_with_the_first_result"]["min"] == r["percent_agreement_with_the_first_result"]["min"] == 1.0
    assert registered["rq4"]["identical"] == 6

    text = additions.render(numbers)
    assert "None of this is in the plan registered" in text and "## 3. The requests that were sent again" in text
    assert f"| 6 | 1 | {between[-1]['mean']:.3f} |" in text and "| 3 | 400 |" in text
    without, no_table = additions.analyse(derived, raw, cfg, A, B, planned=6, id_column="Title")
    assert no_table is None and without["questions"][0]["repeats"] is None
    assert "## 3." not in additions.render(without)


def test_a_repeat_that_was_partly_judged_again(rehearsal, cfg, tmp_path):
    """Elicit's behaviour on 26 November 2026, imitated: in one repeat some records changed, and
    the papers judged again are mostly, but not exactly, those."""
    data = tmp_path / "data"
    shutil.copytree(rehearsal, data)
    path = data / "raw" / AGAIN / ARM / "run-003" / "exports" / "screen.csv"
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    flip = {"Include": "Exclude", "Exclude": "Include"}
    df.loc[[0, 5], "Authors"] = "Written another way"
    df.loc[[0, 5], "Screening score"] = "0.123"                  # two changed records, both judged again
    df.loc[7, "Year"] = "1901"                                    # a changed record that was not judged again
    assert df.loc[9, "Screening decision"] in flip
    df.loc[9, "Screening decision"] = flip[df.loc[9, "Screening decision"]]   # judged again, record as it was
    df.to_csv(path, index=False)
    write_derived(build_derived(data / "raw", cfg, log=lambda *_: None), data / "derived", data / "private")

    numbers, table = additions.analyse(data / "derived", data / "raw", cfg, A, B, AGAIN, planned=6, id_column="Title")
    r = numbers["questions"][0]["repeats"]
    assert (r["judged_again"]["min"], r["judged_again"]["max"]) == (0, 3)
    assert (r["record_changed"]["min"], r["record_changed"]["max"]) == (0, 3)
    assert r["repeats_in_which_the_papers_judged_again_are_the_papers_whose_record_changed"] == 5
    assert r["judged_again_with_no_change_in_the_record"] == 1 and r["record_changed_and_not_judged_again"] == 1
    assert not r["the_same_papers_judged_again_in_every_repeat"]
    assert r["records_changed_by_column"]["authors"]["max"] == 2 and r["records_changed_by_column"]["year"]["max"] == 1
    assert (r["decisions_changed"]["min"], r["decisions_changed"]["max"]) == (0, 1)
    assert r["percent_agreement_with_the_first_result"]["min"] == pytest.approx(1 - 1 / 150)
    assert r["jaccard_with_the_first_result"]["min"] < 1.0
    third = table[table["run"] == 3]
    assert third["judged_again"].sum() == 3 and third["cells_changed"].sum() == 3
    rows = check_replays(data / "raw", AGAIN, ARM, id_column="Title")
    assert [row["identical"] for row in rows] == [True, True, False, True, True, True]


def test_the_script_and_the_figure(rehearsal, tmp_path, capsys):
    data = tmp_path / "data"
    shutil.copytree(rehearsal, data)
    script = load_script("09_additions.py")
    args = ["--config", str(ROOT / "protocol" / "rehearsal.yaml"), "--a", A, "--b", B, "--again", AGAIN,
            "--data", str(data), "--out", str(tmp_path / "reports" / "additions"), "--id-column", "Title"]
    assert script.main(args) == 2                                         # ten runs are planned by default
    assert "Stopped: not every review question has its planned runs" in capsys.readouterr().out
    assert not (tmp_path / "reports").exists() and not (data / "derived" / "repeats_by_paper.csv").exists()
    assert script.main(args + ["--runs", "6"]) == 0
    out = capsys.readouterr().out
    assert "# Additions to the registered analysis" in out and "Paper-by-paper table" in out
    numbers = json.loads((tmp_path / "reports" / "additions.json").read_text())
    assert (tmp_path / "reports" / "additions.md").read_text().startswith("# Additions to the registered analysis")
    table = pd.read_csv(data / "derived" / "repeats_by_paper.csv")
    assert len(table) == 900 and set(table["label"]) == {AGAIN} and table["judged_again"].sum() == 0
    # counts and yes/no flags only: no text of Elicit's other than what identifies the paper
    assert list(table.columns) == ["label", "arm", "run", "first_label", "first_run", "paper", "record_changed",
                                   "citation_count_changed", "judged_again", "cells_changed", "changed_authors",
                                   "changed_year", "changed_doi"]
    assert script.main(args[:8] + ["--data", str(tmp_path / "nowhere"), "--runs", "6"]) == 2

    figure = load_script("10_figure_rep_by_runs.py")
    s = figure.series(numbers["questions"][0])
    assert s["k"] == [1, 2, 3, 4, 5, 6] and s["same_k"] == [1, 2, 3]
    same = numbers["questions"][0]["rep_by_runs"]["same_period"]
    assert s["same_mean"][0] == pytest.approx((same["A"][0]["mean"] + same["B"][0]["mean"]) / 2)
    assert figure.main(["--numbers", str(tmp_path / "missing.json")]) == 2
    pytest.importorskip("matplotlib")
    assert figure.main(["--numbers", str(tmp_path / "reports" / "additions.json"),
                        "--out", str(tmp_path / "reports" / "rep_by_runs")]) == 0
    for ending in (".png", ".pdf"):
        assert (tmp_path / "reports" / f"rep_by_runs{ending}").stat().st_size > 5000
