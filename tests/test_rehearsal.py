import importlib.util

import pandas as pd

from conftest import ROOT


def test_full_pipeline_against_the_stand_in(tmp_path):
    spec = importlib.util.spec_from_file_location("rehearse", ROOT / "scripts" / "rehearse.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    out = tmp_path / "rehearsal"
    text, numbers, replays = module.rehearse(out, runs=6, sims=10, ns=(5,), log=lambda *_: None)
    by_arm = {n["arm"]: n for n in numbers}

    # Like Elicit, the stand-in replays a request it has seen. So the two searches and the one
    # fixed review request never change, although screening was made stricter between the batches.
    for arm in ("search_keyword", "search_semantic", "review_keyword"):
        same = by_arm[arm]
        assert same["comparison"]["REP"] == 1.0 and all(b["all_runs_identical"] for b in same["batches"]), arm
        assert "power" not in same
    # The review sent as a different version on each run is judged afresh every time: it varies
    # from run to run, and the stricter screening is detected.
    fresh = by_arm["fresh_marks"]
    assert fresh["batches"][0]["within_jaccard"] < 0.9
    assert fresh["comparison"]["p_value"] <= 0.05
    assert fresh["comparison"]["dropped"] > fresh["comparison"]["gained"]
    assert all(c["all_runs_identical"] for c in fresh["candidates"])      # fixed candidate set
    assert len(fresh["power"]) == 3
    # Period A's versions, sent again in period B, come back exactly as before.
    assert len(replays) == 6 and all(row["identical"] for row in replays)
    assert "6 of 6 runs that repeated an earlier request returned the stored answer." in text

    derived = out / "data" / "derived"
    runs = pd.read_csv(derived / "runs.csv")
    assert len(runs) == 54 and set(runs["status"]) == {"completed"}
    by_batch = runs.groupby(["label", "arm"])["fresh"].sum()
    assert by_batch[("rehearsal-A", "fresh_marks")] == 6 and by_batch[("rehearsal-B", "fresh_marks")] == 6
    assert by_batch[("rehearsal-A-again", "fresh_marks")] == 0
    assert by_batch[("rehearsal-A", "review_keyword")] == 1 and by_batch[("rehearsal-B", "review_keyword")] == 0
    decisions = pd.read_csv(derived / "decisions.csv")
    assert list(decisions.columns) == ["label", "arm", "run", "key", "key_linked", "included", "rank", "score",
                                       "decision_raw"]
    search_keys = decisions.loc[decisions["arm"] == "search_semantic", "key"]
    assert search_keys.str.startswith("elicit:").all()            # search results are identified by Elicit id
    assert "Invented abstract" not in (derived / "decisions.csv").read_text()
    assert (out / "data" / "private" / "papers.csv").exists()
    assert "REHEARSAL (invented data)" in (out / "report.md").read_text()
    # papers without a DOI fall back to a title key, the same in every run
    assert decisions["key"].str.startswith("title:").any()
