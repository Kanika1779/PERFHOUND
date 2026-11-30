# Perfhound result — networkx-dispatch

- **Repository:** https://github.com/networkx/networkx
- **Range:** `networkx-3.2` (good) → `networkx-3.3` (bad), direction: slower
- **Run:** 2026-10-06 19:57, Windows 11, Python 3.12.1, LLM on, GitHub on, 20 repetitions per run (min), total 0.8 min

## Final answer

**✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298)**

Known culprit: `eec4012` → **MATCH ✅**

## Every step at a glance

| # | Step | Result | Status |
|---|---|---|---|
| 1 | Gateway: fetch commits | 208 commits, 195 with a PR (0 GitHub requests), 1.13 s | ✅ |
| 2 | Code analysis | changed functions found in 136 of 208 commits | ✅ |
| 3 | Execution trace | benchmark runs 6 project files; 28 commits change them | ✅ |
| 4 | LLM scores every commit -> ranking | LLM scored 208 of 208 commits, top suspect `6e84e1e`; known culprit ranked 5 of 208 | ✅ |
| 5 | Calibration (good vs bad) | 4.882 ms → 5.928 ms, ratio 1.2142, 5 runs each | ✅ |
| 6 | Suspicion queue | skipped (strategy bisect) | — |
| 7 | Bisection + SPRT | 7 tests; final check `eec4012` ratio 1.3215 -> ACCEPT | ✅ |
| · | Cost | 36 benchmark runs (10 calibration), 44.4 s | |
| 8 | Result | ✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298) | |

## Step 1 — Gateway

- good `networkx-3.2` = `aa2de1adec`, bad `networkx-3.3` = `7fdddfa2ca` (landed 2024-04-06)
- 208 first-parent commits, 1.13 s, 208 from cache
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

- good: 4.882 ms, bad: 5.928 ms, ratio **1.2142**, 5 runs each, noise ≈ 4.6 % per run
- change confirmed — localizing

## Step 6 — Suspicion queue (your flow: Reject / Continue / Accept)

Not run.

## Step 7 — Bisection + SPRT (only if the queue rejected its suspects)

| test | position | commit | SPRT verdict | runs | top suspect after |
|---|---|---|---|---|---|
| 1 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 2 | 23% |
| 2 | 79 | `75c0345` updated See also sec of argmap class (#7163) | good | 2 | 20% |
| 3 | 115 | `7fc4fa5` Bump copyright year for 2024. (#7232) | good | 2 | 38% |
| 4 | 149 | `8cffd1e` CI: Group dependabot updates (#7308) | good | 2 | 58% |
| 5 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 2 | 85% |
| 6 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 2 | 91% |
| 7 | 149 | `8cffd1e` CI: Group dependabot updates (#7308) | good | 3 | 97% |

Final check of the bisection result, parent vs culprit (paired SPRT):

| candidate | parent | pairs | measured ratio | expected ratio | LLR | decision |
|---|---|---|---|---|---|---|
| `eec4012` | `8cffd1e` | 2 | 1.3215 | 1.2732 | +3.93 | ACCEPT |

Total: 36 benchmark runs (10 for calibration), 44.4 s.

## Step 8 — Culprit and its information

- **Commit:** `eec4012d14ec04467f13712b55ea03be53718136`
- **Title:** Transmogrify `_dispatchable` objects into functions (#7298)
- **Author:** Erik Welch, **date:** 2024-02-23 (landed 2024-02-23)
- **Confidence:** 97.1%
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
