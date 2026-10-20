"""Committed diagnostic Raw -> original-call policy observations, NOT grants.

Validate the complete extension before deriving a legacy non-policy descriptor
view. The original Raw, native scalars, policy mutation and poisoned ownership
stay unchanged. Not registered for product S1 or any whole-GPU authority.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_PAGE_MODE, frame_sizes

from gpu_platform_agent import rm_dispatch_window_decode as windows
from gpu_platform_agent import rm_dispatch_windows as native
from gpu_platform_agent import rm_share_policy_capture as capture
from gpu_platform_agent import rm_task_page_decode as pages
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Policy:
    invocation: tuple[str, int]
    before: tuple[int, int, int, int]
    after: tuple[int, int, int, int]
    returned_status: int
    unresolved: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class Inventory:
    original: pages.Inventory = field(repr=False)
    policies: tuple[Policy, ...] = field(repr=False)
    complete_policy_or_delegation_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == capture.MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(TASK_PAGE_MODE))
    calls = windows.decode(
        dict(mode=native.LARGE_MODE, frames=frames[:2], status=projection["status"]),
        scope,
        current=current,
    )
    policies = []
    descriptor_view = bytearray(frames[2])
    for i, call in enumerate(calls.calls):
        row = struct.unpack_from("<8Q", frames[2], i * 64)
        policy = call.kind == 6 and call.before[2] == 0xD04
        check((row[6] == 2) == policy)
        if not policy:
            continue  # the original strict descriptor decoder validates this row
        check(call.command == 0x2A and call.parameter_bytes == 32)
        check(call.before[:6] == call.after[:6])
        check(call.before[0] == call.before[1] and call.before[3:6] == (0, 12, 0))
        check(row[5:] == (15, 2, 2) and row[4] == call.after[6] < 2**32)
        check(row[1] < 2**24 and row[3] < 2**24)

        def fields(pair, flags):
            return pair & 0xFFFFFFFF, pair >> 32, flags & 0xFFFF, flags >> 16

        before, after = fields(*row[:2]), fields(*row[2:4])
        issues = ["policy-recipients-and-delegation-history-unresolved"]
        if before != after:
            issues.append("policy-input-mutated")
        if not call.successful or row[4]:
            issues.append("policy-call-failed")
        if before[2] >= 8 or before[3] & ~7:
            issues.append("unsupported-policy-type-or-action")
        policies.append(Policy(call.token, before, after, row[4], tuple(issues)))
        # Non-policy descriptor fields do not apply to a control invocation.
        # This is a new pure derived view AFTER full validation, never signed
        # or persisted as a replacement for original Raw or an earlier Gap.
        struct.pack_into("<8Q", descriptor_view, i * 64, *([0] * 7), 2)
    original = pages.decode(
        dict(
            projection,
            mode=TASK_PAGE_MODE,
            frames=(*frames[:2], bytes(descriptor_view), *frames[3:]),
        ),
        scope,
        current=current,
    )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, tuple(policies))
