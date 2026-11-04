"""Prospective signed own-context probe tied to the retained kernel transition."""

import os
import stat
import subprocess
import sys
from pathlib import Path
from uuid import UUID, uuid4

from gpu_platform_contracts.serving_incidents import DRIVER_SOURCE_READ_PROFILE
from gpu_platform_evidence import canonical
from gpu_platform_evidence import incident_driver as contract
from gpu_platform_evidence.node_observation import public_key, require

from gpu_platform_agent import incident_maintenance as native
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.incident_keys import decode_private_key
from gpu_platform_agent.incident_reboot import filesystem_type, persistent_store
from gpu_platform_agent.runtime_gpu_driver import _library_sha256
from gpu_platform_agent.scoped_runc import file_identity, opened
from gpu_platform_agent.strict_json import decode_json


class DriverProbeRemote:
    def __init__(self, transport, deployment_id, *, source_read=False):
        require(type(transport) is AuthorityRemote and transport.kind == "release")
        require(type(source_read) is bool)
        self.transport = transport
        self.source_read = source_read
        self.path = (
            f"/internal/v1/incident-driver-inputs/{UUID(str(deployment_id))}"
            if source_read
            else f"/api/v1/user-serving-deployments/{UUID(str(deployment_id))}/incident/driver-probe"
        )
        self.pin = self.current_pin()

    def current_pin(self):
        t = self.transport
        return (
            t,
            t.server,
            t.kind,
            t.token,
            t.connect_address,
            t.http,
            self.path,
            self.source_read,
            os.getpid(),
        )

    def view(self):
        require(self.current_pin() == self.pin)
        value = self.transport.request(self.path)
        require(self.current_pin() == self.pin)
        if self.source_read:
            require(value["profile"] == DRIVER_SOURCE_READ_PROFILE and len(value["inputs"]) == 1)
        return value


def selected(view, node_uid, library, library_sha256):
    nodes = [row for row in view["inputs"] if row["scope"]["node_uid"] == str(node_uid)]
    require(len(nodes) == 1)
    node = nodes[0]
    binding = {**node["scope"], "library": library, "library_sha256": library_sha256}
    contract.scope(binding)
    return binding, node


def run_child(fd, binding, node):
    # No private source key/operator credential in argv/env/input or inherited FD.
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-m", "gpu_platform_agent.incident_cuda_probe", str(fd)],
        input=canonical(
            dict(
                binding=binding,
                maintenance_scope=node["maintenance_scope"],
                host=node["host"],
                parent_pid=os.getpid(),
            )
        ),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        pass_fds=(fd,),
        close_fds=True,
        timeout=45,
        cwd="/",
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    require(result.returncode == 0 and 0 < len(result.stdout) <= contract.MAX_BYTES)
    return contract.result(decode_json(result.stdout, "driver probe result"), binding)


def device_access(binding):
    """Check this process's actual device access, not host visibility or CAPs.

    A host mount/PID namespace does not move a helper out of its device cgroup.
    Only open/close our own FDs; no IOCTL, CUDA call, permission or cgroup change.
    Success is a precondition, never evidence of physical return or readmission.
    """
    devices = [("nvidiactl", 195, 255), ("nvidia-uvm", None, 0)] + [
        ("nvidia" + str(row["minor"]), row["major"], row["minor"]) for row in binding["devices"]
    ]
    try:
        with opened("/dev", directory=True) as root:
            directory = os.fstat(root)
            require(stat.S_ISDIR(directory.st_mode) and directory.st_uid == 0)
            require(not directory.st_mode & 0o022)
            for name, major, minor in devices:
                fd = os.open(
                    name,
                    os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC,
                    dir_fd=root,
                )
                try:
                    info = os.fstat(fd)
                    require(stat.S_ISCHR(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1)
                    require(major is None or os.major(info.st_rdev) == major)
                    require(os.minor(info.st_rdev) == minor)
                    require(
                        file_identity(os.stat(name, dir_fd=root, follow_symlinks=False))
                        == file_identity(info)
                        == file_identity(os.fstat(fd))
                    )
                finally:
                    os.close(fd)
    except (OSError, ValueError):
        raise ValueError("IncidentDriverDeviceAccessUnavailable") from None


def probe(directory, binding, key, remote, *, create=False):
    require(type(remote) is DriverProbeRemote)
    require(public_key(key) == binding["public_key"])
    pid = os.getpid()
    with_context = SignedDispatchJournal(directory, binding, key, contract=contract, create=create)
    try:
        journal = with_context
        state = journal.state()
        if state["sequence"] == 2:
            return journal.bundle()  # Historical replay, never another CUDA operation.
        require(state["sequence"] == 0)  # Durable unresolved intent NEVER retries.
        persistent_store(journal)
        view = remote.view()
        expected, node = selected(
            view, binding["node_uid"], binding["library"], binding["library_sha256"]
        )
        require(expected == binding)
        require(native.host_snapshot(node["maintenance_scope"]) == node["host"])
        with opened(binding["library"], directory=False) as fd:
            identity = file_identity(os.fstat(fd))
            require(_library_sha256(fd) == binding["library_sha256"])
            require(remote.view() == view)
            device_access(binding)  # Reject confinement BEFORE the durable CUDA dispatch.
            journal.append("DriverProbeDispatch", payload=dict(nonce=str(uuid4())))
            require(os.getpid() == pid)
            value = run_child(fd, binding, node)
            require(os.getpid() == pid)
            require(native.host_snapshot(node["maintenance_scope"]) == node["host"])
            os.lseek(fd, 0, os.SEEK_SET)
            require(_library_sha256(fd) == binding["library_sha256"])
            require(file_identity(os.fstat(fd)) == identity)
            persistent_store(journal)
            require(remote.view() == view)  # New auth/source/plan check AFTER CUDA cleanup.
            journal.append("DriverProbeCompleted", payload=value)
            return journal.bundle()
    finally:
        with_context.close()


def read_key(path, *, persistent):
    from gpu_platform_agent.authority_relay import _read

    if persistent:
        require(Path(path).is_absolute() and Path(path).is_relative_to("/var/lib/gpu-platform"))
        with opened(str(path), directory=False) as fd:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1)
            require(
                not info.st_mode & 0o077 and filesystem_type(fd) in {0xEF53, 0x58465342, 0x9123683E}
            )
            raw = os.read(fd, 129)
            require(0 < len(raw) <= 128 and file_identity(os.fstat(fd)) == file_identity(info))
    else:
        raw = _read(path, 128, private=True)
    return decode_private_key(raw)


def main():
    import argparse

    from gpu_platform_agent.authority_relay import _read, read_token
    from gpu_platform_agent.node_journal import write_new

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "run", "status"))
    for name in ("directory", "binding", "key-file", "output", "token-file", "ca-file"):
        parser.add_argument("--" + name, type=Path, required=name == "output")
    for name in (
        "server",
        "deployment-id",
        "node-uid",
        "library",
        "library-sha256",
        "ca-sha256",
        "connect-address",
    ):
        parser.add_argument("--" + name)
    parser.add_argument("--create", action="store_true")
    parser.add_argument(
        "--source-read",
        action="store_true",
        help="Use only the current release source bearer and delegated own-node inputs.",
    )
    args = parser.parse_args()
    require(args.output.is_absolute() and (not args.create or args.stage == "run"))
    remote = None
    if args.stage != "status":
        require(
            args.server is not None
            and args.token_file is not None
            and args.deployment_id is not None
        )
        remote = DriverProbeRemote(
            AuthorityRemote(
                "release",
                args.server,
                read_token(args.token_file),
                ca_file=args.ca_file,
                ca_sha256=args.ca_sha256,
                connect_address=args.connect_address,
            ),
            args.deployment_id,
            source_read=args.source_read,
        )
    if args.stage == "plan":
        require(remote is not None and args.node_uid is not None)
        assert remote is not None
        value, _ = selected(remote.view(), args.node_uid, args.library, args.library_sha256)
    else:
        require(
            args.binding is not None and args.directory is not None and args.key_file is not None
        )
        binding = decode_json(_read(args.binding, contract.MAX_BYTES), "driver probe binding")
        key = read_key(args.key_file, persistent=args.stage == "run")
        if args.stage == "run":
            require(remote is not None)
            value = probe(args.directory, binding, key, remote, create=args.create)
        else:
            journal = SignedDispatchJournal(args.directory, binding, key, contract=contract)
            try:
                value = journal.bundle()
            finally:
                journal.close()
    write_new(args.output, canonical(value))


if __name__ == "__main__":
    main()
