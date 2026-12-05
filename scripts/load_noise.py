"""Real background load for noise experiments: WORKERS processes that switch between busy (pure-Python CPU spin)
and idle for random durations, so benchmarks recorded meanwhile see real contention, slow drift and spikes.

    python scripts/load_noise.py --workers 4 --seed 1 > load.log &     # start before measure_windows.py
    pkill -f load_noise.py                                             # stop after

Each worker: busy for U(1, --max-busy) s, idle for U(1, --max-idle) s, forever. Every switch is logged with a
timestamp, so the load during each recorded sample can be reconstructed. Deterministic given --seed.
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import random
import time


def worker(i: int, seed: int, max_busy: float, max_idle: float) -> None:
    rng = random.Random(f"{seed}:{i}")
    while True:
        busy = rng.uniform(1, max_busy)
        print(f"{time.time():.1f} w{i} busy {busy:.1f}", flush=True)
        end = time.perf_counter() + busy
        x = 0
        while time.perf_counter() < end:
            for _ in range(10000):
                x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        idle = rng.uniform(1, max_idle)
        print(f"{time.time():.1f} w{i} idle {idle:.1f}", flush=True)
        time.sleep(idle)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-busy", type=float, default=20)
    ap.add_argument("--max-idle", type=float, default=20)
    a = ap.parse_args()
    ps = [mp.Process(target=worker, args=(i, a.seed, a.max_busy, a.max_idle), daemon=True) for i in range(a.workers)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()


if __name__ == "__main__":
    main()
