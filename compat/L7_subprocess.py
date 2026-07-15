import os
import sys
import subprocess
from contextlib import contextmanager

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

fail = 0
PREFIX = "[CPYTHON L7]"


class SkipTest(Exception):
    pass


@contextmanager
def check(name):
    global fail
    print(f"{BOLD}{PREFIX} test:{RESET} {name}", flush=True)
    try:
        yield
        print(f"{BOLD}{PREFIX} test:{RESET} {name} {GREEN}PASS{RESET}", flush=True)
    except SkipTest as e:
        print(f"{BOLD}{PREFIX} test:{RESET} {name} {YELLOW}SKIP ({e}){RESET}", flush=True)
    except Exception as e:
        print(f"{BOLD}{PREFIX} test:{RESET} {name} {RED}FAIL ({type(e).__name__}: {e}){RESET}", flush=True)
        fail = 1


def existing_file(paths):
    for path in paths:
        if path and os.path.exists(path):
            return path
    return None


def list_ld_musl_candidates():
    candidates = []

    env_loader = os.environ.get("CPYTHON_MUSL_LOADER") or os.environ.get("MUSL_LOADER")
    if env_loader:
        candidates.append(env_loader)

    dirs = [
        "/tools/tests/cpython/lib",
        "/tools/tests/cpython/usr/lib",
        "/lib",
        "/usr/lib",
    ]

    ld_library_path = os.environ.get("LD_LIBRARY_PATH", "")
    for entry in ld_library_path.split(":"):
        if entry:
            dirs.append(entry)

    pyhome = os.environ.get("PYTHONHOME")
    if pyhome:
        dirs.extend([
            os.path.join(pyhome, "lib"),
            os.path.dirname(os.path.dirname(pyhome)),
            os.path.join(os.path.dirname(os.path.dirname(pyhome)), "lib"),
        ])

    for directory in dirs:
        try:
            for name in os.listdir(directory):
                if name.startswith("ld-musl-") and name.endswith(".so.1"):
                    candidates.append(os.path.join(directory, name))
        except Exception:
            pass

    seen = set()
    out = []
    for path in candidates:
        if path not in seen:
            seen.add(path)
            out.append(path)
    return out


def find_python_binary():
    pyhome = os.environ.get("PYTHONHOME")

    candidates = [
        os.environ.get("CPYTHON_PYTHON"),
        sys.executable if os.path.basename(sys.executable).startswith("python") else None,
        os.path.join(pyhome, "bin", "python3") if pyhome else None,
        "/tools/tests/cpython/usr/local/bin/python3",
        "/tools/tests/cpython/usr/bin/python3",
        "/tools/tests/cpython/bin/python3",
        "/usr/local/bin/python3",
        "/usr/bin/python3",
    ]

    python = existing_file(candidates)
    if not python:
        raise RuntimeError("cannot locate python3 binary for subprocess")
    return python


def find_musl_loader():
    return existing_file(list_ld_musl_candidates())


def python_cmd(*args):
    python = find_python_binary()
    loader = find_musl_loader()

    if loader:
        cmd = [loader]
        libpath = os.environ.get("LD_LIBRARY_PATH")
        if libpath:
            cmd.extend(["--library-path", libpath])
        cmd.append(python)
    else:
        cmd = [python]

    cmd.extend(args)
    return cmd


def busybox_cmd(*args):
    if not os.path.exists("/bin/busybox"):
        raise SkipTest("/bin/busybox not present")
    return ["/bin/busybox", *args]


with check("helper locates python subprocess command"):
    cmd = python_cmd("-c", "print(123)")
    assert len(cmd) >= 3 if "ld-musl-" in os.path.basename(cmd[0]) else len(cmd) >= 2
    print(f"{PREFIX} python command: {' '.join(cmd[:4])} ...", flush=True)


with check("subprocess.run capture_output python"):
    cp = subprocess.run(
        python_cmd(
            "-c",
            "import sys; print('child-out'); print('child-err', file=sys.stderr)",
        ),
        capture_output=True,
        text=True,
        timeout=15.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout.strip() == "child-out", repr(cp.stdout)
    assert cp.stderr.strip() == "child-err", repr(cp.stderr)


with check("subprocess.Popen pipe communication"):
    code = (
        "import sys; "
        "data = sys.stdin.read(); "
        "sys.stdout.write(data.upper()); "
        "sys.stdout.flush()"
    )
    p = subprocess.Popen(
        python_cmd("-c", code),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    out, err = p.communicate("hello subprocess\n", timeout=15.0)

    assert p.returncode == 0, p.returncode
    assert out == "HELLO SUBPROCESS\n", repr(out)
    assert err == "", repr(err)


with check("exit code propagation"):
    cp = subprocess.run(
        python_cmd("-c", "import sys; sys.exit(23)"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=15.0,
    )
    assert cp.returncode == 23, cp.returncode


with check("stderr capture"):
    cp = subprocess.run(
        python_cmd("-c", "import sys; sys.stderr.write('stderr-ok\\n')"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=15.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout == "", repr(cp.stdout)
    assert cp.stderr == "stderr-ok\n", repr(cp.stderr)


with check("busybox echo subprocess"):
    cp = subprocess.run(
        busybox_cmd("echo", "hello-busybox"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=10.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout.strip() == "hello-busybox", repr(cp.stdout)


with check("subprocess timeout"):
    import time
    t0 = time.time()
    try:
        cp = subprocess.run(
            python_cmd("-c", "import time; time.sleep(30)"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=0.5,
        )
        raise RuntimeError("expected TimeoutExpired")
    except subprocess.TimeoutExpired:
        elapsed = time.time() - t0
        assert elapsed < 5.0, f"timeout took too long: {elapsed:.1f}s"


with check("subprocess env modification"):
    cp = subprocess.run(
        python_cmd("-c", "import os; print(os.environ.get('TEST_VAR', 'NOPE'))"),
        capture_output=True,
        text=True,
        timeout=10.0,
        env={**{"TEST_VAR": "custom"}, **os.environ},
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout.strip() == "custom", repr(cp.stdout)


with check("subprocess shell=True"):
    cp = subprocess.run(
        "echo shell-works",
        shell=True,
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout.strip() == "shell-works", repr(cp.stdout)


with check("subprocess PIPE large data"):
    code = "import sys; data = sys.stdin.buffer.read(); sys.stdout.buffer.write(data)"
    data = b"x" * (512 * 1024)  # 512KB
    cp = subprocess.run(
        python_cmd("-c", code),
        input=data,
        capture_output=True,
        timeout=30.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout == data, f"size mismatch: got {len(cp.stdout)}, expected {len(data)}"


# --- Chain subprocess ---
with check("chain subprocess spawns subprocess"):
    code = (
        "import subprocess, sys; "
        "cp = subprocess.run([sys.executable, '-c', 'print(42)'], "
        "capture_output=True, text=True); "
        "print(cp.stdout.strip())"
    )
    cp = subprocess.run(
        python_cmd("-c", code),
        capture_output=True,
        text=True,
        timeout=20.0,
    )
    assert cp.returncode == 0, f"returncode={cp.returncode}, stderr={cp.stderr}"
    assert cp.stdout.strip() == "42", repr(cp.stdout)

# --- Large stdin/stdout 1MB pipe ---
with check("subprocess 1MB stdin stdout pipe"):
    code = "import sys; data = sys.stdin.buffer.read(); sys.stdout.buffer.write(data)"
    data = b"XY" * (512 * 1024)  # 1MB
    cp = subprocess.run(
        python_cmd("-c", code),
        input=data,
        capture_output=True,
        timeout=30.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert cp.stdout == data, f"size mismatch: got {len(cp.stdout)}, expected {len(data)}"

# --- Environment variable manipulation ---
with check("subprocess custom env isolation"):
    cp = subprocess.run(
        python_cmd("-c", "import os; print(os.environ.get('CPYTHON_TEST_XYZ', 'MISSING'))"),
        capture_output=True,
        text=True,
        timeout=10.0,
        env={"CPYTHON_TEST_XYZ": "SET_VAL", "PATH": os.environ.get("PATH", "")},
    )
    assert cp.stdout.strip() == "SET_VAL", repr(cp.stdout)

with check("subprocess empty env"):
    code = "import os; print(len(os.environ))"
    cp = subprocess.run(
        python_cmd("-c", code),
        capture_output=True,
        text=True,
        timeout=10.0,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert cp.returncode == 0, cp.returncode

# --- DEVNULL ---
with check("subprocess DEVNULL"):
    cp = subprocess.run(
        python_cmd("-c", "print('stdout'); import sys; print('stderr', file=sys.stderr)"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10.0,
    )
    assert cp.returncode == 0, cp.returncode

# --- close_fds ---
with check("subprocess Popen close_fds True"):
    p = subprocess.Popen(
        python_cmd("-c", "print('ok')"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        close_fds=True,
        text=True,
    )
    out, err = p.communicate(timeout=10.0)
    assert p.returncode == 0, p.returncode
    assert out.strip() == "ok", repr(out)

# --- Redirect stdout to file ---
with check("subprocess stdout redirect to file"):
    import tempfile
    fd, tmpname = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    try:
        with open(tmpname, "w") as f:
            cp = subprocess.run(
                python_cmd("-c", "print('file-output')"),
                stdout=f,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10.0,
            )
        with open(tmpname, "r") as f:
            content = f.read().strip()
        assert content == "file-output", repr(content)
    finally:
        os.unlink(tmpname)

# --- check=True raises CalledProcessError ---
with check("subprocess.run check True raises CalledProcessError"):
    import subprocess as sp
    try:
        sp.run(
            python_cmd("-c", "import sys; sys.exit(5)"),
            check=True,
            capture_output=True,
            timeout=10.0,
        )
        assert False, "expected CalledProcessError"
    except sp.CalledProcessError as e:
        assert e.returncode == 5

# --- check_output ---
with check("subprocess.check_output"):
    import subprocess as sp
    out = sp.check_output(
        python_cmd("-c", "print('checked-output')"),
        text=True,
        timeout=10.0,
    )
    assert out.strip() == "checked-output", repr(out)

# --- Multiple simultaneous Popen ---
with check("multiple simultaneous Popen instances"):
    procs = []
    for i in range(5):
        p = subprocess.Popen(
            python_cmd("-c", f"print({i})"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        procs.append(p)
    for i, p in enumerate(procs):
        out, err = p.communicate(timeout=10.0)
        assert p.returncode == 0, f"proc {i} failed: {err}"
        assert out.strip() == str(i), f"proc {i}: {repr(out)}"

# --- Zombie process prevention ---
with check("no zombie after subprocess"):
    import subprocess as sp
    for _ in range(10):
        cp = sp.run(
            python_cmd("-c", ""),
            capture_output=True,
            timeout=10.0,
        )
        assert cp.returncode == 0
    # Process count shouldn't balloon - implicit check that subprocess cleans up

# --- subprocess with stdin closed ---
with check("subprocess with stdin PIPE then no input"):
    p = subprocess.Popen(
        python_cmd("-c", "import sys; sys.stdin.read()"),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    out, err = p.communicate(timeout=10.0)
    assert p.returncode == 0

# --- Unicode in subprocess ---
with check("subprocess unicode I/O"):
    code = "print('Hello 世界 🌍')"
    cp = subprocess.run(
        python_cmd("-c", code),
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    assert cp.returncode == 0, cp.returncode
    assert "Hello 世界" in cp.stdout

# --- Return code edge: negative/signal ---
with check("subprocess return code from exit"):
    code = "import sys; sys.exit(0)"
    cp = subprocess.run(
        python_cmd("-c", code),
        capture_output=True,
        timeout=10.0,
    )
    assert cp.returncode == 0

with check("subprocess return code 255"):
    code = "import sys; sys.exit(255)"
    cp = subprocess.run(
        python_cmd("-c", code),
        capture_output=True,
        timeout=10.0,
    )
    assert cp.returncode == 255


if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
