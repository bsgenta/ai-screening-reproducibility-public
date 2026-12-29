# Reproducibility of AI screening tools

Code, protocol and data for a study of how reproducible the output of an AI literature-screening tool is over time. The first tool studied is Elicit.

**Status, 27 December 2026: both periods of the main study are collected, sixty runs in all, and the registered analysis has been run. The report is [`reports/main_study.md`](reports/main_study.md). Three analyses added afterwards are in [`reports/additions.md`](reports/additions.md). The plan was registered on OSF on 15 November, before the first run. Both reports can be written again from the published tables alone: see [`data/README.md`](data/README.md).**

- The requests go through Elicit's API. Elicit was not asked for permission beforehand.
- What the pilot found between 12 and 15 November 2026, as recorded in [`protocol/DEVIATIONS.md`](protocol/DEVIATIONS.md): Elicit stores its answer to a screening request and replays it when the same question and criteria arrive again, at least 25 hours later. It judges afresh when one character of the question or of a criterion changes. Fourteen versions of one request that differed only in final punctuation marks included between 82 and 102 papers and shared about two thirds of them, pair by pair. The versions without the question mark included more papers than those with it.
- The main study is in [`protocol/main.yaml`](protocol/main.yaml): three review questions, each sent ten times in each of two periods ten days apart (16 and 26 November 2026). Every run sends a version of the request that Elicit has not answered before. The versions keep every word and differ only in final punctuation marks, and each batch has as many versions with the question mark as without. The first period's requests are sent again in the second, to see whether Elicit still replays them.
- The plan was registered on OSF on 15 November 2026, with the OSF Preregistration form, before the first run of the main study: <https://osf.io/k64wq>. [`prereg/PREREGISTRATION.md`](prereg/PREREGISTRATION.md) is a copy of the registered text.

This repository is the public copy of the study's working repository. It was published on 27 December 2026 without the commit history. Commit numbers in [`protocol/DEVIATIONS.md`](protocol/DEVIATIONS.md) refer to the working repository, which is private.

## The question

Send Elicit the same request several times in one period and several times in a later period. How similar are the sets of papers it includes?

The measure is

    REP = Σ min(a_i, b_i) / Σ max(a_i, b_i)

where `a_i` and `b_i` are the shares of runs in period A and period B that included paper `i`. This is the weighted Jaccard (Ružička) index of the two inclusion-frequency profiles. With one run per period it is the ordinary Jaccard index of the two result sets. Papers that no run ever includes do not affect it.

REP computed from a few runs is below 1 even when nothing has changed, because run-to-run variation alone makes two batches differ. So REP is always reported next to the value expected with no change, and a permutation test (shuffle which runs belong to which period) says whether the periods differ by more than run-to-run variation explains. In the main study a run changes places only with runs of its own kind: versions that keep the question mark with one another, and versions that drop it with one another.

## What is here

| Path | What it is |
|---|---|
| `screenrepro/measures.py` | REP, its two decompositions, within-period stability, the permutation test |
| `screenrepro/elicit.py` | Small client for the Elicit API, with the safeguards described below |
| `screenrepro/runner.py` | Sends one request repeatedly, or a different version of it on each run, and stores exactly what came back, with hashes |
| `screenrepro/versions.py` | Makes the versions of a request, fixes their order, balances a batch on the question mark, and works out which versions have been sent |
| `screenrepro/parse.py` | Turns stored outputs into run-level tables; decides when two records are the same paper |
| `screenrepro/power.py` | Simulates how many runs per period are needed, from the pilot's data |
| `screenrepro/report.py` | Describes one batch, compares two, compares result files cell by cell, and checks for replays |
| `screenrepro/rq1.py` | Around the test for RQ1: Holm's correction across the review questions, the rule on fewer than five runs, and the three checks on the test (candidates in every run, shared DOI, ignoring the question mark) |
| `screenrepro/main_study.py` | The analysis of the main study: the plan's rules for leaving a run out, RQ1 to RQ4, and the report. It compares the periods only once both are complete |
| `screenrepro/additions.py` | Three analyses added after the plan was registered: percent agreement next to the Jaccard index and REP, REP by the number of runs taken from each period, and the requests sent again, paper by paper |
| `screenrepro/mock_server.py` | A local stand-in for Elicit that returns invented data, for rehearsals and tests |
| `scripts/` | The commands you run, in order: `00_smoke_test`, `01_run_batch`, `02_build_tables`, `03_pilot_report`; `04_compare_requests` to compare two different requests; `05_compare_cells` to compare two runs cell by cell; `06_check_replays` to see whether requests sent again got Elicit's stored answer; `07_list_versions` to write out every version of each request, in order, and which have been sent; and `rehearse`. For the main study: `01b_run_batch` is `01_run_batch` with a higher ceiling on extra-usage spend, used for period B; `01c_resend_refused` sends again a request whose repeat Elicit refused before creating a review; `08_main_report` writes the report of the two periods; `09_additions` writes the report of the three analyses added after registration, and `10_figure_rep_by_runs` draws its figure (this one needs matplotlib); `11_publish_checks` writes the two tables that let a reader rerun the analysis without Elicit's raw outputs |
| `protocol/main.yaml` | The exact requests of the main study, with the commands for each period |
| `protocol/versions_main.md` | Every version of each main-study request, in order, and which have been sent. Written by `scripts/07_list_versions.py` |
| `protocol/pilot.yaml` | The exact requests of the pilot |
| `protocol/search_tests.yaml`, `protocol/search_counts.yaml` | Searches used to choose and check the searches of questions 2 and 3. They screen nothing |
| `protocol/PILOT.md` | The pilot, step by step |
| `protocol/DEVIATIONS.md` | Log of anything that departs from the written plan |
| `prereg/PREREGISTRATION.md` | The plan of the main study: a copy of the text registered on OSF |
| `data/README.md` | What each data table contains and which ones are published |
| `tests/` | Automated tests of all of the above |

## Try it without Elicit

No key and no Elicit account are needed for this. In a terminal, inside this folder:

    python -m pip install -r requirements.txt
    python -m pytest -q
    python scripts/rehearse.py

The last command runs the whole pipeline against the local stand-in and prints a report. The stand-in is told to screen more strictly in the second batch, so the report shows a keyword search that never changes, a semantic search that varies from run to run without drifting, and a review whose screening drifted. Every paper in that report is invented.

## Run the pilot

Follow [`protocol/PILOT.md`](protocol/PILOT.md).

## Run the main study

The commands for each period are at the top of [`protocol/main.yaml`](protocol/main.yaml). To see which versions the next batch will send, without sending anything:

    python scripts/07_list_versions.py

After each batch, rebuild the tables and check that every run was a fresh judgment:

    python scripts/02_build_tables.py
    python scripts/06_check_replays.py --label main-A

## Safeguards in the code

- The API key is read from a local `.env` file that git ignores. The code never prints it or writes it anywhere, and sends it only to elicit.com.
- Requests are spaced at least 1.5 seconds apart. Elicit's limit is 100 per minute.
- A request that starts work at Elicit is never repeated automatically, so a network hiccup cannot start a second review.
- Review arms need `--confirm-spend`, stop when Elicit reports no usage left, and stop above a spending ceiling set in the config.
- Arms marked `draft: true` in the config refuse to run.
- `--dry-run` shows the exact request and sends nothing.
- Every attempted run is logged in `data/manifest.jsonl`, whatever its outcome.

## What is published and what stays private

Published: this code, the protocol, the requests, `data/manifest.jsonl` (hashes and timestamps) and the tables in `data/derived/` (paper identifiers and include/exclude decisions per run, and what the checks against the raw outputs found, as counts). The analysis can be rerun from these tables alone: see [`data/README.md`](data/README.md).

Kept on the author's computer: the API key, the raw Elicit outputs in `data/raw/` (they can contain abstracts) and the title lookup in `data/private/`.

## Tested with

Python 3.9, 3.12 and 3.13, with numpy from 1.24 to 2.5, pandas from 1.5 to 3.1, requests from 2.28 to 2.34 and PyYAML 6.0.1 to 6.0.3. The Elicit client has been tested only against the local stand-in, which follows Elicit's API reference as read on 11 November 2026. Its first contact with the real service is step 3 of the pilot.

## Use of AI assistance

The measure, the desiderata behind it, the review questions and the design of the study are the author's. An AI model (Claude Fable 5.2, by Anthropic) was used at the author's direction to write the code and tests and to draft the protocol files and the log. Where it contributed wording to a request, [`protocol/main.yaml`](protocol/main.yaml) says so. The author reviewed and approved the work and ran every request.

## Licence

Code: MIT (see `LICENSE`). Data tables in `data/` and reports in `reports/`: Creative Commons Attribution 4.0 International (CC BY 4.0), <https://creativecommons.org/licenses/by/4.0/>.
