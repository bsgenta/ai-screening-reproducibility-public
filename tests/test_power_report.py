import numpy as np
import pandas as pd
import pytest

from screenrepro import report
from screenrepro.parse import Batch
from screenrepro.power import drift_scenarios, population_rep, power_table, simulate

PROFILE = np.r_[np.full(20, 0.97), np.linspace(0.2, 0.8, 12), np.full(80, 0.02)]


def test_drift_scenarios_have_the_stated_size():
    s = drift_scenarios(PROFILE)
    assert population_rep(PROFILE, s["no drift"]) == 1.0
    assert population_rep(PROFILE, s["stringency"]) == pytest.approx(0.8)
    comp = population_rep(PROFILE, s["composition"])
    assert 0.8 < comp < 1.0
    assert abs(s["composition"].sum() - PROFILE.sum()) < 0.5       # composition, not volume


def test_plug_in_rep_is_biased_low_and_improves_with_runs():
    rng = np.random.default_rng(0)
    small = simulate(PROFILE, PROFILE, 5, 2000, rng).mean()
    large = simulate(PROFILE, PROFILE, 50, 2000, rng).mean()
    assert small < large < 1.0
    certain = np.r_[np.ones(10), np.zeros(5)]
    assert simulate(certain, certain, 5, 50, rng).min() == 1.0


def test_power_table_shape_and_direction():
    rows = power_table(PROFILE, ns=(5, 15), sims=40, n_perm=99, seed=1)
    assert len(rows) == 6 and {r["scenario"] for r in rows} == {"no drift", "composition", "stringency"}
    get = lambda s, n: next(r for r in rows if r["scenario"] == s and r["n_per_period"] == n)  # noqa: E731
    assert get("no drift", 15)["share_flagged"] <= 0.2
    assert get("stringency", 15)["share_flagged"] >= get("stringency", 5)["share_flagged"]
    assert get("stringency", 15)["share_flagged"] >= 0.6
    assert get("stringency", 5)["true_REP"] == 0.8


def make_batch(label, sets):
    runs = list(range(1, len(sets) + 1))
    rows = [{"run": r, "key": k, "included": 1} for r, s in zip(runs, sets) for k in s]
    info = pd.DataFrame({"run": runs, "status": "completed", "duration_s": 2.0,
                         "usage_pct_before": 1.0, "usage_pct_after": 1.5})
    return Batch(label, "arm", runs, pd.DataFrame(rows, columns=["run", "key", "included"]), info)


def test_describe_and_compare():
    a = make_batch("A", [{"x", "y"}, {"x", "y"}, {"x"}])
    b = make_batch("B", [{"x", "z"}, {"x"}, {"x"}])
    d = report.describe(a)
    assert d["runs_completed"] == 3 and (d["size_min"], d["size_max"]) == (1, 2)
    assert d["papers_ever_included"] == 2 and d["papers_in_every_run"] == 1
    assert d["frequency_profile"] == {1: 0, 2: 1, 3: 1} and d["all_runs_identical"] is False
    assert d["usage_pct_per_run"] == pytest.approx(0.5)
    c = report.compare(a, b)
    # frequencies A: x 1, y 2/3 ; B: x 1, z 1/3  ->  REP = 1 / (1 + 2/3 + 1/3) = 0.5
    assert c["REP"] == pytest.approx(0.5) and c["method"] == "exact" and c["n_splits"] == 20
    assert c["dropped"] == pytest.approx(1 / 3) and c["gained"] == pytest.approx(1 / 6)
    text = report.render("arm", [d, report.describe(b)], {k: v for k, v in c.items() if k != "pooled_frequencies"})
    assert "| REP (weighted Jaccard of inclusion frequencies) | 0.500 |" in text


def test_batches_of_final_mark_versions_are_compared_within_question_mark_groups():
    import math
    sets = [{"x", "y"}, {"x"}, {"x", "z"}, {"y"}]
    a, b = make_batch("A", sets), make_batch("B", sets[::-1])
    a.info["version"] = ["m1-01", "m0-11", "m1-00", "m0-10"]
    b.info["version"] = ["m0-00", "m1-11", "m0-01", "m1-10"]
    assert report.question_mark_groups(a) == ["m1", "m0", "m1", "m0"]
    c = report.compare(a, b)
    assert c["within_groups"] is True and c["method"] == "exact"
    assert c["n_splits"] == math.comb(4, 2) ** 2                     # not math.comb(8, 4)
    assert (c["question_mark_kept_A"], c["question_mark_kept_B"]) == (2, 2)
    text = report.render("arm", [report.describe(a), report.describe(b)],
                         {k: v for k, v in c.items() if k != "pooled_frequencies"})
    assert "36 relabellings within the question-mark groups" in text
    # a batch whose runs are not all final-mark versions is compared as before
    b.info["version"] = ["m0-00", "reworded-1", "m0-01", "m1-10"]
    assert report.question_mark_groups(b) is None
    plain = report.compare(a, b)
    assert plain["within_groups"] is False and plain["n_splits"] == math.comb(8, 4)
    assert "question_mark_kept_A" not in plain


def test_identical_batches_report_plainly():
    a = make_batch("A", [{"x"}, {"x"}])
    c = report.compare(a, make_batch("B", [{"x"}, {"x"}]))
    assert c["REP"] == 1.0 and c["p_value"] == 1.0
    assert report.describe(a)["all_runs_identical"] is True


def test_batch_with_no_completed_runs_is_described_not_crashed():
    info = pd.DataFrame({"run": [1], "status": ["http_402"]})
    d = report.describe(Batch("A", "arm", [], pd.DataFrame(columns=["run", "key", "included"]), info))
    assert d == {"label": "A", "arm": "arm", "runs_completed": 0, "runs_attempted": 1}
    assert "0 of 1" in report.render("arm", [d])


def test_two_different_requests_can_be_compared(tmp_path):
    import importlib.util
    from conftest import ROOT

    runs = pd.DataFrame({"label": ["L"] * 4, "arm": ["one", "one", "two", "two"], "run": [1, 2, 1, 2],
                         "status": "completed", "duration_s": 1.0, "usage_pct_before": 0, "usage_pct_after": 0})
    rows = [("one", 1, "elicit:a"), ("one", 1, "elicit:b"), ("one", 2, "elicit:a"), ("one", 2, "elicit:b"),
            ("two", 1, "elicit:b"), ("two", 1, "elicit:c"), ("two", 2, "elicit:b")]
    decisions = pd.DataFrame([{"label": "L", "arm": a, "run": r, "key": k, "key_linked": k, "included": 1,
                               "rank": 1, "score": "", "decision_raw": "Include"} for a, r, k in rows])
    derived = tmp_path / "data" / "derived"
    derived.mkdir(parents=True)
    runs.to_csv(derived / "runs.csv", index=False)
    decisions.to_csv(derived / "decisions.csv", index=False)
    pd.DataFrame(columns=["label", "arm", "run", "key", "rank"]).to_csv(derived / "candidates.csv", index=False)

    c = report.compare_arms(derived, ("L", "one"), ("L", "two"))
    # frequencies: one = a 1, b 1 ; two = b 1, c 0.5  ->  REP = 1 / (1 + 1 + 0.5)
    assert c["REP"] == pytest.approx(0.4)
    assert c["only_in_A"] == ["elicit:a"] and c["only_in_B"] == ["elicit:c"] and c["in_every_run_of_both"] == 1
    text = report.render_arm_comparison(c, {"elicit:a": "Paper A"})
    assert "elicit:a — Paper A" in text and "| Papers included by A and never by B | 1 |" in text

    spec = importlib.util.spec_from_file_location("compare", ROOT / "scripts" / "04_compare_requests.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    assert script.main(["--a", "L:one", "--b", "L:two", "--data", str(tmp_path / "data"),
                        "--out", str(tmp_path / "reports")]) == 0
    assert (tmp_path / "reports" / "compare__L__one__vs__L__two.md").exists()
    assert script.main(["--a", "L:one", "--b", "L:missing", "--data", str(tmp_path / "data"),
                        "--out", str(tmp_path / "reports")]) == 2
