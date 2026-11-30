"""Execution-aware prior: which candidate commits change code the benchmark actually RUNS?

The benchmark is run once at `bad` under a profiler (BenchmarkRunner.trace_files): every repository
file a Python function was called from is recorded. A commit that touches none of those files
(docs, CI, tests, unrelated modules) can only change the timing indirectly (data files, build
settings, a C extension) - possible, so it is down-weighted, never removed (eps keeps it findable).

Why: retrieval ranks commits by WORDS shared with the benchmark. networkx 3.2 -> 3.3: the benchmark calls
`nx.has_path`; the culprit's message says "Transmogrify _dispatchable objects into functions" - no shared
words, rank ~89 of 208, so the LLM (shown only the top 10) never saw it, and its 57 % went to a commit
whose title said "Speed up". The culprit DOES change networkx/utils/backends.py, which every call runs
through. Execution, not vocabulary, decides whether a commit can matter.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from .gateway.models import CandidateCommit


def _norm(path: str) -> str:
    return path.replace("\\", "/").lower()


def touched_executed(commit: CandidateCommit, executed: set[str]) -> list[str]:
    """Files of `commit` that the benchmark executes (old path of a rename counts too)."""
    hits = []
    for f in commit.files:
        for p in (f.path, f.old_path):
            if p and _norm(p) in executed:
                hits.append(f.path)
                break
    return hits


def split_by_execution(cands: Sequence[CandidateCommit], executed: Iterable[str] | None
                       ) -> tuple[set[str], dict[str, list[str]]]:
    """-> (shas that touch executed code, sha -> those files). Empty set if `executed` is unknown."""
    if not executed:
        return set(), {}
    ex = {_norm(p) for p in executed}
    hits = {c.sha: touched_executed(c, ex) for c in cands}
    return {s for s, h in hits.items() if h}, {s: h for s, h in hits.items() if h}


def apply_execution_prior(probs: dict[str, float], touching: set[str], *, penalty: float = 0.05,
                          cap: float = 0.5) -> dict[str, float]:
    """Multiply commits that touch no executed file by `penalty`, cap any single commit at `cap`, renormalize.

    The cap keeps one confident guess (LLM or retrieval) from dominating the search: with 57 % on one wrong
    commit the first tests are spent there. 50 % is still a strong hint for a right guess.
    """
    out = {s: p * (1.0 if (not touching or s in touching) else penalty) for s, p in probs.items()}
    total = sum(out.values())
    out = {s: p / total for s, p in out.items()}
    for _ in range(10):                                     # water-filling: excess of capped ones spread
        over = {s for s, p in out.items() if p > cap}
        if not over or len(out) * cap < 1:
            break
        excess = sum(out[s] - cap for s in over)
        rest = sum(p for s, p in out.items() if s not in over)
        out = {s: (cap if s in over else p + excess * p / rest) for s, p in out.items()}
    return out
