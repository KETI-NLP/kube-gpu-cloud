"""Fixed own 16KiB shared-allocation window over the SAME diagnostic41 capture.

Trusted operator only, not an installer/worker/source or physical-release port.
Unlike the separately approved inactive qualifier this arms 64 links and issues
own metadata/allocation/duplicate/free ioctls. Actual execution needs that scope.
No extra observer, arbitrary workload, mmap, GPU VA/channel, reset or accounting.
"""

import os
import stat
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

from gpu_platform_agent import rm_client_storage_decode as decoder
from gpu_platform_agent import runtime_rm_shared_probe as shared
from gpu_platform_agent.rm_client_storage_capture import _ClientStorageCapture
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile

from scripts.runtime_client_storage_qualification import _coverage, _descriptors

PROFILE = "own-client-storage-shared-window/v1"
DEADLINE_SECONDS = 45  # Admission deadline; cannot interrupt a stuck kernel ioctl.


@dataclass(frozen=True)
class Window:
    report: dict
    projection: dict | None = field(default=None, repr=False)


def _guard(scope, current):
    original, _, _ = _context(scope.boot_id, current, driver=True, thread_bound=True)
    _compiled_profile(original)
    groups = Path("/proc/self/cgroup").read_text().splitlines()
    check(len(groups) == 1 and groups[0].startswith("0::/"))
    group = groups[0][3:]
    path = "/sys/fs/cgroup" + group
    info = os.stat(path, follow_symlinks=False)
    check(stat.S_ISDIR(info.st_mode) and info.st_uid == 0)
    check(scope.group_id == info.st_ino and scope.level == len(group.split("/")) - 1 > 0)
    pin = info.st_dev, info.st_ino

    def fresh():
        original()
        _loaded_profile(original)
        check(Path("/proc/self/cgroup").read_text().splitlines() == groups)
        now = os.stat(path, follow_symlinks=False)
        check(stat.S_ISDIR(now.st_mode) and (now.st_dev, now.st_ino) == pin)

    fresh()
    return fresh


def _workload(gpu_uuid, fresh):
    """Two own Roots, fixed sysmem allocation/duplicate, frees then final FDs.

    Each cleanup obligation is registered before any subsequent operation. A
    failed Free/close is consumed, never retried; later obligations still run.
    Cleanup deliberately has no current/deadline gate.
    """
    fd = gpu_fd = None
    sessions: list[shared._Session] = []
    errors = []
    try:
        fresh()
        fd = shared._device("/dev/nvidiactl", 255)
        source, destination = shared._Session(fd, fresh), shared._Session(fd, fresh)
        sessions.extend((source, destination))
        fresh()
        gpu_fd = shared._device("/dev/nvidia0", 0)
        shared._register_fd(gpu_fd, fd, fresh)
        for session in sessions:
            session.alloc(0, 0, 0x41, shared.Root())
            session.alloc(session.root, 0x1001, 0x80, shared.Device(0, va_mode=2))
            session.alloc(0x1001, 0x1002, 0x2080, shared.Subdevice(0))
            gid = shared.Gid()
            session.get(0x1002, 0x2080014A, gid)
            check(gid.index == gid.flags == 0 and 0 < gid.length <= 256)
            check(bytes(gid.data[: gid.length]).rstrip(b"\0").decode("ascii") == gpu_uuid)
        shared._allocate(gpu_fd, source.root, fresh)
        shared._duplicate(fd, source.root, destination.root, fresh)
        fresh()
    finally:
        for session in sessions:
            try:
                shared._close_once(session)
            except BaseException as error:
                errors.append(error)
        for owned in (gpu_fd, fd):
            if owned is not None:
                try:
                    os.close(owned)
                except BaseException as error:
                    errors.append(error)
        if errors:
            raise ValueError("OwnAllocationCleanupFailed") from None


def collect(scope, *, gpu_uuid, current):
    """One original capture, one workload, one sealed read; never retry/fallback.

    Private raw bytes stay off the printable report. The caller must durably
    retain the complete projection BEFORE using the existing pure decoder. We
    do not parse it here or invent another host journal/source. Raw collection
    is not firmware success, allocation completeness, S1 or release authority.
    """
    check(type(scope) is Scope and callable(current))
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    owner = os.getpid(), threading.get_native_id()
    start = time.monotonic()
    base = _guard(scope, current)

    def fresh():
        check(owner == (os.getpid(), threading.get_native_id()))
        check(time.monotonic() - start < DEADLINE_SECONDS)
        check(base() is None)

    fresh()
    before = _descriptors()
    capture = None
    projection = None
    rows = []
    failures = []
    armed = sampled = False
    stage = "constructor"
    try:
        capture = _ClientStorageCapture(fresh, scope)
        stage = "entry"
        capture.__enter__()
        stage = "coverage-before"
        rows = capture.final_links()
        _coverage(rows)
        fresh()
        stage = "arm"
        armed = True  # attempt, including ambiguous failure
        capture.arm()
        stage = "workload"
        _workload(gpu_uuid, fresh)
        fresh()
        stage = "seal"
        capture.seal()
        stage = "sample"
        sampled = True
        projection, final = capture.sample()
        _coverage(final)
        check(final == rows)
        stage = "projection"
        check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
        check(projection["mode"] == decoder.MODE)
        frames = projection["frames"]
        check(type(frames) is tuple and all(type(frame) is bytes for frame in frames))
        check(tuple(map(len, frames)) == decoder.FRAME_SIZES)
        check(type(projection["status"]) is dict)
        fresh()
    except Exception as error:
        failures.append(dict(stage=stage, type=type(error).__name__))
    finally:
        if capture is not None and not capture.closed:
            try:
                capture.close()
            except Exception as error:
                failures.append(dict(stage="close", type=type(error).__name__))
    restored = _descriptors() == before
    try:
        fresh()
    except Exception as error:
        failures.append(dict(stage="post-current", type=type(error).__name__))
    clean = capture is not None and capture.closed and capture.close_result is True
    success = not failures and clean and restored and projection is not None
    return Window(
        dict(
            profile=PROFILE,
            raw_window_collected=success,
            decoded=False,
            durably_retained=False,
            synthetic_unqualified_scope=True,
            arm_attempted=armed,
            sample_attempted=sampled,
            links_verified=rows,
            failures=failures,
            capture_close_success=clean,
            original_descriptor_set_restored=restored,
            physical_authority=False,
            source_S1_or_accounting_authority=False,
        ),
        projection if success else None,
    )
