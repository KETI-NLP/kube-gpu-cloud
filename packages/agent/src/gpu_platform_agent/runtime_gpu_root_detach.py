"""Original pinned root control AFTER Known parent stop, never GPU return.

Existing whole-member Owned leases, central masks and original S1 CAS own the
transition. No new store/key/creator, pin discovery, physical release or ledger.
Unknown syscall/result loss is never resolved by absence or another detach.
"""

import copy
import json
import os
from contextlib import ExitStack
from dataclasses import asdict
from threading import RLock

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape
from gpu_platform_evidence.runtime_gpu_boundary import PIN_PROFILE

from gpu_platform_agent.cgroup_device_link import LinkPin, OriginalCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import LinkFilePin, OriginalLinkPinPort
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError, check
from gpu_platform_agent.runtime_gpu_host_plan import (
    GPUHostRecoveryPlan,
    from_record,
    identity,
    validate,
)
from gpu_platform_agent.runtime_gpu_kernel_custody import group_record
from gpu_platform_agent.runtime_gpu_parent_stop import OriginalGPUParentStop
from gpu_platform_agent.runtime_gpu_parent_stop import proof as member_proof

PHASES = {"HostRootDetachIntent", "HostRootDetachResult"}


def event(value, host, header):
    shape(value, "phase plan operator prerequisites response")
    check(value["phase"] in PHASES)
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    GPUHostRecoveryPlan(from_record(value["plan"]), identity(value["operator"]))
    parent = host.get("parent_stop")
    check(parent is not None and parent["response"] is not None)
    check(parent["response"]["result"] == "done")
    prerequisites = value["prerequisites"]
    shape(prerequisites, "parent_stop_sha256 member_proof boundary_sha256 link file_pin")
    check(prerequisites["parent_stop_sha256"] == digest(parent))
    check(prerequisites["member_proof"] == parent["prerequisites"])
    member_proof(prerequisites["member_proof"], host["gpu_references"]["response"])
    sha(prerequisites["boundary_sha256"])
    shape(prerequisites["link"], "link_id program_id cgroup_id attach_type")
    link = LinkPin(**prerequisites["link"])
    check(link.cgroup_id == 1)
    shape(prerequisites["file_pin"], "device inode owner mode links size mtime_ns ctime_ns")
    check(LinkFilePin(**prerequisites["file_pin"]).owner == 0)
    old = host.get("root_detach")
    if value["phase"].endswith("Intent"):
        check(old is None and value["response"] is None)
        host["root_detach"] = dict(
            plan=value["plan"],
            operator=value["operator"],
            prerequisites=prerequisites,
            response=None,
        )
        return
    check(old is not None and old["response"] is None)
    check(old["operator"] == value["operator"] and old["prerequisites"] == prerequisites)
    shape(
        value["response"],
        "native_invoked original_link_detach_syscall_observed physical_release_verified "
        "settlement_authorized",
    )
    check(
        value["response"]
        == dict(
            native_invoked=True,
            original_link_detach_syscall_observed=True,
            physical_release_verified=False,
            settlement_authorized=False,
        )
    )
    # Strict JSON booleans; Python's 1 == True must not admit integer receipts.
    check(all(type(v) is bool for v in value["response"].values()))
    old["response"] = value["response"]


def _result(plan_sha256, state, *, invoked):
    return dict(
        plan_sha256=plan_sha256,
        native_invoked=invoked,
        original_root_detach_recorded=True,
        original_link=copy.deepcopy(state["prerequisites"]["link"]),
        allocation_authority_verified=False,
        physical_release_verified=False,
        settlement_authorized=False,
    )


def recorded_root_detach(journal, plan):
    """Immutable Known result metadata only; no kernel/current/provider claim."""
    state = journal.host_read()["operations"].get("root_detach")
    check(state is not None and state["plan"] == plan.record() and state["response"] is not None)
    return _result(plan.sha256, state, invoked=False)


class OriginalGPURootDetach:
    """Same original control session; parent may be gone, current masks may not.

    Built from the original parent-stop session, not a reconstructed allocation
    provider. Whole-owner Known metadata replay is separate. Recovering an
    unstarted detach after whole-owner loss still needs a control-only graph.
    """

    def __init__(self, parent_control):
        try:
            from gpu_platform_agent.runtime_gpu_root_recovery import OriginalGPURecoveredRootControl

            check(type(parent_control) in {OriginalGPUParentStop, OriginalGPURecoveredRootControl})
            parent_control._current()
            g = parent_control.graph
            reader = g.root_node.handler.authority.gpu_installation_reader
            check(type(reader.original_link) is OriginalCgroupDeviceLink)
            check(type(reader.link_pin_port) is OriginalLinkPinPort)
            self.parent, self.graph, self.reader = parent_control, g, reader
            self.journal, self.plan = g.journal, g.plan
            self.original, self.port = reader.original_link, reader.link_pin_port
            self.pid, self.lock = os.getpid(), RLock()
            entry = g.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]
            check(entry["attempt"]["profile"] == PIN_PROFILE)
            check(entry["ready"] or g.root_control_only)
            check(asdict(self.original.link) == entry["link"]["link"])
            check(asdict(self.original.program) == entry["link"]["program"])
            check(entry["program"] is None or entry["program"] == entry["link"]["program"])
            check(asdict(reader.link_file_pin) == entry["pin"]["file_pin"])
            parent = self.journal.host_read()["operations"]["parent_stop"]
            check(parent["response"] is not None and parent["response"]["result"] == "done")
            self.entry = copy.deepcopy(entry)
            self.proof = dict(
                parent_stop_sha256=digest(parent),
                member_proof=copy.deepcopy(parent_control.proof),
                boundary_sha256=digest(entry),
                link=asdict(self.original.link),
                file_pin=asdict(reader.link_file_pin),
            )
            self.pin = self._policy()
            self._current()
        except Exception:
            raise GPUCurrentError() from None

    def _policy(self):
        return (
            self.parent,
            self.graph,
            self.reader,
            self.journal,
            self.plan,
            self.original,
            self.port,
            self.pid,
            self.lock,
            digest(self.entry),
            digest(self.proof),
        )

    def _current(self):
        check(os.getpid() == self.pid and self.pin == self._policy())
        check(self.reader.original_link is self.original and self.reader.link_pin_port is self.port)
        # This verifies all original member raw heads and CENTRAL Owned masks
        # before/after slow IO, actor/PID1/boot and S1; NOT fresh parent admission.
        self.parent._current()
        state = self.journal.host_read()["operations"]
        check(digest(state["parent_stop"]) == self.proof["parent_stop_sha256"])
        old = state.get("root_detach")
        if old is not None:
            check(old["prerequisites"] == self.proof)
        root = self.graph.root_node.handler
        check(root.authority.journal.state()["gpu_kernel_boundary"] == self.entry)
        check(asdict(self.reader.link_file_pin) == self.proof["file_pin"])
        check(asdict(self.original.link) == self.proof["link"])
        check(asdict(self.original.program) == self.entry["link"]["program"])
        check(self.reader.root.group == "/" and self.original.group_fd == self.reader.root.fd)
        check(group_record(self.reader.root.original) == self.entry["attempt"]["root"])
        check(self.reader.root.inspect() == self.reader.root.original)
        check(
            os.stat("/proc/thread-self/ns/cgroup").st_ino
            == self.entry["attempt"]["namespace_inode"]
        )
        self.port.current(self.reader.link_file_pin)
        self.reader._check()  # Original actor/PID1 after filesystem IO.
        check(root.authority.journal.state()["gpu_kernel_boundary"] == self.entry)
        check(self.reader.root.inspect() == self.reader.root.original)
        check(
            os.stat("/proc/thread-self/ns/cgroup").st_ino
            == self.entry["attempt"]["namespace_inode"]
        )
        check(self.pin == self._policy())

    def _append(self, phase, answer=None):
        return self.journal.host_root_detach_event(
            self.plan.record(),
            json.loads(canonical(asdict(self.graph.actor))),
            self.proof,
            phase,
            answer,
        )

    def detach(self):
        try:
            # Root control lock is private; original authority lock order stays
            # borrower -> root -> original-link -> pin. Never graph.current()
            # after parent stop, never re-open or inspect the missing parent.
            with self.lock, ExitStack() as stack:
                order = [s for s in self.graph.nodes if s != self.graph.root_sha256] + [
                    self.graph.root_sha256
                ]
                for sha256 in order:
                    h = self.graph.nodes[sha256].handler
                    stack.enter_context(h.authority.lease(h.native.target, "state"))
                self._current()
                state = self.journal.host_read()["operations"].get("root_detach")
                if state is not None:
                    check(
                        state["response"] is not None
                    )  # Unknown: NO syscall/retry/readback promotion.
                    return _result(self.plan.sha256, state, invoked=False)
                self.original.current()
                check(self._append("HostRootDetachIntent") == "IntentDurable")
                self._current()
                answer = self.original.detach(before_effect=self._current)
                check(answer["native_invoked"] is True)
                self._current()
                check(self._append("HostRootDetachResult", answer) == "ResponseDurable")
                state = self.journal.host_read()["operations"]["root_detach"]
                self._current()
                return _result(self.plan.sha256, state, invoked=True)
        except Exception:
            raise GPUCurrentError() from None
