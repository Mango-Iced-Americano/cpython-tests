#!/usr/bin/env python3
"""Unified compatibility test runner.

Usage:
    python3 compat/runner.py              # run all compat tests
    python3 compat/runner.py --list       # list available tests
    python3 compat/runner.py L3           # run specific layer
    python3 compat/runner.py L3 L4 L5     # run multiple layers

Layers:
    L1 - binary integrity (shell)
    L2 - startup (shell)
    L3 - language core
    L4 - standard library
    L5 - filesystem
    L6 - threads
    L7 - subprocess
    L8 - network

Reference: https://github.com/python/cpython/blob/main/Lib/test/libregrtest/pgo.py
"""
import os
import sys
import subprocess
from pathlib import Path

COMPAT_DIR = Path(__file__).resolve().parent
REPO_ROOT = COMPAT_DIR.parent

# Add deps/ to sys.path for optional vendored packages
DEPS_DIR = REPO_ROOT / 'deps'
if DEPS_DIR.is_dir():
    sys.path.insert(0, str(DEPS_DIR))

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

LAYER_ORDER = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'L7', 'L8']

LAYER_INFO = {
    'L1': ('binary integrity',    'L1_binary.sh'),
    'L2': ('startup',             'L2_startup.sh'),
    'L3': ('language core',       'L3_language.py'),
    'L4': ('standard library',    'L4_stdlib.py'),
    'L5': ('filesystem',          'L5_filesystem.py'),
    'L6': ('threads',             'L6_thread.py'),
    'L7': ('subprocess',          'L7_subprocess.py'),
    'L8': ('network',             'L8_network.py'),
}


def run_test(filepath):
    suffix = filepath.suffix
    env = {**os.environ, 'PYTHONUNBUFFERED': '1'}
    try:
        if suffix == '.py':
            ld = os.environ.get('CPYTHON_LD', '')
            py = os.environ.get('CPYTHON_PY', '') or sys.executable
            libpath = os.environ.get('LD_LIBRARY_PATH', '')
            if ld and os.path.isfile(ld):
                cmd = [ld, '--library-path', libpath, py, str(filepath)]
            else:
                cmd = [sys.executable, str(filepath)]
        else:
            cmd = ['bash', str(filepath)]

        result = subprocess.run(
            cmd, cwd=str(REPO_ROOT), capture_output=True, text=True,
            timeout=120, env=env,
        )
        return result
    except subprocess.TimeoutExpired:
        return None


def main():
    args = [a for a in sys.argv[1:] if a.startswith('L') and len(a) <= 3]
    if not args:
        args = LAYER_ORDER

    if '--list' in sys.argv:
        for layer in LAYER_ORDER:
            desc, fname = LAYER_INFO[layer]
            print(f"{BOLD}{layer}{RESET} {desc:20s} ({fname})")
        return 0

    print(f"{BOLD}╔══════════════════════════════════════════╗{RESET}")
    print(f"{BOLD}║   CPYTHON Compatibility Test Suite       ║{RESET}")
    print(f"{BOLD}╚══════════════════════════════════════════╝{RESET}")
    print()

    fail = 0

    for layer in args:
        if layer not in LAYER_INFO:
            print(f"  unknown layer: {layer}")
            continue

        desc, fname = LAYER_INFO[layer]
        filepath = COMPAT_DIR / fname

        if not filepath.exists():
            print(f"  {RED}MISSING{RESET}: {fname}")
            fail = 1
            continue

        print(f"  {BOLD}{layer}{RESET} {desc:25s} ", end='', flush=True)
        result = run_test(filepath)

        if result is None:
            print(f"  {RED}TIMEOUT{RESET}")
            fail += 1
        elif result.returncode == 0:
            print(f"  {GREEN}PASS{RESET}")
        else:
            print(f"  {RED}FAIL{RESET} (exit={result.returncode})")
            fail += 1
            for line in (result.stdout + result.stderr).splitlines():
                if line.strip():
                    print(f"    {line}")

        print()

    print(f"{BOLD}{'═' * 42}{RESET}")
    if fail == 0:
        print(f"  {GREEN}{BOLD}ALL {len(args)} LAYERS PASSED{RESET}")
    else:
        print(f"  {RED}{BOLD}{fail} LAYER(S) FAILED{RESET}")
    print(f"{BOLD}{'═' * 42}{RESET}")

    return fail


if __name__ == '__main__':
    sys.exit(main())
