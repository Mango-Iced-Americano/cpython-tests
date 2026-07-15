"""Richards OS scheduler simulation benchmark.

Adapted from https://github.com/python/performance
Originally from Martin Richards' "The BCPL Reference Manual"
and the Computer Language Benchmarks Game.
Simulates an operating system task scheduler with task control blocks,
packets, and device I/O handlers.
"""

# --- Task IDs ---
ID_IDLE = 0
ID_WORKER = 1
ID_HANDLER_A = 2
ID_HANDLER_B = 3
ID_DEVICE_A = 4
ID_DEVICE_B = 5

# --- Task states ---
STATE_RUNNING = 0
STATE_RUNNABLE = 1
STATE_SUSPENDED = 2
STATE_HELD = 3

# --- Packet states ---
PACKET_READY = 0
PACKET_WAITING = 1

# --- Queue operations ---
KIND_DEVICE = 0
KIND_WORK = 1


class RBObject:
    """Base class for all richards objects (tasks, packets, etc.)."""

    def __init__(self, identity, kind, state, task_queue, link):
        self.identity = identity  # numeric ID (or -1 for packets)
        self.kind = kind
        self.state = state
        self.task_queue = task_queue  # next task in queue
        self.link = link  # next object in queue
        self.task_list_handle = None  # handle held for task list chain


class Richards:
    """The core scheduler simulation."""

    def __init__(self):
        self.count = 0

    def schedule(self):
        """Run the scheduler until all tasks complete."""
        t = self.task_list
        while t is not None:
            if t.state == STATE_RUNNABLE or t.state == STATE_RUNNING:
                self.count += 1
                # Run the task
                t.state = self.run_task(t)
            t = t.link

    def run_task(self, task):
        """Execute a task based on its identity."""
        if task.identity == ID_IDLE:
            return self.task_idle(task)
        elif task.identity == ID_WORKER:
            return self.task_worker(task)
        elif task.identity == ID_HANDLER_A:
            return self.task_handler_a(task)
        elif task.identity == ID_HANDLER_B:
            return self.task_handler_b(task)
        elif task.identity == ID_DEVICE_A:
            return self.task_device_a(task)
        elif task.identity == ID_DEVICE_B:
            return self.task_device_b(task)
        else:
            return STATE_SUSPENDED

    # --- Task implementations ---

    def task_idle(self, task):
        """Idle task: trace and suspend."""
        task.link = None
        return STATE_SUSPENDED

    def task_worker(self, task):
        """Worker task: process work queue."""
        if task.task_queue is None:
            return STATE_SUSPENDED
        work = task.task_queue
        task.task_queue = work.link
        work.link = self.packet_pending_list
        self.packet_pending_list = work.link  # hold but don't move
        self.packet_pending_list = work
        return STATE_SUSPENDED

    def task_handler_a(self, task):
        """Handler A: process device A queue, create work packets."""
        self.count += 1
        work = task.task_queue
        if work is None:
            return STATE_SUSPENDED
        task.task_queue = work.link

        # Create a work packet for the worker
        wp = RBObject(-1, KIND_WORK, PACKET_READY, None, None)
        wp.link = work.link
        work.link = wp
        # Queue to worker
        self.queue_task(ID_WORKER, work)
        # Queue handler B
        self.queue_task(ID_HANDLER_B, work)
        return STATE_SUSPENDED

    def task_handler_b(self, task):
        """Handler B: process device B queue, create work packets."""
        self.count += 1
        work = task.task_queue
        if work is None:
            return STATE_SUSPENDED
        task.task_queue = work.link

        # Create a work packet and queue to worker
        wp = RBObject(-1, KIND_WORK, PACKET_READY, None, None)
        task.task_queue = self.enqueue(task.task_queue, wp)
        self.queue_task(ID_WORKER, wp)
        return STATE_SUSPENDED

    def task_device_a(self, task):
        """Device A: handle I/O completion."""
        work = task.task_queue
        if work is None:
            return STATE_SUSPENDED
        task.task_queue = work.link
        self.queue_task(ID_HANDLER_A, work)
        return STATE_SUSPENDED

    def task_device_b(self, task):
        """Device B: handle I/O completion."""
        work = task.task_queue
        if work is None:
            return STATE_SUSPENDED
        task.task_queue = work.link
        self.queue_task(ID_HANDLER_B, work)
        return STATE_SUSPENDED

    # --- Queue management ---

    def queue_task(self, task_id, work):
        """Queue a task to process the given work packet."""
        task = self.find_task(task_id)
        if task.task_queue is None:
            task.task_queue = work
            task.state = STATE_RUNNABLE
        else:
            task.task_queue = self.enqueue(task.task_queue, work)

    def find_task(self, task_id):
        """Find a task by ID."""
        t = self.task_list
        while t is not None:
            if t.identity == task_id:
                return t
            t = t.link
        raise ValueError(f"Task {task_id} not found")

    def enqueue(self, queue, work):
        """Append work packet to the end of a queue."""
        if queue is None:
            return work
        head = queue
        while queue.link is not None:
            queue = queue.link
        queue.link = work
        return head

    # --- Initialization ---

    def make_task(self, identity, kind, state, initial_queue):
        """Create a task control block."""
        return RBObject(identity, kind, state, initial_queue, None)

    def make_packet(self, kind):
        """Create a work packet."""
        return RBObject(-1, kind, PACKET_READY, None, None)

    def start(self, n):
        """Initialize the scheduler and run n iterations."""
        # Build initial work packets
        work_queue = None
        for _ in range(n):
            wp = self.make_packet(KIND_WORK)
            wp.link = work_queue
            work_queue = wp

        # Create tasks
        self.task_list = None
        self.task_list = self.make_task(ID_IDLE, 0, STATE_RUNNABLE, None)
        self.task_list.link = self.make_task(ID_WORKER, 1, STATE_SUSPENDED, work_queue)
        self.task_list.link.link = self.make_task(ID_HANDLER_A, 2, STATE_RUNNABLE, None)
        self.task_list.link.link.link = self.make_task(ID_HANDLER_B, 3, STATE_RUNNABLE, None)
        self.task_list.link.link.link.link = self.make_task(ID_DEVICE_A, 4, STATE_RUNNABLE, None)
        self.task_list.link.link.link.link.link = self.make_task(ID_DEVICE_B, 5, STATE_RUNNABLE, None)

        # Give device tasks some initial packets
        p1 = self.make_packet(KIND_DEVICE)
        p2 = self.make_packet(KIND_DEVICE)
        p1.link = p2
        # Find device A and B to give them work
        dev_a = self.find_task(ID_DEVICE_A)
        dev_b = self.find_task(ID_DEVICE_B)
        dev_a.task_queue = p1
        dev_a.state = STATE_RUNNABLE
        dev_b.task_queue = p2
        dev_b.state = STATE_RUNNABLE

        # Run n scheduling cycles
        for _ in range(n):
            self.schedule()


def benchmark():
    """Benchmark: run Richards scheduler simulation."""
    r = Richards()
    r.start(500000)


if __name__ == "__main__":
    benchmark()
