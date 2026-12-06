# Pairwise ablation of the statistical safeguards (scripts/ablation_pairs.py)

## pandas n20, sigma 0.10 (6 cases x 50 replays)

| removed | wrong+conf (count) | wrong+conf % [95 % CI] | mean runs |
|---|---|---|---|
| full | 2/300 | 0.7 [0.0, 2.0] | 78.7 |
| -sprt | 2/300 | 0.7 [0.0, 2.0] | 75.8 |
| -auto_error | 3/300 | 1.0 [0.0, 2.3] | 67.2 |
| -anchor | 2/300 | 0.7 [0.0, 2.0] | 65.5 |
| -confirm | 3/300 | 1.0 [0.0, 2.3] | 56.9 |
| -soft | 3/300 | 1.0 [0.0, 2.3] | 60.5 |
| -sprt -auto_error | 2/300 | 0.7 [0.0, 2.0] | 68.9 |
| -sprt -anchor | 2/300 | 0.7 [0.0, 2.0] | 69.0 |
| -sprt -confirm | 2/300 | 0.7 [0.0, 2.0] | 55.1 |
| -sprt -soft | 3/300 | 1.0 [0.0, 2.3] | 61.0 |
| -auto_error -anchor | 2/300 | 0.7 [0.0, 2.0] | 61.4 |
| -auto_error -confirm | 4/300 | 1.3 [0.0, 2.7] | 51.3 |
| -auto_error -soft | 3/300 | 1.0 [0.0, 2.3] | 60.5 |
| -anchor -confirm | 4/300 | 1.3 [0.3, 2.7] | 50.1 |
| -anchor -soft | 4/300 | 1.3 [0.3, 2.7] | 57.1 |
| -confirm -soft | 15/300 | 5.0 [2.3, 7.3] | 47.8 |
| -all five | 26/300 | 8.7 [4.0, 13.7] | 44.7 |

## pandas n100, sigma 0.05 (5 cases x 50 replays)

| removed | wrong+conf (count) | wrong+conf % [95 % CI] | mean runs |
|---|---|---|---|
| full | 1/250 | 0.4 [0.0, 1.2] | 43.7 |
| -sprt | 1/250 | 0.4 [0.0, 1.2] | 49.3 |
| -auto_error | 1/250 | 0.4 [0.0, 1.2] | 41.1 |
| -anchor | 2/250 | 0.8 [0.0, 1.6] | 40.5 |
| -confirm | 1/250 | 0.4 [0.0, 1.2] | 39.1 |
| -soft | 2/250 | 0.8 [0.0, 1.6] | 36.6 |
| -sprt -auto_error | 1/250 | 0.4 [0.0, 1.2] | 46.4 |
| -sprt -anchor | 2/250 | 0.8 [0.0, 1.6] | 52.8 |
| -sprt -confirm | 4/250 | 1.6 [0.0, 3.2] | 45.3 |
| -sprt -soft | 2/250 | 0.8 [0.0, 1.6] | 41.1 |
| -auto_error -anchor | 1/250 | 0.4 [0.0, 1.2] | 38.8 |
| -auto_error -confirm | 5/250 | 2.0 [0.0, 4.4] | 36.9 |
| -auto_error -soft | 2/250 | 0.8 [0.0, 1.6] | 36.6 |
| -anchor -confirm | 2/250 | 0.8 [0.0, 1.6] | 34.9 |
| -anchor -soft | 1/250 | 0.4 [0.0, 1.2] | 36.0 |
| -confirm -soft | 13/250 | 5.2 [0.0, 12.4] | 33.3 |
| -all five | 14/250 | 5.6 [0.4, 12.4] | 38.3 |

