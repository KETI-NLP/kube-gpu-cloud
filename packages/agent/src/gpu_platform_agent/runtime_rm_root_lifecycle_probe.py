"""Pinned RM root class allocation/free component, NEVER whole GPU authority.

This exact loaded build unconditionally allocates a 624-byte RmClient through
the normal nonpaged->OS allocator, without fence/header size adjustment. During
one successful own root creation there must be EXACTLY ONE such allocation.
Uniqueness, not size alone, couples that block to the root. All other target RM
roots, UVM, exported/shared resources and real workload custody remain unproven.
No private object offsets, stack walking, protected-core hook or address export.
"""

import hashlib
import os
import stat
import struct
import threading
import time
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_client_probe import Root, _Session
from gpu_platform_agent.runtime_uvm_lifecycle_probe import (
    _instructions as _uvm_instructions,
)
from gpu_platform_agent.runtime_uvm_lifecycle_probe import (
    _Program,
    _UVMTrace,
)

PROFILE = "own-rm-root-class-lifecycle/v1"
OBJECT_BYTES = 624
KERNEL = "7.0.0-1019-nvidia"
MODULE_SHA256 = "b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719"
BUILD_ID = "5a0ca94ed7552d0098a416f0e07bab6246e70155"
SRCVERSION = "B9F87D2C66AEAE721A6DFF6"


def _compiled_profile(current):
    check(os.uname().release == KERNEL and current() is None)
    path = "/lib/modules/" + KERNEL + "/kernel/nvidia-580-open/nvidia.ko"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
        check(0 < info.st_size < 256 * 1024 * 1024)
        digest = hashlib.sha256()
        offset = 0
        while offset < info.st_size:
            part = os.pread(fd, min(1024 * 1024, info.st_size - offset), offset)
            check(part)
            digest.update(part)
            offset += len(part)
        check(digest.hexdigest() == MODULE_SHA256)
        after = os.fstat(fd)
        check(
            (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
        )
    finally:
        os.close(fd)
    _loaded_profile(current)
    return dict(
        kernel=KERNEL,
        module_sha256=MODULE_SHA256,
        build_id=BUILD_ID,
        srcversion=SRCVERSION,
        object_bytes=OBJECT_BYTES,
    )


def _loaded_profile(current):
    check(current() is None and os.uname().release == KERNEL)
    check(Path("/sys/module/nvidia/srcversion").read_text().strip() == SRCVERSION)
    note = Path("/sys/module/nvidia/notes/.note.gnu.build-id").read_bytes()
    check(note == struct.pack("=III", 4, 20, 3) + b"GNU\0" + bytes.fromhex(BUILD_ID))


def _instructions(state_fd, threads_fd, pid, kind):
    check(all(type(v) is int and 0 <= v < 2**31 for v in (state_fd, threads_fd)))
    check(type(pid) is int and 0 < pid < 2**31)
    check(kind in {"create-entry", "create-return", "destroy-entry", "destroy-return"})
    if kind.startswith("destroy"):
        return _uvm_instructions(state_fd, threads_fd, pid, kind)
    p = _Program()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x85, imm=14)
    e(0x18, dst=1, imm=pid)
    e(0, imm=pid)
    b(0x5D, "exit", dst=0, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    # Separate namespace from destroy's pid_tgid key. No private structures.
    e(0x18, dst=8, imm=pid)
    e(0, imm=pid - 2**31)
    e(0x7B, dst=10, src=8, off=-8)
    p.map(threads_fd)
    p.address(2, -8)
    e(0x85, imm=1)
    e(0xBF, dst=9, src=0)
    if kind == "create-entry":
        e(0x79, dst=8, src=6, off=8)  # public os_alloc_mem size
        b(0x15, "new-frame", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=0)
        b(0x35, "error", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=0)
        b(0x15, "error", dst=8, imm=OBJECT_BYTES)
        b(0x05, "exit")
        p.label("new-frame")
        b(0x55, "exit", dst=8, imm=OBJECT_BYTES)
        e(0x79, dst=1, src=7, off=16)
        b(0x55, "error", dst=1, imm=0)  # ambiguity is NOT an alternate root candidate
        e(0x79, dst=8, src=6, off=0)  # public os_alloc_mem output parameter
        b(0x15, "error", dst=8, imm=0)
        e(0x7B, dst=7, src=8, off=0)
        e(0x7A, dst=10, off=-16, imm=1)
        p.map(threads_fd)
        p.address(2, -8)
        p.address(3, -16)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.increment(16)
    else:
        b(0x15, "exit", dst=9, imm=0)  # unselected allocator return
        e(0x79, dst=1, src=9, off=0)
        b(0x15, "error", dst=1, imm=0)
        b(0x15, "selected-return", dst=1, imm=1)
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=9, src=1, off=0)
        b(0x05, "exit")
        p.label("selected-return")
        e(0x61, dst=1, src=6, off=0)
        b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=3, src=7, off=0)
        b(0x15, "error", dst=3, imm=0)
        e(0x7A, dst=10, off=-16, imm=0)
        p.address(1, -16)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)
        e(0x79, dst=8, src=10, off=-16)
        b(0x15, "error", dst=8, imm=0)
        e(0x79, dst=1, src=7, off=24)
        b(0x55, "error", dst=1, imm=0)
        e(0x7B, dst=7, src=8, off=8)
        e(0x7A, dst=7, off=0, imm=0)
        p.increment(24)
        p.map(threads_fd)
        p.address(2, -8)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    b(0x05, "exit")
    return p.finish()


class _RootTrace(_UVMTrace):
    CREATE_FUNCTION = b"os_alloc_mem\0"
    DESTROY_FUNCTION = b"os_free_mem\0"
    KERNEL_MODULE = "nvidia"

    def instructions(self, kind):
        return _instructions(self.map_fd, self.threads_fd, self.owner[0], kind)


def probe(*, boot_id, current):
    base_current, _, _ = _context(boot_id, current, driver=True)
    compiled = _compiled_profile(base_current)

    def original():
        _loaded_profile(base_current)

    original()
    opened_fd = os.open("/dev/nvidiactl", os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    fd: int | None = opened_fd
    try:
        info = os.fstat(opened_fd)
        check(
            stat.S_ISCHR(info.st_mode)
            and info.st_uid == 0
            and (os.major(info.st_rdev), os.minor(info.st_rdev)) == (195, 255)
        )
        session = _Session(fd, original)
        with _RootTrace(original) as trace:
            check(len(trace.cpus) > 1)
            session.alloc(0, 0, 0x41, Root())
            original()
            before = trace.state()
            check(
                before
                == dict(
                    created_entries=1,
                    created_returns=1,
                    destroy_entries=0,
                    destroy_returns=0,
                    errors=0,
                    selected_object_captured=True,
                    destroy_on_other_thread=False,
                )
            )
            # Preserve the successfully allocated handle only in this creator.
            # Never clear it on FD close as a claim that the GPU was returned.
            check(type(session.root) is int and session.root > 0)
            custody: list[int | None]
            custody, lock, outcome = [fd], threading.Lock(), []

            def close_once():
                with lock:
                    owned, custody[0] = custody[0], None
                if owned is None:
                    return False
                os.close(owned)
                return True

            def close_owned():
                pinned = False
                try:
                    os.sched_setaffinity(0, {trace.cpus[-1]})
                    pinned = os.sched_getaffinity(0) == {trace.cpus[-1]}
                except OSError:
                    pass
                try:
                    closed = close_once()
                except OSError:
                    outcome.append(False)
                else:
                    outcome.append(pinned and closed)

            thread = threading.Thread(target=close_owned, name="own-RM-root-close")
            try:
                fd = None
                thread.start()
            except BaseException:
                close_once()
                raise
            thread.join(10)
            check(not thread.is_alive() and outcome == [True])
            # A successful close is NOT the predicate. Keep the original map
            # and links while waiting for positive block-free entry AND return.
            until = time.monotonic() + 10
            while True:
                original()
                result = trace.state()
                coverage = trace.coverage()
                check(coverage == trace.baseline_coverage and result["errors"] == 0)
                check(
                    result["created_entries"] == result["created_returns"] == 1
                    and result["selected_object_captured"]
                )
                if result["destroy_entries"] == result["destroy_returns"] == 1:
                    break
                check(result["destroy_entries"] in {0, 1} and result["destroy_returns"] == 0)
                if time.monotonic() >= until:
                    raise ValueError("RMRootClassCleanupUnproven")
                time.sleep(0.02)
        original()
        return dict(
            profile=PROFILE,
            boot_id=boot_id,
            driver_version="580.178.04",
            compiled_profile=compiled,
            **result,
            coverage=coverage,
            own_trace_fds_closed=trace.closed,
            perf_anchor_CPU=trace.cpus[0],
            close_thread_singleton_CPU=trace.cpus[-1],
            online_CPU_count=len(trace.cpus),
            root_handle_bound_to_successful_own_ALLOC=True,
            root_class_block_free_observed=True,
            all_target_RM_clients_enumerated=False,
            actual_kernel_deferred_branch_exercised=False,
            GPU_registered_or_program_executed=False,
            original_user_allocation_or_S1_or_central_acceptance=False,
            physical_or_release_or_settlement_authority=False,
        )
    finally:
        if fd is not None:
            os.close(fd)
