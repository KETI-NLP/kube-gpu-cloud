"""Same owned joint loader plus ONE fixed OS system-time entry witness.

No arbitrary observer/provider, queue/history struct read, pins, source/key,
admission or physical/fence grant. All transient FDs are closed by original
owner, including failures/current loss. No new installed daemon or privilege.
"""

import ctypes as c
import struct
from pathlib import Path

from gpu_platform_agent import gsp_reply_recognition as recognition
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_gsp_call_trace as joint
from gpu_platform_agent.gsp_free_diagnostic import MODULE_SHA256
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile


def _targets(current):
    check(current() is None)
    check(_compiled_profile(current)["module_sha256"] == MODULE_SHA256)
    names = (
        "_kgspCompleteRpcHistoryEntry",
        "_kgspRpcRecvPoll",
        "osGetTimestamp",
        "os_get_system_time",
    )
    found: dict[str, list[int]] = {name: [] for name in names}
    with Path("/proc/kallsyms").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) >= 3 and fields[2] in found:
                check(len(fields) == 4 and fields[1] in {"t", "T"} and fields[3] == "[nvidia]")
                check(len(fields[0]) == 16 and all(ch in "0123456789abcdef" for ch in fields[0]))
                address = int(fields[0], 16)
                check(2**32 <= address < 2**64 - 1000 and address % 4 == 0)
                found[fields[2]].append(address)
    check(all(len(v) == 1 for v in found.values()))
    check(len({v[0] for v in found.values()}) == 4)
    check(current() is None)
    return found[names[0]][0], found[names[1]][0], found[names[2]][0]


class _RecognitionTrace(joint._JointTrace):
    def __init__(self, current, scope):
        check(type(scope) is completion.Scope)
        self.recognition_targets = self.recognition_targets_pin = _targets(current)
        self.recognition_state_fd = self.recognition_state_pin = None
        self.recognition_records_fd = self.recognition_records_pin = None
        super().__init__(current, scope)

    def _owned(self):
        super()._owned()
        check(self.recognition_targets is self.recognition_targets_pin)

    def _fresh(self):
        super()._fresh()
        for fd, pin, size, count in (
            (self.recognition_state_fd, self.recognition_state_pin, recognition.STATE_BYTES, 1),
            (
                self.recognition_records_fd,
                self.recognition_records_pin,
                recognition.RECORD_BYTES,
                recognition.LIMIT,
            ),
        ):
            if pin is not None:
                check(self._identity(fd, (2, 4, size, count, 0)) == pin)

    def extra_maps(self):
        super().extra_maps()
        check(self.recognition_state_fd is self.recognition_state_pin is None)
        check(self.recognition_records_fd is self.recognition_records_pin is None)
        for prefix, size, count in (
            ("state", recognition.STATE_BYTES, 1),
            ("records", recognition.RECORD_BYTES, recognition.LIMIT),
        ):
            fd = self._keep(self._bpf(0, struct.pack("=5I", 2, 4, size, count, 0)))
            pin = self._identity(fd, (2, 4, size, count, 0))
            setattr(self, "recognition_" + prefix + "_fd", fd)
            setattr(self, "recognition_" + prefix + "_pin", pin)

    def kinds(self):
        return ("recognition-entry", *super().kinds())

    def function(self, kind):
        return b"os_get_system_time\0" if kind == "recognition-entry" else super().function(kind)

    def probe_offset(self, kind):
        return 0 if kind == "recognition-entry" else super().probe_offset(kind)

    def instructions(self, kind):
        if kind != "recognition-entry":
            return super().instructions(kind)
        return recognition.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.recognition_state_fd,
            self.recognition_records_fd,
            self.scope,
            self.recognition_targets,
        )

    def _recognition_map(self, fd, index, size):
        key, value = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0))
        return value.raw

    def sample(self):
        # Base performs original owned/arm/seal/one-shot read guard. Do not
        # authorize after read: original S1 must retain Raw before ScopeLost.
        base, rows = super().sample()
        before = self._recognition_map(self.recognition_state_fd, 0, recognition.STATE_BYTES)
        count = struct.unpack_from("<Q", before)[0]
        raw = bytearray(recognition.LIMIT * recognition.RECORD_BYTES)
        for index in range(min(count, recognition.LIMIT)):
            raw[index * recognition.RECORD_BYTES : (index + 1) * recognition.RECORD_BYTES] = (
                self._recognition_map(self.recognition_records_fd, index, recognition.RECORD_BYTES)
            )
        after = self._recognition_map(self.recognition_state_fd, 0, recognition.STATE_BYTES)
        # Existing first-three frames/clock are byte-for-byte untouched.
        return dict(
            mode=recognition.MODE,
            frames=(*base["frames"], before + after + raw),
            status=base["status"],
        ), rows
