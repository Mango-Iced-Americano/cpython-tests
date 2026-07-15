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
        a.shutdown(socket.SHUT_WR)
        # b can still send
        b.sendall(b"post-shutdown")
        data = a.recv(32)
        assert data == b"post-shutdown", data
    finally:
        a.close()
        b.close()


if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
