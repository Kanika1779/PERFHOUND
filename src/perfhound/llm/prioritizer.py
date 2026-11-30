"""Combine retrieval and the LLM into a prior over EVERY candidate commit.

    R_i  = (1 / (rank_i + c)) / sum                      retrieval prior, all n commits
    L_i  = score_i / sum over the top-k                  LLM, top-k only (0 outside)
    p_i  = eps / n + (1 - eps) * (w * L_i + (1 - w) * R_i)

eps > 0 guarantees every commit keeps probability: the scheduler can still find a
culprit the retriever and LLM both missed - it just costs more benchmark runs.
If the LLM call fails, w = 0 for that case (retrieval prior) and the failure is recorded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence

from ..coverage import apply_execution_prior
from ..gateway.cases import RegressionCase
from ..rag.documents import CommitDocument
from ..rag.retriever import RankedCandidate
from .client import LLMError
from .prompt import SCHEMA, build_prompt

MIN_SCORE = 0.01   # an LLM "0" means "unlikely", not "impossible"


@dataclass
class Prior:
    probs: dict[str, float]                       # sha -> probability, sums to 1, every candidate > 0
    positions: dict[str, int]
    llm_scores: dict[str, float] = field(default_factory=dict)   # sha -> raw LLM score (top-k only)
    reasons: dict[str, str] = field(default_factory=dict)
    llm_ok: bool = False
    error: str | None = None

    def ranking(self) -> list[str]:
        """Most probable first; ties -> later commit first (same rule as retrieval)."""
        return sorted(self.probs, key=lambda s: (-self.probs[s], -self.positions[s]))

    def rank_of(self, sha: str) -> int:
        return self.ranking().index(sha) + 1

    def bits(self, sha: str) -> float:
        """-log2 p(culprit): information-theoretic cost of locating it (uniform over n = log2 n)."""
        return -math.log2(self.probs[sha])


def retrieval_prior(ranking: Sequence[RankedCandidate], *, c: float = 1.0) -> dict[str, float]:
    w = {r.sha: 1.0 / (r.rank + c) for r in ranking}
    total = sum(w.values())
    return {s: v / total for s, v in w.items()}


def prioritize(case: RegressionCase, docs: Sequence[CommitDocument], ranking: Sequence[RankedCandidate], llm, *,
               top_k: int = 10, w: float = 0.7, eps: float = 0.05, c: float = 1.0,
               do_redact: bool = True, hide_message: bool = False, touching: set[str] | None = None,
               executed: Sequence[str] | None = None, penalty: float = 0.05, cap: float = 0.5,
               score_all: bool = False, batch_size: int = 20, log=None) -> Prior:
    """case must be case.for_localizer(); ranking covers every doc (from rag.retriever).

    touching / executed (optional, from coverage.split_by_execution): commits that change files the benchmark
    runs. They go first in the LLM shortlist (retrieval order inside each group), the LLM is told which files
    the benchmark executes, and the final prior down-weights the others (coverage.apply_execution_prior).
    Without them the behaviour is the original one, except the cap on a single commit.

    score_all=True: the LLM scores EVERY commit, `batch_size` per request (most suspicious batches first);
    the scores of all batches form L over all n commits. A failed batch gets the mean score of the others
    (no information, not "innocent"). False: only the top_k shortlist (the evaluation scripts' setting).
    """
    n = len(ranking)
    positions = {r.sha: r.position for r in ranking}
    touching = touching or set()
    if touching:
        order = sorted(ranking, key=lambda r: (r.sha not in touching, r.rank))
        ranking = [RankedCandidate(r.sha, r.position, r.score, i) for i, r in enumerate(order, start=1)]
    R = retrieval_prior(ranking, c=c)
    by_sha = {d.sha: d for d in docs}
    short = [by_sha[r.sha] for r in sorted(ranking, key=lambda r: r.rank)[:top_k]]

    llm_scores: dict[str, float] = {}
    reasons: dict[str, str] = {}
    error = None
    if score_all:
        scored = [by_sha[r.sha] for r in sorted(ranking, key=lambda r: r.rank)]
        batches = [scored[i:i + batch_size] for i in range(0, len(scored), batch_size)]
    else:
        batches = [short] if short else []
    failed: list[str] = []
    if llm is not None and w > 0:
        for b, batch in enumerate(batches, start=1):
            note = (f"This is batch {b} of {len(batches)}; all {n} commits of the range are scored in batches. "
                    "The culprit may be in another batch: if no commit here fits, give them all low scores."
                    if len(batches) > 1 else None)
            prompt, aliases = build_prompt(case, batch, do_redact=do_redact, hide_message=hide_message,
                                           executed=executed, batch_note=note)
            try:
                got, why = _parse(llm.complete_json(prompt, SCHEMA), aliases)
                llm_scores.update(got)
                reasons.update(why)
                if not got:
                    failed.append(f"batch {b}: no usable scores")
            except LLMError as e:
                failed.append(f"batch {b}: {e}")
            if log and len(batches) > 1:
                log(f"  LLM batch {b}/{len(batches)}: {len(batch)} commits scored" + (" (FAILED)" if failed and failed[-1].startswith(f"batch {b}:") else ""))
    ok = bool(llm_scores)
    if failed:
        error = "; ".join(failed)[:500]
    elif not ok and llm is not None and w > 0 and batches:
        error = "LLM answer had no usable scores"

    L: dict[str, float] = {}
    if ok:
        asked = [d.sha for batch in batches for d in batch]
        known = {s: max(llm_scores[s], MIN_SCORE) for s in asked if s in llm_scores}
        filler = sum(known.values()) / len(known)
        vals = {s: known.get(s, filler) for s in asked}
        total = sum(vals.values())
        L = {s: v / total for s, v in vals.items()}
    weight = w if ok else 0.0
    probs = {s: eps / n + (1 - eps) * (weight * L.get(s, 0.0) + (1 - weight) * R[s]) for s in R}
    total = sum(probs.values())
    probs = {s: p / total for s, p in probs.items()}
    probs = apply_execution_prior(probs, touching, penalty=penalty, cap=cap)
    return Prior(probs, positions, llm_scores, reasons, ok, error)


def _parse(answer, aliases: dict[str, str]) -> tuple[dict[str, float], dict[str, str]]:
    scores: dict[str, float] = {}
    reasons: dict[str, str] = {}
    items = answer.get("candidates", []) if isinstance(answer, dict) else []
    for it in items:
        if not isinstance(it, dict):
            continue
        sha = aliases.get(str(it.get("id", "")).strip())
        try:
            score = float(it.get("score"))
        except (TypeError, ValueError):
            continue
        if sha is None or math.isnan(score):
            continue                               # hallucinated id / garbage: ignored
        scores[sha] = min(max(score, 0.0), 1.0)
        reasons[sha] = str(it.get("reason", ""))[:300]
    return scores, reasons
