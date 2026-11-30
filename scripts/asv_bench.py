"""Run ONE asv benchmark (pandas' asv_bench style) and print its time per call: the command of an asv case.

    python scripts/asv_bench.py --bench-dir DIR --name stat_ops.FrameOps.time_op --params "op='skew', dtype='Int64', axis=None"

DIR contains the `benchmarks` package (a copy of the project's asv_bench/, taken once from the case's bad
commit so every tested commit runs the SAME benchmark code). The library under test is whatever `import
pandas` finds (the caller sets PYTHONPATH to the commit's build).

Like asv: a fresh instance, `setup(*params)` before each repeat (benchmarks may mutate their data), the
number of calls per repeat calibrated so one repeat takes >= --min-time, the minimum over repeats.
Parameters are matched the way asv-runner prints them: by repr() of each value in the class's `params`.
Prints `took <seconds per call>` last (Perfhound reads it with metric regex "took ([0-9.eE+-]+)").
"""

from __future__ import annotations

import argparse
import importlib
import sys
import timeit


def _load(name: str):
    """'tslibs.period.PeriodProperties.time_property' -> (class or None, method/function, label)."""
    parts = name.split(".")
    for cut in range(len(parts) - 1, 0, -1):           # longest importable module first
        mod_name = "benchmarks." + ".".join(parts[:cut])
        try:
            mod = importlib.import_module(mod_name)
        except ModuleNotFoundError as e:
            if e.name and (mod_name == e.name or mod_name.startswith(e.name + ".")):
                continue                               # this prefix is not a module: try a shorter one
            raise                                      # a real missing dependency of the benchmark
        rest = parts[cut:]
        if len(rest) == 2:
            cls = getattr(mod, rest[0])
            return cls, getattr(cls, rest[1]), name
        if len(rest) == 1:
            return None, getattr(mod, rest[0]), name
    raise SystemExit(f"benchmark not found: {name}")


def _param_lists(owner) -> tuple[list[str], list[list]]:
    names = list(getattr(owner, "param_names", []) or [])
    params = getattr(owner, "params", None)
    if params is None:
        return [], []
    if names and len(names) == 1 and not (params and isinstance(params[0], (list, tuple))):
        params = [params]                              # single parameter given as a flat list
    elif not names:
        params = [params] if params and not isinstance(params[0], (list, tuple)) else list(params)
        names = [f"param{i + 1}" for i in range(len(params))]
    return names, [list(p) for p in params]


def _split_params(text: str, names: list[str]) -> dict[str, str]:
    """"a='x', b=(1, 2)" with known names a, b -> {'a': "'x'", 'b': '(1, 2)'} (values may contain commas)."""
    out, pos = {}, 0
    for i, n in enumerate(names):
        key = f"{n}="
        start = text.find(key, pos)
        if start < 0:
            raise SystemExit(f"parameter {n!r} missing in {text!r}")
        start += len(key)
        end = len(text)
        if i + 1 < len(names):
            nxt = text.find(f", {names[i + 1]}=", start)
            end = nxt if nxt >= 0 else end
        out[n] = text[start:end].strip()
        pos = end
    return out


def resolve_params(owner, text: str) -> list:
    names, lists = _param_lists(owner)
    if not names:
        return []
    given = _split_params(text, names) if text.strip() else {}
    values = []
    for n, choices in zip(names, lists):
        want = given.get(n)
        if want is None:
            raise SystemExit(f"no value for parameter {n!r}; choices: {[repr(c) for c in choices]}")
        hit = [c for c in choices if repr(c) == want] or [c for c in choices if str(c) == want]
        if not hit:
            raise SystemExit(f"parameter {n}={want} is not one of {[repr(c) for c in choices]}")
        values.append(hit[0])
    return values


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench-dir", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--params", default="")
    ap.add_argument("--repeat", type=int, default=7)
    ap.add_argument("--min-time", type=float, default=0.05, help="seconds per repeat (calls are batched up to this)")
    args = ap.parse_args()
    sys.path.insert(0, args.bench_dir)
    cls, func, label = _load(args.name)
    owner = cls if cls is not None else func
    values = resolve_params(owner, args.params)

    def fresh():
        if cls is None:
            return (lambda: func(*values)), None
        obj = cls()
        cache = obj.setup_cache() if hasattr(obj, "setup_cache") else None
        extra = (cache,) if hasattr(obj, "setup_cache") else ()
        if hasattr(obj, "setup"):
            obj.setup(*extra, *values)
        bound = getattr(obj, func.__name__)
        return (lambda: bound(*extra, *values)), obj

    call, _ = fresh()
    number = 1
    while True:                                        # calibrate: one repeat >= min_time
        t = timeit.timeit(call, number=number)
        if t >= args.min_time or number >= 1_000_000:
            break
        number *= 2 if t <= 0 else max(2, min(10, int(args.min_time / t) + 1))
        call, _ = fresh()
    best = float("inf")
    for _ in range(args.repeat):
        call, _ = fresh()
        best = min(best, timeit.timeit(call, number=number) / number)
    print(f"benchmark {label}({args.params}) number={number} repeat={args.repeat}")
    print(f"took {best!r}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
