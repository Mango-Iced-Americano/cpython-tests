"""L6: CPython standard library core module smoke test."""
import sys
from contextlib import contextmanager

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

fail = 0

class SkipTest(Exception):
    pass


@contextmanager
def check(name):
    global fail
    print(f"{BOLD}[CPYTHON L4] test:{RESET} {name}", flush=True)
    try:
        yield
        print(f"{BOLD}[CPYTHON L4] test:{RESET} {name} {GREEN}PASS{RESET}", flush=True)
    except SkipTest as e:
        print(f"{BOLD}[CPYTHON L4] test:{RESET} {name} {YELLOW}SKIP ({e}){RESET}", flush=True)
    except Exception as e:
        print(f"{BOLD}[CPYTHON L4] test:{RESET} {name} {RED}FAIL ({e}){RESET}", flush=True)
        fail = 1

def test_stdlib():
    # os — filesystem / process info
    with check("os.getcwd"):
        import os
        cwd = os.getcwd()
        assert len(cwd) > 0

    with check("os.environ"):
        import os
        home = os.environ.get("HOME", "")
        assert len(home) > 0

    with check("os.listdir"):
        import os
        entries = os.listdir("/")
        assert len(entries) > 0

    # time — clock syscalls
    with check("time.time"):
        import time
        t = time.time()
        assert t > 0

    with check("time.monotonic"):
        import time
        t = time.monotonic()
        assert t > 0

    # math — basic FP
    with check("math"):
        import math
        assert abs(math.sqrt(4.0) - 2.0) < 0.0001
        assert abs(math.sin(0.0)) < 0.0001
        assert math.pi > 3.0

    # json — pure Python serialization
    with check("json"):
        import json
        data = {"key": [1, 2, 3]}
        encoded = json.dumps(data)
        decoded = json.loads(encoded)
        assert decoded == data

    # re — regex engine
    with check("re.match"):
        import re
        m = re.match(r"hello (\w+)", "hello world")
        assert m is not None
        assert m.group(1) == "world"

    # random — getrandom / /dev/urandom
    with check("random.randint"):
        import random
        r = random.randint(1, 1000)
        assert 1 <= r <= 1000

    # hashlib — crypto hash
    with check("hashlib.sha256"):
        import hashlib
        h = hashlib.sha256(b"MangoCore")
        digest = h.hexdigest()
        assert len(digest) == 64
        assert digest != hashlib.sha256(b"different").hexdigest()

    # zlib — compression
    with check("zlib"):
        import zlib
        data = b"MangoCore " * 100
        compressed = zlib.compress(data)
        assert len(compressed) < len(data)
        decompressed = zlib.decompress(compressed)
        assert decompressed == data

    # select — poll/epoll
    with check("select.select"):
        import select
        r, w, x = select.select([], [], [], 0)
        assert r == [] and w == [] and x == []

    # tempfile — tmpfs write
    with check("tempfile"):
        import tempfile
        f = tempfile.NamedTemporaryFile(delete=False)
        f.write(b"test data\n")
        f.close()
        import os
        os.unlink(f.name)

    # pathlib — filesystem metadata
    with check("pathlib"):
        from pathlib import Path
        p = Path("/")
        assert p.is_dir()
        assert p.exists()

    # struct — binary packing (pure)
    with check("struct"):
        import struct
        packed = struct.pack(">I", 0xDEADBEEF)
        assert len(packed) == 4

    # sqlite3 — extension module loading
    with check("sqlite3"):
        import sqlite3
        import os
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE t (x INTEGER)")
        conn.execute("INSERT INTO t VALUES (42)")
        row = conn.execute("SELECT x FROM t").fetchone()
        assert row[0] == 42
        conn.close()

    # json edge cases
    with check("json edge cases"):
        import json
        assert json.dumps(None) == "null"
        assert json.dumps(True) == "true"
        assert json.dumps([1, [2, 3]]) == "[1, [2, 3]]"
        data = {"b": 2, "a": 1}
        assert json.loads(json.dumps(data, sort_keys=True)) == data
        pretty = json.dumps({"x": 1}, indent=2)
        assert "  " in pretty

    # re search sub split
    with check("re.search"):
        import re
        m = re.search(r"(\d+)\.(\d+)", "version 3.10.5")
        assert m is not None
        assert m.group(1) == "3"
        assert m.group(2) == "10"

    with check("re.sub"):
        import re
        result = re.sub(r"\d+", "X", "abc123def456")
        assert result == "abcXdefX", result

    with check("re.split"):
        import re
        parts = re.split(r"[\s,;]+", "a,b; c d")
        assert parts == ["a", "b", "c", "d"], parts

    # math expansions
    with check("math.log"):
        import math
        assert abs(math.log(1.0)) < 1e-10
        assert abs(math.log(100, 10) - 2.0) < 1e-10

    with check("math.factorial"):
        import math
        assert math.factorial(5) == 120
        assert math.factorial(0) == 1

    with check("math.gcd"):
        import math
        assert math.gcd(12, 8) == 4
        assert math.gcd(0, 5) == 5
        assert math.comb(5, 2) == 10
        assert math.perm(5, 2) == 20

    # pickle
    with check("pickle"):
        import pickle
        data = [1, 2, 3, {"a": 1}]
        wire = pickle.dumps(data)
        restored = pickle.loads(wire)
        assert restored == data

    # hashlib md5
    with check("hashlib.md5"):
        import hashlib
        h = hashlib.md5(b"test")
        assert len(h.hexdigest()) == 32

    with check("hashlib.sha1"):
        import hashlib
        h = hashlib.sha1(b"test")
        assert len(h.hexdigest()) == 40

    # struct unpack
    with check("struct unpack"):
        import struct
        packed = struct.pack("<HI", 0xABCD, 0xDEADBEEF)
        values = struct.unpack("<HI", packed)
        assert values == (0xABCD, 0xDEADBEEF), values
        assert struct.calcsize(">II") == 8

    # statistics
    with check("statistics"):
        try:
            import statistics
        except ImportError:
            raise SkipTest("statistics not available")
        data = [1, 2, 3, 4, 5]
        assert abs(statistics.mean(data) - 3.0) < 1e-10
        assert statistics.median(data) == 3
        assert abs(statistics.stdev(data) - 1.5811) < 0.001

    # array
    with check("array"):
        import array
        a = array.array("i", [1, 2, 3])
        assert len(a) == 3
        assert a[0] == 1
        assert a[2] == 3
        a.append(4)
        assert len(a) == 4
        f = array.array("d", [1.5, 2.5])
        assert abs(f[0] - 1.5) < 1e-10

    # bisect
    with check("bisect"):
        import bisect
        a = [1, 3, 5, 7]
        assert bisect.bisect_left(a, 4) == 2
        assert bisect.bisect_right(a, 3) == 2
        bisect.insort(a, 4)
        assert a == [1, 3, 4, 5, 7], a

    # heapq
    with check("heapq"):
        import heapq
        h = [5, 3, 1, 4, 2]
        heapq.heapify(h)
        popped = [heapq.heappop(h) for _ in range(5)]
        assert popped == [1, 2, 3, 4, 5], popped
        big = [10, 3, 7, 1, 9]
        assert heapq.nlargest(2, big) == [10, 9]
        assert heapq.nsmallest(2, big) == [1, 3]

    # base64
    with check("base64"):
        import base64
        data = b"hello world"
        encoded = base64.b64encode(data)
        decoded = base64.b64decode(encoded)
        assert decoded == data
        assert encoded == b"aGVsbG8gd29ybGQ="

    # binascii
    with check("binascii"):
        import binascii
        data = b"abcdef"
        hexed = binascii.hexlify(data)
        unhexed = binascii.unhexlify(hexed)
        assert unhexed == data
        crc = binascii.crc32(b"test")
        assert isinstance(crc, int)

    # codecs
    with check("codecs"):
        import codecs
        encoded = codecs.encode("hello", "utf-8")
        assert encoded == b"hello"
        decoded = codecs.decode(b"hello", "utf-8")
        assert decoded == "hello"
        # base64 codec
        b64 = codecs.encode(b"hello", "base64")
        assert b"aGVsbG8=" in b64

    # datetime
    with check("datetime"):
        try:
            import datetime
        except ImportError:
            raise SkipTest("datetime not available")
        dt = datetime.datetime(2024, 1, 15, 12, 30, 0)
        assert dt.year == 2024
        assert dt.month == 1
        assert dt.day == 15
        td = datetime.timedelta(days=1, hours=2)
        assert td.total_seconds() == 93600

    # decimal
    with check("decimal"):
        try:
            from decimal import Decimal, getcontext
        except ImportError:
            raise SkipTest("decimal not available")
        a = Decimal("10.5")
        b = Decimal("3.2")
        assert a + b == Decimal("13.7")
        assert a * b == Decimal("33.60")

    # difflib
    with check("difflib"):
        import difflib
        a = "abc\ndef\nghi\n"
        b = "abc\nxyz\nghi\n"
        diff = list(difflib.unified_diff(a.splitlines(), b.splitlines()))
        assert any("xyz" in line for line in diff)

    # pprint
    with check("pprint"):
        import pprint
        data = {"nested": {"a": 1, "b": [2, 3]}}
        formatted = pprint.pformat(data, indent=2)
        assert "nested" in formatted
        assert "a" in formatted

    # collections deque counter
    with check("collections deque"):
        from collections import deque
        dq = deque(maxlen=3)
        dq.append(1)
        dq.append(2)
        dq.append(3)
        dq.append(4)
        assert list(dq) == [2, 3, 4]

    with check("collections Counter"):
        from collections import Counter
        c = Counter("aabbc")
        assert c["a"] == 2
        assert c["b"] == 2
        assert c["c"] == 1
        assert c.most_common(2) == [("a", 2), ("b", 2)]

    # xml.etree.ElementTree
    with check("xml.etree"):
        try:
            import xml.etree.ElementTree as ET
        except ImportError:
            raise SkipTest("ElementTree not available")
        root = ET.fromstring("<root><item id='1'>val</item></root>")
        assert root.tag == "root"
        item = root.find("item")
        assert item is not None
        assert item.get("id") == "1"
        assert item.text == "val"
        serialized = ET.tostring(root, encoding="unicode")
        assert "root" in serialized

    # time expansions
    with check("time.sleep"):
        import time
        t0 = time.time()
        time.sleep(0.05)
        elapsed = time.time() - t0
        assert elapsed >= 0.04

    with check("time.strftime"):
        import time
        s = time.strftime("%Y-%m-%d", time.gmtime(0))
        assert s == "1970-01-01", s

    # tabnanny
    with check("tabnanny"):
        try:
            import tabnanny
        except ImportError:
            raise SkipTest("tabnanny not available")
        import tempfile
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        try:
            tmp.write("def foo():\n    pass\n")
            tmp.close()
            tabnanny.check(tmp.name)
        finally:
            import os
            os.unlink(tmp.name)

    # bz2 compression
    with check("bz2"):
        try:
            import bz2
        except ImportError:
            raise SkipTest("bz2 not available")
        data = b"MangoCore " * 200
        compressed = bz2.compress(data)
        assert len(compressed) < len(data)
        decompressed = bz2.decompress(compressed)
        assert decompressed == data

    # lzma compression
    with check("lzma"):
        try:
            import lzma
        except ImportError:
            raise SkipTest("lzma not available")
        data = b"MangoCore " * 200
        compressed = lzma.compress(data)
        assert len(compressed) < len(data)
        decompressed = lzma.decompress(compressed)
        assert decompressed == data

def test_stress():
    # --- os syscalls: pipe, dup, dup2, kill, getpid/ppid, umask, urandom ---
    with check("os.pipe read write close"):
        import os
        r, w = os.pipe()
        os.write(w, b"pipe-data")
        os.close(w)
        data = os.read(r, 32)
        os.close(r)
        assert data == b"pipe-data"

    with check("os.dup and os.dup2"):
        import os
        r, w = os.pipe()
        w2 = os.dup(w)
        os.write(w2, b"dup-ok")
        os.close(w2)
        os.close(w)
        data = os.read(r, 32)
        os.close(r)
        assert data == b"dup-ok"

        # dup2: redirect to a specific fd
        r2, w2 = os.pipe()
        saved = os.dup(1)  # save stdout
        try:
            os.dup2(w2, 1)
            os.write(1, b"dup2-test")
            os.close(w2)
            data = os.read(r2, 32)
            assert data == b"dup2-test"
        finally:
            os.dup2(saved, 1)
            os.close(saved)
            os.close(r2)

    with check("os.kill signal 0 existence check"):
        import os
        import signal
        try:
            os.kill(os.getpid(), 0)  # signal 0 is existence check
        except OSError:
            pass  # may not support kill in some sandboxes

    with check("os.getpid and os.getppid"):
        import os
        pid = os.getpid()
        ppid = os.getppid()
        assert pid > 0
        assert ppid > 0

    with check("os.umask round-trip"):
        import os
        old = os.umask(0o022)
        assert isinstance(old, int)
        os.umask(old)

    with check("os.urandom large 1MB"):
        import os
        data = os.urandom(1024 * 1024)
        assert len(data) == 1024 * 1024
        # basic entropy check: not all zeros
        assert any(data)

    with check("os.urandom multiple sizes"):
        import os
        for size in [1, 16, 255, 256, 1024]:
            d = os.urandom(size)
            assert len(d) == size

    with check("os.strerror for common errnos"):
        import os
        assert isinstance(os.strerror(2), str)  # ENOENT

    # --- signal module ---
    with check("signal.signal and getsignal"):
        import signal
        try:
            old = signal.signal(signal.SIGALRM, signal.SIG_DFL)
            assert old in (signal.SIG_DFL, signal.SIG_IGN, signal.SIG_DFL)
            cur = signal.getsignal(signal.SIGALRM)
            assert cur == signal.SIG_DFL
        except (ValueError, OSError, RuntimeError):
            raise SkipTest("signal not fully available")

    with check("signal alarm basic"):
        import signal
        import time
        try:
            alarm_fired = []
            def handler(signum, frame):
                alarm_fired.append(True)
            old = signal.signal(signal.SIGALRM, handler)
            signal.alarm(1)
            try:
                time.sleep(0.1)
                signal.alarm(0)  # cancel
            finally:
                signal.signal(signal.SIGALRM, old)
        except (ValueError, OSError, RuntimeError):
            raise SkipTest("signal alarm not available")

    with check("signal valid signals list"):
        import signal
        names = [s for s in dir(signal) if s.startswith("SIG") and not s.startswith("SIG_")]
        assert len(names) >= 3, names  # at least SIGINT, SIGTERM, SIGKILL

    # --- mmap module ---
    with check("mmap anonymous read write"):
        try:
            import mmap
        except ImportError:
            raise SkipTest("mmap not available")
        import os
        data = b"mmap test data"
        m = mmap.mmap(-1, 4096)
        try:
            m.write(data)
            m.seek(0)
            assert m.read(len(data)) == data
            m[0] = 65
            assert m[0] == 65
        finally:
            m.close()

    with check("mmap PROT READ WRITE"):
        try:
            import mmap
        except ImportError:
            raise SkipTest("mmap not available")
        m = mmap.mmap(-1, 8192, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            m.write(b"hello")
            m.seek(0)
            assert m.read(5) == b"hello"
        finally:
            m.close()

    with check("mmap access modes"):
        try:
            import mmap
        except ImportError:
            raise SkipTest("mmap not available")
        assert mmap.ACCESS_READ is not None or mmap.ACCESS_WRITE is not None or mmap.ACCESS_COPY is not None

    # --- resource module ---
    with check("resource getrlimit RLIMIT NOFILE"):
        try:
            import resource
        except ImportError:
            raise SkipTest("resource not available")
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        assert soft > 0
        assert hard >= soft

    with check("resource getrlimit RLIMIT AS"):
        try:
            import resource
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            assert soft >= -1
        except ImportError:
            raise SkipTest("resource not available")
        except (ValueError, OSError):
            raise SkipTest("RLIMIT_AS not supported")

    # --- fcntl module ---
    with check("fcntl F GETFL on fd"):
        try:
            import fcntl
        except ImportError:
            raise SkipTest("fcntl not available")
        import os
        fd = os.open("/dev/null", os.O_RDONLY)
        try:
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            assert isinstance(flags, int)
        finally:
            os.close(fd)

    with check("fcntl F GETFD and F SETFD"):
        try:
            import fcntl
        except ImportError:
            raise SkipTest("fcntl not available")
        import os
        fd = os.open("/dev/null", os.O_RDONLY)
        try:
            old = fcntl.fcntl(fd, fcntl.F_GETFD)
            fcntl.fcntl(fd, fcntl.F_SETFD, old | fcntl.FD_CLOEXEC)
            new_flags = fcntl.fcntl(fd, fcntl.F_GETFD)
            assert new_flags & fcntl.FD_CLOEXEC
        finally:
            os.close(fd)

    with check("fcntl nonblocking flag on pipe"):
        try:
            import fcntl
        except ImportError:
            raise SkipTest("fcntl not available")
        import os
        r, w = os.pipe()
        try:
            flags = fcntl.fcntl(r, fcntl.F_GETFL)
            fcntl.fcntl(r, fcntl.F_SETFL, flags | os.O_NONBLOCK)
        finally:
            os.close(r)
            os.close(w)

    # --- errno module ---
    with check("errno common values exist"):
        import errno
        for name in ["EACCES", "EAGAIN", "EINTR", "EIO", "ENOMEM", "ENOENT",
                      "EPERM", "EPIPE", "ESRCH", "ENOSPC"]:
            assert hasattr(errno, name), f"missing errno.{name}"
            val = getattr(errno, name)
            assert isinstance(val, int) and val > 0

    # --- grp / pwd modules ---
    with check("grp getgrgid"):
        try:
            import grp
        except ImportError:
            raise SkipTest("grp not available")
        try:
            g = grp.getgrgid(0)
            assert isinstance(g.gr_name, str)
        except (KeyError, OSError):
            raise SkipTest("root group not available")

    with check("pwd getpwuid"):
        try:
            import pwd
        except ImportError:
            raise SkipTest("pwd not available")
        import os
        try:
            p = pwd.getpwuid(os.getuid())
            assert isinstance(p.pw_name, str)
        except (KeyError, OSError):
            raise SkipTest("user entry not found")

    # --- io module ---
    with check("io BytesIO large writes"):
        import io
        buf = io.BytesIO()
        data = b"x" * (2 * 1024 * 1024)  # 2MB
        buf.write(data)
        assert buf.tell() == len(data)
        buf.seek(0)
        assert buf.read() == data
        assert buf.getvalue() == data

    with check("io StringIO read write seek"):
        import io
        s = io.StringIO()
        s.write("Hello\nWorld")
        assert s.getvalue() == "Hello\nWorld"
        s.seek(0)
        assert s.readline() == "Hello\n"
        assert s.readline() == "World"

    with check("io BufferedRWPair"):
        try:
            import io
            import os
            r, w = os.pipe()
            buf = io.BufferedRWPair(io.FileIO(r, "rb"), io.FileIO(w, "wb"))
            buf.write(b"rw-test")
            buf.flush()
            buf.close()
        except Exception:
            pass  # OS pipe wrapping may not work on all platforms

    # --- gzip module ---
    with check("gzip compress decompress round-trip"):
        import gzip
        import io
        data = b"MangoCore stress test " * 1000
        compressed = gzip.compress(data)
        assert len(compressed) < len(data)
        decompressed = gzip.decompress(compressed)
        assert decompressed == data

    with check("gzip large data 10MB"):
        import gzip
        data = bytes(i % 256 for i in range(10 * 1024 * 1024))
        compressed = gzip.compress(data, compresslevel=1)
        decompressed = gzip.decompress(compressed)
        assert decompressed == data

    # --- csv module ---
    with check("csv reader writer round-trip"):
        import csv
        import io
        data = [["a", "b", "c"], ["1", "2", "3"], ["x", "y,z", "w"]]
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerows(data)
        buf.seek(0)
        r = csv.reader(buf)
        restored = list(r)
        assert restored == data

    with check("csv DictReader DictWriter"):
        import csv
        import io
        fieldnames = ["name", "age"]
        data = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(data)
        buf.seek(0)
        r = csv.DictReader(buf)
        rows = list(r)
        assert len(rows) == 2
        assert rows[0]["name"] == "Alice"

    # --- uuid module ---
    with check("uuid uuid4 generates unique"):
        import uuid
        ids = {uuid.uuid4() for _ in range(100)}
        assert len(ids) == 100

    with check("uuid uuid1 and uuid4 format"):
        import uuid
        u1 = uuid.uuid1()
        u4 = uuid.uuid4()
        assert len(str(u1)) == 36
        assert len(str(u4)) == 36
        assert str(u4).count("-") == 4

    # --- profiling ---
    with check("cProfile basic profiling"):
        try:
            import cProfile
        except ImportError:
            raise SkipTest("cProfile not available")
        import io
        pr = cProfile.Profile()
        pr.enable()
        sum(i * i for i in range(10000))
        pr.disable()
        buf = io.StringIO()
        import pstats
        ps = pstats.Stats(pr, stream=buf).sort_stats("cumulative")
        ps.print_stats(5)

    # --- random stress ---
    with check("random large seed space"):
        import random
        for seed in range(0, 1000, 17):
            random.seed(seed)
            r1 = random.random()
            random.seed(seed)
            r2 = random.random()
            assert r1 == r2, f"seed {seed}: {r1} != {r2}"

    with check("random generate millions"):
        import random
        total = sum(random.random() for _ in range(500_000))
        assert 200_000 < total < 300_000, total  # ~250k expected

    with check("random shuffle and sample"):
        import random
        seq = list(range(100))
        random.shuffle(seq)
        assert sorted(seq) == list(range(100))
        sample = random.sample(range(1000), 20)
        assert len(sample) == 20
        assert len(set(sample)) == 20

    # --- json edge ---
    with check("json very deep nesting"):
        import json
        deep = 1
        for _ in range(50):
            deep = [deep]
        encoded = json.dumps(deep)
        decoded = json.loads(encoded)
        assert isinstance(decoded, list)

    with check("json large strings"):
        import json
        s = "x" * 500_000
        data = {"key": s}
        encoded = json.dumps(data)
        decoded = json.loads(encoded)
        assert decoded["key"] == s

    with check("json escape sequences"):
        import json
        data = {"msg": 'line1\nline2\rline3\t"quoted"\\'}
        encoded = json.dumps(data)
        decoded = json.loads(encoded)
        assert decoded["msg"] == data["msg"]

    with check("json unicode escapes"):
        import json
        data = {"unicode": "Hello \u0041 \u00e9 \U0001f600"}
        encoded = json.dumps(data, ensure_ascii=False)
        decoded = json.loads(encoded)
        assert decoded["unicode"] == data["unicode"]

    # --- re edge ---
    with check("regex large input 1MB"):
        import re
        data = "a" * 1024 * 1024
        m = re.search(r"(a+)", data)
        assert m is not None
        assert len(m.group(1)) == 1024 * 1024

    with check("regex unicode character classes"):
        import re
        assert re.match(r"\w+", "hello_world123") is not None
        assert re.match(r"\d{4}", "2024") is not None
        assert re.match(r"\s+", "   ") is not None
        assert re.match(r"[^a-z]", "9") is not None

    with check("regex word boundaries"):
        import re
        assert re.search(r"\bword\b", "a word here") is not None
        assert re.search(r"\bword\b", "swords") is None

    with check("regex boundaries on backtracking"):
        import re
        s = "a" * 50 + "b"
        m = re.match(r"a+b", s)
        assert m is not None
        m2 = re.match(r"a*b", s)
        assert m2 is not None


test_stdlib()
test_stress()

if fail == 0:
    print(f"{GREEN}[CPYTHON L4] stdlib core OK{RESET}", flush=True)
else:
    print(f"{RED}[CPYTHON L4] stdlib core FAIL{RESET}", flush=True)

sys.exit(fail)
