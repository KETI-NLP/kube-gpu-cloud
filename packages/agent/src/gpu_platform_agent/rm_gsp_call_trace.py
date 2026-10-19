"""Same owned RM window maps plus fixed GSP copy callbacks; diagnostic only.

No caller addresses, arbitrary programs, durable state, pins, source enrollment
or admission/fence/settlement. Resolve private targets against the exact public
module BEFORE effects; preserve copied raw for original S1 current-loss handling.
"""

import ctypes as c
import struct
from pathlib import Path

from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile


def _targets(current):
    check(current() is None)
    check(_compiled_profile(current)["module_sha256"] == diagnostic.MODULE_SHA256)
    found: dict[str, list[int]] = {
        name: []
        for name in (
            "GspMsgQueueSendCommand",
            "GspMsgQueueReceiveStatus",
            "portMemCopy",
            "os_mem_copy",
        )
    }
    with Path("/proc/kallsyms").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) >= 3 and fields[2] in found:
                check(len(fields) == 4 and fields[1] in {"t", "T"} and fields[3] == "[nvidia]")
                check(
                    len(fields[0]) == 16 and all(value in "0123456789abcdef" for value in fields[0])
                )
                address = int(fields[0], 16)
                check(2**32 <= address < 2**64 - 1000 and address % 4 == 0)
                found[fields[2]].append(address)
    check(all(len(values) == 1 for values in found.values()))
    check(len({values[0] for values in found.values()}) == 4)
    check(current() is None)
    return found["GspMsgQueueSendCommand"][0], found["GspMsgQueueReceiveStatus"][0]


class _JointTrace(windows._WindowTrace):
    def __init__(self, current, scope):
        check(type(scope) is completion.Scope)
        self.targets = self.targets_pin = _targets(current)
        self.copies_fd = self.copies_pin = None
        self.pending_fd = self.pending_pin = None
        super().__init__(current, scope)

    def _owned(self):
        super()._owned()
        check(self.targets is self.targets_pin)

    def _fresh(self):
        super()._fresh()
        if self.copies_pin is not None:
            check(
                self._identity(self.copies_fd, (2, 4, copies.RECORD_BYTES, copies.LIMIT, 0))
                == self.copies_pin
            )
        if self.pending_pin is not None:
            check(
                self._identity(self.pending_fd, (1, 8, copies.PENDING_BYTES, copies.LIMIT, 0))
                == self.pending_pin
            )

    def create_threads_map(self):
        result = super().create_threads_map()
        check(self.pending_fd is self.pending_pin is None)
        self.pending_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 1, 8, copies.PENDING_BYTES, copies.LIMIT, 0))
        )
        self.pending_pin = self._identity(
            self.pending_fd, (1, 8, copies.PENDING_BYTES, copies.LIMIT, 0)
        )
        return result

    def extra_maps(self):
        check(self.copies_fd is self.copies_pin is None)
        self.copies_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, copies.RECORD_BYTES, copies.LIMIT, 0))
        )
        self.copies_pin = self._identity(
            self.copies_fd, (2, 4, copies.RECORD_BYTES, copies.LIMIT, 0)
        )
        super().extra_maps()

    def kinds(self):
        return ("copy-return", "copy-entry", "call-exit", "call-entry")

    def function(self, kind):
        check(kind in self.kinds())
        return b"os_mem_copy\0" if kind.startswith("copy-") else completion.SYMBOL

    def probe_offset(self, kind):
        check(kind in self.kinds())
        return 0 if kind.startswith("copy-") else windows.OFFSETS[kind]

    def instructions(self, kind):
        if kind in windows.OFFSETS:
            return super().instructions(kind)
        return copies.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.copies_fd,
            self.pending_fd,
            self.scope,
            self.targets,
            kind,
        )

    def sample(self):
        self._owned()
        check(self.arm_attempted and self.seal_attempted and not self.sample_attempted)
        self.sample_attempted = True
        self._fresh()
        before = self._map()
        native_count = struct.unpack_from("<Q", before, 16)[0]
        copy_count = struct.unpack_from("<Q", before, 96)[0]
        buffers = []
        for fd, count, limit, size in (
            (self.records_fd, native_count, windows.LIMIT, windows.RECORD_BYTES),
            (self.copies_fd, copy_count, copies.LIMIT, copies.RECORD_BYTES),
        ):
            data = bytearray(limit * size)
            for index in range(min(count, limit)):
                key, value = c.c_uint32(index), c.create_string_buffer(size)
                self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0))
                data[index * size : (index + 1) * size] = value.raw
            buffers.append(bytes(data))
        after = self._map()
        # No post-read current admission here: original owner must first retain
        # exact bytes, then record ScopeLost. No semantic parser before Raw.
        return copies.project(
            self.scope, before, buffers[0], buffers[1], after
        ), self._coverage_rows()
