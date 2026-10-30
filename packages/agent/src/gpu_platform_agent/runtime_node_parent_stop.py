"""Empty stopped bootstrap parent cleanup, never GPU return/fence.

Existing S1 CAS/hash chain and exact recorded PID1 stream/job custody. Either
original daemon Exited0 or a recorded creator StopUnit JobRemoved(done), never
creator absence, permits the independent effect-time EMPTY parent check. No
adopted owner, live GPU graph, inferred daemon exit or arbitrary unit.
"""

import json
import os
from dataclasses import asdict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape

from gpu_platform_agent.runtime_gpu_host_plan import (
    GPUHostRecoveryPlan,
    check,
    from_record,
    identity,
    validate,
)
from gpu_platform_agent.runtime_gpu_host_stop import OriginalGPUHostStop
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.systemd_deadline import BASE, DEST, IFACE, typed
from gpu_platform_agent.systemd_host_jobs import value as job_value
from gpu_platform_agent.systemd_private_manager import _job_path

PHASES = {"NodeParentStopIntent", "NodeParentStopJob", "NodeParentStopResult"}
KEY = "node_parent_stop"


def prerequisites(host, header):
    check("host_bootstrap" in header)
    # The daemon launch envelope is not evidence that a member ran. All
    # concrete profiles can stop before any sandbox/GPU execution. Keep the
    # exact host operation set, original Known request and effect-time empty
    # parent checks; never use this path for a member/creator/root drain.
    check(
        header["host_bootstrap"]["daemon"]["execution_profile"]
        in {"metadata-only-v1", "rootful-cni-v1", "rootful-native-images-v1"}
    )
    base = {"parent", "creator", "daemon"}
    check(set(host) - {KEY} in (base, base | {"creator_stop"}))
    check(all(host[k]["response"] is not None for k in ("parent", "creator", "daemon")))
    daemon = host["daemon"]
    check(daemon["request"] == header["host_bootstrap"]["daemon"])
    if "creator_stop" not in host:
        check(daemon["stop_requested"] and daemon["exited"] and daemon["exit_code"] == 0)
        return
    # Whole installer loss cannot write its original Popen exit receipt. The
    # existing recovery event is a distinct fact, NOT a fabricated daemon exit.
    # Reject uncertain daemon stop attempts and any member/root history above.
    check(
        daemon["stop_requested"] is False
        and daemon["exited"] is False
        and daemon["exit_code"] is None
        and daemon["stop_origin"] is None
    )
    stopped = host["creator_stop"]
    shape(stopped, "plan operator job response")
    check(stopped["plan"] == host["creator"]["plan"])
    original = from_record(stopped["plan"])
    GPUHostRecoveryPlan(original, identity(stopped["operator"]))
    result = stopped["response"]
    check(type(result) is dict)
    job_value(original.creator_unit, result)
    check(result["job"] == stopped["job"] and result["result"] == "done")


def event(value, host, header):
    shape(value, "phase plan operator response")
    check(value["phase"] in PHASES)
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    prerequisites(host, header)
    original = from_record(value["plan"])
    GPUHostRecoveryPlan(original, identity(value["operator"]))
    phase = value["phase"]
    if phase.endswith("Intent"):
        check(KEY not in host and value["response"] is None)
        host[KEY] = dict(plan=value["plan"], operator=value["operator"], job=None, response=None)
        return
    old = host.get(KEY)
    check(old is not None and old["operator"] == value["operator"] and old["response"] is None)
    if phase.endswith("Job"):
        shape(value["response"], "job")
        check(old["job"] is None)
        old["job"] = _job_path(canonical({"type": "o", "data": [value["response"]["job"]]}))
    else:
        check(old["job"] is not None)
        job_value(original.parent_unit, value["response"])
        check(value["response"]["job"] == old["job"])
        old["response"] = value["response"]


class OriginalNodeParentStop(OriginalGPUHostStop):
    group: CgroupHandle | None
    state_key = KEY
    stop_role = "parent"
    phase_prefix = "NodeParentStop"

    def _current(self):
        check(type(self) is OriginalNodeParentStop)
        check(
            (self.state_key, self.stop_role, self.phase_prefix) == (KEY, "parent", "NodeParentStop")
        )
        super()._current()
        prerequisites(self.journal.host_status()["operations"], self.journal.header)

    def _owned_unit(self):
        self._current()
        kept = self.journal.host_status()["operations"]["parent"]["response"]
        args = ["/usr/bin/busctl", "--address=" + self.plan.address, "--json=short", "--timeout=5s"]
        path = typed(
            self.manager(
                [*args, "call", DEST, BASE, IFACE + "Manager", "GetUnit", "s", kept["unit"]]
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
        invocation = get("Unit", "InvocationID", "ay")
        check(bytes(invocation).hex() == kept["invocation"])
        check(get("Unit", "ActiveState", "s") == get("Unit", "SubState", "s") == "active")
        check(get("Slice", "ControlGroup", "s") == kept["cgroup"])
        if self.group is None:
            self.group = CgroupHandle(kept["cgroup"], CgroupIdentity(**kept["cgroup_identity"]))
        check(asdict(self.group.inspect()) == kept["cgroup_identity"])
        self._empty()
        check(get("Unit", "InvocationID", "ay") == invocation)
        self._current()
        self._empty()  # Last slow PID1 IO cannot carry a cached empty positive.

    def _empty(self):
        check(self.group is not None)
        assert self.group is not None
        self.group.inspect()
        fd = os.open(
            "cgroup.events", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=self.group.fd
        )
        try:
            raw = os.read(fd, 4097)
            check(len(raw) <= 4096 and raw.endswith(b"\n"))
        finally:
            os.close(fd)
        rows = [row.split() for row in raw.splitlines()]
        check(all(len(row) == 2 for row in rows))
        check(len({row[0] for row in rows}) == len(rows))
        check([row[1] for row in rows if row[0] == b"populated"] == [b"0"])
        self.group.inspect()

    def _dispatch(self):
        return self.manager._stop_gpu_host_parent()

    def _append(self, phase, answer=None):
        return self.journal.host_node_parent_stop_event(
            self.plan.original.record(),
            json.loads(canonical(asdict(self.plan.controller))),
            phase,
            answer,
        )

    def _result(self, result, *, invoked):
        return dict(
            plan_sha256=self.plan.original.sha256,
            stop_dispatched=invoked,
            node_parent_stop_job_terminal=True,
            node_parent_stop_job_done=result["result"] == "done",
            job=dict(result),
            GPU_parent_cleanup=False,
            root_detached=False,
            allocation_authority_verified=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )
