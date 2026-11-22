import mmap
import os
import pickle
import time
from multiprocessing import Semaphore, Value
from pathlib import Path

from Buffers.buffer import Buffer


class Disk(Buffer):
    def __init__(
        self,
        folder,
        capacity=8,
    ):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

        self.capacity = capacity

        self.free = [Semaphore(1) for _ in range(capacity)]
        self.used = [Semaphore(0) for _ in range(capacity)]

        self.head = Value("i", 0)
        self.tail = Value("i", 0)

        self.transfer_time = Value("d", 0.0)
        self.dropped = Value("i", 0)

    def create_slot(self, idx):
        return self.folder / f"slot_{idx}.bin"

    def set_time(self, start):
        elapsed = time.perf_counter() - start
        with self.transfer_time.get_lock():
            self.transfer_time.value += elapsed

    def enqueue(self, payload):
        if payload is None:
            with self.head.get_lock():
                idx = self.head.value
                self.head.value = (idx + 1) % self.capacity
            self.free[idx].acquire()
        else:
            with self.head.get_lock():
                idx = self.head.value
                if not self.free[idx].acquire(False):
                    with self.dropped.get_lock():
                        self.dropped.value += 1
                    return False
                self.head.value = (idx + 1) % self.capacity

        data = pickle.dumps(payload)

        start = time.perf_counter()
        with open(self.create_slot(idx), "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        self.set_time(start)

        self.used[idx].release()
        return True

    def dequeue(self):
        with self.tail.get_lock():
            idx = self.tail.value
            self.tail.value = (idx + 1) % self.capacity

        self.used[idx].acquire()

        start = time.perf_counter()
        with open(self.create_slot(idx), "rb") as f:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                raw = mm.read()
        self.set_time(start)

        self.free[idx].release()
        return pickle.loads(raw)

    def cleanup(self):
        for idx in range(self.capacity):
            self.create_slot(idx).unlink(missing_ok=True)
