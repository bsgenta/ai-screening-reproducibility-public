"""scripts/01c_resend_refused.py: a repeat that Elicit refused is sent again, and nothing else is."""
import importlib.util
import json

import pytest

from conftest import FAST, ROOT, local_session, no_sleep
from screenrepro import versions
from screenrepro.elicit import MOCK_KEY, ElicitClient, canonical_json
from screenrepro.mock_server import MockState, start_mock
from screenrepro.report import check_replays
from screenrepro.runner import Guard, load_config, plan_runs, run_batch, sha256

MAIN = ROOT / "protocol" / "main.yaml"
ARM = "q2_policing"
REFUSE = ("POST", "systematic-reviews", 503)


def quiet(*_):
    return None


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fast_config(path=MAIN):
    """The registered config, with the stand-in's waiting times."""
    cfg = load_config(path)
    cfg["timing"] = dict(FAST)
    return cfg


@pytest.fixture
def stand_in(monkeypatch):
    """A local stand-in for Elicit that replays stored answers, reached the way the scripts reach it."""
    state = MockState(seed=1, replay=True)
    server, base_url, _ = start_mock(state)
    monkeypatch.setenv("ELICIT_BASE_URL", base_url)
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    client = ElicitClient(MOCK_KEY, base_url=base_url, session=local_session(), min_interval_s=0, sleep=no_sleep)
    yield state, client
    server.shutdown()


def go(client, cfg, n, label, data, **kw):
    return run_batch(client, cfg, ARM, n, label, out_root=data, confirm_spend=True, sleep=no_sleep, log=quiet, **kw)


def posts(state):
    return sum(1 for method, path in state.requests if method == "POST" and "systematic-reviews" in path)


def the_morning_of_26_november(state, client, cfg, data, failure=(REFUSE,), n=10):
    """A batch; its requests sent again, the first of which fails; then the rest of them."""
    first = go(client, cfg, n, "main-A", data)
    state.fail_next = list(failure)
    stopped = go(client, cfg, n, "main-A-again", data, resend="main-A")
    state.fail_next = []
    rest = go(client, cfg, n, "main-A-again", data, resend="main-A")
    assert [r["status"] for r in first] == ["completed"] * n and len(stopped) == 1
    assert [(r["version"], r["status"]) for r in rest] == [(r["version"], "completed") for r in first[1:]]
    return first, stopped[0], rest


def test_what_counts_as_refused():
    refused = load_script("01c_resend_refused.py").refused

    def run(**meta):
        return {"meta": meta}

    assert refused(run(status="http_503", files={}))
    assert refused(run(status="http_503"))
    # a review was created: Elicit received the request, whatever happened afterwards
    assert not refused(run(status="http_503", session_id="abc", files={"session_create.json": "0"}))
    assert not refused(run(status="http_503", session_id="abc"))
    assert not refused(run(status="http_503", files={"session_create.json": "0"}))
    # any other ending: the request may have been received
    for status in ("completed", "started", "timeout", "exports_missing", "network_error", "runner_error",
                   "http_402", "http_429", "http_500", "http_502", "http_504", None):
        assert not refused(run(status=status, files={})), status
    assert not refused({"meta": {}}) and not refused({})        # no record of how the run ended


def test_the_refused_request_is_sent_again_and_nothing_else(stand_in, tmp_path, monkeypatch):
    state, client = stand_in
    cfg, data = fast_config(), tmp_path / "data"
    first, stopped, rest = the_morning_of_26_november(state, client, cfg, data)
    assert stopped["status"] == "http_503" and not stopped.get("session_id") and stopped["files"] == {}
    refused_dir = data / "raw" / "main-A-again" / ARM / "run-001"
    before = {p.name: p.read_bytes() for p in refused_dir.iterdir()}
    assert set(before) == {"request.json", "error.txt", "meta.json"}

    # the ordinary script counts the refused request as sent again
    with pytest.raises(Guard, match="already been sent again"):
        plan_runs(cfg, ARM, 10, "main-A-again", data, resend="main-A")

    wrapper, said = load_script("01c_resend_refused.py"), []
    monkeypatch.setattr(versions, "stored_runs", wrapper.leaving_out_refused(versions.stored_runs, say=said.append))
    plan = plan_runs(cfg, ARM, 10, "main-A-again", data, resend="main-A")
    assert [name for name, _ in plan] == [first[0]["version"]]                     # that one request, no other
    assert sha256(canonical_json(plan[0][1])) == first[0]["request_sha256"] == stopped["request_sha256"]
    assert len(said) == 1 and "main-A-again/q2_policing run 1, version " + first[0]["version"] in said[0]

    sent_before = posts(state)
    sent = go(client, cfg, 10, "main-A-again", data, resend="main-A")
    assert posts(state) == sent_before + 1
    assert [(r["run"], r["version"], r["status"], r["resend_of"]) for r in sent] == \
        [(11, first[0]["version"], "completed", "main-A")]
    assert sent[0]["config_sha256"] == load_config(MAIN)["_sha256"]
    new_dir = data / "raw" / "main-A-again" / ARM / "run-011"
    assert (new_dir / "request.json").read_bytes() == (data / "raw" / "main-A" / ARM / "run-001" / "request.json").read_bytes()
    assert {p.name: p.read_bytes() for p in refused_dir.iterdir()} == before      # the refused attempt is kept as it was
    assert len(said) == 1                                                          # said once, not at every look

    # nothing is left to send, so a second go sends nothing
    with pytest.raises(Guard, match="already been sent again"):
        plan_runs(cfg, ARM, 10, "main-A-again", data, resend="main-A")
    with pytest.raises(Guard, match="already been sent again"):
        go(client, cfg, 10, "main-A-again", data, resend="main-A")
    assert posts(state) == sent_before + 1

    # the analysis pairs each repeat with the first result for the same request
    monkeypatch.undo()
    rows = check_replays(data / "raw", "main-A-again", ARM, id_column="Title")
    assert [(row["run"], row["first"]["run"]) for row in rows] == [(i, i) for i in range(2, 11)] + [(11, 1)]
    assert all(row["first"]["label"] == "main-A" and row["identical"] for row in rows)
    lines = [json.loads(line) for line in (data / "manifest.jsonl").read_text().splitlines()]
    assert [(line["label"], line["run"], line["status"]) for line in lines[-1:]] == [("main-A-again", 11, "completed")]


@pytest.mark.parametrize("failure, status", [
    ([("POST", "systematic-reviews", 500)], "http_500"),                 # another error: it may have been received
    ([("POST", "systematic-reviews", 429)], "http_429"),
    # refused only after the review was created; 40 is more than ten polls of three tries each
    ([("GET", "sessions/systematic-reviews/", 503)] * 40, "http_503"),
])
def test_a_repeat_that_failed_in_another_way_still_counts_as_sent(stand_in, tmp_path, monkeypatch, failure, status):
    state, client = stand_in
    cfg, data = fast_config(), tmp_path / "data"
    _, stopped, _ = the_morning_of_26_november(state, client, cfg, data, failure=failure, n=2)
    assert stopped["status"] == status and bool(stopped.get("session_id")) == (failure[0][0] == "GET")

    wrapper, said = load_script("01c_resend_refused.py"), []
    monkeypatch.setattr(versions, "stored_runs", wrapper.leaving_out_refused(versions.stored_runs, say=said.append))
    sent_before = posts(state)
    with pytest.raises(Guard, match="already been sent again"):
        go(client, cfg, 2, "main-A-again", data, resend="main-A")
    assert posts(state) == sent_before and said == []


def test_a_request_refused_twice_can_be_sent_a_third_time(stand_in, tmp_path, monkeypatch):
    state, client = stand_in
    cfg, data = fast_config(), tmp_path / "data"
    first, _, _ = the_morning_of_26_november(state, client, cfg, data, n=2)
    wrapper = load_script("01c_resend_refused.py")
    monkeypatch.setattr(versions, "stored_runs", wrapper.leaving_out_refused(versions.stored_runs, say=quiet))
    state.fail_next = [REFUSE]
    again = go(client, cfg, 2, "main-A-again", data, resend="main-A")
    assert [(r["run"], r["version"], r["status"]) for r in again] == [(3, first[0]["version"], "http_503")]
    third = go(client, cfg, 2, "main-A-again", data, resend="main-A")
    assert [(r["run"], r["version"], r["status"]) for r in third] == [(4, first[0]["version"], "completed")]


def test_the_script_only_sends_requests_again(capsys, monkeypatch, tmp_path):
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    wrapper, original = load_script("01c_resend_refused.py"), versions.stored_runs
    args = ["--spend-ceiling", "1500", "--config", str(MAIN), "--arm", ARM, "--label", "x",
            "--data", str(tmp_path / "data"), "--dry-run"]
    assert wrapper.main(args + ["--runs", "1"]) == 2                     # a batch of new versions: refused
    out = capsys.readouterr().out
    assert out.startswith("Not started: this script only sends again") and "--resend LABEL" in out
    assert wrapper.main(args + ["--res", "main-A"]) == 2                 # an abbreviation is not accepted either
    assert capsys.readouterr().out.startswith("Not started: this script only sends again")
    with pytest.raises(SystemExit):                                      # scripts/01b_run_batch.py wants its ceiling
        wrapper.main(args[2:] + ["--resend", "main-A"])
    assert versions.stored_runs is original and not (tmp_path / "data").exists()


def test_on_the_command_line(stand_in, tmp_path, monkeypatch, capsys):
    """The command as it is typed: a dry run, a ceiling that is too low, the request sent, and a second go."""
    state, client = stand_in
    data = tmp_path / "data"
    monkeypatch.setattr("screenrepro.runner.load_config", fast_config)   # the scripts read the config through this
    first, stopped, _ = the_morning_of_26_november(state, client, fast_config(), data)
    usage = {"hasUsageRemaining": True, "extraUsage": {"limitUsdCents": 150000, "spentUsdCents": 92168}}
    monkeypatch.setattr("screenrepro.runner.usage_snapshot", lambda c: usage)
    original, sent_before = versions.stored_runs, posts(state)
    version = first[0]["version"]
    rest = ["--config", str(MAIN), "--arm", ARM, "--resend", "main-A", "--label", "main-A-again",
            "--data", str(data), "--confirm-spend"]

    def command(script, *more):
        capsys.readouterr()
        code = load_script(script).main(list(more) + rest)
        assert versions.stored_runs is original                          # the change does not outlive the command
        return code, capsys.readouterr().out

    code, out = command("01b_run_batch.py", "--spend-ceiling", "1500", "--dry-run")
    assert code == 2 and "has already been sent again under 'main-A-again'" in out

    code, out = command("01c_resend_refused.py", "--spend-ceiling", "1500", "--dry-run")
    assert code == 0 and "would POST 1 request(s)" in out and "Nothing was sent." in out
    assert f"main-A-again/q2_policing run 1, version {version}." in out
    assert f"   1. version {version}   request sha256 {first[0]['request_sha256'][:12]}" in out
    assert f"request sha256: {stopped['request_sha256']}" in out and out.count("version m") == 2
    assert posts(state) == sent_before and not (data / "raw" / "main-A-again" / ARM / "run-011").exists()

    code, out = command("01c_resend_refused.py", "--spend-ceiling", "900")           # $921.68 is already spent
    assert code == 1 and "above the ceiling" in out and posts(state) == sent_before
    assert json.loads((data / "raw" / "main-A-again" / ARM / "run-011" / "meta.json").read_text())["status"] == "not_sent"

    code, out = command("01c_resend_refused.py", "--spend-ceiling", "1500")
    assert code == 0 and "1 of 1 runs completed." in out and posts(state) == sent_before + 1
    meta = json.loads((data / "raw" / "main-A-again" / ARM / "run-012" / "meta.json").read_text())
    assert (meta["version"], meta["status"], meta["resend_of"]) == (version, "completed", "main-A")
    assert meta["request_sha256"] == first[0]["request_sha256"] and meta["config_sha256"] == load_config(MAIN)["_sha256"]

    code, out = command("01c_resend_refused.py", "--spend-ceiling", "1500")           # typed a second time by mistake
    assert code == 2 and "has already been sent again under 'main-A-again'" in out
    assert posts(state) == sent_before + 1

    for arm in ("q1_ageing", "q3_psa"):                                  # nothing of theirs was refused
        rest[rest.index("--arm") + 1] = arm
        code, out = command("01c_resend_refused.py", "--spend-ceiling", "1500", "--dry-run")
        assert code == 2 and "no completed runs" in out
    assert posts(state) == sent_before + 1
