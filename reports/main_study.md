# Main study

Period A is `main-A`, period B is `main-B`, and period A's requests sent again are `main-A-again`.

## Runs

| Review question | Period | Attempted | Completed | Left out | Analysed | With and without the question mark | Most reasoning texts shared with an earlier run | First run started (UTC) | Last run finished (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| `q1_ageing` | A | 10 | 10 | 0 | 10 | 5 and 5 | 2.2% | 2026-11-16T05:09:57Z | 2026-11-16T06:31:03Z |
| `q1_ageing` | B | 10 | 10 | 0 | 10 | 5 and 5 | 2.3% | 2026-11-26T05:11:14Z | 2026-11-26T06:28:39Z |
| `q2_policing` | A | 10 | 10 | 0 | 10 | 5 and 5 | 2.5% | 2026-11-16T06:31:04Z | 2026-11-16T07:33:07Z |
| `q2_policing` | B | 10 | 10 | 0 | 10 | 5 and 5 | 3.1% | 2026-11-26T06:28:40Z | 2026-11-26T07:27:00Z |
| `q3_psa` | A | 10 | 10 | 0 | 10 | 5 and 5 | 3.0% | 2026-11-16T07:33:08Z | 2026-11-16T08:29:10Z |
| `q3_psa` | B | 10 | 10 | 0 | 10 | 5 and 5 | 3.4% | 2026-11-26T07:27:01Z | 2026-11-26T08:29:07Z |

No run failed and none was left out.

| Review question | Candidates per run | Same list in every run of both periods |
|---|---|---|
| `q1_ageing` | 479 to 479 (479.0) | yes |
| `q2_policing` | 351 to 351 (351.0) | yes |
| `q3_psa` | 342 to 342 (342.0) | yes |

## RQ1: do the two periods differ?

REP between the two periods, next to the REP of the relabellings in which each period keeps as many runs with and without the question mark as it had. The p-value is the share of relabellings whose REP is at or below the observed REP.

| Review question | Runs A | Runs B | REP | Mean REP of relabellings | Relabellings | p | p after Holm | Periods differ at 0.05 |
|---|---|---|---|---|---|---|---|---|
| `q1_ageing` | 10 | 10 | 0.856 | 0.843 | 63504, all | 0.9147 | 1.0000 | no |
| `q2_policing` | 10 | 10 | 0.902 | 0.919 | 63504, all | 0.1663 | 0.4989 | no |
| `q3_psa` | 10 | 10 | 0.948 | 0.942 | 63504, all | 0.8702 | 1.0000 | no |

### Checks

Each check repeats the test with one thing changed. Its p-value is not corrected and decides nothing; it is there to be read next to the test above.

| Review question | Check | Papers ever included | REP | Mean REP of relabellings | Relabellings | p | Note |
|---|---|---|---|---|---|---|---|
| `q1_ageing` | Candidates in every run |  |  |  |  |  | not made: every run had the same candidates |
| `q1_ageing` | Shared DOI = same paper | 161 | 0.856 | 0.843 | 63504, all | 0.9147 | 0 of 475 records share a DOI with another record |
| `q1_ageing` | Ignoring the question mark | 161 | 0.856 | 0.843 | 99999, at random | 0.9191 |  |
| `q2_policing` | Candidates in every run |  |  |  |  |  | not made: every run had the same candidates |
| `q2_policing` | Shared DOI = same paper | 39 | 0.899 | 0.922 | 63504, all | 0.0749 | 20 of 351 records share a DOI with another record |
| `q2_policing` | Ignoring the question mark | 40 | 0.902 | 0.918 | 99999, at random | 0.1962 |  |
| `q3_psa` | Candidates in every run |  |  |  |  |  | not made: every run had the same candidates |
| `q3_psa` | Shared DOI = same paper | 126 | 0.948 | 0.942 | 63504, all | 0.8702 | 0 of 341 records share a DOI with another record |
| `q3_psa` | Ignoring the question mark | 126 | 0.948 | 0.943 | 99999, at random | 0.8616 |  |

### What the gap between REP and 1 is made of

The gap is split in two ways. Inclusion lost and inclusion gained between the periods add up to it, and so do the change in which papers are included and the change in how many.

| Review question | 1 - REP | Inclusion lost | Inclusion gained | Change in which papers | Change in how many | Mean papers per run, A | Mean papers per run, B |
|---|---|---|---|---|---|---|---|
| `q1_ageing` | 0.144 | 0.064 | 0.080 | 0.129 | 0.015 | 89.9 | 91.4 |
| `q2_policing` | 0.098 | 0.037 | 0.061 | 0.074 | 0.024 | 27.8 | 28.5 |
| `q3_psa` | 0.052 | 0.026 | 0.026 | 0.052 | 0.000 | 101.8 | 101.8 |

## RQ2: single runs against batches

REP between two single runs is the Jaccard index of their sets of included papers. The middle column is over every pair made of one run from each period.

| Review question | REP between the two batches | REP between two single runs: mean (range) | Pairs |
|---|---|---|---|
| `q1_ageing` | 0.856 | 0.692 (0.619 to 0.788) | 100 |
| `q2_policing` | 0.902 | 0.816 (0.667 to 0.963) | 100 |
| `q3_psa` | 0.948 | 0.882 (0.827 to 0.952) | 100 |

## RQ3: within a period

| Review question | Period | Runs | Included per run: range (mean) | Jaccard index of two runs: mean (range) | Included at least once | Included by every run |
|---|---|---|---|---|---|---|
| `q1_ageing` | A | 10 | 84 to 97 (89.9) | 0.697 (0.622 to 0.767) | 143 | 54 |
| `q1_ageing` | B | 10 | 85 to 103 (91.4) | 0.679 (0.593 to 0.762) | 144 | 49 |
| `q2_policing` | A | 10 | 25 to 30 (27.8) | 0.822 (0.706 to 0.926) | 37 | 24 |
| `q2_policing` | B | 10 | 26 to 32 (28.5) | 0.818 (0.706 to 0.963) | 38 | 23 |
| `q3_psa` | A | 10 | 98 to 107 (101.8) | 0.880 (0.814 to 0.961) | 122 | 84 |
| `q3_psa` | B | 10 | 100 to 104 (101.8) | 0.883 (0.829 to 0.924) | 120 | 83 |

## RQ4: period A's requests, sent again

A result is identical when every cell that Elicit wrote is the same as the first time. A result that is not identical is a new judgment; it is not added to period B's runs.

| Review question | Sent again | Identical to the first result | Not identical | Hours after the first sending | New judgments: Jaccard index with the first result, mean (range) |
|---|---|---|---|---|---|
| `q1_ageing` | 10 | 0 | 10 | 242.8 to 243.3 | 0.874 (0.814 to 0.918) |
| `q2_policing` | 10 | 0 | 10 | 248.3 to 250.8 | 0.931 (0.871 to 1.000) |
| `q3_psa` | 10 | 0 | 10 | 248.0 to 248.3 | 0.963 (0.935 to 0.981) |

- `q1_ageing` run 1 (m1-10110), first sent as main-A/q1_ageing run 1: 5864 of 7125 of Elicit's cells the same, 1900 of 2850 reasoning texts the same; 88 papers included now and 91 the first time, Jaccard index 0.904.
- `q1_ageing` run 2 (m1-01010), first sent as main-A/q1_ageing run 2: 5869 of 7125 of Elicit's cells the same, 1900 of 2850 reasoning texts the same; 93 papers included now and 95 the first time, Jaccard index 0.918.
- `q1_ageing` run 3 (m0-00010), first sent as main-A/q1_ageing run 3: 5852 of 7125 of Elicit's cells the same, 1899 of 2850 reasoning texts the same; 80 papers included now and 84 the first time, Jaccard index 0.885.
- `q1_ageing` run 4 (m0-01100), first sent as main-A/q1_ageing run 4: 5817 of 7125 of Elicit's cells the same, 1897 of 2850 reasoning texts the same; 91 papers included now and 93 the first time, Jaccard index 0.859.
- `q1_ageing` run 5 (m1-00100), first sent as main-A/q1_ageing run 5: 5845 of 7125 of Elicit's cells the same, 1895 of 2850 reasoning texts the same; 90 papers included now and 85 the first time, Jaccard index 0.842.
- `q1_ageing` run 6 (m0-01101), first sent as main-A/q1_ageing run 6: 5862 of 7125 of Elicit's cells the same, 1901 of 2850 reasoning texts the same; 104 papers included now and 97 the first time, Jaccard index 0.879.
- `q1_ageing` run 7 (m0-00000), first sent as main-A/q1_ageing run 7: 5819 of 7125 of Elicit's cells the same, 1899 of 2850 reasoning texts the same; 93 papers included now and 87 the first time, Jaccard index 0.856.
- `q1_ageing` run 8 (m0-10110), first sent as main-A/q1_ageing run 8: 5863 of 7125 of Elicit's cells the same, 1897 of 2850 reasoning texts the same; 92 papers included now and 92 the first time, Jaccard index 0.917.
- `q1_ageing` run 9 (m1-00101), first sent as main-A/q1_ageing run 9: 5824 of 7125 of Elicit's cells the same, 1908 of 2850 reasoning texts the same; 86 papers included now and 90 the first time, Jaccard index 0.814.
- `q1_ageing` run 10 (m1-01011), first sent as main-A/q1_ageing run 10: 5839 of 7125 of Elicit's cells the same, 1900 of 2850 reasoning texts the same; 90 papers included now and 85 the first time, Jaccard index 0.862.
- `q2_policing` run 2 (m1-001011), first sent as main-A/q2_policing run 2: 5201 of 5967 of Elicit's cells the same, 1839 of 2457 reasoning texts the same; 28 papers included now and 30 the first time, Jaccard index 0.871.
- `q2_policing` run 3 (m0-101110), first sent as main-A/q2_policing run 3: 5238 of 5967 of Elicit's cells the same, 1844 of 2457 reasoning texts the same; 28 papers included now and 27 the first time, Jaccard index 0.964.
- `q2_policing` run 4 (m1-110101), first sent as main-A/q2_policing run 4: 5234 of 5967 of Elicit's cells the same, 1838 of 2457 reasoning texts the same; 28 papers included now and 29 the first time, Jaccard index 0.966.
- `q2_policing` run 5 (m1-100110), first sent as main-A/q2_policing run 5: 5242 of 5967 of Elicit's cells the same, 1844 of 2457 reasoning texts the same; 30 papers included now and 28 the first time, Jaccard index 0.933.
- `q2_policing` run 6 (m1-111101), first sent as main-A/q2_policing run 6: 5206 of 5967 of Elicit's cells the same, 1839 of 2457 reasoning texts the same; 29 papers included now and 28 the first time, Jaccard index 0.900.
- `q2_policing` run 7 (m0-011000), first sent as main-A/q2_policing run 7: 5232 of 5967 of Elicit's cells the same, 1844 of 2457 reasoning texts the same; 25 papers included now and 25 the first time, Jaccard index 0.923.
- `q2_policing` run 8 (m0-111111), first sent as main-A/q2_policing run 8: 5241 of 5967 of Elicit's cells the same, 1839 of 2457 reasoning texts the same; 27 papers included now and 27 the first time, Jaccard index 1.000.
- `q2_policing` run 9 (m0-101000), first sent as main-A/q2_policing run 9: 5231 of 5967 of Elicit's cells the same, 1843 of 2457 reasoning texts the same; 26 papers included now and 27 the first time, Jaccard index 0.893.
- `q2_policing` run 10 (m0-010101), first sent as main-A/q2_policing run 10: 5231 of 5967 of Elicit's cells the same, 1840 of 2457 reasoning texts the same; 26 papers included now and 27 the first time, Jaccard index 0.893.
- `q2_policing` run 11 (m1-110110), first sent as main-A/q2_policing run 1: 5230 of 5967 of Elicit's cells the same, 1840 of 2457 reasoning texts the same; 29 papers included now and 30 the first time, Jaccard index 0.967.
- `q3_psa` run 1 (m0-00010), first sent as main-A/q3_psa run 1: 4142 of 5115 of Elicit's cells the same, 1264 of 2046 reasoning texts the same; 102 papers included now and 107 the first time, Jaccard index 0.935.
- `q3_psa` run 2 (m0-00000), first sent as main-A/q3_psa run 2: 4162 of 5115 of Elicit's cells the same, 1269 of 2046 reasoning texts the same; 98 papers included now and 101 the first time, Jaccard index 0.951.
- `q3_psa` run 3 (m1-10010), first sent as main-A/q3_psa run 3: 4152 of 5115 of Elicit's cells the same, 1257 of 2046 reasoning texts the same; 103 papers included now and 105 the first time, Jaccard index 0.981.
- `q3_psa` run 4 (m1-01110), first sent as main-A/q3_psa run 4: 4169 of 5115 of Elicit's cells the same, 1266 of 2046 reasoning texts the same; 102 papers included now and 101 the first time, Jaccard index 0.971.
- `q3_psa` run 5 (m0-11111), first sent as main-A/q3_psa run 5: 4158 of 5115 of Elicit's cells the same, 1256 of 2046 reasoning texts the same; 101 papers included now and 101 the first time, Jaccard index 0.961.
- `q3_psa` run 6 (m1-11101), first sent as main-A/q3_psa run 6: 4173 of 5115 of Elicit's cells the same, 1260 of 2046 reasoning texts the same; 99 papers included now and 100 the first time, Jaccard index 0.970.
- `q3_psa` run 7 (m0-10010), first sent as main-A/q3_psa run 7: 4164 of 5115 of Elicit's cells the same, 1258 of 2046 reasoning texts the same; 102 papers included now and 102 the first time, Jaccard index 0.962.
- `q3_psa` run 8 (m0-10100), first sent as main-A/q3_psa run 8: 4167 of 5115 of Elicit's cells the same, 1255 of 2046 reasoning texts the same; 100 papers included now and 101 the first time, Jaccard index 0.951.
- `q3_psa` run 9 (m1-10100), first sent as main-A/q3_psa run 9: 4165 of 5115 of Elicit's cells the same, 1255 of 2046 reasoning texts the same; 101 papers included now and 98 the first time, Jaccard index 0.970.
- `q3_psa` run 10 (m1-10000), first sent as main-A/q3_psa run 10: 4198 of 5115 of Elicit's cells the same, 1259 of 2046 reasoning texts the same; 100 papers included now and 102 the first time, Jaccard index 0.980.
