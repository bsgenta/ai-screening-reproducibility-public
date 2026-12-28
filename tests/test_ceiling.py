import importlib.util

import pytest

from conftest import ROOT, no_sleep
from screenrepro.runner import load_config, run_batch

MAIN = ROOT / "protocol" / "main.yaml"
KEY = "stop_if_extra_usage_spent_usd_above"


def quiet(*_):
    return None


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_only_the_ceiling_changes():
    wrapper = load_script("01b_run_batch.py")
    said = []
    plain = load_config(MAIN)
    raised = wrapper.with_ceiling(load_config, 1500, say=said.append)(MAIN)
    assert plain["limits"][KEY] == 750                                   # what the registered file says
    assert raised["limits"] == {**plain["limits"], KEY: 1500}
    assert {k: v for k, v in raised.items() if k != "limits"} == {k: v for k, v in plain.items() if k != "limits"}
    assert raised["_sha256"] == plain["_sha256"]                         # each run records the file's own hash
    assert len(said) == 1 and "$1,500.00" in said[0] and "main.yaml says $750.00" in said[0]
    assert load_config(MAIN)["limits"][KEY] == 750                       # and the file is untouched


@pytest.mark.parametrize("arm", ["q1_ageing", "q2_policing", "q3_psa"])
def test_the_same_requests_are_planned(arm, capsys, monkeypatch, tmp_path):
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    data = tmp_path / "data"
    args = ["--config", str(MAIN), "--arm", arm, "--runs", "10", "--label", "main-B", "--data", str(data),
            "--confirm-spend", "--dry-run"]
    assert load_script("01_run_batch.py").main(args) == 0
    plain = capsys.readouterr().out
    assert load_script("01b_run_batch.py").main(["--spend-ceiling", "1500"] + args) == 0
    raised = capsys.readouterr().out
    assert "Nothing was sent." in plain and plain.count("version m") == 10
    assert raised.endswith(plain)                                        # the same ten versions, the same request
    extra = raised[: len(raised) - len(plain)]
    assert extra.startswith("Spending ceiling for this command: $1,500.00") and extra.count("\n") == 2
    assert not data.exists()


def test_a_batch_the_config_would_stop_goes_ahead(mock, client, cfg, tmp_path, monkeypatch):
    state, _ = mock
    usage = {"hasUsageRemaining": True, "extraUsage": {"limitUsdCents": 150000, "spentUsdCents": 77000}}
    monkeypatch.setattr("screenrepro.runner.usage_snapshot", lambda c: usage)

    def reviews_started():
        return sum(1 for method, path in state.requests if method == "POST" and "systematic-reviews" in path)

    def go(config, out):
        return run_batch(client, config, "review", 1, "t", out_root=tmp_path / out, sleep=no_sleep, log=quiet,
                         confirm_spend=True)

    cfg["limits"][KEY] = 750
    stopped = go(cfg, "a")                                               # $770 spent, ceiling $750
    assert stopped[0]["status"] == "not_sent" and "above the ceiling" in stopped[0]["stop_reason"]
    assert reviews_started() == 0

    wrapper = load_script("01b_run_batch.py")
    raised = wrapper.with_ceiling(lambda path: cfg, 1500, say=quiet)("main.yaml")
    done = go(raised, "b")                                               # $770 spent, ceiling $1,500
    assert done[0]["status"] == "completed" and reviews_started() == 1

    usage["extraUsage"]["spentUsdCents"] = 150001                        # above the new ceiling too
    assert go(raised, "c")[0]["status"] == "not_sent" and reviews_started() == 1


def test_the_wrapper_asks_for_a_ceiling_and_passes_on_the_exit_code(capsys, monkeypatch, tmp_path):
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    wrapper = load_script("01b_run_batch.py")
    rest = ["--config", str(MAIN), "--label", "x", "--data", str(tmp_path / "data")]
    with pytest.raises(SystemExit):                                      # no ceiling given
        wrapper.main(["--arm", "q1_ageing"] + rest)
    capsys.readouterr()
    assert wrapper.main(["--spend-ceiling", "0", "--arm", "q1_ageing"] + rest) == 2
    assert "above 0" in capsys.readouterr().out
    assert wrapper.main(["--spend-ceiling", "1500", "--arm", "no_such_arm"] + rest) == 2
    assert "Not started: unknown arm" in capsys.readouterr().out
    assert not (tmp_path / "data").exists()
