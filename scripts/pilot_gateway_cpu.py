"""Bounded CPU-only gateway census; never GPU return, fence or accounting proof.

Executed in the existing approved host-PID helper with read-only host root.
The caller must separately prove exact trusted CPU templates and controller
replicas0/retired Pod UIDs absent. No signals, installation or host writes.
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import subprocess
import time
from pathlib import Path
from uuid import UUID


def check(value, code):
    if not value:
        raise ValueError("GatewayCPU" + code)


def validate(target):
    check(
        set(target) == {"namespace", "node_uid", "boot_id", "retired_uids", "retired_addresses"},
        "TargetInvalid",
    )
    check(
        re.fullmatch(r"gpu-platform-serving-gateway-[a-z0-9-]{1,33}", target["namespace"]),
        "TargetInvalid",
    )
    check(len(target["retired_uids"]) == len(set(target["retired_uids"])) == 2, "TargetInvalid")
    for uid in [target["node_uid"], target["boot_id"], *target["retired_uids"]]:
        check(str(UUID(uid)) == uid, "TargetInvalid")
    check(
        len(target["retired_addresses"]) == len(set(target["retired_addresses"])) == 2,
        "TargetInvalid",
    )
    for address in target["retired_addresses"]:
        check(str(ipaddress.IPv4Address(address)) == address, "TargetInvalid")
    return target


def runtime_ready():
    result = subprocess.run(
        [
            "/var/lib/rancher/rke2/bin/crictl",
            "--runtime-endpoint",
            "unix:///run/k3s/containerd/containerd.sock",
            "info",
            "--output=json",
        ],
        capture_output=True,
        timeout=15,
    )
    check(result.returncode == 0 and len(result.stdout) < 8 * 1048576, "RuntimeReadFailed")
    value = json.loads(result.stdout)
    check(
        any(
            c["type"] == "RuntimeReady" and c["status"] is True
            for c in value["status"]["conditions"]
        ),
        "RuntimeNotReady",
    )


def census(uids):
    """Complete host procfs traversal; only vanished unrelated PIDs may be skipped."""
    forms = [(uid, uid.replace("-", "_")) for uid in uids]
    matches = []
    scanned = 0
    for root in Path("/proc").iterdir():
        if not root.name.isdigit():
            continue
        try:
            groups = (root / "cgroup").read_text()
            raw = (root / "stat").read_text()
        except (FileNotFoundError, ProcessLookupError):
            continue
        scanned += 1
        if any(a in groups or b in groups for a, b in forms):
            matches.append(dict(pid=int(root.name), start_ticks=raw.rsplit(")", 1)[1].split()[19]))
    check(scanned > 0, "ProcessVisibilityMissing")
    return dict(scanned=scanned, matching_CPU_processes=matches)


def visibility():
    check(os.getuid() == 0, "HostRootRequired")
    for name in ("pid", "user"):
        check(
            os.stat("/proc/self/ns/" + name).st_ino == os.stat("/proc/1/ns/" + name).st_ino,
            "HostNamespaceRequired",
        )
    rows = [line.split() for line in Path("/proc/mounts").read_text().splitlines()]
    mounts = [r for r in rows if r[1] == "/proc" and r[2] == "proc"]
    check(
        len(mounts) == 1
        and not any(o.startswith("hidepid=") and o != "hidepid=0" for o in mounts[0][3].split(",")),
        "ProcessVisibilityRestricted",
    )


def observe(
    target,
    *,
    read=census,
    ready=runtime_ready,
    boot=None,
    clock=time.monotonic,
    pause=time.sleep,
    seconds=60,
):
    validate(target)
    check(type(seconds) is int and 1 <= seconds <= 120, "BoundInvalid")
    boot = boot or (lambda: Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    visibility()
    started = clock()
    consecutive: list[dict] = []
    while True:
        check(boot() == target["boot_id"], "BootChanged")
        ready()
        row = read(target["retired_uids"])
        check(boot() == target["boot_id"] and row["scanned"] > 0, "CensusChanged")
        if row["matching_CPU_processes"]:
            consecutive = []
        else:
            consecutive.append(row)
        if len(consecutive) == 2:
            return dict(
                target=target,
                complete_host_CPU_cgroup_censuses=consecutive,
                CRI_runtime_ready=True,
                physical_release_fence_or_accounting_authority=False,
            )
        check(clock() - started < seconds, "ConsumersRemain")
        pause(1)


def peer_sample(connection, role, server, ca, ca_sha256, addresses):
    """Own-role pg_stat_activity only: never interpret redacted other-role rows."""
    import hashlib

    from psycopg.pq import TransactionStatus
    from psycopg.rows import dict_row

    values = connection.info.get_parameters()
    check(
        re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", role)
        and values["user"] == role
        and values["host"] == server
        and values["sslmode"] == "verify-full"
        and values["sslrootcert"] == str(ca)
        and connection.pgconn.ssl_in_use
        and hashlib.sha256(Path(ca).read_bytes()).hexdigest() == ca_sha256
        and connection.info.transaction_status == TransactionStatus.IDLE,
        "DatabaseIdentityChanged",
    )
    check(
        len(addresses) == 2 and all(str(ipaddress.IPv4Address(a)) == a for a in addresses),
        "AddressesInvalid",
    )
    with connection.transaction(), connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("SET TRANSACTION READ ONLY")
        me = cursor.execute("SELECT current_user AS role,clock_timestamp() AS at").fetchone()
        check(me["role"] == role, "DatabaseRoleChanged")
        rows = cursor.execute(
            "SELECT pid,client_addr::text AS address,backend_start,state FROM pg_stat_activity WHERE usename=current_user AND pid<>pg_backend_pid() AND client_addr = ANY(%s::inet[]) ORDER BY pid",
            (addresses,),
        ).fetchall()
    return dict(
        role=role,
        at=me["at"].isoformat(),
        retired_addresses=list(addresses),
        consumers=[dict(r, backend_start=r["backend_start"].isoformat()) for r in rows],
        verify_full_read_only_own_role=True,
        physical_release_fence_or_accounting_authority=False,
    )
