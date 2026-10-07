"""Owned restoration of the exact retained original GPU member/root graph.

Existing member journals/locks, central masks and native/device/unit installers
own every effect. No new store/key, discovery, creator, allocation, detach,
parent stop, Unknown retry, physical-return receipt or accounting here.
"""

import copy
import os
from contextlib import ExitStack, contextmanager
from types import MappingProxyType
from typing import Any

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import public_key

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError, GPUNativeInstallation, check
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, identity
from gpu_platform_agent.runtime_gpu_host_references import verify_inventory
from gpu_platform_agent.runtime_gpu_owned import OWNED_OPERATIONS
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current


class OwnedGPUHostGraph:
    """Trusted in-process session, never a tenant/RPC-selected current provider."""

    def __init__(
        self,
        journal,
        plan,
        actor,
        *,
        link_pin_port=None,
        _root_control_only=False,
        _installation_control_only=False,
    ):
        check(type(journal) is S1InstallJournal and type(plan) is GPUHostPlan)
        from gpu_platform_agent.runtime_cri_peer import ShimIdentity

        check(type(actor) is ShimIdentity and actor.pid == os.getpid())
        from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort

        check(link_pin_port is None or type(link_pin_port) is OriginalLinkPinPort)
        check(type(_root_control_only) is bool)
        check(type(_installation_control_only) is bool)
        check(not (_root_control_only and _installation_control_only))
        self.installation_control_only = _installation_control_only
        self.root_control_only = _root_control_only or _installation_control_only
        self.link_pin_port = link_pin_port
        self.journal, self.plan, self.actor, self.pid = journal, plan, actor, os.getpid()
        self.closed, self.root_node, self.root_node_pin = False, None, None
        self.snapshot = journal.host_read()
        if self.root_control_only:
            # A closed trusted cleanup graph, never a request-selected current
            # provider. Unknown or already-detached history is metadata-only.
            parent = self.snapshot["operations"].get("parent_stop")
            check(link_pin_port is not None)
            if self.installation_control_only:
                check(parent is None)
                creator = self.snapshot["operations"].get("creator_stop", {}).get("response")
                check(creator is not None and creator["result"] == "done")
            else:
                check(parent is not None)
                check(parent["response"] is not None and parent["response"]["result"] == "done")
            check("root_detach" not in self.snapshot["operations"])
        self.inventory = verify_inventory(journal, plan)
        check(self.inventory["closed"] and self.inventory["members"])
        check(journal.host_read() == self.snapshot)
        self.refs = MappingProxyType(
            {r["binding"]["target_sha256"]: copy.deepcopy(r) for r in self.inventory["members"]}
        )
        check(len(self.refs) == len(self.inventory["members"]))
        self.root_sha256 = self.inventory["root"]["binding"]["target_sha256"]
        self.nodes: MappingProxyType[str, Any] = MappingProxyType({})
        self.nodes_pin = None
        self.pin = self._policy()

    def _policy(self):
        return (
            self.journal,
            self.plan,
            self.actor,
            self.pid,
            digest(self.snapshot),
            digest(self.inventory),
            digest(dict(self.refs)),
            self.root_sha256,
            self.link_pin_port,
            self.root_control_only,
            self.installation_control_only,
        )

    def current(self):
        try:
            check(not self.closed and os.getpid() == self.pid and self.pin == self._policy())
            self._snapshot_current()
            check(verify_inventory(self.journal, self.plan) == self.inventory)
            self._snapshot_current()
            check(self.root_node is self.root_node_pin)
            if self.nodes_pin is not None:
                check(self.nodes_pin[0] is self.nodes)
                check(self.nodes_pin == (self.nodes, tuple(self.nodes.items())))
        except Exception:
            raise GPUCurrentError() from None

    def _snapshot_current(self):
        actual = self.journal.host_read()
        if not self.root_control_only:
            check(actual == self.snapshot)
        else:
            # Existing journal replay validates the only permitted subsequent
            # transition. Nothing else (including parent proof) may change.
            excluded = (
                {"root_detach", "parent_stop"}
                if self.installation_control_only
                else {"root_detach"}
            )
            check(
                {k: v for k, v in actual["operations"].items() if k not in excluded}
                == self.snapshot["operations"]
            )

    def member(self, directory, receipt, body):
        self.current()
        ref = self.refs.get(body["target_sha256"])
        check(
            ref is not None and ref["directory"] == directory and ref["bootstrap_sha256"] == receipt
        )
        assert ref is not None
        check(
            body["directory_pin"] == ref["directory_pin"]
            and body["public_key"] == ref["public_key"]
        )
        check(body["plan_sha256"] == ref["plan_sha256"])
        check("gpu_native_installation" in body and "gpu_permissions" in body)
        installation = GPUNativeInstallation.from_record(
            body["gpu_native_installation"]["installation"]
        )
        creator = self.snapshot["operations"]["creator"]["response"]["controller"]
        check(installation.controller == identity(creator))
        check(installation.manager.original == self.plan.init)
        check(installation.target.scope == self.plan.scope)
        return ref

    def validate_boundary(self, entry):
        self.current()
        check(entry is not None)
        if self.root_control_only:
            from gpu_platform_evidence.runtime_gpu_boundary import PIN_PROFILE

            check(entry["attempt"]["profile"] == PIN_PROFILE and "pin" in entry and "link" in entry)
            check(entry["program"] is None or entry["program"] == entry["link"]["program"])
        else:
            check(entry["program"] is not None)
        attempt = entry["attempt"]
        check(attempt["target_sha256"] == self.root_sha256)
        creator = identity(self.snapshot["operations"]["creator"]["response"]["controller"])
        check(attempt["creator_sha256"] == creator.sha256)
        check(attempt["host_init_sha256"] == self.plan.init.sha256)
        daemon = identity(self.snapshot["operations"]["daemon"]["response"]["daemon"])
        check(attempt["daemon_sha256"] == daemon.sha256)
        check(attempt["parent_group"] == self.plan.group("parent"))
        parent = self.snapshot["operations"]["parent"]["response"]["cgroup_identity"]
        check(attempt["parent"] == {k: parent[k] for k in ("device", "inode", "owner", "mode")})

    def no_app_dispatch(self):
        """Known pin is not Program/Ready or permission to replay app effects."""
        self.current()
        check(self.root_node is not None)
        assert self.root_node is not None
        entry = self.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]
        self.validate_boundary(entry)
        reader = self.root_node.handler.authority.gpu_installation_reader
        check(digest(entry) == reader.boundary_pin == reader.boundary_sha256)
        if self.installation_control_only or (self.root_control_only and not entry["ready"]):
            for target_sha256, node in self.nodes.items():
                h = node.handler
                node._binding(h.target_sha256, h.custody_sha256)
                state = h.authority.journal.state()
                check(not state["operations"])
                check(
                    state.get("gpu_kernel_boundary")
                    == (entry if target_sha256 == self.root_sha256 else None)
                )
        self.current()

    def boundary(self):
        """Borrower -> original root lease order; never hold all member mutexes.

        Original root journal flock stays held for the session. Root readback
        does not grant another member or require a fresh root allocation/source.
        Each member's central Owned mask is still composed by its own bootstrap.
        """
        self.current()
        check(self.root_node is not None)
        assert self.root_node is not None
        h = self.root_node.handler
        with h.authority.lease(h.native.target, "state"):
            self.root_node._binding(h.target_sha256, h.custody_sha256)
            ref = self.inventory["root"]
            j = h.authority.journal
            check(str(j.directory) == ref["directory"] and j.binding == ref["binding"])
            check(public_key(j.key) == ref["public_key"])
            with opened(str(j.directory), directory=True) as fd:
                DirectoryPin(**ref["directory_pin"]).matches(fd)
            reader = h.authority.gpu_installation_reader
            check(reader.host_graph is self and reader.graph_pin is self)
            reader._root_current()
            entry = j.state().get("gpu_kernel_boundary")
            self.validate_boundary(entry)
            self.current()
            return copy.deepcopy(entry)

    def _permissions(self, operation):
        check(not self.root_control_only)
        self.current()
        check(self.nodes and set(self.nodes) == set(self.refs))
        for node in self.nodes.values():
            h = node.handler
            with h.authority.lease(h.native.target, operation) as lease:
                value = lease.current()
                validate_current(value, h.native.target, launch=False, now=aware(h.clock()))
        self.current()

    def dispatch_all(self, operation):
        """One existing Owned stage for ALL retained members, not completion.

        Never interpret success/empty PID/404 as full return. Missing authority
        stops before the next member. Earlier receipts/Unknown remain in their
        original journals; actor restart only replays existing lookup semantics.
        No graph/global mutex across per-member locks (borrower -> root order).
        """
        check(operation in OWNED_OPERATIONS)
        self._permissions(operation)
        results = []
        for sha256, node in self.nodes.items():
            self._permissions(operation)
            result = node.dispatch(
                dict(operation=operation, target_sha256=sha256, custody_sha256=node.custody_sha256)
            )
            results.append(result)
            self._permissions(operation)
        return dict(
            operation=operation,
            member_results=results,
            original_members=len(results),
            physical_release_verified=False,
            settlement_authorized=False,
            parent_stopped=False,
            root_detached=False,
        )


@contextmanager
def restore_owned_graph(journal, plan, *, actor, permission_remotes, clock, link_pin_port=None):
    with _restore_graph(
        journal,
        plan,
        actor=actor,
        permission_remotes=permission_remotes,
        clock=clock,
        link_pin_port=link_pin_port,
    ) as graph:
        yield graph


@contextmanager
def _restore_graph(
    journal,
    plan,
    *,
    actor,
    permission_remotes,
    clock,
    link_pin_port=None,
    _root_control_only=False,
    _installation_control_only=False,
):
    """All exact original flocks or fail; no partially acquired graph is yielded."""
    from gpu_platform_agent.runtime_gpu_node import restore_owned

    graph = None
    try:
        graph = OwnedGPUHostGraph(
            journal,
            plan,
            actor,
            link_pin_port=link_pin_port,
            _root_control_only=_root_control_only,
            _installation_control_only=_installation_control_only,
        )
        check(type(permission_remotes) is dict and set(permission_remotes) == set(graph.refs))
        remotes = dict(permission_remotes)
        with ExitStack() as stack:
            nodes = {}
            # First retained member is ORIGINAL root; no name/tag lookup.
            for sha256, ref in graph.refs.items():
                node = stack.enter_context(
                    restore_owned(
                        ref["directory"],
                        ref["bootstrap_sha256"],
                        actor=actor,
                        permission_remote=remotes[sha256],
                        clock=clock,
                        host_graph=graph,
                    )
                )
                nodes[sha256] = node
                if sha256 == graph.root_sha256:
                    check(graph.root_node is graph.root_node_pin is None)
                    graph.root_node = graph.root_node_pin = node
                graph.current()
            graph.nodes = MappingProxyType(nodes)
            graph.nodes_pin = graph.nodes, tuple(graph.nodes.items())
            if not graph.root_control_only:
                graph._permissions("state")
            else:
                graph.no_app_dispatch()
            yield graph
    except Exception:
        raise GPUCurrentError() from None
    finally:
        if graph is not None:
            graph.closed = True  # Own contexts closed; borrowed S1/raw/history retained.
