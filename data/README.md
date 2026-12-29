# Data

The tables hold every run of the pilot (12 to 15 November 2026) and of the main study (16 and 26 November 2026).

## Published

`manifest.jsonl`: one line per attempted run, written at the moment the run ends. It holds the batch label, arm, run number, status, start and end times (UTC), the SHA-256 of the request, the SHA-256 of the config file, the SHA-256 of every stored output file, and Elicit's session id for review runs. Committing it after each batch fixes what was collected and when, without publishing the content.

`derived/runs.csv`: one row per attempted run.

| Column | Meaning |
|---|---|
| `label`, `arm`, `run` | Which batch, which request, which repetition |
| `kind` | `search` or `review` |
| `status` | `completed`, or why not (`http_402`, `timeout`, `network_error`, `exports_missing`, `not_sent`, ...) |
| `started_utc`, `finished_utc`, `duration_s` | Timing |
| `n_listed` | Papers in the run's output |
| `n_included` | Papers the run included |
| `n_candidates` | Review arms: papers gathered by the search stage |
| `usage_pct_before`, `usage_pct_after` | Elicit's "percent of monthly usage" before and after the run |
| `request_sha256`, `config_sha256`, `session_id` | For checking against the manifest |
| `version` | For an arm that sends a different version of its request on each run: the name of the version. `m1-11110` keeps the final mark of the question (first digit) and of the first four criteria, and drops the fifth criterion's |
| `text_key` | A fingerprint (SHA-256) of the question, the criteria in alphabetical order and the screening depth; for a search, of the whole request. Two runs with the same `text_key` asked Elicit the same thing, as far as its stored answers are concerned |
| `fresh` | 1 if no earlier run in these data, under any label or arm, had the same `text_key`; 0 if one had. Elicit replays its stored answer to a request it has seen, so only fresh runs are new judgments |

`derived/decisions.csv`: one row per run and paper.

| Column | Meaning |
|---|---|
| `label`, `arm`, `run` | As above |
| `key` | The paper. `elicit:...` when the record carries an Elicit id; otherwise `doi:...`, else `pmid:...`, else `title:...` |
| `key_linked` | The paper under a looser rule, in which records sharing a DOI or PubMed id are always one paper. For sensitivity analysis |
| `included` | 1 if this run included the paper, 0 if it screened it out. For search arms every returned paper is 1 |
| `rank` | Position in the run's output. For search results this is Elicit's ranking. For screening results it carries no information: two runs with the same judgment on every paper listed the papers in different orders |
| `score`, `decision_raw` | Elicit's score and decision text, when the export has them |

`derived/candidates.csv`: review arms only. One row per run and paper gathered by the search stage, before screening.

A paper can be in `candidates.csv` and absent from `decisions.csv` for the same run. Elicit gathered it but did not screen it. In the first real run this happened to four records that had no abstract. Such papers count as not included.

`derived/repeats_by_paper.csv`: the requests of period A that were sent again in period B, one row per repeat and paper. Written by `scripts/09_additions.py`.

| Column | Meaning |
|---|---|
| `label`, `arm`, `run` | The request sent again |
| `first_label`, `first_run` | The run that first sent the same question and criteria |
| `paper` | Elicit's ID of the paper |
| `record_changed` | 1 if the paper's record in Elicit's file differs between the two runs in anything other than its citation count |
| `citation_count_changed` | 1 if its citation count differs |
| `judged_again` | 1 if any of Elicit's answers or reasoning texts for the paper differs |
| `cells_changed` | How many of them differ |
| `changed_title`, `changed_authors`, ... | 1 if that part of the record differs |

`derived/replay_checks.json`: for every completed run, what its comparison with earlier runs found (`report.check_replays`). The run that first sent its question and criteria, if an earlier one did. For a request sent again: whether the result is identical to the first one, and how many cells and reasoning texts are the same. For a request never sent before: the earlier run of the same search with which it shares most reasoning texts, and how many. It holds run numbers, times and counts, and no text. Written by `scripts/11_publish_checks.py`.

`derived/dois.csv`: the DOI of each paper in the tables, where Elicit's record gives one. It serves the check that treats records sharing a DOI as one paper. Written by `scripts/11_publish_checks.py`.

## Rerunning the analysis from these tables

The raw outputs are not needed for it. Where `raw/` is absent, the two scripts below read `replay_checks.json`, `dois.csv` and `repeats_by_paper.csv` in place of the raw outputs and of the private lookup:

    python scripts/08_main_report.py --a main-A --b main-B --again main-A-again
    python scripts/09_additions.py --a main-A --b main-B --again main-A-again

They write `reports/main_study.md`, `reports/main_study.json`, `reports/additions.md` and `reports/additions.json` again. On 27 December 2026 the four files came out the same, byte for byte, as those written where the raw outputs are kept (Python 3.10.12, numpy 2.2.6, pandas 2.3.3). `scripts/10_figure_rep_by_runs.py` then draws the figure from `reports/additions.json`.

What cannot be redone without the raw outputs: building the tables (`scripts/02_build_tables.py`, `scripts/11_publish_checks.py`), comparing two result files cell by cell (`scripts/05_compare_cells.py`), checking runs for replays (`scripts/06_check_replays.py`) and listing which versions have been sent (`scripts/07_list_versions.py`).

## Not published

`raw/`: everything Elicit returned, byte for byte, one folder per run. These files can contain abstracts and Elicit's reasoning text. Git ignores this folder.

`private/papers.csv`: titles and years for each key, for reading the results. Git ignores this folder.

The titles and the raw outputs are not published, because the raw outputs can contain abstracts, which are other people's text.

## How two records are judged to be the same paper

A record that carries an Elicit id is identified by that id: the same Elicit record is the same paper, and different Elicit records are different papers. DOIs cannot do this job. In the first real run (12 November 2026), 500 results contained three DOIs that each appeared on two Elicit records, and in two of the three cases the two records were plainly different papers.

A record without an Elicit id, which can happen in CSV exports, is identified through its DOI or PubMed id; two such records sharing either are one paper. A record with no identifier is matched by normalised title and year.

`key_linked` keeps the looser view, in which a shared DOI or PubMed id always means the same paper. It merges duplicate records of one paper, and also merges different papers that share a DOI by mistake.

The tables are rebuilt from all raw outputs each time, so a paper's key is the same in every batch.

## Licence

The data files in this folder and the reports in `reports/` are under the Creative Commons Attribution 4.0 International licence (CC BY 4.0): <https://creativecommons.org/licenses/by/4.0/>.
