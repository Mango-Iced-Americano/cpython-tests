#!/bin/sh
set -u

GREEN='\033[32m'
RED='\033[31m'
YELLOW='\033[33m'
BOLD='\033[1m'
RESET='\033[0m'

fail=0

check_file() {
    item="$1" path="$2"
    if [ -f "$path" ] && [ -s "$path" ]; then
        printf "${GREEN}[CPYTHON L1] check:${RESET} %s ${GREEN}OK${RESET}\n" "$item"
    else
        printf "${RED}[CPYTHON L1] FAIL:${RESET} %s ${RED}(missing or empty: %s)${RESET}\n" "$item" "$path"
        fail=1
    fi
}

check_exec() {
    item="$1" path="$2"
    if [ -x "$path" ] && [ -s "$path" ]; then
        printf "${GREEN}[CPYTHON L1] check:${RESET} %s ${GREEN}OK${RESET}\n" "$item"
    else
        printf "${RED}[CPYTHON L1] FAIL:${RESET} %s ${RED}(missing or not executable: %s)${RESET}\n" "$item" "$path"
        fail=1
    fi
}

check_dir() {
    item="$1" path="$2"
    if [ -d "$path" ]; then
        printf "${GREEN}[CPYTHON L1] check:${RESET} %s ${GREEN}OK${RESET}\n" "$item"
    else
        printf "${RED}[CPYTHON L1] FAIL:${RESET} %s ${RED}(missing dir: %s)${RESET}\n" "$item" "$path"
        fail=1
    fi
}

SCRIPT_DIR="$(cd "$(dirname "$0")"/.. && pwd)"
. "$SCRIPT_DIR/run_cpython.sh"

if [ ! -d "$CPYTHON_ROOT/usr/lib" ]; then
    printf "${YELLOW}[CPYTHON L1] SKIP:${RESET} no CPython bundle at %s/usr/lib\n" "$CPYTHON_ROOT"
    exit 0
fi

check_exec "python3 binary" "$CPYTHON_PY"
if [ -n "$CPYTHON_LD" ]; then
    check_exec "musl loader" "$CPYTHON_LD"
fi
check_dir   "usr/lib" "$CPYTHON_ROOT/usr/lib"

# Encodings - CPython is fatal without this
enc_path=$(ls "$CPYTHON_ROOT/usr/lib/python3."*"/encodings/__init__.py" 2>/dev/null | head -1)
if [ -n "$enc_path" ] && [ -s "$enc_path" ]; then
    printf "${GREEN}[CPYTHON L1] check:${RESET} encodings ${GREEN}OK${RESET}\n"
else
    printf "${RED}[CPYTHON L1] FAIL:${RESET} encodings ${RED}(no python3.*/encodings/__init__.py found)${RESET}\n"
    fail=1
fi

check_file "CA certs" "${SSL_CERT_FILE:-}"

# Check .so files required for startup
libpy_found=0
for f in "$CPYTHON_ROOT/usr/lib/libpython3."*".so"*; do
    if [ -f "$f" ] && [ -s "$f" ]; then
        libname=$(basename "$f")
        printf "${GREEN}[CPYTHON L1] check:${RESET} lib %s ${GREEN}OK${RESET}\n" "$libname"
        libpy_found=1
    elif [ -e "$f" ] && [ ! -s "$f" ]; then
        libname=$(basename "$f")
        printf "${RED}[CPYTHON L1] FAIL:${RESET} lib %s ${RED}empty${RESET}\n" "$libname"
        fail=1
    fi
done
if [ "$libpy_found" -eq 0 ]; then
    printf "${RED}[CPYTHON L1] FAIL:${RESET} ${RED}libpython3.*.so not found${RESET}\n"
    fail=1
fi

libc_found=0
for f in "$CPYTHON_ROOT/lib/libc.so"* "$CPYTHON_ROOT/lib/libc.musl-"*".so"* "$CPYTHON_ROOT/lib/ld-musl-"*".so.1"; do
    if [ -f "$f" ] && [ -s "$f" ]; then
        libname=$(basename "$f")
        printf "${GREEN}[CPYTHON L1] check:${RESET} lib %s ${GREEN}OK${RESET}\n" "$libname"
        libc_found=1
    elif [ -e "$f" ] && [ ! -s "$f" ]; then
        libname=$(basename "$f")
        printf "${RED}[CPYTHON L1] FAIL:${RESET} lib %s ${RED}empty${RESET}\n" "$libname"
        fail=1
    fi
done
if [ "$libc_found" -eq 0 ]; then
    printf "${RED}[CPYTHON L1] FAIL:${RESET} ${RED}musl libc/loader not found${RESET}\n"
    fail=1
fi

for soname in libcrypto.so libssl.so; do
    found=0
    for f in "$CPYTHON_ROOT/usr/lib/$soname"*; do
        if [ -f "$f" ] && [ -s "$f" ]; then
            libname=$(basename "$f")
            printf "${GREEN}[CPYTHON L1] check:${RESET} lib %s ${GREEN}OK${RESET}\n" "$libname"
            found=1
        elif [ -e "$f" ] && [ ! -s "$f" ]; then
            libname=$(basename "$f")
            printf "${RED}[CPYTHON L1] FAIL:${RESET} lib %s ${RED}empty${RESET}\n" "$libname"
            fail=1
        fi
    done
    if [ "$found" -eq 0 ]; then
        printf "${RED}[CPYTHON L1] FAIL:${RESET} ${RED}%s not found${RESET}\n" "$soname"
        fail=1
    fi
done

if [ "$fail" -eq 0 ]; then
    printf "${GREEN}[CPYTHON L1] files OK${RESET}\n"
else
    printf "${RED}[CPYTHON L1] files FAIL${RESET}\n"
fi

exit "$fail"
