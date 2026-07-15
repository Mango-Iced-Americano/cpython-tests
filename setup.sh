#!/bin/sh
set -eu

DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== cpython-tests check ==="
echo "repo:     $DIR"

# Architecture
ARCH="unknown"
for candidate in "$DIR/lib/ld-musl-riscv64.so.1" "$DIR/lib/ld-musl-loongarch64.so.1"; do
    if [ -x "$candidate" ]; then
        ARCH="${candidate##*ld-musl-}"
        ARCH="${ARCH%%.so*}"
        break
    fi
done
echo "arch:     $ARCH"

# Python
PY="$DIR/usr/bin/python3"
if [ -x "$PY" ]; then
    echo "python:   $PY"
    "$PY" --version 2>&1 || echo "  (version check failed)"
else
    echo "python:   MISSING (expected at $PY)"
fi

# Musl loader
LD=""
for candidate in "$DIR/lib/ld-musl-riscv64.so.1" "$DIR/lib/ld-musl-loongarch64.so.1"; do
    if [ -x "$candidate" ]; then LD="$candidate"; break; fi
done
if [ -n "$LD" ]; then
    echo "loader:   $LD"
else
    echo "loader:   MISSING (expected at $DIR/lib/ld-musl-*.so.1)"
fi

# Dependencies (vendored in repo)
if [ -d "$DIR/deps" ] && [ -n "$(ls -A "$DIR/deps" 2>/dev/null)" ]; then
    echo "deps:     $(ls "$DIR/deps" | wc -l) vendored packages"
else
    echo "deps:     none (stdlib-only mode)"
fi

echo ""
echo "next: ./cpython_testcode.sh"
echo "next: python3 bench/bench_runner.py"
