"""Execution-aware prior (perfhound.coverage)."""
from datetime import datetime, timezone

from perfhound.coverage import apply_execution_prior, split_by_execution
from perfhound.gateway.models import CandidateCommit, FileChange

T = datetime(2024, 1, 1, tzinfo=timezone.utc)


def cand(sha, *paths, old=None):
    files = tuple(FileChange(p, old_path=old) for p in paths)
    return CandidateCommit(sha=sha * 40, parent="0" * 40, position=1, message=sha, author="a", timestamp=T, files=files)


def test_split_by_execution_matches_paths_case_insensitively_and_renames():
    cands = [cand("a", "pkg/core.py"), cand("b", "docs/index.rst"), cand("c", "pkg/new.py", old="PKG/Core.py")]
    touching, hits = split_by_execution(cands, {"pkg/core.py"})
    assert touching == {"a" * 40, "c" * 40} and hits["a" * 40] == ["pkg/core.py"]
    assert split_by_execution(cands, None) == (set(), {})          # trace unavailable: no effect


def test_execution_prior_penalizes_untouched_commits_and_caps_a_single_guess():
    probs = {"llm_favourite": 0.6, "touches": 0.1, "x": 0.1, "y": 0.1, "z": 0.1}
    out = apply_execution_prior(probs, {"touches", "x"}, penalty=0.05, cap=0.5)
    assert abs(sum(out.values()) - 1) < 1e-9
    assert out["touches"] > out["llm_favourite"]                     # 0.6 x 0.05 < 0.1
    assert all(p <= 0.5 + 1e-9 for p in out.values())
    capped = apply_execution_prior({"a": 0.9, "b": 0.05, "c": 0.05}, set(), cap=0.5)
    assert abs(capped["a"] - 0.5) < 1e-9 and abs(capped["b"] - 0.25) < 1e-9
