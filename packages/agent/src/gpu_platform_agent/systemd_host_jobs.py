"""One original PID1 stream's bounded JobRemoved observer, not GPU proof."""

import ctypes as c
import time

from gpu_platform_evidence import canonical

from gpu_platform_agent.systemd_deadline import BASE, IFACE
from gpu_platform_agent.systemd_private_manager import _job_path, check

RESULTS = {
    "done",
    "canceled",
    "timeout",
    "failed",
    "dependency",
    "skipped",
}
CALLBACK = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p, c.c_void_p)


def value(unit, body):
    check(type(body) is dict and set(body) == {"id", "job", "unit", "result"})
    check(type(body["id"]) is int and 0 < body["id"] < 2**32)
    check(_job_path(canonical({"type": "o", "data": [body["job"]]})) == body["job"])
    check(body["job"] == "/org/freedesktop/systemd1/job/" + str(body["id"]))
    check(body["unit"] == unit and body["result"] in RESULTS)
    return body


class HostJobWatch:
    def __init__(self, bus, unit):
        self.bus, self.unit = bus, unit
        self.slot, self.rows, self.failed, self.closed = c.c_void_p(), {}, False, False
        self.callback = CALLBACK(self._signal)
        lib = bus.lib
        definitions = {
            "sd_bus_match_signal": (
                [
                    c.c_void_p,
                    c.POINTER(c.c_void_p),
                    c.c_char_p,
                    c.c_char_p,
                    c.c_char_p,
                    c.c_char_p,
                    CALLBACK,
                    c.c_void_p,
                ],
                c.c_int,
            ),
            "sd_bus_slot_unref": ([c.c_void_p], c.c_void_p),
            "sd_bus_process": ([c.c_void_p, c.POINTER(c.c_void_p)], c.c_int),
            "sd_bus_wait": ([c.c_void_p, c.c_uint64], c.c_int),
            "sd_bus_message_is_signal": ([c.c_void_p, c.c_char_p, c.c_char_p], c.c_int),
            "sd_bus_message_get_path": ([c.c_void_p], c.c_void_p),
        }
        for name, (args, result) in definitions.items():
            function = getattr(lib, name)
            function.argtypes, function.restype = args, result
        try:
            check(
                lib.sd_bus_match_signal(
                    bus.bus,
                    c.byref(self.slot),
                    None,
                    BASE.encode(),
                    (IFACE + "Manager").encode(),
                    b"JobRemoved",
                    self.callback,
                    None,
                )
                >= 0
                and self.slot.value is not None
            )
            bus.call(BASE, IFACE + "Manager", "Subscribe", [], "", variant=False)
        except BaseException:
            self.close()
            raise

    def _signal(self, message, *_):
        try:
            check(not self.closed)
            lib = self.bus.lib
            check(
                lib.sd_bus_message_is_signal(message, (IFACE + "Manager").encode(), b"JobRemoved")
                > 0
            )
            pointer = lib.sd_bus_message_get_path(message)
            check(pointer is not None and lib.strnlen(pointer, 4097) <= 4096)
            check(c.string_at(pointer).decode() == BASE)
            check(lib.sd_bus_message_get_signature(message, 1) == b"uoss")
            body = dict(
                zip(
                    ("id", "job", "unit", "result"),
                    [self.bus._basic(message, kind) for kind in "uoss"],
                    strict=True,
                )
            )
            check(lib.sd_bus_message_at_end(message, 1) > 0)
            if body["unit"] != self.unit:
                return 0  # Unrelated PID1 jobs are never candidates/authority.
            value(self.unit, body)
            check(body["job"] in self.rows or len(self.rows) < 4)
            check(body["job"] not in self.rows or self.rows[body["job"]] == body)
            self.rows[body["job"]] = body
            return 1
        except Exception:
            self.failed = True  # Never let a Python exception escape a C callback.
            return 0

    def result(self, job, *, timeout, current):
        check(type(timeout) in {int, float} and 0 < timeout <= 60)
        end = time.monotonic() + timeout
        while True:
            current()
            check(not self.closed and not self.failed)
            if job in self.rows:
                result = dict(self.rows[job])
                value(self.unit, result)
                current()
                return result
            check(time.monotonic() < end)
            processed = self.bus.lib.sd_bus_process(self.bus.bus, None)
            check(processed >= 0)
            if processed == 0:
                check(
                    self.bus.lib.sd_bus_wait(
                        self.bus.bus,
                        min(100_000, max(1, int((end - time.monotonic()) * 1_000_000))),
                    )
                    >= 0
                )

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.slot.value is not None:
            self.bus.lib.sd_bus_slot_unref(self.slot)
            self.slot = c.c_void_p()
