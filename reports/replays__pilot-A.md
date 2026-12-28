# Requests sent again under `pilot-A`

Each run is compared with the first result ever obtained for the same question and criteria (for a search: the same request). A replay is the same in every cell.

| Run | First sent as | Hours later | Seconds taken | Result |
|---|---|---|---|---|
| `review_keyword_thorough` run 1 |  |  | 476 | fresh judgment: first time this text was sent, and at most 0 of 2850 reasoning texts the same as any earlier run |
| `review_keyword_thorough` run 2 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 0.1 | 476 then 80 | replayed: every cell the same |
| `review_keyword_thorough` run 3 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 0.2 | 476 then 112 | replayed: every cell the same |
| `review_keyword_thorough` run 4 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 0.2 | 476 then 117 | replayed: every cell the same |
| `review_keyword_thorough` run 5 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 0.2 | 476 then 112 | replayed: every cell the same |
| `review_keyword_thorough` run 6 | `pilot-A/review_keyword_thorough` run 1, 2026-11-12T18:54:02Z | 0.3 | 476 then 112 | replayed: every cell the same |
| `search_semantic` run 1 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 2 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 3 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 4 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 5 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 6 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 3 | replayed: identical bytes |
| `search_semantic` run 7 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 8 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.1 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 9 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.2 | 6 then 2 | replayed: identical bytes |
| `search_semantic` run 10 | `pilot-0/search_semantic` run 1, 2026-11-12T18:12:56Z | 0.2 | 6 then 2 | replayed: identical bytes |

15 of 15 runs that repeated an earlier request returned the stored answer.

1 of 1 runs that sent a text for the first time, and could be compared with earlier runs of the same search, were fresh judgments.
