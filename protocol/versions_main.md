# Versions of the requests in `main.yaml`

Each run sends one version. Every version has the same words. A version differs from the others only in whether the question and each criterion keep their final punctuation mark.

A batch takes versions that have never been sent, in the order below. With `--runs 10`, a batch sends 10 of them, once each. Where a question is balanced on the question mark, half of a batch's versions keep the question mark and half drop it: the batch takes the next ones of each kind, so it can pass over a row and come back to it in a later batch.

## `q1_ageing`

**Question.** What is the effectiveness of smart living environments in supporting ageing in place?

**Criteria.**

1. **Original study.** Include original studies that report data collected from or about human participants, whatever the design (for example randomised trials, non-randomised comparisons, cohort studies, before-and-after studies, pilot and feasibility studies, qualitative studies). Exclude literature reviews of any kind, study protocols, editorials, commentaries, and technical papers that report no data from participants.
2. **Older adults living at home.** The study concerns adults aged 65 or over who live in their own homes in the community. Exclude studies conducted only in nursing homes, hospitals or other care institutions.
3. **Unobtrusive smart living environment.** The study evaluates sensor-based home technology that monitors everyday behaviour without the person having to wear or operate a device, and that shares information with the person or with caregivers. Exclude studies of wearables, smartphones or camera-based systems only, and studies limited to medical monitoring of one disease such as diabetes or cardiovascular disease.
4. **Assesses effectiveness.** The study assesses how effective the technology is in supporting older adults to remain at home, through health, functional, safety or caregiver outcomes. Exclude studies that address only acceptability or ethics.
5. **Language and date.** The study is written in English or French and was published between 2005 and 2021.

**The 64 versions, in the order they are used.** "yes" means the final mark is kept, "no" that it is dropped. Each batch is balanced on the question mark.

| # | Version | Question mark | Criterion 1 | Criterion 2 | Criterion 3 | Criterion 4 | Criterion 5 | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `m1-01000` | yes | no | yes | no | no | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 1) |
| 2 | `m0-11100` | no | yes | yes | yes | no | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 2) |
| 3 | `m0-10011` | no | yes | no | no | yes | yes | sent 2026-11-13 (`fresh-A/fresh_marks` run 3) |
| 4 | `m1-00011` | yes | no | no | no | yes | yes | sent 2026-11-13 (`fresh-A/fresh_marks` run 4) |
| 5 | `m1-11000` | yes | yes | yes | no | no | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 5) |
| 6 | `m1-00110` | yes | no | no | yes | yes | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 6) |
| 7 | `m0-01110` | no | no | yes | yes | yes | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 7) |
| 8 | `m1-00010` | yes | no | no | no | yes | no | sent 2026-11-13 (`fresh-A/fresh_marks` run 8) |
| 9 | `m1-10001` | yes | yes | no | no | no | yes | sent 2026-11-13 (`fresh-A/fresh_marks` run 9) |
| 10 | `m1-10011` | yes | yes | no | no | yes | yes | sent 2026-11-13 (`fresh-A/fresh_marks` run 10) |
| 11 | `m1-10110` | yes | yes | no | yes | yes | no | next batch, run 1 |
| 12 | `m1-01010` | yes | no | yes | no | yes | no | next batch, run 2 |
| 13 | `m0-00010` | no | no | no | no | yes | no | next batch, run 3 |
| 14 | `m0-01100` | no | no | yes | yes | no | no | next batch, run 4 |
| 15 | `m1-00100` | yes | no | no | yes | no | no | next batch, run 5 |
| 16 | `m0-01101` | no | no | yes | yes | no | yes | next batch, run 6 |
| 17 | `m0-00000` | no | no | no | no | no | no | next batch, run 7 |
| 18 | `m0-10110` | no | yes | no | yes | yes | no | next batch, run 8 |
| 19 | `m0-10100` | no | yes | no | yes | no | no |  |
| 20 | `m1-00101` | yes | no | no | yes | no | yes | next batch, run 9 |
| 21 | `m1-11110` | yes | yes | yes | yes | yes | no | sent 2026-11-12 (`probe2/probe_one_criterion` run 1) |
| 22 | `m1-01011` | yes | no | yes | no | yes | yes | next batch, run 10 |
| 23 | `m1-11101` | yes | yes | yes | yes | no | yes |  |
| 24 | `m0-10010` | no | yes | no | no | yes | no |  |
| 25 | `m1-00111` | yes | no | no | yes | yes | yes |  |
| 26 | `m1-00000` | yes | no | no | no | no | no | sent 2026-11-12 (`probe/probe_punctuation` run 1) |
| 27 | `m0-00111` | no | no | no | yes | yes | yes |  |
| 28 | `m0-00001` | no | no | no | no | no | yes |  |
| 29 | `m0-00110` | no | no | no | yes | yes | no |  |
| 30 | `m1-11010` | yes | yes | yes | no | yes | no |  |
| 31 | `m0-01000` | no | no | yes | no | no | no |  |
| 32 | `m1-10111` | yes | yes | no | yes | yes | yes |  |
| 33 | `m0-11111` | no | yes | yes | yes | yes | yes | sent 2026-11-12 (`probe2/probe_question` run 1) |
| 34 | `m0-00101` | no | no | no | yes | no | yes |  |
| 35 | `m0-11101` | no | yes | yes | yes | no | yes |  |
| 36 | `m1-01110` | yes | no | yes | yes | yes | no |  |
| 37 | `m0-01010` | no | no | yes | no | yes | no |  |
| 38 | `m0-11011` | no | yes | yes | no | yes | yes |  |
| 39 | `m0-11010` | no | yes | yes | no | yes | no |  |
| 40 | `m1-10000` | yes | yes | no | no | no | no |  |
| 41 | `m0-10001` | no | yes | no | no | no | yes |  |
| 42 | `m0-10111` | no | yes | no | yes | yes | yes |  |
| 43 | `m1-10101` | yes | yes | no | yes | no | yes |  |
| 44 | `m1-10010` | yes | yes | no | no | yes | no |  |
| 45 | `m1-11001` | yes | yes | yes | no | no | yes |  |
| 46 | `m1-00001` | yes | no | no | no | no | yes |  |
| 47 | `m0-10000` | no | yes | no | no | no | no |  |
| 48 | `m1-01101` | yes | no | yes | yes | no | yes |  |
| 49 | `m0-11000` | no | yes | yes | no | no | no |  |
| 50 | `m0-00011` | no | no | no | no | yes | yes |  |
| 51 | `m0-11001` | no | yes | yes | no | no | yes |  |
| 52 | `m1-11100` | yes | yes | yes | yes | no | no |  |
| 53 | `m0-01111` | no | no | yes | yes | yes | yes |  |
| 54 | `m1-11011` | yes | yes | yes | no | yes | yes |  |
| 55 | `m1-11111` | yes | yes | yes | yes | yes | yes | sent 2026-11-12 (`pilot-A/review_keyword_thorough` run 1) |
| 56 | `m1-01111` | yes | no | yes | yes | yes | yes |  |
| 57 | `m0-10101` | no | yes | no | yes | no | yes |  |
| 58 | `m1-01100` | yes | no | yes | yes | no | no |  |
| 59 | `m0-11110` | no | yes | yes | yes | yes | no |  |
| 60 | `m0-01001` | no | no | yes | no | no | yes |  |
| 61 | `m0-00100` | no | no | no | yes | no | no |  |
| 62 | `m1-10100` | yes | yes | no | yes | no | no |  |
| 63 | `m0-01011` | no | no | yes | no | yes | yes |  |
| 64 | `m1-01001` | yes | no | yes | no | no | yes |  |

Sent so far: 14 of 64. Not yet sent: 50.

## `q2_policing`

**Question.** What is the effect of policing specific high-crime areas on overall crime?

**Criteria.**

1. **Police-led intervention.** The study evaluates a crime control intervention led by the police, such as directed patrol, heightened traffic enforcement, problem-oriented policing, or actively monitored CCTV and licence plate readers used to increase police presence. Exclude interventions led by other agencies or by community groups.
2. **Unit of analysis.** The intervention is focused on crime hot spots or high-activity crime places. These are small units: single locations such as a store or an apartment building, clusters of addresses, street blocks, street segments or intersections. Include evaluations that compare larger areas, such as police beats or census tracts, if the program was clearly focused on specific places within them.
3. **Comparison with routine policing.** Include only studies that are a randomized experiment or a quasi-experiment that compares places receiving the intervention with places that received routine police service. Exclude studies without comparison places.
4. **Recorded crime outcome.** The study measures the effect of the intervention on officially recorded crime at places, using data such as crime incident reports, citizen emergency calls for service or arrests. Exclude studies that report only perceptions, such as fear of crime or satisfaction with the police.
5. **Date.** The study was published between 2010 and 2020.
6. **Setting.** The study was conducted in the United States.

**The 128 versions, in the order they are used.** "yes" means the final mark is kept, "no" that it is dropped. Each batch is balanced on the question mark.

| # | Version | Question mark | Criterion 1 | Criterion 2 | Criterion 3 | Criterion 4 | Criterion 5 | Criterion 6 | Status |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `m1-000110` | yes | no | no | no | yes | yes | no | sent 2026-11-15 (`pilot-new/q2_policing` run 1) |
| 2 | `m1-110110` | yes | yes | yes | no | yes | yes | no | next batch, run 1 |
| 3 | `m1-001011` | yes | no | no | yes | no | yes | yes | next batch, run 2 |
| 4 | `m0-101110` | no | yes | no | yes | yes | yes | no | next batch, run 3 |
| 5 | `m1-110101` | yes | yes | yes | no | yes | no | yes | next batch, run 4 |
| 6 | `m1-100110` | yes | yes | no | no | yes | yes | no | next batch, run 5 |
| 7 | `m1-111101` | yes | yes | yes | yes | yes | no | yes | next batch, run 6 |
| 8 | `m1-011011` | yes | no | yes | yes | no | yes | yes |  |
| 9 | `m1-001010` | yes | no | no | yes | no | yes | no |  |
| 10 | `m0-011000` | no | no | yes | yes | no | no | no | next batch, run 7 |
| 11 | `m0-111111` | no | yes | yes | yes | yes | yes | yes | next batch, run 8 |
| 12 | `m0-101000` | no | yes | no | yes | no | no | no | next batch, run 9 |
| 13 | `m0-010101` | no | no | yes | no | yes | no | yes | next batch, run 10 |
| 14 | `m0-011110` | no | no | yes | yes | yes | yes | no |  |
| 15 | `m1-110001` | yes | yes | yes | no | no | no | yes |  |
| 16 | `m1-101011` | yes | yes | no | yes | no | yes | yes |  |
| 17 | `m1-100010` | yes | yes | no | no | no | yes | no |  |
| 18 | `m0-000011` | no | no | no | no | no | yes | yes |  |
| 19 | `m0-001011` | no | no | no | yes | no | yes | yes |  |
| 20 | `m1-011110` | yes | no | yes | yes | yes | yes | no |  |
| 21 | `m1-101100` | yes | yes | no | yes | yes | no | no |  |
| 22 | `m1-111111` | yes | yes | yes | yes | yes | yes | yes |  |
| 23 | `m1-111011` | yes | yes | yes | yes | no | yes | yes |  |
| 24 | `m1-110111` | yes | yes | yes | no | yes | yes | yes |  |
| 25 | `m1-000111` | yes | no | no | no | yes | yes | yes |  |
| 26 | `m0-011101` | no | no | yes | yes | yes | no | yes |  |
| 27 | `m1-000100` | yes | no | no | no | yes | no | no |  |
| 28 | `m0-100100` | no | yes | no | no | yes | no | no |  |
| 29 | `m1-101110` | yes | yes | no | yes | yes | yes | no |  |
| 30 | `m0-111110` | no | yes | yes | yes | yes | yes | no |  |
| 31 | `m1-011010` | yes | no | yes | yes | no | yes | no |  |
| 32 | `m0-100000` | no | yes | no | no | no | no | no |  |
| 33 | `m0-110100` | no | yes | yes | no | yes | no | no |  |
| 34 | `m0-001010` | no | no | no | yes | no | yes | no |  |
| 35 | `m0-011111` | no | no | yes | yes | yes | yes | yes |  |
| 36 | `m1-101010` | yes | yes | no | yes | no | yes | no |  |
| 37 | `m1-111110` | yes | yes | yes | yes | yes | yes | no |  |
| 38 | `m1-100000` | yes | yes | no | no | no | no | no |  |
| 39 | `m0-100101` | no | yes | no | no | yes | no | yes |  |
| 40 | `m1-001110` | yes | no | no | yes | yes | yes | no |  |
| 41 | `m1-110010` | yes | yes | yes | no | no | yes | no |  |
| 42 | `m1-001111` | yes | no | no | yes | yes | yes | yes |  |
| 43 | `m1-010010` | yes | no | yes | no | no | yes | no |  |
| 44 | `m0-001110` | no | no | no | yes | yes | yes | no |  |
| 45 | `m0-001111` | no | no | no | yes | yes | yes | yes |  |
| 46 | `m1-001001` | yes | no | no | yes | no | no | yes |  |
| 47 | `m1-010100` | yes | no | yes | no | yes | no | no |  |
| 48 | `m1-111000` | yes | yes | yes | yes | no | no | no |  |
| 49 | `m1-101111` | yes | yes | no | yes | yes | yes | yes |  |
| 50 | `m1-011001` | yes | no | yes | yes | no | no | yes |  |
| 51 | `m0-101011` | no | yes | no | yes | no | yes | yes |  |
| 52 | `m0-000100` | no | no | no | no | yes | no | no |  |
| 53 | `m0-000111` | no | no | no | no | yes | yes | yes |  |
| 54 | `m1-010000` | yes | no | yes | no | no | no | no |  |
| 55 | `m0-100010` | no | yes | no | no | no | yes | no |  |
| 56 | `m1-100001` | yes | yes | no | no | no | no | yes |  |
| 57 | `m0-011100` | no | no | yes | yes | yes | no | no |  |
| 58 | `m1-001000` | yes | no | no | yes | no | no | no |  |
| 59 | `m1-011000` | yes | no | yes | yes | no | no | no |  |
| 60 | `m0-101101` | no | yes | no | yes | yes | no | yes |  |
| 61 | `m0-000110` | no | no | no | no | yes | yes | no |  |
| 62 | `m1-111001` | yes | yes | yes | yes | no | no | yes |  |
| 63 | `m0-110011` | no | yes | yes | no | no | yes | yes |  |
| 64 | `m0-001101` | no | no | no | yes | yes | no | yes |  |
| 65 | `m1-101101` | yes | yes | no | yes | yes | no | yes |  |
| 66 | `m1-100011` | yes | yes | no | no | no | yes | yes |  |
| 67 | `m0-000000` | no | no | no | no | no | no | no |  |
| 68 | `m0-010001` | no | no | yes | no | no | no | yes |  |
| 69 | `m1-010111` | yes | no | yes | no | yes | yes | yes |  |
| 70 | `m0-001100` | no | no | no | yes | yes | no | no |  |
| 71 | `m1-000010` | yes | no | no | no | no | yes | no |  |
| 72 | `m0-110101` | no | yes | yes | no | yes | no | yes |  |
| 73 | `m1-000011` | yes | no | no | no | no | yes | yes |  |
| 74 | `m0-010010` | no | no | yes | no | no | yes | no |  |
| 75 | `m1-010001` | yes | no | yes | no | no | no | yes |  |
| 76 | `m1-110000` | yes | yes | yes | no | no | no | no |  |
| 77 | `m0-000101` | no | no | no | no | yes | no | yes |  |
| 78 | `m0-100011` | no | yes | no | no | no | yes | yes |  |
| 79 | `m0-010100` | no | no | yes | no | yes | no | no |  |
| 80 | `m1-000101` | yes | no | no | no | yes | no | yes |  |
| 81 | `m0-111100` | no | yes | yes | yes | yes | no | no |  |
| 82 | `m0-111010` | no | yes | yes | yes | no | yes | no |  |
| 83 | `m0-101111` | no | yes | no | yes | yes | yes | yes |  |
| 84 | `m1-110011` | yes | yes | yes | no | no | yes | yes |  |
| 85 | `m1-011101` | yes | no | yes | yes | yes | no | yes |  |
| 86 | `m1-100111` | yes | yes | no | no | yes | yes | yes |  |
| 87 | `m0-001000` | no | no | no | yes | no | no | no |  |
| 88 | `m1-001101` | yes | no | no | yes | yes | no | yes |  |
| 89 | `m0-101001` | no | yes | no | yes | no | no | yes |  |
| 90 | `m0-101010` | no | yes | no | yes | no | yes | no |  |
| 91 | `m0-010110` | no | no | yes | no | yes | yes | no |  |
| 92 | `m0-010111` | no | no | yes | no | yes | yes | yes |  |
| 93 | `m0-000001` | no | no | no | no | no | no | yes |  |
| 94 | `m0-100001` | no | yes | no | no | no | no | yes |  |
| 95 | `m0-000010` | no | no | no | no | no | yes | no |  |
| 96 | `m1-001100` | yes | no | no | yes | yes | no | no |  |
| 97 | `m1-011100` | yes | no | yes | yes | yes | no | no |  |
| 98 | `m0-110111` | no | yes | yes | no | yes | yes | yes |  |
| 99 | `m0-100111` | no | yes | no | no | yes | yes | yes |  |
| 100 | `m1-110100` | yes | yes | yes | no | yes | no | no |  |
| 101 | `m0-010000` | no | no | yes | no | no | no | no |  |
| 102 | `m0-111101` | no | yes | yes | yes | yes | no | yes |  |
| 103 | `m0-011001` | no | no | yes | yes | no | no | yes |  |
| 104 | `m1-000000` | yes | no | no | no | no | no | no |  |
| 105 | `m0-011010` | no | no | yes | yes | no | yes | no |  |
| 106 | `m1-011111` | yes | no | yes | yes | yes | yes | yes |  |
| 107 | `m1-000001` | yes | no | no | no | no | no | yes |  |
| 108 | `m1-101000` | yes | yes | no | yes | no | no | no |  |
| 109 | `m0-110001` | no | yes | yes | no | no | no | yes |  |
| 110 | `m0-111011` | no | yes | yes | yes | no | yes | yes |  |
| 111 | `m0-111001` | no | yes | yes | yes | no | no | yes |  |
| 112 | `m0-010011` | no | no | yes | no | no | yes | yes |  |
| 113 | `m0-100110` | no | yes | no | no | yes | yes | no |  |
| 114 | `m0-110110` | no | yes | yes | no | yes | yes | no |  |
| 115 | `m0-111000` | no | yes | yes | yes | no | no | no |  |
| 116 | `m1-010101` | yes | no | yes | no | yes | no | yes |  |
| 117 | `m0-101100` | no | yes | no | yes | yes | no | no |  |
| 118 | `m0-001001` | no | no | no | yes | no | no | yes |  |
| 119 | `m0-011011` | no | no | yes | yes | no | yes | yes |  |
| 120 | `m1-101001` | yes | yes | no | yes | no | no | yes |  |
| 121 | `m1-010110` | yes | no | yes | no | yes | yes | no |  |
| 122 | `m0-110010` | no | yes | yes | no | no | yes | no |  |
| 123 | `m0-110000` | no | yes | yes | no | no | no | no |  |
| 124 | `m1-100100` | yes | yes | no | no | yes | no | no |  |
| 125 | `m1-111100` | yes | yes | yes | yes | yes | no | no |  |
| 126 | `m1-111010` | yes | yes | yes | yes | no | yes | no |  |
| 127 | `m1-010011` | yes | no | yes | no | no | yes | yes |  |
| 128 | `m1-100101` | yes | yes | no | no | yes | no | yes |  |

Sent so far: 1 of 128. Not yet sent: 127.

## `q3_psa`

**Question.** What are the effects of screening for prostate cancer with the prostate-specific antigen (PSA) test, compared to no screening, in men with no prior diagnosis of prostate cancer?

**Criteria.**

1. **Randomised trial.** The study is a randomized controlled trial, including cluster-randomised trials, or reports results from one. Exclude cross-over trials, pseudo-randomised trials, observational studies, modelling studies, literature reviews and commentaries.
2. **Men without a prostate cancer diagnosis.** The participants are men with no previous diagnosis of or treatment for prostate cancer, of any age or ethnicity, with or without lower urinary tract symptoms.
3. **Screening with the PSA test.** The intervention is screening for prostate cancer with the prostate-specific antigen (PSA) test, alone or combined with digital rectal examination or other markers such as kallikrein.
4. **Compared with no screening.** The trial compares screening with the PSA test against no screening. Exclude studies that compare diagnostic or treatment options after an initial PSA test.
5. **Date.** The study was published between 2005 and 2025.

**The 64 versions, in the order they are used.** "yes" means the final mark is kept, "no" that it is dropped. Each batch is balanced on the question mark.

| # | Version | Question mark | Criterion 1 | Criterion 2 | Criterion 3 | Criterion 4 | Criterion 5 | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `m0-00111` | no | no | no | yes | yes | yes | sent 2026-11-15 (`pilot-new/q3_psa` run 1) |
| 2 | `m0-00010` | no | no | no | no | yes | no | next batch, run 1 |
| 3 | `m0-00000` | no | no | no | no | no | no | next batch, run 2 |
| 4 | `m1-10010` | yes | yes | no | no | yes | no | next batch, run 3 |
| 5 | `m1-01110` | yes | no | yes | yes | yes | no | next batch, run 4 |
| 6 | `m0-11111` | no | yes | yes | yes | yes | yes | next batch, run 5 |
| 7 | `m1-11101` | yes | yes | yes | yes | no | yes | next batch, run 6 |
| 8 | `m0-10010` | no | yes | no | no | yes | no | next batch, run 7 |
| 9 | `m0-10100` | no | yes | no | yes | no | no | next batch, run 8 |
| 10 | `m1-10100` | yes | yes | no | yes | no | no | next batch, run 9 |
| 11 | `m0-01111` | no | no | yes | yes | yes | yes |  |
| 12 | `m1-10000` | yes | yes | no | no | no | no | next batch, run 10 |
| 13 | `m0-10101` | no | yes | no | yes | no | yes |  |
| 14 | `m1-10001` | yes | yes | no | no | no | yes |  |
| 15 | `m0-10111` | no | yes | no | yes | yes | yes |  |
| 16 | `m0-00110` | no | no | no | yes | yes | no |  |
| 17 | `m1-10110` | yes | yes | no | yes | yes | no |  |
| 18 | `m0-10000` | no | yes | no | no | no | no |  |
| 19 | `m1-01101` | yes | no | yes | yes | no | yes |  |
| 20 | `m0-01011` | no | no | yes | no | yes | yes |  |
| 21 | `m0-00101` | no | no | no | yes | no | yes |  |
| 22 | `m1-00011` | yes | no | no | no | yes | yes |  |
| 23 | `m0-01110` | no | no | yes | yes | yes | no |  |
| 24 | `m1-01001` | yes | no | yes | no | no | yes |  |
| 25 | `m1-10111` | yes | yes | no | yes | yes | yes |  |
| 26 | `m1-11010` | yes | yes | yes | no | yes | no |  |
| 27 | `m1-10011` | yes | yes | no | no | yes | yes |  |
| 28 | `m1-01000` | yes | no | yes | no | no | no |  |
| 29 | `m1-00000` | yes | no | no | no | no | no |  |
| 30 | `m1-00010` | yes | no | no | no | yes | no |  |
| 31 | `m1-00100` | yes | no | no | yes | no | no |  |
| 32 | `m1-01111` | yes | no | yes | yes | yes | yes |  |
| 33 | `m0-11001` | no | yes | yes | no | no | yes |  |
| 34 | `m1-11110` | yes | yes | yes | yes | yes | no |  |
| 35 | `m0-10001` | no | yes | no | no | no | yes |  |
| 36 | `m1-01011` | yes | no | yes | no | yes | yes |  |
| 37 | `m0-00011` | no | no | no | no | yes | yes |  |
| 38 | `m0-11000` | no | yes | yes | no | no | no |  |
| 39 | `m0-11100` | no | yes | yes | yes | no | no |  |
| 40 | `m1-11111` | yes | yes | yes | yes | yes | yes |  |
| 41 | `m0-01010` | no | no | yes | no | yes | no |  |
| 42 | `m0-11110` | no | yes | yes | yes | yes | no |  |
| 43 | `m1-01100` | yes | no | yes | yes | no | no |  |
| 44 | `m1-11011` | yes | yes | yes | no | yes | yes |  |
| 45 | `m0-01100` | no | no | yes | yes | no | no |  |
| 46 | `m1-00101` | yes | no | no | yes | no | yes |  |
| 47 | `m1-10101` | yes | yes | no | yes | no | yes |  |
| 48 | `m0-00001` | no | no | no | no | no | yes |  |
| 49 | `m1-01010` | yes | no | yes | no | yes | no |  |
| 50 | `m1-11001` | yes | yes | yes | no | no | yes |  |
| 51 | `m0-01101` | no | no | yes | yes | no | yes |  |
| 52 | `m1-00111` | yes | no | no | yes | yes | yes |  |
| 53 | `m1-00110` | yes | no | no | yes | yes | no |  |
| 54 | `m0-11010` | no | yes | yes | no | yes | no |  |
| 55 | `m1-11000` | yes | yes | yes | no | no | no |  |
| 56 | `m0-01001` | no | no | yes | no | no | yes |  |
| 57 | `m0-00100` | no | no | no | yes | no | no |  |
| 58 | `m0-10110` | no | yes | no | yes | yes | no |  |
| 59 | `m1-00001` | yes | no | no | no | no | yes |  |
| 60 | `m0-11101` | no | yes | yes | yes | no | yes |  |
| 61 | `m0-01000` | no | no | yes | no | no | no |  |
| 62 | `m0-10011` | no | yes | no | no | yes | yes |  |
| 63 | `m1-11100` | yes | yes | yes | yes | no | no |  |
| 64 | `m0-11011` | no | yes | yes | no | yes | yes |  |

Sent so far: 1 of 64. Not yet sent: 63.

