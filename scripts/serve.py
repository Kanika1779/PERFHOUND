"""Perfhound local engine: lets the website (docs/index.html) run Perfhound on THIS computer.

    python scripts/serve.py                 # then open the website and press Verify

Listens on 127.0.0.1:8765 only. The website sends the repository, the two versions and the benchmark command; the
engine clones the repository once (kept in ~/.perfhound/serve), runs scripts/action_run.py on it (the same code as
the GitHub Action) and streams its log back. Only pages from the allowed origins below may start a job, because a job
runs the given benchmark command on this computer; one job at a time.

Endpoints: GET /health · POST /verify {repository, good, bad, benchmark, metric_regex} · GET /jobs/<id>?since=<n>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path.home() / ".perfhound" / "serve"
ORIGINS = {"https://kanika1779.github.io", "http://localhost:8000", "http://127.0.0.1:8000", "null"}
JOBS: dict[str, dict] = {}
LOCK = threading.Lock()


def _log(job: dict, line: str) -> None:
    job["log"].append(line.rstrip("\n"))


def _run(job: dict, cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> int:
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", bufsize=1)
    for line in p.stdout:
        _log(job, line)
    return p.wait()


def run_job(job: dict) -> None:
    req = job["request"]
    owner_repo = req["repository"]
    repo_dir = WORK / owner_repo.replace("/", "__")
    out = WORK / "results" / job["id"]
    try:
        job["phase"] = "prepare"
        if (repo_dir / ".git").is_dir():
            _log(job, f"$ git fetch --tags   ({owner_repo}, cached)")
            _run(job, ["git", "-C", str(repo_dir), "fetch", "--quiet", "--tags", "origin"])
        else:
            repo_dir.parent.mkdir(parents=True, exist_ok=True)
            _log(job, f"$ git clone https://github.com/{owner_repo}   (first time only)")
            if _run(job, ["git", "clone", "--quiet", f"https://github.com/{owner_repo}.git", str(repo_dir)]) != 0:
                raise RuntimeError("git clone failed")
        job["phase"] = "search"
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1",
               "INPUT_WORKSPACE": str(repo_dir), "INPUT_OUTPUT_DIR": str(out), "INPUT_GOOD": req["good"],
               "INPUT_BAD": req["bad"], "INPUT_BENCHMARK": req["benchmark"], "INPUT_METRIC_REGEX": req.get("metric_regex", ""),
               "INPUT_STRATEGY": "hybrid", "INPUT_STAT": "min", "INPUT_RETRIEVER": "bm25", "GITHUB_OUTPUT": str(out / "outputs.txt")}
        env.pop("GEMINI_API_KEY", None)          # retrieval prior only, as the evaluation recommends
        out.mkdir(parents=True, exist_ok=True)
        _log(job, "$ perfhound (scripts/action_run.py) on this computer")
        code = _run(job, [sys.executable, "-u", str(HERE / "action_run.py")], cwd=repo_dir, env=env)
        rep_path = out / "report.json"
        if code != 0 or not rep_path.is_file():
            raise RuntimeError(f"Perfhound exited with code {code}")
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        cul = rep.get("culprit") or ""
        job["result"] = {"culprit": cul, "subject": rep.get("culprit_subject") or "",
                         "confidence": rep.get("confidence"), "runs": rep.get("runs"), "stopped": rep.get("stopped"),
                         # the evidence behind the answer, shown in the website's "Why this commit?" box
                         "evidence": {"calibration": rep.get("calibration"), "tests": rep.get("tests"),
                                      "calibration_runs": rep.get("calibration_runs"), "seconds": rep.get("seconds"),
                                      "candidates": rep.get("candidates"),
                                      "confirm": next((c for c in rep.get("confirmations") or [] if c.get("commit") == cul), None),
                                      "queue": [{k: q.get(k) for k in ("rank", "commit", "ratio", "pairs", "decision")}
                                                for q in rep.get("queue_checks") or []],
                                      "tests_log": [{k: t.get(k) for k in ("commit", "subject", "verdict", "runs")}
                                                    for t in rep.get("test_log") or []]}}
        job["status"] = "done"
    except Exception as e:  # noqa: BLE001 - reported to the page
        _log(job, f"ERROR: {e}")
        job["status"] = "failed"
        job["error"] = str(e)
    finally:
        job["phase"] = "finished"
        job["ended"] = time.time()
        try:   # the full log next to the job's results, for debugging
            out.mkdir(parents=True, exist_ok=True)
            (out / "engine.log").write_text("\n".join(job["log"]) + "\n", encoding="utf-8")
        except OSError:
            pass


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet console: one line per job instead
        pass

    def _origin_ok(self) -> bool:
        return self.headers.get("Origin", "null") in ORIGINS

    def _send(self, code: int, body: dict | None = None) -> None:
        data = json.dumps(body or {}).encode()
        self.send_response(code)
        origin = self.headers.get("Origin")
        if origin in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):  # CORS + private-network preflight
        self.send_response(204)
        origin = self.headers.get("Origin")
        if origin in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self):
        if not self._origin_ok():
            return self._send(403, {"error": "origin not allowed"})
        if self.path == "/health":
            busy = any(j["status"] == "running" for j in JOBS.values())
            return self._send(200, {"ok": True, "engine": "perfhound", "busy": busy, "python": sys.version.split()[0]})
        m = re.match(r"^/jobs/([0-9a-f]{12})(?:\?since=(\d+))?$", self.path)
        if m and m.group(1) in JOBS:
            j, since = JOBS[m.group(1)], int(m.group(2) or 0)
            return self._send(200, {"status": j["status"], "phase": j["phase"], "log": j["log"][since:], "next": len(j["log"]),
                                    "result": j.get("result"), "error": j.get("error"),
                                    "elapsed": round((j.get("ended") or time.time()) - j["started"], 1)})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._origin_ok():
            return self._send(403, {"error": "origin not allowed"})
        if self.path != "/verify":
            return self._send(404, {"error": "not found"})
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0") or 0)) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad JSON"})
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", req.get("repository", "")) or not req.get("good") or not req.get("bad") \
                or not req.get("benchmark"):
            return self._send(400, {"error": "repository (owner/name), good, bad and benchmark are required"})
        with LOCK:
            if any(j["status"] == "running" for j in JOBS.values()):
                return self._send(409, {"error": "the engine is busy with another job"})
            jid = uuid.uuid4().hex[:12]
            job = {"id": jid, "request": req, "status": "running", "phase": "queued", "log": [], "started": time.time()}
            JOBS[jid] = job
        print(f"[{time.strftime('%H:%M:%S')}] job {jid}: {req['repository']} {req['good']}..{req['bad']}", flush=True)
        threading.Thread(target=run_job, args=(job,), daemon=True).start()
        return self._send(200, {"job": jid})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--allow-origin", action="append", default=[], help="extra website origin allowed to start jobs")
    a = ap.parse_args()
    ORIGINS.update(a.allow_origin)
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Perfhound engine on http://127.0.0.1:{a.port} - open https://kanika1779.github.io/PERFHOUND/ and press "
          f"Verify (choose 'This computer'). Ctrl+C to stop.", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
