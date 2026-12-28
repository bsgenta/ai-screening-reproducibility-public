"""Versions of one screening request, and which of them Elicit has already answered.

What the pilot found on 12 and 13 November 2026:

- Elicit stores its answer to a screening request and replays it when the
  same request arrives again, at least a day later.
- The stored answer is attached to the exact text of the question and of the
  criteria, at a given screening depth. The order of the criteria, a title
  and a line of protocol details make no difference.
- Changing one character of the question or of one criterion makes Elicit
  judge every paper afresh, on every criterion.

A fresh judgment therefore needs a request whose text Elicit has not seen.
This module makes such versions of a request, puts them in a fixed order,
and works out from the stored runs which of them have already been sent.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
from pathlib import Path

from .elicit import canonical_json

FINAL_MARKS = ".?!"
BALANCE = "question mark"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text_key(body):
    """A fingerprint of the part of a request that Elicit's stored answer is attached to.

    For a review it covers the question, the criteria in alphabetical order
    and the screening depth. Two requests with the same key got the same
    stored answer in every case the pilot tested. The search is not part of
    the key: whether stored judgments carry over to a request with the same
    text and a different search has not been tested.

    For a search it is the whole request, because an identical search was
    answered with identical bytes.
    """
    if "researchQuestion" not in body:
        return _sha256(canonical_json(body))
    screening = body.get("abstractScreening") or {}
    criteria = sorted(canonical_json(c).decode("utf-8") for c in screening.get("criteria") or [])
    return _sha256(canonical_json({"question": body.get("researchQuestion"), "criteria": criteria,
                                   "depth": screening.get("depth")}))


# --------------------------------------------------------------------------
# making versions
# --------------------------------------------------------------------------
def final_mark_versions(body):
    """Every version of a review request that keeps all of its words.

    A version keeps or drops the final punctuation mark of the question and
    of each criterion's instructions. With one question and five criteria
    that is 2 x 2 x 2 x 2 x 2 x 2 = 64 versions, the request as written among
    them.

    Each version is named by its marks: `m1-11110` keeps the question's mark
    (the first digit) and drops the mark of the fifth criterion, counting the
    criteria in the order they are written in the config.
    """
    question = body.get("researchQuestion") or ""
    criteria = (body.get("abstractScreening") or {}).get("criteria") or []
    if not criteria:
        raise ValueError("versions need typed criteria under abstractScreening")
    texts = [question] + [c.get("instructions") or "" for c in criteria]
    labels = ["the question"] + [f"criterion '{c.get('name')}'" for c in criteria]
    bad = [lab for lab, t in zip(labels, texts) if not t or t != t.rstrip() or t[-1] not in FINAL_MARKS]
    if bad:
        raise ValueError("to vary final marks, each text must end with one of . ? ! and no space after it; "
                         "these do not: " + ", ".join(bad))
    out = []
    for bits in itertools.product("10", repeat=len(texts)):
        new = copy.deepcopy(body)
        new["researchQuestion"] = question if bits[0] == "1" else question[:-1]
        for criterion, bit, text in zip(new["abstractScreening"]["criteria"], bits[1:], texts[1:]):
            criterion["instructions"] = text if bit == "1" else text[:-1]
        out.append(("m" + bits[0] + "-" + "".join(bits[1:]), new))
    return out


def listed_versions(body, items):
    """Versions written out by hand in the config, for example rewordings.

    Each item has an `id` and its own `criteria`; it may also give its own
    `researchQuestion`. Everything else is taken from the arm's request.
    """
    if not isinstance(items, list) or not items:
        raise ValueError("versions.list must be a list with at least one version")
    out = []
    for i, item in enumerate(items):
        if not isinstance(item, dict) or not item.get("id") or not item.get("criteria"):
            raise ValueError(f"versions.list[{i}] needs an id and its criteria")
        extra = sorted(set(item) - {"id", "researchQuestion", "criteria"})
        if extra:
            raise ValueError(f"versions.list[{i}] has unknown field(s) {extra}")
        new = copy.deepcopy(body)
        if "researchQuestion" in item:
            new["researchQuestion"] = item["researchQuestion"]
        new.setdefault("abstractScreening", {})["criteria"] = copy.deepcopy(item["criteria"])
        out.append((str(item["id"]), new))
    return out


def all_versions(arm):
    """Every version of an arm's request, as (name, request), in the arm's fixed order.

    The order is decided by the seed in the config and by nothing else: the
    versions are sorted by the SHA-256 of "<seed>:<name>". Anyone can
    recompute it, and it does not depend on the computer or on the version of
    Python.
    """
    spec, body = arm.get("versions"), arm.get("body") or {}
    if not isinstance(spec, dict):
        raise ValueError("versions must be a mapping")
    extra = sorted(set(spec) - {"vary", "list", "seed", "balance"})
    if extra:
        raise ValueError(f"versions has unknown field(s) {extra}")
    if ("vary" in spec) == ("list" in spec):
        raise ValueError("versions needs exactly one of `vary: final marks` or `list:`")
    if not isinstance(spec.get("seed"), int) or isinstance(spec.get("seed"), bool):
        raise ValueError("versions needs a seed: a whole number that fixes the order of the versions")
    if "balance" in spec and (spec["balance"] != BALANCE or "vary" not in spec):
        raise ValueError("versions.balance must be `question mark`, and it needs `vary: final marks`")
    if "vary" in spec:
        if spec["vary"] != "final marks":
            raise ValueError("versions.vary must be `final marks`")
        made = final_mark_versions(body)
    else:
        made = listed_versions(body, spec["list"])
    names = [name for name, _ in made]
    if len(set(names)) != len(names):
        raise ValueError("two versions have the same id")
    if len({text_key(b) for _, b in made}) != len(made):
        raise ValueError("two versions have the same question and criteria, so Elicit would replay one for the other")
    return sorted(made, key=lambda v: _sha256(f"{spec['seed']}:{v[0]}".encode("utf-8")))


def question_mark_group(name):
    """`m1` if a final-marks version keeps the question's mark, `m0` if it drops it, else None.

    In the pilot the versions of question 1 that dropped the question mark
    included more papers than those that kept it (see protocol/DEVIATIONS.md,
    15 November 2026). A batch can therefore be balanced on this mark, and the
    analysis exchanges runs between periods only within these two groups.
    """
    name = str(name)
    if len(name) > 3 and name[0] == "m" and name[1] in "01" and name[2] == "-" and set(name[3:]) <= set("01"):
        return name[:2]
    return None


def pick_balanced(unsent, n_runs, already):
    """Choose n_runs of the unsent versions so that a batch keeps and drops the question mark
    equally often.

    `unsent` is in the arm's fixed order. `already` holds the names of the
    versions completed so far under the batch's label. Each choice goes to the
    group that is behind, and within a group to the next version in the fixed
    order. When the groups are level, the next version in the fixed order is
    taken, whichever group it is in. So a new batch of ten is the next five
    that keep the mark and the next five that drop it, and a run made to
    replace a failed one comes from the failed run's group.

    Returns the chosen versions in the fixed order.
    """
    tally = {"m1": 0, "m0": 0}
    for name in already:
        group = question_mark_group(name)
        if group:
            tally[group] += 1
    left, chosen = list(unsent), []
    for _ in range(n_runs):
        behind = [g for g in tally if tally[g] == min(tally.values())]
        pick = next((v for v in left if question_mark_group(v[0]) in behind), None)
        if pick is None:
            kind = "keeps" if behind == ["m1"] else "drops"
            raise ValueError(f"no version is left that {kind} the question mark and has never been sent")
        left.remove(pick)
        chosen.append(pick)
        tally[question_mark_group(pick[0])] += 1
    position = {name: i for i, (name, _) in enumerate(unsent)}
    return sorted(chosen, key=lambda v: position[v[0]])


# --------------------------------------------------------------------------
# what has been sent
# --------------------------------------------------------------------------
def stored_runs(raw_root):
    """Every stored run, oldest first: dicts with label, arm, run, dir, meta and the request sent.

    A run that was stopped before anything was sent is left out. A run with
    no record of how it ended is kept, since its request may have reached
    Elicit.

    Runs are ordered by their start time, which is recorded to the second.
    Two runs that started in the same second are ordered by the time their
    request file was written.
    """
    raw_root = Path(raw_root)
    out = []
    if not raw_root.exists():
        return out
    for request_path in raw_root.glob("*/*/run-*/request.json"):
        run_dir = request_path.parent
        meta_path = run_dir / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        if meta.get("status") == "not_sent":
            continue
        out.append({"label": run_dir.parent.parent.name, "arm": run_dir.parent.name,
                    "run": int(run_dir.name.split("-")[1]), "dir": run_dir, "meta": meta,
                    "written_ns": request_path.stat().st_mtime_ns,
                    "body": json.loads(request_path.read_text(encoding="utf-8"))})
    out.sort(key=lambda r: (r["meta"].get("started_utc") or "", r["written_ns"], r["label"], r["arm"], r["run"]))
    return out


def sent_text_keys(raw_root):
    """The text keys of every request sent so far, under any label and any arm."""
    return {text_key(r["body"]) for r in stored_runs(raw_root)}


def completed_versions(raw_root, label, arm_name):
    """The requests of the completed runs of one arm under one label, as (name, request), in run order."""
    runs = [r for r in stored_runs(raw_root) if r["label"] == label and r["arm"] == arm_name
            and r["meta"].get("status") == "completed"]
    return [(r["meta"].get("version"), r["body"]) for r in sorted(runs, key=lambda r: r["run"])]
