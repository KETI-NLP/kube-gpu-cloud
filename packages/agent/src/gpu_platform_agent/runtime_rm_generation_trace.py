"""Single-owner ephemeral OS/RW publication generation correlation.

The original OS guard remains unchanged. A token-correlated later lookup is
not atomic with the earlier failed insert, nor a complete target/GPU fact.
No kernel pointer/token serialization, adoption, pin, row retirement or refund.
"""

import struct
from contextlib import ExitStack
from typing import cast

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_os_error_trace import RMOSErrorTrace
from gpu_platform_agent.runtime_rm_rwlock_trace import RMRWLockTrace
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


class _OS(RMOSErrorTrace):
    THREAD_VALUE_BYTES = 24
    FAILURE_VALUE_BYTES = 32
    MAP_SHAPES = ((2, 4, 8, 1, 0), (1, 8, 16, LIMIT, 0), (1, 8, 16, LIMIT, 0), (1, 8, 32, 64, 0))

    def __init__(self, *args, **kwargs):
        self.link = self.link_pin = None
        self.borrow_pins = None
        super().__init__(*args, **kwargs)

    def _fresh(self):
        check(self.link_pin is None or self.link == self.link_pin)
        check(
            self.borrow_pins is None
            or (self.map_fd, self.threads_fd, self.objects_fd) == self.borrow_pins
        )
        super()._fresh()

    def prepare(self):
        check(not self.started and self.link is None)
        fds = []
        for shape in self.MAP_SHAPES:
            fds.append(self._keep(self._bpf(0, struct.pack("=IIIII", *shape))))
        check(len(set(fds)) == 4)
        self.link = self.link_pin = tuple(fds)

    def extra_maps(self):
        check(self.link is not None)
        self.objects_fd = cast(tuple[int, ...], self.link)[1]
        self.failure_fd = self._failure_pin = self._keep(
            self._bpf(0, struct.pack("=IIIII", 2, 4, self.FAILURE_VALUE_BYTES, 64, 0))
        )
        self.borrow_pins = (self.map_fd, self.threads_fd, self.objects_fd)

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
            rm_rw_link=self.link,
        )

    def extra_failure(self, raw, count, helper_errno):
        linked = struct.unpack_from("=Q", raw, 24)[0]
        check(linked <= count and (helper_errno or linked == 0))
        return dict(post_failure_token_linked_positive_RW_free=linked) if helper_errno else {}


class _RW(RMRWLockTrace):
    THREAD_VALUE_BYTES = 32
    OBJECT_VALUE_BYTES = 16

    def __init__(self, owner, *args, **kwargs):
        self.os_owner = owner
        self.link_pin = owner.link
        self.borrow_pins = None
        super().__init__(*args, **kwargs)

    def _fresh(self):
        check(
            not self.os_owner.closed
            and self.os_owner.link == self.link_pin == self.os_owner.link_pin
        )
        check(
            self.borrow_pins is None
            or (self.map_fd, self.threads_fd, self.objects_fd) == self.borrow_pins
        )
        super()._fresh()

    def create_threads_map(self):
        check(self.link_pin is not None)
        return self.link_pin[3]  # Borrowed, never _keep: OS owner closes once.

    def extra_maps(self):
        self.objects_fd = self.link_pin[2]  # Borrowed, never replace/adopt.
        self.borrow_pins = (self.map_fd, self.threads_fd, self.objects_fd)

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            rm_rwlock=True,
            rm_rw_link=self.link_pin,
        )


class RMGenerationTrace:
    baseline_coverage: list[dict]
    OS_TYPE: type[_OS] | None = None
    RW_TYPE: type[_RW] | None = None

    def __init__(self, current, group_id, level, *, thread_bound=False):
        check(type(thread_bound) is bool)
        self.thread_options = {"thread_bound": True} if thread_bound else {}
        self.os_blocks = (self.OS_TYPE or _OS)(current, group_id, level, **self.thread_options)
        self.locks = None
        self.stack, self.started = ExitStack(), False

    @property
    def closed(self):
        return self.os_blocks.closed and (self.locks is None or self.locks.closed)

    def __enter__(self):
        check(not self.started)
        self.started = True
        try:
            self.os_blocks._fresh()
            self.os_blocks.prepare()
            self.stack.enter_context(self.os_blocks)
            self.locks = (self.RW_TYPE or _RW)(
                self.os_blocks,
                self.os_blocks.current,
                self.os_blocks.group_id,
                self.os_blocks.level,
                **self.thread_options,
            )
            self.stack.enter_context(self.locks)
        except BaseException:
            self.stack.close()
            self.os_blocks.close()  # Includes failure before context entry.
            raise
        return self

    def __exit__(self, *exc):
        return self.stack.__exit__(*exc)

    def close(self):
        try:
            self.stack.close()
        finally:
            self.os_blocks.close()

    def sample(self):
        return self.os_blocks.sample()

    def coverage(self):
        check(self.locks is not None)
        return self.os_blocks.coverage() + cast(_RW, self.locks).coverage()

    def failures(self):
        check(self.locks is not None)
        before = RMOSBlockTrace.sample(cast(_RW, self.locks))
        result = self.os_blocks.failures()
        check(before == RMOSBlockTrace.sample(cast(_RW, self.locks)))
        return {
            **result,
            "profile": "runtime-rm-original-publication-generation/v1",
            "RW_original_counters": before,
            "RW_counter_guards_clean": before["errors"] == 0
            and before["created_entries"] == before["created_returns"],
            "post_failure_lookup_atomic_with_failed_insert": False,
            "generation_link_is_whole_GPU_return_or_authority": False,
        }
