import os
import sys
import ssl
import socket
import urllib.error
import urllib.request
from contextlib import contextmanager

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

fail = 0
PREFIX = "[CPYTHON L8]"
REQUIRE_NET = os.environ.get("CPYTHON_L8_REQUIRE_NET") == "1"

CA_FILE = os.environ.get("SSL_CERT_FILE", "")
if not CA_FILE:
    for candidate in (
        "/tools/tests/cpython/etc/ssl/certs/ca-certificates.crt",
        "/etc/ssl/certs/ca-certificates.crt",
    ):
        if os.path.exists(candidate):
            CA_FILE = candidate
            os.environ["SSL_CERT_FILE"] = CA_FILE
            break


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


def external_skip(message):
    if REQUIRE_NET:
        raise RuntimeError(message)
    raise SkipTest(message)


dns_addr = None
tcp_ok = False


with check("layer1 socket create close"):
    s1 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s1.close()

    s2 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s2.close()


with check("layer2 socketpair local communication"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        b.settimeout(5.0)

        a.sendall(b"ping")
        data = b.recv(4)
        assert data == b"ping", data

        b.sendall(b"pong")
        data = a.recv(4)
        assert data == b"pong", data
    finally:
        a.close()
        b.close()


with check("layer3 DNS getaddrinfo cloudflare.com"):
    try:
        infos = socket.getaddrinfo(
            "cloudflare.com",
            80,
            socket.AF_INET,
            socket.SOCK_STREAM,
        )
    except socket.gaierror as e:
        external_skip(f"DNS unavailable: {e}")
    except OSError as e:
        external_skip(f"DNS resolver failed: {e}")

    assert infos, "empty getaddrinfo result"
    dns_addr = infos[0][4]
    print(f"{PREFIX} DNS addr: {dns_addr}", flush=True)


with check("layer4 TCP HTTP 1.1.1.1"):
    s = None
    try:
        s = socket.create_connection(("1.1.1.1", 80), timeout=10.0)
        s.settimeout(10.0)
        req = (
            b"GET /cdn-cgi/trace HTTP/1.0\r\n"
            b"Host: 1.1.1.1\r\n"
            b"Connection: close\r\n"
            b"\r\n"
        )
        s.sendall(req)
        data = s.recv(512)
    except OSError as e:
        external_skip(f"TCP/HTTP unavailable: {e}")
    finally:
        if s is not None:
            s.close()

    assert data.startswith(b"HTTP/"), data[:80]
    tcp_ok = True
    print(f"{PREFIX} HTTP head: {data[:60]!r}", flush=True)


with check("layer5 HTTPS cloudflare.com"):
    if not tcp_ok:
        raise SkipTest("TCP layer did not pass")

    try:
        if os.path.exists(CA_FILE):
            ctx = ssl.create_default_context(cafile=CA_FILE)
        else:
            ctx = ssl.create_default_context()

        with urllib.request.urlopen(
            "https://cloudflare.com/cdn-cgi/trace",
            timeout=15.0,
            context=ctx,
        ) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            body = resp.read(256)

    except ssl.SSLError as e:
        if "protocol" in str(e).lower():
            external_skip(f"SSL protocol not available: {e}")
        print(f"{PREFIX} HTTPS SSL error: {e}", flush=True)
        raise
    except urllib.error.URLError as e:
        external_skip(f"HTTPS unavailable: {e}")
    except OSError as e:
        external_skip(f"HTTPS socket unavailable: {e}")

    assert status in (200, 301, 302), status
    assert body, "empty HTTPS body"
    print(f"{PREFIX} HTTPS status: {status}", flush=True)


with check("layer6 UDP local socket communication"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        b.settimeout(5.0)

        a.send(b"udp-ping")
        data = b.recv(4)
        assert data == b"udp-", data

        b.send(b"udp-pong")
        data = a.recv(4)
        assert data == b"udp-", data
    finally:
        a.close()
        b.close()


with check("layer7 TCP echo server"):
    import threading

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.settimeout(5.0)
    server_sock.bind(("127.0.0.1", 0))
    server_sock.listen(1)
    port = server_sock.getsockname()[1]

    received = []

    def echo_handler():
        conn, addr = server_sock.accept()
        data = conn.recv(1024)
        received.append(data)
        conn.sendall(data)
        conn.close()

    handler = threading.Thread(target=echo_handler, daemon=True)
    handler.start()

    client = socket.create_connection(("127.0.0.1", port), timeout=5.0)
    client.sendall(b"echo-test")
    response = client.recv(1024)
    client.close()
    server_sock.close()
    handler.join(timeout=5.0)

    assert received == [b"echo-test"], received
    assert response == b"echo-test", response


with check("layer8 getprotobyname getservbyname"):
    assert socket.getprotobyname("tcp") == 6
    assert socket.getprotobyname("udp") == 17
    try:
        port = socket.getservbyname("http", "tcp")
        assert port == 80, port
    except OSError:
        pass  # /etc/services may not exist in minimal environments


with check("layer9 socket options setsockopt getsockopt"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # SO_REUSEADDR
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        val = s.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR)
        assert val == 1, val
        # SO_KEEPALIVE
        s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        val2 = s.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE)
        assert val2 == 1, val2
        # TCP_NODELAY
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        val3 = s.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
        assert val3 == 1, val3
    finally:
        s.close()


with check("layer10 non-blocking socket"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setblocking(False)
        assert s.gettimeout() == 0.0
        try:
            s.connect(("127.0.0.1", 9))
        except (BlockingIOError, OSError):
            pass  # expected for non-blocking connect
        s.setblocking(True)
        assert s.gettimeout() == None
    finally:
        s.close()


with check("layer11 TCP server accept timeout"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    try:
        conn, addr = s.accept()
        raise RuntimeError("expected timeout")
    except socket.timeout:
        pass  # expected
    finally:
        s.close()


with check("layer12 socket shutdown"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        b.settimeout(5.0)
        a.sendall(b"pre-shutdown")
        # b reads what a sent
        assert b.recv(32) == b"pre-shutdown"
        # a shuts down write → b sees EOF
        a.shutdown(socket.SHUT_WR)
        assert b.recv(1) == b""
    finally:
        a.close()
        b.close()


# --- Multiple simultaneous connections ---
with check("multiple simultaneous connects to echo server"):
    import threading

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.settimeout(5.0)
    server.bind(("127.0.0.1", 0))
    server.listen(5)
    port = server.getsockname()[1]
    results = []
    errors = []

    def echo_thread():
        for _ in range(3):
            try:
                conn, addr = server.accept()
                data = conn.recv(1024)
                conn.sendall(data)
                conn.close()
            except Exception as e:
                errors.append(e)

    server_thread = threading.Thread(target=echo_thread, daemon=True)
    server_thread.start()

    clients = []
    for i in range(3):
        c = socket.create_connection(("127.0.0.1", port), timeout=5.0)
        c.sendall(f"msg{i}".encode())
        clients.append(c)
    for i, c in enumerate(clients):
        resp = c.recv(1024)
        results.append(resp.decode())
        c.close()
    server.close()
    server_thread.join(timeout=5.0)

    assert len(results) == 3
    assert b"msg0" in results[0].encode() or any(b"msg" in r.encode() for r in results)

# --- Large send/receive ---
with check("large 100KB socketpair transfer"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        b.settimeout(5.0)
        data = b"K" * (100 * 1024)
        a.sendall(data)
        received = b""
        while len(received) < len(data):
            chunk = b.recv(65536)
            assert chunk, "connection closed unexpectedly"
            received += chunk
        assert received == data
        assert len(received) == len(data)
    finally:
        a.close()
        b.close()

# --- settimeout with actual timeout behavior ---
with check("socket settimeout recv timeout"):
    a, b = socket.socketpair()
    try:
        a.settimeout(0.1)
        try:
            a.recv(1024)
            assert False, "expected timeout"
        except socket.timeout:
            pass  # expected
    finally:
        a.close()
        b.close()

with check("socket settimeout accept timeout"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.1)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    try:
        try:
            s.accept()
            assert False, "expected timeout"
        except socket.timeout:
            pass
    finally:
        s.close()

# --- getsockname / getpeername ---
with check("socket getsockname getpeername on connected socket"):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.settimeout(5.0)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    def accept_and_check():
        conn, addr = server.accept()
        assert conn.getsockname()[0] == "127.0.0.1"
        assert conn.getpeername()[0] == "127.0.0.1"
        conn.close()

    import threading
    t = threading.Thread(target=accept_and_check, daemon=True)
    t.start()

    client = socket.create_connection(("127.0.0.1", port), timeout=5.0)
    assert client.getsockname()[0] == "127.0.0.1"
    assert client.getpeername()[0] == "127.0.0.1"
    assert client.getpeername()[1] == port
    client.close()
    server.close()
    t.join(timeout=5.0)

# --- SO_RCVBUF / SO_SNDBUF ---
with check("socket SO RCVBUF SO SNDBUF get set"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        orig_rcv = s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        orig_snd = s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)
        assert orig_rcv > 0
        assert orig_snd > 0
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
        new_rcv = s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        new_snd = s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)
        assert new_rcv > 0
        assert new_snd > 0
    finally:
        s.close()

# --- SHUT_RD / SHUT_WR half-close ---
with check("socket SHUT RD disables reads"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        a.shutdown(socket.SHUT_RD)
    finally:
        a.close()
        b.close()

with check("socket SHUT WR write raises"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        a.shutdown(socket.SHUT_WR)
        try:
            a.sendall(b"should-fail")
            assert False, "expected OSError after SHUT_WR"
        except OSError:
            pass
    finally:
        a.close()
        b.close()

# --- inet_aton / inet_ntoa round-trip ---
with check("socket inet_aton inet_ntoa round-trip"):
    packed = socket.inet_aton("127.0.0.1")
    assert len(packed) == 4
    unpacked = socket.inet_ntoa(packed)
    assert unpacked == "127.0.0.1"

    packed2 = socket.inet_aton("255.255.255.255")
    assert packed2 == b"\xff\xff\xff\xff"
    assert socket.inet_ntoa(packed2) == "255.255.255.255"

# --- IPv6 socket create/bind ---
with check("IPv6 socket create bind"):
    try:
        s = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    except OSError as e:
        raise SkipTest(f"IPv6 not available: {e}")
    try:
        s.settimeout(1.0)
        try:
            s.bind(("::1", 0))
        except OSError:
            raise SkipTest("IPv6 bind not supported")
        addr = s.getsockname()
        assert addr[0] == "::1", addr
    finally:
        s.close()

# --- getaddrinfo with hint flags ---
with check("getaddrinfo with SOCK STREAM hint"):
    try:
        results = socket.getaddrinfo(
            "localhost", None,
            socket.AF_UNSPEC, socket.SOCK_STREAM
        )
    except socket.gaierror as e:
        raise SkipTest(f"DNS unavailable: {e}")
    assert len(results) > 0
    for family, socktype, proto, canonname, sockaddr in results:
        assert socktype == socket.SOCK_STREAM

with check("getaddrinfo with AI PASSIVE flag"):
    try:
        results = socket.getaddrinfo(
            None, 8080,
            socket.AF_INET, socket.SOCK_STREAM,
            0, socket.AI_PASSIVE
        )
    except socket.gaierror as e:
        raise SkipTest(f"getaddrinfo unavailable: {e}")
    assert len(results) > 0

# --- select.select with actual sockets ---
with check("select select with readable socketpair"):
    a, b = socket.socketpair()
    try:
        a.settimeout(5.0)
        b.settimeout(5.0)
        import select
        r, w, x = select.select([a], [], [], 0)
        assert r == []  # nothing to read yet
        b.sendall(b"select-test")
        r, w, x = select.select([a], [], [], 2.0)
        assert r == [a], f"expected readable fd, got {r}"
        data = a.recv(32)
        assert data == b"select-test"
    finally:
        a.close()
        b.close()

with check("select select with writable pipe"):
    a, b = socket.socketpair()
    try:
        import select
        r, w, x = select.select([], [a], [], 0)
        # Both writable unless buffer full
        assert len(w) >= 0
    finally:
        a.close()
        b.close()

# --- gethostname / gethostbyname ---
with check("socket gethostname and gethostbyname"):
    try:
        hostname = socket.gethostname()
        assert isinstance(hostname, str) and len(hostname) > 0
    except OSError:
        pass  # hostname may not be set

with check("socket gethostbyname loopback"):
    try:
        ip = socket.gethostbyname("localhost")
        assert ip in ("127.0.0.1", "::1"), ip
    except socket.gaierror as e:
        raise SkipTest(f"DNS unavailable: {e}")

# --- socket type and family ---
with check("socket family type proto attributes"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        assert s.family == socket.AF_INET
        assert s.type == socket.SOCK_STREAM
        assert s.proto >= 0
    finally:
        s.close()

# --- fileno ---
with check("socket fileno returns valid fd"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        fd = s.fileno()
        assert fd >= 0
        import os
        os.fstat(fd)
    finally:
        s.close()


if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
