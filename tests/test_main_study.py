import importlib.util
import json
import shutil

import pandas as pd
import pytest

from conftest import ROOT
from screenrepro import main_study
from screenrepro import rq1
from screenrepro.parse import load_batch
from screenrepro.report import compare
from screenrepro.runner import load_config

A, B, AGAIN, ARM = "rehearsal-A", "rehearsal-B", "rehearsal-A-again", "fresh_marks"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory):
    """The whole pipeline against the local stand-in: six runs in each period, screening
    stricter in period B, and period A's six requests sent again."""
    out = tmp_path_factory.mktemp("rehearsal")
    load_script("rehearse.py").rehearse(out, runs=6, sims=5, ns=(5,), log=lambda *_: None)
    return out / "data"


@pytest.fixture
def data(rehearsal, tmp_path):
    """A copy of the rehearsal's tables that a test may alter. The raw files are shared."""
    shutil.copytree(rehearsal / "derived", tmp_path / "derived")
    return tmp_path / "derived", rehearsal / "raw"


@pytest.fixture
def cfg():
    return load_config(ROOT / "protocol" / "rehearsal.yaml")


def analyse(data, cfg, **kw):
    derived, raw = data
    kw.setdefault("planned", 6)
    return main_study.analyse(derived, raw, cfg, A, B, AGAIN, id_column="Title", **kw)


def test_the_review_questions_are_the_arms_sent_as_versions(cfg):
    assert main_study.review_questions(cfg) == [ARM]
    assert main_study.review_questions(load_config(ROOT / "protocol" / "main.yaml")) == ["q1_ageing", "q2_policing",
                                                                                         "q3_psa"]
    registered = main_study.registered_requests(cfg["arms"][ARM])
    assert len(registered) == 16 and len(set(registered.values())) == 16


def test_the_whole_analysis_on_the_rehearsal(data, cfg, rehearsal):
    derived, raw = data
    dois = rq1.doi_identity(pd.read_csv(rehearsal / "private" / "papers.csv", dtype=str, keep_default_na=False))
    result = analyse(data, cfg, dois=dois)
    json.dumps(result)                                                   # plain numbers and strings throughout
    assert result["labels"] == {"A": A, "B": B, "again": AGAIN} and len(result["questions"]) == 1
    q = result["questions"][0]

    for name in ("A", "B"):
        p = q["periods"][name]
        assert (p["attempted"], p["completed"], p["analysed"]) == (6, 6, 6)
        assert p["left_out"] == {} and p["not_completed"] == {} and p["replays"] == 0
        assert p["kept_question_mark"] + p["dropped_question_mark"] == 6
    assert q["candidates"]["same_list_in_every_run"] and q["candidates"]["per_run"]["n"] == 12

    # RQ1: the same numbers as the comparison the pilot's report made, and screening was made stricter
    old = compare(load_batch(derived, A, ARM), load_batch(derived, B, ARM))
    test = q["rq1"]
    assert test["tested"] and test["primary"]["REP"] == pytest.approx(old["REP"])
    assert test["primary"]["p_value"] == pytest.approx(old["p_value"]) and test["primary"]["p_value"] <= 0.05
    assert test["p_holm"] == pytest.approx(test["primary"]["p_value"]) and test["periods_differ"] is True
    gap = 1 - test["primary"]["REP"]                                      # the two ways of splitting the gap
    assert test["primary"]["dropped"] + test["primary"]["gained"] == pytest.approx(gap)
    assert test["primary"]["swap"] + test["primary"]["volume"] == pytest.approx(gap)
    assert test["primary"]["dropped"] > test["primary"]["gained"]         # screening was made stricter
    assert test["checks"]["shared_doi"]["done"] and test["checks"]["ignoring_question_mark"]["done"]
    assert test["checks"]["common_candidates"] == {"done": False, "why": "every run had the same candidates",
                                                   "candidates": 150}

    # RQ2: single runs against batches
    assert q["rq2"]["REP_between_the_batches"] == pytest.approx(old["REP"])
    pairs = q["rq2"]["jaccard_of_two_runs_one_from_each_period"]
    assert pairs["n"] == 36 and pairs["mean"] == pytest.approx(old["cross_jaccard"])
    assert pairs["min"] <= pairs["mean"] <= pairs["max"] < q["rq2"]["REP_between_the_batches"]

    # RQ3: within each period
    runs = pd.read_csv(derived / "runs.csv")
    for name, label in (("A", A), ("B", B)):
        d = q["rq3"][name]
        sizes = runs[(runs.label == label) & (runs.arm == ARM)].n_included
        assert d["runs"] == 6 and d["jaccard"]["n"] == 15
        assert (d["included"]["min"], d["included"]["max"]) == (sizes.min(), sizes.max())
        assert d["included"]["mean"] == pytest.approx(sizes.mean())
        assert d["jaccard"]["mean"] == pytest.approx(old[f"within_jaccard_{name}"])
        assert d["included_by_every_run"] <= sizes.min() <= sizes.max() <= d["included_at_least_once"]

    # RQ4: period A's six requests came back as stored
    again = q["rq4"]
    assert (again["sent_again"], again["identical"], again["not_identical"]) == (6, 6, 0)
    assert all(r["jaccard_with_first"] == 1.0 and r["first"].startswith(f"{A}/{ARM} run ") for r in again["runs"])
    assert again["runs_whose_text_was_never_sent"] == [] and again["new_judgments_jaccard_with_first"]["n"] == 0

    text = main_study.render(result)
    for heading in ("## Runs", "## RQ1: do the two periods differ?", "### Checks",
                    "### What the gap between REP and 1 is made of", "## RQ2: single runs against batches",
                    "## RQ3: within a period", "## RQ4: period A's requests, sent again"):
        assert heading in text
    assert "No run failed and none was left out." in text and f"| `{ARM}` | 6 | 6 | 0 |" in text
    assert "Invented" not in text                                         # no titles and no text from the files


def test_nothing_is_compared_until_the_periods_are_complete(data, cfg, monkeypatch):
    called = []
    monkeypatch.setattr(rq1, "rq1", lambda *a, **k: called.append(1))
    with pytest.raises(main_study.Incomplete, match="period A: 6 of 10; fresh_marks, period B: 6 of 10"):
        analyse(data, cfg, planned=10)
    assert called == []                                                   # the test was never reached


def test_stale_tables_stop_the_analysis(data, cfg):
    derived, _ = data
    runs = pd.read_csv(derived / "runs.csv")
    runs[~((runs.label == B) & (runs.arm == ARM) & (runs.run == 6))].to_csv(derived / "runs.csv", index=False)
    with pytest.raises(main_study.Incomplete, match="02_build_tables"):
        analyse(data, cfg)


def test_runs_left_out_by_the_plan(data, cfg):
    derived, _ = data
    runs = pd.read_csv(derived / "runs.csv")
    in_b = (runs.label == B) & (runs.arm == ARM)
    runs.loc[in_b & (runs.run == 2), "n_listed"] = 142                    # 142 of 150 screened: 94.7%
    runs.loc[in_b & (runs.run == 3), "n_listed"] = 143                    # 143 of 150: 95.3%, stays
    runs.loc[(runs.label == A) & (runs.arm == ARM) & (runs.run == 4), "request_sha256"] = "0" * 64
    runs.to_csv(derived / "runs.csv", index=False)

    with pytest.raises(main_study.Incomplete, match="period A: 5 of 6; fresh_marks, period B: 5 of 6"):
        analyse(data, cfg)
    q = analyse(data, cfg, closed=True)["questions"][0]
    assert q["periods"]["A"]["left_out"] == {"4": "its request is not one of the registered versions"}
    assert q["periods"]["B"]["left_out"] == {"2": "Elicit screened 142 of its 150 candidates, fewer than 95%"}
    assert q["periods"]["A"]["analysed"] == q["periods"]["B"]["analysed"] == 5
    assert q["rq1"]["tested"] and (q["rq1"]["n_A"], q["rq1"]["n_B"]) == (5, 5)
    assert q["rq3"]["B"]["runs"] == 5 and q["rq2"]["jaccard_of_two_runs_one_from_each_period"]["n"] == 25
    text = main_study.render(analyse(data, cfg, closed=True))
    assert f"- `{ARM}`, period B, run 2: left out, because Elicit screened 142 of its 150 candidates" in text


def test_replays_are_left_out_and_too_many_of_them_stop_the_test(data, cfg, monkeypatch):
    real = main_study.check_replays

    def with_replays(raw_root, label, arm=None, id_column="Paper ID"):
        rows = real(raw_root, label, arm, id_column=id_column)
        if label == B:
            for row in rows:
                if row["run"] in replayed:
                    row["closest"] = {"label": A, "arm": ARM, "run": 1, "same": 880, "compared": 900}
                    row["replay_of_other_text"] = True
        return rows

    monkeypatch.setattr(main_study, "check_replays", with_replays)
    replayed = {5}
    q = analyse(data, cfg, closed=True)["questions"][0]
    assert q["periods"]["B"]["left_out"] == {"5": f"replay of {A}/{ARM} run 1: 880 of 900 reasoning texts the same"}
    assert q["periods"]["B"]["replays"] == 1 and q["rq1"]["tested"] and q["rq1"]["n_B"] == 5

    replayed = {1, 2, 3}                                                  # exactly half: the rule does not apply,
    q = analyse(data, cfg, closed=True)["questions"][0]                   # but three runs are too few to test
    assert q["periods"]["B"]["replays"] == 3 and q["rq1"]["why"] == "fewer than 5 runs in a period"

    replayed = {1, 2, 3, 4}                                               # more than half of period B's six runs
    q = analyse(data, cfg, closed=True)["questions"][0]
    assert q["periods"]["B"]["analysed"] == 2
    assert q["rq1"]["tested"] is False and "more than half of the runs of period B came back as replays" in q["rq1"]["why"]
    assert q["rq2"]["REP_between_the_batches"] is not None                # described, not tested
    assert "not tested: more than half" in main_study.render(analyse(data, cfg, closed=True))


def test_a_repeat_that_comes_back_different_is_a_new_judgment(data, cfg, monkeypatch):
    derived, _ = data
    decisions = pd.read_csv(derived / "decisions.csv")
    mine = (decisions.label == AGAIN) & (decisions.arm == ARM) & (decisions.run == 2) & (decisions.included == 1)
    n = int(mine.sum())
    decisions.loc[decisions[mine].index[0], "included"] = 0               # run 2 now includes one paper fewer
    decisions.to_csv(derived / "decisions.csv", index=False)
    real = main_study.check_replays

    def not_all_replayed(raw_root, label, arm=None, id_column="Paper ID"):
        rows = real(raw_root, label, arm, id_column=id_column)
        if label == AGAIN:
            for row in rows:
                if row["run"] == 2:
                    row.update(identical=False, cells_same=300, cells_compared=450, reasons_same=10, reasons_compared=150)
        return rows

    monkeypatch.setattr(main_study, "check_replays", not_all_replayed)
    result = analyse(data, cfg)
    again = result["questions"][0]["rq4"]
    assert (again["sent_again"], again["identical"], again["not_identical"]) == (6, 5, 1)
    new = [r for r in again["runs"] if not r["identical"]]
    assert [r["run"] for r in new] == [2] and (new[0]["included"], new[0]["included_first"]) == (n - 1, n)
    assert new[0]["jaccard_with_first"] == pytest.approx((n - 1) / n)
    assert again["new_judgments_jaccard_with_first"] == {"n": 1, "mean": pytest.approx((n - 1) / n),
                                                         "min": pytest.approx((n - 1) / n), "max": pytest.approx((n - 1) / n)}
    # the new judgment is reported, and period B's runs are the same six as before
    assert result["questions"][0]["periods"]["B"]["analysed"] == 6
    text = main_study.render(result)
    assert f"| `{ARM}` | 6 | 5 | 1 |" in text
    assert "300 of 450 of Elicit's cells the same, 10 of 150 reasoning texts the same" in text
    assert f"{n - 1} papers included now and {n} the first time" in text


def test_which_runs_are_left_out_one_rule_at_a_time():
    registered = {"aa": "m1-0", "bb": "m0-0"}
    runs = pd.DataFrame([
        {"run": 1, "status": "completed", "request_sha256": "aa", "version": "m1-0", "n_listed": 95, "n_candidates": 100},
        {"run": 2, "status": "completed", "request_sha256": "bb", "version": "m0-0", "n_listed": 94, "n_candidates": 100},
        {"run": 3, "status": "completed", "request_sha256": "bb", "version": "m1-0", "n_listed": 100, "n_candidates": 100},
        {"run": 4, "status": "completed", "request_sha256": "aa", "version": "m1-0", "n_listed": 100, "n_candidates": None},
        {"run": 5, "status": "completed", "request_sha256": "aa", "version": "m1-0", "n_listed": 100, "n_candidates": 100},
        {"run": 6, "status": "completed", "request_sha256": "aa", "version": "m1-0", "n_listed": 100, "n_candidates": 100},
        {"run": 7, "status": "http_500", "request_sha256": "aa", "version": "m1-0", "n_listed": None, "n_candidates": None},
        {"run": 8, "status": "completed", "request_sha256": "aa", "version": "m1-0", "n_listed": 100, "n_candidates": 100},
    ])
    fresh = {"first": None, "closest": {"label": "p", "arm": "q", "run": 1, "same": 50, "compared": 100},
             "replay_of_other_text": False}
    rows = [{"run": n, **fresh} for n in (1, 2, 3, 4)] + [
        {"run": 5, "first": {"label": "p", "arm": "q", "run": 2}},
        {"run": 6, "first": None, "closest": {"label": "p", "arm": "q", "run": 3, "same": 51, "compared": 100},
         "replay_of_other_text": True}]
    out = main_study.runs_left_out(runs, rows, registered)
    assert sorted(out) == [2, 3, 4, 5, 6, 8]                              # run 1 stays; run 7 did not complete
    assert out[2] == "Elicit screened 94 of its 100 candidates, fewer than 95%"
    assert out[3] == "its request is not one of the registered versions"
    assert out[4] == "the number of candidates or of screened papers could not be read"
    assert out[5] == "its question and criteria had been sent before, as p/q run 2"
    assert out[6] == "replay of p/q run 3: 51 of 100 reasoning texts the same"
    assert out[8] == "its stored files could not be checked for a replay"


def test_the_report_script(rehearsal, tmp_path, capsys):
    script = load_script("08_main_report.py")
    args = ["--a", A, "--b", B, "--again", AGAIN, "--config", str(ROOT / "protocol" / "rehearsal.yaml"),
            "--data", str(rehearsal), "--out", str(tmp_path / "out" / "main_study"), "--id-column", "Title"]
    assert script.main(args) == 2                                         # six runs where ten are planned
    assert "Stopped: not every review question has its planned runs" in capsys.readouterr().out
    assert not (tmp_path / "out").exists()
    assert script.main(args + ["--runs", "6"]) == 0
    text = (tmp_path / "out" / "main_study.md").read_text()
    assert "## RQ1: do the two periods differ?" in text and "## RQ4" in text
    numbers = json.loads((tmp_path / "out" / "main_study.json").read_text())
    assert numbers["questions"][0]["rq4"]["identical"] == 6
    assert script.main(["--a", A, "--b", B, "--data", str(tmp_path / "nowhere")]) == 2
