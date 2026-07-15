"""Subprocess overhead benchmark.

Stress-tests CPython's subprocess module: spawn overhead, pipe
throughput, capture_output, and many short-lived processes.

NOTE: This benchmark requires fork/exec support. On platforms or
kernels without subprocess support (e.g., restricted MangoCore configs),
it will raise OSError and should be skipped gracefully by the runner.
"""
import subprocess
import sys


def benchmark():
    """Benchmark: measure subprocess spawn and pipe throughput."""

    py = sys.executable

    for _ in range(40):
        subprocess.run(
            [py, "-c", "print('hello')"],
            capture_output=True,
            text=True,
        )

    payload = "x" * 10000
    for _ in range(20):
        r = subprocess.run(
            [py, "-c", "import sys; sys.stdout.write(sys.stdin.read())"],
            input=payload,
            capture_output=True,
            text=True,
        )
        _ = len(r.stdout)

    for exit_code in (0, 42):
        r = subprocess.run(
            [py, "-c", f"import sys; sys.exit({exit_code})"],
            capture_output=True,
        )
        _ = r.returncode

    r = subprocess.run(
        [py, "-c", "import sys; sys.stderr.write('err\\n')"],
        capture_output=True,
    )
    _ = len(r.stderr)

    r = subprocess.run(
        [py, "-c", "import os; print(os.environ.get('PATH', 'none'))"],
        capture_output=True,
        text=True,
    )
    _ = r.stdout

    return 0


if __name__ == "__main__":
    benchmark()
