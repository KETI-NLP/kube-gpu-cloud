"""In-process tensor observation hook. No network, signing key, or launch authority.

Engine adapters must serialize ALL reload/update/adapter changes through changing(),
and fence every relevant device stream in synchronize(). A Python lock alone does not
protect against arbitrary user code or uninstrumented device writes.
"""

import math
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from threading import RLock
from uuid import UUID, uuid4

from gpu_platform_evidence.tensors import TensorBytes, TensorSummary, measure_tensors


@dataclass(frozen=True)
class LoadedMeasurement:
    worker_epoch: UUID
    model_generation: int
    tensors: TensorSummary


class LoadedTensorHook:
    def __init__(
        self,
        inventory: Callable[[], Iterable[TensorBytes]],
        synchronize: Callable[[], None],
    ):
        self._inventory = inventory
        self._synchronize = synchronize
        self._lock = RLock()
        self._epoch = uuid4()
        self._generation = 0
        self._ready = False
        self._changing = False
        self._measuring = False

    @contextmanager
    def changing(self) -> Iterator[None]:
        """Complete GPU work before publishing a new generation; failures stay unloaded."""
        with self._lock:
            if self._changing or self._measuring:
                raise RuntimeError("reentrant model mutation/measurement")
            self._changing, self._ready = True, False
            self._generation += 1
            try:
                yield
                self._synchronize()
                self._ready = True
            finally:
                self._changing = False

    def measure(
        self, *, max_bytes: int, max_tensors: int = 100_000, timeout: float = 5
    ) -> LoadedMeasurement:
        if isinstance(timeout, bool) or not math.isfinite(timeout) or not 0 < timeout <= 30:
            raise ValueError("measurement timeout must be in (0, 30]")
        deadline = time.monotonic() + timeout
        if not self._lock.acquire(timeout=timeout):
            raise TimeoutError("model mutation barrier busy")
        try:
            if not self._ready or self._changing or self._measuring:
                raise RuntimeError("loaded stable model required")
            self._measuring = True
            try:
                self._synchronize()
                result = measure_tensors(
                    self._inventory(),
                    max_bytes=max_bytes,
                    max_tensors=max_tensors,
                    deadline=deadline,
                )
                self._synchronize()
                if time.monotonic() >= deadline:
                    raise TimeoutError("model observation exceeded deadline")
                return LoadedMeasurement(self._epoch, self._generation, result)
            except BaseException:
                # A failed device fence/stream must not leave the previous model accepted.
                self._ready = False
                raise
            finally:
                self._measuring = False
        finally:
            self._lock.release()
