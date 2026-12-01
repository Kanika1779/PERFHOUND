# Search comparison by size of change

source: `results/search_pandas_v1/runs.csv` (6 cases, 50 replays per case and method)

## All cases with a detectable change — 6 cases

| method | correct | wrong + confident | unresolved | said no change | mean runs | median runs |
|---|---|---|---|---|---|---|
| bisect1 | 0.993 | 0.007 | 0.000 | 0.000 | 14.5 | 14.0 |
| bisect5 | 0.997 | 0.003 | 0.000 | 0.000 | 31.8 | 30.0 |
| pba_uniform | 1.000 | 0.000 | 0.000 | 0.000 | 35.7 | 35.0 |
| pba_retrieval | 1.000 | 0.000 | 0.000 | 0.000 | 30.6 | 29.0 |
| pba_llm | 1.000 | 0.000 | 0.000 | 0.000 | 27.0 | 29.0 |
| hybrid_2026_10 | 1.000 | 0.000 | 0.000 | 0.000 | 21.3 | 16.0 |
| perfhound | 1.000 | 0.000 | 0.000 | 0.000 | 19.5 | 16.0 |

## Small changes (< 30 %) — 4 cases

| method | correct | wrong + confident | unresolved | said no change | mean runs | median runs |
|---|---|---|---|---|---|---|
| bisect1 | 0.990 | 0.010 | 0.000 | 0.000 | 14.7 | 15.0 |
| bisect5 | 0.995 | 0.005 | 0.000 | 0.000 | 32.8 | 35.0 |
| pba_uniform | 1.000 | 0.000 | 0.000 | 0.000 | 36.0 | 35.0 |
| pba_retrieval | 1.000 | 0.000 | 0.000 | 0.000 | 30.6 | 29.0 |
| pba_llm | 1.000 | 0.000 | 0.000 | 0.000 | 26.0 | 23.0 |
| hybrid_2026_10 | 1.000 | 0.000 | 0.000 | 0.000 | 23.0 | 16.0 |
| perfhound | 1.000 | 0.000 | 0.000 | 0.000 | 20.3 | 16.0 |

## Big changes (>= 30 %) — 2 cases

| method | correct | wrong + confident | unresolved | said no change | mean runs | median runs |
|---|---|---|---|---|---|---|
| bisect1 | 1.000 | 0.000 | 0.000 | 0.000 | 14.0 | 14.0 |
| bisect5 | 1.000 | 0.000 | 0.000 | 0.000 | 30.0 | 30.0 |
| pba_uniform | 1.000 | 0.000 | 0.000 | 0.000 | 35.0 | 35.0 |
| pba_retrieval | 1.000 | 0.000 | 0.000 | 0.000 | 30.5 | 30.5 |
| pba_llm | 1.000 | 0.000 | 0.000 | 0.000 | 29.0 | 29.0 |
| hybrid_2026_10 | 1.000 | 0.000 | 0.000 | 0.000 | 18.0 | 18.0 |
| perfhound | 1.000 | 0.000 | 0.000 | 0.000 | 18.0 | 18.0 |

## No change between good and bad on this machine — 0 cases

| method | correct | wrong + confident | unresolved | said no change | mean runs | median runs |
|---|---|---|---|---|---|---|

## Case-level 95 % confidence intervals (cluster bootstrap over cases)

Replays of one case are not independent histories, so every interval resamples CASES (10 000 times);
each case counts once, with its mean over replays. 'cases wrong' = cases with >= 1 wrong confident answer.

**detectable** (6 cases)

| method | correct % [95 % CI] | wrong + confident % [95 % CI] | runs [95 % CI] | cases wrong |
|---|---|---|---|---|
| bisect1 | 99.3 [98.7, 100.0] | 0.7 [0.0, 1.3] | 14.5 [14.2, 14.8] | 2/6 |
| bisect5 | 99.7 [99.0, 100.0] | 0.3 [0.0, 1.0] | 31.8 [30.2, 33.5] | 1/6 |
| pba_uniform | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 35.7 [33.6, 38.3] | 0/6 |
| pba_retrieval | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 30.6 [29.1, 32.6] | 0/6 |
| pba_llm | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 27.0 [23.6, 29.9] | 0/6 |
| hybrid_2026_10 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 21.3 [16.7, 28.7] | 0/6 |
| perfhound | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 19.5 [16.7, 23.4] | 0/6 |

**small** (4 cases)

| method | correct % [95 % CI] | wrong + confident % [95 % CI] | runs [95 % CI] | cases wrong |
|---|---|---|---|---|
| bisect1 | 99.0 [98.0, 100.0] | 1.0 [0.0, 2.0] | 14.7 [14.2, 15.0] | 2/4 |
| bisect5 | 99.5 [98.5, 100.0] | 0.5 [0.0, 1.5] | 32.8 [30.5, 35.0] | 1/4 |
| pba_uniform | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 36.0 [32.8, 39.9] | 0/4 |
| pba_retrieval | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 30.6 [29.0, 33.5] | 0/4 |
| pba_llm | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 26.0 [21.7, 30.3] | 0/4 |
| hybrid_2026_10 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 23.0 [16.1, 33.1] | 0/4 |
| perfhound | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 20.3 [16.1, 25.2] | 0/4 |

Paired, detectable cases: git bisect minus Perfhound wrong-confident rate = 0.7 points [95 % CI 0.0, 1.3].
Paired, detectable cases: careful git bisect (5 runs/step) minus Perfhound runs = 12.3 [95 % CI 9.4, 15.6].

## Per case (correct share / mean runs)

| case | culprit ratio | group | bisect1 | bisect5 | pba_uniform | pba_retrieval | pba_llm | hybrid_2026_10 | perfhound |
|---|---|---|---|---|---|---|---|---|---|
| pandas-asv-141__n20_k03 | 1.301 | big | 1.00 / 14.0 | 1.00 / 30.0 | 1.00 / 35.0 | 1.00 / 29.0 | 1.00 / 29.0 | 1.00 / 16.0 | 1.00 / 16.0 |
| pandas-asv-46__n20_k16 | 1.214 | small | 0.98 / 14.9 | 0.98 / 31.0 | 1.00 / 41.6 | 1.00 / 35.0 | 1.00 / 28.6 | 1.00 / 21.0 | 1.00 / 20.7 |
| pandas-asv-55__n20_k05 | 1.432 | big | 1.00 / 14.0 | 1.00 / 30.0 | 1.00 / 35.0 | 1.00 / 32.0 | 1.00 / 29.0 | 1.00 / 20.0 | 1.00 / 20.0 |
| pandas-asv-70__n20_k11 | 1.134 | small | 1.00 / 14.0 | 1.00 / 30.0 | 1.00 / 35.0 | 1.00 / 29.0 | 1.00 / 23.0 | 1.00 / 16.0 | 1.00 / 16.0 |
| pandas-asv-84__n20_k02 | 1.189 | small | 0.98 / 15.0 | 1.00 / 35.0 | 1.00 / 35.4 | 1.00 / 29.2 | 1.00 / 20.4 | 1.00 / 16.3 | 1.00 / 16.3 |
| pandas-asv-86__n20_k01 | 1.124 | small | 1.00 / 15.0 | 1.00 / 35.0 | 1.00 / 32.0 | 1.00 / 29.1 | 1.00 / 32.0 | 1.00 / 38.8 | 1.00 / 28.2 |
