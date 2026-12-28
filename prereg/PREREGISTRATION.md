# Preregistration

> **About this file.** This is a copy of the plan as it is registered on OSF: <https://osf.io/k64wq>. OSF gives the date registered as 15 November 2026, 11:21 PM (US Eastern); the first run of the main study started on 16 November at 00:09. The registration on OSF is the authoritative version.
>
> The author copied the text from OSF on 27 November 2026. The headings are those of the OSF Preregistration form, and the wording of every box is unchanged. Only the layout differs: each line is set as its own paragraph, the three commands are set as code, and upload boxes without a file and metadata fields that are empty on OSF are left out.
>
> The file attached to the registration under "Study design", `main.yaml`, is [`protocol/main.yaml`](../protocol/main.yaml) in this repository. What was done differently from this plan, and what was added to it afterwards, is recorded in [`protocol/DEVIATIONS.md`](../protocol/DEVIATIONS.md).

**Title:** Testing a Similarity-Based Measure of Reproducibility for Automated Literature Screening Tools

## Overview

### Research questions or hypotheses

The study is a proof of concept. It makes no prediction about whether Elicit's screening will have changed in ten days, and it states no hypothesis. It asks four research questions.

RQ1. Do the fresh judgments of the two periods differ by more than the fresh judgments of one period differ among themselves?

RQ2. How does REP between single runs from the two periods differ from REP between the two batches of ten runs?

RQ3. How much do fresh judgments differ within a period?

RQ4. Does Elicit return its stored answer to a request that is sent again ten days later?

### Foreknowledge of data or evidence

Data does not yet exist. No part of the data that will be used for this analysis plan exists, and no part will be generated until after this plan is registered.

### Explanation of foreknowledge and managing unintended influences

No run of the main study exists at the time of registration. A pilot was run from November 12 to 15, 2026, to learn how Elicit's API behaves and to settle the design. Pilot runs are used in no analysis of this plan, and the versions they used are never sent again as fresh runs. They serve one purpose in the main study: each new run is compared with them to check that Elicit has not replayed one of their answers (see "Replay" under "Indices").

The pilot shaped the design in one further way. Among the fourteen pilot runs of review question 1 that differed only in final punctuation, the four that dropped the question mark included more papers (mean 95.5) than the ten that kept it (mean 87.8). For that reason each batch is balanced on the question mark, and the test shuffles runs only within the two groups.

## Research Design

### Study type

Other

### Intention for causal interpretation

No causal relationship inferred: This study is not intended to inform a causal relationship.

### Blinding of experimental treatments

No blinding is involved.

### Additional blinding during research or analysis

No data

### Study design

Three review questions:

1. What is the effectiveness of smart living environments in supporting ageing in place?

2. What is the effect of policing specific high-crime areas on overall crime?

3. What are the effects of screening for prostate cancer with the prostate-specific antigen (PSA) test, compared to no screening, in men with no prior diagnosis of prostate cancer?

Each review question is modeled on an existing review and is analyzed separately. The criteria were adapted from each source's eligibility criteria. The searches and the screening criteria for each question are in the attached file main.yaml.

Question 1 is the question that Bernard et al. (2025) put to Elicit, which they took from Tannou et al. (2023). The screening criteria are adapted from that review's protocol. In the pilot, the keyword search of PubMed returned 479 candidates for Elicit to screen.

Question 2 is adapted from the systematic review by Braga et al. (2019). In the pilot, the keyword search of Elicit's own index, limited to 2010 to 2020, returned 351 candidates.

Question 3 is adapted from the Cochrane review by Franco et al. (2026). In the pilot, the keyword search of PubMed returned 342 candidates.

Two periods: (A) November 16, 2026; (B) November 26, 2026.

- Dates are in US Eastern time; every run's start and end are stored in UTC. In each period the three questions are run one after the other, in the order 1, 2, 3: ten runs each, with 20 seconds between runs. A period's thirty runs take about three and a half hours. Period B is started at about the same time of day as period A, and the start times are reported. If period B cannot be run on November 26, it is run on the first later day on which it can be, and the gap is reported. After period B's ten new runs for each question, the thirty requests of period A are sent again, each once.

Runs: ten per question and period, through Elicit's API (version 2).

- One keyword search, then abstract screening at depth "thorough" against criteria typed into the request. Elicit's option to write the criteria itself is off. Full-text screening, data extraction and report generation are not requested. The output of a run is the set of papers that Elicit marks "Include".

Because Elicit appears to replay its stored answer to a question and criteria it has seen, each run sends a version of the request that has never been sent, so as to obtain a fresh judgment. All versions of a request have the same words. A version keeps or drops the final punctuation mark of the review question (its question mark) and of each criterion (its full stop). The versions of each question are put in a fixed order by a seeded hash, so nobody chooses which version is sent in which period. A batch of ten takes the next five unsent versions that keep the question mark and the next five that drop it.

All runs use one Elicit account (Scale plan) and version 2 of the API, on the same computer with the same code. For each question, the search, source, maximum number of results (500) and screening depth are the same in every run.

Attached file: main.yaml

### Randomization

No data

## Sampling

### Data collection procedures

Runs are made with scripts/01_run_batch.py and the configuration protocol/main.yaml:

    python scripts/01_run_batch.py --config protocol/main.yaml --arm q1_ageing   --runs 10 --label main-A --confirm-spend
    python scripts/01_run_batch.py --config protocol/main.yaml --arm q2_policing --runs 10 --label main-A --confirm-spend
    python scripts/01_run_batch.py --config protocol/main.yaml --arm q3_psa      --runs 10 --label main-A --confirm-spend

Period B uses the same three commands with the label main-B. Each command then sends ten versions that have never been sent, not those of period A. The requests of period A are then sent again with --resend main-A --label main-A-again in place of --runs 10 --label main-B.

For each run the script sends the request, waits for Elicit to report that the review is complete, and stores Elicit's replies and its two result files (the search results and the screening results) unmodified, with SHA-256 hashes, UTC timestamps, and Elicit's usage figures before and after. Every attempt, successful or not, is added to data/manifest.jsonl.

A run is completed when Elicit reports the review as completed and both result files have been stored.

A run is fresh when the question and criteria it sends have never been sent before, under any label, and its result is not a replay. After each batch, scripts/06_check_replays.py compares every run with every earlier run of the same search and reports any replay.

Any change to its product or models that Elicit announces between the two periods is noted with its date.

### Sample size

Ten completed fresh runs for each question in each period. This leads to 60 fresh runs (Q1: 10 A +10B; Q2: 10A + 10B; Q3: 10A + 10B).

In addition, the 30 requests of period A are each sent once more in period B.

### Sample size rationale

Ten runs for each question in each period is what the author's time and usage allowance permit. The study is a proof of concept, and the number was not chosen to guarantee that a change of a given size would be detected. What ten runs can show was checked by simulation, using the fourteen pilot runs of question 1. With ten runs per period, the test almost always detects a broad change, such as every paper's chance of inclusion falling by a fifth. For questions 2 and 3 there was one pilot run each, so what ten runs can show for them is not known.

### Starting and stopping rules

The number of runs is fixed in advance: ten for each question in each period. A run that fails or is excluded is replaced by a new run within 48 hours of the period's first run, with at most five replacements per question and period. Replacements keep the batch balanced on the question mark. If a question still has fewer than ten runs in a period, it is analysed with the runs it has; with fewer than five, it is described and not tested.

Collection never stops or continues because of what the results show.

## Variables

### Manipulated variables

- Review question (3 total)
- Period (two, ten days apart)
- The final punctuation of the request (the question mark of the review question and the full stop of each criterion) also varies from run to run, but only to obtain fresh judgments. It is not a factor of interest. These variables are only manipulated in order to obtain fresh judgments.

### Measured variables

For each run, the study records:

- The set of candidate papers: the papers in Elicit's search file.
- The set of included papers: the papers whose "Screening judgement" in Elicit's screening file is "Include". A candidate that the screening file does not list counts as not included. (In the pilot, the screening file did not list 4 of the 479 candidates for review question 1, 0 of the 351 for review question 2, and 1 of the 342 for review question 3.)
- For each screened paper: Elicit's answer to each criterion, its reasoning text for each criterion and for the overall judgement, and its relevance rating from 0 to 5.
- The version sent.
- The start and end times of the run, and how long it took.

### Indices

1) Paper identity: A paper is identified by its "Paper ID" in Elicit's result files. In the pilot every row of every search file and screening file carried one, and no file listed the same one twice. DOIs are not used, because the pilot found different records sharing a DOI in Elicit's data. As a check, the primary analysis is repeated treating records that share a DOI as the same paper.

2) Inclusion frequency: For paper i and period P, the share of P's fresh runs that include i.

3) Reproducibility measure: REP = Σ min(a_i, b_i) / Σ max(a_i, b_i), where a_i and b_i are the inclusion frequencies of paper i in periods A and B, and the sums run over all papers included at least once. REP = 1 if no run includes anything.

4) Decompositions of the gap between REP and 1 (i.e. 1 − REP): The gap is split in two ways. Write (x)⁺ for x when x is positive and 0 otherwise. Let L = Σ(a_i − b_i)⁺ be the inclusion lost, G = Σ(b_i − a_i)⁺ the inclusion gained, and D = Σ max(a_i, b_i). Inclusion lost and gained between the periods: L/D and G/D. Change in which papers are included and change in how many: 2·min(L, G)/D and |L − G|/D. Each pair sums to 1 − REP.

5) Agreement within a period: The mean Jaccard index over all pairs of fresh runs of the same question in the same period. The Jaccard index of two runs is the number of papers both include, divided by the number either includes.

6) Question-mark group: Each run belongs to one of two groups. Either its version keeps the question mark, or it drops it.

7) Replay: A run is a replay of an earlier run if its results are identical to that run's in every cell. A run that was meant to be fresh is treated as a replay if more than half of Elicit's reasoning texts in it are identical to those of one earlier run of the same search. In the pilot, a replay shared all of its reasoning texts with its original, and a fresh run shared about 2% at most.

## Analysis Plan

### Statistical models

RQ1. For each review question (1–3), REP is computed between the fresh runs of the two periods. To see whether it is lower than chance alone would produce, the runs are shuffled between the two periods and REP is recomputed for each shuffle. Every shuffle keeps, in each period, the same number of runs with and without the question mark. With five runs of each kind in each period there are 63,504 possible shuffles, and every one of them is used. (Where more than 99,999 shuffles are possible, as in the check that ignores the question mark, 99,999 chosen at random are used.) The p-value is the share of shuffles whose REP is at or below the observed REP. REP is reported next to the average REP of the shuffles, with the decompositions defined under "Indices".

RQ2. REP between two single runs is the Jaccard index of their sets of included papers. Its average over all pairs made of one run from each period is reported next to REP between the two batches of ten.

RQ3. For each question and period: the number of papers included per run, the agreement within the period, and the number of papers included at least once and by every run.

RQ4. For each request of period A that is sent again in period B: whether the result is identical to the period A result. A result that is not identical is a new judgment; it is reported separately and is not added to period B's runs.

Checks. The RQ1 analysis is repeated in three ways: on the papers that were candidates in every run, if the candidate lists differ; treating records that share a DOI as the same paper; and shuffling without regard to the question mark.

### Transformations

None.

### Inference criteria

The study is a proof of concept and draws only one inference from a test. For each review question, the two periods are said to differ if 5% or fewer of the shuffles give a REP at or below the observed one, after Holm's correction for the three review questions. Otherwise the periods are said not to be distinguishable, which is not the same as showing that nothing changed. Everything else in the study is description and uses no test.

### Data inclusion and exclusion

A run is left out of the analysis of fresh runs if it did not complete OR if Elicit screened fewer than 95% of the papers its search returned (a sign that the run was cut short, since in the pilot every run screened at least 99%) OR if it is a replay (see "Indices") OR if its request is not one of the registered versions.

No run is left out because of which papers it includes.

### Missing data

A question with fewer than ten fresh runs in a period is handled as described under "Stopping rule".

If Elicit no longer accepts the requests in period B, or if more than half of a period's runs for a question come back as replays, the test is not run for that review question and what happened is reported.

### Other planned analysis

No data

## Other

### Context and additional information

No data

## Metadata

### Contributors

Benjamin Santos Genta

### Description

From general purpose chatbots (e.g. ChatGPT and Claude) to more specific tools (e.g. Elicit), AI is increasingly used to search and screen the literature in systematic reviews. A major concern with the integration of these tools is that they threaten the repeatability (or reproducibility) of systematic reviews.

Previously published tests of the repeatability of such tools have mostly compared a few runs. The accompanying paper proposes a new way of measuring the repeatability of an AI search and screening tool – REP – that compares a batch of runs in one period with a batch of runs in another, whereas earlier tests compared one run with one run. REP is the weighted Jaccard index of the two periods’ inclusion frequencies.

The present study being preregistered shows how this measure can be used in practice. It will apply the measure to test Elicit, an increasingly common and marketed tool for systematic reviews. The aim is not a general verdict on whether Elicit is in fact reproducible or not. Rather, the paper aims to provide systematic reviewers with a method that they can apply themselves.

Pilot runs (November 12 –15, 2026) found three things that shape the design. First, Elicit seems to store its answer to a screening request. When the same question and criteria were sent again, Elicit returned the stored answer, identical in every cell, up to 25 hours later. Second, changing one character of the question or of one criterion made Elicit judge every paper afresh. Third, for one review question, fourteen requests that differed only in final punctuation marks included between 82 and 102 of 475 screened papers. Two of them shared, on average, 68% of the papers that either included.

The study sends three review questions from three different fields ten times in the first time period. Each of the ten requests is a version of the same request: every version has the same words, and versions differ only in final punctuation marks, so each gets a fresh judgment. In the second time period, it (i) sends ten further versions of each question that have never been sent, which differ from the first ten only in final punctuation marks; and (ii) sends the first period's requests again, to see whether Elicit still returns its stored answers.

The study compares the sets of included papers within and between the periods. It reports how much two runs agree, on the same day and ten days apart, and whether a repeated request returns the same papers. It also reports REP between the two periods. Because REP from ten runs falls below 1 even when nothing has changed, it is reported next to the value that chance alone produces.

### Registration Type

OSF Preregistration

### Registry

OSF Registries

### Associated project

<https://osf.io/8azp3>

### Date Created

Nov 15, 2026, 11:21 PM

### Date registered

Nov 15, 2026, 11:21 PM

### Subjects

- Social and Behavioral Sciences
- Computer Sciences
- Library and Information Science
- Information Literacy
- Science and Technology Studies
- Physical Sciences and Mathematics

### License

CC-BY Attribution-No Derivatives 4.0 International

### Citation (APA, as given by OSF)

Genta, B. S. (2026, November 16). Testing a Similarity-Based Measure of Reproducibility for Automated Literature Screening Tools. Retrieved from osf.io/k64wq
