"""Turn stored runs into the run-level tables the analysis reads.

Three tables come out of this module:

  runs.csv        one row per attempted run, whatever its outcome. `fresh` is 1 when no
                  earlier run sent the same question and criteria, so that Elicit had
                  no stored answer to replay
  decisions.csv   one row per (run, paper): did that run include the paper
  candidates.csv  review arms only: the papers each run gathered before screening

They hold identifiers and decisions, not titles or abstracts. Titles go to a
separate lookup (papers.csv) that stays on this computer.

Paper identity. A record that carries an Elicit id is identified by that id:
the same Elicit record is the same paper, and different Elicit records are
different papers. The first real run (12 November 2026) showed why DOIs
cannot do this job: Elicit's data contained different papers sharing one DOI.

A record without an Elicit id (possible in CSV exports) is identified through
its DOI or PubMed id. Two such records are the same paper if they share
either, directly or through a chain of such links. A record with no
identifier at all is keyed by its normalised title plus year.

Every row also carries `key_linked`, the identity under the looser rule in
which sharing a DOI or PubMed id always means "same paper", whatever the
Elicit ids. It merges duplicate records of one paper, at the price of also
merging different papers that share a DOI by mistake. It is there for
sensitivity analysis. Keys are worked out afresh from all stored runs each
time the tables are built.

Search arms are read from the documented JSON reply. Review arms are read
from Elicit's CSV exports, whose column layout the API reference does not
describe. Column names are therefore guessed on first contact, shown to you,
and should then be pinned in the config under `export:` for that arm.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .versions import stored_runs, text_key

RUN_COLS = ["label", "arm", "kind", "run", "status", "started_utc", "finished_utc", "duration_s",
            "n_listed", "n_included", "n_candidates", "usage_pct_before", "usage_pct_after",
            "request_sha256", "config_sha256", "session_id", "version", "text_key", "fresh"]
DECISION_COLS = ["label", "arm", "run", "key", "key_linked", "included", "rank", "score", "decision_raw"]
CANDIDATE_COLS = ["label", "arm", "run", "key", "rank"]
PAPER_COLS = ["key", "doi", "pmid", "elicit_id", "title", "year"]


class ParseError(RuntimeError):
    pass


def paper_key(doi=None, pmid=None, elicit_id=None, title=None, year=None):
    def clean(v):
        if v is None:
            return ""
        s = str(v).strip()
        return "" if s.lower() in ("", "nan", "none", "null") else s

    doi, pmid, elicit_id, title, year = map(clean, (doi, pmid, elicit_id, title, year))
    if doi:
        doi = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", doi.lower())
        return "doi:" + re.sub(r"^doi:\s*", "", doi)
    if pmid:
        return "pmid:" + pmid.split(".")[0]
    if elicit_id:
        return "elicit:" + elicit_id
    if title:
        norm = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
        return f"title:{norm}|{year.split('.')[0]}"
    return None


def identifiers(row):
    """Every identifier a record carries, strongest first. Title is used only
    when there is nothing else."""
    ids = [paper_key(doi=row.get("doi")), paper_key(pmid=row.get("pmid")),
           paper_key(elicit_id=row.get("elicit_id"))]
    ids = [i for i in ids if i]
    if not ids:
        fallback = paper_key(title=row.get("title"), year=row.get("year"))
        ids = [fallback] if fallback else []
    return ids


_RANK = {"doi": 0, "pmid": 1, "elicit": 2, "title": 3}


def resolve_keys(rows):
    """Give every record its paper's `key` and `key_linked` (see the module
    docstring). Changes `rows` in place. Returns (number of keys that rest on
    a title only, number of Elicit records that share a DOI or PubMed id with
    a different Elicit record)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for row in rows:
        ids = identifiers(row)
        for other in ids[1:]:
            parent[find(other)] = find(ids[0])
        if ids:
            find(ids[0])
    best = {}
    for ident in parent:
        root = find(ident)
        order = (_RANK[ident.split(":", 1)[0]], ident)
        if root not in best or order < best[root][0]:
            best[root] = (order, ident)
    by_linked = {}
    for row in rows:
        ids = identifiers(row)
        row["key_linked"] = best[find(ids[0])][1] if ids else None
        own = paper_key(elicit_id=row.get("elicit_id"))
        row["key"] = own or row["key_linked"]
        if own:
            by_linked.setdefault(row["key_linked"], set()).add(own)
    n_title = len({r["key"] for r in rows if r["key"] and r["key"].startswith("title:")})
    n_shared = sum(len(v) for v in by_linked.values() if len(v) > 1)
    return n_title, n_shared


# --------------------------------------------------------------------------
# search arms: the documented JSON reply
# --------------------------------------------------------------------------
def parse_search_run(run_dir):
    payload = json.loads((Path(run_dir) / "response.json").read_text(encoding="utf-8"))
    rows = []
    for rank, p in enumerate(payload.get("papers", []), start=1):
        rows.append({
            "key": paper_key(elicit_id=p.get("elicitId"))
                   or paper_key(p.get("doi"), p.get("pmid"), None, p.get("title"), p.get("year")),
            "included": 1, "rank": rank, "score": None, "decision_raw": "returned",
            "doi": p.get("doi"), "pmid": p.get("pmid"), "elicit_id": p.get("elicitId"),
            "title": p.get("title"), "year": p.get("year"),
        })
    return rows


# --------------------------------------------------------------------------
# review arms: CSV exports with an undocumented layout
# --------------------------------------------------------------------------
GUESSES = {
    "doi": ["doi"],
    "pmid": ["pmid", "pubmed id"],
    "elicit_id": ["elicit id", "elicitid", "elicit_id", "paper id"],
    "title": ["title"],
    "year": ["year", "publication year"],
    "decision": ["screening decision", "screening judgement", "screening judgment", "decision",
                 "screening recommendation", "recommendation", "screening result", "included", "include"],
    "score": ["screening score", "relevance rating (0-5)", "relevance rating", "score"],
}


def detect_columns(names, pinned=None):
    """Map our field names to the export's column names. Pinned names win."""
    names = list(names)
    lower = {n.lower().strip(): n for n in names}
    found = {}
    for field, guesses in GUESSES.items():
        if pinned and pinned.get(field):
            if pinned[field] not in names:
                raise ParseError(f"the config says column '{pinned[field]}' holds {field}, "
                                 f"but the export's columns are: {names}")
            found[field] = pinned[field]
            continue
        hit = next((lower[g] for g in guesses if g in lower), None)
        if hit is None:  # e.g. "Abstract screening decision"
            hit = next((orig for low, orig in lower.items() if guesses[0] in low), None)
        found[field] = hit
    return found


def normalise_decision(value, decision_map=None, maybe_included=False):
    if decision_map and str(value) in decision_map:
        return int(decision_map[str(value)])
    s = str(value).strip().lower()
    if s in ("1", "true", "yes", "in", "screened in") or s.startswith("incl"):
        return 1
    if s in ("0", "false", "no", "out", "screened out") or s.startswith("excl"):
        return 0
    if s in ("maybe", "unsure", "uncertain"):
        return 1 if maybe_included else 0
    return None


def read_export_table(path):
    """One of Elicit's CSV exports as a table of text, every cell as Elicit wrote it.

    Elicit's text fields can contain a stray NUL character (seen on 12 November 2026 in a
    reasoning field). Some CSV readers stop or fail on it, so it is removed before parsing.
    """
    path = Path(path)
    if not path.exists():
        raise ParseError(f"{path} is missing")
    raw = path.read_bytes().replace(b"\x00", b"")
    return pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding="utf-8-sig")


def parse_export(path, export_cfg=None, listing=False):
    """Read one CSV export. Returns (rows, columns_used).

    listing=True treats every row as included: used for the search export
    (the candidates) and for screening exports that list only included papers.
    """
    export_cfg = export_cfg or {}
    path = Path(path)
    df = read_export_table(path)
    cols = detect_columns(df.columns, export_cfg.get("columns"))
    listing = listing or bool(export_cfg.get("included_only"))
    threshold = export_cfg.get("include_if_score_at_least")

    if not listing and threshold is None and not cols["decision"]:
        raise ParseError(
            "Could not tell which column holds the screening decision. "
            f"The export's columns are: {list(df.columns)}. Under `export:` for this arm in the "
            "config, set `columns: {decision: \"<column name>\"}`, or `included_only: true` if the "
            "export lists only included papers, or `include_if_score_at_least: <number>`.")
    if not listing and threshold is not None and not cols["score"]:
        raise ParseError(f"include_if_score_at_least is set but no score column was found in "
                         f"{list(df.columns)}; pin it with `columns: {{score: ...}}`")

    rows, unknown = [], set()
    for rank, rec in enumerate(df.to_dict("records"), start=1):
        def get(field):
            return rec.get(cols[field]) if cols.get(field) else None

        if listing:
            raw, included = "listed", 1
        elif threshold is not None:
            raw = get("score")
            try:
                included = int(float(raw) >= float(threshold))
            except (TypeError, ValueError):
                included = None
        else:
            raw = get("decision")
            included = normalise_decision(raw, export_cfg.get("decision_map"),
                                          export_cfg.get("maybe_included", False))
        if included is None:
            unknown.add(str(raw))
            continue
        rows.append({
            "key": paper_key(get("doi"), get("pmid"), get("elicit_id"), get("title"), get("year")),
            "included": included, "rank": rank, "score": get("score"), "decision_raw": raw,
            "doi": get("doi"), "pmid": get("pmid"), "elicit_id": get("elicit_id"),
            "title": get("title"), "year": get("year"),
        })
    if unknown:
        raise ParseError(f"Unrecognised decision values {sorted(unknown)} in {path}. Say how to read "
                         "them with `decision_map: {\"<value>\": 1 or 0}` under `export:` in the config.")
    nokey = sum(r["key"] is None for r in rows)
    if nokey:
        raise ParseError(f"{nokey} rows in {path} have no DOI, PubMed id, Elicit id or title. "
                         f"Columns found: {cols}")
    return rows, cols


# --------------------------------------------------------------------------
# raw -> derived tables
# --------------------------------------------------------------------------
def _pct(usage):
    return (usage or {}).get("percentUsed")


def build_derived(raw_root, cfg, log=print):
    """Read every stored run and return the four tables as DataFrames."""
    raw_root = Path(raw_root)
    runs, pending, shown = [], [], set()

    for label_dir in sorted(p for p in raw_root.iterdir() if p.is_dir()):
        for arm_dir in sorted(p for p in label_dir.iterdir() if p.is_dir()):
            arm, label = arm_dir.name, label_dir.name
            export_cfg = (cfg["arms"].get(arm) or {}).get("export") or {}
            for run_dir in sorted(arm_dir.glob("run-*")):
                meta_path = run_dir / "meta.json"
                if not meta_path.exists():
                    log(f"note: {run_dir} has no meta.json (interrupted run); skipped")
                    continue
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                row = {c: meta.get(c) for c in RUN_COLS}
                row["usage_pct_before"] = _pct(meta.get("usage_before"))
                row["usage_pct_after"] = _pct(meta.get("usage_after"))
                request_path = run_dir / "request.json"
                if request_path.exists():
                    row["text_key"] = text_key(json.loads(request_path.read_text(encoding="utf-8")))
                runs.append(row)
                if meta.get("status") != "completed":
                    continue
                cand = None
                if meta["kind"] == "search":
                    rows = parse_search_run(run_dir)
                else:
                    rows, cols = parse_export(run_dir / "exports" / "screen.csv", export_cfg)
                    cand, _ = parse_export(run_dir / "exports" / "search.csv",
                                           {"columns": export_cfg.get("candidate_columns")}, listing=True)
                    if arm not in shown:
                        shown.add(arm)
                        log(f"{arm}: reading the screening export with columns {cols}")
                        log(f"{arm}: decision values seen in {run_dir.name}: "
                            f"{sorted({str(r['decision_raw']) for r in rows})[:12]}")
                pending.append((row, label, arm, meta["run"], rows, cand))

    # A run is fresh if no earlier run, under any label or arm, sent the same question and
    # criteria (for a search: the same request). Elicit replays what it has answered before.
    seen = set()
    order = {(r["label"], r["arm"], r["run"]): i for i, r in enumerate(stored_runs(raw_root))}
    sent = [r for r in runs if r.get("text_key") and (r["label"], r["arm"], r["run"]) in order]
    for row in sorted(sent, key=lambda r: order[(r["label"], r["arm"], r["run"])]):
        row["fresh"] = int(row["text_key"] not in seen)
        seen.add(row["text_key"])

    everything = [r for _, _, _, _, rows, cand in pending for r in rows + (cand or [])]
    n_title_keys, n_shared = resolve_keys(everything)
    if n_title_keys:
        log(f"note: {n_title_keys} papers have no DOI, PubMed id or Elicit id and are matched by title and year")
    if n_shared:
        log(f"note: {n_shared} Elicit records share a DOI or PubMed id with a different Elicit record. "
            "They are kept apart by Elicit id; the column key_linked holds the merged view")

    decisions, candidates, papers = [], [], {}
    for row, label, arm, run, rows, cand in pending:
        for r in rows:
            decisions.append({"label": label, "arm": arm, "run": run, **{c: r[c] for c in DECISION_COLS[3:]}})
        row["n_listed"] = len(rows)
        row["n_included"] = len({r["key"] for r in rows if r["included"] == 1})
        if cand is not None:
            for r in cand:
                candidates.append({"label": label, "arm": arm, "run": run, "key": r["key"], "rank": r["rank"]})
            row["n_candidates"] = len({r["key"] for r in cand})
        for r in rows + (cand or []):
            entry = papers.setdefault(r["key"], {c: None for c in PAPER_COLS})
            entry["key"] = r["key"]
            for c in PAPER_COLS[1:]:            # keep the first non-empty value seen for each field
                if entry[c] in (None, "") and r.get(c) not in (None, ""):
                    entry[c] = r.get(c)

    return {
        "runs": _whole_numbers(pd.DataFrame(runs, columns=RUN_COLS)),
        "decisions": pd.DataFrame(decisions, columns=DECISION_COLS),
        "candidates": pd.DataFrame(candidates, columns=CANDIDATE_COLS),
        "papers": pd.DataFrame(list(papers.values()), columns=PAPER_COLS),
    }


def _whole_numbers(runs):
    """Keep the count columns as whole numbers even when some rows have no value."""
    for col in ("n_listed", "n_included", "n_candidates", "fresh"):
        runs[col] = pd.to_numeric(runs[col]).astype("Int64")
    return runs


def write_derived(tables, derived_dir, private_dir):
    derived_dir, private_dir = Path(derived_dir), Path(private_dir)
    derived_dir.mkdir(parents=True, exist_ok=True)
    private_dir.mkdir(parents=True, exist_ok=True)
    for name in ("runs", "decisions", "candidates"):
        tables[name].to_csv(derived_dir / f"{name}.csv", index=False)
    tables["papers"].to_csv(private_dir / "papers.csv", index=False)


# --------------------------------------------------------------------------
# derived tables -> batches
# --------------------------------------------------------------------------
@dataclass
class Batch:
    label: str
    arm: str
    runs: list            # numbers of the completed runs, in order
    table: pd.DataFrame   # rows of decisions.csv (or candidates.csv) for those runs
    info: pd.DataFrame    # rows of runs.csv for this label and arm, every status

    def sets(self):
        """One set of included paper keys per completed run. A run that
        included nothing still counts, as the empty set."""
        by_run = {r: set() for r in self.runs}
        if len(self.table):
            inc = self.table[self.table["included"].astype(int) == 1]
            for run, key in zip(inc["run"], inc["key"]):
                if run in by_run:
                    by_run[run].add(key)
        return [by_run[r] for r in self.runs]


def load_batch(derived_dir, label, arm, table="decisions"):
    derived_dir = Path(derived_dir)
    runs = pd.read_csv(derived_dir / "runs.csv")
    info = runs[(runs["label"] == label) & (runs["arm"] == arm)]
    done = sorted(info.loc[info["status"] == "completed", "run"].astype(int))
    df = pd.read_csv(derived_dir / f"{table}.csv", dtype={"key": str, "decision_raw": str})
    df = df[(df["label"] == label) & (df["arm"] == arm)].copy()
    if table == "candidates":
        df["included"] = 1
    return Batch(label, arm, done, df, info)
