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

test_stdlib()

if fail == 0:
    print(f"{GREEN}[CPYTHON L4] stdlib core OK{RESET}", flush=True)
else:
    print(f"{RED}[CPYTHON L4] stdlib core FAIL{RESET}", flush=True)

sys.exit(fail)
