# Live test v3 — the design flow: LLM scores every commit → suspicion queue → SPRT (Accept / Reject / Continue) → bisection fallback

Linux cloud VM, `--no-llm` here (no Gemini key on that machine), so the ranking = BM25 + execution trace.
Run `scripts/pipeline_report.py` on the laptop for the version with the LLM.

Strategy `hybrid` (default):
1. the LLM gives a suspicion score to EVERY commit (batches of 20) → ranking
2. calibration: good vs bad speed and noise
3. **queue**: the top 5 suspects, each benchmarked against its parent in alternating pairs; after every pair the
   SPRT decides **Accept** (culprit, LLR ≥ +4.55, α = 1 %), **Reject** (next suspect, LLR ≤ −2.99) or
   **Continue** (one more pair)
4. all 5 rejected → probabilistic bisection + SPRT over the rest, then the same paired SPRT confirms the result

| case | v2: bisection only (runs) | v3: hybrid (runs) | found by |
|---|---|---|---|
| sympy-27051 | MATCH (28) | **MATCH (16)** | queue suspect #1 |
| sympy-21169 | MATCH (25) | **MATCH (16)** | queue suspect #1 |
| sympy-15909 | MATCH (25) | **MATCH (20)** | queue suspect #2 (#1 rejected after 2 pairs) |
| networkx 3.2→3.3 (208) | MATCH (53) | **MATCH (78)** | 5 queue suspects rejected (BM25 ranking wrong), then bisection |

A right ranking cuts the runs by ~30-40 %; a wrong one costs the 5 rejected checks (networkx: +25 runs).
That is the research question in one table: the better the LLM ranks, the fewer benchmark runs.

Simulation (208 commits, 18 % change, 8 % noise, 60 windows): culprit ranked #1 → bisect 38 runs / hybrid 34;
ranked #3 → 61 / 59; ranking wrong → 92 / 100; flat → 88 / 88. All 100 % correct, 0 confident-wrong.
`--strategy queue` (walk the whole ranking, no bisection) is a bad idea when the ranking is wrong: 273-510 runs,
and testing hundreds of suspects at α = 1 % each gives 3-8 % false accepts. Kept only as an ablation.
