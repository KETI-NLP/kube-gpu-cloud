"""One explicit normal systemd reboot, never reset/force/soft-reboot or a retry.

Persistent original journal + central one-time consumption precede the syscall.
Ticket exists only in this process and is never journaled/exported. Failure or
lost replies preserve uncertainty; only later native After can observe boot.
"""

import ctypes
import hashlib
import os
import stat
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from gpu_platform_evidence import digest
from gpu_platform_evidence import incident_reboot as contract
from gpu_platform_evidence.node_observation import require, sha, shape

from gpu_platform_agent import incident_maintenance as native
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.scoped_runc import executable_sha256, file_identity, opened


def filesystem_type(fd):
    """Linux f_type read only, on both supported 64-bit native ABIs."""
    require(ctypes.sizeof(ctypes.c_void_p) == ctypes.sizeof(ctypes.c_long) == 8)
    raw = ctypes.create_string_buffer(256)
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.fstatfs(ctypes.c_int(fd), ctypes.byref(raw)) == 0)
    return ctypes.c_long.from_buffer(raw).value


def persistent_store(journal):
    path = str(journal.directory)
    require(Path(path).is_absolute() and Path(path).is_relative_to("/var/lib/gpu-platform"))
    with opened(path, directory=True) as fd:
        require(journal._identity(os.fstat(fd)) == journal.directory_identity)
        # Explicitly supported persistent local filesystems, never tmpfs/ramfs
        # or the helper container's overlay. The SAME directory FD is checked.
        require(filesystem_type(fd) in {0xEF53, 0x58465342, 0x9123683E})
        journal._paths_current()


class IncidentRebootRemote:
    def __init__(self, transport, deployment_id, revision, key, *, clock=lambda: datetime.now(UTC)):
        require(type(transport) is AuthorityRemote and callable(clock))
        require(transport.kind == "release")
        require(type(revision) is int and revision > 0)
        require(type(key) is str and 1 <= len(key) <= 128)
        require(all(c.isascii() and (c.isalnum() or c in "-_.:") for c in key))
        self.transport, self.revision, self.key, self.clock = transport, revision, key, clock
        self.path = (
            f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/maintenance"
        )
        self.pin = self._pin()

    def _pin(self):
        t = self.transport
        return (
            t,
            t.server,
            t.kind,
            t.token,
            t.connect_address,
            t.http,
            self.path,
            self.revision,
            self.key,
            self.clock,
            os.getpid(),
        )

    def _current(self):
        require(type(self) is IncidentRebootRemote and self._pin() == self.pin)

    def view(self):
        self._current()
        result = self.transport.request(self.path)
        self._current()
        return result

    def consume(self, receipt, journal, binary_sha256, reason):
        self._current()
        query = dict(
            maintenance_id=receipt["id"],
            receipt_sha256=digest(receipt),
            impact_sha256=receipt["impact_sha256"],
            node_uid=journal["scope"]["node_uid"],
            systemctl_sha256=binary_sha256,
            journal=journal,
            nonce=str(uuid4()),
            reason=reason,
        )
        # Exact request headers use existing pinned transport mechanics without
        # widening source-management paths or routing a source ingest bearer.
        value = self.transport.request(
            self.path + "/reboot", query, incident_management=(self.revision, self.key)
        )
        self._current()
        shape(value, "command ticket ticket_issued nonce request_sha256")
        require(value["nonce"] == query["nonce"] and value["request_sha256"] == digest(query))
        require(value["ticket_issued"] is True and type(value["ticket"]) is str)
        require(len(value["ticket"]) == 43)
        command = contract.command(value["command"])
        require(command["ticket_sha256"] == hashlib.sha256(value["ticket"].encode()).hexdigest())
        require(
            command["maintenance_id"] == receipt["id"]
            and command["maintenance_sha256"] == digest(receipt)
        )
        require(command["impact_sha256"] == receipt["impact_sha256"])
        require(
            command["node_uid"] == query["node_uid"]
            and command["scope_sha256"] == digest(journal["scope"])
        )
        require(
            command["journal_sha256"] == digest(journal)
            and command["dispatch_head"] == digest(journal["records"][-1])
        )
        require(
            command["systemctl_sha256"] == binary_sha256
            and command["plan_sha256"] == receipt["plan_sha256"]
        )
        return command, value["ticket"]

    def check(self, command, ticket):
        self._current()
        query = dict(
            command_id=command["id"],
            node_uid=command["node_uid"],
            ticket=ticket,
            nonce=str(uuid4()),
        )
        before, started = self.clock(), time.monotonic()
        value = self.transport.request(self.path + "/reboot:check", query)
        self._current()
        contract.live_response(value, query, command)
        after = self.clock()
        require(0 <= time.monotonic() - started <= 10)
        require(before <= after and after < contract.timestamp(command["expires_at"]))
        observed = contract.timestamp(value["observed_at"])
        require(before - timedelta(seconds=2) <= observed <= after + timedelta(seconds=2))
        remaining = (contract.timestamp(command["expires_at"]) - observed).total_seconds()
        # Conservative local bound: all request/response latency and clock skew
        # reduce, never extend, the central deadline. Do not trust wall time alone.
        deadline = started + remaining - 2
        require(time.monotonic() < deadline)
        return deadline


def _run(fd):
    # Held root-owned ELF, not a user-supplied path or generic command executor.
    # Disable automatic kexec/soft-reboot selection explicitly. Never --force.
    return subprocess.run(
        [f"/proc/self/fd/{fd}", *contract.ARGV],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        pass_fds=(fd,),
        close_fds=True,
        cwd="/",
        env={
            "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "SYSTEMCTL_SKIP_AUTO_KEXEC": "1",
            "SYSTEMCTL_SKIP_AUTO_SOFT_REBOOT": "1",
        },
        timeout=15,
    ).returncode


def dispatch(directory, binding, key, remote, binary_sha256, reason):
    require(type(remote) is IncidentRebootRemote)
    sha(binary_sha256)
    require(type(reason) is str and 0 < len(reason) <= 500 and bool(reason.strip()))
    pid = os.getpid()
    with native.IncidentMaintenance(directory, binding, key) as producer:
        journal = producer.journal
        require(journal.state()["sequence"] in (1, 2))
        persistent_store(journal)
        with opened(contract.EXECUTABLE, directory=False) as fd:
            info = os.fstat(fd)
            require(info.st_uid == 0 and stat.S_ISREG(info.st_mode))
            identity = file_identity(info)
            require(executable_sha256(fd, 64 * 1024**2) == binary_sha256)
            # Durable local intent BEFORE central single-use consumption.
            # Lost local commit response or central response cannot be retried.
            bundle = (
                producer.arm(remote.view) if journal.state()["sequence"] == 1 else journal.bundle()
            )
            view = remote.view()
            require(view["maintenance_current"] is True)
            receipt = view["maintenance"]
            require(
                journal.state()["dispatch"]
                == dict(
                    maintenance_id=receipt["id"],
                    receipt_sha256=digest(receipt),
                    before_head=digest(bundle["records"][0]),
                )
            )
            command, ticket = remote.consume(receipt, bundle, binary_sha256, reason)
            require(native.host_snapshot(binding) == journal.state()["before"])
            os.lseek(fd, 0, os.SEEK_SET)
            require(executable_sha256(fd, 64 * 1024**2) == binary_sha256)
            require(file_identity(os.fstat(fd)) == identity)
            persistent_store(journal)
            deadline = remote.check(command, ticket)  # Current permission after every slow read.
            require(os.getpid() == pid)
            require(remote.clock() < contract.timestamp(command["expires_at"]))
            remote._current()
            journal._paths_current()
            require(time.monotonic() < deadline)
            # No ticket in argv/env/files/history/output; only current process memory.
            code = _run(fd)
            require(code == 0)
            return dict(
                command_id=command["id"],
                reboot_request_accepted=True,
                boot_transition_verified=False,
                physical_return_verified=False,
                reservation_released=False,
                credit_hold_released=False,
                execution_enabled=False,
            )


def main():
    """Explicit hardware operation; no generic argv and no ticket export."""
    import argparse
    import json

    from gpu_platform_agent.authority_relay import _read as input_read
    from gpu_platform_agent.authority_relay import read_token
    from gpu_platform_agent.incident_keys import decode_private_key
    from gpu_platform_agent.strict_json import decode_json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--deployment-id", required=True)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--systemctl-sha256", required=True)
    parser.add_argument("--server", required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--ca-file", type=Path)
    parser.add_argument("--ca-sha256")
    parser.add_argument("--connect-address")
    args = parser.parse_args()
    binding = decode_json(input_read(args.binding, 65536), "maintenance scope")
    key = decode_private_key(input_read(args.key_file, 128, private=True))
    transport = AuthorityRemote(
        "release",
        args.server,
        read_token(args.token_file),
        ca_file=args.ca_file,
        ca_sha256=args.ca_sha256,
        connect_address=args.connect_address,
    )
    remote = IncidentRebootRemote(transport, args.deployment_id, args.revision, args.key)
    print(
        json.dumps(
            dispatch(args.directory, binding, key, remote, args.systemctl_sha256, args.reason)
        )
    )


if __name__ == "__main__":
    main()
