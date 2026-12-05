# Ground truth by exhaustive measurement

source: `results/windows_pandas100` (6 complete windows). Clear: 5, weak: 1, no change: 0. Among clear windows the reported culprit is the measured one in 5 of 5.

| case | verdict | measured k | reported k | agree | effect | t | local t | stability | other change |
|---|---|---|---|---|---|---|---|---|---|
| pandas-asv-141__n100_k71 | clear | 71 | 71 | yes | 1.3358 | 186.8 | 39.8 | 1.0 |  |
| pandas-asv-46__n100_k66 | clear | 66 | 66 | yes | 1.2546 | 29.4 | 8.6 | 1.0 |  |
| pandas-asv-55__n100_k65 | clear | 65 | 65 | yes | 1.434 | 291.9 | 34.1 | 1.0 |  |
| pandas-asv-70__n100_k40 | clear | 40 | 40 | yes | 1.2048 | 100.3 | 32.9 | 1.0 |  |
| pandas-asv-84__n100_k27 | weak | 27 | 27 | yes | 1.2181 | 17.4 | 3.2 | 0.957 |  |
| pandas-asv-86__n100_k62 | clear | 62 | 62 | yes | 1.1432 | 76.8 | 11.5 | 1.0 |  |
