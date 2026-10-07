"""Exact parent StopUnit after all original apps; no detach/GPU return grant.

Same S1/hash chain, all original member flocks/leases, current central Owned
masks and original PID1 stream. Unknown job never recovered from unit absence.
After a known parent job, only metadata may replay; new admission is unavailable.
"""

import copy
import json
import os
from dataclasses import asdict

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_gpu_app_cleanup import all_member_leases, app_receipts
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError, check
from gpu_platform_agent.runtime_gpu_host_plan import (
    GPUHostRecoveryPlan,
    from_record,
    identity,
    validate,
)
from gpu_platform_agent.runtime_gpu_host_stop import OriginalGPUHostStop
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.systemd_deadline import BASE, DEST, IFACE, typed
from gpu_platform_agent.systemd_host_jobs import value as job_value
from gpu_platform_agent.systemd_private_manager import _job_path

PHASES = {"HostParentStopIntent", "HostParentStopJob", "HostParentStopResult"}


def proof(value, inventory):
    shape(value, "inventory_sha256 member_heads")
    check(inventory["closed"] and inventory["members"])
    check(value["inventory_sha256"] == digest(inventory))
    heads = value["member_heads"]
    check(type(heads) is dict)
    check(set(heads) == {r["binding"]["target_sha256"] for r in inventory["members"]})
    for head in heads.values():
        shape(head, "head sequence")
        sha(head["head"])
        check(type(head["sequence"]) is int and 0 <= head["sequence"] <= 10000)


def event(value, host, header):
    shape(value, "phase plan operator prerequisites response")
    check(value["phase"] in PHASES)
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    original = from_record(value["plan"])
    GPUHostRecoveryPlan(original, identity(value["operator"]))
    creator = host.get("creator_stop", {}).get("response")
    check(creator is not None and creator["result"] == "done")
    check(host.get("parent", {}).get("response") is not None)
    inventory = host.get("gpu_references", {}).get("response")
    check(inventory is not None)
    proof(value["prerequisites"], inventory)
    phase = value["phase"]
    if phase.endswith("Intent"):
        check("parent_stop" not in host and value["response"] is None)
        host["parent_stop"] = dict(
            plan=value["plan"],
            operator=value["operator"],
            prerequisites=value["prerequisites"],
            job=None,
            response=None,
        )
        return
    old = host.get("parent_stop")
    check(old is not None and old["operator"] == value["operator"] and old["response"] is None)
    check(old["prerequisites"] == value["prerequisites"])
    if phase.endswith("Job"):
        shape(value["response"], "job")
        check(old["job"] is None)
        old["job"] = _job_path(canonical({"type": "o", "data": [value["response"]["job"]]}))
    else:
        check(old["job"] is not None)
        job_value(original.parent_unit, value["response"])
        check(value["response"]["job"] == old["job"])
        old["response"] = value["response"]


def recorded_parent_stop(journal, plan):
    """Stored original job metadata only; no current authority or native replay."""
    snapshot = journal.host_read()
    state = snapshot["operations"].get("parent_stop")
    check(state is not None and state["plan"] == plan.record() and state["response"] is not None)
    return _result(plan.sha256, state["response"], invoked=False)


def _result(plan_sha256, response, *, invoked):
    return dict(
        plan_sha256=plan_sha256,
        stop_dispatched=invoked,
        parent_stop_job_terminal=True,
        parent_stop_job_done=response["result"] == "done",
        job=copy.deepcopy(response),
        root_detached=False,
        allocation_authority_verified=False,
        physical_release_verified=False,
        settlement_authorized=False,
    )


def current_control_members(g, prerequisites, *, after_io=None):
    """Original closed flocks/heads plus central Owned; NO native current grant.

    Shared by the original parent session and post-owner root cleanup. Every
    slow central read is followed by original actor/PID1/bootstrap/head checks.
    """
    from gpu_platform_agent.runtime_bootstrap import load

    check(not g.closed and g.pid == os.getpid() and g.pin == g._policy())
    check(g.nodes_pin == (g.nodes, tuple(g.nodes.items())) and g.nodes_pin[0] is g.nodes)
    check(g.root_node is g.root_node_pin and set(g.nodes) == set(g.refs))
    if prerequisites is not None:
        proof(prerequisites, g.inventory)
    snapshot = g.journal.host_read()
    for target_sha256, node in g.nodes.items():
        h = node.handler
        node._binding(h.target_sha256, h.custody_sha256)
        reader = h.authority.current_reader
        check(type(reader) is CentralRuntimePermissions)
        check(reader.original_reader is h.authority.gpu_installation_reader)
        reader.original_reader._check()
        reader.check_gpu_binding()
        check(reader.target.sha256 == target_sha256 and reader.gpu_binding is not None)
        ref = g.refs[target_sha256]
        check(str(h.authority.journal.directory) == ref["directory"])
        check(h.authority.journal.binding == ref["binding"])
        body, _, _, _ = load(ref["directory"], ref["bootstrap_sha256"])
        check(
            body["public_key"] == ref["public_key"]
            and body["directory_pin"] == ref["directory_pin"]
        )
        value = reader._inspect("state")
        check(value["permission_current"] and value["ownership_current"])
        reader.original_reader._check()
        node._binding(h.target_sha256, h.custody_sha256)
        check(load(ref["directory"], ref["bootstrap_sha256"])[0] == body)
        member = h.authority.journal.state()
        if prerequisites is not None:
            check(
                prerequisites["member_heads"][target_sha256]
                == dict(head=member["head"], sequence=member["sequence"])
            )
    if after_io is not None:
        after_io()  # Original parent's slow PID1 check BEFORE final raw pass.
    # Last member IO must not carry earlier raw/actor positives across IO.
    for target_sha256, node in g.nodes.items():
        h = node.handler
        node._binding(h.target_sha256, h.custody_sha256)
        h.authority.gpu_installation_reader._check()
        ref = g.refs[target_sha256]
        body, _, _, _ = load(ref["directory"], ref["bootstrap_sha256"])
        check(
            body["public_key"] == ref["public_key"]
            and body["directory_pin"] == ref["directory_pin"]
        )
        member = h.authority.journal.state()
        if prerequisites is not None:
            check(
                prerequisites["member_heads"][target_sha256]
                == dict(head=member["head"], sequence=member["sequence"])
            )
    check(g.journal.host_read() == snapshot)
    if g.root_control_only:
        g.no_app_dispatch()


class OriginalGPUParentStop(OriginalGPUHostStop):
    """Control-only transition while all ORIGINAL flocks and leases remain held.

    No replacement current provider: CENTRAL Owned checks are only the mask for
    this exact StopUnit control effect. They never supply GPU/native rights after
    the original parent is gone. All app heads stay unchanged through the job.
    """

    def __init__(self, graph, manager):
        from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

        check(type(graph) is OwnedGPUHostGraph)
        graph.current()
        check(manager.plan.original == graph.plan and manager.plan.controller == graph.actor)
        self.graph, self.graph_pin = graph, graph
        self.snapshot = copy.deepcopy(graph.snapshot)
        self.member_pins = tuple(
            (
                sha256,
                node,
                node.handler,
                node.handler.authority,
                node.handler.authority.journal,
                node.handler.authority.current_reader,
                node.handler.authority.gpu_installation_reader,
            )
            for sha256, node in graph.nodes.items()
        )
        self.proof = None
        self.proof_pin = None
        self.control_pin = graph, manager, digest(self.snapshot), self.member_pins
        try:
            super().__init__(graph.journal, manager)
        except Exception:
            raise GPUCurrentError() from None

    def _current(self):
        check(not self.closed and os.getpid() == self.pid)
        check(self.pin == (self.journal, self.manager, self.plan.sha256, self.pid, self.lock))
        validate(self.plan.original.record(), self.journal.header)
        self.manager._boot()
        g = self.graph
        check(g is self.graph_pin and not g.closed and g.pid == os.getpid())
        check(self.snapshot == g.snapshot)
        check(self.control_pin == (g, self.manager, digest(self.snapshot), self.member_pins))
        check(g.pin == g._policy() and g.nodes_pin == (g.nodes, tuple(g.nodes.items())))
        check(g.nodes_pin[0] is g.nodes and g.root_node is g.root_node_pin)
        check(
            self.member_pins
            == tuple(
                (
                    sha256,
                    node,
                    node.handler,
                    node.handler.authority,
                    node.handler.authority.journal,
                    node.handler.authority.current_reader,
                    node.handler.authority.gpu_installation_reader,
                )
                for sha256, node in g.nodes.items()
            )
        )
        snapshot = self.journal.host_read()
        actual, original = snapshot["operations"], self.snapshot["operations"]
        creator = actual.get("creator_stop", {}).get("response")
        check(creator is not None and creator["result"] == "done")
        state = actual.get("parent_stop")
        # Signed root-detach control may follow the Known parent result. It
        # never re-enables graph.current/native admission or mutates app heads.
        check(
            {k: v for k, v in actual.items() if k not in {"parent_stop", "root_detach"}} == original
        )
        if state is None:
            check(snapshot == self.snapshot)
        else:
            check(self.proof is not None and state["prerequisites"] == self.proof)
        check(self.proof_pin == (digest(self.proof) if self.proof is not None else None))
        current_control_members(g, self.proof, after_io=self.manager._boot)
        check(self.journal.host_read() == snapshot)

    def _owned_unit(self):
        self._current()
        kept = self.journal.host_read()["operations"]["parent"]["response"]
        args = ["/usr/bin/busctl", "--address=" + self.plan.address, "--json=short", "--timeout=5s"]
        path = typed(
            self.manager(
                [
                    *args,
                    "call",
                    DEST,
                    BASE,
                    IFACE + "Manager",
                    "GetUnit",
                    "s",
                    self.plan.parent_unit,
                ]
            ),
            "o",
        )[0]

        def get(interface, prop, signature):
            return typed(
                self.manager([*args, "get-property", DEST, path, IFACE + interface, prop]),
                signature,
            )

        check(get("Unit", "Id", "s") == kept["unit"])
        check(get("Unit", "Description", "s") == self.plan.original.description("parent"))
        check(bytes(get("Unit", "InvocationID", "ay")).hex() == kept["invocation"])
        check(
            get("Unit", "ActiveState", "s") == "active" and get("Unit", "SubState", "s") == "active"
        )
        check(get("Slice", "ControlGroup", "s") == kept["cgroup"])
        if self.group is None:
            self.group = CgroupHandle(kept["cgroup"], CgroupIdentity(**kept["cgroup_identity"]))
        check(asdict(self.group.inspect()) == kept["cgroup_identity"])
        check(bytes(get("Unit", "InvocationID", "ay")).hex() == kept["invocation"])
        self._current()

    def _append(self, phase, answer=None):
        return self.journal.host_parent_stop_event(
            self.plan.original.record(),
            json.loads(canonical(asdict(self.plan.controller))),
            self.proof,
            phase,
            answer,
        )

    def stop(self, *, timeout=5):
        try:
            check(os.getpid() == self.pid and type(timeout) in {int, float} and 0 < timeout <= 60)
            # After dispatch the graph's ordinary native path remains disabled
            # by its original snapshot mismatch. Only this existing control
            # session may await its SAME stream/job; no new graph/provider.
            with self.lock:
                if self.proof is not None:
                    # SAME original authority leases on resumption, borrowers
                    # before root. Ordinary graph.current is intentionally not
                    # usable once the control intent changes S1's head.
                    from contextlib import ExitStack

                    order = [s for s in self.graph.nodes if s != self.graph.root_sha256] + [
                        self.graph.root_sha256
                    ]
                    with ExitStack() as stack:
                        for sha256 in order:
                            h = self.graph.nodes[sha256].handler
                            stack.enter_context(h.authority.lease(h.native.target, "state"))
                        self._current()
                        return self._finish(timeout=timeout, invoked=False)
                with all_member_leases(self.graph):
                    if self.graph.installation_control_only:
                        current_control_members(self.graph, None)
                    else:
                        self.graph._permissions("state")
                    receipts = app_receipts(self.graph)
                    check(all(r["original_app_cleanup_recorded"] for r in receipts.values()))
                    self.proof = dict(
                        inventory_sha256=digest(self.graph.inventory),
                        member_heads={
                            sha256: dict(head=r["head"], sequence=r["sequence"])
                            for sha256, r in receipts.items()
                        },
                    )
                    self.proof_pin = digest(self.proof)
                    self._owned_unit()
                    self.manager._watch_gpu_host_stop(role="parent")
                    self._owned_unit()
                    check(self._append("HostParentStopIntent") == "IntentDurable")
                    self._owned_unit()  # Current central/identity after durable intent.
                    self.accepted_job = self.manager._stop_gpu_host_parent()
                    check(
                        self._append("HostParentStopJob", dict(job=self.accepted_job))
                        == "ResponseDurable"
                    )
                    return self._finish(timeout=timeout, invoked=True)
        except Exception:
            raise GPUCurrentError() from None

    def _finish(self, *, timeout, invoked):
        self._current()
        state = self.journal.host_read()["operations"].get("parent_stop")
        check(state is not None)
        if state["response"] is not None:
            return _result(self.plan.original.sha256, state["response"], invoked=False)
        check(self.accepted_job is not None)
        check(state["operator"] == json.loads(canonical(asdict(self.plan.controller))))
        if state["job"] is None:
            check(
                self._append("HostParentStopJob", dict(job=self.accepted_job))
                in {"ResponseDurable", "AlreadyRecorded"}
            )
        else:
            check(state["job"] == self.accepted_job)
        if self.observed is None:
            self.observed = self.manager._gpu_host_stop_result(self.accepted_job, timeout=timeout)
        self._current()
        check(
            self._append("HostParentStopResult", self.observed)
            in {"ResponseDurable", "AlreadyRecorded"}
        )
        return _result(self.plan.original.sha256, self.observed, invoked=invoked)
