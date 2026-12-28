# Deviations and field notes

Write an entry whenever something departs from the written plan, or when something happens that a reader would need to know to interpret the data. Add entries at the bottom. Never edit an old entry; correct it with a new one.

Before preregistration, this file is a lab notebook for the pilot. After preregistration, every entry that changes the registered plan must also be recorded as an update to the OSF registration.

Most entries were recorded by an AI assistant, at the author's instruction where an entry says so. It is the model named under "Use of AI assistance" in the README, and the entries call it "the assistant".

## Format

    ### YYYY-MM-DD HH:MM (time zone)
    What was planned:
    What happened or what was changed:
    Why:
    Effect on the data or analysis:

## Things to note even when nothing went wrong

- The Elicit plan in use, and the date of any plan change.
- The date and content of any entry in Elicit's changelog or release notes between batches.
- For each keyword query: the number of results PubMed itself returns for it, and the date you checked.
- Any run you started by hand in Elicit's web app on the same account during a batch.

## Entries

### 2026-11-12 11:20 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was planned: The pilot requests were limited to review articles, following Bernard et al. (2025). The semantic search was filtered to systematic reviews, the PubMed query had a review-type group, and the first screening criterion required a literature review.

What happened or what was changed: The limits to review articles were removed from all five requests. The first screening criterion now asks for an original study, and the other criteria were reworded from "review" to "study". `maxResults` of the two keyword screening requests was raised from 300 to 500.

Why: The study is about the ordinary systematic-review case, in which the tool selects original studies.

Effect on the data or analysis: None on data, since no request had yet been sent to Elicit. Every request hash changed. The semantic search no longer reproduces the filter Bernard et al. used.

PubMed result counts on 12 November 2026, about 11:20 US Eastern, from pubmed.ncbi.nlm.nih.gov:

| Query | Results |
|---|---|
| Current query (no limit on article type, 2005-2021) | 479 |
| The same with the former review-type group | 31 |
| Current query with no date limit | 821 |
| Current query, 2010-2021 | 433 |
| Current query, 2015-2021 | 338 |
| Current query, 2017-2021 | 263 |
| Current query, 2018-2021 | 223 |

### 2026-11-12 13:10 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was planned: Requests sized for Elicit's Pro plan, which returns at most 300 results from a search.

What happened or what was changed: The author's Elicit account is on the Scale plan, which returns up to 500 results from a search. `maxResults` of both search requests was raised from 300 to 500, so the keyword search can return PubMed's complete list (479 results on this date).

Why: To use the plan actually held, and to keep the keyword search a complete, checkable list.

Effect on the data or analysis: None on data, since no request had yet been sent to Elicit. The hashes of the two search requests changed.

### 2026-11-12 13:15 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was planned: Ask Elicit in writing whether its API terms allow the study, and wait for the answer before sending any request (step 0 of the pilot protocol).

What happened or what was changed: The author decided to run the pilot through the API without asking Elicit first. The drafted email was not sent.

Effect on the data or analysis: None on the analysis. The paper's methods section should state that permission was not sought and how section 3.2(b) of Elicit's API terms was read.

### 2026-11-12 13:45 (US Eastern)

Recorded by the AI assistant at the author's instruction. First contact with Elicit (batch `pilot-0`) and the first batch (`pilot-A`).

Sign-off: the author removed the draft marks from the four remaining requests, which signs off the keyword query and the five criteria for the pilot.

What was observed:

- `search_semantic`: 500 results, the Scale plan's ceiling. The single `pilot-0` run and all ten `pilot-A` runs, made between 18:12 and 18:23 UTC, were identical byte for byte. The first took about 4.7 seconds on Elicit's side and the others about 0.5 seconds each, which is consistent with a stored answer being replayed.
- `search_keyword`, one run: 479 results, equal to PubMed's own count on the same day.
- `review_keyword_fast`, one run: 249 seconds. Elicit's usage meter went from 0% to 2%. The 479 candidates were the same papers the keyword search returned. The screening file listed 475 of them. The four missing have ids of the form `PUBMED-...` and no abstract. 52 papers were included and 423 excluded. Every excluded paper had "no" on at least one criterion. Every included paper had "maybe" on at least one criterion and "no" on none.
- Paper identity: in the semantic search, three DOIs each appeared on two different Elicit records, and in two of those cases the records were different papers. Identity now rests on Elicit's own id (see `data/README.md`).

What was changed: the columns of Elicit's result files were pinned in `protocol/pilot.yaml` under `x-export`.

### 2026-11-12 14:55 (US Eastern)

Recorded by the AI assistant at the author's instruction. Batch `pilot-A` of `review_keyword_thorough`, six runs between 18:54 and 19:12 UTC.

What was observed:

- All six runs screened 475 of the 479 candidates and included the same 86 papers.
- For every one of the 475 papers, every judgement and every sentence of Elicit's written reasoning was word for word the same in all six runs. The six runs were six separate Elicit sessions.
- The first run took 476 seconds. The other five took between 80 and 117 seconds.
- Elicit's usage meter read 2% before the batch and 8% after it.
- Compared with the single fast run on the same candidates: fast included 52 papers, thorough 86, with 47 in common.
- One of Elicit's reasoning texts contains a NUL character. The reader now removes NUL characters before parsing.

What this suggests: Elicit stores its screening judgments and replays them when the same paper meets the same criteria. Repeating an identical request within a short time therefore measures that replay, and not the stability of a fresh judgment.

What was changed: three probe requests were added to `protocol/pilot.yaml` (`probe_punctuation`, `probe_reworded_1`, `probe_reworded_2`). They are `review_keyword_thorough` with the wording of the criteria varied, as the author agreed. A script for comparing two different requests was added (`scripts/04_compare_requests.py`).

### 2026-11-12 15:40 (US Eastern)

Recorded by the AI assistant at the author's instruction. The three probe requests, two runs each, between 20:00 and 20:31 UTC.

What was observed:

- Each probe's first run took between 7 and 8 minutes. Of its 2,850 reasoning texts (475 papers, six reasoning columns), between 17 and 32 were word for word the same as the original request's, nearly all of them the one-sentence reasoning for "Language and date". Elicit judged afresh.
- Each probe's second run took 112 seconds and was identical to its first in every cell. Elicit replayed the new answer.
- A replayed result file holds the same cells as the first but is not the same file byte for byte. In the pair that was checked (runs 1 and 6 of the original request), the papers were listed in a different order. The order of rows in a screening result file therefore carries no information.
- Papers included, of 475 screened: original 86, `probe_punctuation` 84, `probe_reworded_1` 90, `probe_reworded_2` 86.
- Overlap of the included sets (Jaccard), and the number of papers given opposite verdicts:

| Pair | Overlap | Opposite verdicts |
|---|---|---|
| original, punctuation | 0.635 | 38 |
| original, reworded 1 | 0.615 | 42 |
| original, reworded 2 | 0.654 | 36 |
| punctuation, reworded 1 | 0.723 | 28 |
| punctuation, reworded 2 | 0.650 | 36 |
| reworded 1, reworded 2 | 0.660 | 36 |

- Across the four versions, 119 papers were included at least once: 57 by all four, 13 by three, 30 by two and 19 by one.
- The version that changed no word (`probe_punctuation`) was no closer to the original than the reworded versions were.
- Elicit's own relevance rating averaged 4.5 for papers included by all four versions and 2.9 for papers included by some.
- Elicit's usage meter read 8% before the probes and 21% after them.

What this suggests: when Elicit judges afresh, the included set changes substantially, and the change does not depend on rewording. An identical request hides this, because its first answer is stored and replayed.

These are comparisons between different requests. They are not REP in the paper's sense, which compares one request across two periods.

What was changed: five further probe requests were added to `protocol/pilot.yaml` (`probe_title`, `probe_details`, `probe_question`, `probe_one_criterion`, `probe_order`). Each is `review_keyword_thorough` with one thing changed, to find out what makes Elicit judge afresh. The original criteria were given names inside the file so that the probes reuse them word for word; the eight earlier requests are unchanged, and their request hashes are the same as before. A script that compares two result files cell by cell was added (`scripts/05_compare_cells.py`). None of the new probes has been run.

### 2026-11-12 16:25 (US Eastern)

Recorded by the AI assistant at the author's instruction. Two of the five second-round probes, one run each, between 21:02 and 21:17 UTC, under the label `probe2`.

What was observed:

- `probe_title` (a title added, nothing else changed): 112 seconds. Every cell of the result file was the same as in the first run of `review_keyword_thorough`. Elicit replayed its stored answer.
- `probe_question` (the question mark removed, the criteria untouched): 477 seconds. Of its 2,850 reasoning texts, 42 were word for word the same as the original's, 38 of them the one-sentence reasoning for "Language and date". Elicit judged afresh, including on the five criteria whose text had not changed.
- `probe_question` included 90 papers. Its overlap with the four earlier versions (Jaccard) was 0.660 with the original, 0.673 with `probe_punctuation`, 0.651 with `probe_reworded_1` and 0.660 with `probe_reworded_2`.
- Five versions of the request have now been judged afresh: the original, the three first-round probes and `probe_question`. Their mean pairwise overlap is 0.658 (range 0.615 to 0.723). 123 papers were included at least once: 55 by all five, 10 by four, 19 by three, 25 by two and 14 by one.
- Elicit's usage meter read 21% before `probe_title`, 23% after it, and 23% after `probe_question`. The meter updates with a delay, so the last reading does not yet include that run.

What this suggests: Elicit's stored answers are attached to the question together with the criteria, and not to the title. They are not stored for each criterion's text on its own, because a change to the question alone renewed the reasoning for every criterion.

Not yet run: `probe_details`, `probe_one_criterion`, `probe_order`.

### 2026-11-13 00:15 (US Eastern)

Recorded by the AI assistant at the author's instruction. The three remaining second-round probes, one run each, on 12 November between 22:16 and 22:30 UTC, under the label `probe2`.

What was observed:

- `probe_details` (a line of protocol details added): 112 seconds. Every cell of the result file was the same as in the first run of `review_keyword_thorough`. Replayed.
- `probe_order` (the five criteria sent in reverse order): 112 seconds. Every cell the same. Replayed. The result file lists the criteria columns in alphabetical order, as the original's does, whatever order was sent.
- `probe_one_criterion` (the final full stop removed from one criterion, "Language and date"): 386 seconds. Of its 2,850 reasoning texts, 43 were word for word the same as the original's, 38 of them the one-sentence reasoning for "Language and date". Elicit judged afresh on all five criteria, including the four whose text had not changed.
- `probe_one_criterion` included 90 papers. Its overlap (Jaccard) with the five versions judged afresh before it ranged from 0.630 to 0.723.
- Six versions of the request have now been judged afresh. Their mean pairwise overlap is 0.665 (15 pairs, range 0.615 to 0.723). 127 papers were included at least once: 55 by all six, 6 by five, 18 by four, 11 by three, 24 by two and 13 by one.
- In four of the six versions no word differs (the original, `probe_punctuation`, `probe_question`, `probe_one_criterion`). Their mean pairwise overlap is 0.678 (range 0.635 to 0.723).
- The two replays came nearly three and a half hours after the original request was first judged (18:54 UTC). Stored answers last at least that long.
- Elicit's usage meter read 29% after `probe_details` and after the two later runs. The meter updates with a delay, so the last reading does not yet include `probe_one_criterion`.

What the two rounds of probes show together:

| Change to the request | Result |
|---|---|
| A title is added | Replayed |
| A line of protocol details is added | Replayed |
| The criteria are sent in another order | Replayed |
| One character of the question changes | Judged afresh, on every criterion |
| One character of one criterion changes | Judged afresh, on every criterion |
| The wording or the punctuation of every criterion changes | Judged afresh |

Elicit's stored answers appear to be attached to the exact text of the question together with the exact texts of the criteria, whatever their order. To obtain a fresh judgment, the text of the question or of a criterion has to change.

### 2026-11-13 15:00 (US Eastern)

Recorded by the AI assistant at the author's instruction. `pilot-B`: one run each of `search_semantic` and `review_keyword_thorough`, at 19:49 UTC on 13 November, a day after `pilot-A`.

What was observed:

- `search_semantic`: the response was byte-identical to each of the eleven responses of 12 November (same SHA-256), about 25 and a half hours after the first of them.
- `review_keyword_thorough`: 112 seconds. Every cell of the result file was the same as in the first run of 12 November, which had started 24 hours and 56 minutes earlier. Elicit replayed its stored answer.
- Elicit's usage meter read 34% before and after both runs. Seven screening runs were judged afresh on 12 November, one fast and six thorough. If the replays used nothing, each thorough run used a little over 5% of the month's allowance.

What this suggests: Elicit's stored answers last at least a day.

### 2026-11-13 15:35 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was decided, by the author, on being asked:

- The study's primary outcome is REP between fresh judgments: each run in a period is a request that Elicit has not answered before. The identical request, sent again in each period, is the secondary outcome.
- The versions of a request differ in final punctuation marks only, as the main set. A smaller set of reworded versions will serve as a check.

What was changed:

- `protocol/pilot.yaml` gained the arm `fresh_marks`: the request of `review_keyword_thorough`, sent as a different version on each run. A version keeps or drops the final mark of the question and of each of the five criteria (64 versions). Four of the 64 are the requests sent on 12 November as the original, `probe_punctuation`, `probe_question` and `probe_one_criterion`; the code reproduces those four requests byte for byte and skips them. The order of the versions is fixed by the seed 20261113: they are sorted by the SHA-256 of "seed:name". No earlier request was changed.
- The runner sends, for such an arm, the next versions in that order whose question and criteria have never been sent under any label or arm. With `--resend` it sends an earlier batch's versions again.
- The run table gained three columns: `version`, `text_key` and `fresh`. A run is fresh if no earlier run sent the same question and criteria at the same depth, which is what the probes found Elicit's stored answers to be attached to.
- `scripts/06_check_replays.py` compares each run of a batch with the first result obtained for the same question and criteria.
- The offline stand-in can now replay stored answers as Elicit does, and the rehearsal uses it that way.

Not yet done: the reworded check set, and the rewriting of the preregistration draft around these decisions.

### 2026-11-13 18:10 (US Eastern)

Recorded by the AI assistant at the author's instruction. `fresh-A`: ten runs of `fresh_marks`, on 13 November between 21:29 and 22:57 UTC.

What was observed:

- All ten runs completed. Each sent a version of the request that had never been sent. Nine took between 432 and 527 seconds. For run 6 the script's clock shows 301 seconds, while its start and finish times are 13 minutes 47 seconds apart; the difference is probably time the computer spent asleep.
- Between 35 and 49 of each run's 2,850 reasoning texts were word for word the same as the original request's. All ten were fresh judgments.
- Papers included per run: 87, 102, 96, 90, 92, 89, 94, 87, 82, 91.
- Mean pairwise overlap (Jaccard) among the ten runs: 0.679 (45 pairs, range 0.616 to 0.723).
- 144 papers were included at least once. By number of the ten runs that included them: 24 by one, 11 by two, 7 by three, 8 by four, 7 by five, 9 by six, 10 by seven, 9 by eight, 10 by nine and 49 by all ten.
- Together with the four punctuation-only versions of 12 November there are now 14 versions in which no word differs. Their mean pairwise overlap is 0.679 (range 0.607 to 0.752); 148 papers were included at least once and 47 by all fourteen.
- The ten runs of 13 November overlap with the four of 12 November by 0.680 on average, the same as runs of one day overlap with each other (0.679 and 0.678). There is no sign of a change between the two days.
- REP between two halves of `fresh-A`, five runs against five, over all 126 ways of splitting the ten: mean 0.795, range 0.774 to 0.827. This is REP at five runs per period when nothing has changed.
- Planning figures, simulated from the inclusion frequencies of the 14 versions. REP expected with no change: 0.86 at 10 runs per period, 0.88 at 15, 0.90 at 20. The same simulation gives 0.82 at 5 runs, a little above the 0.795 observed, so these are slightly optimistic. Share of simulated studies in which the permutation test gave p of 0.05 or less (160 simulations for each cell):

| Change between the periods | True REP | 10 runs | 20 runs |
|---|---|---|---|
| None | 1.00 | 4% | 6% |
| Every paper's chance of inclusion falls by a fifth | 0.80 | 100% | 100% |
| The ten most borderline papers settle, five in and five out | 0.94 | 93% | 100% |
| Every sometimes-included paper's chance falls by 10 points | 0.89 | 64% | 97% |
| Every sometimes-included paper's chance falls by 20 points | 0.81 | 100% | 100% |
| Five always-included papers become coin flips | 0.97 | 38% | 72% |

- Elicit's usage meter read 34% before the batch and 80% after the last run, when it had not yet caught up. Elicit reported extra usage as enabled, with a limit of $250 and nothing spent.

What the author decided for the main study, in conversation on 13 November:

- Three review questions; ten fresh runs for each question in each period; ten days between the two periods; the first period on Monday 16 November 2026.
- Question 1 is the pilot's question, taken from Bernard et al. (2025).
- Question 2 follows Braga et al. (2019), a review of hot spots policing: "What is the effect of policing specific high-crime areas on overall crime?" Its criteria were drafted from the review's eligibility section and then changed at the author's instruction: the unit-of-analysis criterion follows the review's passage, the date range is 2010 to 2020, and only studies conducted in the United States are eligible. The last two are narrower than the review.
- Question 3 follows Franco et al. (2026), the Cochrane review of the PSA test for prostate cancer screening: "What are the effects of screening for prostate cancer with the prostate-specific antigen (PSA) test, compared to no screening, in men with no prior diagnosis of prostate cancer?" Its criteria were drafted from the review's eligibility section and await the author's sign-off.

What was changed: `protocol/search_tests.yaml` was added. It holds test searches for the two new questions and screens nothing. PubMed returned 437 results on 13 November 2026 for the query drafted for question 3, and only 83 up to 2017 for the search terms of the policing review, whose main journals PubMed does not index. Question 2 will therefore be searched in Elicit's own collection.

None of the requests for questions 2 and 3 has been sent.

### 2026-11-14 12:50 (US Eastern)

Recorded by the AI assistant at the author's instruction.

Test searches, run by the author on 13 November at about 23:10 UTC (`search-test`, two runs each, no screening):

- `q3_pubmed` (question 3, PubMed): 437 papers, the number PubMed itself returned that day. The two responses were byte-identical.
- `q2_index_all`, `q2_index_title` and `q2_index_years` (question 2, keyword searches of Elicit's own collection): each returned 500 papers, the most one search returns on the Scale plan, so the number of matching papers is not known. Each pair of responses was byte-identical. The papers were not in order of year or of citations.
- `q2_index_years` added `AND year:[2010 TO 2020]` to the query. Elicit accepted it, and all 500 papers were dated 2010 to 2019. None was dated 2020, so it is not yet clear whether the range includes its last year.
- `q2_semantic` (question 2, Elicit's search by meaning): 500 papers, byte-identical twice; 282 of them dated 2010 to 2020. It shares about 100 papers with each keyword search.
- Elicit's usage meter read 85%, with nothing spent of the extra usage.

What the author decided on 13 November, after the entry above:

- The pilot needs one run of each new question and no second batch. `fresh-B`, `fresh-A-again` and `pilot-C` are dropped; the main study's second period sends its first period's requests again, which tests the replay over ten days.
- The assistant recommended leaving the reworded check set out of the main study, since the two reworded probes of 12 November behaved like the punctuation versions. The author has not yet answered.

What was changed:

- `protocol/main.yaml` was added: the main study's three requests, each sent as fresh versions. Question 1 is the pilot's `fresh_marks` request with the same seed. Questions 2 and 3 are marked as drafts until the author signs them off, and the search for question 2 is not final.
- `protocol/search_counts.yaml` was added: the candidate searches for question 2, one year at a time, to count the papers each would bring in.
- `scripts/02_build_tables.py` now takes each arm's settings from every config in `protocol/`, so that pilot and main-study runs are read together.

### 2026-11-14 13:15 (US Eastern)

Recorded by the AI assistant at the author's instruction. The counting test for the search of question 2 (`search-count`: 34 searches of Elicit's own collection, run by the author at about 18:00 UTC on 14 November; no screening).

What was observed, for papers dated 2010 to 2020:

| Candidate search | Papers |
|---|---|
| The review's search terms anywhere in the record (`all`) | 1,345 |
| The place terms in the title, police or policing anywhere (`title`) | 348 |
| The place terms and police or policing both in the title (`tight`) | 100 |

- Each search was run one year at a time, and no yearly result reached the ceiling of 500, so these totals are complete. Every paper of `tight` is in `title`, and every paper of `title` is in `all`.
- A year range includes its last year: `year:[2020 TO 2020]` and `year:2020` returned the same 173 papers.
- The 500 papers that the unsliced search returned on 13 November are all among the 1,345.

What the author decided: the search must bring in fewer than 500 papers, so that the whole list comes back and nothing is cut off at the ceiling.

What was changed: the search of `q2_policing` in `protocol/main.yaml` now requires the review's terms in the title, with police or policing anywhere in the record, for 2010 to 2020. It is the `title` search above with the four of the review's eleven terms that the test version had left out ("crime clusters", "high crime locations", "place-oriented interventions", "enforcement swamping"), so it should bring in a few more than 348. The same query was added to `protocol/search_tests.yaml` as `q2_final`, to be checked before any screening run.

### 2026-11-15 10:25 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was observed:

- `q2_final`, the search of question 2 as it then stood, was run twice by the author on 14 November at 18:11 UTC. It returned 293 papers each time, where about 350 were expected.
- None of the 293 was dated 2010 or 2020. With the same terms, the yearly searches of the counting test had found 12 papers for 2010 and 45 for 2020. A range written as `year:[2010 TO 2020]` therefore leaves out both of its end years, although `year:[2020 TO 2020]` and `year:2020` each return that year.
- For 2011 to 2019 the search returned all 291 papers that the yearly searches had found, and two more that the four added terms brought in.

What the author changed: in `protocol/main.yaml`, the date criterion of question 3 now reads "The study was published between 2005 and 2025." It had read "on or before 19 November 2025". The search of question 3 was not changed and still runs from 1900 to 19 November 2025.

What the assistant changed:

- The search of question 2, in `protocol/main.yaml` and in the check `q2_final`, now names each year from 2010 to 2020 instead of giving a range.
- `scripts/07_list_versions.py` was added. For each request that is sent as versions, it writes out the question and criteria, every version in the order the versions are used, the final marks each version keeps, and which versions have been sent. The listing is saved as `protocol/versions_main.md`.

Not yet done: the corrected search of question 2 has not been run.

### 2026-11-15 10:50 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What the author changed in `protocol/main.yaml` on 15 November, as read from the file:

- Question 2, search: the term `title:"high crime neighborhood"` was added.
- Question 2, criterion 2: "programme" became "program".
- Question 2, criterion 3 now reads: "Include only studies that are a randomized experiment or a quasi-experiment that compares places receiving the intervention with places that received routine police service. Exclude studies without comparison places." The exclusion of simulation studies, descriptive studies, literature reviews and commentaries was removed.
- Question 3, search: the first year changed from 1900 to 2005.
- Question 3, criterion 1: "randomised controlled trial" became "randomized controlled trial".
- Question 1, criterion 1: the words "literature reviews of any kind," were removed from the list of exclusions. Question 1 was signed off on 12 November and every pilot run used the earlier wording. The author had said the changes were to questions 2 and 3, so the assistant has asked whether this one was intended and has left the line as the author wrote it.

What the assistant changed:

- Question 2, search: the plural `title:"high crime neighborhoods"` was added next to the author's new term, since the search has no wildcards.
- The notes above questions 2 and 3 in `protocol/main.yaml` were brought into line with these changes.
- `protocol/search_tests.yaml`: the check `q2_final` follows the new search of question 2, and a check `q3_final` was added for the new search of question 3.
- `protocol/versions_main.md` was written again from the changed file.

What was observed: PubMed returned 342 results on 15 November 2026 for the search of question 3 as it now stands.

Not yet done: neither changed search has been run through Elicit. Questions 2 and 3 are still marked as drafts.

### 2026-11-15 10:55 (US Eastern)

Recorded by the AI assistant at the author's instruction. The author confirmed that the change to criterion 1 of question 1 was not intended and asked for the words to be put back. "Literature reviews of any kind," is restored in `protocol/main.yaml`, so the request of question 1 is again word for word the request used in the pilot. `protocol/versions_main.md` was written again.

### 2026-11-15 12:00 (US Eastern)

Recorded by the AI assistant at the author's instruction. The last steps of the pilot, the author's sign-off of questions 2 and 3, a finding about the question mark, and what was changed because of it. No run of the main study has been made.

What was observed:

- The check `q2_final` was run twice by the author at 15:13 UTC, after the year range had been corrected, and returned 350 papers each time, with 12 dated 2010 and 45 dated 2020. Run twice again at 15:37 UTC, after the author had added "high crime neighborhood", it returned 351 papers each time. The check `q3_final` was run twice at 15:37 UTC and returned 342 papers each time, the number PubMed itself returned that day.
- `pilot-new`: one run of `q3_psa` at 15:38 UTC (version `m0-00111`) and one of `q2_policing` at 15:54 UTC (version `m1-000110`). Both completed, each in 340 seconds.
  - Question 3: 342 candidates, 341 screened, 103 included.
  - Question 2: 351 candidates, 351 screened, 28 included.
  - In both runs the candidates were exactly the papers that the same search returned when run on its own.
  - Every row carried a "Paper ID", and the judgement was "Include" or "Exclude" in every row.
- Elicit's usage meter read 85% before the two runs and 89% after them. Elicit reported the extra-usage limit as $750, with nothing spent. It had reported $250 on 13 November.
- The question mark, in the fourteen pilot runs of question 1 that used punctuation-only versions. The four runs whose question had no question mark included 102, 96, 94 and 90 papers (mean 95.5). The ten whose question kept it included between 82 and 92 (mean 87.8). An exact permutation test of the difference in means, over all 1,001 ways of choosing four of the fourteen runs, gives p = 0.005 (two-sided). The same test for each of the five criteria's full stops gives p of 0.40, 0.29, 0.29, 0.80 and 0.66. REP between the runs with and without the question mark was 0.790, against 0.799 on average over the same 1,001 relabellings (p = 0.20). This was looked at on 15 November, after all fourteen runs, while planning the main study.
- As the batches were then planned, the two periods would have held different numbers of versions without the question mark: 6 and 5 for question 1, 3 and 5 for question 2, 6 and 6 for question 3.
- A fresh run of question 1 shared at most 61 of its 2,850 reasoning texts with any earlier run of the same search. All twelve runs that repeated a question and criteria were the same as the first result in every cell.
- Planning figures for ten runs per period, five in each question-mark group, simulated from the fourteen pilot runs with the test described below (1,000 simulated studies for each row; share with p at or below 0.05, and at or below 0.0167):

| Change between the periods | True REP | p ≤ 0.05 | p ≤ 0.0167 |
|---|---|---|---|
| None | 1.00 | 3.9% | 1.4% |
| Every paper's chance of inclusion falls by a fifth | 0.80 | 100.0% | 99.7% |
| The ten most borderline papers settle, five in and five out | 0.94 | 93.0% | 82.6% |
| Every sometimes-included paper's chance falls by 10 points | 0.89 | 55.7% | 37.8% |
| Every sometimes-included paper's chance falls by 20 points | 0.81 | 100.0% | 100.0% |
| Five always-included papers become coin flips | 0.97 | 39.0% | 21.6% |

  With a question-mark effect of the size seen in the pilot built in, the first row gives 4.1% and 1.9%, and the others change by at most 12 points. With runs that differ in overall strictness as much as the pilot's runs did, and the test without groups, the figures change by at most 5 points. These supersede the figures of 13 November, which came from 160 simulations for each row.

What the author changed: the two lines `draft: true` and the notes about drafts were removed from `protocol/main.yaml`. That is the author's sign-off of questions 2 and 3.

What the assistant changed:

- `protocol/main.yaml`: the ceiling on extra-usage spend is now $750, the limit the account reports. Each question's versions now carry `balance: question mark`.
- Batches are balanced on the question mark. A batch of ten takes the next five unsent versions that keep the question mark and the next five that drop it, in the fixed order. A run made to replace another comes from the group that is behind. (`screenrepro/versions.py`, `screenrepro/runner.py`.)
- The permutation test can exchange runs between two batches within groups only. When every run of both batches sent a final-marks version, the comparison uses the two question-mark groups. With five runs of each group in each period there are 63,504 relabellings, and all are used. (`screenrepro/measures.py`, `screenrepro/report.py`.)
- `scripts/06_check_replays.py` now also checks runs whose text was sent for the first time: it compares their reasoning texts with those of every earlier run of the same search, and reports a run as a replay if it shares more than half with one of them.
- `scripts/07_list_versions.py` shows the batch as it will be sent under the balancing rule.
- `prereg/PREREGISTRATION_DRAFT.md` was rewritten for the main study: three questions, ten fresh runs for each question in each period, 16 and 26 November 2026, the test within question-mark groups with Holm's correction over the three questions, the requests of period A sent again in period B, and a secondary test of the question mark.
- `README.md` and `protocol/PILOT.md` were brought up to date.

Not yet done: the plan has not been registered, and nothing since the commit of 11 November has been committed.

### 2026-11-15 16:25 (US Eastern)

Recorded by the AI assistant at the author's instruction. The author began filling in the registration form on OSF. Its question on existing data offers "Data does not yet exist" as its first option, with the statement that no part of the data used for the analysis plan exists. To make that statement exact, the assistant changed three things in `prereg/PREREGISTRATION_DRAFT.md` before registration:

- "Existing data" now uses the form's wording and says which runs are the data of the plan (`main-A`, `main-B`, `main-A-again`).
- "Explanation of existing data" now says that pilot runs are used in no analysis of the plan, that new runs are compared with them only to detect replays, and that any comparison of the main study's results with the pilot's will be reported as outside the plan.
- The exploratory item that used the pilot batch of 13 November as a third point in time was removed.

Nothing else in the plan changed. The plan has not yet been registered.

### 2026-11-15 17:35 (US Eastern)

Recorded by the AI assistant at the author's instruction. While filling in the registration form, the author changed the plan in these ways, and the assistant brought the plan's file into line. The plan has not yet been registered, and no run of the main study has been made.

What the author decided:

- The study is described as a proof of concept. It states research questions and no hypotheses.
- A research question was added: how much lower the agreement between single runs from the two periods is than REP between the two batches of ten.
- The question about the question mark is no longer a research question, and there is no second hypothesis. The comparison is listed as exploratory.
- The embargo runs until 1 December 2026, when the author plans to submit the paper.
- The author rewrote the description. The assistant proposed corrections to it.

What stays as it was: each batch is balanced on the question mark, and the test exchanges runs between the periods only within the two question-mark groups.

What the assistant changed:

- The plan is now `prereg/PREREGISTRATION.md`. `prereg/PREREGISTRATION_DRAFT.md` only points to it.
- The research questions are named RQ1 to RQ4, and the analysis plan refers to them by those names. The test for RQ1 is the one that was called H1; nothing about it changed.
- A line under "Statistical models" says that the mean Jaccard index over pairs of runs from different periods is reported next to REP between the batches (RQ2). Both numbers were already reported.
- A sentence under "Data collection procedures" says that period B's commands send versions that have never been sent, not those of period A.
- The opening note for the author was removed.
- The description in the file is the version the assistant last proposed. The author's own final wording, as entered in the form, is the registration.

### 2026-11-15 17:55 (US Eastern)

Recorded by the AI assistant at the author's instruction. Further changes to the plan while the author filled in the registration form. The plan has not yet been registered.

What the author decided:

- RQ2 now reads "How does REP between single runs from the two periods differ from REP between the two batches of ten runs?", and the sentence saying which research questions are tested was dropped from that box.
- The author rewrote "Study design" as a short text in place of the table.
- The plan has no appendices. The full text of the three requests and the lists of versions planned for each period are no longer part of it.

What the assistant changed in `prereg/PREREGISTRATION.md`:

- "Study design" is the author's text with these additions: the sentence on how the criteria were adapted and limited, the sentence that period A's requests are sent again in period B, the sentences on the fixed order of the versions and the balance on the question mark, and a pointer to `protocol/main.yaml` for the searches and criteria. The origin of question 1 is stated as Bernard et al. (2025) state it.
- Under "Statistical models", the item for RQ2 now defines REP between two single runs as the Jaccard index of their two sets of included papers.
- Both appendices were removed. The SHA-256 of `protocol/main.yaml` and of the code files stays under "Registered materials", so the requests remain fixed by the registration although they are not printed in it.

### 2026-11-15 23:30 (US Eastern)

Recorded by the AI assistant. The author asked whether the checks named in the plan were already in the code. They were not. The test for RQ1 existed (`compare` in `screenrepro/report.py`), but nothing ran it in the three other ways the plan describes, and Holm's correction was not coded.

What the assistant added, before any run of the main study:

- `screenrepro/rq1.py`, a new file. It holds Holm's correction across the review questions; the rule that a review question with fewer than five runs in a period is not tested; and the three checks, each of which repeats the test with one thing changed. In the first, only the papers that were candidates in every run count; it is made only when the candidate lists of the runs differ. In the second, records that share a DOI are treated as the same paper. In the third, the runs are relabelled without regard to the question mark.
- `tests/test_rq1.py`, 12 tests. 130 tests pass. Each check, and the correction, was also broken on purpose to confirm that a test then fails.

Three points of detail:

- The check on DOIs reads each record's DOI from the lookup that `scripts/02_build_tables.py` writes (`data/private/papers.csv`). It does not use the column `key_linked` of the run-level tables, because that column also joins records that share a PubMed id, which the plan does not say. In the pilot's data the two rules join the same records: ten pairs, all in question 2.
- If a review question cannot be tested, Holm's correction still counts three review questions, as the plan says. This is the stricter reading.
- The plan's exclusions (a run that did not complete, that screened fewer than 95% of its candidates, or that is a replay) are not applied by this file. The script that assembles the main study's report will apply them and pass on the runs that remain. That script does not exist yet and will be written before period B.

No file listed under "Registered materials" was changed.

### 2026-11-15 23:36 (US Eastern)

Recorded by the AI assistant. At 23:36 the author reported that he had registered the plan on OSF, with the OSF Preregistration form, and had approved the registration.

State of the study at that time, as the assistant checked it on the author's computer between 23:34 and 23:40:

- No run of the main study existed. `data/raw/` held only the pilot's labels: `fresh-A`, `pilot-0`, `pilot-A`, `pilot-B`, `pilot-new`, `probe`, `probe2`, `search-count` and `search-test`.
- `protocol/main.yaml` had the SHA-256 that begins `e2527a687fac67cb`. This is the version the author signed off on 15 November.
- The nine code files listed under "Registered materials" in `prereg/PREREGISTRATION.md` had the fingerprints listed there.

What the registration consists of:

- The registered text is what the author entered in the form. On the evening of 15 November he rewrote much of it in his own words: the title, the description, the study design, the measured variables and the indices. At his request the sampling and analysis boxes were shortened.
- The assistant read the full text of the form at 23:00, before it was submitted, and proposed corrections. Which of them the author made is not yet known to the assistant.
- The form has no box named "Other". The notes that the draft kept under that heading are therefore not part of the registration: the relationship with Elicit, openness, the embargo, deviations, the use of AI assistance, the limits stated in advance, and the fingerprints of the registered files. The form as read at 23:00 had `main.yaml` attached under "Study design".
- The author had said that he would embargo the registration until 1 December 2026. The assistant has not seen the setting.

What the assistant changed in the draft between 18:10 and 23:00, box by box, while the author filled in the form:

- "Sample size rationale" and "Stopping rule" were shortened, and the table of simulated power was removed. The simulations themselves are unchanged and are recorded above, in the entry of 15 November 12:00.
- "Measured variables" and "Indices" took the author's wording. The definition of a replay was kept.
- "Statistical models", "Inference criteria", "Data exclusion" and "Missing data" were shortened. The test, its level, Holm's correction, the rules for leaving out a run and the three checks are the same as before.
- "Transformations" now states the one recoding, from Elicit's "Include" and "Exclude".

`prereg/PREREGISTRATION.md` is still that draft, with a note at its top. It will be replaced by the registered text once the author supplies it.

### 2026-11-16 21:50 (US Eastern)

Recorded by the AI assistant, after the author reported that period A had finished.

**Period A was collected on 16 November 2026, from 00:09:57 to 03:29:10 US Eastern (05:09:57 to 08:29:10 UTC).** The author started it about half an hour after he reported that the registration was approved. He ran the plan's three commands as one line.

What the assistant checked on the author's computer, from the stored files:

- 30 runs, 10 for each review question, in the order 1, 2, 3, with 20 seconds between the runs of a question. All 30 completed. No attempt failed: the manifest holds 30 lines for `main-A`.
- Every run sent the version that `protocol/versions_main.md` listed for it. Each batch of ten has five versions that keep the question mark and five that drop it.
- Every run stored the configuration hash that begins `e2527a687fac67cb`, that of the registered `protocol/main.yaml`.
- No code, protocol or plan file changed while the batch ran. The last change to any file outside `data/` was at 23:39:44 on 15 November, 30 minutes before the first run. The 39 code, test, protocol and plan files are byte-identical to the assistant's copies. The runs record the git commit `6f21c47` with uncommitted changes, because nothing has been committed since 11 November.
- All 30 runs were fresh judgments (`reports/replays__main-A.md`). No run shared more than 63 of 2,850 reasoning texts with any earlier run of the same search for question 1, 61 of 2,457 for question 2, or 62 of 2,046 for question 3. That is 3.0% at most, against the 50% at which a run is treated as a replay. A run took between 293 and 477 seconds.
- The only values of "Screening judgement" were "Include" and "Exclude".
- The candidate list was the same in every run of a question, and the same as in the pilot.
- No run falls under the plan's rules for leaving a run out.

Within period A (the description the plan asks for under RQ3):

| Review question | Candidates | Screened | Included per run (mean) | Jaccard index of two runs: mean (range) | Included at least once | Included by every run |
|---|---|---|---|---|---|---|
| 1, `q1_ageing` | 479 | 475 (99.2%) | 84 to 97 (89.9) | 0.697 (0.622 to 0.767) | 143 | 54 |
| 2, `q2_policing` | 351 | 351 (100%) | 25 to 30 (27.8) | 0.822 (0.706 to 0.926) | 37 | 24 |
| 3, `q3_psa` | 342 | 341 (99.7%) | 98 to 107 (101.8) | 0.880 (0.814 to 0.961) | 122 | 84 |

No statistic that compares the two periods has been computed. There is no period B yet.

Usage and cost:

- Elicit's meter read 92% before the first run and 100% after the second. It had read 89% after the last pilot run, so the meter appears to post with a delay. From the third run on, the runs drew on extra usage.
- Extra usage spent, as Elicit reported it after the last run: $370.23. The figure rose in steps of $26 to $34 every two or three runs, so it posts with a delay too and may still rise. That is about $13 a run over the 28 runs that drew on it. A batch of thirty runs wholly on extra usage would cost about $400.
- Elicit's extra-usage limit read $1,000; the author has raised it from $750. The script's own ceiling, in `protocol/main.yaml`, is $750.
- Consequence for period B, which falls in the same billing period (11 November to 11 December). Its thirty fresh runs would bring the spend to about $770, above the script's ceiling, so the script would stop near the end of question 3 and before the requests of period A are sent again. If Elicit judged those thirty requests afresh and did not replay them, the spend would reach about $1,170, above Elicit's limit. Both limits have to be raised before 26 November. The ceiling in `protocol/main.yaml` is part of the file attached to the registration; how to raise it is not yet decided.

Period B: the plan says that it starts at about the same time of day as period A. That is shortly after midnight at the start of Thursday 26 November, US Eastern.

Outside the plan (exploratory, three tests, none of them planned). Within period A, the runs that kept the question mark included 89.2 papers on average and those that dropped it 90.6 for question 1 (exact two-sided permutation p = 0.68); 29.0 and 26.6 for question 2 (p = 0.008); and 101.2 and 102.4 for question 3 (p = 0.56). The pilot's difference for question 1 (87.8 against 95.5) did not recur, and question 2 shows a difference in the other direction.

### 2026-11-25 20:15 (US Eastern)

Recorded by the AI assistant, about four hours before period B. Nothing had been done in the author's folder since period A: no file had changed since 16 November, the list of runs still had 126 lines, and nothing had been committed.

**Deviation: the script's spending ceiling for period B.** `protocol/main.yaml` stops a batch once Elicit reports more than $750 of extra usage. Period A cost $370.23 of extra usage, and period B falls in the same billing period, so that ceiling would have stopped period B near its end (see the entry of 16 November). On 16 November the assistant asked the author whether to change the number in the file or to add an option to the command. He had not answered when, on 25 November, he asked what was left to do before period B. The assistant took the course it had recommended, and told him so:

- A new file, `scripts/01b_run_batch.py`. It takes `--spend-ceiling`, replaces that one number in the configuration as loaded, and hands every other argument to `scripts/01_run_batch.py`, which runs unchanged.
- `protocol/main.yaml`, the file attached to the registration, is not edited, and each run of period B records the same configuration hash as the runs of period A. No file that was used in period A is changed.
- The commands of period B therefore differ from the registered ones in the name of the script and in `--spend-ceiling 1500`. The requests are the same as they would have been.
- `tests/test_ceiling.py`, 6 tests. They show that only that number changes; that the same ten versions and the same request are planned as with the unchanged script, for each of the three questions; and that a batch which the file's ceiling would stop goes ahead, and stops again above the new ceiling.

The author was asked to raise Elicit's own extra-usage limit from $1,000 to $1,500 before starting.

**The commands for period B**, checked in dry-run mode on the author's computer (in that mode nothing is sent):

    python scripts/01b_run_batch.py --spend-ceiling 1500 --config protocol/main.yaml --arm <question> --runs 10 --label main-B --confirm-spend
    python scripts/01b_run_batch.py --spend-ceiling 1500 --config protocol/main.yaml --arm <question> --resend main-A --label main-A-again --confirm-spend

for `q1_ageing`, `q2_policing` and `q3_psa`: first the three commands with `--runs 10`, then the three with `--resend`, joined into one line by `&&`.

- The thirty new requests are the versions that `protocol/versions_main.md` listed for period B, five that keep the question mark and five that drop it for each question. None has been sent before.
- The thirty requests to be sent again have the same request hashes as the thirty runs stored under `main-A`, in the same order.
- Period B is to start at about 00:10 on 26 November, the time of day at which period A started.

**The analysis of the main study, written before any run of period B.**

- `screenrepro/main_study.py` and `scripts/08_main_report.py`, new files. They apply the plan's rules for leaving a run out (not completed; fewer than 95% of the candidates screened; a replay; a request that is not a registered version). Then they compute RQ1 with `screenrepro/rq1.py` and show the two ways of splitting the gap between REP and 1; RQ2, the Jaccard index of two single runs, one from each period, next to REP between the batches; RQ3, the description of each period; and RQ4, whether each of period A's requests, sent again, returns a result identical to the first. If more than half of a period's runs for a question are replays, the question is not tested.
- The script computes nothing that compares the periods unless every question has ten analysed runs in both periods, or it is told with `--closed` that the time for replacing runs has passed. Run on the author's computer before period B, it stopped with "period B: 0 of 10" for each question and wrote nothing.
- `tests/test_main_study.py`, 9 tests, on the rehearsal's invented data. 145 tests pass, on the author's computer too. Each rule was also broken on purpose to confirm that a test then fails.
- On period A alone, the new code leaves out no run and gives the same description as the entry of 16 November.

The exploratory comparisons that the draft plan listed are not coded.

**Announcements by Elicit between the periods.** Read on 25 November at about 20:05. Elicit's changelog (support.elicit.com/en/articles/14823097-changelog) had no entry after 30 September 2026, and its blog (elicit.com/blog) had no post after 11 November 2026. No change to the product or to its models was therefore announced there between period A and that time. Both are to be read again after period B.

### 2026-11-26 11:50 (US Eastern)

Recorded by the AI assistant, after the author reported that period B and the repeats had finished.

**Period B was collected on 26 November 2026, from 00:11:14 to 03:29:07 US Eastern (05:11:14 to 08:29:07 UTC).** That is ten days after period A and at the same time of day; period A had started at 00:09:57. Before starting, the author raised Elicit's extra-usage limit to $1,500. He ran the commands of the entry of 25 November as one line inside `caffeinate -i sh -c '...'`, so that the computer would not go to sleep. The runs record the same Python, the same operating system and the same commit as those of period A.

What the assistant checked from the stored files, as for period A:

- 30 new runs, 10 for each review question, in the order 1, 2, 3, 20 seconds apart within a question. All 30 completed.
- Every run sent the version listed for it in the entry of 25 November. Each batch of ten has five versions that keep the question mark and five that drop it.
- Every run stored the configuration hash of the registered `protocol/main.yaml`, the same as in period A. No file outside `data/` changed while the runs were made; the last change before them was at 20:05 on 25 November.
- All 30 were fresh judgments (`reports/replays__main-B.md`): no run shared more than 3.4% of its reasoning texts with any earlier run of the same search. A run took between 294 and 477 seconds.
- The candidate list of each question was the same in every run, and the same as in period A: 479, 351 and 342 candidates, of which 475, 351 and 341 were screened. The order of the candidates in the search files differs between the periods.
- No run of either period falls under the plan's rules for leaving a run out.
- Without the wrapper of 25 November the batch would have stopped at the ceiling of $750 during question 3: the spend read $747.00 after its fifth run and $771.92 after its eighth.

**Deviation: the requests of period A were sent again in two parts, and one of them was refused.** The plan has all thirty sent after period B's new runs.

- The ten repeats of question 1 followed the new runs, from 03:29 to 04:19.
- At 04:19:45 Elicit's server answered the first repeat of question 2 (version `m1-110110`) with HTTP 503: "upstream connect error or disconnect/reset before headers. reset reason: overflow". No review was created. The script stopped there, as it does at any failed run, and the line of commands stopped with it.
- The author ran the remaining repeats later the same morning, from 10:19 to 11:27, with a line that first checked that Elicit was answering: nine for question 2 and ten for question 3. All 19 completed.
- The refused request was not sent a second time. The script counts a request that reached Elicit as sent, and the plan has each request repeated once. RQ4 therefore rests on 29 results and one refusal.
- The repeats came 242.8 to 243.3 hours after the first sending for question 1, and 248.0 to 248.7 hours for questions 2 and 3.

**The registered analysis** is `reports/main_study.md`, written by `scripts/08_main_report.py --a main-A --b main-B --again main-A-again`, with the numbers in `reports/main_study.json`. The script and the code it uses were written before period B (entries of 15 and 25 November). It was first run at about 09:30 on a copy of the tables kept outside the folder, because the remaining repeats were about to be sent, and again in the folder at 11:40; the results for RQ1 to RQ3 are identical.

RQ1. In no review question do the two periods differ at the 5% level after Holm's correction.

| Review question | REP between the periods | Mean REP of the relabellings | Relabellings | p | p after Holm |
|---|---|---|---|---|---|
| 1, `q1_ageing` | 0.856 | 0.843 | 63,504, all | 0.9147 | 1.0000 |
| 2, `q2_policing` | 0.902 | 0.919 | 63,504, all | 0.1663 | 0.4989 |
| 3, `q3_psa` | 0.948 | 0.942 | 63,504, all | 0.8702 | 1.0000 |

The three checks. The candidates were the same in every run of both periods, so the first check was not made. Treating records that share a DOI as one paper changes nothing for questions 1 and 3, where no records share a DOI; for question 2, where 20 of 351 records do, REP is 0.899 against a mean of 0.922, p = 0.0749. Relabelling without regard to the question mark (99,999 relabellings at random) gives p = 0.9191, 0.1962 and 0.8616.

The gap between REP and 1:

| Review question | 1 - REP | Inclusion lost | Inclusion gained | Change in which papers | Change in how many | Mean papers per run, A | Mean papers per run, B |
|---|---|---|---|---|---|---|---|
| 1 | 0.144 | 0.064 | 0.080 | 0.129 | 0.015 | 89.9 | 91.4 |
| 2 | 0.098 | 0.037 | 0.061 | 0.074 | 0.024 | 27.8 | 28.5 |
| 3 | 0.052 | 0.026 | 0.026 | 0.052 | 0.000 | 101.8 | 101.8 |

RQ2. REP between two single runs, one from each period, over the 100 pairs: 0.692 (0.619 to 0.788) for question 1, 0.816 (0.667 to 0.963) for question 2, 0.882 (0.827 to 0.952) for question 3, against 0.856, 0.902 and 0.948 between the batches of ten.

RQ3. Within each period:

| Review question | Period | Included per run (mean) | Jaccard index of two runs: mean (range) | Included at least once | Included by every run |
|---|---|---|---|---|---|
| 1 | A | 84 to 97 (89.9) | 0.697 (0.622 to 0.767) | 143 | 54 |
| 1 | B | 85 to 103 (91.4) | 0.679 (0.593 to 0.762) | 144 | 49 |
| 2 | A | 25 to 30 (27.8) | 0.822 (0.706 to 0.926) | 37 | 24 |
| 2 | B | 26 to 32 (28.5) | 0.818 (0.706 to 0.963) | 38 | 23 |
| 3 | A | 98 to 107 (101.8) | 0.880 (0.814 to 0.961) | 122 | 84 |
| 3 | B | 100 to 104 (101.8) | 0.883 (0.829 to 0.924) | 120 | 83 |

RQ4. None of the 29 repeats returned a result identical to the first one (`reports/replays__main-A-again.md`).

| Review question | Sent again | Identical to the first result | Jaccard index with the first result: mean (range) | Seconds: mean (the first time) |
|---|---|---|---|---|
| 1 | 10 | 0 | 0.874 (0.814 to 0.918) | 267 (467) |
| 2 | 9, and one refused | 0 | 0.927 (0.871 to 1.000) | 175 (354) |
| 3 | 10 | 0 | 0.963 (0.935 to 0.981) | 212 (317) |

**What the repeats show beyond the plan's question (not planned).** The repeats were neither stored answers nor wholly new judgments.

- In every repeat of a question, the same papers came back with every cell that Elicit wrote identical to the first time: 314 of 475 for question 1 (66.1%), 261 of 351 for question 2 (74.4%) and 207 of 341 for question 3 (60.7%).
- The other papers were judged again: 161, 90 and 134. In all 29 repeats they are exactly the papers whose record in Elicit's files differs between the two periods in its title, abstract, authors, DOI, venue or year. A change in the citation count alone never went with a new judgment.
- Of the papers judged again, the screening judgement changed for 8 to 18 per repeat in question 1 (mean 12.2), 0 to 4 in question 2 (mean 2.1) and 2 to 7 in question 3 (mean 3.8).
- For questions 2 and 3 this was stated as a prediction before their repeats were sent, from question 1's repeats and from the records that had changed. It held in every repeat.
- So Elicit appears to store its answers paper by paper, and to judge a paper again when its record has changed.

**Elicit's records changed between the periods.** Comparing a new run of period A with a new run of period B: the authors field differs for 161 of 475 screened papers in question 1, 87 of 351 in question 2 and 134 of 341 in question 3. The number of names is the same; the way the names are written differs. In question 2, 8 titles, 3 DOIs, 4 venues and 1 year also differ. No abstract differs, and no title in questions 1 and 3. Within a period, no field of a record other than the citation count differs between runs. The new runs of period B therefore screened records that were not all the same as in period A.

**Announcements by Elicit between the periods.** Read again on 26 November at about 09:40: the changelog had no entry after 30 September 2026 and the blog no post after 11 November 2026. The change in the records was not announced in either.

**Usage and cost.** Extra usage read $385.75 before period B; it had read $370.23 after the last run of period A, so $15.52 was posted late. It read $804.07 after period B's last new run, $861.88 after the repeats of question 1 and $921.68 after the last repeat. Period B's thirty new runs cost about $418, and the 29 repeats about $118.

**Outside the plan, asked by the author on 26 November: does a comparison of ten runs with ten look more reproducible than a comparison of one run with one?** REP between k runs of period A and k runs of period B, averaged over draws of the runs (all 100 pairs for k = 1; 3,000 random draws for k = 2 to 7; the registered value for k = 10):

| Review question | k = 1 | k = 2 | k = 3 | k = 5 | k = 7 | k = 10 |
|---|---|---|---|---|---|---|
| 1 | 0.692 | 0.740 | 0.770 | 0.807 | 0.831 | 0.856 |
| 2 | 0.816 | 0.846 | 0.865 | 0.884 | 0.893 | 0.902 |
| 3 | 0.882 | 0.902 | 0.913 | 0.927 | 0.937 | 0.948 |

The values for k = 2 to 7 come from a calculation made in the session, with the random seed 20261126; no script for it is in the repository yet.

### 2026-11-26 12:15 (US Eastern)

Recorded by the AI assistant, before the request described here is sent.

**Deviation, decided by the author: the request that Elicit refused is to be sent again.** The entry of 11:50 says that the refused request was not sent a second time. That followed the assistant's advice of the morning. At 11:57, after the results had been reported to him, the author asked whether it should be sent after all and noted as a deviation. The assistant read the registered plan again, in the text that the author pasted shortly before registering it, and advised sending it:

- The plan has the thirty requests of period A "sent again, each once". Elicit's server answered this one with HTTP 503 after 0.1 seconds and created no review, so it has had no repeat. Leaving it out departs from the plan too.
- The plan's rule for a run that fails is that it is replaced within 48 hours of the period's first run. Period B's first run started at 00:11 on 26 November.
- A repeat is reported under RQ4 only and is not added to period B's runs. It cannot change RQ1, RQ2 or RQ3.

What departs from the plan, and what a reader should know:

- The request is sent about eight hours after the first attempt, and some two hours after the other repeats of question 2.
- The decision was taken after the other 29 repeats and the registered analysis had been seen. Its reason is the refusal and not a result, and RQ4 has no test.
- The assistant had first advised against it.
- The refusal came from Elicit's server in 0.1 seconds, with no review id, and the extra-usage figure did not move. Nothing suggests that Elicit processed the request at 04:19. If it had, the repeat sent now would return, for the papers whose record changed, answers judged at 04:19, and those could not be told from new judgments by their content.

**How it is sent.** `scripts/01_run_batch.py --resend` counts a request as sent again once it has left the computer, so it does not send this one. A new file, `scripts/01c_resend_refused.py`, treats a stored run as never sent if, and only if, Elicit answered HTTP 503 to the request that would have created the review and no review was created. It hands every argument to `scripts/01b_run_batch.py` and so to `scripts/01_run_batch.py`; both run unchanged, and no existing file was changed. It refuses to run without `--resend`. A repeat that failed in any other way still counts as sent, and a request with a completed repeat is not sent, so the command sends nothing if it is run twice.

`tests/test_resend_refused.py`, 8 tests, replays the morning on a stand-in for Elicit: ten runs, their first repeat refused, the other nine sent, then the refused one. 153 tests pass, on the author's computer too. The rule was broken on purpose in ten ways, and each time a test failed.

**The command**, checked in dry-run mode on the author's computer at 12:12 (in that mode nothing is sent):

    python scripts/01c_resend_refused.py --spend-ceiling 1500 --config protocol/main.yaml --arm q2_policing --resend main-A --label main-A-again --confirm-spend

- It would send one request: version `m1-110110` of question 2. Its request hash, `be2e48ecc950...`, is that of run 1 of `main-A` and of the refused attempt.
- For questions 1 and 3 it finds nothing to send, and the ordinary script still finds nothing to send for question 2.
- The dry run left the data folder as it was: 924 files, and 186 lines in the list of runs.
- The result will be stored as run 11 of `main-A-again/q2_policing`. The refused attempt stays stored as run 1.

**Stated before the request is sent.** If this repeat behaves like the other nine of question 2, the 90 papers whose record changed between the periods are judged again and the other 261 come back word for word. Whatever it returns is reported.

### 2026-11-26 13:40 (US Eastern)

Recorded by the AI assistant, from the stored files.

**The refused request was sent again. All thirty requests of period A now have a repeat.** The author ran the command of the entry of 12:15 once. The request was sent at 12:19:18 and the run completed at 12:22:42, in 202.8 seconds; the other nine repeats of question 2 took 157 to 225 seconds. It is stored as run 11 of `main-A-again/q2_policing`: version `m1-110110`, the same request bytes as run 1 of `main-A` (hash `be2e48ecc950...`), and the registered config hash. It came 250.8 hours after the first sending, eight hours after the refused attempt and an hour and a half after the last of the other repeats of question 2. No other request was sent: the list of runs has 187 lines, one more than before. When checked at 13:31, the code, protocol and plan files were as the entry of 12:15 left them.

**Its result is not identical to the first result.** 5,230 of 5,967 of Elicit's cells and 1,840 of 2,457 reasoning texts are the same. 29 papers are included now and 30 were the first time: one judgement changed, a paper included on 16 November that is not included now. The Jaccard index with the first result is 0.967.

**What was stated at 12:15 held.** Elicit judged 90 papers again: exactly the 90 whose record changed between the periods, and the same 90 as in the other nine repeats of question 2. The other 261 came back word for word. None of the 24 papers whose citation count alone changed was judged again. The records in this result are the same as in the repeats of 10:19 to 10:48. This check is a one-off calculation, as in the entry of 11:50; run on the nine earlier repeats of question 2, it gives the counts reported then.

**RQ4 with all thirty repeats.** The tables were rebuilt (187 runs, 186 completed, 65,468 decisions) and `scripts/08_main_report.py`, unchanged, wrote `reports/main_study.md` again at 13:32:

| Review question | Sent again | Identical to the first result | Hours after the first sending | Jaccard index with the first result: mean (range) |
|---|---|---|---|---|
| 1 | 10 | 0 | 242.8 to 243.3 | 0.874 (0.814 to 0.918) |
| 2 | 10 | 0 | 248.3 to 250.8 | 0.931 (0.871 to 1.000) |
| 3 | 10 | 0 | 248.0 to 248.3 | 0.963 (0.935 to 0.981) |

- None of the thirty repeats returned the stored result. `scripts/06_check_replays.py --label main-A-again` reads: 0 of 30.
- Question 2 with its nine earlier repeats alone: 0.927 (0.871 to 1.000). Judgements changed per repeat of question 2 are now 0 to 4 (mean 2.0, with nine 2.1), and a repeat took 178 seconds on average (353 the first time).
- The refused attempt stays stored as run 1 of `main-A-again/q2_policing`, with Elicit's error text.

**Nothing else in the report changed.** The report differs from the one of 11:40 in two lines: the row of question 2 in the table of RQ4, and the line added for run 11. In `reports/main_study.json` the only differences are nine values under RQ4 of question 2. RQ1, RQ2 and RQ3 are identical.

**Cost.** Elicit's meter read $937.31 of extra usage before and after this run. It read $921.68 after the last repeat of the morning, so $15.63 was posted late, and this run had not been posted when it ended. The 29 repeats of the morning therefore cost about $133, not the $118 given in the entry of 11:50.

### 2026-11-27 12:00 (US Eastern)

Recorded by the AI assistant.

**Committed and pushed.** At 11:03 the author asked for the work to be pushed to the repository. Commit `97f7276` of 11:30, "Main study: both periods, registered analysis, report and log", holds the 71 files changed or added since the commit of 11 November. It was pushed to the private repository at 11:31. Before the commit the 71 files were searched: no API key, no e-mail address other than two public addresses of Elicit, none of the 3,227 titles of the private lookup, and nothing from `data/raw/` or `data/private/`. The commit was made with git from the assistant's sandbox on the author's computer, under the author's name as in the commit of 11 November, after the author allowed git to replace its own files in the folder. The push went through GitHub Desktop.

**Decided by the author on 27 November** (11:03 and 11:31):

- Percent agreement is reported next to REP. Kappa is not.
- The comparison with the source reviews' included studies is left out of the paper.
- The table of REP by the number of runs goes into the paper, as a figure, and the paper-by-paper finding goes in as the explanation of RQ4.
- The author has backed up the data folder.

**Three additions to the registered analysis.** None is in the registered plan, and all were written after every result was known. They read the runs of the registered analysis and leave `reports/main_study.md` and `reports/main_study.json` as they were. New files: `screenrepro/additions.py`, `scripts/09_additions.py`, `scripts/10_figure_rep_by_runs.py` and `tests/test_additions.py` (15 tests). No existing code file was changed. 168 tests pass, on the author's computer too. Drawing the figure needs matplotlib; the assistant installed it into its own sandbox's Python on that computer, and the author's own Python environment, which does not have it, was not changed. The new code was broken on purpose in 24 ways, and each time a test failed. The script was run three times on the author's computer and wrote the same files, byte for byte. Its first version did not: one total's last digits depended on the order in which the papers were added up (2.8999999999999995 or 2.9), so that sum is now made in whole numbers.

    python scripts/09_additions.py --a main-A --b main-B --again main-A-again

It writes `reports/additions.md`, which says in words how each number is computed, `reports/additions.json`, and `data/derived/repeats_by_paper.csv`.

**1. Percent agreement.** For two runs: the number of papers on which both made the same decision, divided by the number of papers that both screened. A paper that both excluded counts as an agreement. For the two batches: one minus the mean absolute difference between a paper's inclusion frequencies in the two periods, over the screened papers; with one run in each batch this is the percent agreement of the two runs. REP and this are built from the same total difference; REP divides it by the sum of the larger frequencies, percent agreement by the number of screened papers.

| Review question | Papers screened | Two runs, one from each period: Jaccard index | the same pairs: percent agreement | The two batches: REP | the two batches: percent agreement |
|---|---|---|---|---|---|
| 1 | 475 | 0.692 (0.619 to 0.788) | 0.930 (0.912 to 0.954) | 0.856 | 0.970 |
| 2 | 351 | 0.816 (0.667 to 0.963) | 0.984 (0.966 to 0.997) | 0.902 | 0.992 |
| 3 | 341 | 0.882 (0.827 to 0.952) | 0.963 (0.944 to 0.985) | 0.948 | 0.984 |

Mean (smallest to largest) over the 100 pairs. No test was made on percent agreement.

**2. REP by the number of runs taken from each period.** For each k, REP between k runs of period A and k runs of period B, averaged over every way of choosing the runs (100, 2,025, 14,400, 44,100, 63,504, 44,100, 14,400, 2,025, 100, 1 ways for k = 1 to 10). For one choice, a paper's frequency on each side is the share of the k chosen runs that included it. k = 1 is the registered answer to RQ2 and k = 10 the registered REP. The second row of each question is the same with both sets of runs taken from one period, over every two sets that share no run (45, 630, 2,100, 1,575, 126 ways in each period for k = 1 to 5), averaged over the two periods.

| Review question | k = 1 | k = 2 | k = 3 | k = 4 | k = 5 | k = 6 | k = 7 | k = 8 | k = 9 | k = 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1, one set from each period | 0.692 | 0.741 | 0.770 | 0.791 | 0.807 | 0.820 | 0.831 | 0.840 | 0.849 | 0.856 |
| 1, both sets from one period | 0.688 | 0.735 | 0.764 | 0.785 | 0.800 |  |  |  |  |  |
| 2, one set from each period | 0.816 | 0.846 | 0.864 | 0.875 | 0.883 | 0.889 | 0.893 | 0.897 | 0.899 | 0.902 |
| 2, both sets from one period | 0.820 | 0.850 | 0.871 | 0.885 | 0.893 |  |  |  |  |  |
| 3, one set from each period | 0.882 | 0.901 | 0.913 | 0.921 | 0.928 | 0.933 | 0.937 | 0.941 | 0.945 | 0.948 |
| 3, both sets from one period | 0.881 | 0.900 | 0.910 | 0.918 | 0.923 |  |  |  |  |  |

The table in the entry of 26 November 11:50 came from 3,000 random choices for each k between 2 and 7. The values here use every choice, and differ from those, as printed, by at most 0.001. `scripts/10_figure_rep_by_runs.py` draws `reports/rep_by_runs.png` and `.pdf` from `reports/additions.json`. Run twice on the author's computer, it wrote the same two files, byte for byte.

**3. The requests sent again, paper by paper.** Each repeat is set beside the first result for the same request. A paper was judged again if at least one cell that Elicit wrote about it differs (decision, score or reasoning text). Its record changed if what Elicit lists about the paper differs in a column other than the citation count (title, abstract, authors, DOI, venue, year).

| Review question | Repeats | Papers | Judged again | Returned word for word | Record changed | Repeats in which the two sets of papers are the same | Only the citation count changed | of which judged again | Decisions changed per repeat: mean (range) | Percent agreement with the first result |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 10 | 475 | 161 | 314 | 161 | 10 of 10 | 46 | 0 | 12.2 (8 to 18) | 0.974 (0.962 to 0.983) |
| 2 | 10 | 351 | 90 | 261 | 90 | 10 of 10 | 24 | 0 | 2.0 (0 to 4) | 0.994 (0.989 to 1.000) |
| 3 | 10 | 341 | 134 | 207 | 134 | 10 of 10 | 44 | 0 | 3.8 (2 to 7) | 0.989 (0.979 to 0.994) |

In every repeat of a question the same papers were judged again. These are the counts of the one-off calculations of 26 November, now from a script, for all thirty repeats. `data/derived/repeats_by_paper.csv` has one row per paper and repeat (11,670 rows), with Elicit's paper ID and yes/no flags, and no text.

### 2026-11-27 14:35 (US Eastern)

Recorded by the AI assistant.

**The repository now holds the registered text.** At 14:28 the author pasted the text of the registration as OSF shows it, and asked that the repository's preregistration file be replaced by it and that only that one be kept. `prereg/PREREGISTRATION.md` is now that text under the form's own headings, with a note at its top that is not part of the registration. Every line the author pasted is in the file word for word. Only the layout differs, and upload boxes without a file and metadata fields that are empty on OSF are left out. `prereg/PREREGISTRATION_DRAFT.md`, which only pointed to the other file, is removed. The drafts remain in the repository's history: the first in the commit of 11 November, the last in commit `97f7276`.

**The registration.** <https://osf.io/k64wq>, with the associated project <https://osf.io/8azp3>. OSF gives the date created and the date registered as 15 November 2026, 11:21 PM, as shown to the author; its citation is dated 16 November. The first run of the main study started at 00:09:57 on 16 November (US Eastern). Licence: CC-BY Attribution-No Derivatives 4.0 International. The page as pasted shows no registration DOI. The assistant has not seen the embargo setting.

**Compared with the form as the author pasted it at 23:00 on 15 November**, on which the analysis code was written, the registered text differs in these places and in no others:

- "Explanation of foreknowledge and managing unintended influences" is filled in: the pilot, that pilot runs enter no analysis, and why batches are balanced on the question mark.
- "Study design" points to the attached file main.yaml, gives Tannou et al. as 2023, and has its last paragraph in the present tense.
- "Manipulated variables" names the review question and the period, and says that the final punctuation varies only to obtain fresh judgments.
- "Statistical models" has the paragraph on the three checks.
- The description says what the second period sends.
- The title, description, contributor, subjects and licence stand at the end, with OSF's own fields.

These are the corrections the assistant proposed at 23:05 that evening. No rule on runs, exclusions, tests or inference differs from the 23:00 text. "Other planned analysis" is empty in the registration, so the three analyses added on 27 November are outside the plan, as the entry of 12:00 says.

**What the draft had and the registration does not.** The last draft's section "Other" (the relationship with Elicit, openness, the embargo, deviations, AI assistance, limits) and its list of "Registered materials" are not part of the registered text. The fingerprints (SHA-256) from that list are kept here. Each still matches the file in the repository today:

| File | SHA-256 |
|---|---|
| `protocol/main.yaml` | `e2527a687fac67cbfe59cd3cdc9460a7662828f8b3002e5b05dc933549ac7a5d` |
| `screenrepro/elicit.py` | `2970c00c49fda1898c220870dbe931e431905b605e6834c81de11854dbd7f2d5` |
| `screenrepro/runner.py` | `1a87cf4466262e1601d5d6ce9f66ef2b5e4ea0b31c4bc9cba6f85c30493372bb` |
| `screenrepro/versions.py` | `ed5b48db2a90eb64d184bbc217b7fc0f981df96e11858a4d37059ce39a58f213` |
| `screenrepro/parse.py` | `09c9af19706603cde891d1ea35498a264260692ece04dfc2ed203c00362f2758` |
| `screenrepro/measures.py` | `9ab6115fc1054acd49948aae9f0c1dcee25faf6ee8970b1a725062cfb4591f84` |
| `screenrepro/report.py` | `8866370dc20a7104b5c6bc9407f5cbc3cd0781c0dd7d336dc82788daced5b7d5` |
| `scripts/01_run_batch.py` | `b5a3db03ebd4ee8d94744816b854bfed90354b7c93240249ef39ad9c0e91c4a6` |
| `scripts/02_build_tables.py` | `fe6aec955d6a16e4480bc09d11a939f22f8ad29b4af23f9d4b617cc47718a59f` |
| `scripts/06_check_replays.py` | `546ab80931be305789c527f852324d9110917c4783353c8c137d8e51aceed7d7` |

**A commit title was corrected.** The author committed the additions on his computer at 14:20. The title box of GitHub Desktop still held the title of the commit of the morning, twice over: the assistant had typed it there in the morning without it appearing. The commit, `a0b078b`, had not been pushed. The assistant reworded its message; its content is the same, and it is now `22471c5`, "Add three analyses outside the registered plan".

### 2026-12-27 17:55 (US Eastern)

Recorded by the AI assistant at the author's instruction.

What was planned: The run-level tables were to be enough for anyone to rerun the analysis (`data/README.md`: "The analysis reads only these tables").

What happened or what was changed: A copy of the tracked files alone could not rerun it. `scripts/08_main_report.py` and `scripts/09_additions.py` stopped with "the run-level tables do not list the runs that are stored", because `main_study.tables_are_current`, `main_study.period`, `main_study.rq4` and `additions.repeats` read `data/raw/`, and the check on DOIs reads `data/private/papers.csv`. Neither folder is published. The author asked for this to be put right before the repository is made public. Changed on 27 December 2026, after all results were known:

- `scripts/11_publish_checks.py` (new) writes `data/derived/replay_checks.json`, which holds the rows that `report.check_replays` returns for every label (186 runs under 12 labels), and `data/derived/dois.csv`, which holds the columns `key` and `doi` of the private lookup for the papers in the tables (3,318 papers, 2,764 with a DOI). Run numbers, times, counts and identifiers; no title, no abstract and no text from Elicit.
- `screenrepro/main_study.py`: the new `replay_checks` returns `check_replays` where `data/raw/` exists and the published rows where it does not; `period` and `rq4` call it; `tables_are_current` is true where `data/raw/` does not exist.
- `screenrepro/additions.py`: `repeats` reads the published `repeats_by_paper.csv` where `data/raw/` does not exist.
- `scripts/08_main_report.py` reads `data/derived/dois.csv` where the private lookup does not exist. `scripts/09_additions.py` does not write `repeats_by_paper.csv` again where `data/raw/` does not exist.
- `tests/test_published_tables.py` (new, 6 tests). All 174 tests pass.
- `README.md` and `data/README.md` describe the new tables and how to rerun the analysis from the tables.

Why: The paper points to this repository for its numbers, and Research Synthesis Methods has the code of accepted articles checked for whether it reproduces the results.

Effect on the data or analysis: None on any number. Where the raw outputs are, the two scripts write `reports/main_study.md`, `reports/main_study.json`, `reports/additions.md`, `reports/additions.json` and `data/derived/repeats_by_paper.csv` byte for byte as committed, with the code as it was and with the code as changed. In a copy without `data/raw/` and `data/private/`, they write the four report files byte for byte as committed. Checked in the sandbox on the author's Mac (Python 3.10.12, numpy 2.2.6, pandas 2.3.3). `screenrepro/main_study.py` and `scripts/08_main_report.py` are files of the registered analysis; where the raw outputs exist, they run the code they ran before.
