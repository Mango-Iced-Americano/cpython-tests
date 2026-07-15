#!/bin/sh
set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "#### OS COMP TEST GROUP START cpython-isolated ####"

. "$SCRIPT_DIR/run_cpython.sh"

"$CPYTHON_PY" "$SCRIPT_DIR/compat/runner.py" "$@"
rc=$?

"$CPYTHON_PY" "$SCRIPT_DIR/bench/bench_runner.py"
brc=$?
[ "$rc" -eq 0 ] && rc="$brc"

echo "#### OS COMP TEST GROUP END cpython-isolated ####"
exit "$rc"
