#!/bin/sh
set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "#### OS COMP TEST GROUP START cpython-isolated ####"

. "$SCRIPT_DIR/run_cpython.sh"

"$CPYTHON_PY" "$SCRIPT_DIR/compat/runner.py" "$@"
rc=$?

echo "#### OS COMP TEST GROUP END cpython-isolated ####"
exit "$rc"
