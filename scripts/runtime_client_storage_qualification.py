"""Fixed trusted-operator diagnostic64 qualification, never an S1/issuer port.

Use the actual SAME original39/storage capture with one opt-in getter, not a
second synthetic loader. No arm/seal/sample/boundary/GPU/source/DB call exists
here. Caller owns current target/transport approval. Scope is always labelled
synthetic and unqualified, irrespective of probe/FD success.
"""

import errno
import os
import struct
import threading
import time

from gpu_platform_agent import rm_client_storage_program as storage
from gpu_platform_agent.rm_client_storage_capture import _ClientStorageCapture
from gpu_platform_agent.rm_dispatch_completion import _stamp
from gpu_platform_agent.rm_dispatch_windows import STATE_BYTES, Scope
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_evidence import runtime_gsp_diagnostic as wire

PROFILE = "own-client-storage-context-unarmed-qualification/v1"
EXTRA_KINDS = tuple("client-storage:" + k for k in storage.KINDS)
DEADLINE_SECONDS = 45


def _descriptors():
    result = {}
    for name in os.listdir("/proc/self/fd"):
        try:
            info = os.fstat(int(name))
        except OSError as error:
            check(error.errno == errno.EBADF)  # already-closed directory-list FD only
            continue
        result[int(name)] = info.st_dev, info.st_ino, info.st_mode
    return result


def _coverage(rows):
    check(type(rows) is list and len(rows) == 64 and all(type(r) is dict for r in rows))
    original = [r for r in rows if r.get("kind") not in EXTRA_KINDS]
    extra = [r for r in rows if r.get("kind") in EXTRA_KINDS]
    wire.links(original, mode=wire.VMA_CONTEXT_MODE)  # metadata only, no new wire mode
    check(tuple(r["kind"] for r in extra) == EXTRA_KINDS)
    for row in extra:
        check(
            set(row)
            == {
                "kind",
                "link_id",
                "program_id",
                "program_tag",
                "kernel_probe_missed",
                "BPF_recursion_missed",
            }
        )
        for key in ("link_id", "program_id"):
            check(type(row[key]) is int and 0 < row[key] < 2**32)
        tag = row["program_tag"]
        check(type(tag) is str and len(tag) == 16 and all(c in "0123456789abcdef" for c in tag))
        for key in ("kernel_probe_missed", "BPF_recursion_missed"):
            check(type(row[key]) is int and 0 <= row[key] < 2**64)
    check(len({r["link_id"] for r in rows}) == len({r["program_id"] for r in rows}) == 64)
    check(not wire.missed(rows))


def _inactive(capture, scope):
    native = capture.native
    check(not native.arm_attempted and not native.seal_attempted)
    raw = native._map()  # fixed native guard only, NEVER the sample interface
    check(type(raw) is bytes and len(raw) == STATE_BYTES)
    stamp = _stamp(scope)
    check(struct.unpack_from("<Q", raw)[0] == scope.epoch)
    check(raw[64 : 64 + len(stamp)] == stamp)
    check(all(struct.unpack_from("<Q", raw, offset)[0] == 0 for offset in (8, 32, 48)))


def qualify(scope, *, current):
    """Exactly one entry, no retry, immutable observations and owned cleanup.

    A failed operation/currentness/close is evidence of failure, not empty
    success. Cleanup does NOT require renewed permission. No FD or live object
    is returned; metadata cannot be adopted by a new process/observer/source.
    """
    check(type(scope) is Scope and callable(current))
    owner = os.getpid(), threading.get_native_id()
    started = time.monotonic()

    def fresh():
        check(owner == (os.getpid(), threading.get_native_id()))
        check(time.monotonic() - started < DEADLINE_SECONDS)
        check(current() is None)

    fresh()
    before = _descriptors()
    capture = None
    rows = []
    failures = []
    retained = None
    stage = "constructor"
    try:
        capture = _ClientStorageCapture(fresh, scope)
        stage = "entry"
        capture.__enter__()
        stage = "coverage"
        fresh()
        rows = capture.final_links()
        _coverage(rows)
        _inactive(capture, scope)
        retained = len(set(_descriptors()) - set(before))
        stage = "recheck"
        fresh()
        final = capture.final_links()
        _coverage(final)
        check(final == rows)
        _inactive(capture, scope)
        fresh()
    except BaseException as error:
        failures.append(dict(stage=stage, type=type(error).__name__))
    finally:
        if capture is not None and not capture.closed:
            try:
                capture.close()
            except BaseException as error:
                failures.append(dict(stage="close", type=type(error).__name__))
    after = _descriptors()
    try:
        fresh()
    except BaseException as error:
        failures.append(dict(stage="post-current", type=type(error).__name__))
    closed = capture is not None and capture.closed
    clean = capture is not None and capture.closed and capture.close_result is True
    return dict(
        profile=PROFILE,
        synthetic_unqualified_scope=True,
        qualified=not failures and len(rows) == 64 and clean and after == before,
        links_verified=rows,
        failures=failures,
        retained_extra_FDs_when_ready=retained,
        capture_closed=closed,
        capture_close_success=clean,
        original_descriptor_set_restored=after == before,
        armed=False,
        samples=0,
        GPU_calls=0,
        source_S1_or_accounting_authority=False,
    )
