# Ground truth by exhaustive measurement

source: `results/windows` (23 complete windows). Clear: 14, weak: 4, no change: 5. Among clear windows the reported culprit is the measured one in 14 of 14.

| case | verdict | measured k | reported k | agree | effect | t | local t | stability | other change |
|---|---|---|---|---|---|---|---|---|---|
| dask__dask-10922__real_n20_k02 | clear | 2 | 2 | yes | 0.2267 | -50.8 | -31.9 | 1.0 |  |
| dask__dask-5884__real_n20_k13 | weak | 13 | 13 | yes | 0.9129 | -4.8 | -0.8 | 0.464 |  |
| dask__dask-5933__real_n20_k12 | weak | 15 | 12 | NO | 0.9577 | -5.7 | -1.8 | 0.6 |  |
| dask__dask-6491__real_n20_k05 | clear | 5 | 5 | yes | 0.0635 | -416.8 | -263.7 | 1.0 |  |
| dask__dask-7023__real_n20_k05 | clear | 5 | 5 | yes | 0.0994 | -58.9 | -35.8 | 1.0 |  |
| pydata__xarray-9001__real_n20_k18 | weak | 14 | 18 | NO | 0.8001 | -3.4 | -1.2 | 0.239 |  |
| sympy__sympy-10621__real_n20_k14 | none | 1 | 14 | NO | 0.9587 | -1.7 | -2.4 | 0.516 |  |
| sympy__sympy-12640__real_n20_k16 | none | 20 | 16 | NO | 0.9368 | -2.7 | -1.3 | 0.302 |  |
| sympy__sympy-15909__real_n20_k18 | clear | 18 | 18 | yes | 0.6304 | -28.7 | -5.6 | 0.997 |  |
| sympy__sympy-17916__real_n20_k03 | clear | 3 | 3 | yes | 0.5677 | -36.1 | -12.2 | 1.0 |  |
| sympy__sympy-18276__real_n20_k13 | none | 10 | 13 | NO | 1.0192 | 1.4 | 1.5 | 0.404 |  |
| sympy__sympy-18591__real_n20_k01 | clear | 1 | 1 | yes | 0.3373 | -114.6 | -7.9 | 1.0 |  |
| sympy__sympy-21006__real_n20_k11 | clear | 11 | 11 | yes | 0.0018 | -144.3 | -42.8 | 1.0 |  |
| sympy__sympy-21169__real_n20_k03 | clear | 3 | 3 | yes | 0.2725 | -152.3 | -75.5 | 1.0 |  |
| sympy__sympy-21391__real_n20_k07 | weak | 7 | 7 | yes | 1.1297 | 17.9 | 3.3 | 0.981 |  |
| sympy__sympy-21455__real_n20_k19 | none | 5 | 19 | NO | 1.0635 | 2.6 | 1.0 | 0.202 |  |
| sympy__sympy-21954__real_n20_k05 | clear | 5 | 5 | yes | 0.3308 | -230.7 | -105.7 | 1.0 |  |
| sympy__sympy-24485__real_n20_k03 | clear | 3 | 3 | yes | 0.0828 | -105.6 | -28.0 | 1.0 |  |
| sympy__sympy-24884__real_n20_k11 | none | 17 | 11 | NO | 0.9125 | -2.8 | -2.2 | 0.352 |  |
| sympy__sympy-25452__real_n20_k17 | clear | 17 | 17 | yes | 0.8334 | -32.9 | -10.7 | 1.0 |  |
| sympy__sympy-25591__real_n20_k16 | clear | 16 | 16 | yes | 0.625 | -27.8 | -7.9 | 1.0 |  |
| sympy__sympy-26367__real_n20_k10 | clear | 10 | 10 | yes | 0.0701 | -140.2 | -45.1 | 1.0 |  |
| sympy__sympy-27051__real_n20_k18 | clear | 18 | 18 | yes | 0.1704 | -225.7 | -84.4 | 1.0 |  |
