import sys
import time
import queue
import threading
from contextlib import contextmanager

GREEN  = '\033[32m'
RED    = '\033[31m'
YELLOW = '\033[33m'
BOLD   = '\033[1m'
RESET  = '\033[0m'

fail = 0
PREFIX = "[CPYTHON L6]"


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


with check("thread start join"):
    result = []

    def worker():
        result.append("ran")

    t = threading.Thread(target=worker)
    t.start()
    t.join(timeout=5.0)
    assert not t.is_alive()
    assert result == ["ran"], result


with check("contended lock acquire release"):
    lock = threading.Lock()
    events = []

    lock.acquire()

    def worker():
        events.append("waiting")
        with lock:
            events.append("acquired")

    t = threading.Thread(target=worker)
    t.start()

    deadline = time.time() + 5.0
    while "waiting" not in events and time.time() < deadline:
        time.sleep(0.01)

    assert "waiting" in events, events
    assert "acquired" not in events, events

    lock.release()
    t.join(timeout=5.0)

    assert not t.is_alive()
    assert events == ["waiting", "acquired"], events


with check("queue put get"):
    q = queue.Queue()
    out = []

    def producer():
        q.put("hello")
        q.put("world")

    def consumer():
        out.append(q.get(timeout=5.0))
        out.append(q.get(timeout=5.0))

    tp = threading.Thread(target=producer)
    tc = threading.Thread(target=consumer)
    tc.start()
    tp.start()
    tp.join(timeout=5.0)
    tc.join(timeout=5.0)

    assert not tp.is_alive()
    assert not tc.is_alive()
    assert out == ["hello", "world"], out


with check("four threads increment counter"):
    lock = threading.Lock()
    counter = {"value": 0}

    def increment():
        for _ in range(25):
            with lock:
                counter["value"] += 1

    threads = [threading.Thread(target=increment) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)

    assert all(not t.is_alive() for t in threads)
    assert counter["value"] == 100, counter["value"]


with check("daemon thread starts"):
    started = threading.Event()
    stop = threading.Event()

    def daemon_worker():
        started.set()
        while not stop.is_set():
            time.sleep(0.01)

    t = threading.Thread(target=daemon_worker, daemon=True)
    t.start()

    assert t.daemon
    assert started.wait(timeout=5.0)

    stop.set()
    t.join(timeout=5.0)
    assert not t.is_alive()


with check("RLock reentrant acquire"):
    rlock = threading.RLock()
    acquired = []

    def reentrant():
        with rlock:
            acquired.append("outer")
            with rlock:
                acquired.append("inner")

    t = threading.Thread(target=reentrant)
    t.start()
    t.join(timeout=5.0)
    assert not t.is_alive()
    assert acquired == ["outer", "inner"], acquired


with check("Condition variable notify"):
    cond = threading.Condition()
    ready = []

    def waiter():
        with cond:
            cond.wait(timeout=3.0)
            ready.append("woken")

    def notifier():
        import time
        time.sleep(0.05)
        with cond:
            cond.notify()

    tw = threading.Thread(target=waiter)
    tw.start()
    tn = threading.Thread(target=notifier)
    tn.start()
    tw.join(timeout=5.0)
    tn.join(timeout=5.0)
    assert ready == ["woken"], ready


with check("Semaphore acquire release"):
    sem = threading.Semaphore(2)
    acquired = []

    def worker(n):
        sem.acquire()
        acquired.append(n)
        time.sleep(0.02)
        sem.release()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)
    # All 4 should have acquired (sem is counting, so all pass through)
    assert len(acquired) == 4, acquired


with check("Barrier synchronisation"):
    try:
        barrier = threading.Barrier(3)
    except AttributeError:
        raise SkipTest("Barrier not available (Python < 3.7?)")

    results = []

    def runner():
        barrier.wait(timeout=3.0)
        results.append("past")

    threads = [threading.Thread(target=runner) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)
    assert len(results) == 3, results


with check("threading.local"):
    local = threading.local()

    def set_and_check():
        local.val = "thread_val"
        assert local.val == "thread_val"

    t = threading.Thread(target=set_and_check)
    t.start()
    t.join(timeout=5.0)
    assert not hasattr(local, "val")  # main thread should not see thread's local


with check("Event wait set pattern"):
    evt = threading.Event()
    results = []

    def waiter():
        assert not evt.is_set()
        results.append("waiting")
        assert evt.wait(timeout=3.0)
        results.append("done")

    t = threading.Thread(target=waiter)
    t.start()
    time.sleep(0.05)
    evt.set()
    t.join(timeout=5.0)
    assert results == ["waiting", "done"], results


with check("ThreadPoolExecutor submit"):
    try:
        from concurrent.futures import ThreadPoolExecutor
    except ImportError:
        raise SkipTest("concurrent.futures not available")

    with ThreadPoolExecutor(max_workers=2) as exe:
        fut1 = exe.submit(lambda: 1 + 1)
        fut2 = exe.submit(lambda: 2 + 2)
        assert fut1.result(timeout=5.0) == 2
        assert fut2.result(timeout=5.0) == 4


if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
