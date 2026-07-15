# deps/ — optional pure-Python dependencies

Architecture-independent pure Python packages go here. Simply copy `.py` files  
or use pip's `--target` option:

```bash
pip install --target=deps/ --no-deps PACKAGE_NAME
```

Packages here are automatically on `sys.path` when tests run via `compat/runner.py`.

## Rules

- **Pure Python only** — no `.so` / C extensions (would break riscv64 ↔ loongarch64 portability)
- **Architecture-independent** — same files work on rv64, la64, x86_64
- **Optional** — the test suite works 100% with stdlib alone. deps/ is for extras.
- Tests that need deps should `try: import DEP; except ImportError: raise SkipTest(...)`

## Currently vendored

*None — all tests are pure stdlib.*
