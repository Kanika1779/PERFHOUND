# Held-out test of the queue settings

Replay only, 50 replays per case and setting. Rule for picking a setting: cheapest mean runs on detectable cases with wrong+confident <= 0.010 and false alarm (wrong + confident) on no-change cases <= 0.050. Current default: queue_beta 0.2, bisect_factor 3.5.

## Sensitivity surface — swe (16 detectable, 7 no-change cases)

mean runs on detectable cases / wrong+confident % / false alarm % on no-change cases

| queue_beta \ bisect_factor | 2.0 | 2.5 | 3.5 | 5.0 |
|---|---|---|---|---|
| 0.05 | 22.5 / 0.0 / 2.3 | 22.3 / 0.0 / 3.4 | 22.1 / 0.0 / 5.4 | 22.1 / 0.0 / 6.3 |
| 0.1 | 22.4 / 0.2 / 3.7 | 22.0 / 0.2 / 5.4 | 22.1 / 0.1 / 5.4 | 22.0 / 0.2 / 5.7 |
| 0.2 | 21.8 / 0.2 / 4.0 | 21.8 / 0.2 / 5.1 | 21.9 / 0.2 / 4.6 **(default)** | 21.9 / 0.4 / 4.3 |
| 0.3 | 21.7 / 0.2 / 3.7 | 21.7 / 0.4 / 3.7 | 21.7 / 0.4 / 4.3 | 21.7 / 0.5 / 4.0 |

October policy: 25.3 / 0.0 / 2.3

## Sensitivity surface — pandas (6 detectable, 0 no-change cases)

mean runs on detectable cases / wrong+confident % / false alarm % on no-change cases

| queue_beta \ bisect_factor | 2.0 | 2.5 | 3.5 | 5.0 |
|---|---|---|---|---|
| 0.05 | 19.7 / 0.0 / 0.0 | 19.7 / 0.0 / 0.0 | 19.7 / 0.0 / 0.0 | 19.7 / 0.0 / 0.0 |
| 0.1 | 19.6 / 0.0 / 0.0 | 19.6 / 0.0 / 0.0 | 19.6 / 0.0 / 0.0 | 19.6 / 0.0 / 0.0 |
| 0.2 | 19.5 / 0.0 / 0.0 | 19.5 / 0.0 / 0.0 | 19.5 / 0.0 / 0.0 **(default)** | 19.5 / 0.0 / 0.0 |
| 0.3 | 19.5 / 0.0 / 0.0 | 19.5 / 0.0 / 0.0 | 19.5 / 0.0 / 0.0 | 19.5 / 0.0 / 0.0 |

October policy: 21.3 / 0.0 / 0.0

## Leave-one-case-out on SWE-fficiency

Setting picked on all SWE cases: queue_beta 0.3, bisect_factor 3.5. Picked per fold: (0.2, 2.0) x1, (0.3, 3.5) x22.

| quantity (detectable SWE cases) | estimate [95 % CI] |
|---|---|
| runs, October policy | 25.3 [16.2, 42.3] |
| runs, default (0.2, 3.5), in-sample | 21.9 [16.2, 32.2] |
| runs, setting re-picked without the scored case (held-out) | 21.8 [16.2, 32.1] |
| runs saved vs October, default in-sample | 3.4 [-0.1, 10.1] |
| runs saved vs October, held-out | 3.4 [-0.0, 10.2] |

## pandas as an untouched test set

pandas was recorded after the policy was fixed, so the default was never tuned on it.

| policy | runs [95 % CI] | wrong + confident % |
|---|---|---|
| October | 21.3 [16.7, 28.7] | 0.0 |
| default (0.2, 3.5) | 19.5 [16.7, 23.4] | 0.0 |
| picked on SWE (0.3, 3.5) | 19.5 [16.7, 23.4] | 0.0 |

runs saved vs October on pandas (default): 1.8 [0.0, 5.3]

