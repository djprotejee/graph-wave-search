from __future__ import annotations
import time
from contextlib import contextmanager

@contextmanager
def perf_timer():
    t0 = time.perf_counter()
    yield lambda: (time.perf_counter() - t0) * 1000.0
