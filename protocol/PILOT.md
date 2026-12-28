# Pilot protocol

The pilot answers four questions before anything is registered:

1. Does the pipeline work against the real service?
2. How much does Elicit's output vary from run to run?
3. What does one run cost, in usage and in time?
4. How many runs per period does the main study need?

Pilot data are exploratory. The paper reports them as a pilot. They are not part of the confirmatory comparison, and the confirmatory batches are collected afterwards under different labels.

Commands are typed in a terminal, inside the project folder. Each step says what to check before moving on.

## Step 0. Clearance

Decided on 12 November 2026: the pilot goes through Elicit's API without asking Elicit first. Steps 1 to 4 ask Elicit for no content. Step 5 sends the first requests.

## Step 1. Set up

    conda create -n screenrepro python=3.12 -y
    conda activate screenrepro
    python -m pip install -r requirements.txt
    python -m pytest -q

Check: the last line ends in `passed` and mentions no failures.

## Step 2. Rehearse offline

    python scripts/rehearse.py

This runs the whole pipeline against a stand-in on your own computer and prints a report made of invented data. Like Elicit, the stand-in replays a request it has seen, and between the two rehearsal batches it is told to screen more strictly. Check three things in the report. `search_keyword`, `search_semantic` and `review_keyword` show REP 1.000, because every repeat of a fixed request is a replay. `fresh_marks`, which sends a different version on each run, shows a p-value below 0.05. The last table says that 6 of 6 runs returned the stored answer. Read the report once, because the real pilot report has the same layout.

## Step 3. Connect

1. In your Elicit account, create an API key. Turn on extra usage if you want long batches to continue when the monthly allowance runs out.
2. Copy `.env.example` to a new file named `.env` and paste the key after `ELICIT_API_KEY=`. Git ignores `.env`. Never paste the key anywhere else.
3. Run:

       python scripts/00_smoke_test.py

Check: it prints `Connected to Elicit.` and your usage figures. This command reads usage only.

## Step 4. Sign off the requests

An arm marked `draft: true` in [`pilot.yaml`](pilot.yaml) will not run. That mark keeps a query or criteria that still need checking from being sent. For this pilot the author removed the marks on 12 November 2026, after these checks:

1. **The PubMed query.** Paste the query from `pilot.yaml` into pubmed.ncbi.nlm.nih.gov. Note the number of results and today's date in [`DEVIATIONS.md`](DEVIATIONS.md). On 12 November 2026 it was 479. The number must be below 500. That is the `maxResults` of every request that uses this query, and the most a search returns on the Scale plan. A list that is cut off at the ceiling is a ranking, and the point of these requests is a complete, fixed list.
2. **The criteria.** The five criteria in `pilot.yaml` ask of original studies what Box 2 of the reference review's protocol (Tannou et al., BMJ Open 2022;12:e054235) asked of reviews. Read them and edit them until you would defend them in the paper. To put no limit on the type of article, delete the first one.
3. Look at each request exactly as it will be sent:

       python scripts/01_run_batch.py --arm review_keyword_thorough --label pilot-0 --dry-run

4. When you are satisfied, delete the `draft: true` lines.

From here on, do not edit a request. Any edit changes the request's hash, and runs with different hashes are different arms.

## Step 5. First contact: one run of each kind

    python scripts/01_run_batch.py --arm search_semantic --runs 1 --label pilot-0
    python scripts/01_run_batch.py --arm search_keyword --runs 1 --label pilot-0
    python scripts/01_run_batch.py --arm review_keyword_fast --runs 1 --label pilot-0 --confirm-spend
    python scripts/02_build_tables.py

Check, and note the answers in `DEVIATIONS.md`:

- **Cost and time.** Open `data/derived/runs.csv`. `usage_pct_before` and `usage_pct_after` show what the review run used; `duration_s` shows how long it took. Multiply by the number of review runs in step 6 before you start it.
- **The ceiling.** If the semantic search returned exactly 500 papers, its list is cut off at the plan's ceiling. That is acceptable for this arm, but say so in the paper.
- **The control.** The keyword search should return the number of results you saw on PubMed in step 4, and `n_candidates` for the review run in `runs.csv` should be the same number. If either differs, find out why before going on.
- **The export layout.** Elicit's API reference does not describe the columns of its result files. The first real run, on 12 November 2026, showed them, and they are pinned in `pilot.yaml` under `x-export`: the decision is in `Screening judgement` (`Include` or `Exclude`), Elicit's score in `Relevance rating (0-5)`, and its paper id in `Paper ID`. If `02_build_tables.py` ever stops with a message about columns or unrecognised values, Elicit has changed the layout. Open the newest `exports/screen.csv`, find the new names, and update `x-export`. These settings tell the scripts how to read Elicit's files. They are not part of the request, so changing them does not change what is sent.

## Step 6. Three batches

*Note added on 12 November 2026: the first batch showed that Elicit replays an identical request. The probes below followed from that, and `pilot-B` and `pilot-C` are now run as described under "Later batches".*

Each batch sends every arm's request several times. Leave at least 12 hours between `pilot-A` and `pilot-B`, and run them at different times of day. Run `pilot-C` a week or more after `pilot-A`.

    python scripts/01_run_batch.py --arm search_semantic --runs 10 --label pilot-A
    python scripts/01_run_batch.py --arm search_keyword --runs 10 --label pilot-A
    python scripts/01_run_batch.py --arm review_keyword_thorough --runs 6 --label pilot-A --confirm-spend
    python scripts/01_run_batch.py --arm review_keyword_fast --runs 6 --label pilot-A --confirm-spend
    python scripts/01_run_batch.py --arm review_semantic_thorough --runs 6 --label pilot-A --confirm-spend

Repeat with `--label pilot-B`, and later with `--label pilot-C`.

That is 20 search calls and 18 review sessions per batch. If a batch stops early, the script says why. Run the same command again with the number of runs still missing; numbering continues where it stopped.

While a batch is running, do not use Elicit's web app on the same account. Its usage would be counted in the per-run cost.

After each batch:

    python scripts/02_build_tables.py
    git add data/manifest.jsonl data/derived
    git commit -m "Pilot batch A collected"

The commit records what was collected and when.

## Probes: does Elicit judge afresh?

Added on 12 November 2026. The first batches showed that an identical request gets an identical answer, down to the wording of Elicit's reasoning, and much faster the second time. Elicit appears to store its judgments and replay them. Repeating an identical request therefore says nothing about how stable a fresh judgment would be.

Three probe requests ask the same thing as `review_keyword_thorough` in text Elicit has not seen:

- `probe_punctuation`: the same words, with the final full stop of each criterion removed;
- `probe_reworded_1` and `probe_reworded_2`: the same meaning, with a few words in each criterion swapped for equivalents.

Run each twice. The first run shows whether Elicit judges afresh (it takes several minutes, as the first thorough run did). The second shows whether the new answer is then replayed.

    python scripts/01_run_batch.py --arm probe_punctuation --runs 2 --label probe --confirm-spend
    python scripts/01_run_batch.py --arm probe_reworded_1 --runs 2 --label probe --confirm-spend
    python scripts/01_run_batch.py --arm probe_reworded_2 --runs 2 --label probe --confirm-spend
    python scripts/02_build_tables.py

Then compare each probe with the original request:

    python scripts/04_compare_requests.py --a pilot-A:review_keyword_thorough --b probe:probe_punctuation
    python scripts/04_compare_requests.py --a pilot-A:review_keyword_thorough --b probe:probe_reworded_1
    python scripts/04_compare_requests.py --a pilot-A:review_keyword_thorough --b probe:probe_reworded_2

How to read the result. The punctuation probe changes no word, so any difference from the original is variation in Elicit's judgment alone. The reworded probes add the effect of equivalent wording. These are comparisons between different requests, so they are not REP in the paper's sense, which compares one request across two periods.

What the first round showed (12 November 2026). Each probe was judged afresh on its first run and replayed on its second. The four versions of the request (the original and the three probes) included 86, 84, 90 and 86 papers. Pair by pair, they shared between 62% and 72% of the papers either included (Jaccard index). The probe that changed no word was as far from the original as the reworded ones were. The full record is in [`DEVIATIONS.md`](DEVIATIONS.md).

### Second round: what makes Elicit judge afresh?

To measure fresh judgments in the main study, each run must be a request Elicit has not stored. This round finds out what its stored answers are attached to. Each probe is `review_keyword_thorough` with one thing changed:

| Probe | The one change |
|---|---|
| `probe_title` | a title is added to the request |
| `probe_details` | a line of protocol details is added |
| `probe_question` | the question loses its question mark |
| `probe_one_criterion` | one criterion of the five loses its final full stop |
| `probe_order` | the same five criteria, in the reverse order |

One run of each is enough:

    python scripts/01_run_batch.py --arm probe_title --runs 1 --label probe2 --confirm-spend
    python scripts/01_run_batch.py --arm probe_details --runs 1 --label probe2 --confirm-spend
    python scripts/01_run_batch.py --arm probe_question --runs 1 --label probe2 --confirm-spend
    python scripts/01_run_batch.py --arm probe_one_criterion --runs 1 --label probe2 --confirm-spend
    python scripts/01_run_batch.py --arm probe_order --runs 1 --label probe2 --confirm-spend
    python scripts/02_build_tables.py

A run that takes about two minutes was probably replayed. One that takes seven or eight was probably judged afresh. To check, compare a probe with the original cell by cell:

    python scripts/05_compare_cells.py --a pilot-A:review_keyword_thorough:1 --b probe2:probe_title:1

The table counts, for each column of the result file, the papers whose cell is exactly the same in both runs. A replay agrees in every cell. For `probe_one_criterion`, look at the four untouched criteria: if their reasoning is the same as the original's while the fifth differs, Elicit stores its judgments one criterion at a time.

What the second round showed (12 November 2026):

| Probe | Time | Compared with the original | Verdict |
|---|---|---|---|
| `probe_title` | 112 s | every cell the same | replayed |
| `probe_details` | 112 s | every cell the same | replayed |
| `probe_order` | 112 s | every cell the same | replayed |
| `probe_question` | 477 s | 42 of 2,850 reasoning texts the same | judged afresh |
| `probe_one_criterion` | 386 s | 43 of 2,850 reasoning texts the same | judged afresh, on all five criteria |

Elicit's stored answers appear to be attached to the exact text of the question together with the exact texts of the criteria, whatever their order. A title, a line of protocol details or a new order does not give a fresh judgment. One changed character in the question or in any criterion does.

### Later batches: does the replay last?

Because an identical request is replayed, sending it ten times adds nothing. `pilot-B` (the next day) and `pilot-C` (a week or more later) therefore send each request once, to see whether Elicit still returns its stored answer. This replaces the batch sizes in step 6.

Start with two runs:

    python scripts/01_run_batch.py --arm search_semantic --runs 1 --label pilot-B
    python scripts/01_run_batch.py --arm review_keyword_thorough --runs 1 --label pilot-B --confirm-spend

If the review run takes about two minutes, it was replayed. The other stored requests are then cheap to check as well:

    python scripts/01_run_batch.py --arm probe_punctuation --runs 1 --label pilot-B --confirm-spend
    python scripts/01_run_batch.py --arm probe_reworded_1 --runs 1 --label pilot-B --confirm-spend
    python scripts/01_run_batch.py --arm probe_reworded_2 --runs 1 --label pilot-B --confirm-spend
    python scripts/01_run_batch.py --arm probe_question --runs 1 --label pilot-B --confirm-spend
    python scripts/01_run_batch.py --arm probe_one_criterion --runs 1 --label pilot-B --confirm-spend

If the review run takes seven or eight minutes, Elicit no longer had the answer stored and judged afresh. Stop there, because each further run then costs a full screening. That run is still worth having: it is a second fresh judgment of a request whose text has not changed at all.

Either way, compare it with the first run cell by cell:

    python scripts/02_build_tables.py
    python scripts/05_compare_cells.py --a pilot-A:review_keyword_thorough:1 --b pilot-B:review_keyword_thorough:1

Or check every run of the batch in one go. For each run this finds the first result ever obtained for the same question and criteria and says whether the new result is a replay of it:

    python scripts/06_check_replays.py --label pilot-B

What `pilot-B` showed (13 November 2026): a day after `pilot-A`, the search was byte-identical and the screening request was replayed in 112 seconds, the same in every cell.

### Fresh batches: the study's primary measurement

Decided by the author on 13 November 2026:

- **The primary outcome is REP between fresh judgments.** Each run in a period is a request Elicit has not answered before. The identical request, sent again, is the secondary outcome.
- **Versions differ in final punctuation marks only.** A smaller set of reworded versions will serve as a check; it is not written yet.

The arm `fresh_marks` does this for the pilot's screening request. Every version keeps all the words and keeps or drops the final mark of the question and of each of the five criteria, which gives 64 versions. Their order is fixed by a seed in `pilot.yaml`. A batch takes the next versions in that order that have never been sent, under any label, so no version is ever used twice as a fresh judgment.

See which versions a batch would send, then send them:

    python scripts/01_run_batch.py --arm fresh_marks --runs 10 --label fresh-A --dry-run
    python scripts/01_run_batch.py --arm fresh_marks --runs 10 --label fresh-A --confirm-spend
    python scripts/02_build_tables.py
    python scripts/03_pilot_report.py --a fresh-A --arm fresh_marks

Ten fresh runs take about an hour and a half and use a little over half of a month's allowance on the Scale plan. Each run should take seven or eight minutes. A run that comes back in two was replayed, which would mean Elicit had seen that text before.

A week or more later, send ten new versions, and send the first ten again. (This second pilot batch was not run. On 14 November the author decided to go straight to the main study, which does the same thing for three questions.)

    python scripts/01_run_batch.py --arm fresh_marks --runs 10 --label fresh-B --confirm-spend
    python scripts/01_run_batch.py --arm fresh_marks --resend fresh-A --label fresh-A-again --confirm-spend
    python scripts/02_build_tables.py
    python scripts/03_pilot_report.py --a fresh-A --b fresh-B --arm fresh_marks
    python scripts/06_check_replays.py --label fresh-A-again

What to read:

- **In the report for `fresh-A` alone:** how much fresh judgments differ from one another (the mean pairwise Jaccard within the batch) and how many papers are included always, sometimes and never.
- **In the report for `fresh-A` against `fresh-B`:** REP, and the permutation p-value, which says whether the two batches differ by more than fresh judgments differ among themselves. The last table says how many runs per period the main study needs.
- **In the replay check:** whether the answers Elicit stored for `fresh-A` are still returned a week later.

## Step 7. Report

    python scripts/03_pilot_report.py --a pilot-A --b pilot-B
    python scripts/03_pilot_report.py --a pilot-A --b pilot-C

Reports are saved in `reports/`.

## Step 8. What to read in the report

**Run-to-run variation.** "Mean pairwise Jaccard within batch" is how alike two runs of the same request are. For the keyword search it should be 1. For the other arms it is the noise against which any change over time has to be judged.

**The check with nothing changed.** `pilot-A` and `pilot-B` are about a day apart, and Elicit is not expected to change in a day. The permutation p-value should therefore be unremarkable. If it is below 0.05, either Elicit did change that day, or runs made minutes apart resemble each other more than runs made a day apart. The second possibility matters for the design: it means each period's runs must be spread over several days.

**A first look at drift.** `pilot-A` against `pilot-C` shows whether a week is long enough to see change. It informs how far apart the main study's periods should be.

**How many runs.** The last table of each arm gives, for 5, 10, 20 and 30 runs per period, how often the test would detect two stylised changes. Choose the smallest number of runs at which the smaller change ("composition") is flagged at least 80% of the time, and check that the budget allows it.

**The fixed-candidate arms.** For `review_keyword_*`, the report states whether the search stage gathered the same candidates in every run. If it did, all variation in those arms comes from screening.

## Step 9. What the pilot settled

The pilot ended on 15 November 2026. The plan of the main study is in [`prereg/PREREGISTRATION.md`](../prereg/PREREGISTRATION.md), and its requests are in [`main.yaml`](main.yaml). What the pilot settled:

- **What is compared.** Fresh judgments. Elicit replays its stored answer to a question and criteria it has seen, so each run sends a version of the request that has never been sent. The request sent again is a secondary outcome.
- **Versions.** They keep every word and differ only in final punctuation marks.
- **The question mark.** Among the fourteen punctuation-only versions of question 1, the four without the question mark included 90 to 102 papers and the ten with it 82 to 92. Each batch of the main study therefore has as many versions with the question mark as without, and the test exchanges runs between periods only within those two groups.
- **Questions.** Three: the pilot's question, a question on hot spots policing, and a question on the PSA test. One fresh run of each new question was made on 15 November (`pilot-new`): 351 candidates and 28 included for policing, 342 candidates and 103 included for the PSA test.
- **Runs and periods.** Ten fresh runs for each question in each period, and two periods ten days apart. Each period is one session.
- **Reading the result files.** The columns pinned in `main.yaml`. A paper is identified by Elicit's "Paper ID".
- **Cost.** A fresh run of about 475 abstracts took 5 to 9 minutes and about 5% of a month's allowance on the Scale plan. A replay took about 2 minutes and used none.
