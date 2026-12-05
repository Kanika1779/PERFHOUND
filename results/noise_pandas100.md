# Noise injection: results/windows_pandas100_truth (5 cases), priors results/priors_pandas100_bm25.jsonl, 50 replays

| added sigma | method | correct % | wrong+confident % [95 % CI] | mean runs | reuse % |
|---|---|---|---|---|---|
| 0 | bisect1 | 99.6 | 0.4 [0.0, 1.2] | 16.8 | 0 |
| 0 | bisect5 | 100.0 | 0.0 [0.0, 0.0] | 44.0 | 0 |
| 0 | pba_uniform | 100.0 | 0.0 [0.0, 0.0] | 43.3 | 5 |
| 0 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 27.4 | 0 |
| 0.05 | bisect1 | 62.4 | 37.6 [9.2, 66.0] | 17.2 | 0 |
| 0.05 | bisect5 | 84.0 | 16.0 [0.8, 40.8] | 44.2 | 0 |
| 0.05 | pba_uniform | 100.0 | 0.0 [0.0, 0.0] | 64.1 | 18 |
| 0.05 | perfhound | 99.2 | 0.4 [0.0, 1.2] | 43.7 | 13 |
| 0.1 | bisect1 | 34.4 | 63.6 [39.6, 85.2] | 21.1 | 0 |
| 0.1 | bisect5 | 63.6 | 34.4 [10.8, 58.0] | 47.6 | 0 |
| 0.1 | pba_uniform | 91.6 | 0.0 [0.0, 0.0] | 146.7 | 40 |
| 0.1 | perfhound | 94.0 | 2.0 [0.4, 4.0] | 117.8 | 37 |
| 0.15 | bisect1 | 17.6 | 62.4 [48.4, 76.4] | 26.8 | 0 |
| 0.15 | bisect5 | 40.4 | 39.6 [25.2, 55.6] | 48.4 | 0 |
| 0.15 | pba_uniform | 72.8 | 0.4 [0.0, 1.2] | 194.9 | 56 |
| 0.15 | perfhound | 74.0 | 1.2 [0.0, 2.8] | 148.0 | 48 |
