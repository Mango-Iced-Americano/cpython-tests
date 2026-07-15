# deps/ — optional pure-Python dependencies

Dependencies are **auto-installed** by `run_cpython.sh` on startup.  
If network or pip is unavailable, install silently fails — tests that need  
these packages will SKIP rather than FAIL.

## How it works

```
./cpython_testcode.sh
  → source run_cpython.sh
    → pip install --target=deps/ -r deps/requirements.txt    (best-effort)
    → compat/runner.py
      → sys.path.insert(0, 'deps/')
      → tests try/except ImportError → SkipTest if missing
```

## Adding a package

Edit `deps/requirements.txt` and add one package per line:

```
requests
pyyaml
```

That's it. Next time `./cpython_testcode.sh` runs, it'll try to install them.

## Rules

- **Pure Python only** — no `.so` / C extensions (would break riscv64 ↔ loongarch64 portability)
- **Architecture-independent** — same files work on rv64, la64, x86_64
- **Optional** — the test suite works 100% with stdlib alone
- Tests that need deps: `try: import DEP; except ImportError: raise SkipTest(...)`
