"""Root-host checkpoint producer for explicitly planned node maintenance.

Only fixed proc/sysfs reads and the existing signed durable journal. No reboot,
GPU API/reset, service stop, adopted runtime handle or caller-supplied snapshot.
The Dispatch record must be durable before an external approved maintenance
operation. A lost dispatch response must be inspected, never re-dispatched.
"""

import hashlib
import os
import re
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_maintenance as contract
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent.boundary_journal import SignedDispatchJournal


def _read(path, limit=16384):
    with open(path, "rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit)
    return raw


def _pid1():
    status = _read("/proc/1/status").decode("ascii")
    fields = dict(line.split(":", 1) for line in status.splitlines() if ":" in line)
    require(fields["Name"].strip() == "systemd")
    require(fields["PPid"].split() == ["0"])
    require(fields["Uid"].split() == fields["Gid"].split() == ["0"] * 4)
    require(fields["NSpid"].split() == ["1"])
    namespaces = []
    for name in ("mnt", "pid", "user"):
        host = os.stat("/proc/1/ns/" + name)
        own = os.stat("/proc/thread-self/ns/" + name)
        require((host.st_dev, host.st_ino) == (own.st_dev, own.st_ino))
        namespaces.append([host.st_dev, host.st_ino])
    root, host_root = os.stat("/"), os.stat("/proc/1/root")
    require((root.st_dev, root.st_ino) == (host_root.st_dev, host_root.st_ino))
    raw = _read("/proc/1/stat")
    # Fields following the closing comm are state(3)..starttime(22).
    ticks = int(raw[raw.rindex(b")") + 2 :].split()[19])
    with open("/proc/1/exe", "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 0)
        require(not before.st_mode & 0o6022 and 0 < before.st_size <= 64 * 1024**2)
        hashed, total = hashlib.sha256(), 0
        while chunk := stream.read(65536):
            total += len(chunk)
            require(total <= before.st_size)
            hashed.update(chunk)
        after = os.fstat(stream.fileno())
        require(total == before.st_size)
        require(
            all(
                getattr(after, field) == getattr(before, field)
                for field in (
                    "st_dev",
                    "st_ino",
                    "st_uid",
                    "st_gid",
                    "st_mode",
                    "st_size",
                    "st_mtime_ns",
                    "st_ctime_ns",
                )
            )
        )
    return ticks, namespaces, hashed.hexdigest()


def host_snapshot(binding):
    """Observation only. Installation must authenticate the host/source mapping."""
    contract.scope(binding)
    return snapshot_devices(binding["devices"])


def snapshot_devices(devices):
    """Fixed read-only PID1/boot/device capture, independent of maintenance claims."""
    contract.devices(devices)
    require(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0)
    boot = _read("/proc/sys/kernel/random/boot_id", 64).decode("ascii").strip()
    machine = _read("/etc/machine-id", 64).strip()
    require(re.fullmatch(rb"[0-9a-f]{32}", machine) is not None)
    pid1 = _pid1()
    rows = []
    entries = list(Path("/proc/driver/nvidia/gpus").iterdir())
    require(0 < len(entries) <= 64)
    seen = set()
    for entry in entries:
        require(re.fullmatch(r"[0-9a-fA-F]{4,8}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]", entry.name))
        fields = dict(
            line.split(":", 1)
            for line in _read(entry / "information").decode("ascii").splitlines()
            if ":" in line
        )
        fields = {key.strip(): value.strip() for key, value in fields.items()}
        gpu = fields["GPU UUID"].strip()
        require(gpu not in seen)
        seen.add(gpu)
        if gpu not in devices:
            continue
        minor = int(fields["Device Minor"].strip())
        device = os.stat("/dev/nvidia" + str(minor), follow_symlinks=False)
        require(stat.S_ISCHR(device.st_mode))
        rows.append(
            dict(
                uuid=gpu,
                pci=entry.name.lower(),
                major=os.major(device.st_rdev),
                minor=os.minor(device.st_rdev),
            )
        )
        require(rows[-1]["minor"] == minor)
    value = dict(
        boot_id=boot,
        machine_id_sha256=hashlib.sha256(machine).hexdigest(),
        pid1_start_ticks=pid1[0],
        namespaces=pid1[1],
        pid1_sha256=pid1[2],
        devices=sorted(rows, key=lambda row: row["uuid"]),
    )
    require(_pid1() == pid1)
    require(_read("/proc/sys/kernel/random/boot_id", 64).decode("ascii").strip() == boot)
    contract.snapshot(value, dict(devices=devices))
    return value


class IncidentMaintenance:
    def __init__(self, directory, binding, key, *, create=False):
        self.journal = SignedDispatchJournal(
            directory, binding, key, contract=contract, create=create
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.journal.close()

    def before(self):
        state = self.journal.state()
        if state["sequence"] == 0:
            value = host_snapshot(self.journal.binding)
            require(value["boot_id"] == self.journal.binding["before_boot_id"])
            self.journal.append("MaintenanceBefore", payload=value)
        return self.journal.bundle()  # Replay is historical, not another observation.

    def arm(self, current):
        """Persist one exact central intent. Does NOT perform maintenance."""
        state = self.journal.state()
        require(state["sequence"] == 1)
        view = current()
        require(view["maintenance_current"] is True)
        receipt = view["maintenance"]
        require(receipt["state"] == "Prepared")
        nodes = [
            node for node in receipt["nodes"] if node["before"]["scope"] == self.journal.binding
        ]
        require(len(nodes) == 1 and nodes[0]["before"] == self.journal.bundle())
        require(host_snapshot(self.journal.binding) == state["before"])
        require(current() == view)  # Current authorization/plan checked twice, no cached permit.
        self.journal.append(
            "MaintenanceDispatch",
            payload=dict(
                maintenance_id=receipt["id"],
                receipt_sha256=digest(receipt),
                before_head=state["head"],
            ),
        )
        return self.journal.bundle()

    def after(self):
        state = self.journal.state()
        require(state["sequence"] in (2, 3))
        if state["sequence"] == 2:
            value = host_snapshot(self.journal.binding)
            # Contract replay rejects unchanged boot, different host or devices
            # BEFORE durable append. No reboot retries or fabricated end times.
            self.journal.append("MaintenanceAfter", payload=value)
        return self.journal.bundle()


def main():
    """Installed module CLI; raw signed output is private, key never leaves host."""
    import argparse
    import json
    from uuid import UUID

    from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
    from gpu_platform_agent.authority_relay import _read as input_read
    from gpu_platform_agent.incident_keys import decode_private_key
    from gpu_platform_agent.node_journal import write_new
    from gpu_platform_agent.strict_json import decode_json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("before", "arm", "after", "status"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--create", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--deployment-id")
    parser.add_argument("--server")
    parser.add_argument("--token-file", type=Path)
    parser.add_argument("--ca-file", type=Path)
    parser.add_argument("--ca-sha256")
    parser.add_argument("--connect-address")
    args = parser.parse_args()
    require(args.directory.is_absolute() and args.output.is_absolute())
    require(not args.create or args.stage == "before")
    binding = decode_json(input_read(args.binding, contract.MAX_BYTES), "maintenance scope")
    key = decode_private_key(input_read(args.key_file, 128, private=True))
    with IncidentMaintenance(args.directory, binding, key, create=args.create) as producer:
        if args.stage == "before":
            bundle = producer.before()
        elif args.stage == "after":
            bundle = producer.after()
        elif args.stage == "arm":
            require(args.server is not None and args.token_file is not None)
            require(args.deployment_id is not None)
            deployment = str(UUID(args.deployment_id))
            # Existing fixed-origin, pinned-CA, no-redirect/no-proxy transport.
            # Supply a current operator token, NOT an ingest-source credential.
            remote = AuthorityRemote(
                "release",
                args.server,
                read_token(args.token_file),
                ca_file=args.ca_file,
                ca_sha256=args.ca_sha256,
                connect_address=args.connect_address,
            )
            path = f"/api/v1/user-serving-deployments/{deployment}/incident/maintenance"
            bundle = producer.arm(lambda: remote.request(path))
        else:
            bundle = producer.journal.bundle()
        write_new(args.output, canonical(bundle) + b"\n")
        state = producer.journal.state()
        print(
            json.dumps(
                dict(
                    profile=contract.PROFILE,
                    sequence=state["sequence"],
                    head=state["head"],
                    bundle_sha256=digest(bundle),
                    kernel_transition_observed=state["kernel_transition_observed"],
                    hardware_operation_performed=False,
                    accounting_eligible=False,
                    release_verified=False,
                    execution_enabled=False,
                )
            )
        )


if __name__ == "__main__":
    main()
