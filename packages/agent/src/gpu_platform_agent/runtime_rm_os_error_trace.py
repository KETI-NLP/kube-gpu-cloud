"""Same OS capture, original errors partitioned by closed guard site. No authority."""

import ctypes as c
import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_os_error_program import ENTRIES, KINDS, REASONS, VALUE_BYTES
from gpu_platform_agent.runtime_target_driver_trace import instructions


def decode_site(slot, raw):
    """Pure bounded safe counters. Caller separately checks original error total."""
    check(
        type(slot) is int and 0 <= slot < ENTRIES and type(raw) is bytes and len(raw) == VALUE_BYTES
    )
    count, status_or, phase_mask = struct.unpack("=QQQ", raw)
    kind, reason = KINDS[slot // 16], REASONS[slot % 16]
    status = kind == "create-return" and reason == "allocation_status_nonzero"
    helper_errno = kind == "create-return" and reason == "object_insert"
    check(
        count < 2**63
        and status_or < (4096 if helper_errno else 2**32)
        and (status or helper_errno or status_or == 0)
    )
    check(count > 0 or status_or == 0)
    check(not (status or helper_errno) or (status_or > 0) == (count > 0))
    check(phase_mask & ~14 == 0 and (helper_errno or phase_mask == 0))
    check(count > 0 or phase_mask == 0)
    check(reason != "reserved" or count == 0)
    row = dict(phase=kind, reason=reason, count=count)
    if status:
        row.update(public_NV_STATUS_bitwise_OR=status_or, single_status_exact=count == 1)
    if helper_errno:
        row.update(
            public_BPF_errno_bitwise_OR=status_or,
            single_errno_exact=count == 1,
            prior_owned_phase_mask=phase_mask,
        )
    return count, helper_errno, row


class RMOSErrorTrace(RMOSBlockTrace):
    FAILURE_VALUE_BYTES = VALUE_BYTES

    def __init__(self, current, group_id, level, *, thread_bound=False):
        self.failure_fd = self._failure_pin = None
        super().__init__(current, group_id, level, thread_bound=thread_bound)

    def _fresh(self):
        check(not self.closed)
        check(self._failure_pin is None or self.failure_fd == self._failure_pin)
        super()._fresh()

    def extra_maps(self):
        super().extra_maps()
        self.failure_fd = self._keep(
            self._bpf(0, struct.pack("=IIIII", 2, 4, self.FAILURE_VALUE_BYTES, ENTRIES, 0))
        )
        self._failure_pin = self.failure_fd

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            all_rm_blocks=True,
            rm_error_sites_fd=self.failure_fd,
        )

    def failures(self):
        before = self.sample()
        rows, total = [], 0
        for slot in range(ENTRIES):
            key, value = c.c_uint32(slot), c.create_string_buffer(self.FAILURE_VALUE_BYTES)
            self._fresh()
            self._bpf(
                1,
                struct.pack("=IIQQQ", self.failure_fd, 0, c.addressof(key), c.addressof(value), 0),
            )
            self._fresh()
            count, helper_errno, row = decode_site(slot, value.raw[:VALUE_BYTES])
            extra = self.extra_failure(value.raw, count, helper_errno)
            total += count
            if count:
                row.update(extra)
                rows.append(row)
        check(before == self.sample() and total == before["errors"])
        return dict(
            profile="runtime-rm-original-OS-error-sites/v1",
            original_OS=before,
            error_sites=rows,
            errors_accounted=total,
            physical_release_or_accounting_or_execution_authority=False,
        )

    def extra_failure(self, raw, count, helper_errno):
        return {}
