"""L5: CPython core language features smoke test."""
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
    print(f"{BOLD}[CPYTHON L3] test:{RESET} {name}", flush=True)
    try:
        yield
        print(f"{BOLD}[CPYTHON L3] test:{RESET} {name} {GREEN}PASS{RESET}", flush=True)
    except SkipTest as e:
        print(f"{BOLD}[CPYTHON L3] test:{RESET} {name} {YELLOW}SKIP ({e}){RESET}", flush=True)
    except Exception as e:
        print(f"{BOLD}[CPYTHON L3] test:{RESET} {name} {RED}FAIL ({e}){RESET}", flush=True)
        fail = 1

def test_basic():
    # Arithmetic
    with check("arithmetic"):
        assert 1 + 1 == 2
        assert 3 * 4 == 12
        assert 10 // 3 == 3
        assert 10 % 3 == 1
        assert 2 ** 10 == 1024
        assert -(-5) == 5

    # Strings and bytes
    with check("strings"):
        assert len("hello") == 5
        assert "hello" + " world" == "hello world"
        assert "hello"[1:4] == "ell"
        assert b"abc".decode() == "abc"
        assert "abc".encode() == b"abc"

    # Lists
    with check("lists"):
        lst = [1, 2, 3]
        lst.append(4)
        assert lst == [1, 2, 3, 4]
        assert lst.pop() == 4
        assert len(lst) == 3

    # Dicts
    with check("dicts"):
        d = {"a": 1, "b": 2}
        assert d["a"] == 1
        assert d.get("c", 99) == 99
        assert set(d.keys()) == {"a", "b"}

    # List comprehensions
    with check("comprehensions"):
        assert [x * x for x in range(5)] == [0, 1, 4, 9, 16]
        assert {x: x * 2 for x in range(3)} == {0: 0, 1: 2, 2: 4}

    # Exceptions
    with check("exceptions"):
        caught = False
        try:
            raise ValueError("test error")
        except ValueError:
            caught = True
        assert caught

    # Functions and closures
    with check("functions"):
        def adder(n):
            return lambda x: x + n
        f = adder(10)
        assert f(5) == 15

    # Loops
    with check("loops"):
        total = 0
        for i in range(1, 11):
            total += i
        assert total == 55

    # Booleans and None
    with check("booleans"):
        assert True and True
        assert not False
        assert None is None
        assert 0 != None

    # Set operations
    with check("sets"):
        a = {1, 2, 3}
        b = {3, 4, 5}
        assert a | b == {1, 2, 3, 4, 5}
        assert a & b == {3}

def test_advanced():
    # complex numbers
    with check("complex numbers"):
        c = complex(3, 4)
        assert c.real == 3
        assert c.imag == 4
        assert abs(c) == 5.0
        assert c.conjugate() == complex(3, -4)
        assert c + (1+2j) == complex(4, 6)
        assert c * (1+0j) == c

    # cmath
    with check("cmath"):
        import cmath
        z = cmath.phase(1+1j)
        assert abs(z - 0.785398) < 0.001
        r, phi = cmath.polar(1+1j)
        assert abs(r - 1.4142) < 0.001

    # generators (yield)
    with check("generators"):
        def gen():
            yield 1
            yield 2
            yield 3
        g = gen()
        assert list(g) == [1, 2, 3]

        def fib():
            a, b = 0, 1
            for _ in range(10):
                yield a
                a, b = b, a + b
        assert list(fib()) == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]

        squares = (x*x for x in range(5))
        assert list(squares) == [0, 1, 4, 9, 16]

    # itertools
    with check("itertools"):
        import itertools
        assert list(itertools.islice(itertools.count(5), 3)) == [5, 6, 7]
        assert list(itertools.chain([1, 2], [3, 4])) == [1, 2, 3, 4]
        assert list(itertools.accumulate([1, 2, 3])) == [1, 3, 6]
        prod = itertools.product([1, 2], ["a", "b"])
        assert len(list(prod)) == 4
        cyc = itertools.cycle([1, 2])
        assert next(cyc) == 1
        assert next(cyc) == 2
        assert next(cyc) == 1

    # functools
    with check("functools"):
        import functools
        import operator
        assert functools.reduce(operator.add, [1, 2, 3, 4]) == 10

        def mul(a, b):
            return a * b
        double = functools.partial(mul, 2)
        assert double(5) == 10

        @functools.lru_cache(maxsize=4)
        def expensive(n):
            return n * n
        assert expensive(10) == 100
        assert expensive(10) == 100
        assert expensive.cache_info().hits == 1

    # operator
    with check("operator"):
        import operator
        assert operator.add(3, 4) == 7
        assert operator.mul(3, 4) == 12
        assert operator.itemgetter(1)([10, 20, 30]) == 20
        assert operator.attrgetter("real")(3+4j) == 3.0
        assert operator.length_hint([1, 2, 3]) == 3
        assert operator.truth(1) is True
        assert operator.truth(0) is False

    # dataclasses
    with check("dataclasses"):
        try:
            from dataclasses import dataclass
        except ImportError:
            raise SkipTest("dataclasses not available")
        @dataclass
        class Point:
            x: int
            y: int
        p = Point(1, 2)
        assert p.x == 1
        assert p.y == 2

    # f-strings
    with check("f-strings"):
        name = "world"
        assert f"hello {name}" == "hello world"
        val = 42
        assert f"{val:04d}" == "0042"
        assert f"{val:b}" == "101010"
        assert f"{3.14159:.2f}" == "3.14"

    # memoryview
    with check("memoryview"):
        data = bytearray(b"abcdef")
        mv = memoryview(data)
        assert mv[0] == 97
        assert mv[1:4].tobytes() == b"bcd"
        mv[0] = 65
        assert data[0] == 65

    # memoryview contiguous check
    with check("memoryview contiguous"):
        data = bytearray(b"abcdef")
        mv = memoryview(data)
        assert mv.nbytes == 6
        assert mv.contiguous
        assert mv.itemsize == 1
        assert mv.format == "B"

    # OrderedDict
    with check("OrderedDict"):
        from collections import OrderedDict
        od = OrderedDict()
        od["a"] = 1
        od["b"] = 2
        assert list(od.keys()) == ["a", "b"]
        od.move_to_end("a")
        assert list(od.keys()) == ["b", "a"]

    # namedtuple
    with check("namedtuple"):
        from collections import namedtuple
        Point = namedtuple("Point", ["x", "y"])
        p = Point(10, 20)
        assert p.x == 10
        assert p.y == 20
        assert p[0] == 10
        assert p._asdict() == {"x": 10, "y": 20}

    # deque
    with check("deque"):
        from collections import deque
        dq = deque([1, 2, 3])
        dq.appendleft(0)
        dq.append(4)
        assert list(dq) == [0, 1, 2, 3, 4]
        assert dq.pop() == 4
        assert dq.popleft() == 0
        dq.rotate(1)
        assert list(dq) == [3, 1, 2]

    # int methods
    with check("int methods"):
        assert (42).bit_count() == 3
        assert (-5).bit_length() == 3
        n = 255
        assert n.to_bytes(2, "big") == b"\x00\xff"
        assert int.from_bytes(b"\x01\x00", "big") == 256
        assert int.from_bytes(b"\x01\x00", "little") == 1

    # bytes and bytearray
    with check("bytes methods"):
        b = b"hello world"
        assert b.hex() == "68656c6c6f20776f726c64"
        assert bytes.fromhex("68656c6c6f") == b"hello"
        assert b.startswith(b"hello")
        assert b.endswith(b"world")
        ba = bytearray(b"abc")
        ba[1:3] = b"de"
        assert ba == bytearray(b"ade")

    # string methods
    with check("str methods"):
        s = "  hello world  "
        assert s.strip() == "hello world"
        assert "a,b,c".split(",") == ["a", "b", "c"]
        assert ",".join(["a", "b", "c"]) == "a,b,c"
        assert "hello".replace("l", "x") == "hexxo"
        assert "abc".upper() == "ABC"
        assert "ABC".lower() == "abc"

    # big ints
    with check("big ints"):
        large = 2 ** 255
        assert large >> 255 == 1
        assert (large - 1).bit_length() == 255
        assert pow(3, 100, 1000) == 1
        a = 10 ** 50
        b = 10 ** 50
        assert a * b == 10 ** 100
        assert a + b == 2 * 10 ** 50

    # float methods
    with check("float methods"):
        assert (3.0).is_integer()
        assert not (3.5).is_integer()
        frac = (3.5).as_integer_ratio()
        assert frac == (7, 2)

    # binop edge cases
    with check("binop edge cases"):
        assert -7 // 3 == -3
        assert -7 % 3 == 2
        assert 7 // -3 == -3
        assert 7 % -3 == -2
        assert 1 + True == 2
        assert 3 * False == 0

    # pattern matching (match/case) - Python 3.10+
    with check("pattern matching"):
        try:
            exec("match 42:\n    case 42: result = 'ok'\n    case _: result = 'nope'")
        except SyntaxError:
            raise SkipTest("pattern matching not supported (Python < 3.10)")
        ns = {}
        exec("match [1, 2, 3]:\n    case [x, y, z]: result = (x, y, z)", ns)
        assert ns.get("result") == (1, 2, 3), ns


test_basic()
test_advanced()

if fail == 0:
    print(f"{GREEN}[CPYTHON L3] language core OK{RESET}", flush=True)
else:
    print(f"{RED}[CPYTHON L3] language core FAIL{RESET}", flush=True)

sys.exit(fail)
