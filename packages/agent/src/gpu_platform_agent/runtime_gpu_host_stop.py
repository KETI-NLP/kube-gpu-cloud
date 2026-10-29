"""Recorded creator scope owned stop; never parent/GPU/fence/return/settlement."""

import json
import os
import threading
from dataclasses import asdict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape

from gpu_platform_agent.runtime_gpu_host_plan import GPUHostRecoveryPlan, check, identity, validate
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.systemd_deadline import BASE, DEST, IFACE, typed
from gpu_platform_agent.systemd_host_jobs import value as job_value
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager, _job_path

PHASES = {"HostCreatorStopIntent", "HostCreatorStopJob", "HostCreatorStopResult"}


def event(value, host, header):
    shape(value, "phase plan operator response")
    validate(value["plan"], header)
    check(host.get("creator", {}).get("response") is not None)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    from gpu_platform_agent.runtime_gpu_host_plan import from_record

    p = value["plan"]
    original = from_record(p)
    GPUHostRecoveryPlan(original, identity(value["operator"]))
    phase = value["phase"]
    if phase == "HostCreatorStopIntent":
        check("creator_stop" not in host and value["response"] is None)
        host["creator_stop"] = dict(plan=p, operator=value["operator"], job=None, response=None)
        return
    old = host.get("creator_stop")
    check(old is not None and old["operator"] == value["operator"] and old["response"] is None)
    if phase == "HostCreatorStopJob":
        shape(value["response"], "job")
        check(old["job"] is None)
        old["job"] = _job_path(canonical({"type": "o", "data": [value["response"]["job"]]}))
    else:
        check(phase == "HostCreatorStopResult" and old["job"] is not None)
        job_value(original.creator_unit, value["response"])
        check(value["response"]["job"] == old["job"])
        old["response"] = value["response"]


class OriginalGPUHostStop:
    state_key = "creator_stop"
    stop_role = "creator"
    phase_prefix = "HostCreatorStop"

    def __init__(self, journal, manager):
        from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

        check(type(journal) is S1InstallJournal and not journal.read_only)
        check(type(manager) is PrivateSystemdManager and type(manager.plan) is GPUHostRecoveryPlan)
        self.journal, self.manager, self.plan = journal, manager, manager.plan
        self.pid, self.lock, self.closed = os.getpid(), threading.RLock(), False
        self.group = None
        self.observed = self.accepted_job = None
        self.pin = journal, manager, self.plan.sha256, self.pid, self.lock
        self._current()

    def _current(self):
        check(not self.closed and os.getpid() == self.pid)
        check(self.pin == (self.journal, self.manager, self.plan.sha256, self.pid, self.lock))
        validate(self.plan.original.record(), self.journal.header)
        self.manager._boot()
        host = self.journal.host_status()["operations"]
        check(host.get("creator", {}).get("response") is not None)
        check(all(s["plan"] == self.plan.original.record() for s in host.values()))

    def _owned_unit(self):
        self._current()
        kept = self.journal.host_status()["operations"]["creator"]["response"]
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
                    self.plan.creator_unit,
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
        check(get("Unit", "Description", "s") == self.plan.original.description("creator"))
        check(bytes(get("Unit", "InvocationID", "ay")).hex() == kept["invocation"])
        check(
            get("Unit", "ActiveState", "s") == "active"
            and get("Unit", "SubState", "s") == "running"
        )
        check(get("Scope", "ControlGroup", "s") == kept["cgroup"])
        for prop, signature, expected in (
            ("KillMode", "s", "control-group"),
            ("KillSignal", "i", 15),
            ("SendSIGKILL", "b", False),
            ("TimeoutStopUSec", "t", 5_000_000),
        ):
            check(get("Scope", prop, signature) == expected)
        if self.group is None:
            self.group = CgroupHandle(kept["cgroup"], CgroupIdentity(**kept["cgroup_identity"]))
        check(asdict(self.group.inspect()) == kept["cgroup_identity"])
        check(bytes(get("Unit", "InvocationID", "ay")).hex() == kept["invocation"])
        self._current()

    def stop(self, *, timeout=5):
        check(os.getpid() == self.pid and type(timeout) in {int, float} and 0 < timeout <= 60)
        with self.lock:
            self._current()
            state = self.journal.host_status()["operations"].get(self.state_key)
            if state is not None:
                if state["response"] is not None:
                    return self._result(state["response"], invoked=False)
                # A new observer cannot recover a lost JobRemoved from absence.
                check(self.accepted_job is not None and state["job"] in {None, self.accepted_job})
                return self._finish(timeout=timeout, invoked=False)
            self._owned_unit()
            self.manager._watch_gpu_host_stop(role=self.stop_role)
            self._owned_unit()
            check(self._append(self.phase_prefix + "Intent") == "IntentDurable")
            self._owned_unit()  # Permission/identity again after durable intent.
            self.accepted_job = self._dispatch()
            check(
                self._append(self.phase_prefix + "Job", {"job": self.accepted_job})
                == "ResponseDurable"
            )
            return self._finish(timeout=timeout, invoked=True)

    def _dispatch(self):
        return self.manager._stop_gpu_host_creator()

    def _append(self, phase, answer=None):
        return self.journal.host_creator_stop_event(
            self.plan.original.record(),
            json.loads(canonical(asdict(self.plan.controller))),
            phase,
            answer,
        )

    def _finish(self, *, timeout, invoked):
        state = self.journal.host_status()["operations"][self.state_key]
        check(state["operator"] == json.loads(canonical(asdict(self.plan.controller))))
        if state["job"] is None:
            check(self.accepted_job is not None)
            check(
                self._append(self.phase_prefix + "Job", {"job": self.accepted_job})
                in {"ResponseDurable", "AlreadyRecorded"}
            )
            state = self.journal.host_status()["operations"][self.state_key]
        check(
            state["job"] == self.accepted_job
            and state["operator"] == json.loads(canonical(asdict(self.plan.controller)))
        )
        if self.observed is None:
            self.observed = self.manager._gpu_host_stop_result(self.accepted_job, timeout=timeout)
        self._current()
        check(
            self._append(self.phase_prefix + "Result", self.observed)
            in {"ResponseDurable", "AlreadyRecorded"}
        )
        return self._result(self.observed, invoked=invoked)

    def _result(self, result, *, invoked):
        return dict(
            plan_sha256=self.plan.original.sha256,
            stop_dispatched=invoked,
            creator_stop_job_terminal=True,
            creator_stop_job_done=result["result"] == "done",
            job=dict(result),
            parent_stopped=False,
            allocation_authority_verified=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )

    def close(self):
        check(os.getpid() == self.pid)
        with self.lock:
            self.closed = True
            if self.group is not None:
                self.group.close()
            # Borrowed manager/journal/raw/GPU/root/parent are retained.


def main(argv=None):
    import sys

    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.nri_s1_pilot_admission import _private_json
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity
    from gpu_platform_agent.runtime_gpu_host_plan import from_record
    from gpu_platform_agent.runtime_gpu_host_runtime import _configured, _journal_inputs
    from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy

    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--help"]:
        print(
            "gpu_platform_agent.runtime_gpu_host_stop: --stop-creator PRIVATE_FILE; recorded creator only, no parent/GPU return/settlement\n--stop-node-parent PRIVATE_FILE | --stop-node-parent-host PRIVATE_ENVELOPE: exact empty stopped bootstrap parent with no member history; no GPU return/settlement"
        )
        return 0
    owner: OriginalGPUHostStop | None
    journal = manager = owner = None
    view = None
    try:
        check(
            type(argv) is list
            and len(argv) == 2
            and argv[0] in {"--stop-creator", "--stop-node-parent", "--stop-node-parent-host"}
        )
        value = _private_json(argv[1], 131072, "original host stop")
        node_parent = argv[0] in {"--stop-node-parent", "--stop-node-parent-host"}
        if argv[0] == "--stop-node-parent-host":
            from gpu_platform_agent.runtime_gpu_host_environment import enter
            from gpu_platform_agent.runtime_gpu_host_environment import inputs as environment_inputs

            value, _, policy = environment_inputs(value)
            # Original recorded Owned cleanup must work after admission/token
            # revocation. It never constructs a fresh Kubernetes transport.
            check(value["execution"] is None)
            view = enter(value, policy, admission=False)
        if node_parent:
            from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE

            check(
                value.get("profile") == BOOTSTRAP_STARTUP_PROFILE and value.get("execution") is None
            )
        journal, *_ = _configured(value, readonly=True)
        snapshot = journal.host_status()
        state = snapshot["operations"]["creator"]
        check(state["response"] is not None)
        record, header = state["plan"], journal.header
        from pathlib import Path

        directory = Path(value["journal"]["directory"])
        paths = (directory, directory / "s1-install.sqlite")

        def custody():
            fields = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink")
            return tuple(
                tuple(getattr(os.lstat(path), field) for field in fields) for path in paths
            )

        pin = custody()
        journal.close()
        check(custody() == pin)
        # Recorded recovery may append only to the original store. A loss or
        # replacement between pin/readback and connect must not create, repair
        # or initialize a new journal before the final custody check rejects it.
        journal = S1InstallJournal(**_journal_inputs(value), existing_only=True)
        check(custody() == pin and journal.header == header and journal.host_status() == snapshot)
        original = from_record(record)
        plan = GPUHostRecoveryPlan(original, ShimIdentity.inspect_kernel(os.getpid()))
        manager = PrivateSystemdManager(
            plan, PrivateManagerPolicy(original=original.init, **value["manager"])
        )
        if node_parent:
            from gpu_platform_agent.runtime_node_parent_stop import OriginalNodeParentStop

            owner = OriginalNodeParentStop(journal, manager)
        else:
            owner = OriginalGPUHostStop(journal, manager)
        result = owner.stop()
        print(json.dumps(result))
        return (
            0
            if result["node_parent_stop_job_done" if node_parent else "creator_stop_job_done"]
            else 1
        )
    except Exception:
        os.write(2, b"RuntimeGPUHostStopUnavailable\n")
        return 1
    finally:
        try:
            if owner is not None:
                owner.close()
            if manager is not None:
                manager.close()
            if journal is not None:
                journal.close()
        finally:
            if view is not None:
                view.__exit__(None, None, None)


if __name__ == "__main__":
    raise SystemExit(main())
