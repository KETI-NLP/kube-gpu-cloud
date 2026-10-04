"""Explicit opt-in rootless OCI CPU probe; no allocation or GPU authority.

Build fixtures/systemd_deadline_cpu.c statically as <private-directory>/cpu.
Creates a private root/bundle/rootfs, one CPU container and five transient user
units. No pytest automatic mutations. Never changes sysctl or existing services.
"""

import argparse
import errno
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path


def enter(group, args):
    # This trusted CPU trial child was spawned by the user manager. A caller
    # outside its delegation cannot migrate here through a root-owned ancestor.
    fd = os.open(
        "/sys/fs/cgroup" + group + "/cgroup.procs", os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    )
    try:
        os.write(fd, str(os.getpid()).encode())
    finally:
        os.close(fd)
    os.execve("/usr/bin/runc", ["/usr/bin/runc", *args], {"PATH": "/usr/bin:/bin", "LANG": "C"})


def probe(directory):
    from gpu_platform_agent.oci_deadline import OCIDeadline, ProcessPin, members
    from gpu_platform_agent.systemd_deadline import DeadlinePlan, SystemdDeadlineReader, local_boot
    from systemd_deadline_cpu_probe import cleanup, run
    from test_scoped_runtime_guard import target as fixture_target

    binary = directory / "cpu"
    executable_sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    cid = os.urandom(32).hex()
    root, bundle = directory / (cid + "-root"), directory / (cid + "-bundle")
    root.mkdir(mode=0o700)
    bundle.mkdir(mode=0o700)
    rootfs = bundle / "rootfs"
    rootfs.mkdir(mode=0o700)
    (rootfs / "proc").mkdir()
    (rootfs / "dev").mkdir()
    shutil.copyfile(binary, rootfs / "cpu")
    (rootfs / "cpu").chmod(0o755)
    now = datetime.now(UTC)
    original = fixture_target.__wrapped__()
    binding = original.binding.model_copy(
        update={
            "issued_at": now - timedelta(seconds=1),
            "expires_at": now + timedelta(seconds=30),
            "deadline": now + timedelta(seconds=45),
        }
    )
    target = replace(
        original,
        binding=binding,
        boot_id=local_boot(),
        container_id=cid,
        start_before=now + timedelta(seconds=25),
    )
    sleep_sha = hashlib.sha256(Path("/usr/bin/sleep").read_bytes()).hexdigest()
    plan = DeadlinePlan(target, sleep_sha, diagnostic=True)
    reader = SystemdDeadlineReader(plan)
    identities, process_pins = {}, []
    created, events, group = False, None, None
    controllers = []
    step = "neutral-units"
    result = {}

    def native(op):
        args = ["--rootless=true", "--root", str(root), op]
        if op == "create":
            args += ["--bundle", str(bundle)]
        args += [cid]
        if op == "kill":
            args += ["KILL"]
        if op in {"create", "start"}:
            name = "gp-oci-cpu-" + cid + "-" + op + ".service"
            controllers.append(name)
            run(
                [
                    "/usr/bin/systemd-run",
                    "--user",
                    "--quiet",
                    "--wait",
                    "--collect",
                    "--unit=" + name,
                    "--property=Type=exec",
                    "--property=RuntimeMaxSec=10s",
                    "--property=StandardOutput=null",
                    "--property=StandardError=null",
                    "--",
                    "/usr/bin/env",
                    "-i",
                    "PATH=/usr/bin:/bin",
                    "LANG=C",
                    sys.executable,
                    str(Path(__file__).absolute()),
                    "--enter",
                    group,
                    *args,
                ]
            )
            return b""
        child = subprocess.run(
            ["/usr/bin/runc", *args],
            capture_output=True,
            timeout=10,
            env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        )
        if child.returncode:
            raise RuntimeError("CPUTrialNativeRejected")
        return child.stdout

    def state():
        value = json.loads(native("state"))
        assert value["id"] == cid and value["bundle"] == str(bundle)
        assert type(value["pid"]) is int and value["pid"] >= 0
        return value

    try:
        # Do not replace existing names or grant a user launch before readback.
        for name in [plan.service, plan.timer, plan.stop_service]:
            try:
                reader._path(name)
            except OSError:
                continue
            raise RuntimeError("CPUTrialUnitAlreadyPresent")
        anchor, timer = plan.commands(now)
        run(anchor)
        identities[plan.service] = reader.identity(plan.service)
        run(timer)
        identities[plan.timer] = reader.identity(plan.timer)
        group = reader._get(reader._path(plan.service), "Service", "ControlGroup", "s")
        initial = OCIDeadline(plan, group)
        spec = {
            "ociVersion": "1.0.2",
            "hostname": "gp-cpu",
            "root": {"path": "rootfs", "readonly": True},
            "process": {
                "terminal": False,
                "user": {"uid": 0, "gid": 0},
                "args": ["/cpu"],
                "env": ["PATH=/"],
                "cwd": "/",
                "noNewPrivileges": True,
                "capabilities": {
                    k: [] for k in ["bounding", "effective", "inheritable", "permitted", "ambient"]
                },
                "rlimits": [{"type": "RLIMIT_NOFILE", "hard": 64, "soft": 64}],
            },
            "mounts": [
                {
                    "destination": "/proc",
                    "type": "proc",
                    "source": "proc",
                    "options": ["nosuid", "noexec", "nodev"],
                },
                {
                    "destination": "/dev",
                    "type": "tmpfs",
                    "source": "tmpfs",
                    "options": ["nosuid", "strictatime", "mode=755", "size=65536k"],
                },
            ],
            "linux": {
                "cgroupsPath": initial.group,
                "namespaces": [
                    {"type": t} for t in ["pid", "network", "ipc", "uts", "mount", "user"]
                ],
                "uidMappings": [{"containerID": 0, "hostID": os.getuid(), "size": 1}],
                "gidMappings": [{"containerID": 0, "hostID": os.getgid(), "size": 1}],
            },
        }
        raw = json.dumps(spec).encode()
        target = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
        final_plan = replace(plan, target=target)
        assert final_plan.service == plan.service and final_plan.sha256 != plan.sha256
        scope = OCIDeadline(final_plan, group)
        reader = SystemdDeadlineReader(final_plan)
        scope.spec(raw)
        (bundle / "config.json").write_bytes(raw)
        (bundle / "config.json").chmod(0o600)
        readback = reader.inspect(
            identities[plan.service], identities[plan.timer], now=datetime.now(UTC)
        )
        step = "create"
        native("create")
        created = True
        assert state()["status"] == "created"
        reader.inspect(identities[plan.service], identities[plan.timer], now=datetime.now(UTC))
        scope.spec((bundle / "config.json").read_bytes())
        step = "start"
        native("start")
        runtime = state()
        assert runtime["status"] == "running"
        step = "kernel-processes"
        until = time.monotonic() + 2
        while True:
            pids = members(scope)
            if len(pids) == 2:
                break
            assert time.monotonic() < until
            time.sleep(0.05)
        assert runtime["pid"] in pids and len({os.getpgid(p) for p in pids}) == 2
        for pid in pids:
            process_pins.append(ProcessPin(scope, pid, executable_sha))
        snapshots = [p.inspect() for p in process_pins]
        kind = Path("/sys/fs/cgroup" + scope.group + "/cgroup.type").read_text().strip()
        events = os.open("/sys/fs/cgroup" + group + "/cgroup.events", os.O_RDONLY | os.O_CLOEXEC)
        # Both user-manager CLI/controller units have exited before deadline.
        assert datetime.now(UTC) < binding.deadline
        step = "OS-deadline"
        until = binding.deadline.timestamp() + 3
        while not all(p.exited() for p in process_pins):
            assert time.time() < until
            time.sleep(0.05)
        event_errno = None
        try:
            populated = "populated 0" in os.pread(events, 4096, 0).decode().splitlines()
        except OSError as error:
            # systemd may remove the entire cgroup before this observation.
            # ENODEV is unavailable evidence, never an empty/release fact.
            if error.errno != errno.ENODEV:
                raise
            populated, event_errno = None, error.errno
        step = "helper-success"
        helper = reader._path(plan.stop_service)
        identities[plan.stop_service] = reader.identity(plan.stop_service)
        until = binding.deadline.timestamp() + 3
        while reader._get(helper, "Unit", "ActiveState", "s") != "active":
            assert time.time() < until
            time.sleep(0.01)
        assert reader._get(helper, "Unit", "SubState", "s") == "exited"
        assert reader._get(helper, "Service", "Result", "s") == "success"
        assert reader._get(helper, "Service", "ExecMainStatus", "i") == 0
        helper_end = reader._get(helper, "Service", "ExecMainExitTimestamp", "t")
        assert readback["deadline_us"] <= helper_end <= readback["deadline_us"] + 3000000
        assert state()["status"] == "stopped"
        native("delete")
        created = False
        assert not any(root.iterdir())
        result = {
            "contract": "gpu-platform-OCI-deadline-developer-CPU-probe/v1",
            "evidence_level": "developer-rootless-user-manager-not-pilot-authority",
            "native_Create_Start_State_stopped_Delete": True,
            "container_count": 1,
            "user_units_created": 5,
            "processes": 2,
            "process_groups": 2,
            "leaf_cgroup_type": kind,
            "controller_units_exited_before_original_deadline": True,
            "exact_spec_cgroup_and_kernel_process_executable_matches": True,
            "spec_hash_no_resource_name_fixed_point": True,
            "original_pidfds_exited": 2,
            "guardian_cgroup_populated_zero": populated,
            "guardian_events_read_errno": event_errno,
            "absolute_helper_success": True,
            "helper_exit_delay_us": helper_end - readback["deadline_us"],
            "runtime_root_entries_after_delete": 0,
            "readback": readback,
            "process_identity": snapshots,
            "GPU_allocation_fence_release_or_settlement_authorized": False,
        }
    except Exception as error:
        result.update({"failed_step": step, "error_type": type(error).__name__})
    finally:
        if created:
            try:
                native("kill")
            except RuntimeError:
                pass
            native("delete")
        if plan.stop_service not in identities:
            try:
                path = reader._path(plan.stop_service)
                command = reader._get(path, "Service", "ExecStart", "a(sasbttttuii)")
                assert len(command) == 1 and command[0][1] == plan.stop_command
                identities[plan.stop_service] = reader.identity(plan.stop_service)
            except (OSError, ValueError):
                pass
        result["owned_unit_cleanup"] = cleanup(reader, identities)
        for pin in process_pins:
            pin.close()
        if events is not None:
            os.close(events)
        result["controller_units"] = controllers
    print(json.dumps(result, sort_keys=True))
    if "failed_step" in result:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--enter":
        enter(sys.argv[2], sys.argv[3:])
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("--directory", required=True)
        probe(Path(parser.parse_args().directory).absolute())
