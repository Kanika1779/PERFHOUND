# Perfhound result — networkx-dispatch

- **Repository:** https://github.com/networkx/networkx
- **Range:** `networkx-3.2` (good) → `networkx-3.3` (bad), direction: slower
- **Run:** 2026-10-06 14:08, Linux 6.18.44-fc-v70, Python 3.12.3, LLM off, GitHub off, 5 repetitions per run (mean), total 0.6 min

## Final answer

**✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298)**

Known culprit: `eec4012` → **MATCH ✅**

## Every step at a glance

| # | Step | Result | Status |
|---|---|---|---|
| 1 | Gateway: fetch commits | 208 commits, 0.8 s | ✅ |
| 2 | Code analysis | changed functions found in 136 of 208 commits | ✅ |
| 3 | Execution trace | benchmark runs 6 project files; 28 commits change them | ✅ |
| 4 | LLM scores every commit -> ranking | LLM off, top suspect `5d2bd43`; known culprit ranked 17 of 208 | ✅ |
| 5 | Calibration (good vs bad) | 4.932 ms → 6.563 ms, ratio 1.3307, 5 runs each | ✅ |
| 6 | Suspicion queue (parent vs suspect SPRT) | top 5 suspects all REJECTED -> bisection | ⚠️ |
| 7 | Bisection + SPRT | 8 tests; final check `eec4012` ratio 1.2086 -> ACCEPT | ✅ |
| · | Cost | 78 benchmark runs (10 calibration), 32.9 s | |
| 8 | Result | ✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298) | |

## Step 1 — Gateway

- good `networkx-3.2` = `aa2de1adec`, bad `networkx-3.3` = `7fdddfa2ca` (landed 2024-04-06)
- 208 first-parent commits, 0.8 s, 208 from cache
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
| 1 | `5d2bd43` | 16.1% | yes | Compare graphs for generator functions when running tests wi |  |
| 2 | `83030a6` | 10.8% | yes | Rename `_dispatch` to `_dispatchable` (#7193) |  |
| 3 | `5b9aec5` | 8.1% | yes | Add `mutates_input=` and `returns_graph=` to `_dispatchable` |  |
| 4 | `d68caf6` | 6.5% | yes | Ensure warnings related to changes in shortest_path returns  |  |
| 5 | `dd6d68e` | 5.4% | yes | Changed return types of shortest path methods to improve con |  |
| 6 | `e005b69` | 4.6% | yes | Undo change in return type of `single_target_shortest_path_l |  |
| 7 | `e517554` | 4.1% | yes | Fix #7339. `shortest_path` inconsisitent with warning (#7341 |  |
| 8 | `f336cf2` | 3.6% | yes | Add `nx.config` dict for configuring dispatching and backend |  |
| 9 | `0ed564b` | 3.3% | yes | Review and update `@nx._dispatchable` usage since 3.2.1 (#73 |  |
| 10 | `ce237b7` | 3.0% | yes | Drop Python 3.9 support (#7028) |  |

Known culprit `eec4012`: rank 17, probability 1.83%.

## Step 5 — Calibration

- good: 4.932 ms, bad: 6.563 ms, ratio **1.3307**, 5 runs each, noise ≈ 7.3 % per run
- change confirmed — localizing

## Step 6 — Suspicion queue (your flow: Reject / Continue / Accept)

Each top suspect of the ranking is benchmarked against its parent in alternating pairs. After every pair the SPRT adds the evidence (LLR): **Accept** at LLR ≥ +4.55 (culprit), **Reject** at LLR ≤ −2.99 (next suspect), otherwise **Continue** (one more pair).

| # | suspect | prior | pairs (continue) | measured ratio | expected | LLR | decision |
|---|---|---|---|---|---|---|---|
| 1 | `5d2bd43` Compare graphs for generator functions w | 16.1% | 2 | 0.9984 | 1.3307 | -3.98 | REJECT |
| 2 | `83030a6` Rename `_dispatch` to `_dispatchable` (# | 10.8% | 2 | 1.0194 | 1.3307 | -3.98 | REJECT |
| 3 | `5b9aec5` Add `mutates_input=` and `returns_graph= | 8.1% | 4 | 1.0866 | 1.3307 | -3.96 | REJECT |
| 4 | `d68caf6` Ensure warnings related to changes in sh | 6.5% | 2 | 1.0187 | 1.3307 | -3.98 | REJECT |
| 5 | `dd6d68e` Changed return types of shortest path me | 5.4% | 3 | 1.0309 | 1.3307 | -4.72 | REJECT |

## Step 7 — Bisection + SPRT (only if the queue rejected its suspects)

| test | position | commit | SPRT verdict | runs | top suspect after |
|---|---|---|---|---|---|
| 1 | 156 | `26cbde3` Add explicit targets of missing modules for i | bad | 2 | 11% |
| 2 | 92 | `e755ea7` Fix online docs for `_dispatch` (#7194) | good | 2 | 20% |
| 3 | 146 | `0ed564b` Review and update `@nx._dispatchable` usage s | good | 2 | 27% |
| 4 | 151 | `26ccbd7` CI: update upload-nightly-action to 0.5.0 (#7 | bad | 4 | 56% |
| 5 | 149 | `8cffd1e` CI: Group dependabot updates (#7308) | good | 2 | 75% |
| 6 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 4 | 90% |
| 7 | 149 | `8cffd1e` CI: Group dependabot updates (#7308) | good | 5 | 95% |
| 8 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 7 | 98% |

Final check of the bisection result, parent vs culprit (paired SPRT):

| candidate | parent | pairs | measured ratio | expected ratio | LLR | decision |
|---|---|---|---|---|---|---|
| `eec4012` | `8cffd1e` | 3 | 1.2086 | 1.1607 | +3.16 | ACCEPT |

Total: 78 benchmark runs (10 for calibration), 32.9 s.

## Step 8 — Culprit and its information

- **Commit:** `eec4012d14ec04467f13712b55ea03be53718136`
- **Title:** Transmogrify `_dispatchable` objects into functions (#7298)
- **Author:** Erik Welch, **date:** 2024-02-23 (landed 2024-02-23)
- **Confidence:** 97.8%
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
