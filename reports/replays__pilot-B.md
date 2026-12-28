# Requests sent again under `pilot-B`

Each run is compared with the first result ever obtained for the same question and criteria (for a search: the same request). A replay is the same in every cell.

| Run | First sent as | Hours later | Seconds taken | Result |
|---|---|---|---|---|
| `review_keyword_thorough` run 1 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 24.9 | 476 then 112 | replayed: every cell the same |
| `search_semantic` run 1 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 25.6 | 6 then 3 | replayed: identical bytes |

2 of 2 runs that repeated an earlier request returned the stored answer.
