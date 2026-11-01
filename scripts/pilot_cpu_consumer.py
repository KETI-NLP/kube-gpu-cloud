"""Managed CPU worker exit observation, never GPU return or fencing authority.

The bounded watcher runs only in the already-approved host-PID helper. It pins
each CRI-running container's host process with a kernel pidfd before a caller's
separate authorized CAS. No signals, host writes, GPU calls or installation.
DB samples use a new read-only transaction and never terminate sessions.
"""

from __future__ import annotations

import json
import os
import re
import select
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID

CONTRACT = "gpu-platform-pilot-cpu-consumer-exit/v1"
NAME = "gpu-platform-serving-scope-worker"
CONTAINERS = {"product", "refresh-route-token"}
PROFILES = {
    NAME: "gpu-platform-scope-provisioner",
    "gpu-platform-user-serving-worker": "gpu-platform-route",
}
HEX = re.compile(r"[a-f0-9]{64}\Z")


def check(value, code):
    if not value:
        raise ValueError("CPUConsumer" + code)


def validate(target):
    check(
        set(target)
        == {
            "contract",
            "namespace",
            "pod_name",
            "pod_uid",
            "node",
            "node_uid",
            "boot_id",
            "pod_spec_sha256",
            "runtime_image_id",
            "containers",
        }
        and target["contract"] == CONTRACT
        and target["namespace"].startswith("gpu-platform-pilot-release-")
        and re.fullmatch(r"[a-z0-9-]{1,63}", target["namespace"])
        and any(target["pod_name"].startswith(name + "-") for name in PROFILES)
        and re.fullmatch(r"[a-z0-9-]{1,253}", target["pod_name"])
        and re.fullmatch(r"[a-z0-9-]{1,63}", target["node"])
        and HEX.fullmatch(target["pod_spec_sha256"])
        and target["runtime_image_id"].startswith("sha256:")
        and HEX.fullmatch(target["runtime_image_id"][7:])
        and set(target["containers"]) == CONTAINERS
        and all(HEX.fullmatch(cid) for cid in target["containers"].values())
        and len(set(target["containers"].values())) == len(CONTAINERS),
        "TargetInvalid",
    )
    for key in ("pod_uid", "node_uid", "boot_id"):
        check(str(UUID(target[key])) == target[key], "TargetInvalid")
    return target


def capture(pod, node, image_id):
    from gpu_platform_evidence import digest

    spec, status = pod["spec"], pod["status"]
    rows = status.get("containerStatuses", [])
    check(
        not pod["metadata"].get("deletionTimestamp")
        and status.get("phase") == "Running"
        and spec["nodeName"] == node["metadata"]["name"]
        and spec.get("serviceAccountName")
        in {
            account
            for name, account in PROFILES.items()
            if pod["metadata"]["name"].startswith(name + "-")
        }
        and not any(
            spec.get(k) for k in ("hostPID", "hostNetwork", "hostIPC", "ephemeralContainers")
        )
        and {c["name"] for c in spec["containers"]} == CONTAINERS
        and len(rows) == len(CONTAINERS)
        and {r["name"] for r in rows} == CONTAINERS
        and all(
            r.get("ready") and "running" in r.get("state", {}) and r["imageID"] == image_id
            for r in rows
        )
        and all(
            not c.get("securityContext", {}).get("privileged")
            and not c.get("securityContext", {}).get("capabilities", {}).get("add")
            and not any(
                "gpu" in k or "nvidia" in k
                for values in c.get("resources", {}).values()
                for k in values
            )
            for c in spec["containers"] + spec.get("initContainers", [])
        )
        and not any("hostPath" in v for v in spec.get("volumes", []))
        and len(status.get("initContainerStatuses", [])) == len(spec.get("initContainers", []))
        and all(
            r.get("state", {}).get("terminated", {}).get("exitCode") == 0
            for r in status.get("initContainerStatuses", [])
        ),
        "NotOriginalCPUWorker",
    )
    target = dict(
        contract=CONTRACT,
        namespace=pod["metadata"]["namespace"],
        pod_name=pod["metadata"]["name"],
        pod_uid=pod["metadata"]["uid"],
        node=node["metadata"]["name"],
        node_uid=node["metadata"]["uid"],
        boot_id=node["status"]["nodeInfo"]["bootID"],
        pod_spec_sha256=digest(spec),
        runtime_image_id=image_id,
        containers={r["name"]: r["containerID"].removeprefix("containerd://") for r in rows},
    )
    return validate(target)


def host_path(root, suffix):
    check(root in {"/", "/host"}, "HostRootInvalid")
    return Path(root) / suffix


def native_inspect(cid, *, host_root="/host"):
    check(isinstance(cid, str) and HEX.fullmatch(cid), "ContainerIDInvalid")
    host_path(host_root, "proc")
    prefix = ["chroot", "/host"] if host_root == "/host" else []
    response = subprocess.run(
        [
            *prefix,
            "/var/lib/rancher/rke2/bin/crictl",
            "--runtime-endpoint",
            "unix:///run/k3s/containerd/containerd.sock",
            "inspect",
            "--output=json",
            cid,
        ],
        capture_output=True,
        timeout=15,
    )
    check(response.returncode == 0 and len(response.stdout) <= 8 * 1048576, "CRIReadFailed")
    value = json.loads(response.stdout)
    status, info = value["status"], value["info"]
    if isinstance(info, str):
        info = json.loads(info)
    # Never transmit the full CRI status/runtime environment outside the helper.
    return dict(
        id=status["id"],
        state=status["state"],
        image_id=status["imageRef"],
        name=status["metadata"]["name"],
        pod_uid=status["labels"]["io.kubernetes.pod.uid"],
        namespace=status["labels"]["io.kubernetes.pod.namespace"],
        pid=info["pid"],
    )


def native_identity(pid, *, host_root="/host"):
    check(type(pid) is int and pid > 1, "ProcessInvalid")
    root = host_path(host_root, "proc") / str(pid)
    raw = (root / "stat").read_text()
    check(raw.split(" ", 1)[0] == str(pid), "ProcessChanged")
    return dict(start_ticks=raw.rsplit(")", 1)[1].split()[19], cgroup=(root / "cgroup").read_text())


def watch(
    target,
    emit,
    *,
    inspect=native_inspect,
    identity=native_identity,
    boot=None,
    pidfd_open=os.pidfd_open,
    poll_factory=select.poll,
    clock=time.monotonic,
    seconds=120,
):
    validate(target)
    check(type(seconds) is int and 1 <= seconds <= 120, "WatchBoundInvalid")
    boot = boot or (lambda: Path("/host/proc/sys/kernel/random/boot_id").read_text().strip())
    check(boot() == target["boot_id"], "BootChanged")
    descriptors = {}
    processes = {}
    poll = poll_factory()
    try:
        for name, cid in sorted(target["containers"].items()):
            row = inspect(cid)
            check(
                row
                == dict(
                    id=cid,
                    state="CONTAINER_RUNNING",
                    image_id=target["runtime_image_id"],
                    name=name,
                    pod_uid=target["pod_uid"],
                    namespace=target["namespace"],
                    pid=row["pid"],
                )
                and type(row["pid"]) is int
                and row["pid"] > 1,
                "CRIRunningIdentityChanged",
            )
            pid = row["pid"]
            before = identity(pid)
            check(
                str(before["start_ticks"]).isdigit() and cid in before["cgroup"], "ProcessChanged"
            )
            fd = pidfd_open(pid, 0)
            descriptors[fd] = name
            poll.register(fd, select.POLLIN)
            check(identity(pid) == before and inspect(cid) == row, "ProcessChanged")
            processes[name] = dict(container_id=cid, pid=pid, start_ticks=before["start_ticks"])
        check(not poll.poll(0) and boot() == target["boot_id"], "ExitedBeforeArm")
        common = dict(
            contract=CONTRACT,
            target=target,
            processes=processes,
            physical_release_or_fence_authority=False,
        )
        emit(dict(common, phase="armed"))
        deadline = clock() + seconds
        exited: set[str] = set()
        while len(exited) < len(descriptors):
            remaining = deadline - clock()
            check(remaining > 0, "ExitNotObserved")
            for fd, flags in poll.poll(max(1, int(min(remaining, 1) * 1000))):
                check(
                    fd in descriptors
                    and flags & select.POLLIN
                    and not flags & (select.POLLERR | select.POLLNVAL),
                    "PidfdEventInvalid",
                )
                exited.add(descriptors[fd])
                poll.unregister(fd)
            check(boot() == target["boot_id"], "BootChanged")
        result = dict(common, phase="exited", kernel_pidfd_exit_containers=sorted(exited))
        emit(result)
        return result
    finally:
        for fd in descriptors:
            os.close(fd)


def verify_exit(target, armed, exited):
    validate(target)
    check(
        armed["contract"] == exited["contract"] == CONTRACT
        and armed["phase"] == "armed"
        and exited["phase"] == "exited"
        and armed["target"] == exited["target"] == target
        and armed["processes"] == exited["processes"]
        and set(armed["processes"]) == CONTAINERS
        and exited["kernel_pidfd_exit_containers"] == sorted(CONTAINERS)
        and armed["physical_release_or_fence_authority"] is False
        and exited["physical_release_or_fence_authority"] is False
        and all(
            v["container_id"] == target["containers"][name]
            and type(v["pid"]) is int
            and v["pid"] > 1
            and str(v["start_ticks"]).isdigit()
            for name, v in armed["processes"].items()
        ),
        "ExitProofChanged",
    )
    return dict(cpu_process_exit_observed=True, physical_release_or_fence_authority=False)


def database_sample(connection, role, server_name, ca_file, ca_sha256):
    from psycopg.rows import dict_row

    database_identity(connection, role, server_name, ca_file, ca_sha256)
    with connection.transaction():
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
            check(
                cursor.execute("SHOW transaction_read_only").fetchone()["transaction_read_only"]
                == "on",
                "DatabaseReadOnlyRequired",
            )
            me = cursor.execute(
                "SELECT current_user AS role,pg_backend_pid() AS pid,clock_timestamp() AS at"
            ).fetchone()
            check(me["role"] == role, "DatabaseRoleChanged")
            peers = cursor.execute(
                "SELECT pid,backend_start,application_name,client_addr::text AS client_addr,state FROM pg_stat_activity WHERE usename=current_user AND pid<>pg_backend_pid() ORDER BY pid"
            ).fetchall()
            active = cursor.execute(
                "SELECT count(*) AS count FROM control.user_serving_scope_commands WHERE state IN ('Ready','Claimed')"
            ).fetchone()["count"]
    return dict(
        role=role,
        at=me["at"].isoformat(),
        other_sessions=[dict(r, backend_start=r["backend_start"].isoformat()) for r in peers],
        active_scope_commands=active,
        verify_full_TLS=True,
        read_only_transaction=True,
        physical_release_or_fence_authority=False,
    )


def database_identity(connection, role, server_name, ca_file, ca_sha256):
    import hashlib

    from psycopg.pq import TransactionStatus

    check(re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", role), "DatabaseRoleInvalid")
    values = connection.info.get_parameters()
    check(
        connection.info.transaction_status == TransactionStatus.IDLE
        and values["user"] == role
        and values["host"] == server_name
        and values["sslmode"] == "verify-full"
        and values["sslrootcert"] == str(ca_file)
        and connection.pgconn.ssl_in_use
        and hashlib.sha256(Path(ca_file).read_bytes()).hexdigest() == ca_sha256,
        "DatabaseIdentityChanged",
    )


def serving_sample(connection, role, server_name, ca_file, ca_sha256, retired_address):
    """Own-role old-Pod sessions only; gateway sessions and Unknown stay intact."""
    import ipaddress

    from psycopg.rows import dict_row

    check(str(ipaddress.IPv4Address(retired_address)) == retired_address, "AddressInvalid")
    database_identity(connection, role, server_name, ca_file, ca_sha256)
    with connection.transaction():
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
            check(
                cursor.execute("SHOW transaction_read_only").fetchone()["transaction_read_only"]
                == "on",
                "DatabaseReadOnlyRequired",
            )
            me = cursor.execute(
                "SELECT current_user AS role,pg_backend_pid() AS pid,clock_timestamp() AS at"
            ).fetchone()
            check(me["role"] == role, "DatabaseRoleChanged")
            peers = cursor.execute(
                "SELECT pid,backend_start,client_addr::text AS client_addr,state FROM pg_catalog.pg_stat_activity WHERE usename=current_user AND pid<>pg_backend_pid() AND client_addr=%s::inet ORDER BY pid",
                (retired_address,),
            ).fetchall()
            active = cursor.execute(
                "SELECT count(*) AS count FROM control.serving_commands WHERE state IN ('Ready','Issued')"
            ).fetchone()["count"]
            retained = cursor.execute(
                "SELECT pid,client_addr::text AS client_addr FROM pg_catalog.pg_stat_activity WHERE usename=current_user AND pid<>pg_backend_pid() AND client_addr IS DISTINCT FROM %s::inet ORDER BY pid",
                (retired_address,),
            ).fetchall()
    return dict(
        role=role,
        at=me["at"].isoformat(),
        other_sessions=[dict(r, backend_start=r["backend_start"].isoformat()) for r in peers],
        active_serving_commands=active,
        retired_address=retired_address,
        same_role_other_sessions=[dict(r) for r in retained],
        verify_full_TLS=True,
        read_only_transaction=True,
        physical_release_or_fence_authority=False,
    )


def retired_census(
    target, *, visibility, ready, census, boot, clock=time.monotonic, pause=time.sleep, seconds=60
):
    """Complete post-exit CPU view, also usable after a lost watcher response."""
    validate(target)
    check(type(seconds) is int and 1 <= seconds <= 120, "WatchBoundInvalid")
    visibility()
    started = clock()
    samples: list[dict] = []
    while True:
        check(boot() == target["boot_id"], "BootChanged")
        ready()
        row = census([target["pod_uid"]])
        check(boot() == target["boot_id"] and row["scanned"] > 0, "CensusChanged")
        samples = [] if row["matching_CPU_processes"] else [*samples, row]
        if len(samples) == 2:
            return dict(
                contract=CONTRACT,
                target=target,
                complete_censuses=samples,
                physical_release_or_fence_authority=False,
            )
        check(clock() - started < seconds, "ConsumersRemain")
        pause(1)


def verify_quiet(target, armed, exited, database):
    verify_exit(target, armed, exited)
    check(
        database["verify_full_TLS"] is True
        and database["read_only_transaction"] is True
        and database["other_sessions"] == []
        and database["active_scope_commands"] == 0
        and database["physical_release_or_fence_authority"] is False,
        "DatabaseConsumersRemain",
    )
    return dict(cpu_process_and_DB_consumers_quiet=True, physical_release_or_fence_authority=False)


def native_watch(target, *, host_root="/host"):
    check(
        os.stat("/proc/self/ns/pid").st_ino
        == os.stat(host_path(host_root, "proc/1/ns/pid")).st_ino,
        "HostPIDNamespaceRequired",
    )
    return watch(
        target,
        lambda row: print(json.dumps(row, sort_keys=True), flush=True),
        inspect=lambda cid: native_inspect(cid, host_root=host_root),
        identity=lambda pid: native_identity(pid, host_root=host_root),
        boot=lambda: host_path(host_root, "proc/sys/kernel/random/boot_id").read_text().strip(),
    )


def main():
    try:
        native_watch(json.load(sys.stdin))
    except Exception as error:
        print(
            type(error).__name__ + ": CPU consumer observation failed; no exit authority",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
