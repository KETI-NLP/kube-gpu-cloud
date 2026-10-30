"""Read-only original-host task/FD census for allocator Close, NOT GPU return.

The original creator serializes admission and holds its GPU claim throughout.
Root/member deny and original anchor pidfd are checked separately around this
bounded read. No driver context absence, fence capability or physical release
is asserted. In particular, a missing process/FD alone never emits a Close.
"""

import os  # noqa: F401 — retained original OS port for instrumentation

from gpu_platform_evidence import digest

from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks
from gpu_platform_agent.runtime_gpu_mappings import (
    device_mappings,
    host_task_inventory,
)
from gpu_platform_agent.runtime_gpu_mappings import (
    end_device_descriptors as device_descriptors,
)


def check(value):
    if not value:
        raise ValueError("RuntimeGPUAllocationEndCensusRejected")


def census(protected, group, anchor_pid, *, infrastructure=None):
    """Full original host /proc, including thread-private FD tables/cgroups.

    No root monitor whitelist: even creator/daemon protected-device FDs deny
    this end observation. Only the same independently held original anchor
    task may remain in the member subtree. Caller supplies ORIGINAL pins,
    never request paths, PID discovery, timestamps or success callbacks.
    """
    check(type(protected) is set and protected and all(type(v) is int for v in protected))
    check(type(group) is str and group.startswith("/") and group != "/")
    check(anchor_pid is None or type(anchor_pid) is int and 1 < anchor_pid < 2**31)
    if infrastructure is not None:
        from gpu_platform_agent.runtime_gpu_infrastructure import OriginalGPUInfrastructure

        check(type(infrastructure) is OriginalGPUInfrastructure)
        declaration = infrastructure.current()
        check(
            all(pair[0] in protected for m in declaration["participants"] for pair in m["devices"])
        )
    inventory = host_task_inventory()
    rows, tasks, fds, mappings, anchor_seen = [], 0, 0, 0, False
    for (pid, tid), identity in inventory.items():
        tasks += 1
        check(tasks <= 65536)
        base = f"/proc/{pid}/task/{tid}"
        try:
            before = bounded_read(base + "/stat")
            birth = host_start_ticks(before, tid)
            raw_group = bounded_read(base + "/cgroup")
            check((birth, raw_group) == identity)
            check(raw_group.startswith(b"0::/") and raw_group.count(b"\n") == 1)
            check(raw_group.endswith(b"\n"))
            current_group = raw_group[3:-1].decode("ascii")
            member = current_group == group or current_group.startswith(group + "/")
            if member:
                check(pid == tid == anchor_pid and current_group == group)
                anchor_seen = True
            held, count = device_descriptors(pid, tid, protected, remaining=1048576 - fds)
            fds += count
            for _name, _device, _inode, major, minor in held:
                check(
                    not member
                    and infrastructure is not None
                    and infrastructure.permits_FD(pid, tid, current_group, major, minor)
                )
            mapped, count = device_mappings(pid, tid, protected, remaining=1048576 - mappings)
            mappings += count
            for _name, _device, _inode, major, minor in mapped:
                check(
                    not member
                    and infrastructure is not None
                    and infrastructure.permits_FD(pid, tid, current_group, major, minor)
                )
            check(host_start_ticks(bounded_read(base + "/stat"), tid) == birth)
            check(bounded_read(base + "/cgroup") == raw_group)
            rows.append((pid, tid, birth, current_group, mapped))
        except FileNotFoundError:
            # Missing metadata cannot complete the original host census.
            check(False)
    check(anchor_pid is None or anchor_seen)
    if infrastructure is not None:
        infrastructure.current()
    check(host_task_inventory() == inventory)
    return {
        "census_sha256": digest(rows),
        "tasks_examined": tasks,
        "fds_examined": fds,
    }
