#!/bin/sh
set -u

# ── Resolve script location ──
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

echo "#### OS COMP TEST GROUP START cpython-isolated ####"

# ── Load environment ──
. "$SCRIPT_DIR/run_cpython.sh"

fail=0

# ── Helper: run a shell test ──
run_sh() {
    name="$1" layer="$2"
    echo "[CPYTHON $layer START] $name"
    if "$SCRIPT_DIR/compat/$name"; then
        rc=0
    else
        rc=$?
    fi
    if [ "$rc" -eq 0 ]; then
        echo "[CPYTHON $layer PASS] $name"
    else
        echo "[CPYTHON $layer FAIL] $name exit=$rc"
        fail=1
    fi
}

# ── Helper: run a Python test ──
run_py() {
    name="$1" layer="$2"
    echo "[CPYTHON $layer START] $name"
    if [ -n "$CPYTHON_LD" ]; then
        "$CPYTHON_LD" --library-path "$LD_LIBRARY_PATH" "$CPYTHON_PY" "$SCRIPT_DIR/compat/$name"
    else
        "$CPYTHON_PY" "$SCRIPT_DIR/compat/$name"
    fi
    rc=$?
    if [ "$rc" -eq 0 ]; then
        echo "[CPYTHON $layer PASS] $name"
    else
        echo "[CPYTHON $layer FAIL] $name exit=$rc"
        fail=1
    fi
}

# ═══════════════════════════════════════════
# COMPAT: 兼容性测试 (L3–L9)
# ═══════════════════════════════════════════

# L3: Binary integrity
run_sh L3_check_files.sh L3

# L4: Minimal startup
run_sh L4_startup.sh L4

# L5: Core language features
run_py L5_language.py L5

# L6: Standard library modules
run_py L6_stdlib.py L6

# L7: Filesystem semantics
run_py L7_filesystem.py L7

# L8: Threading
run_py L8_thread.py L8

# L8: Subprocess
run_py L8_subprocess.py L8-SUBPROC

# L9: Networking (DNS/TCP/HTTPS may SKIP without network)
run_py L9_socket.py L9

echo "#### OS COMP TEST GROUP END cpython-isolated ####"
exit "$fail"
