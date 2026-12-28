"""Summaries of one batch and comparisons of two, as numbers and as Markdown."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from . import measures as m
from .power import power_table


def _matrix(sets):
    X, _, keys = m.align(sets, [])
    return X, keys


def describe(batch):
    """Run-to-run behaviour inside one batch."""
    sets = batch.sets()
    n = len(sets)
    out = {"label": batch.label, "arm": batch.arm, "runs_completed": n,
           "runs_attempted": int(len(batch.info))}
    if n == 0:
        return out
    X, keys = _matrix(sets)
    sizes = [len(s) for s in sets]
    counts = X.sum(axis=0)
    out.update({
        "size_min": int(min(sizes)), "size_median": float(np.median(sizes)), "size_max": int(max(sizes)),
        "papers_ever_included": int(len(keys)),
        "papers_in_every_run": int((counts == n).sum()),
        "within_jaccard": m.within_batch_jaccard(X),
        "pairwise_overlap": m.pairwise_overlap(X),
        "all_runs_identical": bool(len(keys) == int((counts == n).sum())),
        "frequency_profile": m.frequency_profile(X),
    })
    done = batch.info[batch.info["status"] == "completed"]
    if len(done):
        out["duration_s_median"] = float(np.nanmedian(done["duration_s"].astype(float)))
        delta = done["usage_pct_after"].astype(float) - done["usage_pct_before"].astype(float)
        out["usage_pct_per_run"] = float(np.nanmean(delta)) if delta.notna().any() else None
    return out


def question_mark_groups(batch):
    """For each completed run of a batch, whether its version kept the question mark (`m1`)
    or dropped it (`m0`). None unless every completed run sent a final-marks version."""
    from .versions import question_mark_group

    if "version" not in batch.info.columns:
        return None
    by_run = {int(run): version for run, version in zip(batch.info["run"], batch.info["version"])}
    groups = [question_mark_group(by_run.get(run)) for run in batch.runs]
    return groups if groups and all(groups) else None


def compare(batch_a, batch_b, n_perm=99999, seed=20261111):
    """REP between two batches, its parts, and the permutation test.

    When every run of both batches sent a final-marks version, the test
    exchanges runs between the batches only within the two question-mark
    groups (see measures.permutation_test).
    """
    XA, XB, keys = m.align(batch_a.sets(), batch_b.sets())
    if XA.shape[0] == 0 or XB.shape[0] == 0:
        raise ValueError("both batches need at least one completed run")
    out = m.rep_parts(XA, XB)
    groups_a, groups_b = question_mark_groups(batch_a), question_mark_groups(batch_b)
    if groups_a is None or groups_b is None:
        groups_a = groups_b = None
    out.update({k: v for k, v in m.permutation_test(XA, XB, n_perm=n_perm, seed=seed, groups_a=groups_a,
                                                    groups_b=groups_b).items() if k != "REP"})
    if groups_a is not None:
        out["question_mark_kept_A"], out["question_mark_kept_B"] = groups_a.count("m1"), groups_b.count("m1")
    out.update({
        "n_A": int(XA.shape[0]), "n_B": int(XB.shape[0]),
        "cross_jaccard": m.cross_batch_jaccard(XA, XB),
        "within_jaccard_A": m.within_batch_jaccard(XA),
        "within_jaccard_B": m.within_batch_jaccard(XB),
        "pooled_frequencies": np.vstack([XA, XB]).mean(axis=0),
    })
    return out


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------
def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _f(x, digits=3):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    return f"{x:.{digits}f}"


def _profile_line(profile):
    return ", ".join(f"{k} run{'s' if k > 1 else ''}: {v}" for k, v in profile.items() if v)


def render(arm, descriptions, comparison=None, candidate_notes=None, power_rows=None,
           power_note=None, alpha=0.05):
    """Markdown for one arm. `descriptions` is a list of describe() results."""
    out = [f"## Arm `{arm}`", ""]
    rows = []
    for d in descriptions:
        if d["runs_completed"] == 0:
            rows.append([d["label"], f"0 of {d['runs_attempted']}", "", "", "", "", "", ""])
            continue
        rows.append([
            d["label"], f"{d['runs_completed']} of {d['runs_attempted']}",
            f"{d['size_min']} / {_f(d['size_median'], 0)} / {d['size_max']}",
            d["papers_ever_included"], d["papers_in_every_run"], _f(d["within_jaccard"]),
            _f(d.get("duration_s_median"), 0), _f(d.get("usage_pct_per_run"), 2),
        ])
    out.append(md_table(
        ["Batch", "Runs completed", "Included per run (min / median / max)", "Papers ever included",
         "Papers in every run", "Mean pairwise Jaccard within batch", "Median seconds per run",
         "Usage per run (% of monthly pool)"], rows))
    out.append("")
    for d in descriptions:
        if d["runs_completed"]:
            out.append(f"- `{d['label']}`: papers by number of runs that included them: "
                       f"{_profile_line(d['frequency_profile'])}."
                       + (" Every run returned the same set." if d["all_runs_identical"] else ""))
    for note in candidate_notes or []:
        out.append(f"- {note}")
    out.append("")

    if comparison:
        c = comparison
        out += [f"### Between batches ({c['n_A']} runs vs {c['n_B']} runs)", ""]
        out.append(md_table(["Quantity", "Value"], [
            ["REP (weighted Jaccard of inclusion frequencies)", _f(c["REP"])],
            ["REP expected with no change (mean of the permutation distribution)", _f(c["null_mean"])],
            ["5% point of the permutation distribution", _f(c["null_q05"])],
            [f"Permutation p-value ({c['method'].replace('_', ' ')}, {c['n_splits']} relabellings"
             + (" within the question-mark groups" if c.get("within_groups") else "") + ")", _f(c["p_value"], 4)],
            ["1 − REP due to papers dropped / gained", f"{_f(c['dropped'])} / {_f(c['gained'])}"],
            ["1 − REP as swap / volume", f"{_f(c['swap'])} / {_f(c['volume'])}"],
            ["Mean inclusions per run, A / B", f"{_f(c['yield_A'], 1)} / {_f(c['yield_B'], 1)}"],
            ["Mean pairwise Jaccard across batches", _f(c["cross_jaccard"])],
        ]))
        out.append("")
        if c["REP"] == 1.0:
            out.append("The two batches have identical inclusion frequencies.")
        elif c["p_value"] <= alpha:
            out.append(f"The batches differ by more than run-to-run variation explains (p ≤ {alpha}). "
                       "If nothing is supposed to have changed between them, either the tool did "
                       "change, or runs made close together resemble each other more than runs made "
                       "further apart. In the second case each period's runs must be spread out in time.")
        else:
            out.append("The difference between the batches is within what run-to-run variation "
                       "produces. REP sits below 1 mainly because each batch has few runs; compare "
                       "it with the no-change value above, not with 1.")
        out.append("")

    if power_note:
        out += ["### How many runs per period", "", power_note, ""]
    if power_rows:
        out += ["### How many runs per period", "",
                "Simulated from the inclusion frequencies seen in these batches. “Share flagged” is how "
                f"often the permutation test gives p ≤ {alpha}. For the no-drift rows it should stay "
                "near or below that level; for the drift rows, higher is better.", ""]
        out.append(md_table(
            ["Scenario", "Runs per period", "True REP", "Mean observed REP", "Share flagged"],
            [[r["scenario"], r["n_per_period"], _f(r["true_REP"]), _f(r["mean_observed_REP"]),
              _f(r["share_flagged"], 2)] for r in power_rows]))
        out += ["", "A short pilot cannot see papers that are included very rarely, so these figures "
                    "are somewhat optimistic.", ""]
    return "\n".join(out)


def arm_report(derived_dir, arm, label_a, label_b=None, with_power=True, ns=(5, 10, 20, 30),
               sims=200, n_perm_power=199, seed=20261111):
    """Everything for one arm: returns (markdown, numbers)."""
    from .parse import load_batch

    labels = [label_a] + ([label_b] if label_b else [])
    batches = [load_batch(derived_dir, lab, arm) for lab in labels]
    descriptions = [describe(b) for b in batches]
    numbers = {"arm": arm, "batches": descriptions}

    candidate_notes = []
    for lab in labels:
        cand = load_batch(derived_dir, lab, arm, table="candidates")
        if len(cand.table):
            d = describe(cand)
            same = "the same set in every run" if d["all_runs_identical"] else \
                f"sets that differ between runs (mean pairwise Jaccard {_f(d['within_jaccard'])})"
            size = str(d["size_min"]) if d["size_min"] == d["size_max"] else \
                f"{d['size_min']} to {d['size_max']}"
            candidate_notes.append(f"`{lab}`: the search stage gathered {same}; {size} candidates per run.")
            numbers.setdefault("candidates", []).append(d)

    comparison, power_rows, power_note = None, None, None
    if label_b and all(d["runs_completed"] for d in descriptions):
        comparison = compare(batches[0], batches[1], seed=seed)
        pooled = comparison.pop("pooled_frequencies")
        numbers["comparison"] = comparison
        if with_power and comparison["REP"] == 1.0 and all(d["all_runs_identical"] for d in descriptions):
            power_note = ("Every run in both batches returned the same set, so there is no run-to-run "
                          "variation to simulate from. For an output this stable, any difference in a "
                          "later period is a change in the tool, and a few runs per period are enough "
                          "to show it.")
        elif with_power and len(pooled):
            power_rows = power_table(pooled, ns=ns, sims=sims, n_perm=n_perm_power, seed=seed)
            numbers["power"] = power_rows
    return render(arm, descriptions, comparison, candidate_notes, power_rows, power_note), numbers


def build_report(derived_dir, label_a, label_b=None, arms=None, with_power=True, ns=(5, 10, 20, 30),
                 sims=200, heading="Pilot report", note=None):
    """Markdown and numbers for every arm that has runs under the given labels."""
    runs = pd.read_csv(Path(derived_dir) / "runs.csv")
    labels = [label_a] + ([label_b] if label_b else [])
    present = sorted(runs.loc[runs["label"].isin(labels), "arm"].unique())
    arms = arms or present
    title = f"{heading}: {label_a}" + (f" vs {label_b}" if label_b else "")
    note = note or ("Pilot data are exploratory and are not part of the confirmatory analysis.")
    parts = [f"# {title}", "",
             f"Generated {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from the "
             f"run-level tables. {note}", ""]
    numbers = []
    for arm in arms:
        if arm not in present:
            parts += [f"## Arm `{arm}`", "", "No runs found for this arm.", ""]
            continue
        text, nums = arm_report(derived_dir, arm, label_a, label_b, with_power=with_power, ns=ns, sims=sims)
        parts.append(text)
        numbers.append(nums)
    return "\n".join(parts), numbers


def compare_arms(derived_dir, a, b, seed=20261111):
    """Compare what two requests included. `a` and `b` are (label, arm) pairs,
    which may be different requests. Returns the numbers and the papers whose
    inclusion frequency differs, most different first."""
    from .parse import load_batch

    batch_a, batch_b = load_batch(derived_dir, *a), load_batch(derived_dir, *b)
    out = compare(batch_a, batch_b, seed=seed)
    out.pop("pooled_frequencies")
    XA, XB, keys = m.align(batch_a.sets(), batch_b.sets())
    fa, fb = XA.mean(axis=0), XB.mean(axis=0)
    out["in_every_run_of_both"] = int(((fa == 1) & (fb == 1)).sum())
    out["only_in_A"] = [k for i, k in enumerate(keys) if fa[i] > 0 and fb[i] == 0]
    out["only_in_B"] = [k for i, k in enumerate(keys) if fb[i] > 0 and fa[i] == 0]
    out["differ"] = sorted(((k, float(fa[i]), float(fb[i])) for i, k in enumerate(keys) if fa[i] != fb[i]),
                           key=lambda row: (-abs(row[1] - row[2]), row[0]))
    out["a"], out["b"] = "/".join(a), "/".join(b)
    return out


def render_arm_comparison(c, titles=None, limit=40):
    """Markdown for compare_arms(). `titles` maps paper keys to titles, when available."""
    titles = titles or {}
    name = lambda k: f"{k}" + (f" — {titles[k]}" if titles.get(k) else "")  # noqa: E731
    out = ["# Comparison of two requests", "", f"- **A:** `{c['a']}` ({c['n_A']} runs)",
           f"- **B:** `{c['b']}` ({c['n_B']} runs)", ""]
    out.append(md_table(["Quantity", "Value"], [
        ["REP (weighted Jaccard of inclusion frequencies)", _f(c["REP"])],
        ["Mean inclusions per run, A / B", f"{_f(c['yield_A'], 1)} / {_f(c['yield_B'], 1)}"],
        ["Papers included in every run of both", c["in_every_run_of_both"]],
        ["Papers included by A and never by B", len(c["only_in_A"])],
        ["Papers included by B and never by A", len(c["only_in_B"])],
        ["1 − REP due to papers dropped / gained (A to B)", f"{_f(c['dropped'])} / {_f(c['gained'])}"],
        ["Mean pairwise Jaccard within A / within B", f"{_f(c['within_jaccard_A'])} / {_f(c['within_jaccard_B'])}"],
        [f"Permutation p-value ({c['method'].replace('_', ' ')}, {c['n_splits']} relabellings)", _f(c["p_value"], 4)],
    ]))
    out += ["", "A and B are different requests here, so a low REP shows how much the choice of request "
                "matters. It is not a measure of change over time.", ""]
    for label, keys in (("Included by A and never by B", c["only_in_A"]), ("Included by B and never by A", c["only_in_B"])):
        out += [f"## {label} ({len(keys)})", ""]
        out += [f"- {name(k)}" for k in keys[:limit]] or ["(none)"]
        if len(keys) > limit:
            out.append(f"- and {len(keys) - limit} more")
        out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# cell by cell: is a run a replay of another?
# --------------------------------------------------------------------------
# Columns of a screening export that describe the paper. Every other column is Elicit's output.
PAPER_FACTS = ("Title", "Abstract", "Authors", "DOI", "DOI link", "Venue", "Citation count", "Year")


def compare_cells(path_a, path_b, id_column="Paper ID"):
    """Compare two screening result files cell by cell.

    Papers are matched on `id_column`. For every column the two files share,
    the result counts the papers whose cell holds exactly the same text in
    both. A run that replays an earlier one agrees in every cell, reasoning
    included. A fresh judgment agrees on the facts about the paper and on
    few of the reasoning texts.
    """
    from .parse import read_export_table

    path_a, path_b = Path(path_a), Path(path_b)
    tables = []
    for path in (path_a, path_b):
        df = read_export_table(path)
        if id_column not in df.columns:
            raise ValueError(f"{path} has no column '{id_column}'; its columns are {list(df.columns)}")
        if df[id_column].duplicated().any():
            raise ValueError(f"{path} lists the same '{id_column}' more than once")
        tables.append(df.set_index(id_column))
    a, b = tables
    shared_ids = [i for i in a.index if i in set(b.index)]
    columns = []
    for col in a.columns:
        if col not in b.columns:
            continue
        same = int((a.loc[shared_ids, col].to_numpy() == b.loc[shared_ids, col].to_numpy()).sum())
        columns.append({"column": col, "kind": "paper" if col in PAPER_FACTS else "elicit",
                        "same": same, "compared": len(shared_ids)})
    only_a = [c for c in a.columns if c not in b.columns]
    only_b = [c for c in b.columns if c not in a.columns]
    return {
        "papers_a": int(len(a)), "papers_b": int(len(b)), "papers_in_both": len(shared_ids),
        "columns": columns, "columns_only_in_a": only_a, "columns_only_in_b": only_b,
        "same_file": path_a.read_bytes() == path_b.read_bytes(),
        "every_cell_same": bool(len(a) == len(b) == len(shared_ids) and not only_a and not only_b
                                and all(c["same"] == c["compared"] for c in columns)),
    }


def render_cells(c, name_a="A", name_b="B", notes=()):
    """Markdown for compare_cells(). It holds counts only, none of Elicit's text."""
    out = ["# Cell-by-cell comparison of two result files", "", f"- **A:** {name_a}", f"- **B:** {name_b}"]
    out += [f"- {note}" for note in notes]
    out += ["", f"Papers in A: {c['papers_a']}. Papers in B: {c['papers_b']}. In both: {c['papers_in_both']}.", ""]
    if c["same_file"]:
        out += ["The two files are identical byte for byte.", ""]
    elif c["every_cell_same"]:
        out += ["Every cell is the same in both files.", ""]
    for kind, title in (("elicit", "Elicit's output"), ("paper", "Facts about the paper")):
        rows = [[col["column"], col["same"], col["compared"],
                 "all" if col["same"] == col["compared"] else f"{100 * col['same'] / max(col['compared'], 1):.0f}%"]
                for col in c["columns"] if col["kind"] == kind]
        if rows:
            out += [f"## {title}", "", md_table(["Column", "Papers with the same cell", "Papers compared", "Share"], rows), ""]
    for label, cols in (("Columns only in A", c["columns_only_in_a"]), ("Columns only in B", c["columns_only_in_b"])):
        if cols:
            out += [f"{label}: " + ", ".join(f"`{x}`" for x in cols), ""]
    return "\n".join(out)


# --------------------------------------------------------------------------
# requests sent again: did Elicit replay its stored answer?
# --------------------------------------------------------------------------
def _hours_between(first_utc, later_utc):
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    try:
        gap = dt.datetime.strptime(later_utc, fmt) - dt.datetime.strptime(first_utc, fmt)
    except (TypeError, ValueError):
        return None
    return gap.total_seconds() / 3600


def _reasoning_texts(path, id_column):
    """Elicit's reasoning texts in one screening result file, as {(paper, column): text}."""
    from .parse import read_export_table

    df = read_export_table(path)
    if id_column not in df.columns:
        return {}
    columns = [c for c in df.columns if c.startswith("Reasoning for")]
    return {(paper, col): text for col in columns for paper, text in zip(df[id_column], df[col])}


def check_replays(raw_root, label, arm=None, id_column="Paper ID"):
    """For each completed run under a label, compare its result with the first result ever
    obtained for the same question and criteria (for a search: the same request).

    For a run that repeats an earlier text, the comparison shows whether Elicit returned
    its stored answer.

    A screening run whose text had never been sent before should be a fresh judgment. To
    check that it is, its reasoning texts are compared with those of every earlier
    screening run that used the same search. `closest` is the earlier run it shares most
    reasoning texts with. If it shares more than half with one earlier run, Elicit
    replayed that run's answer although the text was new, and `replay_of_other_text` is
    True. In the pilot, fresh judgments shared fewer than 2% and replays shared all.
    """
    from .versions import stored_runs, text_key

    runs = stored_runs(raw_root)
    texts = {}

    def reasoning(run):
        if run["dir"] not in texts:
            path = run["dir"] / "exports" / "screen.csv"
            texts[run["dir"]] = _reasoning_texts(path, id_column) if path.exists() else {}
        return texts[run["dir"]]
    first = {}
    for r in runs:                                    # oldest first
        if r["meta"].get("status") == "completed":
            first.setdefault(text_key(r["body"]), r)
    rows = []
    for r in runs:
        if r["label"] != label or (arm and r["arm"] != arm) or r["meta"].get("status") != "completed":
            continue
        f = first[text_key(r["body"])]
        row = {"arm": r["arm"], "run": r["run"], "version": r["meta"].get("version"),
               "started_utc": r["meta"].get("started_utc"), "duration_s": r["meta"].get("duration_s"),
               "first": None}
        if f is r and "researchQuestion" in r["body"]:
            row["closest"], mine = None, reasoning(r)
            for e in runs[:runs.index(r)]:                        # every earlier run, oldest first
                if e["meta"].get("status") != "completed" or e["body"].get("searches") != r["body"].get("searches"):
                    continue
                theirs = reasoning(e)
                shared = [k for k in mine if k in theirs]
                same = sum(mine[k] == theirs[k] for k in shared)
                best = row["closest"]
                if shared and (best is None or same / len(shared) > best["same"] / best["compared"]):
                    row["closest"] = {"label": e["label"], "arm": e["arm"], "run": e["run"],
                                      "same": same, "compared": len(shared)}
            best = row["closest"]
            row["replay_of_other_text"] = bool(best and best["same"] > best["compared"] / 2)
        if f is not r:
            row["first"] = {"label": f["label"], "arm": f["arm"], "run": f["run"],
                            "started_utc": f["meta"].get("started_utc"),
                            "duration_s": f["meta"].get("duration_s")}
            row["hours_since_first"] = _hours_between(f["meta"].get("started_utc"), r["meta"].get("started_utc"))
            if "researchQuestion" not in r["body"]:
                row["kind"] = "search"
                row["identical"] = (f["dir"] / "response.json").read_bytes() == (r["dir"] / "response.json").read_bytes()
            else:
                row["kind"] = "review"
                c = compare_cells(f["dir"] / "exports" / "screen.csv", r["dir"] / "exports" / "screen.csv",
                                  id_column=id_column)
                elicit = [col for col in c["columns"] if col["kind"] == "elicit"]
                reasons = [col for col in elicit if col["column"].startswith("Reasoning for")]
                row.update(identical=c["every_cell_same"],
                           cells_same=sum(col["same"] for col in elicit),
                           cells_compared=sum(col["compared"] for col in elicit),
                           reasons_same=sum(col["same"] for col in reasons),
                           reasons_compared=sum(col["compared"] for col in reasons))
        rows.append(row)
    return sorted(rows, key=lambda row: (row["arm"], row["run"]))


def render_replays(rows, label):
    """Markdown for check_replays(). It holds counts and times only."""
    out = [f"# Requests sent again under `{label}`", "",
           "Each run is compared with the first result ever obtained for the same question and criteria "
           "(for a search: the same request). A replay is the same in every cell.", ""]
    table = []
    for row in rows:
        name = f"`{row['arm']}` run {row['run']}" + (f" ({row['version']})" if row.get("version") else "")
        f = row["first"]
        if f is None:
            best = row.get("closest")
            if row.get("replay_of_other_text"):
                result = (f"**REPLAY of `{best['label']}/{best['arm']}` run {best['run']}**, although this "
                          f"text had not been sent before: {best['same']} of {best['compared']} reasoning "
                          "texts the same")
            elif best:
                result = (f"fresh judgment: first time this text was sent, and at most {best['same']} of "
                          f"{best['compared']} reasoning texts the same as any earlier run")
            else:
                result = "first time this text was sent"
            table.append([name, "", "", _secs(row.get("duration_s")), result])
            continue
        if row["identical"]:
            result = "replayed: identical bytes" if row["kind"] == "search" else "replayed: every cell the same"
        elif row["kind"] == "search":
            result = "**different** from the first response"
        else:
            result = f"**not a replay**: {row['cells_same']} of {row['cells_compared']} of Elicit's cells the same"
            if row["reasons_compared"]:
                result += f"; {row['reasons_same']} of {row['reasons_compared']} reasoning texts the same"
        hours = row.get("hours_since_first")
        table.append([name, f"`{f['label']}/{f['arm']}` run {f['run']}, {f['started_utc']}",
                      "" if hours is None else f"{hours:.1f}",
                      f"{_secs(f.get('duration_s'))} then {_secs(row.get('duration_s'))}", result])
    out.append(md_table(["Run", "First sent as", "Hours later", "Seconds taken", "Result"], table))
    again = [row for row in rows if row["first"] is not None]
    if again:
        same = sum(bool(row["identical"]) for row in again)
        out += ["", f"{same} of {len(again)} runs that repeated an earlier request returned the stored answer."]
    new = [row for row in rows if row["first"] is None and row.get("closest")]
    if new:
        replays = sum(bool(row["replay_of_other_text"]) for row in new)
        out += ["", f"{len(new) - replays} of {len(new)} runs that sent a text for the first time, and could be "
                    "compared with earlier runs of the same search, were fresh judgments."
                    + (f" **{replays} replayed an earlier answer.**" if replays else "")]
    return "\n".join(out)


def _secs(value):
    return "" if value is None else f"{float(value):.0f}"

