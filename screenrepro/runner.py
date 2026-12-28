"""Run a batch of requests and store exactly what came back.

An ordinary arm sends one fixed request several times. An arm with a
`versions` block sends a different version of its request on each run, so
that Elicit judges each one afresh (see versions.py).

Layout written by this module:

  data/raw/<label>/<arm>/run-001/
      request.json          the exact bytes sent (canonical JSON)
      response.json         search arms: the raw reply
      session_create.json   review arms: the reply that started the review
      session_final.json    review arms: the last session state
      exports/*.csv         review arms: search and screening exports
      meta.json             timestamps, hashes, usage before and after, environment
  data/manifest.jsonl       one line per attempted run, with hashes

Raw outputs can contain abstracts, so data/raw/ is ignored by git. The
manifest holds only hashes, timestamps and session ids. Committing it after
each batch fixes what was collected without publishing the content.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import yaml

from . import versions
from .elicit import DONE_STATUSES, ElicitError, ElicitNetworkError, canonical_json

DEFAULT_LIMITS = {
    "max_runs_per_invocation": 12,
    "stop_if_extra_usage_spent_usd_above": None,
}
DEFAULT_TIMING = {
    "min_request_interval_s": 1.5,
    "pause_between_runs_s": 20,
    "poll_interval_s": 45,
    "max_wait_min": 90,
    "export_settle_s": 60,
    "export_attempts": 8,
    "max_failed_polls_in_a_row": 10,
}

# Request fields in the API reference as read on 2026-11-11. A field outside
# these lists is refused before anything is sent, so a typo cannot silently
# change what an arm does.
SEARCH_FIELDS = {"query", "corpus", "searchMode", "maxResults", "filters"}
FILTER_FIELDS = {"includeKeywords", "excludeKeywords", "hasPdf", "pubmedOnly", "minYear", "maxYear",
                 "minEpochS", "maxEpochS", "maxQuartile", "typeTags", "retracted"}
REVIEW_FIELDS = {"researchQuestion", "searches", "abstractScreening", "fulltextScreening",
                 "extraction", "generateReport", "protocolDetails", "title", "isPublic"}
REVIEW_SEARCH_FIELDS = {"query", "corpus", "maxResults", "searchMode"}
SCREENING_FIELDS = {"criteria", "generate", "depth", "reuseAbstractCriteria"}


class Guard(RuntimeError):
    """A safety limit or a config check failed. Nothing was sent to Elicit."""


def utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------
# config
# --------------------------------------------------------------------------
def _unknown(found, allowed, where):
    extra = sorted(set(found) - allowed)
    if extra:
        raise Guard(f"{where}: field(s) {extra} are not in the API reference this code was written "
                    f"against. Fix the spelling, or add the field to the lists in runner.py if "
                    f"Elicit has introduced it.")


def check_arm(name, arm):
    if arm.get("kind") not in ("search", "review"):
        raise Guard(f"arm '{name}': kind must be 'search' or 'review'")
    body = arm.get("body")
    if not isinstance(body, dict):
        raise Guard(f"arm '{name}': body must be a mapping (the request sent to Elicit)")
    if arm["kind"] == "search":
        _unknown(body, SEARCH_FIELDS, f"arm '{name}'")
        if not body.get("query"):
            raise Guard(f"arm '{name}': a search needs a query")
        if "filters" in body:
            _unknown(body["filters"], FILTER_FIELDS, f"arm '{name}' filters")
            if body.get("searchMode") == "keyword":
                raise Guard(f"arm '{name}': Elicit does not accept filters with keyword search; "
                            "put the limits in the query itself")
    else:
        _unknown(body, REVIEW_FIELDS, f"arm '{name}'")
        if not body.get("researchQuestion"):
            raise Guard(f"arm '{name}': a review needs a researchQuestion")
        for i, search in enumerate(body.get("searches") or []):
            _unknown(search, REVIEW_SEARCH_FIELDS, f"arm '{name}' searches[{i}]")
            if not search.get("query"):
                raise Guard(f"arm '{name}' searches[{i}]: a search needs a query")
        for stage in ("abstractScreening", "fulltextScreening"):
            if stage in body:
                _unknown(body[stage], SCREENING_FIELDS, f"arm '{name}' {stage}")
        if "fulltextScreening" in body and "abstractScreening" not in body:
            raise Guard(f"arm '{name}': full-text screening requires abstract screening")
        if body.get("generateReport") and "extraction" not in body:
            raise Guard(f"arm '{name}': a report requires extraction")
        if (body.get("abstractScreening") or {}).get("generate"):
            raise Guard(f"arm '{name}': generate=true lets Elicit write the criteria, which would "
                        "differ between runs. Type the criteria into the config instead.")
    if "versions" in arm:
        if arm["kind"] != "review":
            raise Guard(f"arm '{name}': only review arms can have versions")
        try:
            versions.all_versions(arm)
        except ValueError as err:
            raise Guard(f"arm '{name}': {err}")


def load_config(path):
    path = Path(path)
    text = path.read_bytes()
    cfg = yaml.safe_load(text)
    if not isinstance(cfg, dict) or not isinstance(cfg.get("arms"), dict):
        raise Guard(f"{path} must contain an 'arms' section")
    for name, arm in cfg["arms"].items():
        check_arm(name, arm)
    cfg["_sha256"] = sha256(text)
    cfg["_path"] = str(path)
    return cfg


def load_configs(paths):
    """The arms of several config files together, for reading stored runs.

    Each arm's settings say how to read its result files. An arm name may
    appear in two files only if it means the same thing in both.
    """
    arms, sources = {}, {}
    for path in paths:
        cfg = load_config(path)
        for name, arm in cfg["arms"].items():
            if name in arms and arms[name] != arm:
                raise Guard(f"arm '{name}' is defined differently in {sources[name]} and in {path}")
            arms[name], sources[name] = arm, str(path)
    return {"arms": arms, "_paths": [str(p) for p in paths]}


def timing_of(cfg):
    return {**DEFAULT_TIMING, **(cfg.get("timing") or {})}


# --------------------------------------------------------------------------
# bookkeeping
# --------------------------------------------------------------------------
def environment():
    def version(mod):
        try:
            return __import__(mod).__version__
        except Exception:
            return None

    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                timeout=10).stdout.strip() or None
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True,
                                    timeout=10).stdout.strip())
    except Exception:
        commit, dirty = None, None
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "requests": version("requests"),
        "numpy": version("numpy"),
        "pandas": version("pandas"),
        "git_commit": commit,
        "git_uncommitted_changes": dirty,
    }


def usage_snapshot(client):
    try:
        return client.usage().json()
    except ElicitError as err:
        return {"error": f"HTTP {err.status}"}
    except Exception as err:  # trouble reading usage must not hide the run's own result
        return {"error": type(err).__name__}


def usage_blocks(usage, limits):
    """Return a reason to stop spending, or None."""
    if "error" in usage:
        return None
    if usage.get("hasUsageRemaining") is False:
        return "Elicit reports no usage remaining"
    cap = limits.get("stop_if_extra_usage_spent_usd_above")
    spent = (usage.get("extraUsage") or {}).get("spentUsdCents")
    if cap is not None and spent is not None and spent / 100 > cap:
        return f"extra-usage spend ${spent / 100:.2f} is above the ceiling ${cap}"
    return None


def _next_index(arm_dir):
    existing = [int(p.name.split("-")[1]) for p in arm_dir.glob("run-*") if p.is_dir()]
    return max(existing, default=0) + 1


def _keep_headers(headers):
    drop = {"set-cookie", "authorization", "cookie"}
    return {k: v for k, v in headers.items() if k.lower() not in drop}


def _export_url(data, stage):
    entry = (data or {}).get(stage) or {}
    return entry.get("csv") if isinstance(entry, dict) else None


# --------------------------------------------------------------------------
# one run
# --------------------------------------------------------------------------
def _do_search(client, body, run_dir, progress):
    reply = client.search_papers(body)
    (run_dir / "response.json").write_bytes(reply.raw)
    progress["files"]["response.json"] = sha256(reply.raw)
    progress["headers"] = _keep_headers(reply.headers)
    payload = reply.json()
    progress["n_papers"] = len(payload.get("papers", []))
    progress["warnings"] = payload.get("warnings")
    progress["status"] = "completed"


def _poll(client, self_url, timing, sleep):
    """One poll that rides out short network trouble. Polls are reads, so
    repeating them is safe."""
    failures = 0
    while True:
        try:
            return client.get_review(self_url)
        except (ElicitNetworkError, ElicitError) as err:
            permanent = isinstance(err, ElicitError) and err.status < 500
            failures += 1
            if permanent or failures >= timing["max_failed_polls_in_a_row"]:
                raise
            sleep(timing["poll_interval_s"])


def _do_review(client, body, run_dir, timing, sleep, clock, progress, log=lambda *_: None):
    created = client.start_review(body)
    (run_dir / "session_create.json").write_bytes(created.raw)
    progress["files"]["session_create.json"] = sha256(created.raw)
    info = created.json()
    progress.update(session_id=info.get("sessionId"), session_url=info.get("url"),
                    settings=info.get("settings"), status="started")
    self_url = (info.get("links") or {}).get("self") or f"sessions/systematic-reviews/{info['sessionId']}"
    log(f"  review started at Elicit: {info.get('url')}")
    log("  waiting for it to finish; a line appears each time it moves to a new stage")

    deadline = clock() + timing["max_wait_min"] * 60
    seen = None
    while True:
        reply = _poll(client, self_url, timing, sleep)
        state = reply.json()
        status = state.get("status")
        now = (status, state.get("executionStage"))
        if now != seen:
            log(f"  [{utc_now()}] status: {now[0]}, stage: {now[1]}")
            seen = now
        if status in DONE_STATUSES:
            break
        if clock() > deadline:
            status = "timeout"
            break
        sleep(timing["poll_interval_s"])

    wanted = ["search"]
    wanted += ["screen"] if "abstractScreening" in body else []
    wanted += ["fulltext"] if "fulltextScreening" in body else []
    wanted += ["extract"] if "extraction" in body else []
    missing = []

    if status == "completed":
        # Exports are produced after completion and the first listing can be stale.
        log("  finished at Elicit; fetching the result files")
        sleep(timing["export_settle_s"])
        for attempt in range(timing["export_attempts"]):
            reply = _poll(client, self_url, timing, sleep)
            state = reply.json()
            data = state.get("data") or {}
            if state.get("exportsStatus") == "ready" and all(_export_url(data, s) for s in wanted):
                break
            if attempt < timing["export_attempts"] - 1:
                sleep(timing["poll_interval_s"])
        (run_dir / "exports").mkdir(exist_ok=True)
        for stage in wanted:
            url = _export_url(state.get("data") or {}, stage)
            if not url:
                missing.append(stage)
                continue
            content = client.download(url)
            (run_dir / "exports" / f"{stage}.csv").write_bytes(content)
            progress["files"][f"exports/{stage}.csv"] = sha256(content)

    (run_dir / "session_final.json").write_bytes(reply.raw)
    progress["files"]["session_final.json"] = sha256(reply.raw)
    progress["headers"] = _keep_headers(reply.headers)
    progress["execution_stage"] = state.get("executionStage")
    progress["exports_missing"] = missing
    progress["status"] = "exports_missing" if (status == "completed" and missing) else status


# --------------------------------------------------------------------------
# a batch
# --------------------------------------------------------------------------
def plan_runs(cfg, arm_name, n_runs, label, out_root="data", resend=None):
    """The requests a batch will send, in order, as (version name or None, request).

    An ordinary arm sends its one request n_runs times.

    An arm with versions sends the next n_runs versions, in the arm's fixed
    order, whose question and criteria have never been sent under any label
    or arm. Each is a request Elicit has not answered before. If the arm asks
    for `balance: question mark`, the batch takes as many versions that keep
    the question mark as versions that drop it (see versions.pick_balanced).

    With resend=<label>, an arm with versions sends again the versions that
    were completed under that label, in the same order, leaving out any
    already sent again under the new label. Those are requests Elicit has
    answered before.
    """
    if arm_name not in cfg["arms"]:
        raise Guard(f"unknown arm '{arm_name}'. Arms in the config: {', '.join(cfg['arms'])}")
    arm = cfg["arms"][arm_name]
    raw = Path(out_root) / "raw"
    if "versions" not in arm:
        if resend:
            raise Guard(f"arm '{arm_name}' sends one fixed request every time, so there is nothing to "
                        "choose: run it again under a new label without --resend")
        return [(None, arm["body"])] * n_runs
    if resend:
        if resend == label:
            raise Guard("give the batch that sends the versions again its own label, different from "
                        f"'{resend}'")
        first = versions.completed_versions(raw, resend, arm_name)
        if not first:
            raise Guard(f"no completed runs of '{arm_name}' were found under the label '{resend}'")
        done = {versions.text_key(r["body"]) for r in versions.stored_runs(raw)
                if r["label"] == label and r["arm"] == arm_name}
        todo = [(name, body) for name, body in first if versions.text_key(body) not in done]
        if not todo:
            raise Guard(f"every version of '{arm_name}' from '{resend}' has already been sent again "
                        f"under '{label}'")
        return todo[:n_runs]
    seen = versions.sent_text_keys(raw)
    unsent = [(name, body) for name, body in versions.all_versions(arm) if versions.text_key(body) not in seen]
    if len(unsent) < n_runs:
        raise Guard(f"arm '{arm_name}' has {len(unsent)} version(s) that have never been sent; "
                    f"{n_runs} were asked for")
    if arm["versions"].get("balance"):
        already = [name for name, _ in versions.completed_versions(raw, label, arm_name)]
        try:
            return versions.pick_balanced(unsent, n_runs, already)
        except ValueError as err:
            raise Guard(f"arm '{arm_name}': {err}")
    return unsent[:n_runs]


def run_batch(client, cfg, arm_name, n_runs, label, out_root="data", confirm_spend=False,
              sleep=time.sleep, clock=time.monotonic, log=print, resend=None):
    """Send the arm's request n_runs times, or n_runs versions of it. Returns the per-run records."""
    if arm_name not in cfg["arms"]:
        raise Guard(f"unknown arm '{arm_name}'. Arms in the config: {', '.join(cfg['arms'])}")
    arm = cfg["arms"][arm_name]
    limits = {**DEFAULT_LIMITS, **(cfg.get("limits") or {})}
    timing = timing_of(cfg)

    if n_runs < 1 or n_runs > limits["max_runs_per_invocation"]:
        raise Guard(f"{n_runs} runs requested; the config allows 1 to "
                    f"{limits['max_runs_per_invocation']} per invocation")
    if arm["kind"] == "review" and not confirm_spend:
        raise Guard("review arms draw on your Elicit usage. Re-run with --confirm-spend "
                    "once you have checked the request (use --dry-run to see it).")

    out_root = Path(out_root)
    plan = plan_runs(cfg, arm_name, n_runs, label, out_root, resend)
    arm_dir = out_root / "raw" / label / arm_name
    arm_dir.mkdir(parents=True, exist_ok=True)
    manifest = out_root / "manifest.jsonl"
    env = environment()
    records = []

    for i, (version, body) in enumerate(plan):
        request_bytes = canonical_json(body)
        index = _next_index(arm_dir)
        run_dir = arm_dir / f"run-{index:03d}"
        run_dir.mkdir()
        (run_dir / "request.json").write_bytes(request_bytes)

        meta = {
            "label": label, "arm": arm_name, "kind": arm["kind"], "run": index, "version": version,
            "request_sha256": sha256(request_bytes), "config_sha256": cfg["_sha256"],
            "started_utc": utc_now(), "environment": env, "phase": cfg.get("phase"),
        }
        if resend:
            meta["resend_of"] = resend
        meta["usage_before"] = usage_snapshot(client)
        progress = {"files": {}, "status": "not_sent"}
        stop_reason = usage_blocks(meta["usage_before"], limits) if arm["kind"] == "review" else None

        if stop_reason:
            progress["stop_reason"] = stop_reason
        else:
            t0 = clock()
            try:
                if arm["kind"] == "search":
                    _do_search(client, body, run_dir, progress)
                else:
                    _do_review(client, body, run_dir, timing, sleep, clock, progress, log)
            except ElicitError as err:
                (run_dir / "error.txt").write_text(err.body, encoding="utf-8")
                progress["status"] = f"http_{err.status}"
                stop_reason = f"Elicit returned HTTP {err.status}"
            except ElicitNetworkError as err:
                progress["status"] = "network_error"
                progress["error"] = str(err)
                stop_reason = "no answer from Elicit"
                if err.method == "POST":
                    stop_reason += ("; the request may still have been received, so check "
                                    "elicit.com for a new review before running again")
            except Exception as err:  # keep the log complete even when this code is at fault
                progress["status"] = "runner_error"
                progress["error"] = repr(err)
                stop_reason = f"unexpected error: {err!r}"
            meta["duration_s"] = round(clock() - t0, 1)
            meta["usage_after"] = usage_snapshot(client)
            if progress["status"] != "completed":
                stop_reason = stop_reason or f"run ended with status '{progress['status']}'"

        meta.update(progress)
        meta["finished_utc"] = utc_now()
        (run_dir / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
        line = {k: meta.get(k) for k in ("label", "arm", "kind", "run", "version", "status", "started_utc",
                                         "finished_utc", "request_sha256", "config_sha256",
                                         "files", "session_id")}
        with manifest.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, sort_keys=True) + "\n")
        records.append(meta)
        count = f" ({meta['n_papers']} papers returned)" if meta.get("n_papers") is not None else ""
        named = f" (version {version})" if version else ""
        took = f", {meta['duration_s']:.0f} seconds" if meta.get("duration_s") is not None else ""
        log(f"[{meta['finished_utc']}] {label}/{arm_name} run {index:03d}{named}: {meta['status']}{count}{took}")

        if stop_reason:
            log(f"Stopping the batch: {stop_reason}.")
            break
        if i < len(plan) - 1:
            sleep(timing["pause_between_runs_s"])
    return records
