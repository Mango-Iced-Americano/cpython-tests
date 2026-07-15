#!/usr/bin/env python3
"""Minimal benchmark runner — no external dependencies.

Usage:
    python3 bench/bench_runner.py              # run all benchmarks
    python3 bench/bench_runner.py --list       # list available benchmarks
    python3 bench/bench_runner.py bm_nbody     # run specific benchmark

Inspired by: https://github.com/python/performance (archived)
             https://github.com/python/pyperformance
"""
import importlib
import os
import sys
import time

BENCH_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(BENCH_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
_deps = os.path.join(REPO_ROOT, 'deps')
if os.path.isdir(_deps) and _deps not in sys.path:
    sys.path.insert(0, _deps)
WARMUP_RUNS = 2
MEASURE_RUNS = 5


def find_benchmarks():
    modules = []
    for fname in sorted(os.listdir(BENCH_DIR)):
        if fname.startswith("bm_") and fname.endswith(".py"):
            modules.append(fname[:-3])
    return modules


def run_benchmark(module_name):
    mod = importlib.import_module(f"bench.{module_name}")
    bench_func = getattr(mod, "benchmark", None) or getattr(mod, "main", None)
    if bench_func is None:
        print(f"SKIP {module_name}: no benchmark() or main() found")
        return None

    for _ in range(WARMUP_RUNS):
        bench_func()

    times = []
    for _ in range(MEASURE_RUNS):
        t0 = time.perf_counter()
        bench_func()
        t1 = time.perf_counter()
        times.append(t1 - t0)

    return min(times)


def main():
    args = sys.argv[1:]
    benchmarks = find_benchmarks()

    if "--list" in args:
        for bm in benchmarks:
            print(bm)
        return

    targets = [a for a in args if not a.startswith("--")]
    if targets:
        benchmarks = [b for b in benchmarks if b in targets]
        missing = set(targets) - set(benchmarks)
        if missing:
            print(f"Unknown benchmarks: {missing}", file=sys.stderr)
            sys.exit(1)

    if not benchmarks:
        print("No benchmarks found.", file=sys.stderr)
        sys.exit(1)

    print(f"Running {len(benchmarks)} benchmarks ({MEASURE_RUNS} runs each)...")
    print(f"{'benchmark':<30} {'time (ms)':>10}")
    print("-" * 42)

    results = {}
    for bm in benchmarks:
        elapsed = run_benchmark(bm)
        if elapsed is not None:
            results[bm] = elapsed
            print(f"{bm:<30} {elapsed * 1000:>10.2f}")

    print("-" * 42)
    if results:
        geo_mean = 1.0
        for v in results.values():
            geo_mean *= v
        geo_mean **= (1.0 / len(results))
        print(f"{'geometric mean':<30} {geo_mean * 1000:>10.2f}")

    print("\nNote: run `python3 bench/bench_runner.py` to see this output.")
    print("Reference: https://github.com/python/performance")


if __name__ == "__main__":
    main()
