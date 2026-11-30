"""scripts/action_run.py: the GitHub Action entry point, run end to end on a small repository."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from perfhound.gateway.gitcmd import run_git

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "action_run.py"


def _commit(repo, body, msg):
    (repo / "toylib").mkdir(exist_ok=True)
    (repo / "toylib" / "__init__.py").write_text("from .core import work\n")
    (repo / "toylib" / "core.py").write_text(body)
    run_git(repo, "add", "-A")
    run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)


@pytest.fixture
def toy_repo(tmp_path):
    repo = tmp_path / "toy"
    repo.mkdir()
    run_git(repo, "init", "-q")
    _commit(repo, "import time\n\ndef work():\n    time.sleep(0.01)\n", "initial")
    run_git(repo, "tag", "v1")
    for i in range(1, 9):
        delay = 0.06 if i >= 5 else 0.01
        msg = "Make work() wait for the cache to warm up" if i == 5 else f"docs: note {i}"
        _commit(repo, f"import time\n\ndef work():\n    time.sleep({delay})\n# {i}\n", msg)
    return repo


def _run(repo, tmp_path, **inputs):
    env = {k: v for k, v in os.environ.items() if not k.startswith("INPUT_") and k != "GEMINI_API_KEY"}
    env.update({f"INPUT_{k.upper()}": v for k, v in inputs.items()})
    env.update(INPUT_WORKSPACE=str(repo), GITHUB_OUTPUT=str(tmp_path / "out.txt"),
               GITHUB_STEP_SUMMARY=str(tmp_path / "summary.md"), RUNNER_TEMP=str(tmp_path))
    p = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=600)
    outputs = {}
    if (tmp_path / "out.txt").exists():
        for line in (tmp_path / "out.txt").read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            outputs[k] = v
    return p, outputs


def test_action_finds_the_planted_slowdown(toy_repo, tmp_path):
    culprit = run_git(toy_repo, "rev-list", "--reverse", "v1..HEAD").stdout.split()[4]
    p, out = _run(toy_repo, tmp_path, good="v1", bad="HEAD", benchmark='python -c "import toylib; toylib.work()"')
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    assert out["stopped"] == "confident" and out["culprit"] == culprit
    assert "culprit" in (tmp_path / "summary.md").read_text(encoding="utf-8")
    rep = json.loads(Path(out["report"]).read_text(encoding="utf-8"))
    assert rep["culprit"] == culprit


def test_action_explains_missing_inputs(toy_repo, tmp_path):
    p, _ = _run(toy_repo, tmp_path, good="v1")
    assert p.returncode != 0 and "benchmark" in (p.stdout + p.stderr)
