import os
import sys
import stat
import shutil
import tempfile
from contextlib import contextmanager

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

fail = 0
PREFIX = "[CPYTHON L5]"


@contextmanager
def check(name):
    global fail
    print(f"{BOLD}{PREFIX} test:{RESET} {name}", flush=True)
    try:
        yield
        print(f"{BOLD}{PREFIX} test:{RESET} {name} {GREEN}PASS{RESET}", flush=True)
    except Exception as e:
        print(f"{BOLD}{PREFIX} test:{RESET} {name} {RED}FAIL ({type(e).__name__}: {e}){RESET}", flush=True)
        fail = 1


def make_base_dir():
    candidates = [
        os.environ.get("CPYTHON_TEST_TMPDIR"),
        os.getcwd(),
        "/tools/tests/cpython",
        "/tmp",
    ]
    last_err = None
    for parent in candidates:
        if not parent:
            continue
        try:
            os.makedirs(parent, exist_ok=True)
            base = os.path.join(parent, f"cpython_l7_fs_{os.getpid()}")
            if os.path.exists(base):
                shutil.rmtree(base)
            os.mkdir(base)
            return base
        except Exception as e:
            last_err = e
    raise RuntimeError(f"cannot create test directory: {last_err}")


old_cwd = os.getcwd()
base = None

try:
    base = make_base_dir()
    print(f"{PREFIX} base: {base}", flush=True)
    os.chdir(base)

    with check("open write read close"):
        with open("basic.txt", "w", encoding="utf-8") as f:
            f.write("hello\n")
        with open("basic.txt", "r", encoding="utf-8") as f:
            data = f.read()
        assert data == "hello\n", data

    with check("O_CREAT O_TRUNC O_APPEND semantics"):
        with open("append.txt", "w", encoding="utf-8") as f:
            f.write("old-data")
        with open("append.txt", "w", encoding="utf-8") as f:
            f.write("new")
        with open("append.txt", "a", encoding="utf-8") as f:
            f.seek(0)
            f.write("+tail")
        with open("append.txt", "r", encoding="utf-8") as f:
            data = f.read()
        assert data == "new+tail", data

    with check("relative path resolution"):
        os.mkdir("rel")
        with open("rel/file.txt", "w", encoding="utf-8") as f:
            f.write("relative-ok")
        with open("rel/../rel/./file.txt", "r", encoding="utf-8") as f:
            data = f.read()
        assert data == "relative-ok", data

    with check("mkdir file inside rmdir"):
        os.mkdir("dir1")
        with open("dir1/inside.txt", "w", encoding="utf-8") as f:
            f.write("inside")
        with open("dir1/inside.txt", "r", encoding="utf-8") as f:
            assert f.read() == "inside"
        os.unlink("dir1/inside.txt")
        os.rmdir("dir1")
        assert not os.path.exists("dir1")

    with check("rename over existing file"):
        with open("rename_src.txt", "w", encoding="utf-8") as f:
            f.write("src")
        with open("rename_dst.txt", "w", encoding="utf-8") as f:
            f.write("dst")
        os.rename("rename_src.txt", "rename_dst.txt")
        assert not os.path.exists("rename_src.txt")
        with open("rename_dst.txt", "r", encoding="utf-8") as f:
            assert f.read() == "src"

    with check("unlink file"):
        with open("unlink_me.txt", "w", encoding="utf-8") as f:
            f.write("gone")
        os.unlink("unlink_me.txt")
        assert not os.path.exists("unlink_me.txt")

    with check("symlink readlink and read through symlink"):
        with open("target.txt", "w", encoding="utf-8") as f:
            f.write("target-data")
        os.symlink("target.txt", "link.txt")
        target = os.readlink("link.txt")
        assert target == "target.txt", target
        with open("link.txt", "r", encoding="utf-8") as f:
            assert f.read() == "target-data"

    with check("stat and lstat"):
        st_file = os.stat("target.txt")
        st_link = os.lstat("link.txt")
        st_follow = os.stat("link.txt")
        assert stat.S_ISREG(st_file.st_mode)
        assert stat.S_ISLNK(st_link.st_mode)
        assert stat.S_ISREG(st_follow.st_mode)
        assert st_follow.st_size == len("target-data")

    with check("directory iteration listdir scandir"):
        os.mkdir("iterdir")
        for name in ["a.txt", "b.txt", "c.txt"]:
            with open(os.path.join("iterdir", name), "w", encoding="utf-8") as f:
                f.write(name)
        names1 = sorted(os.listdir("iterdir"))
        names2 = sorted(entry.name for entry in os.scandir("iterdir"))
        assert names1 == ["a.txt", "b.txt", "c.txt"], names1
        assert names2 == names1, names2

    with check("ftruncate"):
        with open("truncate.txt", "w+", encoding="utf-8") as f:
            f.write("abcdef")
            f.flush()
            f.truncate(3)
            f.seek(0)
            data = f.read()
        assert data == "abc", data
        assert os.stat("truncate.txt").st_size == 3

    with check("flush and fsync"):
        with open("fsync.txt", "w", encoding="utf-8") as f:
            f.write("sync-data")
            f.flush()
            os.fsync(f.fileno())
        with open("fsync.txt", "r", encoding="utf-8") as f:
            assert f.read() == "sync-data"

    with check("tempfile creation and cleanup"):
        tmp = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=".",
            prefix="tmp_",
            delete=False,
        )
        tmp_name = tmp.name
        try:
            tmp.write("temp-data")
            tmp.close()
            assert os.path.exists(tmp_name)
            with open(tmp_name, "r", encoding="utf-8") as f:
                assert f.read() == "temp-data"
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
        assert not os.path.exists(tmp_name)

    with check("open file unlink remains readable"):
        with open("open_unlink.txt", "w+", encoding="utf-8") as f:
            f.write("still-readable")
            f.flush()
            os.fsync(f.fileno())
            f.seek(0)
            os.unlink("open_unlink.txt")
            assert not os.path.exists("open_unlink.txt")
            assert f.read() == "still-readable"

    with check("large file 1MB write read"):
        size = 1024 * 1024
        data = b"x" * size
        with open("large.bin", "wb") as f:
            f.write(data)
        st = os.stat("large.bin")
        assert st.st_size == size, st.st_size
        with open("large.bin", "rb") as f:
            readback = f.read()
        assert len(readback) == size
        assert readback == data

    with check("binary file I/O"):
        data = bytes(range(256))
        with open("binary.bin", "wb") as f:
            f.write(data)
        with open("binary.bin", "rb") as f:
            readback = f.read()
        assert readback == data
        assert readback[0] == 0
        assert readback[255] == 255

    with check("seek tell SEEK_SET SEEK_CUR SEEK_END"):
        with open("seek_test.bin", "w+b") as f:
            f.write(b"0123456789")
            assert f.tell() == 10
            f.seek(0, os.SEEK_SET)
            assert f.tell() == 0
            assert f.read(2) == b"01"
            f.seek(2, os.SEEK_CUR)  # skip 2 more bytes
            assert f.tell() == 4, f.tell()
            f.seek(-2, os.SEEK_END)
            assert f.tell() == 8, f.tell()
            assert f.read() == b"89"

    with check("os.walk directory tree"):
        os.mkdir("walk_root")
        os.mkdir("walk_root/child")
        with open("walk_root/file_a.txt", "w") as f:
            f.write("a")
        with open("walk_root/child/file_b.txt", "w") as f:
            f.write("b")
        collected = list(os.walk("walk_root"))
        assert len(collected) == 2
        roots = {r for r, _, _ in collected}
        assert "walk_root" in roots
        assert os.path.join("walk_root", "child") in roots

    with check("os.access"):
        with open("access_test.txt", "w") as f:
            f.write("x")
        assert os.access("access_test.txt", os.R_OK)
        assert os.access("access_test.txt", os.W_OK)
        assert os.access(".", os.R_OK | os.W_OK | os.X_OK)

    with check("os.chmod"):
        test_mode = "chmod_test.txt"
        with open(test_mode, "w") as f:
            f.write("mode")
        os.chmod(test_mode, 0o600)
        st = os.stat(test_mode)
        mode = stat.S_IMODE(st.st_mode)
        assert mode == 0o600 or mode == 0o600, oct(mode)

    with check("os.path operations"):
        assert os.path.join("a", "b", "c") == "a/b/c"
        assert os.path.split("a/b/c.txt") == ("a/b", "c.txt")
        assert os.path.dirname("a/b/c.txt") == "a/b"
        assert os.path.basename("a/b/c.txt") == "c.txt"
        assert os.path.splitext("file.txt") == ("file", ".txt")
        assert os.path.isabs("/abs/path")
        assert not os.path.isabs("rel/path")

    with check("file descriptor os.read os.write"):
        fd = os.open("fd_test.txt", os.O_CREAT | os.O_WRONLY, 0o644)
        try:
            os.write(fd, b"fd-data")
        finally:
            os.close(fd)
        fd = os.open("fd_test.txt", os.O_RDONLY)
        try:
            data = os.read(fd, 32)
            assert data == b"fd-data"
        finally:
            os.close(fd)

    with check("os.scandir stat"):
        for entry in os.scandir("."):
            st = entry.stat()
            assert st.st_ino > 0
            break

finally:
    os.chdir(old_cwd)
    if base is not None:
        shutil.rmtree(base, ignore_errors=True)

if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
