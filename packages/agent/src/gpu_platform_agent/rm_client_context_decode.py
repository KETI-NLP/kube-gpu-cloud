"""Original committed root context fields, never a client/FD/GPU authority."""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    UNIX_FILE_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_unix_file_decode as files
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class RootContext:
    invocation: tuple[str, int]
    invoking_task_generation: tuple[str, int]
    invoking_task_start_boottime_ns: int
    source_private_generation: tuple[str, int] | None
    clientOSInfo_private_generation: tuple[str, int] | None
    original_pointer_equal_to_source: bool | None
    cached_ProcID: int | None
    root_creation_succeeded: bool
    unresolved: tuple[str, ...]
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    user_process_bound: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    @property
    def cached_ProcID_observed(self):
        return self.cached_ProcID is not None


@dataclass(frozen=True, repr=False)
class Inventory:
    original: files.Inventory = field(repr=False)
    roots: tuple[RootContext, ...] = field(repr=False)
    complete_cached_client_lifetime: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    user_process_bound: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == CLIENT_CONTEXT_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(CLIENT_CONTEXT_MODE))
    reserved = struct.unpack_from("<Q", frames[0], 8)[0]
    check(reserved <= 1024)
    raw = bytearray(frames[1])
    context = []
    for i in range(reserved):
        packed, pid = struct.unpack_from("<2I", raw, i * 128 + 120)
        source, selected, flags, marker = (
            packed & 255,
            (packed >> 8) & 255,
            (packed >> 16) & 255,
            packed >> 24,
        )
        check(marker == 0xC1 and source <= 64 and selected <= 64 and flags in {0, 31, 47})
        check((pid == selected == 0) if flags == 0 else 0 < pid < 2**31)
        context.append((source, selected, flags, pid))
        struct.pack_into("<2I", raw, i * 128 + 120, source, 1)
    original = files.decode(
        dict(
            mode=UNIX_FILE_MODE,
            frames=(frames[0], bytes(raw), *frames[2:]),
            status=projection["status"],
        ),
        scope,
        current=current,
    )
    pages = original.original.original.original
    native = pages.lineage.tasks.allocations.native
    lineage = pages.lineage.tasks
    tasks = {row.invocation: row.task_generation for row in lineage.invocations}
    recognized = {
        c.client_generation for c in original.original.original.policy_history.client_origins
    }
    roots = []
    for call, (source, selected, flags, pid) in zip(native.calls, context, strict=True):
        check(selected <= len(original.files))
        is_root = (
            call.kind in {1, 2}
            and call.before[0] == call.before[1] == 0
            and call.before[3] in {0, 1, 0x41}
        )
        if not is_root:
            check(flags == pid == selected == 0)
            continue
        check(flags != 0 or not call.successful)
        if flags:
            check(pid == call.worker >> 32)
            if source and selected:
                check((source == selected) == (flags == 31))
        task_id = tasks[call.token]
        task = lineage.tasks[task_id[1] - 1]
        check(task.generation == task_id and task.worker == call.worker)

        def token(n):
            return (scope.capture_epoch, n) if n else None

        unresolved = ["all-client-updates-FD-aliases-external-delegation-and-GPU-fence-unresolved"]
        if not flags:
            unresolved.append("constructor-not-observed-on-failed-root")
        if not selected:
            unresolved.append("clientOSInfo-private-birth-unobserved")
        if not source:
            unresolved.append("original-source-private-birth-unobserved")
        succeeded = call.token in recognized
        if not succeeded:
            unresolved.append("failed-or-uncertain-root-is-not-a-live-client")
        roots.append(
            RootContext(
                call.token,
                task_id,
                task.start_boottime_ns,
                token(source),
                token(selected),
                None if not flags else flags == 31,
                pid or None,
                succeeded,
                tuple(unresolved),
            )
        )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, tuple(roots))
