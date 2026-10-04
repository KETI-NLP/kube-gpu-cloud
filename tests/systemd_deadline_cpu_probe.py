"""Manual developer-host user-manager CPU probe. Never imported by pytest.

Run with --binary pointing to a private build of fixtures/systemd_deadline_cpu.c.
Creates only three target-derived transient user units; no cluster, GPU or DB.
The binding is synthetic and diagnostic readback is never production authority.
"""

import argparse
import ctypes
import hashlib
import json
import os
import select
import subprocess
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from gpu_platform_agent.systemd_deadline import DeadlinePlan, SystemdDeadlineReader, local_boot
from test_scoped_runtime_guard import target as target_fixture


def run(args):
    output = subprocess.run(
        args,
        capture_output=True,
        timeout=8,
        env={
            "PATH": "/usr/bin:/bin",
            "LANG": "C",
            "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}",
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{os.getuid()}/bus",
        },
    )
    if output.returncode:
        raise RuntimeError("NativeCommandRejected")
    return output.stdout


def cleanup(reader, identities):
    done = {}
    for name in [reader.plan.timer, reader.plan.stop_service, reader.plan.service]:
        if name not in identities:
            continue
        try:
            current = reader.identity(name)
        except ValueError:
            done[name] = "already-unavailable-not-release-proof"
            continue
        if current != identities[name]:
            raise RuntimeError("OwnedInvocationChanged")
        run(["/usr/bin/systemctl", "--user", "--no-ask-password", "stop", name])
        # Only the exact owned failed service may need reset, not global state.
        try:
            if reader.identity(name) == current:
                path = reader._path(name)
                if reader._get(path, "Unit", "ActiveState", "s") == "failed":
                    run(["/usr/bin/systemctl", "--user", "reset-failed", name])
        except ValueError:
            pass
        done[name] = "known-invocation-stopped"
    return done


def controller(binary):
    now = datetime.now(UTC)
    original = target_fixture.__wrapped__()
    binding = original.binding.model_copy(
        update={
            "issued_at": now - timedelta(seconds=1),
            "expires_at": now + timedelta(seconds=15),
            "deadline": now + timedelta(seconds=25),
        }
    )
    target = replace(
        original, binding=binding, boot_id=local_boot(), start_before=now + timedelta(seconds=15)
    )
    plan = DeadlinePlan(target, hashlib.sha256(Path(binary).read_bytes()).hexdigest(), binary, True)
    reader = SystemdDeadlineReader(plan)
    identities = {}
    try:
        for name in [plan.service, plan.timer, plan.stop_service]:
            try:
                reader._path(name)
            except OSError:
                continue
            raise RuntimeError("TargetUnitAlreadyPresent")
        anchor, timer = plan.commands(now)
        run(anchor)
        identities[plan.service] = reader.identity(plan.service)
        run(timer)
        identities[plan.timer] = reader.identity(plan.timer)
        snapshot = reader.inspect(
            identities[plan.service], identities[plan.timer], now=datetime.now(UTC)
        )
        root = reader._path(plan.service)
        group = reader._get(root, "Service", "ControlGroup", "s")
        pid = reader._get(root, "Service", "MainPID", "u")
        directory = Path("/sys/fs/cgroup" + group)
        end = time.monotonic() + 2
        while True:
            pids = [int(p) for p in (directory / "cgroup.procs").read_text().split()]
            if len(pids) == 2 and len({os.getpgid(p) for p in pids}) == 2:
                break
            if time.monotonic() > end:
                raise RuntimeError("TwoCPUProcessGroupsNotReady")
            time.sleep(0.05)
        assert pid in pids
        print(
            json.dumps(
                {
                    "plan_target": target.binding.model_dump(mode="json"),
                    "target_fields": {
                        name: getattr(target, name)
                        for name in [
                            "group_id",
                            "allocation_id",
                            "generation",
                            "rank",
                            "boot_id",
                            "pod_uid",
                            "container_id",
                            "spec_sha256",
                            "allocation_sha256",
                        ]
                    },
                    "start_before": target.start_before.isoformat(),
                    "anchor_sha256": plan.anchor_sha256,
                    "identities": identities,
                    "pids": pids,
                    "group": group,
                    "snapshot": snapshot,
                    "controller_exit_before_deadline": datetime.now(UTC) < binding.deadline,
                }
            ),
            flush=True,
        )
    except BaseException:
        cleanup(reader, identities)
        raise


def probe(binary):
    from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
    from gpu_platform_contracts.workload_bindings import WorkloadBinding

    child = subprocess.Popen(
        [sys.executable, __file__, "--controller", "--binary", binary],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    output, _ = child.communicate(timeout=18)
    if child.returncode:
        raise RuntimeError("ControllerRejected")
    receipt = json.loads(output)
    target = RuntimeTarget(
        binding=WorkloadBinding.model_validate(receipt["plan_target"]),
        start_before=datetime.fromisoformat(receipt["start_before"]),
        **receipt["target_fields"],
    )
    plan = DeadlinePlan(target, receipt["anchor_sha256"], binary, True)
    reader = SystemdDeadlineReader(plan)
    identities = receipt["identities"]
    fds = []
    events = None
    result = {}
    try:
        lib = ctypes.CDLL(None, use_errno=True)
        lib.pidfd_open.argtypes = [ctypes.c_int, ctypes.c_uint]
        lib.pidfd_open.restype = ctypes.c_int
        for pid in receipt["pids"]:
            fd = lib.pidfd_open(pid, 0)
            if fd < 0:
                raise RuntimeError("PIDIdentityUnavailable")
            fds.append(fd)
        events = os.open(
            "/sys/fs/cgroup" + receipt["group"] + "/cgroup.events", os.O_RDONLY | os.O_CLOEXEC
        )
        assert receipt["controller_exit_before_deadline"] and child.poll() == 0
        assert datetime.now(UTC) < target.binding.deadline
        poller = select.poll()
        for fd in fds:
            poller.register(fd, select.POLLIN)
        until = target.binding.deadline.timestamp() + 3
        seen = set()
        while len(seen) != 2 and time.time() < until:
            seen.update(fd for fd, flags in poller.poll(100) if flags & select.POLLIN)
        assert len(seen) == 2
        observed = datetime.now(UTC)
        # Directly retain the cgroup FD; its disappearance alone is not proof.
        try:
            raw = os.pread(events, 4096, 0).decode()
            group_empty = "populated 0" in raw.splitlines()
        except OSError:
            group_empty = None
        helper = reader._path(plan.stop_service)
        identities[plan.stop_service] = reader.identity(plan.stop_service)
        assert reader._get(helper, "Unit", "ActiveState", "s") == "active"
        assert reader._get(helper, "Service", "Result", "s") == "success"
        assert reader._get(helper, "Service", "ExecMainStatus", "i") == 0
        ended_us = reader._get(helper, "Service", "ExecMainExitTimestamp", "t")
        deadline_us = receipt["snapshot"]["deadline_us"]
        assert deadline_us <= ended_us <= deadline_us + 3000000
        result = {
            "contract": "gpu-platform-systemd-deadline-developer-CPU-probe/v1",
            "evidence_level": "developer-host-user-manager-diagnostic-not-cluster",
            "unit_count": 3,
            "processes": 2,
            "process_groups": 2,
            "controller_exit_before_original_deadline": True,
            "both_original_pidfds_exited": True,
            "cgroup_populated_zero": group_empty,
            "absolute_stop_helper_succeeded": True,
            "helper_exit_delay_us": ended_us - deadline_us,
            "pidfd_observed_delay_us": int(
                (observed.timestamp() - target.binding.deadline.timestamp()) * 1000000
            ),
            "readback": receipt["snapshot"],
            "wake_suspend_tested": False,
            "CPU_container_Create_Start_or_GPU_tested": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }
    finally:
        result["owned_cleanup"] = cleanup(reader, identities)
        for fd in fds:
            os.close(fd)
        if events is not None:
            os.close(events)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True)
    parser.add_argument("--controller", action="store_true")
    args = parser.parse_args()
    try:
        (controller if args.controller else probe)(str(Path(args.binary).absolute()))
    except Exception as error:
        print(json.dumps({"probe_failed": type(error).__name__}), file=sys.stderr)
        raise SystemExit(1) from None
