import importlib.util
import json

import pytest

from conftest import ROOT, SECRET, local_session, no_sleep
from screenrepro.elicit import ElicitClient, ElicitError, ElicitNetworkError, canonical_json
from screenrepro.runner import Guard, check_arm, load_config, run_batch, sha256, usage_blocks


def quiet(*_):
    return None


def go(client, cfg, arm, n, label="t", out=None, **kw):
    return run_batch(client, cfg, arm, n, label, out_root=out, sleep=no_sleep, log=quiet, **kw)


def posts(state, fragment):
    return sum(1 for method, path in state.requests if method == "POST" and fragment in path)


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- client ---------------------------------------------------------------

def test_usage_and_search(client):
    assert client.usage().json()["hasUsageRemaining"] is True
    reply = client.search_papers({"query": "q", "searchMode": "keyword", "maxResults": 5})
    assert len(reply.json()["papers"]) == 5


def test_wrong_key_is_an_error(mock):
    _, base_url = mock
    bad = ElicitClient("wrong", base_url=base_url, session=local_session(), min_interval_s=0, sleep=no_sleep)
    with pytest.raises(ElicitError) as err:
        bad.usage()
    assert err.value.status == 401


def test_key_is_never_sent_to_another_host(client):
    with pytest.raises(ValueError, match="refusing to send the API key"):
        client._call("GET", "http://example.org/api/v2/usage")
    assert client.n_requests == 0


def test_reads_are_retried_but_rate_limits_are_not(mock, client):
    state, _ = mock
    state.fail_next = [("GET", "/usage", 500), ("GET", "/usage", 503)]
    assert client.usage().status == 200                       # two failures, then success
    state.requests.clear()
    state.fail_next = [("GET", "/usage", 429)]
    with pytest.raises(ElicitError) as err:
        client.usage()
    assert err.value.status == 429
    assert state.requests == [("GET", "/api/v2/usage")]       # asked once, not again


def test_writes_are_never_repeated(mock, client):
    state, _ = mock
    state.fail_next = [("POST", "search/papers", 500)]
    with pytest.raises(ElicitError):
        client.search_papers({"query": "q"})
    assert posts(state, "search/papers") == 1


def test_pacing_spaces_requests():
    waits, now = [], [0.0]
    c = ElicitClient("k", min_interval_s=1.5, sleep=lambda s: (waits.append(s), now.__setitem__(0, now[0] + s)),
                     clock=lambda: now[0])
    c._pace()
    c._pace()
    now[0] += 5
    c._pace()
    assert waits == [1.5]


def test_no_answer_is_reported_as_network_error():
    dead = ElicitClient("k", base_url="http://127.0.0.1:9/api/v2", session=local_session(),
                        min_interval_s=0, sleep=no_sleep, timeout_s=2)
    with pytest.raises(ElicitNetworkError):
        dead.search_papers({"query": "q"})
    assert dead.n_requests == 1                               # the POST was tried once only


def test_urls_are_built_from_full_root_relative_and_relative_forms():
    c = ElicitClient("k", base_url="https://elicit.com/api/v2/")
    assert c._url("usage") == "https://elicit.com/api/v2/usage"
    assert c._url("/api/v2/sessions/systematic-reviews/abc") == "https://elicit.com/api/v2/sessions/systematic-reviews/abc"
    assert c._url("https://elicit.com/api/v2/x") == "https://elicit.com/api/v2/x"


def test_review_is_polled_even_if_the_reply_has_no_self_link(mock, client, cfg, tmp_path, monkeypatch):
    original = client.start_review

    def without_links(body):
        reply = original(body)
        payload = reply.json()
        payload.pop("links")
        reply.raw = json.dumps(payload).encode()
        return reply

    monkeypatch.setattr(client, "start_review", without_links)
    records = go(client, cfg, "review", 1, out=tmp_path, confirm_spend=True)
    assert records[0]["status"] == "completed"


def test_canonical_json_is_stable():
    assert canonical_json({"b": 1, "a": "é"}) == canonical_json({"a": "é", "b": 1}) == '{"a":"é","b":1}'.encode()


# ---- runner ---------------------------------------------------------------

def test_search_batch_stores_everything(mock, client, cfg, tmp_path):
    lines = []
    records = run_batch(client, cfg, "search_semantic", 3, "t", out_root=tmp_path, sleep=no_sleep, log=lines.append)
    assert [r["status"] for r in records] == ["completed"] * 3
    assert all("run 00" in line and "papers returned)" in line for line in lines)      # the count is shown
    arm_dir = tmp_path / "raw" / "t" / "search_semantic"
    runs = sorted(p.name for p in arm_dir.iterdir())
    assert runs == ["run-001", "run-002", "run-003"]
    requests_sent = {(arm_dir / r / "request.json").read_bytes() for r in runs}
    assert requests_sent == {canonical_json(cfg["arms"]["search_semantic"]["body"])}   # byte-identical
    for r in runs:
        meta = json.loads((arm_dir / r / "meta.json").read_text())
        assert meta["files"]["response.json"] == sha256((arm_dir / r / "response.json").read_bytes())
        assert meta["request_sha256"] == sha256((arm_dir / r / "request.json").read_bytes())
        assert meta["usage_before"]["percentUsed"] <= meta["usage_after"]["percentUsed"]
        assert meta["started_utc"].endswith("Z") and meta["environment"]["python"]
    lines = (tmp_path / "manifest.jsonl").read_text().splitlines()
    assert len(lines) == 3 and json.loads(lines[0])["status"] == "completed"
    # a second invocation continues the numbering instead of overwriting
    go(client, cfg, "search_semantic", 1, out=tmp_path)
    assert (arm_dir / "run-004").is_dir()


def test_review_batch_downloads_exports_without_the_key(mock, client, cfg, tmp_path):
    state, _ = mock
    lines = []
    records = run_batch(client, cfg, "review", 2, "t", out_root=tmp_path, confirm_spend=True,
                        sleep=no_sleep, log=lines.append)
    assert [r["status"] for r in records] == ["completed", "completed"]
    shown = "\n".join(lines)                      # progress is reported while a review runs
    assert "review started at Elicit: http" in shown and "status: processing, stage: screening_abstract" in shown
    assert "status: completed, stage: done" in shown and "fetching the result files" in shown
    run = tmp_path / "raw" / "t" / "review" / "run-001"
    for name in ("request.json", "session_create.json", "session_final.json", "meta.json",
                 "exports/search.csv", "exports/screen.csv"):
        assert (run / name).exists(), name
    final = json.loads((run / "session_final.json").read_text())
    assert final["status"] == "completed" and final["exportsStatus"] == "ready"
    assert state.export_requests_with_auth == 0
    assert records[0]["session_id"] and records[0]["exports_missing"] == []
    assert posts(state, "systematic-reviews") == 2


def test_the_key_is_never_written_to_disk(mock, client, cfg, tmp_path):
    go(client, cfg, "search_keyword", 1, out=tmp_path)
    go(client, cfg, "review", 1, out=tmp_path, confirm_spend=True)
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert SECRET.encode() not in path.read_bytes(), path


def test_guards_refuse_before_sending(mock, client, cfg, tmp_path):
    state, _ = mock
    with pytest.raises(Guard, match="confirm-spend"):
        go(client, cfg, "review", 1, out=tmp_path)
    with pytest.raises(Guard, match="per invocation"):
        go(client, cfg, "search_semantic", 6, out=tmp_path)
    with pytest.raises(Guard, match="unknown arm"):
        go(client, cfg, "nope", 1, out=tmp_path)
    assert state.requests == []


def test_a_failed_write_stops_the_batch_and_is_logged(mock, client, cfg, tmp_path):
    state, _ = mock
    state.fail_next = [("POST", "systematic-reviews", 402)]
    records = go(client, cfg, "review", 3, out=tmp_path, confirm_spend=True)
    assert len(records) == 1 and records[0]["status"] == "http_402"
    assert posts(state, "systematic-reviews") == 1
    run = tmp_path / "raw" / "t" / "review" / "run-001"
    assert (run / "error.txt").exists() and (run / "meta.json").exists()
    assert json.loads((tmp_path / "manifest.jsonl").read_text().splitlines()[0])["status"] == "http_402"


def test_polling_rides_out_short_trouble(mock, client, cfg, tmp_path):
    state, _ = mock
    state.fail_next = [("GET", "sessions/systematic-reviews/", 500)] * 4   # more than one call's retries
    records = go(client, cfg, "review", 1, out=tmp_path, confirm_spend=True)
    assert records[0]["status"] == "completed"
    assert posts(state, "systematic-reviews") == 1


def test_a_review_that_never_finishes_times_out(mock, client, cfg, tmp_path):
    state, _ = mock
    state.polls_before_done = 10 ** 9
    ticks = iter(range(0, 10 ** 6, 30))
    records = run_batch(client, cfg, "review", 2, "t", out_root=tmp_path, confirm_spend=True,
                        sleep=no_sleep, clock=lambda: next(ticks), log=quiet)
    assert len(records) == 1 and records[0]["status"] == "timeout"
    assert (tmp_path / "raw" / "t" / "review" / "run-001" / "session_final.json").exists()


def test_missing_exports_are_flagged_not_ignored(mock, client, cfg, tmp_path):
    state, _ = mock
    cfg["arms"]["review"]["body"]["extraction"] = {"questions": [{"name": "n", "instructions": "i"}]}
    records = go(client, cfg, "review", 2, out=tmp_path, confirm_spend=True)   # the stand-in has no extract export
    assert len(records) == 1 and records[0]["status"] == "exports_missing"
    assert records[0]["exports_missing"] == ["extract"]


def test_network_failure_is_logged_and_stops(cfg, tmp_path):
    dead = ElicitClient("k", base_url="http://127.0.0.1:9/api/v2", session=local_session(),
                        min_interval_s=0, sleep=no_sleep, timeout_s=2)
    records = go(dead, cfg, "search_semantic", 3, out=tmp_path)
    assert len(records) == 1 and records[0]["status"] == "network_error"
    assert records[0]["usage_before"] == {"error": "ElicitNetworkError"}


def test_usage_ceiling():
    assert usage_blocks({"hasUsageRemaining": False}, {}) == "Elicit reports no usage remaining"
    over = {"hasUsageRemaining": True, "extraUsage": {"limitUsdCents": 20000, "spentUsdCents": 5001}}
    assert "above the ceiling" in usage_blocks(over, {"stop_if_extra_usage_spent_usd_above": 50})
    assert usage_blocks(over, {"stop_if_extra_usage_spent_usd_above": 51}) is None
    assert usage_blocks({"error": "HTTP 500"}, {"stop_if_extra_usage_spent_usd_above": 0}) is None
    assert usage_blocks({"hasUsageRemaining": True, "extraUsage": None}, {"stop_if_extra_usage_spent_usd_above": 1}) is None


def test_review_is_not_started_when_usage_is_exhausted(mock, client, cfg, tmp_path, monkeypatch):
    state, _ = mock
    monkeypatch.setattr("screenrepro.runner.usage_snapshot", lambda c: {"hasUsageRemaining": False})
    records = go(client, cfg, "review", 2, out=tmp_path, confirm_spend=True)
    assert len(records) == 1 and records[0]["status"] == "not_sent"
    assert posts(state, "systematic-reviews") == 0


# ---- config ---------------------------------------------------------------

def test_shipped_configs_load_and_requests_are_as_intended():
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    assert set(pilot["arms"]) == {"search_semantic", "search_keyword", "review_keyword_thorough",
                                  "review_keyword_fast", "review_semantic_thorough",
                                  "probe_punctuation", "probe_reworded_1", "probe_reworded_2",
                                  "probe_title", "probe_details", "probe_question",
                                  "probe_one_criterion", "probe_order", "fresh_marks"}
    sem = pilot["arms"]["search_semantic"]["body"]
    assert sem["filters"] == {"minYear": 2005, "maxYear": 2021}       # no limit on the type of article
    assert sem["query"].startswith("What is the effectiveness of smart living environments")
    kw = pilot["arms"]["search_keyword"]["body"]
    assert kw["corpus"] == "pubmed" and "2005:2021[dp]" in kw["query"] and "\n" not in kw["query"]
    assert "[pt]" not in kw["query"] and "review" not in kw["query"].lower()
    assert kw["maxResults"] == sem["maxResults"] == 500               # the Scale plan's search ceiling
    thorough = pilot["arms"]["review_keyword_thorough"]["body"]
    fast = pilot["arms"]["review_keyword_fast"]["body"]
    assert thorough["searches"][0]["query"] == kw["query"]            # same query as the control
    assert thorough["searches"][0] == fast["searches"][0] and thorough["searches"][0]["maxResults"] == 500
    assert thorough["abstractScreening"]["criteria"][0]["name"] == "Original study"
    assert thorough["abstractScreening"]["criteria"] == fast["abstractScreening"]["criteria"]
    assert len(thorough["abstractScreening"]["criteria"]) == 5
    assert (thorough["abstractScreening"]["depth"], fast["abstractScreening"]["depth"]) == ("thorough", "fast")
    assert "generate" not in thorough["abstractScreening"] and "extraction" not in thorough
    assert len(pilot["_sha256"]) == 64
    assert not any(arm.get("draft") for arm in pilot["arms"].values())          # signed off on 12 November 2026
    # the probes are the thorough keyword screening with only the wording of the criteria varied
    original = thorough["abstractScreening"]["criteria"]
    for name in ("probe_punctuation", "probe_reworded_1", "probe_reworded_2"):
        probe = pilot["arms"][name]["body"]
        assert {k: v for k, v in probe.items() if k != "abstractScreening"} == \
               {k: v for k, v in thorough.items() if k != "abstractScreening"}
        assert probe["abstractScreening"]["depth"] == "thorough"
        varied = probe["abstractScreening"]["criteria"]
        assert [c["name"] for c in varied] == [c["name"] for c in original]
        assert all(v["instructions"] != o["instructions"] for v, o in zip(varied, original))
    punct = pilot["arms"]["probe_punctuation"]["body"]["abstractScreening"]["criteria"]
    assert [c["instructions"] + "." for c in punct] == [c["instructions"] for c in original]   # same words exactly
    for name in [n for n, arm in pilot["arms"].items() if arm["kind"] == "review"]:
        export = pilot["arms"][name]["export"]                                  # how to read Elicit's files
        assert export["columns"]["decision"] == "Screening judgement" and export["decision_map"] == {"Include": 1, "Exclude": 0}
        assert "export" not in pilot["arms"][name]["body"]                      # never part of the request
    load_config(ROOT / "protocol" / "rehearsal.yaml")


def test_requests_already_sent_to_elicit_have_not_changed():
    """Elicit replays a request it has seen. Editing one of these, even by a space, would turn
    it into a different request, so their hashes are pinned to the ones in the data."""
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    sent = {"search_semantic": "724835f69245", "search_keyword": "de8f7e03c618",
            "review_keyword_thorough": "78591153529c", "review_keyword_fast": "ccafa6eca287",
            "probe_punctuation": "642f15077276", "probe_reworded_1": "53ee2787c479",
            "probe_reworded_2": "4494169faa6a"}
    for name, prefix in sent.items():
        assert sha256(canonical_json(pilot["arms"][name]["body"])).startswith(prefix), name


def test_each_second_round_probe_changes_one_thing():
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    base = pilot["arms"]["review_keyword_thorough"]["body"]
    original = base["abstractScreening"]["criteria"]

    def changed(name):
        body = pilot["arms"][name]["body"]
        return body, sorted(k for k in set(base) | set(body) if base.get(k) != body.get(k))

    body, keys = changed("probe_title")
    assert keys == ["title"] and body["title"]
    body, keys = changed("probe_details")
    assert keys == ["protocolDetails"] and body["protocolDetails"]
    body, keys = changed("probe_question")
    assert keys == ["researchQuestion"] and body["researchQuestion"] + "?" == base["researchQuestion"]

    body, keys = changed("probe_one_criterion")
    assert keys == ["abstractScreening"] and body["abstractScreening"]["depth"] == "thorough"
    varied = body["abstractScreening"]["criteria"]
    assert varied[:4] == original[:4] and varied[4]["name"] == original[4]["name"]
    assert varied[4]["instructions"] + "." == original[4]["instructions"]

    body, keys = changed("probe_order")
    assert keys == ["abstractScreening"] and body["abstractScreening"]["depth"] == "thorough"
    assert body["abstractScreening"]["criteria"] == original[::-1]

    fixed = [arm for arm in pilot["arms"].values() if "versions" not in arm]
    hashes = {sha256(canonical_json(arm["body"])) for arm in fixed}
    assert len(hashes) == len(fixed)                                            # no two arms send the same request


@pytest.mark.parametrize("arm, message", [
    ({"kind": "search", "body": {"query": "q", "maxresults": 5}}, "not in the API reference"),
    ({"kind": "search", "body": {"query": "q", "searchMode": "keyword", "filters": {"minYear": 2000}}},
     "does not accept filters with keyword"),
    ({"kind": "search", "body": {"query": "q", "filters": {"year": 2000}}}, "not in the API reference"),
    ({"kind": "search", "body": {}}, "needs a query"),
    ({"kind": "review", "body": {"researchQuestion": "q", "abstractScreening": {"generate": True}}},
     "differ between runs"),
    ({"kind": "review", "body": {"researchQuestion": "q", "fulltextScreening": {"depth": "fast"}}},
     "requires abstract screening"),
    ({"kind": "review", "body": {"researchQuestion": "q", "generateReport": True}}, "requires extraction"),
    ({"kind": "review", "body": {"researchQuestion": "q", "searches": [{"query": "q", "filters": {}}]}},
     "not in the API reference"),
    ({"kind": "other", "body": {}}, "kind must be"),
])
def test_config_mistakes_are_caught(arm, message):
    with pytest.raises(Guard, match=message):
        check_arm("x", arm)


# ---- scripts --------------------------------------------------------------

def test_dry_run_shows_the_request_and_contacts_nobody(capsys, monkeypatch):
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    script = load_script("01_run_batch.py")
    code = script.main(["--arm", "review_keyword_thorough", "--runs", "5", "--label", "pilot-A", "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0 and "Nothing was sent." in out and '"depth":"thorough"' in out


def test_draft_arms_do_not_run(capsys, monkeypatch, tmp_path):
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    script = load_script("01_run_batch.py")
    config = tmp_path / "draft.yaml"
    config.write_text("arms:\n  unchecked:\n    kind: search\n    draft: true\n    body:\n      query: q\n")
    data = tmp_path / "data"
    code = script.main(["--config", str(config), "--arm", "unchecked", "--runs", "1", "--label", "x",
                        "--data", str(data)])
    assert code == 2 and "draft" in capsys.readouterr().out
    assert not data.exists()
    assert script.main(["--arm", "search_semantic", "--label", "bad label!", "--data", str(data)]) == 2


def test_smoke_test_in_rehearsal_mode_needs_no_key(capsys, monkeypatch):
    from screenrepro.mock_server import start_mock
    server, base_url, _ = start_mock()
    monkeypatch.setenv("ELICIT_BASE_URL", base_url)
    monkeypatch.delenv("ELICIT_API_KEY", raising=False)
    try:
        code = load_script("00_smoke_test.py").main(["--search"])
    finally:
        server.shutdown()
    out = capsys.readouterr().out
    assert code == 0 and "REHEARSAL MODE" in out and "returned 3 papers" in out
