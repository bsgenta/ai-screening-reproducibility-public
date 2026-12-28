# Additions to the registered analysis

None of this is in the plan registered on 15 November 2026. It uses the runs of the registered analysis and changes nothing in `reports/main_study.md`. Period A is `main-A`, period B is `main-B`, and period A's requests sent again are `main-A-again`.

## 1. Percent agreement, next to the Jaccard index and REP

How it is computed. For two runs: the number of papers on which the two runs made the same decision (both included it, or both excluded it), divided by the number of papers that both runs screened. The Jaccard index of the same two runs counts only papers that at least one of them included: papers included by both, divided by papers included by either.

For the two batches: one minus the mean, over the papers screened by every run, of the absolute difference between the paper's inclusion frequency in period A and in period B. With one run in each batch this is the percent agreement of the two runs. It and REP are built from the same total difference, the sum of |a - b| over the papers: percent agreement divides it by the number of screened papers, REP by the sum of max(a, b).

| Review question | Papers screened | Two runs, one from each period: Jaccard index | Two runs, one from each period: percent agreement | The two batches: REP | The two batches: percent agreement |
|---|---|---|---|---|---|
| `q1_ageing` | 475 | 0.692 (0.619 to 0.788) | 0.930 (0.912 to 0.954) | 0.856 | 0.970 |
| `q2_policing` | 351 | 0.816 (0.667 to 0.963) | 0.984 (0.966 to 0.997) | 0.902 | 0.992 |
| `q3_psa` | 341 | 0.882 (0.827 to 0.952) | 0.963 (0.944 to 0.985) | 0.948 | 0.984 |

Mean (smallest to largest) over the pairs of runs. Within one period:

| Review question | Period | Two runs: Jaccard index | Two runs: percent agreement |
|---|---|---|---|
| `q1_ageing` | A | 0.697 (0.622 to 0.767) | 0.932 (0.912 to 0.949) |
| `q1_ageing` | B | 0.679 (0.593 to 0.762) | 0.926 (0.899 to 0.949) |
| `q2_policing` | A | 0.822 (0.706 to 0.926) | 0.984 (0.972 to 0.994) |
| `q2_policing` | B | 0.818 (0.706 to 0.963) | 0.983 (0.972 to 0.997) |
| `q3_psa` | A | 0.880 (0.814 to 0.961) | 0.962 (0.938 to 0.988) |
| `q3_psa` | B | 0.883 (0.829 to 0.924) | 0.963 (0.944 to 0.977) |

## 2. REP by the number of runs taken from each period

No run was added: every value comes from the runs of the registered analysis. How it is computed, for one review question and one number of runs k:

1. Choose k of the runs of period A and k of the runs of period B.
2. For each paper, a is the share of the k chosen runs of period A that included it, and b is the share of the k chosen runs of period B that included it.
3. The REP of this choice is the sum over the papers of the smaller of a and b, divided by the sum over the papers of the larger of a and b. A paper that none of the chosen runs included adds nothing to either sum.
4. Steps 1 to 3 are repeated for every possible choice. The table gives the mean of the REP values, and the smallest and the largest. Nothing is drawn at random.

With k = 1, a choice is two single runs, one from each period, and its REP is their Jaccard index: the mean is the registered answer to RQ2. When k is the number of runs in each period, there is one choice, all runs against all runs: the registered REP between the periods.

"Same period" is the same calculation with both sets of k runs taken from one period, over every two sets that have no run in common, which is possible up to half the number of runs. The value is the mean of period A's and period B's.

`q1_ageing`

| Runs from each period (k) | Choices | REP between the periods: mean | Smallest to largest | Same period: mean REP | Choices in each period |
|---|---|---|---|---|---|
| 1 | 100 | 0.692 | 0.619 to 0.788 | 0.688 | 45 |
| 2 | 2,025 | 0.741 | 0.667 to 0.818 | 0.735 | 630 |
| 3 | 14,400 | 0.770 | 0.699 to 0.833 | 0.764 | 2,100 |
| 4 | 44,100 | 0.791 | 0.734 to 0.844 | 0.785 | 1,575 |
| 5 | 63,504 | 0.807 | 0.756 to 0.856 | 0.800 | 126 |
| 6 | 44,100 | 0.820 | 0.782 to 0.858 |  |  |
| 7 | 14,400 | 0.831 | 0.803 to 0.860 |  |  |
| 8 | 2,025 | 0.840 | 0.820 to 0.859 |  |  |
| 9 | 100 | 0.849 | 0.840 to 0.860 |  |  |
| 10 | 1 | 0.856 | 0.856 to 0.856 |  |  |

`q2_policing`

| Runs from each period (k) | Choices | REP between the periods: mean | Smallest to largest | Same period: mean REP | Choices in each period |
|---|---|---|---|---|---|
| 1 | 100 | 0.816 | 0.667 to 0.963 | 0.820 | 45 |
| 2 | 2,025 | 0.846 | 0.742 to 0.967 | 0.850 | 630 |
| 3 | 14,400 | 0.864 | 0.760 to 0.977 | 0.871 | 2,100 |
| 4 | 44,100 | 0.875 | 0.780 to 0.974 | 0.885 | 1,575 |
| 5 | 63,504 | 0.883 | 0.808 to 0.959 | 0.893 | 126 |
| 6 | 44,100 | 0.889 | 0.835 to 0.953 |  |  |
| 7 | 14,400 | 0.893 | 0.852 to 0.941 |  |  |
| 8 | 2,025 | 0.897 | 0.871 to 0.936 |  |  |
| 9 | 100 | 0.899 | 0.887 to 0.920 |  |  |
| 10 | 1 | 0.902 | 0.902 to 0.902 |  |  |

`q3_psa`

| Runs from each period (k) | Choices | REP between the periods: mean | Smallest to largest | Same period: mean REP | Choices in each period |
|---|---|---|---|---|---|
| 1 | 100 | 0.882 | 0.827 to 0.952 | 0.881 | 45 |
| 2 | 2,025 | 0.901 | 0.853 to 0.952 | 0.900 | 630 |
| 3 | 14,400 | 0.913 | 0.877 to 0.955 | 0.910 | 2,100 |
| 4 | 44,100 | 0.921 | 0.889 to 0.955 | 0.918 | 1,575 |
| 5 | 63,504 | 0.928 | 0.897 to 0.958 | 0.923 | 126 |
| 6 | 44,100 | 0.933 | 0.906 to 0.957 |  |  |
| 7 | 14,400 | 0.937 | 0.916 to 0.958 |  |  |
| 8 | 2,025 | 0.941 | 0.926 to 0.957 |  |  |
| 9 | 100 | 0.945 | 0.938 to 0.952 |  |  |
| 10 | 1 | 0.948 | 0.948 to 0.948 |  |  |

## 3. The requests that were sent again, paper by paper

How it is computed. Each request sent again is set beside the first result for the same request, paper by paper, from the two result files that Elicit returned. A paper was **judged again** if at least one cell that Elicit wrote about it differs between the two files: its decision, a score or a reasoning text. Otherwise its answer came back word for word. A paper's **record changed** if what Elicit lists about the paper differs between the two files in any column that describes the paper other than the citation count: title, abstract, authors, DOI, venue or year.

| Review question | Repeats | Papers | Judged again | Returned word for word | Record changed | Repeats in which the papers judged again are exactly the papers whose record changed | Only the citation count changed | of which judged again |
|---|---|---|---|---|---|---|---|---|
| `q1_ageing` | 10 | 475 | 161 | 314 | 161 | 10 of 10 | 46 | 0 |
| `q2_policing` | 10 | 351 | 90 | 261 | 90 | 10 of 10 | 24 | 0 |
| `q3_psa` | 10 | 341 | 134 | 207 | 134 | 10 of 10 | 44 | 0 |

Counts are per repeat; a range is given where the repeats differ.

| Review question | Records that changed, by column | The same papers judged again in every repeat | Decisions changed per repeat: mean (range) | Jaccard index with the first result | Percent agreement with the first result |
|---|---|---|---|---|---|
| `q1_ageing` | title 0, abstract 0, authors 161, doi 0, doi link 0, venue 0, year 0 | yes | 12.2 (8 to 18) | 0.874 (0.814 to 0.918) | 0.974 (0.962 to 0.983) |
| `q2_policing` | title 8, abstract 0, authors 87, doi 3, doi link 3, venue 4, year 1 | yes | 2.0 (0 to 4) | 0.931 (0.871 to 1.000) | 0.994 (0.989 to 1.000) |
| `q3_psa` | title 0, abstract 0, authors 134, doi 0, doi link 0, venue 0, year 0 | yes | 3.8 (2 to 7) | 0.963 (0.935 to 0.981) | 0.989 (0.979 to 0.994) |

The paper-by-paper table is `data/derived/repeats_by_paper.csv`: one row per paper and repeat, with Elicit's paper ID and these flags, and no text.
