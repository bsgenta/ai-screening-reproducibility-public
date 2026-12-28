# Requests sent again under `probe2`

Each run is compared with the first result ever obtained for the same question and criteria (for a search: the same request). A replay is the same in every cell.

| Run | First sent as | Hours later | Seconds taken | Result |
|---|---|---|---|---|
| `probe_details` run 1 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 3.4 | 476 then 112 | replayed: every cell the same |
| `probe_one_criterion` run 1 |  |  | 386 | fresh judgment: first time this text was sent, and at most 43 of 2850 reasoning texts the same as any earlier run |
| `probe_order` run 1 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 3.5 | 476 then 112 | replayed: every cell the same |
| `probe_question` run 1 |  |  | 477 | fresh judgment: first time this text was sent, and at most 42 of 2850 reasoning texts the same as any earlier run |
| `probe_title` run 1 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 2.1 | 476 then 112 | replayed: every cell the same |

3 of 3 runs that repeated an earlier request returned the stored answer.

2 of 2 runs that sent a text for the first time, and could be compared with earlier runs of the same search, were fresh judgments.
