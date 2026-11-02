"""Official original parent stop; existing controllers/journals own effects."""

from collections.abc import Callable
from contextlib import ExitStack, closing

from gpu_platform_evidence import digest, runtime_dispatch

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_app_cleanup import prerequisite
from gpu_platform_agent.runtime_gpu_current import check
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostRecoveryPlan
from gpu_platform_agent.runtime_gpu_host_references import verify_inventory
from gpu_platform_agent.runtime_gpu_installation_cleanup import restore_installation_parent
from gpu_platform_agent.runtime_gpu_owned_graph import restore_owned_graph
from gpu_platform_agent.runtime_gpu_parent_stop import OriginalGPUParentStop, recorded_parent_stop
from gpu_platform_agent.runtime_host_owned import _member
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_host_reference import verify_reference
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy, PrivateSystemdManager


def execute(
    journal,
    plan,
    inventory,
    cpu,
    snapshot,
    *,
    actor,
    remote,
    custody,
    link_pin_port,
    manager_policy,
):
    """Only original closed GPU graph, plus original CPU prerequisite if recorded.

    A normal Ready graph retains all existing native checks. An initial failed
    installation uses its existing control-only factory, never missing-Ready
    fallback for app cleanup. Known parent replay never opens manager/BPF/writer.
    """
    check(type(journal) is S1InstallJournal and journal.read_only)
    check(inventory is not None and inventory["closed"] and inventory["members"])
    old = snapshot["operations"].get("parent_stop")
    check(old is None or old["response"] is not None)

    def current():
        custody.current()
        check(verify_inventory(journal, plan) == inventory)
        if cpu is not None:
            check(verify_reference(journal, plan) == cpu)
        actual = journal.host_read()
        check(
            {k: v for k, v in actual["operations"].items() if k != "parent_stop"}
            == {k: v for k, v in snapshot["operations"].items() if k != "parent_stop"}
        )
        custody.current()

    for ref, field in [(r, "gpu_permissions") for r in inventory["members"]] + (
        [] if cpu is None else [(cpu, "sandbox_permissions")]
    ):
        body = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[0]
        permission = body[field]
        check(permission["origin"] == remote.transport.server)
        check(permission["transport_kind"] == remote.transport.kind)
        result = remote.inspect(permission["reference"], "state", "Owned")
        check(result["permission_current"] and result["ownership_current"])
        current()
    if old is not None:
        check(journal.host_read() == snapshot)
        return recorded_parent_stop(journal, plan) | dict(
            historical_metadata_only=True, snapshot_sha256=digest(snapshot)
        )

    check(link_pin_port is not None)
    root = inventory["root"]
    _, key, _, _ = bootstrap.load(root["directory"], root["bootstrap_sha256"])
    with SignedDispatchJournal(
        root["directory"], root["binding"], key, contract=runtime_dispatch, create=False
    ) as raw:
        boundary = raw.state()["gpu_kernel_boundary"]
        check(boundary is not None)
        ready = boundary["ready"]

    with ExitStack() as stack:
        writer = stack.enter_context(
            closing(S1InstallJournal(**journal.read_view_args, existing_only=True))
        )
        check(writer.read_view_pin == journal.read_view_pin and writer.host_read() == snapshot)
        current()
        manager = PrivateSystemdManager(
            GPUHostRecoveryPlan(plan, actor),
            PrivateManagerPolicy(original=plan.init, **manager_policy),
        )
        stack.callback(manager.close)
        cpu_check: list[Callable[[], None] | None] = [None]

        def clock():
            # Every existing current/permission check also checks the retained
            # CPU prerequisite. Its HTTP reader uses the BASE custody clock.
            current()
            if cpu_check[0] is not None:
                cpu_check[0]()
            return custody.clock()

        control_remote = RuntimePermissionRemote(remote.transport, clock=clock)
        kwargs = dict(
            actor=actor,
            permission_remotes={
                r["binding"]["target_sha256"]: control_remote for r in inventory["members"]
            },
            clock=clock,
            link_pin_port=link_pin_port,
        )
        if ready:
            graph = stack.enter_context(restore_owned_graph(writer, plan, **kwargs))
            control = OriginalGPUParentStop(graph, manager)
            stack.callback(control.close)
        else:
            control = stack.enter_context(
                restore_installation_parent(writer, plan, manager=manager, **kwargs)
            )
            graph = control.graph
        check(graph.snapshot == snapshot)
        if cpu is not None:
            # Existing lock order: GPU borrowers -> root -> CPU. Holding the
            # SAME original CPU writer lock excludes any concurrent dispatch.
            body, key, native, _ = bootstrap.load(cpu["directory"], cpu["bootstrap_sha256"])
            check(
                all(
                    _member(native.target.member) == _member(n.handler.native.target)
                    and native.target.container_id != n.handler.native.target.container_id
                    for n in graph.nodes.values()
                )
            )
            raw = stack.enter_context(
                SignedDispatchJournal(
                    cpu["directory"], cpu["binding"], key, contract=runtime_dispatch, create=False
                )
            )
            before = raw.state()
            check(prerequisite(before)["original_app_cleanup_recorded"])

            def check_cpu():
                current()
                with opened(cpu["directory"], directory=True) as fd:
                    DirectoryPin(**cpu["directory_pin"]).matches(fd)
                    bootstrap.lock_bound(fd, raw)
                check(raw.state() == before)
                check(bootstrap.load(cpu["directory"], cpu["bootstrap_sha256"])[0] == body)
                permission = body["sandbox_permissions"]
                result = remote.inspect(permission["reference"], "state", "Owned")
                check(result["permission_current"] and result["ownership_current"])
                current()
                check(raw.state() == before)

            cpu_check[0] = check_cpu
            check_cpu()
        current()
        result = control.stop()
        clock()
        after = writer.host_read()
        check(journal.host_read() == after)
        check(after["operations"]["parent_stop"]["response"] is not None)
        return result | dict(historical_metadata_only=False, snapshot_sha256=digest(after))
