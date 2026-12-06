# Independent recordings (scripts/independent_validation.py)

GitHub runner CPUs (jobs): AMD EPYC 7763 64-Core Processor (13); AMD EPYC 9V45 96-Core Processor (6); AMD EPYC 9V74 80-Core Processor (7); INTEL(R) XEON(R) PLATINUM 8573C (1); Intel(R) Xeon(R) 6975P-C (1)

## GitHub runners, session 1 (SWE, 14)

verdicts on this recording: {'clear': 14, 'weak': 0, 'none': 0}; clear and same change point as the original: 14/14
machine noise (median within-commit sd of log): 0.017 (original recording 0.059)
endpoint shift, extra vs round samples (max |log|): 0.051

| case | verdict | measured k | truth k | effect here | effect original |
|---|---|---|---|---|---|
| dask__dask-10922 | clear | 2 | 2 | 0.328 | 0.230 |
| dask__dask-6491 | clear | 5 | 5 | 0.369 | 0.064 |
| dask__dask-7023 | clear | 5 | 5 | 0.189 | 0.221 |
| sympy__sympy-15909 | clear | 18 | 18 | 0.631 | 0.621 |
| sympy__sympy-17916 | clear | 3 | 3 | 0.554 | 0.560 |
| sympy__sympy-18591 | clear | 1 | 1 | 0.347 | 0.327 |
| sympy__sympy-21006 | clear | 11 | 11 | 0.003 | 0.003 |
| sympy__sympy-21169 | clear | 3 | 3 | 0.275 | 0.272 |
| sympy__sympy-21954 | clear | 5 | 5 | 0.360 | 0.329 |
| sympy__sympy-24485 | clear | 3 | 3 | 0.084 | 0.078 |
| sympy__sympy-25452 | clear | 17 | 17 | 0.838 | 0.823 |
| sympy__sympy-25591 | clear | 16 | 16 | 0.551 | 0.637 |
| sympy__sympy-26367 | clear | 10 | 10 | 0.091 | 0.075 |
| sympy__sympy-27051 | clear | 18 | 18 | 0.197 | 0.172 |

Replay on this recording, no added noise, truth from the original recording:

| method | correct | wrong+confident (count, %, 95 % CI) | unresolved | no change | mean runs | reuse % |
|---|---|---|---|---|---|---|
| git bisect | 690/700 | 10/700 (1.4 %, 0.0–4.3) | 0 | 0 | 14.1 | 0 |
| careful git bisect | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 30.7 | 0 |
| adaptive git bisect | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 22.5 | 0 |
| Perfhound, no prior | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 35.0 | 3 |
| Perfhound | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 16.0 | 0 |

## GitHub runners, session 2 (SWE, 14)

verdicts on this recording: {'clear': 14, 'weak': 0, 'none': 0}; clear and same change point as the original: 14/14
machine noise (median within-commit sd of log): 0.017 (original recording 0.059)
endpoint shift, extra vs round samples (max |log|): 0.059

| case | verdict | measured k | truth k | effect here | effect original |
|---|---|---|---|---|---|
| dask__dask-10922 | clear | 2 | 2 | 0.336 | 0.230 |
| dask__dask-6491 | clear | 5 | 5 | 0.272 | 0.064 |
| dask__dask-7023 | clear | 5 | 5 | 0.201 | 0.221 |
| sympy__sympy-15909 | clear | 18 | 18 | 0.627 | 0.621 |
| sympy__sympy-17916 | clear | 3 | 3 | 0.557 | 0.560 |
| sympy__sympy-18591 | clear | 1 | 1 | 0.346 | 0.327 |
| sympy__sympy-21006 | clear | 11 | 11 | 0.002 | 0.003 |
| sympy__sympy-21169 | clear | 3 | 3 | 0.290 | 0.272 |
| sympy__sympy-21954 | clear | 5 | 5 | 0.349 | 0.329 |
| sympy__sympy-24485 | clear | 3 | 3 | 0.079 | 0.078 |
| sympy__sympy-25452 | clear | 17 | 17 | 0.831 | 0.823 |
| sympy__sympy-25591 | clear | 16 | 16 | 0.553 | 0.637 |
| sympy__sympy-26367 | clear | 10 | 10 | 0.090 | 0.075 |
| sympy__sympy-27051 | clear | 18 | 18 | 0.185 | 0.172 |

Replay on this recording, no added noise, truth from the original recording:

| method | correct | wrong+confident (count, %, 95 % CI) | unresolved | no change | mean runs | reuse % |
|---|---|---|---|---|---|---|
| git bisect | 688/700 | 12/700 (1.7 %, 0.0–5.1) | 0 | 0 | 14.2 | 0 |
| careful git bisect | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 30.7 | 0 |
| adaptive git bisect | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 22.5 | 0 |
| Perfhound, no prior | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 35.1 | 4 |
| Perfhound | 700/700 | 0/700 (0.0 %, 0.0–0.0) | 0 | 0 | 16.1 | 0 |

## laptop under real load (pandas 100, 3), all endpoint samples

verdicts on this recording: {'clear': 0, 'weak': 3, 'none': 0}; clear and same change point as the original: 0/3
machine noise (median within-commit sd of log): 0.140 (original recording 0.016)
endpoint shift, extra vs round samples (max |log|): 0.224

| case | verdict | measured k | truth k | effect here | effect original |
|---|---|---|---|---|---|
| pandas-asv-46 | weak | 66 | 66 | 1.217 | 1.231 |
| pandas-asv-70 | weak | 40 | 40 | 1.224 | 1.223 |
| pandas-asv-86 | weak | 62 | 62 | 1.214 | 1.158 |

Replay on this recording, no added noise, truth from the original recording:

| method | correct | wrong+confident (count, %, 95 % CI) | unresolved | no change | mean runs | reuse % |
|---|---|---|---|---|---|---|
| git bisect | 31/150 | 110/150 (73.3 %, 56.0–82.0) | 0 | 9 | 23.8 | 0 |
| careful git bisect | 52/150 | 89/150 (59.3 %, 32.0–82.0) | 0 | 9 | 48.0 | 0 |
| adaptive git bisect | 64/150 | 77/150 (51.3 %, 22.0–82.0) | 0 | 9 | 59.8 | 19 |
| Perfhound, no prior | 93/150 | 15/150 (10.0 %, 2.0–24.0) | 36 | 9 | 264.1 | 70 |
| Perfhound | 87/150 | 37/150 (24.7 %, 2.0–50.0) | 17 | 9 | 153.5 | 66 |

## laptop under real load (pandas 100, 3), endpoint samples from the interleaved rounds only

verdicts on this recording: {'clear': 0, 'weak': 3, 'none': 0}; clear and same change point as the original: 0/3
machine noise (median within-commit sd of log): 0.140 (original recording 0.016)
endpoint shift, extra vs round samples (max |log|): 0.000

| case | verdict | measured k | truth k | effect here | effect original |
|---|---|---|---|---|---|
| pandas-asv-46 | weak | 66 | 66 | 1.274 | 1.231 |
| pandas-asv-70 | weak | 40 | 40 | 1.149 | 1.223 |
| pandas-asv-86 | weak | 62 | 62 | 1.181 | 1.158 |

Replay on this recording, no added noise, truth from the original recording:

| method | correct | wrong+confident (count, %, 95 % CI) | unresolved | no change | mean runs | reuse % |
|---|---|---|---|---|---|---|
| git bisect | 26/150 | 121/150 (80.7 %, 66.0–92.0) | 0 | 3 | 20.9 | 18 |
| careful git bisect | 85/150 | 62/150 (41.3 %, 22.0–58.0) | 0 | 3 | 45.6 | 8 |
| adaptive git bisect | 70/150 | 77/150 (51.3 %, 42.0–60.0) | 0 | 3 | 57.8 | 27 |
| Perfhound, no prior | 99/150 | 25/150 (16.7 %, 8.0–30.0) | 32 | 3 | 245.6 | 75 |
| Perfhound | 143/150 | 1/150 (0.7 %, 0.0–2.0) | 8 | 3 | 92.5 | 57 |

