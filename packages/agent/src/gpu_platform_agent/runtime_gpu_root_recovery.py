"""Post-owner original root cleanup ONLY; no parent reconstruction or launch.

Existing bootstrap/journal/flocks/central Owned and S1 Intent/Result own this
path. A Known parent result does not prove GPU return. Unknown root effects
never obtain another controller attempt. Known results use historical metadata.
"""

import copy
import os
from contextlib import ExitStack, contextmanager
from dataclasses import asdict

from gpu_platform_evidence import digest

from gpu_platform_agent.cgroup_device_link import LinkPin
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError, check
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostRecoveryPlan
from gpu_platform_agent.runtime_gpu_owned_graph import _restore_graph
from gpu_platform_agent.runtime_gpu_parent_stop import current_control_members


class OriginalGPURecoveredRootControl:
    """Trusted closed original cleanup graph, NOT an allocation provider."""

    def __init__(self, graph):
        graph.current()
        check(graph.root_control_only and graph.root_node is not None)
        GPUHostRecoveryPlan(graph.plan, graph.actor)
        self.graph = graph
        self.parent = copy.deepcopy(graph.snapshot["operations"]["parent_stop"])
        self.proof = copy.deepcopy(self.parent["prerequisites"])
        self.pid = os.getpid()
        self.pin = self._policy()
        self._current()

    def _policy(self):
        return self.graph, self.pid, digest(self.parent), digest(self.proof)

    def _current(self):
        check(self.pid == os.getpid() and self.pin == self._policy())
        g = self.graph
        g.current()
        check(g.root_control_only and g.snapshot["operations"]["parent_stop"] == self.parent)
        check(g.journal.host_read()["operations"]["parent_stop"] == self.parent)
        current_control_members(g, self.proof)
        # Metadata identity only: after Intent/detach, attached readback is NOT
        # currentness or a way to promote Unknown. The original native port
        # checks attachment only before its exact effect.
        reader = g.root_node.handler.authority.gpu_installation_reader
        reader._check()
        reader.check_binding()
        check(reader.root_control_only and reader.parent is None)
        check(reader.root_policy == reader._root_policy())
        entry = reader.authority.journal.state()["gpu_kernel_boundary"]
        g.validate_boundary(entry)
        check(digest(entry) == reader.boundary_pin == reader.boundary_sha256)
        check(reader.root.group == "/" and reader.root.inspect() == reader.root.original)
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == reader.namespace)
        g.current()
        check(self.pin == self._policy())

    def reopen_original(self):
        g = self.graph
        reader = g.root_node.handler.authority.gpu_installation_reader
        check(reader.original_link is None and not reader.borrowed_root)
        entry = g.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]

        def before_reopen():
            self._current()
            check("root_detach" not in g.journal.host_read()["operations"])

        with ExitStack() as stack:
            order = [s for s in g.nodes if s != g.root_sha256] + [g.root_sha256]
            for sha256 in order:
                h = g.nodes[sha256].handler
                stack.enter_context(h.authority.lease(h.native.target, "state"))
            before_reopen()  # ALL signed members and central Owned before OBJ_GET.
            candidate = reader.link_pin_port.restore(
                reader.link_file_pin,
                reader.program,
                LinkPin(**entry["link"]["link"]),
                reader.root.fd,
                before_read=before_reopen,
            )
            try:
                before_reopen()
                check(asdict(candidate.program) == entry["link"]["program"])
                reader.original_link = candidate
                reader.root_policy = reader._root_policy()
                self._current()
            except BaseException:
                reader.original_link = None
                reader.root_policy = reader._root_policy()
                candidate.close()  # Our candidate only, original pin/history retained.
                raise


@contextmanager
def restore_root_detach(journal, plan, *, actor, permission_remotes, clock, link_pin_port):
    """Reacquire all original custody; yield ONLY existing exact detach control.

    No new key/store/native launch. Requires Known pin/link and Known parent
    stop. Missing Program/Ready is cleanup-only with no original app dispatch.
    """
    from gpu_platform_agent.runtime_gpu_root_detach import OriginalGPURootDetach

    try:
        with _restore_graph(
            journal,
            plan,
            actor=actor,
            permission_remotes=permission_remotes,
            clock=clock,
            link_pin_port=link_pin_port,
            _root_control_only=True,
        ) as graph:
            control = OriginalGPURecoveredRootControl(graph)
            control.reopen_original()
            yield OriginalGPURootDetach(control)
    except Exception:
        raise GPUCurrentError() from None
