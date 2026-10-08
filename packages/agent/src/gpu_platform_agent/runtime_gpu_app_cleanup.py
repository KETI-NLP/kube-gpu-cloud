"""All ORIGINAL app cleanup prerequisites, never GPU return or accounting.

Use existing signed member histories and Owned effects. Empty original history
means no recorded app dispatch, NOT absence of GPU contexts or foreign actors.
Unknown creation/effect records stay unresolved even after another cleanup.
"""

from contextlib import ExitStack, contextmanager

from gpu_platform_evidence import digest
from gpu_platform_evidence.runtime_dispatch import NATIVE_OPERATIONS, UNIT_ROLES

from gpu_platform_agent.runtime_gpu_current import GPUCurrentError, check

STAGES = (
    "deadline-stop-timer",
    "deadline-stop-helper",
    "device-deny",
    "kill",
    "delete",
    "deadline-stop-anchor",
)


def prerequisite(state):
    """Caller supplies replay of the ORIGINAL signed journal under its lease."""
    ops = state["operations"]
    required = set()
    if "device-allow" in ops:
        required.add("device-deny")
    if ops.keys() & NATIVE_OPERATIONS:
        required.update(("kill", "delete"))
    for role in UNIT_ROLES:
        installed = ops.get("deadline-" + role)
        if installed is not None:
            required.add("deadline-stop-" + role)
    unresolved = sorted(op for op, entry in ops.items() if entry["exit_code"] is None)
    pending = [op for op in STAGES if op in required and ops.get(op, {}).get("exit_code") != 0]
    # Original invocation identity must match; signed replay also enforces this.
    for role in UNIT_ROLES:
        installed, stopped = ops.get("deadline-" + role), ops.get("deadline-stop-" + role)
        if stopped is not None:
            check(installed is not None)
            if stopped["exit_code"] == 0:
                check(stopped["invocations"] == installed["invocations"])
    return dict(
        head=state["head"],
        sequence=state["sequence"],
        required_operations=[op for op in STAGES if op in required],
        pending_operations=pending,
        unresolved_operations=unresolved,
        original_app_cleanup_recorded=not pending and not unresolved,
        physical_release_verified=False,
        settlement_authorized=False,
    )


@contextmanager
def all_member_leases(graph):
    """Borrowers before root, consistent with borrower -> root readback order.

    Existing original flocks plus per-member reentrant leases span the whole
    graph transition. No new mutex/store, lock inversion or partially yielded set.
    """
    from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

    check(type(graph) is OwnedGPUHostGraph)
    graph.current()
    check(graph.nodes and set(graph.nodes) == set(graph.refs))
    order = [s for s in graph.nodes if s != graph.root_sha256] + [graph.root_sha256]
    with ExitStack() as stack:
        for sha in order:
            h = graph.nodes[sha].handler
            stack.enter_context(h.authority.lease(h.native.target, "state"))
        graph.current()
        yield


def app_receipts(graph):
    """Fixed current signed heads for every retained member, not just root."""
    graph.current()
    result = {}
    for sha, node in graph.nodes.items():
        h = node.handler
        node._binding(h.target_sha256, h.custody_sha256)
        result[sha] = prerequisite(h.authority.journal.state())
    graph.current()
    return result


def cleanup_apps(graph, *, _owner=None):
    """One complete original-app sequence; existing Unknown lookup only.

    Recheck ALL central/native Owned masks before/after every existing effect.
    Do not create a stop/device/native effect for a member with no original
    corresponding intent. A missing invocation/Unknown/failure stops completion,
    not a reservation/Credit release. Partial receipts stay in original journals.
    """
    try:
        if _owner is not None:
            from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery

            check(type(_owner) is OwnedHostRecovery and _owner.gpu is graph)

        def permissions(operation):
            if _owner is None:
                graph._permissions(operation)
            else:
                _owner._permissions(gpu_operation=operation)

        with all_member_leases(graph):
            permissions("state")
            results = []
            for operation in STAGES:
                for sha, node in graph.nodes.items():
                    state = node.handler.authority.journal.state()
                    status = prerequisite(state)
                    if operation not in status["pending_operations"]:
                        continue
                    permissions(operation)
                    value = node.dispatch(
                        dict(
                            operation=operation,
                            target_sha256=sha,
                            custody_sha256=node.custody_sha256,
                        )
                    )
                    results.append(dict(target_sha256=sha, result=value))
                    permissions(operation)
                    # Never advance past an unresolved/failed original cleanup.
                    check(
                        node.handler.authority.journal.state()["operations"][operation]["exit_code"]
                        == 0
                    )
            permissions("state")
            receipts = app_receipts(graph)
            return dict(
                inventory_sha256=digest(graph.inventory),
                original_members=len(receipts),
                member_receipts=receipts,
                member_results=results,
                original_app_cleanup_recorded=all(
                    r["original_app_cleanup_recorded"] for r in receipts.values()
                ),
                parent_stopped=False,
                root_detached=False,
                physical_release_verified=False,
                settlement_authorized=False,
            )
    except Exception:
        raise GPUCurrentError() from None
