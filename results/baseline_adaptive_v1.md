# Stronger baseline: adaptive git bisect (cap 10 runs/step), 50 replays

| dataset | added sigma | method | correct % | wrong+confident % [95 % CI] | mean runs |
|---|---|---|---|---|---|
| swe (14 clear) | 0 | git bisect | 97.7 | 2.3 [0.0, 5.9] | 14.2 |
| swe (14 clear) | 0 | careful (5/step) | 100.0 | 0.0 [0.0, 0.0] | 30.7 |
| swe (14 clear) | 0 | adaptive bisect | 100.0 | 0.0 [0.0, 0.0] | 23.1 |
| swe (14 clear) | 0 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 16.4 |
| swe (14 clear) | 0.05 | git bisect | 96.7 | 3.3 [0.6, 6.9] | 14.2 |
| swe (14 clear) | 0.05 | careful (5/step) | 100.0 | 0.0 [0.0, 0.0] | 30.7 |
| swe (14 clear) | 0.05 | adaptive bisect | 99.9 | 0.1 [0.0, 0.4] | 23.7 |
| swe (14 clear) | 0.05 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 16.7 |
| swe (14 clear) | 0.1 | git bisect | 93.4 | 6.4 [1.1, 13.9] | 14.5 |
| swe (14 clear) | 0.1 | careful (5/step) | 97.9 | 2.0 [0.0, 5.9] | 31.0 |
| swe (14 clear) | 0.1 | adaptive bisect | 99.1 | 0.7 [0.0, 2.1] | 25.1 |
| swe (14 clear) | 0.1 | perfhound | 99.7 | 0.1 [0.0, 0.4] | 18.6 |
| pandas n20 (6 clear) | 0 | git bisect | 99.3 | 0.7 [0.0, 1.3] | 14.5 |
| pandas n20 (6 clear) | 0 | careful (5/step) | 99.7 | 0.3 [0.0, 1.0] | 31.8 |
| pandas n20 (6 clear) | 0 | adaptive bisect | 99.7 | 0.3 [0.0, 1.0] | 24.1 |
| pandas n20 (6 clear) | 0 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 23.4 |
| pandas n20 (6 clear) | 0.05 | git bisect | 74.0 | 26.0 [10.3, 41.7] | 15.4 |
| pandas n20 (6 clear) | 0.05 | careful (5/step) | 94.3 | 5.7 [1.3, 10.7] | 32.8 |
| pandas n20 (6 clear) | 0.05 | adaptive bisect | 98.7 | 1.3 [0.3, 2.7] | 31.2 |
| pandas n20 (6 clear) | 0.05 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 30.7 |
| pandas n20 (6 clear) | 0.1 | git bisect | 42.0 | 52.7 [38.7, 65.3] | 20.9 |
| pandas n20 (6 clear) | 0.1 | careful (5/step) | 69.0 | 25.7 [12.7, 36.7] | 37.0 |
| pandas n20 (6 clear) | 0.1 | adaptive bisect | 83.0 | 11.7 [4.0, 19.7] | 42.6 |
| pandas n20 (6 clear) | 0.1 | perfhound | 94.0 | 0.7 [0.0, 2.0] | 78.7 |
| pandas n100 (5 clear) | 0 | git bisect | 99.6 | 0.4 [0.0, 1.2] | 16.8 |
| pandas n100 (5 clear) | 0 | careful (5/step) | 100.0 | 0.0 [0.0, 0.0] | 44.0 |
| pandas n100 (5 clear) | 0 | adaptive bisect | 100.0 | 0.0 [0.0, 0.0] | 32.4 |
| pandas n100 (5 clear) | 0 | perfhound | 100.0 | 0.0 [0.0, 0.0] | 27.4 |
| pandas n100 (5 clear) | 0.05 | git bisect | 62.4 | 37.6 [9.2, 66.0] | 17.2 |
| pandas n100 (5 clear) | 0.05 | careful (5/step) | 84.0 | 16.0 [0.8, 40.8] | 44.2 |
| pandas n100 (5 clear) | 0.05 | adaptive bisect | 91.6 | 8.4 [0.0, 24.4] | 41.7 |
| pandas n100 (5 clear) | 0.05 | perfhound | 99.2 | 0.4 [0.0, 1.2] | 43.7 |
| pandas n100 (5 clear) | 0.1 | git bisect | 34.4 | 63.6 [39.6, 85.2] | 21.1 |
| pandas n100 (5 clear) | 0.1 | careful (5/step) | 63.6 | 34.4 [10.8, 58.0] | 47.6 |
| pandas n100 (5 clear) | 0.1 | adaptive bisect | 76.0 | 22.0 [2.4, 46.0] | 55.9 |
| pandas n100 (5 clear) | 0.1 | perfhound | 94.0 | 2.0 [0.4, 4.0] | 117.8 |
