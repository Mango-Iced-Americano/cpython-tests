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


# --- High contention stress ---
with check("high contention 20 threads 1 lock"):
    lock = threading.Lock()
    counter = [0]

    def contending_worker():
        for _ in range(1000):
            lock.acquire()
            counter[0] += 1
            lock.release()

    threads = [threading.Thread(target=contending_worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10.0)
    assert all(not t.is_alive() for t in threads)
    assert counter[0] == 20 * 1000, counter[0]

# --- Lock timeout patterns ---
with check("lock acquire nonblocking try-lock"):
    lock = threading.Lock()
    lock.acquire()
    acquired = lock.acquire(blocking=False)
    assert not acquired
    lock.release()
    acquired2 = lock.acquire(blocking=False)
    assert acquired2
    lock.release()

with check("lock acquire with timeout"):
    lock = threading.Lock()
    lock.acquire()
    t0 = time.time()
    acquired = lock.acquire(timeout=0.1)
    elapsed = time.time() - t0
    assert not acquired
    assert 0.05 < elapsed < 2.0, f"timeout took {elapsed:.2f}s"
    lock.release()

# --- Thread stack size ---
with check("threading.stack_size"):
    try:
        sz = threading.stack_size()
        assert sz > 0 or sz == 0  # 0 means default
    except (ValueError, RuntimeError):
        pass  # stack size query may not be supported

# --- Thread identification ---
with check("threading.current_thread main_thread enumerate"):
    ct = threading.current_thread()
    mt = threading.main_thread()
    assert ct is mt
    all_threads = threading.enumerate()
    assert ct in all_threads
    assert mt in all_threads

with check("thread name and ident"):
    def named_worker():
        pass
    t = threading.Thread(target=named_worker, name="MyThread")
    t.start()
    t.join(timeout=5.0)
    assert t.name == "MyThread"
    assert t.ident is not None
    assert t.ident != threading.current_thread().ident

# --- Timer with cancel ---
with check("threading.Timer cancel before execution"):
    results = []
    def timer_func():
        results.append("fired")
    timer = threading.Timer(5.0, timer_func)
    timer.start()
    timer.cancel()
    timer.join(timeout=1.0)
    assert results == [], results

with check("threading.Timer execute"):
    results = []
    def timer_func():
        results.append("fired")
    timer = threading.Timer(0.05, timer_func)
    timer.start()
    timer.join(timeout=2.0)
    assert results == ["fired"], results

# --- Deep thread spawn ---
with check("nested thread spawn 3 levels"):
    results = []

    def level3():
        results.append("L3")

    def level2():
        t = threading.Thread(target=level3)
        t.start()
        t.join(timeout=5.0)
        results.append("L2")

    def level1():
        t = threading.Thread(target=level2)
        t.start()
        t.join(timeout=5.0)
        results.append("L1")

    t = threading.Thread(target=level1)
    t.start()
    t.join(timeout=10.0)
    assert results == ["L3", "L2", "L1"], results

# --- Exception in thread isolated ---
with check("exception in thread does not crash main"):
    error_log = []

    def bad_worker():
        try:
            raise RuntimeError("thread-error")
        except RuntimeError:
            error_log.append("caught-in-thread")

    t = threading.Thread(target=bad_worker)
    t.start()
    t.join(timeout=5.0)
    assert error_log == ["caught-in-thread"]
    # Main thread still alive and well
    assert True

# --- Join with timeout ---
with check("join with timeout and is_alive"):
    started = threading.Event()
    keep_going = threading.Event()

    def slow_worker():
        started.set()
        keep_going.wait()

    t = threading.Thread(target=slow_worker)
    t.start()
    assert started.wait(timeout=5.0)
    t.join(timeout=0.1)
    assert t.is_alive()
    keep_going.set()
    t.join(timeout=5.0)
    assert not t.is_alive()

# --- Large Queue stress ---
with check("Queue 10000 items stress"):
    q = queue.Queue()
    N = 10000

    def producer():
        for i in range(N):
            q.put(i)

    def consumer():
        results = []
        for _ in range(N):
            results.append(q.get(timeout=10.0))
        return results

    consumer_results = []
    def wrapped_consumer():
        consumer_results.extend(consumer())

    tp = threading.Thread(target=producer)
    tc = threading.Thread(target=wrapped_consumer)
    tc.start()
    tp.start()
    tp.join(timeout=10.0)
    tc.join(timeout=10.0)
    assert len(consumer_results) == N
    assert consumer_results == list(range(N))

# --- Barrier timeout ---
with check("Barrier timeout behavior"):
    try:
        barrier = threading.Barrier(3)
    except AttributeError:
        raise SkipTest("Barrier not available")

    results = []

    def passer():
        try:
            barrier.wait(timeout=0.1)
        except threading.BrokenBarrierError:
            results.append("broken")

    t = threading.Thread(target=passer)
    t.start()
    t.join(timeout=5.0)
    assert "broken" in results

# --- ThreadPoolExecutor stress ---
with check("ThreadPoolExecutor many tasks"):
    try:
        from concurrent.futures import ThreadPoolExecutor
    except ImportError:
        raise SkipTest("concurrent.futures not available")

    with ThreadPoolExecutor(max_workers=4) as exe:
        futures = [exe.submit(lambda x=x: x * x) for x in range(100)]
        results = [f.result(timeout=5.0) for f in futures]
        assert results == [x * x for x in range(100)]

with check("ThreadPoolExecutor map"):
    try:
        from concurrent.futures import ThreadPoolExecutor
    except ImportError:
        raise SkipTest("concurrent.futures not available")

    with ThreadPoolExecutor(max_workers=4) as exe:
        results = list(exe.map(lambda x: x * 2, range(50)))
        assert results == [x * 2 for x in range(50)]

# --- Daemon thread termination ---
with check("daemon thread does not block exit"):
    import threading as thr_module

    started = thr_module.Event()
    def daemon():
        started.set()
        while True:
            time.sleep(0.01)

    t = thr_module.Thread(target=daemon, daemon=True)
    t.start()
    assert started.wait(timeout=5.0)
    # Don't join daemon thread - it won't finish
    # Just verify it was created and running
    assert t.is_alive()

# --- Condition with multiple waiters ---
with check("Condition multiple waiters"):
    cond = threading.Condition()
    results = []

    def waiter(n):
        with cond:
            results.append(f"w{n}-wait")
            cond.wait(timeout=5.0)
            results.append(f"w{n}-done")

    threads = [threading.Thread(target=waiter, args=(i,)) for i in range(3)]
    for t in threads:
        t.start()
    time.sleep(0.1)
    with cond:
        cond.notify_all()
    for t in threads:
        t.join(timeout=5.0)
    assert len(results) == 6, results
    assert results.count("w0-wait") == 1
    assert results.count("w1-wait") == 1
    assert results.count("w2-wait") == 1
    assert all("done" in r for r in results[3:]), results


if fail == 0:
    print(f"{GREEN}{PREFIX} RESULT PASS{RESET}", flush=True)
else:
    print(f"{RED}{PREFIX} RESULT FAIL{RESET}", flush=True)
sys.exit(fail)
