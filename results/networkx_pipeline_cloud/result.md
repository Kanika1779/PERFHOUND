# Perfhound result — networkx-dispatch

> Example run on a Linux cloud VM with the LLM and GitHub OFF. Re-run on your own machine for the real result (see command at the end).

- **Repository:** https://github.com/networkx/networkx
- **Range:** `networkx-3.2` (good) → `networkx-3.3` (bad), direction: slower
- **Run:** 2026-10-06 13:37, Linux 6.18.44-fc-v70, Python 3.12.3, LLM off, GitHub off, total 0.5 min

## Final answer

**✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298)**

Known culprit: `eec4012` → **MATCH ✅**

## Every step at a glance

| # | Step | Result | Status |
|---|---|---|---|
| 1 | Gateway: fetch commits | 208 commits, 0.89 s | ✅ |
| 2 | Code analysis | changed functions found in 136 of 208 commits | ✅ |
| 3 | Execution trace | benchmark runs 6 project files; 28 commits change them | ✅ |
| 4 | Retrieval + LLM ranking | LLM off, top suspect `5d2bd43`; known culprit ranked 17 of 208 | ✅ |
| 5 | Calibration (good vs bad) | 5.484 ms → 6.444 ms, ratio 1.175, 16 runs each | ✅ |
| 6 | Search (bisection + SPRT) | 8 tests, 86 benchmark runs incl. calibration | ✅ |
| 7 | Parent check | 1 check(s); last: `eec4012` ratio 1.2275 (expected 1.2763) → jump confirmed | ✅ |
| 8 | Result | ✅ culprit `eec4012` — Transmogrify `_dispatchable` objects into functions (#7298) | |

## Step 1 — Gateway

- good `networkx-3.2` = `aa2de1adec`, bad `networkx-3.3` = `7fdddfa2ca` (landed 2024-04-06)
- 208 first-parent commits, 0.89 s, 208 from cache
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

## Step 4 — Retrieval + LLM ranking (prior)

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

- good: 5.484 ms, bad: 6.444 ms, ratio **1.175**, 16 runs each, noise ≈ 12.9 % per run
- change confirmed — localizing

## Step 6 — Search

| test | position | commit | verdict | runs | top suspect after |
|---|---|---|---|---|---|
| 1 | 108 | `83030a6` Rename `_dispatch` to `_dispatchable` (#7193) | good | 8 | 16% |
| 2 | 159 | `c339da9` Fix empty GraphML attribute is not parsed (#7 | bad | 4 | 30% |
| 3 | 151 | `26ccbd7` CI: update upload-nightly-action to 0.5.0 (#7 | bad | 4 | 23% |
| 4 | 136 | `3c0f096` Update docstring formatter (#7276) | good | 3 | 43% |
| 5 | 146 | `0ed564b` Review and update `@nx._dispatchable` usage s | good | 5 | 53% |
| 6 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 4 | 75% |
| 7 | 149 | `8cffd1e` CI: Group dependabot updates (#7308) | good | 4 | 89% |
| 8 | 150 | `eec4012` Transmogrify `_dispatchable` objects into fun | bad | 4 | 95% |

Total: 8 tests, 86 benchmark runs (32 for calibration), 26.3 s.

## Step 7 — Parent check

| candidate | parent | pairs | measured ratio | expected ratio | result |
|---|---|---|---|---|---|
| `eec4012` | `8cffd1e` | 5 | 1.2275 | 1.2763 | jump confirmed |

## Step 8 — Culprit and its information

- **Commit:** `eec4012d14ec04467f13712b55ea03be53718136`
- **Title:** Transmogrify `_dispatchable` objects into functions (#7298)
- **Author:** Erik Welch, **date:** 2024-02-23 (landed 2024-02-23)
- **Confidence:** 95.0%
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

Re-run: `python scripts/pipeline_report.py examples/networkx_regression.yaml --out results/networkx_pipeline --github --expected eec4012`
