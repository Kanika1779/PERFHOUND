# Perfhound as a GitHub Action

Any GitHub repository can use Perfhound: add one workflow file, press **Run workflow**, get the commit
that made the code slow. The benchmark runs on GitHub's machine (a fresh, isolated VM per job), so no
code ever runs on our servers and public repositories pay nothing.

## Use it

1. Copy `examples/github-action-workflow.yml` to `.github/workflows/perfhound.yml` in your repository.
2. Optional: add a `GEMINI_API_KEY` secret (Settings → Secrets → Actions) so an LLM ranks the suspects.
   Without it the ranking uses retrieval (BM25) + the execution trace; the statistics are the same.
3. Actions tab → **perfhound** → **Run workflow** → good (last fast tag), bad, benchmark command.
4. Result: the run's summary page (the full `result.md`), the `perfhound-result` artifact
   (`result.md`, `report.json`, `range.json`, `run.log`) and the outputs `culprit`, `subject`,
   `confidence`, `stopped`, `runs`.

## What you must give

| Input | Example | Why |
|---|---|---|
| `good` | `v1.2.0` | where the code was still fast |
| `bad` | `main` (default: this commit) | where it is slow |
| `benchmark` | `python -c "import mylib; mylib.f()"` | what got slow; its wall time is one sample |

Optional: `install` (once, default `pip install -e .`), `setup` (once per tested commit, for C
extensions), `metric-regex` (measure a printed number instead of wall time), `config` (your own
`perfhound.yaml`), `strategy`, `stat` (default `min`), `github-prs`.

## How it measures on a shared CI machine

GitHub runners are shared and noisy. Perfhound does not compare absolute times across minutes: each
check runs parent and suspect in alternating pairs on the same machine (drift cancels per pair), and a
sequential test (SPRT) keeps sampling until the evidence is clear — or reports "uncertain" instead of a
wrong commit. Noise costs runs, not correctness.

Pure-Python projects need nothing per commit: each tested commit's code is put first on `PYTHONPATH`.

## Tested

`tests/test_action.py` runs `scripts/action_run.py` end to end on a small repository with a planted
slowdown and checks the culprit, the outputs and the job summary. Not yet run on GitHub's own runners.
