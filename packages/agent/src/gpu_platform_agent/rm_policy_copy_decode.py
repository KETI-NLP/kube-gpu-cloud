"""Original committed copied-request bytes, NOT applied-policy/recipient proof."""

import struct
from dataclasses import dataclass, field, replace

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    POLICY_COPY_MODE,
    TASK_PAGE_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent import rm_dispatch_window_decode as windows
from gpu_platform_agent import rm_dispatch_windows as native
from gpu_platform_agent import rm_inherited_policy as inherited
from gpu_platform_agent import rm_os_descriptor_routes as os_routes
from gpu_platform_agent import rm_resource_ownership as ownership
from gpu_platform_agent import rm_task_page_decode as pages
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Policy:
    invocation: tuple[str, int]
    copied_request: tuple[int, int, int, int] | None
    copy_status: int
    control_status: int
    unresolved: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class Inventory:
    original: pages.Inventory = field(repr=False)
    policies: tuple[Policy, ...] = field(repr=False)
    allocations: allocation.Inventory = field(repr=False)
    policy_history: inherited.History = field(repr=False)
    os_descriptors: tuple[os_routes.Route, ...] = field(repr=False)
    complete_policy_or_delegation_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == POLICY_COPY_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(POLICY_COPY_MODE))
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
        check((row[6] == 3) == policy)
        if not policy:
            continue
        check(call.command == 0x2A and call.parameter_bytes == 32)
        check(call.before[:6] == call.after[:6])
        check(call.before[0] == call.before[1] and call.before[3:6] == (0, 12, 0))
        check(row[4:] == (0, 15, 3, 2) and row[3] == call.after[6] < 2**32)
        check(row[1] < 2**24 and row[2] < 2**32)
        request = None
        issues = ["policy-recipients-and-delegation-history-unresolved"]
        if row[2]:
            check(row[:2] == (0, 0))  # failed/partial copy never publishes bytes
            issues.append("policy-copy-failed")
        else:
            request = (row[0] & 0xFFFFFFFF, row[0] >> 32, row[1] & 0xFFFF, row[1] >> 16)
            if request[2] >= 8 or request[3] & ~7:
                issues.append("unsupported-policy-type-or-action")
        if not call.successful:
            issues.append("policy-control-failed")
        policies.append(Policy(call.token, request, row[2], row[3], tuple(issues)))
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
    # Legacy component interpretation stays available and unchanged. This
    # explicit copied-policy lane refines native reference intervals through
    # the SAME replay, never by whitelisting control0xd04 as a READ.
    prior = original.lineage.tasks.allocations
    context = inherited._Replay(prior.native, tuple(policies), original.lineage.tasks)
    refs = ownership.replay(prior.native, scope.capture_epoch, _capacity=1024, _inherited=context)
    history = context.finish()
    observed = {r[0] for r in refs.references}
    descriptors = tuple(
        replace(
            d,
            reference_generation=d.invocation,
            unresolved=tuple(r for r in d.unresolved if r != "reference-not-established"),
        )
        if d.invocation[1] in observed
        else d
        for d in prior.descriptors
    )
    refined = replace(
        prior,
        references=refs,
        descriptors=descriptors,
        backing_obligations=allocation._obligations(refs, descriptors, prior.native),
    )
    routes = os_routes.classify(refined)
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, tuple(policies), refined, history, routes)
