#!/bin/sh
set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

CPYTHON_ROOT="${CPYTHON_ROOT:-$SCRIPT_DIR}"
CPYTHON_PY="${CPYTHON_PY:-$CPYTHON_ROOT/usr/bin/python3}"

if [ -z "${CPYTHON_LD:-}" ]; then
    for candidate in "$CPYTHON_ROOT/lib/ld-musl-riscv64.so.1" "$CPYTHON_ROOT/lib/ld-musl-loongarch64.so.1"; do
        if [ -x "$candidate" ]; then CPYTHON_LD="$candidate"; break; fi
    done
fi

# CPython co-located? → musl mode. Otherwise → use system python3.
if [ -x "$CPYTHON_PY" ]; then
    export PYTHONHOME="$CPYTHON_ROOT/usr"
    export PATH="$CPYTHON_ROOT/usr/bin:/bin:/sbin:/usr/bin:/usr/sbin"
    export LD_LIBRARY_PATH="$CPYTHON_ROOT/usr/lib:$CPYTHON_ROOT/lib:${LD_LIBRARY_PATH:-}"
    if [ -f "$CPYTHON_ROOT/etc/ssl/certs/ca-certificates.crt" ]; then
        export SSL_CERT_FILE="$CPYTHON_ROOT/etc/ssl/certs/ca-certificates.crt"
    fi
else
    CPYTHON_PY="$(command -v python3 2>/dev/null || echo python3)"
    CPYTHON_LD=""
fi

export CPYTHON_ROOT CPYTHON_LD CPYTHON_PY
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
export LANG=C.UTF-8 LC_ALL=C.UTF-8

_req="$CPYTHON_ROOT/deps/requirements.txt"
if [ -f "$_req" ] && command -v "$CPYTHON_PY" >/dev/null 2>&1; then
    "$CPYTHON_PY" -m pip install --quiet --target="$CPYTHON_ROOT/deps" -r "$_req" 2>/dev/null || true
fi

if [ "${1:-}" = "--exec" ]; then
    shift
    if [ -n "${CPYTHON_LD:-}" ] && [ -x "$CPYTHON_LD" ]; then
        exec "$CPYTHON_LD" --library-path "$LD_LIBRARY_PATH" "$CPYTHON_PY" "$@"
    else
        exec "$CPYTHON_PY" "$@"
    fi
fi
