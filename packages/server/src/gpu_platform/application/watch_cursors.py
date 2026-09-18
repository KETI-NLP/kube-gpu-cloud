"""Opaque process-local positions: losing state requires an explicit fresh list."""

import secrets
import threading
import time
from collections import OrderedDict

from gpu_platform.domain.models import Problem


class WatchCursors:
    def __init__(self, capacity=4096, ttl=60, clock=time.monotonic):
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self.positions: OrderedDict[str, tuple] = OrderedDict()
        self.lock = threading.Lock()

    def issue(self, binding, version):
        with self.lock:
            now = self.clock()
            while self.positions and (next(iter(self.positions.values()))[0] <= now):
                self.positions.popitem(last=False)
            while len(self.positions) >= self.capacity:
                self.positions.popitem(last=False)
            cursor = "gw2." + secrets.token_urlsafe(32)
            self.positions[cursor] = (now + self.ttl, binding, version)
            return cursor

    def resolve(self, cursor, binding):
        with self.lock:
            row = self.positions.get(cursor) if len(cursor) <= 64 else None
            if not row or row[0] <= self.clock() or row[1] != binding:
                raise Problem("Expired", 410, "새 list로 조회 위치를 다시 취득해야 합니다.")
            return row[2]
