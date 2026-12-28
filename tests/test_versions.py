import copy
import importlib.util
import json

import pytest

from conftest import ROOT, no_sleep
from screenrepro import versions
from screenrepro.elicit import canonical_json
from screenrepro.parse import build_derived
from screenrepro.report import check_replays, render_replays
from screenrepro.runner import Guard, check_arm, load_config, load_configs, plan_runs, run_batch, sha256


def review_body(question="Does it work?", criteria=None, depth="thorough", **extra):
    criteria = criteria or [{"name": "A", "instructions": "One."}, {"name": "B", "instructions": "Two."}]
    return {"researchQuestion": question,
            "searches": [{"query": "q", "corpus": "pubmed", "searchMode": "keyword", "maxResults": 300}],
            "abstractScreening": {"depth": depth, "criteria": criteria}, **extra}


def fresh_arm(seed=3, **body):
    return {"kind": "review", "versions": {"vary": "final marks", "seed": seed}, "body": review_body(**body)}


@pytest.fixture
def vcfg(cfg):
    cfg = copy.deepcopy(cfg)
    cfg["arms"]["fresh"] = fresh_arm()
    return cfg


def run(client, cfg, arm, n, label, tmp_path, **kw):
    return run_batch(client, cfg, arm, n, label, out_root=tmp_path, confirm_spend=True, sleep=no_sleep,
                     log=lambda *_: None, **kw)


# ---- the text key: what Elicit's stored answer was found to be attached to ----------------
def test_text_key_ignores_what_elicit_ignores_and_sees_what_it_sees():
    base = review_body()
    key = versions.text_key(base)
    # the pilot saw a replay when only these changed
    assert versions.text_key(review_body(title="A title")) == key
    assert versions.text_key(review_body(protocolDetails="Some details")) == key
    assert versions.text_key(review_body(criteria=base["abstractScreening"]["criteria"][::-1])) == key
    # and a fresh judgment when one character of the question or of a criterion changed
    assert versions.text_key(review_body(question="Does it work")) != key
    assert versions.text_key(review_body(criteria=[{"name": "A", "instructions": "One."},
                                                   {"name": "B", "instructions": "Two"}])) != key
    assert versions.text_key(review_body(depth="fast")) != key
    # a search is replayed when the whole request is the same
    search = {"query": "q", "maxResults": 5}
    assert versions.text_key(search) == sha256(canonical_json(search))
    assert versions.text_key({"query": "q", "maxResults": 6}) != versions.text_key(search)


# ---- making versions ---------------------------------------------------------------------
def test_final_mark_versions_keep_every_word():
    body = review_body()
    made = dict(versions.final_mark_versions(body))
    assert len(made) == 8 and set(made) == {f"m{q}-{a}{b}" for q in "01" for a in "01" for b in "01"}
    assert made["m1-11"] == body                                         # the request as written is one of them
    assert made["m0-11"]["researchQuestion"] == "Does it work"
    assert [c["instructions"] for c in made["m1-01"]["abstractScreening"]["criteria"]] == ["One", "Two."]
    for version in made.values():                                        # nothing else differs
        assert version["searches"] == body["searches"]
        assert [c["name"] for c in version["abstractScreening"]["criteria"]] == ["A", "B"]
        assert version["researchQuestion"].rstrip("?") == "Does it work"
    assert body["researchQuestion"] == "Does it work?"                   # the original is left alone
    assert len({versions.text_key(v) for v in made.values()}) == 8      # each would be judged afresh


@pytest.mark.parametrize("body, message", [
    (review_body(question="No mark at the end"), "the question"),
    (review_body(criteria=[{"name": "A", "instructions": "Trailing space. "}]), "criterion 'A'"),
    ({"researchQuestion": "Q?"}, "typed criteria"),
])
def test_final_marks_need_a_final_mark(body, message):
    with pytest.raises(ValueError, match=message):
        versions.final_mark_versions(body)


def test_the_order_of_versions_is_fixed_by_the_seed_alone():
    first = [name for name, _ in versions.all_versions(fresh_arm(seed=3))]
    assert first == [name for name, _ in versions.all_versions(fresh_arm(seed=3))]
    assert first != [name for name, _ in versions.all_versions(fresh_arm(seed=4))]
    assert sorted(first) == sorted(name for name, _ in versions.all_versions(fresh_arm(seed=4)))
    # anyone can recompute it: sorted by the SHA-256 of "<seed>:<name>"
    assert first == sorted(first, key=lambda name: sha256(f"3:{name}".encode()))


def test_listed_versions_replace_the_criteria_and_keep_the_rest():
    arm = {"kind": "review", "body": review_body(), "versions": {"seed": 1, "list": [
        {"id": "r1", "criteria": [{"name": "A", "instructions": "Uno."}]},
        {"id": "r2", "researchQuestion": "Is it effective?", "criteria": [{"name": "A", "instructions": "One."}]}]}}
    made = dict(versions.all_versions(arm))
    assert set(made) == {"r1", "r2"}
    assert made["r1"]["researchQuestion"] == "Does it work?" and made["r2"]["researchQuestion"] == "Is it effective?"
    assert made["r1"]["abstractScreening"] == {"depth": "thorough", "criteria": [{"name": "A", "instructions": "Uno."}]}
    assert made["r1"]["searches"] == arm["body"]["searches"]


@pytest.mark.parametrize("spec, message", [
    ({"vary": "final marks"}, "seed"),
    ({"vary": "final marks", "seed": 1, "list": []}, "exactly one"),
    ({"seed": 1}, "exactly one"),
    ({"vary": "words", "seed": 1}, "final marks"),
    ({"vary": "final marks", "seed": 1, "order": "random"}, "unknown field"),
    ({"vary": "final marks", "seed": 1, "balance": "every mark"}, "question mark"),
    ({"seed": 1, "balance": "question mark",
      "list": [{"id": "a", "criteria": [{"name": "A", "instructions": "x"}]}]}, "needs `vary: final marks`"),
    ({"seed": 1, "list": [{"id": "a", "criteria": [{"name": "A", "instructions": "x"}]},
                          {"id": "a", "criteria": [{"name": "A", "instructions": "y"}]}]}, "same id"),
    ({"seed": 1, "list": [{"id": "a", "criteria": [{"name": "A", "instructions": "x"}]},
                          {"id": "b", "criteria": [{"name": "A", "instructions": "x"}]}]}, "same question and criteria"),
    ({"seed": 1, "list": [{"id": "a"}]}, "needs an id and its criteria"),
])
def test_mistakes_in_a_versions_block_are_caught_before_anything_is_sent(spec, message):
    with pytest.raises(Guard, match=message):
        check_arm("x", {"kind": "review", "body": review_body(), "versions": spec})


def test_only_reviews_have_versions():
    with pytest.raises(Guard, match="only review arms"):
        check_arm("x", {"kind": "search", "body": {"query": "q"}, "versions": {"vary": "final marks", "seed": 1}})


# ---- the shipped arm ---------------------------------------------------------------------
def test_the_shipped_fresh_arm_reproduces_the_requests_already_sent():
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    arm = pilot["arms"]["fresh_marks"]
    assert arm["body"] == pilot["arms"]["review_keyword_thorough"]["body"]
    made = dict(versions.all_versions(arm))
    assert len(made) == 64
    # four of the 64 were sent on 12 November 2026, as the original request and three probes
    sent = {"m1-11111": "review_keyword_thorough", "m1-00000": "probe_punctuation",
            "m0-11111": "probe_question", "m1-11110": "probe_one_criterion"}
    for name, earlier in sent.items():
        assert canonical_json(made[name]) == canonical_json(pilot["arms"][earlier]["body"]), name
    # the probes that Elicit answered from store have the original's text key
    original = versions.text_key(arm["body"])
    for replayed in ("probe_title", "probe_details", "probe_order"):
        assert versions.text_key(pilot["arms"][replayed]["body"]) == original
    for fresh in ("probe_punctuation", "probe_reworded_1", "probe_reworded_2", "probe_question",
                  "probe_one_criterion", "review_keyword_fast"):
        assert versions.text_key(pilot["arms"][fresh]["body"]) != original


def test_the_main_study_config_continues_the_pilot_for_question_one():
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    main = load_config(ROOT / "protocol" / "main.yaml")
    assert set(main["arms"]) == {"q1_ageing", "q2_policing", "q3_psa"}
    # question 1 is the pilot's request with the pilot's seed: the same versions in the same order
    assert main["arms"]["q1_ageing"]["body"] == pilot["arms"]["fresh_marks"]["body"]
    assert main["arms"]["q1_ageing"]["versions"] == {**pilot["arms"]["fresh_marks"]["versions"],
                                                      "balance": "question mark"}
    seeds = set()
    for name, arm in main["arms"].items():
        made = versions.all_versions(arm)
        assert len(made) >= 32, name                     # enough for ten fresh runs in each of two periods
        search = arm["body"]["searches"][0]
        assert search["searchMode"] == "keyword" and search["maxResults"] <= 500
        assert arm["body"]["abstractScreening"]["depth"] == "thorough"
        assert arm["export"]["columns"]["elicit_id"] == "Paper ID"
        seeds.add(arm["versions"]["seed"])
        # a new batch of ten: the next five versions that keep the question mark and the next five that drop it
        batch = [v for v, _ in plan_runs(main, name, 10, "main-A", ROOT / "no-such-data")]
        kept = [v for v, _ in made if v.startswith("m1")][:5]
        dropped = [v for v, _ in made if v.startswith("m0")][:5]
        assert sorted(batch) == sorted(kept + dropped), name
        assert batch == [v for v, _ in made if v in batch], name       # sent in the fixed order
    assert len(seeds) == 3


def test_a_balanced_batch_keeps_and_drops_the_question_mark_equally_often():
    order = ["m1-00", "m1-01", "m0-00", "m1-10", "m1-11", "m0-01", "m0-10", "m0-11"]

    def pick(n, already=()):
        unsent = [(name, {}) for name in order if name not in already]     # what was completed was sent
        return [name for name, _ in versions.pick_balanced(unsent, n, list(already))]

    assert pick(4) == ["m1-00", "m1-01", "m0-00", "m0-01"]            # two of each, in the fixed order
    assert pick(1) == ["m1-00"]                                        # level: the next in the fixed order
    assert pick(3) == ["m1-00", "m1-01", "m0-00"]
    # a replacement comes from the group that is behind, whatever comes next in the order
    assert pick(1, ["m1-00", "m1-01", "m0-00"]) == ["m0-01"]
    assert pick(2, ["m0-00"]) == ["m1-00", "m1-01"]
    assert pick(8) == order
    with pytest.raises(ValueError, match="drops the question mark"):
        versions.pick_balanced([("m1-00", {}), ("m1-01", {}), ("m0-00", {})], 2, ["m1-10", "m1-11"])
    assert versions.question_mark_group("m0-1101") == "m0" and versions.question_mark_group("m1-0") == "m1"
    assert versions.question_mark_group("reworded-1") is None and versions.question_mark_group(None) is None


def test_a_balanced_arm_tops_up_the_group_that_is_behind(mock, client, vcfg, tmp_path):
    cfg = copy.deepcopy(vcfg)
    cfg["arms"]["fresh"]["versions"]["balance"] = "question mark"
    order = [name for name, _ in versions.all_versions(cfg["arms"]["fresh"])]
    kept, dropped = [v for v in order if v.startswith("m1")], [v for v in order if v.startswith("m0")]
    first = run(client, cfg, "fresh", 3, "A", tmp_path / "data")
    sent = [m["version"] for m in first]
    assert sorted(v[:2] for v in sent) in (["m0", "m1", "m1"], ["m0", "m0", "m1"])
    assert sent == [v for v in order if v in sent]
    # one more under the same label comes from the group with fewer runs so far
    more = run(client, cfg, "fresh", 1, "A", tmp_path / "data")
    behind = "m0" if [v[:2] for v in sent].count("m0") == 1 else "m1"
    assert more[0]["version"][:2] == behind
    assert more[0]["version"] == next(v for v in (dropped if behind == "m0" else kept) if v not in sent)
    # a new label starts level again and never repeats a version
    again = [m["version"] for m in run(client, cfg, "fresh", 4, "B", tmp_path / "data")]
    assert sorted(v[:2] for v in again) == ["m0", "m0", "m1", "m1"]
    assert not set(again) & set(sent + [more[0]["version"]])
    with pytest.raises(Guard, match="has 0 version"):
        plan_runs(cfg, "fresh", 1, "C", tmp_path / "data")


def test_the_search_that_was_checked_is_the_search_that_is_sent():
    main = load_config(ROOT / "protocol" / "main.yaml")
    tests = load_config(ROOT / "protocol" / "search_tests.yaml")
    assert main["arms"]["q2_policing"]["body"]["searches"][0]["query"] == tests["arms"]["q2_final"]["body"]["query"]
    assert main["arms"]["q3_psa"]["body"]["searches"][0]["query"] == tests["arms"]["q3_final"]["body"]["query"]


def test_several_configs_are_read_together(tmp_path):
    every = sorted(str(p) for p in (ROOT / "protocol").glob("*.yaml") if p.name != "rehearsal.yaml")
    merged = load_configs(every)
    assert {"review_keyword_thorough", "fresh_marks", "q1_ageing", "q3_psa"} <= set(merged["arms"])
    # an arm name may not mean two different things
    a = tmp_path / "a.yaml"
    a.write_text("arms:\n  x:\n    kind: search\n    body:\n      query: one\n")
    b = tmp_path / "b.yaml"
    b.write_text("arms:\n  x:\n    kind: search\n    body:\n      query: two\n")
    assert set(load_configs([a, a])["arms"]) == {"x"}
    with pytest.raises(Guard, match="defined differently"):
        load_configs([a, b])


# ---- batches of versions ----------------------------------------------------------------
def test_a_batch_sends_versions_that_were_never_sent(mock, client, vcfg, tmp_path):
    order = [name for name, _ in versions.all_versions(vcfg["arms"]["fresh"])]
    first = run(client, vcfg, "fresh", 3, "fresh-A", tmp_path)
    assert [r["version"] for r in first] == order[:3] and all(r["status"] == "completed" for r in first)
    sent = [json.loads((tmp_path / "raw" / "fresh-A" / "fresh" / f"run-{i:03d}" / "request.json").read_text())
            for i in (1, 2, 3)]
    assert len({versions.text_key(b) for b in sent}) == 3
    # the next batch carries on where the first stopped, under any label
    second = run(client, vcfg, "fresh", 2, "fresh-B", tmp_path)
    assert [r["version"] for r in second] == order[3:5]
    # the manifest names the version of each run
    lines = [json.loads(line) for line in (tmp_path / "manifest.jsonl").read_text().splitlines()]
    assert [line["version"] for line in lines] == order[:5]
    # three versions are left, so four cannot be had
    with pytest.raises(Guard, match="3 version"):
        plan_runs(vcfg, "fresh", 4, "fresh-C", tmp_path)


def test_a_version_sent_under_another_arm_is_not_sent_again_as_fresh(mock, client, vcfg, tmp_path):
    # the same question and criteria, sent earlier as an ordinary request with a title and another order
    body = review_body(title="Earlier", criteria=vcfg["arms"]["fresh"]["body"]["abstractScreening"]["criteria"][::-1])
    vcfg["arms"]["earlier"] = {"kind": "review", "body": body}
    run(client, vcfg, "earlier", 1, "probe", tmp_path)
    names = [name for name, _ in plan_runs(vcfg, "fresh", 5, "fresh-A", tmp_path)]
    assert "m1-11" not in names and len(names) == 5
    with pytest.raises(Guard, match="7 version"):
        plan_runs(vcfg, "fresh", 8, "fresh-A", tmp_path)


def test_a_run_that_was_never_sent_does_not_use_up_a_version(mock, client, vcfg, tmp_path, monkeypatch):
    monkeypatch.setattr("screenrepro.runner.usage_snapshot", lambda _client: {"hasUsageRemaining": False})
    stopped = run(client, vcfg, "fresh", 2, "fresh-A", tmp_path)
    assert [r["status"] for r in stopped] == ["not_sent"]
    monkeypatch.undo()
    order = [name for name, _ in versions.all_versions(vcfg["arms"]["fresh"])]
    assert [r["version"] for r in run(client, vcfg, "fresh", 1, "fresh-A", tmp_path)] == order[:1]


def test_sending_a_batch_again_and_checking_for_replays(mock, client, vcfg, tmp_path):
    state, _ = mock
    state.replay = True                                   # behave as Elicit was seen to behave
    first = run(client, vcfg, "fresh", 3, "fresh-A", tmp_path)
    run(client, vcfg, "review", 2, "pilot", tmp_path)     # an ordinary arm: one request, twice
    again = run(client, vcfg, "fresh", 5, "fresh-A-again", tmp_path, resend="fresh-A")
    assert [r["version"] for r in again] == [r["version"] for r in first]
    assert all(r["resend_of"] == "fresh-A" for r in again) and state.replays_served == 4

    rows = check_replays(tmp_path / "raw", "fresh-A-again", id_column="Title")
    assert len(rows) == 3 and all(row["identical"] and row["first"]["label"] == "fresh-A" for row in rows)
    assert [row["first"]["run"] for row in rows] == [1, 2, 3]
    text = render_replays(rows, "fresh-A-again")
    assert "3 of 3 runs that repeated an earlier request returned the stored answer." in text
    assert "Mock paper" not in text
    # the first batch itself has nothing earlier to be compared with
    assert all(row["first"] is None for row in check_replays(tmp_path / "raw", "fresh-A", id_column="Title"))
    # the ordinary arm: its second run replays its first
    pilot = check_replays(tmp_path / "raw", "pilot", id_column="Title")
    assert [row["first"] is None for row in pilot] == [True, False] and pilot[1]["identical"]

    # the tables mark which runs were fresh
    runs = build_derived(tmp_path / "raw", vcfg, log=lambda *_: None)["runs"]
    fresh = {(r.label, r.arm, r.run): r.fresh for r in runs.itertuples()}
    assert [fresh[("fresh-A", "fresh", i)] for i in (1, 2, 3)] == [1, 1, 1]
    assert [fresh[("fresh-A-again", "fresh", i)] for i in (1, 2, 3)] == [0, 0, 0]
    assert [fresh[("pilot", "review", i)] for i in (1, 2)] == [1, 0]
    assert list(runs.loc[runs["label"] == "fresh-A", "version"]) == [r["version"] for r in first]
    assert runs["text_key"].str.len().eq(64).all()

    # sending them again a second time under the same label finds nothing left to send
    with pytest.raises(Guard, match="already been sent again"):
        plan_runs(vcfg, "fresh", 3, "fresh-A-again", tmp_path, resend="fresh-A")


def test_a_fresh_judgment_is_not_mistaken_for_a_replay(mock, client, vcfg, tmp_path):
    run(client, vcfg, "fresh", 2, "fresh-A", tmp_path)            # this stand-in does not replay
    run(client, vcfg, "fresh", 2, "fresh-A-again", tmp_path, resend="fresh-A")
    rows = check_replays(tmp_path / "raw", "fresh-A-again", id_column="Title")
    assert not any(row["identical"] for row in rows)
    assert "**not a replay**" in render_replays(rows, "fresh-A-again")


@pytest.mark.parametrize("kwargs, message", [
    (dict(arm="review", resend="fresh-A"), "one fixed request"),
    (dict(arm="fresh", label="fresh-A", resend="fresh-A"), "its own label"),
    (dict(arm="fresh", resend="nothing-here"), "no completed runs"),
    (dict(arm="nope"), "unknown arm"),
])
def test_resend_guards(vcfg, tmp_path, kwargs, message):
    kwargs = {"arm": "fresh", "label": "x", "resend": None, **kwargs}
    with pytest.raises(Guard, match=message):
        plan_runs(vcfg, kwargs["arm"], 1, kwargs["label"], tmp_path, kwargs["resend"])


# ---- the scripts -------------------------------------------------------------------------
def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dry_run_lists_the_versions_a_batch_would_send(capsys, tmp_path):
    script = load_script("01_run_batch")
    code = script.main(["--arm", "fresh_marks", "--runs", "10", "--label", "fresh-A", "--dry-run",
                        "--data", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0 and "would POST 10 request(s)" in out and "never been sent" in out and "Nothing was sent." in out
    pilot = load_config(ROOT / "protocol" / "pilot.yaml")
    order = [name for name, _ in versions.all_versions(pilot["arms"]["fresh_marks"])]
    assert [line.split()[2] for line in out.splitlines() if line.strip().startswith(tuple("123456789")) and "version" in line] == order[:10]
    # with nothing stored, even the original request counts as unsent; with the real data it is skipped
    assert not (tmp_path / "raw").exists()


def test_listing_the_versions(mock, client, vcfg, tmp_path, capsys):
    import yaml
    config = tmp_path / "study.yaml"
    config.write_text(yaml.safe_dump({"arms": {"fresh": vcfg["arms"]["fresh"], "plain": vcfg["arms"]["review"]}}))
    cfg = load_config(config)
    order = [name for name, _ in versions.all_versions(cfg["arms"]["fresh"])]
    run(client, cfg, "fresh", 2, "fresh-A", tmp_path / "data")
    script = load_script("07_list_versions")
    assert script.main(["--config", str(config), "--runs", "3", "--data", str(tmp_path / "data")]) == 0
    printed = capsys.readouterr().out
    assert ", ".join(order[2:5]) in printed and "plain" not in printed
    text = (tmp_path / "versions_study.md").read_text()
    assert "**Question.** Does it work?" in text and "1. **A.** One." in text
    rows = [line for line in text.splitlines() if line.startswith("| ") and "`m" in line]
    assert [row.split("|")[2].strip().strip("`") for row in rows] == order            # every version, in order
    assert "sent" in rows[0] and "`fresh-A/fresh` run 1" in rows[0] and "run 2" in rows[1]
    assert "next batch, run 1" in rows[2] and "next batch, run 3" in rows[4] and "next batch" not in rows[5]
    first = dict(versions.all_versions(cfg["arms"]["fresh"]))[order[0]]
    kept = ["yes" if first["researchQuestion"].endswith("?") else "no"] + \
           ["yes" if c["instructions"].endswith(".") else "no" for c in first["abstractScreening"]["criteria"]]
    assert [cell.strip() for cell in rows[0].split("|")[3:6]] == kept                # the marks are read off correctly
    assert "Sent so far: 2 of 8. Not yet sent: 6." in text


def test_check_replays_script(mock, client, vcfg, tmp_path, capsys):
    mock[0].replay = True
    run(client, vcfg, "fresh", 2, "fresh-A", tmp_path / "data")
    run(client, vcfg, "fresh", 2, "again", tmp_path / "data", resend="fresh-A")
    script = load_script("06_check_replays")
    common = ["--data", str(tmp_path / "data"), "--out", str(tmp_path / "reports"), "--id-column", "Title"]
    assert script.main(["--label", "again", *common]) == 0
    saved = (tmp_path / "reports" / "replays__again.md").read_text()
    assert "2 of 2 runs that repeated an earlier request returned the stored answer." in saved
    assert script.main(["--label", "missing", *common]) == 2
    assert "No completed runs" in capsys.readouterr().out
