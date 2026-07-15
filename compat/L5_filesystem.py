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

    # --- Concurrent file access ---
    with check("concurrent open same file read both"):
        with open("concurrent.txt", "w") as f:
            f.write("shared-data")
        f1 = open("concurrent.txt", "r")
        f2 = open("concurrent.txt", "r")
        try:
            assert f1.read() == "shared-data"
            assert f2.read() == "shared-data"
        finally:
            f1.close()
            f2.close()

    with check("concurrent open one read one write"):
        with open("concurrent2.txt", "w") as f:
            f.write("init")
        f1 = open("concurrent2.txt", "r")
        f2 = open("concurrent2.txt", "r+")
        try:
            assert f1.read() == "init"
            f2.write("updated")
            f2.flush()
            f2.seek(0)
            assert f2.read() == "updated"
        finally:
            f1.close()
            f2.close()

    # --- Large file stress ---
    with check("large file 10MB write read"):
        size = 10 * 1024 * 1024
        pattern = bytes(i % 256 for i in range(4096))
        with open("large10.bin", "wb") as f:
            for _ in range(size // 4096):
                f.write(pattern)
        st = os.stat("large10.bin")
        assert st.st_size == size, st.st_size
        os.unlink("large10.bin")

    with check("sparse file seek past end write"):
        with open("sparse.bin", "wb") as f:
            f.write(b"start")
            f.seek(1024 * 1024)
            f.write(b"end")
        st = os.stat("sparse.bin")
        assert st.st_size > 1024 * 1024
        with open("sparse.bin", "rb") as f:
            f.seek(0)
            assert f.read(5) == b"start"
            f.seek(1024 * 1024)
            assert f.read(3) == b"end"

    # --- Directory stress ---
    with check("create 100 dirs list and rmdir"):
        import shutil
        parent = "dir_stress"
        os.mkdir(parent)
        try:
            for i in range(100):
                os.mkdir(os.path.join(parent, f"d{i:03d}"))
            entries = sorted(os.listdir(parent))
            assert len(entries) == 100
            assert entries[0] == "d000"
            assert entries[99] == "d099"
            for entry in entries:
                os.rmdir(os.path.join(parent, entry))
            assert os.listdir(parent) == []
        finally:
            os.rmdir(parent)

    with check("create 100 small files read and delete"):
        import shutil
        parent = "file_stress"
        os.mkdir(parent)
        try:
            for i in range(100):
                with open(os.path.join(parent, f"f{i:03d}.txt"), "w") as f:
                    f.write(str(i))
            for i in range(100):
                with open(os.path.join(parent, f"f{i:03d}.txt"), "r") as f:
                    assert f.read() == str(i)
            for i in range(100):
                os.unlink(os.path.join(parent, f"f{i:03d}.txt"))
        finally:
            os.rmdir(parent)

    # --- Symlink chains ---
    with check("symlink chain 3 levels"):
        with open("chain_target.txt", "w") as f:
            f.write("chain-data")
        os.symlink("chain_target.txt", "chain_l1.txt")
        os.symlink("chain_l1.txt", "chain_l2.txt")
        os.symlink("chain_l2.txt", "chain_l3.txt")
        with open("chain_l3.txt", "r") as f:
            assert f.read() == "chain-data"
        for p in ["chain_l1.txt", "chain_l2.txt", "chain_l3.txt", "chain_target.txt"]:
            os.unlink(p)

    with check("symlink chain broken link detection"):
        os.symlink("chain_target_broken.txt", "chain_l1_broken.txt")
        os.symlink("chain_l1_broken.txt", "chain_l2_broken.txt")
        try:
            with open("chain_l2_broken.txt", "r") as f:
                assert False, "expected OSError"
        except (FileNotFoundError, OSError):
            pass
        for p in ["chain_l1_broken.txt", "chain_l2_broken.txt"]:
            if os.path.exists(p) or os.path.islink(p):
                os.unlink(p)

    # --- Hard links ---
    with check("hard link os.link"):
        with open("hardlink_src.txt", "w") as f:
            f.write("hard-linked")
        try:
            os.link("hardlink_src.txt", "hardlink_dst.txt")
        except OSError as e:
            raise SkipTest(f"os.link not available: {e}")
        try:
            assert os.path.exists("hardlink_dst.txt")
            with open("hardlink_dst.txt", "r") as f:
                assert f.read() == "hard-linked"
            s1 = os.stat("hardlink_src.txt")
            s2 = os.stat("hardlink_dst.txt")
            assert s1.st_ino == s2.st_ino
        finally:
            os.unlink("hardlink_src.txt")
            if os.path.exists("hardlink_dst.txt"):
                os.unlink("hardlink_dst.txt")

    # --- os.sendfile (if available) ---
    with check("os.sendfile between fds"):
        if not hasattr(os, "sendfile"):
            raise SkipTest("os.sendfile not available")
        import socket
        with open("sendfile_src.bin", "wb") as f:
            f.write(b"sendfile-data-here")
        src = os.open("sendfile_src.bin", os.O_RDONLY)
        a, b = socket.socketpair()
        try:
            sent = os.sendfile(b.fileno(), src, 0, 16)
            assert sent == 16
            b.close()
            os.lseek(src, 0, os.SEEK_SET)
            data = a.recv(16)
            assert data == b"sendfile-data-he", data
        finally:
            os.close(src)
            a.close()
            try: b.close()
            except OSError: pass
        for p in ["sendfile_src.bin"]:
            os.unlink(p)

    # --- posix_fallocate ---
    with check("os.posix fallocate preallocate"):
        if not hasattr(os, "posix_fallocate"):
            raise SkipTest("os.posix_fallocate not available")
        fd = os.open("fallocate.bin", os.O_CREAT | os.O_RDWR, 0o644)
        try:
            os.posix_fallocate(fd, 0, 4096)
            st = os.fstat(fd)
            assert st.st_size >= 4096
        finally:
            os.close(fd)
        os.unlink("fallocate.bin")

    # --- File locking ---
    with check("fcntl flock shared exclusive"):
        try:
            import fcntl
        except ImportError:
            raise SkipTest("fcntl not available")
        fd = os.open("flock_test.bin", os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            fcntl.flock(fd, fcntl.LOCK_UN)
            fcntl.flock(fd, fcntl.LOCK_SH)
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        os.unlink("flock_test.bin")

    with check("fcntl lockf exclusive unlock"):
        try:
            import fcntl
        except ImportError:
            raise SkipTest("fcntl not available")
        fd = os.open("lockf_test.bin", os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.lockf(fd, fcntl.LOCK_EX)
            fcntl.lockf(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        os.unlink("lockf_test.bin")

    # --- /dev/null /dev/zero /dev/urandom ---
    with check("/dev null reading"):
        with open("/dev/null", "rb") as f:
            data = f.read(1024)
            assert data == b""

    with check("/dev zero reading"):
        with open("/dev/zero", "rb") as f:
            data = f.read(1024)
            assert data == b"\x00" * 1024
            assert len(data) == 1024

    with check("/dev urandom reading"):
        with open("/dev/urandom", "rb") as f:
            data = f.read(4096)
            assert len(data) == 4096
            assert data != b"\x00" * 4096  # astronomically unlikely

    # --- statvfs ---
    with check("os.statvfs filesystem stats"):
        try:
            st = os.statvfs(".")
        except AttributeError:
            raise SkipTest("os.statvfs not available")
        assert st.f_bsize > 0
        assert st.f_blocks > 0
        assert st.f_bfree >= 0

    with check("os.statvfs on root"):
        try:
            st = os.statvfs("/")
        except AttributeError:
            raise SkipTest("os.statvfs not available")
        assert st.f_namemax > 0

    # --- Edge case unlinking: delete open file, check behavior ---
    with check("unlink open file check proc self fd"):
        with open("unlink_open.txt", "w+") as f:
            f.write("still-here")
            f.flush()
            f.seek(0)
            os.unlink("unlink_open.txt")
            assert not os.path.exists("unlink_open.txt")
            content = f.read()
            assert content == "still-here"

    # --- Directory fd operations ---
    with check("os.open directory O RDONLY O DIRECTORY"):
        flags = os.O_RDONLY
        if hasattr(os, "O_DIRECTORY"):
            flags |= os.O_DIRECTORY
        dirfd = os.open(".", flags)
        try:
            st = os.fstat(dirfd)
            assert stat.S_ISDIR(st.st_mode)
        finally:
            os.close(dirfd)

    with check("os.fchdir change dir via fd"):
        dirfd = os.open(".", os.O_RDONLY)
        try:
            cwd_before = os.getcwd()
            os.fchdir(dirfd)
            cwd_after = os.getcwd()
            assert cwd_before == cwd_after
        finally:
            os.close(dirfd)

    # --- utime ---
    with check("os.utime set mtime atime"):
        import time
        with open("utime_test.txt", "w") as f:
            f.write("utime")
        t = int(time.time()) - 86400
        os.utime("utime_test.txt", (t, t))
        st = os.stat("utime_test.txt")
        assert abs(st.st_atime - t) < 10
        assert abs(st.st_mtime - t) < 10
        os.unlink("utime_test.txt")

    # --- realpath on symlinks ---
    with check("os.path.realpath on symlinks"):
        with open("real_target.txt", "w") as f:
            f.write("real")
        os.symlink("real_target.txt", "real_link.txt")
        resolved = os.path.realpath("real_link.txt")
        assert os.path.basename(resolved) == "real_target.txt"
        os.unlink("real_link.txt")
        os.unlink("real_target.txt")

    with check("os.path.realpath on dir symlink"):
        os.mkdir("real_dir")
        os.symlink("real_dir", "real_dir_link")
        resolved = os.path.realpath("real_dir_link")
        assert os.path.isdir(resolved)
        os.unlink("real_dir_link")
        os.rmdir("real_dir")

    # --- os.path.getsize and file metadata ---
    with check("os.path.getsize after write"):
        with open("size_test.txt", "w") as f:
            f.write("12345")
        assert os.path.getsize("size_test.txt") == 5
        os.unlink("size_test.txt")

    # --- Additional edge: rename across same directory stress ---
    with check("rename 50 files in loop"):
        for i in range(50):
            with open(f"rn_src_{i}.txt", "w") as f:
                f.write(f"data{i}")
        for i in range(50):
            os.rename(f"rn_src_{i}.txt", f"rn_dst_{i}.txt")
        for i in range(50):
            assert not os.path.exists(f"rn_src_{i}.txt")
            with open(f"rn_dst_{i}.txt", "r") as f:
                assert f.read() == f"data{i}"
        for i in range(50):
            os.unlink(f"rn_dst_{i}.txt")

finally:
    os.chdir(old_cwd)
    if base is not None:
        shutil.rmtree(base, ignore_errors=True)

if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
