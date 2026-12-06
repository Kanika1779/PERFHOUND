"""GitHub Action entry point (action.yml at the repository root calls this).

Turns the Action's inputs (environment variables INPUT_*) into a perfhound.yaml for the checked-out
repository, runs the whole pipeline (scripts/pipeline_report.py) and publishes the result:
    - result.md appended to the job summary ($GITHUB_STEP_SUMMARY)
    - outputs culprit / confidence / stopped / runs ($GITHUB_OUTPUT)
    - result.md, report.json, range.json, run.log in INPUT_OUTPUT_DIR (uploaded as an artifact by action.yml)

Runs locally too (for testing), e.g.:
    INPUT_GOOD=v1.0 INPUT_BAD=main INPUT_BENCHMARK="python bench.py" INPUT_WORKSPACE=../myrepo \
        python scripts/action_run.py
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def _in(name: str, default: str = "") -> str:
    return os.environ.get(f"INPUT_{name}", default).strip()


def _flag(name: str) -> bool:
    return _in(name).lower() in ("1", "true", "yes", "on")


def _set_output(key: str, value) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")
    print(f"output {key}={value}")


def build_spec(workspace: Path) -> dict:
    """The perfhound.yaml for this run, from the inputs (or the user's own config file)."""
    good, bad, bench = _in("GOOD"), _in("BAD") or "HEAD", _in("BENCHMARK")
    if not good:
        raise SystemExit("::error::input 'good' is required: the last commit / tag / branch that was still fast")
    if not bench:
        raise SystemExit("::error::input 'benchmark' is required: a shell command whose run time is measured "
                         "(e.g. python -c \"import mylib; mylib.slow_function()\")")
    benchmark: dict = {"name": _in("NAME") or "benchmark", "command": bench}
    if _in("SETUP"):
        benchmark["setup"] = _in("SETUP")
    if _in("METRIC_REGEX"):
        benchmark["metric"] = {"type": "regex", "pattern": _in("METRIC_REGEX")}
    return {"name": _in("NAME") or "ci", "repo": str(workspace), "language": _in("LANGUAGE") or "python",
            "good": good, "bad": bad, "direction": _in("DIRECTION") or "slower", "benchmark": benchmark}


def main() -> int:
    workspace = Path(_in("WORKSPACE") or os.environ.get("GITHUB_WORKSPACE") or ".").resolve()
    out = Path(_in("OUTPUT_DIR") or "perfhound-result")
    if not out.is_absolute():
        out = workspace / out
    out.mkdir(parents=True, exist_ok=True)

    config = _in("CONFIG")
    if config:
        spec_path = (workspace / config).resolve()
        if not spec_path.is_file():
            raise SystemExit(f"::error::config file not found: {config}")
    else:
        spec = build_spec(workspace)
        tmp = Path(os.environ.get("RUNNER_TEMP") or out)
        spec_path = tmp / "perfhound.generated.yaml"
        spec_path.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
        print("generated perfhound.yaml:\n" + spec_path.read_text(encoding="utf-8"))

    cmd = [sys.executable, str(HERE / "pipeline_report.py"), str(spec_path), "--out", str(out),
           "--strategy", _in("STRATEGY") or "hybrid", "--stat", _in("STAT") or "min",
           "--repeat", _in("REPEAT") or "5", "--retriever", _in("RETRIEVER") or "bm25"]
    llm = bool(os.environ.get("GEMINI_API_KEY"))
    if not llm:
        cmd.append("--no-llm")
        print("no Gemini key: the ranking uses retrieval (BM25) + execution trace only")
    if _flag("GITHUB_PRS"):
        cmd.append("--github")
    print("+ " + " ".join(shlex.quote(c) for c in cmd), flush=True)
    code = subprocess.call(cmd, cwd=str(workspace))

    report_path, result_md = out / "report.json", out / "result.md"
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if result_md.is_file() and summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(result_md.read_text(encoding="utf-8") + "\n")
    if code != 0 or not report_path.is_file():
        print(f"::error::Perfhound failed (exit {code}); see the log above and {out / 'run.log'}")
        return code or 1
    rep = json.loads(report_path.read_text(encoding="utf-8"))
    culprit = rep.get("culprit") or ""
    _set_output("culprit", culprit)
    _set_output("subject", (rep.get("culprit_subject") or "").replace("\n", " ")[:200])
    _set_output("confidence", rep.get("confidence", ""))
    _set_output("stopped", rep.get("stopped", ""))
    _set_output("runs", rep.get("runs", ""))
    _set_output("report", str(report_path))
    if rep.get("stopped") == "confident" and culprit:
        # one machine-readable line first (read by the website, docs/index.html), then the human one
        print(f"::notice title=perfhound-result::culprit={culprit} confidence={rep.get('confidence', '')} "
              f"runs={rep.get('runs', '')} stopped={rep.get('stopped', '')}")
        print(f"::notice::Perfhound: culprit {culprit[:10]} — {rep.get('culprit_subject', '')}")
    else:
        print(f"::notice title=perfhound-result::culprit= confidence={rep.get('confidence', '')} "
              f"runs={rep.get('runs', '')} stopped={rep.get('stopped', '')}")
        print(f"::warning::Perfhound: no confident culprit (stopped: {rep.get('stopped')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
