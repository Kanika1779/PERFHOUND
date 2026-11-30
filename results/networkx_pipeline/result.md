# Perfhound result — networkx-dispatch

- **Repository:** https://github.com/networkx/networkx
- **Range:** `networkx-3.2` (good) → `networkx-3.3` (bad), direction: slower
- **Run:** 2026-10-06 19:49, Windows 11, Python 3.12.1, LLM on, GitHub on, 20 repetitions per run (min), total 1.7 min

## Final answer

**✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298)**

Known culprit: `eec4012` → **MATCH ✅**

## Every step at a glance

| # | Step | Result | Status |
|---|---|---|---|
| 1 | Gateway: fetch commits | 208 commits, 195 with a PR (0 GitHub requests), 2.42 s | ✅ |
| 2 | Code analysis | changed functions found in 136 of 208 commits | ✅ |
| 3 | Execution trace | benchmark runs 6 project files; 28 commits change them | ✅ |
| 4 | LLM scores every commit -> ranking | LLM scored 208 of 208 commits, top suspect `6e84e1e`; known culprit ranked 5 of 208 | ✅ |
| 5 | Calibration (good vs bad) | 4.998 ms → 5.926 ms, ratio 1.1857, 8 runs each | ✅ |
| 6 | Suspicion queue (parent vs suspect SPRT) | suspect #5 `eec4012` ACCEPTED after 5 check(s) | ✅ |
| 7 | Bisection + SPRT | not needed (queue found it) | — |
| · | Cost | 50 benchmark runs (16 calibration), 102.4 s | |
| 8 | Result | ✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298) | |

## Step 1 — Gateway

- good `networkx-3.2` = `aa2de1adec`, bad `networkx-3.3` = `7fdddfa2ca` (landed 2024-04-06)
- 208 first-parent commits, 2.42 s, 208 from cache
- GitHub: 195 commits with a PR, 0 requests
- full data: `range.json`

## Step 2 — Code analysis

- 136 of 208 commits change, add or delete at least one function (Python/Java parser)

## Step 3 — Execution trace

The timed benchmark code runs Python code in these 6 project files:

- `networkx/algorithms/shortest_paths/generic.py`
- `networkx/algorithms/shortest_paths/unweighted.py`
- `networkx/classes/coreviews.py`
- `networkx/classes/graph.py`
- `networkx/utils/backends.py`
- `networkx/utils/decorators.py`

28 of 208 commits change at least one of them; the others are down-weighted.

## Step 4 — LLM suspicion scores -> ranking (top 10 shown; every commit has a score in report.json)

| rank | commit | probability | runs benchmark code? | subject | LLM reason |
|---|---|---|---|---|---|
| 1 | `6e84e1e` | 17.4% | yes | ENH: Cache graphs objects when converting to a backend (#734 | Adds graph caching for backend conversions which changes execution paths and data structur |
| 2 | `dd6d68e` | 12.6% | yes | Changed return types of shortest path methods to improve con | Modifies return types of shortest path methods, but does not introduce execution overhead. |
| 3 | `5d2bd43` | 6.5% | yes | Compare graphs for generator functions when running tests wi | Adds backend generator comparison tests, unrelated to the path workload. |
| 4 | `28f3e9f` | 6.2% | yes | Avoid creating results with numpy scalars (re: NEP 51) (#728 | Avoids creating results with numpy scalars, adding some item() conversions. |
| 5 | `eec4012` **(known culprit)** | 6.0% | yes | Transmogrify `_dispatchable` objects into functions (#7298) | Wraps _dispatchable objects into functions, which could add minor overhead to dispatched c |
| 6 | `5b9aec5` | 6.0% | yes | Add `mutates_input=` and `returns_graph=` to `_dispatchable` | Adds mutates_input and returns_graph annotations to _dispatchable. |
| 7 | `d68caf6` | 5.6% | yes | Ensure warnings related to changes in shortest_path returns  | Adds warnings for shortest path return value changes. |
| 8 | `83030a6` | 4.9% | yes | Rename `_dispatch` to `_dispatchable` (#7193) | Renames _dispatch to _dispatchable across codebase. |
| 9 | `e005b69` | 4.9% | yes | Undo change in return type of `single_target_shortest_path_l | Reverts return type change of single_target_shortest_path_length. |
| 10 | `f336cf2` | 4.6% | yes | Add `nx.config` dict for configuring dispatching and backend | Introduces nx.config dictionary for dispatching and backends. |

## Step 5 — Calibration

- good: 4.998 ms, bad: 5.926 ms, ratio **1.1857**, 8 runs each, noise ≈ 7.9 % per run
- change confirmed — localizing

## Step 6 — Suspicion queue (your flow: Reject / Continue / Accept)

Each top suspect of the ranking is benchmarked against its parent in alternating pairs. After every pair the SPRT adds the evidence (LLR): **Accept** at LLR ≥ +4.55 (culprit), **Reject** at LLR ≤ −2.99 (next suspect), otherwise **Continue** (one more pair).

| # | suspect | prior | pairs (continue) | measured ratio | expected | LLR | decision |
|---|---|---|---|---|---|---|---|
| 1 | `6e84e1e` ENH: Cache graphs objects when convertin | 17.4% | 3 | 1.0046 | 1.1857 | -3.20 | REJECT |
| 2 | `dd6d68e` Changed return types of shortest path me | 12.6% | 4 | 1.0053 | 1.1857 | -3.09 | REJECT |
| 3 | `5d2bd43` Compare graphs for generator functions w | 6.5% | 3 | 0.9935 | 1.1857 | -3.49 | REJECT |
| 4 | `28f3e9f` Avoid creating results with numpy scalar | 6.2% | 3 | 0.9848 | 1.1857 | -3.49 | REJECT |
| 5 | `eec4012` Transmogrify `_dispatchable` objects int | 6.0% | 4 | 1.2163 | 1.1857 | +4.66 | **ACCEPT → culprit** |

## Step 7 — Bisection + SPRT (only if the queue rejected its suspects)

Not needed or not reached.

Total: 50 benchmark runs (16 for calibration), 102.4 s.

## Step 8 — Culprit and its information

- **Commit:** `eec4012d14ec04467f13712b55ea03be53718136`
- **Title:** Transmogrify `_dispatchable` objects into functions (#7298)
- **Author:** Erik Welch, **date:** 2024-02-23 (landed 2024-02-23)
- **Confidence:** 92.3%
- **Pull request:** #7298 — Transmogrify `_dispatchable` objects into functions https://github.com/networkx/networkx/pull/7298
- **Files changed (3):** `networkx/classes/tests/test_backends.py` (+13/-1), `networkx/utils/backends.py` (+10/-0), `networkx/utils/decorators.py` (+7/-1)
- **Functions changed:** `networkx.classes.tests.test_backends.test_pickle`, `networkx.utils.backends.<module>`, `networkx.utils.backends._dispatchable.__new__`, `networkx.utils.decorators.argmap.signature`, `+networkx.classes.tests.test_backends.test_dispatchable_are_functions`, `+networkx.utils.backends._do_nothing`

<details><summary>Full commit message</summary>

```
* Transmogrify `_dispatchable` objects into functions

* fix?
```
</details>

## Step 9 — Check against the known answer

- known culprit: `eec4012d14` — Transmogrify `_dispatchable` objects into functions (#7298)
- Perfhound: `eec4012d14` (confident) → **MATCH**
- the known answer was used ONLY here, never by the search

---
Files: `report.json` (everything above, machine-readable), `range.json` (all commits), `run.log` (console output).
