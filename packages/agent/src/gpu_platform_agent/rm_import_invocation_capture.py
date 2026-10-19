"""Same original actor: native windows + existing original import lifecycle.

Six bounded hooks, no source/FD adoption, independent provider or accountant.
Safe binding Raw is copied before semantic decoding, including malformed rows.
"""

import ctypes as c
import struct

from gpu_platform_agent import rm_import_invocation_program as program
from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_graph import _Import


class _ImportCapture:
    def __init__(self, current, scope):
        self.native = _AllocationTrace(current, scope)
        self.imported = None
        self.close_result = None
        self.closed = self.sample_attempted = False

    def __enter__(self):
        try:
            self.native.__enter__()
            s = self.native.scope
            self.imported = _Import(
                self.native.current, s.group_id, s.level, thread_bound=True, native=self.native
            )
            self.imported.__enter__()
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def arm(self):
        check(self.final_links() == self.baseline_coverage)
        check(self.imported is not None)
        assert self.imported is not None
        self.imported._fresh()
        self.native.arm()

    def seal(self):
        self.native.seal()

    def sample(self):
        self.native._owned()
        check(not self.sample_attempted and self.imported is not None)
        assert self.imported is not None
        self.sample_attempted = True
        self.native._fresh()
        t = self.imported
        t._fresh()

        def read(fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            t._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = read(t.map_fd, 0, 64)
        value, _ = self.native.sample()
        raw = bytearray((program.LIMIT + 1) * program.RECORD_BYTES)
        # Copy the ENTIRE bounded safe map, including partial/orphan rows after
        # a failed publication. Do not synthesize a clean tail from counters.
        for i in range(program.LIMIT + 1):
            raw[i * 32 : (i + 1) * 32] = read(t.binding_fd, i, 32)
        after = read(t.map_fd, 0, 64)
        status = dict(value["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=program.MODE, frames=(*value["frames"], before + after, bytes(raw)), status=status
        ), self.final_links()

    def final_links(self):
        rows = self.native.final_links()
        if self.imported is not None:
            rows += self.imported._coverage_rows()
        return rows

    def close(self):
        self.native._owned()
        if self.closed:
            check(self.close_result is True)
            return
        try:
            if self.imported is not None:
                self.imported.close()
        finally:
            try:
                self.native.close()
            finally:
                self.closed = True
        self.close_result = True
