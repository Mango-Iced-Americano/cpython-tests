"""Threading overhead benchmark.

Stress-tests CPython's threading: creation/join overhead, lock
acquire/release, Queue put/get, and contention patterns.
"""
import threading
import queue


def _noop():
    pass


def _busy_work(n):
    """Light CPU work inside a thread."""
    s = 0
    for i in range(n):
        s += i * i
    return s


def benchmark():
    """Benchmark: measure thread creation, lock, and Queue throughput."""

    # --- Thread create/join overhead ---
    threads = []
    for _ in range(200):
        t = threading.Thread(target=_noop)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    # --- Threads with light work ---
    threads = []
    for _ in range(100):
        t = threading.Thread(target=_busy_work, args=(5000,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    # --- Lock acquire/release (uncontended) ---
    lock = threading.Lock()
    for _ in range(500000):
        lock.acquire()
        lock.release()

    # --- Lock as context manager ---
    lock2 = threading.Lock()
    for _ in range(50000):
        with lock2:
            pass

    # --- RLock acquire/release ---
    rlock = threading.RLock()
    for _ in range(100000):
        with rlock:
            pass

    # --- Queue: put/get throughput ---
    q = queue.Queue()
    for i in range(100000):
        q.put(i)
    while not q.empty():
        q.get()

    # --- Event: set/wait/clear ---
    evt = threading.Event()
    for _ in range(50000):
        evt.set()
        evt.is_set()
        evt.clear()

    # --- Condition: notify/wait ---
    cond = threading.Condition()
    for _ in range(10000):
        with cond:
            cond.notify()

    # --- Daemon threads ---
    for _ in range(50):
        t = threading.Thread(target=_noop, daemon=True)
        t.start()
        t.join(timeout=0.1)

    return 0


if __name__ == "__main__":
    benchmark()
