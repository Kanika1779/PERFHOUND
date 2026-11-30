# Live end-to-end test v2 — after the robustness fixes (2026-10-06)

Same cases as `results/e2e_live_v1/`, same machine (Linux cloud VM, 2 vCPU), `--no-llm`, BM25 only.
New in v2 (see `src/perfhound/search/scheduler.py` and `src/perfhound/coverage.py`):
1. **Execution-aware prior** — the benchmark is run once at `bad` under a profiler; commits that change none of the
   files the timed code runs are down-weighted (x0.05), they go to the back of the LLM shortlist, the LLM is told
   which files run, and no single commit may hold more than 50 % of the prior.
2. **Learned test error rate** — contradictory verdicts lower the confidence instead of being ignored.
3. **Fresh good/bad levels** during the search (drift).
4. **Parent check** — the culprit is measured against its parent in alternating pairs before it is reported.

| case | v1 result (runs) | v2 result (runs) | commits touching executed code |
|---|---|---|---|
| sympy-27051 | MATCH (18) | **MATCH, verified** ratio 0.157 (28) | 7 / 20 |
| sympy-21169 | MATCH (18) | **MATCH, verified** ratio 0.268 (25) | 1 / 20 |
| sympy-15909 | MATCH (20) | **MATCH, verified** ratio 0.642 (25) | 3 / 20 |
| xarray-9001 | **WRONG** #8536, "98.6 %" (26) | no significant change this run (ratio 0.92) -> no culprit named | 2 / 20 |
| networkx 3.2->3.3 (208 commits) | MATCH here (38); **WRONG on Windows** #7302 "95.8 %" (194) | **MATCH, verified** ratio 1.185 (53) | 28 / 208 |

v1 runs had no verification; the extra runs in v2 are the parent check (6-18 runs) plus one reference run per test.
networkx prior: the true culprit (#7298) was rank ~89 of 208 / 0.09 % before, rank 17 / 1.9 % after the
execution trace (it changes `networkx/utils/backends.py`, which every `nx.has_path` call runs through).

sympy-10919 (not re-run): the trace shows its workload executes only `sympy/core/numbers.py` and
`compatibility.py` — the workload PASTES its own copy of the partition code instead of importing it
(one of the 14/67 "paste a copy" workloads of the static audit), so it can never show the commit's effect.

Simulation (208 commits, 18 % change, wrong 57 % prior, 100 windows each):

| noise | old: correct / confident-WRONG / runs | new: correct / confident-WRONG / runs |
|---|---|---|
| 8 % | 0.97 / 0.03 / 52 | 1.00 / 0.00 / 92 |
| 12 % | 0.78 / 0.08 / 79 | 0.85 / 0.01 / 155 |
| 12 % + drift | 0.49 / 0.33 / 94 | 0.59 / 0.02 / 267 |

Honest cost: ~2-3x the benchmark runs. In exchange a wrong culprit is (almost) never reported as confident;
when the machine is too noisy the answer is "uncertain" with the top suspects.
