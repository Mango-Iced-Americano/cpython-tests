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


def test_stress():
    # --- Recursion depth ---
    with check("recursion depth 900"):
        def deep(n):
            if n <= 0:
                return 0
            return 1 + deep(n - 1)
        sys.setrecursionlimit(1500)
        try:
            assert deep(900) == 900
        finally:
            sys.setrecursionlimit(1000)

    with check("recursion depth near limit fails gracefully"):
        sys.setrecursionlimit(50)
        def blow(n):
            if n <= 0:
                return 0
            return 1 + blow(n - 1)
        try:
            blow(100)
            assert False, "expected RecursionError"
        except RecursionError:
            pass
        finally:
            sys.setrecursionlimit(1000)

    # --- Large allocations (stress brk/mmap) ---
    with check("large bytearray 20MB"):
        ba = bytearray(20_000_000)
        ba[0] = 0xFF
        ba[-1] = 0xAA
        assert ba[0] == 0xFF
        assert ba[-1] == 0xAA
        del ba

    with check("large list 200k entries"):
        big = list(range(200_000))
        assert len(big) == 200_000
        assert big[0] == 0
        assert big[-1] == 199_999
        del big

    with check("large dict 100k entries"):
        big = {i: i * i for i in range(100_000)}
        assert len(big) == 100_000
        assert big[42] == 1764
        assert big[99999] == 99999 * 99999
        del big

    with check("large set 100k entries"):
        big = set(range(100_000))
        assert len(big) == 100_000
        assert 42 in big
        assert 200_000 not in big
        del big

    # --- Generator stress ---
    with check("nested yield from chain 100 levels"):
        def chain(n):
            if n == 1:
                yield n
            else:
                yield from chain(n - 1)
                yield n
        assert list(chain(100)) == list(range(1, 101))

    with check("generator with yield from + return"):
        def inner():
            yield 1
            yield 2
            return 42
        def outer():
            result = yield from inner()
            yield result
        assert list(outer()) == [1, 2, 42]

    with check("generator throw and close"):
        def gen():
            try:
                yield 1
                yield 2
            except ValueError:
                yield "caught"
            finally:
                pass
        g = gen()
        assert next(g) == 1
        assert g.throw(ValueError) == "caught"
        try:
            next(g)
        except StopIteration:
            pass

    # --- Exception chains ---
    with check("raise X from Y exception chaining"):
        try:
            try:
                raise ValueError("inner")
            except ValueError as e:
                raise RuntimeError("outer") from e
        except RuntimeError as e:
            assert isinstance(e.__cause__, ValueError)
            assert str(e.__cause__) == "inner"

    with check("nested try except finally 3 levels"):
        log = []
        try:
            try:
                try:
                    raise RuntimeError("deep")
                finally:
                    log.append("l1-finally")
            except RuntimeError:
                log.append("l2-except")
                raise
            finally:
                log.append("l2-finally")
        except RuntimeError:
            log.append("l3-except")
        finally:
            log.append("l3-finally")
        assert log == ["l1-finally", "l2-except", "l2-finally", "l3-except", "l3-finally"], log

    with check("finally executes after return"):
        log = []
        def f():
            try:
                return 42
            finally:
                log.append("finally")
        assert f() == 42
        assert log == ["finally"]

    with check("finally executes after exception"):
        log = []
        try:
            try:
                raise RuntimeError("x")
            finally:
                log.append("inner-finally")
                raise  # re-raises original? no, inner-finally has no except
        except RuntimeError:
            log.append("outer-except")
        assert "outer-except" in log

    # --- Unicode edge cases ---
    with check("unicode surrogate pairs"):
        s = "\U0001F600"  # 😀
        assert len(s) == 1
        encoded = s.encode("utf-8")
        assert len(encoded) == 4
        decoded = encoded.decode("utf-8")
        assert decoded == s

    with check("unicode emoji and mixed scripts"):
        s = "Hello 世界 🌍 привет"
        assert len(s) == sum(1 for _ in s)
        b = s.encode("utf-8")
        assert b.decode("utf-8") == s

    with check("unicode surrogateescape round-trip"):
        broken = b"\xed\xa0\x80"  # lone surrogate
        try:
            decoded = broken.decode("utf-8", errors="surrogateescape")
            re_encoded = decoded.encode("utf-8", errors="surrogateescape")
            assert re_encoded == broken
        except UnicodeDecodeError:
            raise SkipTest("surrogateescape not supported")

    with check("unicode normalization NFC NFD"):
        import unicodedata
        nfc = unicodedata.normalize("NFC", "café")
        nfd = unicodedata.normalize("NFD", "café")
        assert len(nfd) >= len(nfc)

    # --- Type conversions ---
    with check("int with various bases"):
        assert int("ff", 16) == 255
        assert int("77", 8) == 63
        assert int("1010", 2) == 10
        assert int("0x10", 0) == 16
        assert int("0o77", 0) == 63
        assert int("0b1010", 0) == 10

    with check("int from float and string limits"):
        assert int(3.9) == 3
        assert int(-3.9) == -3
        assert int("  42  ") == 42
        assert int("+42") == 42
        assert int("-42") == -42
        try:
            int("not a number")
            assert False
        except ValueError:
            pass

    with check("float from weird strings"):
        assert abs(float("3.14") - 3.14) < 0.001
        assert abs(float("  +3.14  ") - 3.14) < 0.001
        assert float("nan") != float("nan")
        assert float("inf") > 1e308
        assert float("-inf") < -1e308
        assert float("1e-3") == 0.001

    with check("complex edge cases"):
        c1 = complex("3+4j")
        assert c1 == 3 + 4j
        c2 = complex("3.5-2.5j")
        assert c2 == 3.5 - 2.5j
        assert complex(1, 2) == 1 + 2j
        assert complex("1") == 1 + 0j

    # --- Slice edge cases ---
    with check("slice negative indices and extended slices"):
        lst = list(range(10))
        assert lst[::-1] == list(range(9, -1, -1))
        assert lst[::-2] == [9, 7, 5, 3, 1]
        assert lst[-5:] == [5, 6, 7, 8, 9]
        assert lst[:-5] == [0, 1, 2, 3, 4]
        assert lst[-3:-1] == [7, 8]

    with check("slice on strings and bytes"):
        s = "0123456789"
        assert s[::2] == "02468"
        assert s[1::2] == "13579"
        assert s[-1::-2] == "97531"
        b = b"0123456789"
        assert b[::3] == b"0369"
        assert b[None:None:None] == b

    with check("slice step=0 raises ValueError"):
        try:
            [1, 2, 3][::0]
            assert False
        except ValueError:
            pass

    with check("empty slice results"):
        assert [1, 2, 3][5:10] == []
        assert [1, 2, 3][3:1:-1] == [3]
        assert "hello"[0:0] == ""

    with check("slice assignment and deletion"):
        lst = [0, 1, 2, 3, 4]
        lst[1:3] = [9, 9, 9]
        assert lst == [0, 9, 9, 9, 3, 4]
        lst[::2] = ["a", "b", "c"]
        assert lst == ["a", 9, "b", 9, "c", 4]
        del lst[1:3]
        assert lst == ["a", 9, "c", 4]

    # --- Function edge cases ---
    with check("default mutable arg behavior"):
        def append_to(n, lst=[]):
            lst.append(n)
            return lst
        r1 = append_to(1)
        r2 = append_to(2)
        assert r1 == [1, 2], r1  # classic mutable default pitfall
        assert r2 == [1, 2], r2

    with check("star args and star star kwargs"):
        def f(a, b, *args, **kwargs):
            return a, b, args, kwargs
        result = f(1, 2, 3, 4, x=10, y=20)
        assert result == (1, 2, (3, 4), {"x": 10, "y": 20})

    with check("unpacking in function call"):
        def g(a, b, c, d):
            return [a, b, c, d]
        assert g(*[1, 2], **{"c": 3, "d": 4}) == [1, 2, 3, 4]
        rng = range
        assert list(rng(*[5])) == [0, 1, 2, 3, 4]

    with check("recursive lambda factorial"):
        # Y combinator not needed, just test lambda referencing itself via name
        fac = lambda n: 1 if n <= 1 else n * fac(n - 1)
        assert fac(5) == 120

    # --- eval / exec ---
    with check("eval complex expressions"):
        assert eval("1 + 2 * 3") == 7
        assert eval("[x*2 for x in range(5)]") == [0, 2, 4, 6, 8]
        assert eval("max(1,2,3)") == 3

    with check("exec with locals and globals"):
        ns = {}
        exec("x = 42\ny = x * 2", ns)
        assert ns["x"] == 42
        assert ns["y"] == 84

    with check("exec with custom globals isolation"):
        g = {}
        l = {}
        exec("a = 1 + 2 + 3 + 4 + 5", g, l)
        assert l["a"] == 15

    with check("eval with empty locals doesn't pollute"):
        loc = {}
        assert eval("2 + 3", {}, loc) == 5

    # --- issubclass / isinstance with abstract ---
    with check("isinstance and issubclass with abc"):
        from collections.abc import Iterable, Mapping, Sequence
        assert isinstance([1, 2, 3], Iterable)
        assert isinstance([1, 2, 3], Sequence)
        assert isinstance({1: "a"}, Mapping)
        assert not isinstance([1, 2], Mapping)
        assert issubclass(list, Sequence)
        assert issubclass(dict, Mapping)
        assert not issubclass(list, Mapping)

    with check("isinstance with tuple of types"):
        assert isinstance(42, (int, float))
        assert isinstance(3.14, (int, float))
        assert not isinstance("x", (int, float))

    # --- Metaclasses ---
    with check("metaclass basics"):
        class Meta(type):
            def __new__(mcs, name, bases, dct):
                dct["meta_tag"] = "from_meta"
                return super().__new__(mcs, name, bases, dct)
        class Foo(metaclass=Meta):
            pass
        assert Foo.meta_tag == "from_meta"
        assert hasattr(Foo, "meta_tag")

    with check("metaclass inheritance"):
        class Base(metaclass=Meta):
            pass
        class Child(Base):
            pass
        assert Child.meta_tag == "from_meta"

    with check("abstractmethod with ABC"):
        from abc import ABC, abstractmethod
        class Animal(ABC):
            @abstractmethod
            def speak(self):
                pass
        class Dog(Animal):
            def speak(self):
                return "woof"
        d = Dog()
        assert d.speak() == "woof"
        try:
            Animal()
            assert False
        except TypeError:
            pass

    # --- Additional edge: division by zero ---
    with check("division by zero raises"):
        for op in [lambda: 1 / 0, lambda: 1 // 0, lambda: 1 % 0]:
            try:
                op()
                assert False
            except ZeroDivisionError:
                pass

    # --- Additional edge: dict ordering preserved (3.7+) ---
    with check("dict insertion order"):
        d = {}
        for i in range(100):
            d[i] = i * i
        assert list(d.keys()) == list(range(100))

    # --- Additional edge: bytes/str boundary ---
    with check("str bytes boundary errors"):
        try:
            "hello" + b"world"
            assert False
        except TypeError:
            pass
        try:
            b"{" + "key"
            assert False
        except TypeError:
            pass


test_basic()
test_advanced()
test_stress()

if fail == 0:
    print(f"{GREEN}[CPYTHON L3] language core OK{RESET}", flush=True)
else:
    print(f"{RED}[CPYTHON L3] language core FAIL{RESET}", flush=True)

sys.exit(fail)
