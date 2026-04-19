import time
from contextlib import contextmanager


class Timer:
    """Collects timing data for request stages."""

    def __init__(self):
        self._timings: dict[str, float] = {}

    @contextmanager
    def measure(self, label: str):
        start = time.perf_counter()
        yield
        self._timings[label] = (time.perf_counter() - start) * 1000

    def get(self, label: str) -> float:
        return round(self._timings.get(label, 0.0), 2)

    @property
    def total(self) -> float:
        return round(sum(self._timings.values()), 2)

    def as_dict(self) -> dict[str, float]:
        return {k: round(v, 2) for k, v in self._timings.items()}
