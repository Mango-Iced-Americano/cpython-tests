#!/bin/sh
set -u

GREEN='\033[32m'
RED='\033[31m'
YELLOW='\033[33m'
BOLD='\033[1m'
RESET='\033[0m'

fail=0
SCRIPT_DIR="$(cd "$(dirname "$0")"/.. && pwd)"

py_run() {
    if [ -n "$CPYTHON_LD" ]; then
        "$CPYTHON_LD" --library-path "$LD_LIBRARY_PATH" "$CPYTHON_PY" "$@"
    else
        "$CPYTHON_PY" "$@"
    fi
}

run_py_test() {
    testname="$1"
    shift
    printf "${BOLD}[CPYTHON L2] test:${RESET} %s\n" "$testname"
    py_run "$@"
    rc=$?
    if [ "$rc" -eq 0 ]; then
        printf "${BOLD}[CPYTHON L2] test:${RESET} %s ${GREEN}PASS${RESET}\n" "$testname"
    else
        printf "${BOLD}[CPYTHON L2] test:${RESET} %s ${RED}FAIL (exit=%s)${RESET}\n" "$testname" "$rc"
        fail=1
    fi
}

. "$SCRIPT_DIR/run_cpython.sh"

printf "${BOLD}[CPYTHON L2] test:${RESET} python3 --version\n"
py_run --version
rc=$?
if [ "$rc" -eq 0 ]; then
    printf "${BOLD}[CPYTHON L2] test:${RESET} python3 --version ${GREEN}PASS${RESET}\n"
else
    printf "${BOLD}[CPYTHON L2] test:${RESET} python3 --version ${RED}FAIL (exit=%s)${RESET}\n" "$rc"
    fail=1
fi

printf "${BOLD}[CPYTHON L2] test:${RESET} exit code 37\n"
if py_run -S -E -s -c 'import sys; sys.exit(37)'; then
    rc=0
else
    rc=$?
fi
if [ "$rc" -eq 37 ]; then
    printf "${BOLD}[CPYTHON L2] test:${RESET} exit code 37 ${GREEN}PASS${RESET}\n"
else
    printf "${BOLD}[CPYTHON L2] test:${RESET} exit code 37 ${RED}FAIL (got exit=%s, expected 37)${RESET}\n" "$rc"
    fail=1
fi

# Test 3: Stdlib import
run_py_test "import sys, encodings" -S -E -s -c 'import sys, encodings; print(sys.version)'

# Test 4: Path discovery
run_py_test "sys.prefix discovery" -S -E -s -c 'import sys; print(sys.prefix)'

if [ "$fail" -eq 0 ]; then
    printf "${GREEN}[CPYTHON L2] startup OK${RESET}\n"
else
    printf "${RED}[CPYTHON L2] startup FAIL${RESET}\n"
fi

exit "$fail"
