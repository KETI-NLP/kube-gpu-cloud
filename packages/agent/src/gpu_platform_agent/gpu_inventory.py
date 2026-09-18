"""NVIDIA inventory and compute PID identity, without running GPU work or changing state."""

import re
from pathlib import Path

from gpu_platform_evidence.node_observation import require

from gpu_platform_agent.node_runtime import bounded_command

UUID = r"GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}"


def rows(data, columns):
    require(len(data) <= 262144)
    lines = data.decode("ascii").splitlines()
    require(len(lines) <= 1024)
    result = []
    for line in lines:
        row = [part.strip() for part in line.split(",")]
        require(len(row) == columns and all(row))
        result.append(row)
    return result


def process_identity(pid, read):
    first = read(str(pid) + "/stat")
    cgroup = read(str(pid) + "/cgroup")
    last = read(str(pid) + "/stat")

    def start(value):
        require(len(value) <= 4096)
        prefix, separator, rest = value.rpartition(")")
        require(bool(separator) and prefix.startswith(str(pid) + " ("))
        values = rest.split()
        require(len(values) >= 20 and values[19].isdigit())
        return int(values[19])

    ticks = start(first)
    require(ticks == start(last) and ticks > 0 and len(cgroup) <= 4096)
    # Preserve only cgroup identity and start ticks, never the process comm/arguments.
    return {"start_ticks": ticks, "cgroup": cgroup}


class NvidiaInventory:
    def __init__(self, binary, *, run=bounded_command, proc=Path("/proc"), read=None):
        require(isinstance(binary, str) and binary.startswith("/") and "\x00" not in binary)
        self.binary, self.run = binary, run
        self.read = read or (lambda path: self._read(proc / path))

    @staticmethod
    def _read(path):
        with path.open() as stream:
            value = stream.read(4097)
        require(len(value) <= 4096)
        return value

    def snapshot(self):
        inventory = rows(
            self.run([self.binary, "--query-gpu=uuid", "--format=csv,noheader,nounits"]), 1
        )
        ids = [r[0] for r in inventory]
        require(0 < len(ids) <= 64 and len(ids) == len(set(ids)))
        require(all(re.fullmatch(UUID, v) is not None for v in ids))
        raw = rows(
            self.run(
                [self.binary, "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader,nounits"]
            ),
            2,
        )
        processes = []
        seen = set()
        for gpu, pid in raw:
            require(gpu in ids and pid.isdigit() and 0 < int(pid) < 2**31 and str(int(pid)) == pid)
            require((gpu, pid) not in seen)
            seen.add((gpu, pid))
            processes.append(
                {"gpu_uuid": gpu, "pid": int(pid), **process_identity(int(pid), self.read)}
            )
        return {
            "gpu_uuids": sorted(ids),
            "processes": sorted(processes, key=lambda p: (p["gpu_uuid"], p["pid"])),
        }
