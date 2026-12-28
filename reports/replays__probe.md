# Requests sent again under `probe`

Each run is compared with the first result ever obtained for the same question and criteria (for a search: the same request). A replay is the same in every cell.

| Run | First sent as | Hours later | Seconds taken | Result |
|---|---|---|---|---|
| `probe_punctuation` run 1 |  |  | 476 | fresh judgment: first time this text was sent, and at most 30 of 2850 reasoning texts the same as any earlier run |
| `probe_punctuation` run 2 | `probe/probe_punctuation` run 1, 2026-11-12T20:00:09Z | 0.1 | 476 then 112 | replayed: every cell the same |
| `probe_reworded_1` run 1 |  |  | 477 | fresh judgment: first time this text was sent, and at most 19 of 2850 reasoning texts the same as any earlier run |
| `probe_reworded_1` run 2 | `probe/probe_reworded_1` run 1, 2026-11-12T20:10:21Z | 0.1 | 477 then 112 | replayed: every cell the same |
| `probe_reworded_2` run 1 |  |  | 432 | fresh judgment: first time this text was sent, and at most 52 of 2850 reasoning texts the same as any earlier run |
| `probe_reworded_2` run 2 | `probe/probe_reworded_2` run 1, 2026-11-12T20:21:26Z | 0.1 | 432 then 112 | replayed: every cell the same |

3 of 3 runs that repeated an earlier request returned the stored answer.

3 of 3 runs that sent a text for the first time, and could be compared with earlier runs of the same search, were fresh judgments.
