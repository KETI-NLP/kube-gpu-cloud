"""Original installer over existing OpenSSH, not a kubelet exec or new daemon.

Explicit operator-selected SSH identity/host key only. No password prompt,
agent/proxy/forwarding/multiplexing, reconnect, process adoption or authority.
Actual GPU-free kubelet restart acceptance is required separately.
"""

import copy
import hashlib
import inspect
import ipaddress
import json
import os
import re
import shlex
import stat
import subprocess
import threading
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical

from scripts import runtime_retained_installer_stream as retained
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_original_installer_startup import LAUNCHER, OriginalInstallerStartup

_spawn = subprocess.Popen


def check(value):
    if not value:
        raise ValueError("OriginalSSHInstallerTransportRejected")


def file_pin(path, *, private):
    path = Path(path)
    check(path.is_absolute() and path.resolve() == path and ".." not in path.parts)
    info = path.lstat()
    check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    check(info.st_uid == os.geteuid() and not info.st_mode & (0o077 if private else 0o022))
    return info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_size, info.st_mtime_ns


def command(plan):
    check(
        type(plan) is dict
        and set(plan)
        == {
            "host",
            "port",
            "user",
            "sudo",
            "identity_file",
            "known_hosts_file",
            "ssh_binary",
            "ssh_sha256",
            "prefix",
            "manifest_sha256",
            "boot_id",
            "attempt_id",
        }
    )
    address = ipaddress.ip_address(plan["host"])
    check(str(address) == plan["host"] and not address.is_unspecified and not address.is_multicast)
    check(type(plan["port"]) is int and 0 < plan["port"] <= 65535)
    check(re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", plan["user"]) is not None)
    check(type(plan["sudo"]) is bool and (plan["user"] == "root") is (not plan["sudo"]))
    for field in ("boot_id", "attempt_id"):
        check(str(UUID(plan[field])) == plan[field])
    for field in ("ssh_sha256", "manifest_sha256"):
        check(re.fullmatch(r"[a-f0-9]{64}", plan[field]) is not None)
    check(
        re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-z0-9-]{1,100}", plan["prefix"])
        is not None
    )
    binary = Path(plan["ssh_binary"])
    check(binary.is_absolute() and binary.resolve() == binary and binary.name == "ssh")
    info = binary.lstat()
    check(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
    check(hashlib.sha256(binary.read_bytes()).hexdigest() == plan["ssh_sha256"])
    key_pin = file_pin(plan["identity_file"], private=True)
    host_pin = (
        *file_pin(plan["known_hosts_file"], private=False),
        hashlib.sha256(Path(plan["known_hosts_file"]).read_bytes()).hexdigest(),
    )
    suffix = UUID(plan["attempt_id"]).hex
    config = dict(
        boot_id=plan["boot_id"],
        prefix=plan["prefix"],
        manifest_sha256=plan["manifest_sha256"],
        session=plan["prefix"] + "/state/ssh-control-" + suffix,
        stage="/run/gp-original-ssh-stage-" + suffix,
    )
    code = (
        inspect.getsource(retained)
        + "\nraise SystemExit(remote_main(json.loads(sys.argv[1]),sys.argv[2]))"
    )
    remote = (["/usr/bin/sudo", "-n", "--"] if plan["sudo"] else []) + [
        "/usr/bin/env",
        "-i",
        "PATH=/usr/bin:/bin",
        "LANG=C.UTF-8",
        plan["prefix"] + "/python/bin/python",
        "-I",
        "-B",
        "-u",
        "-c",
        code,
        json.dumps(config, sort_keys=True),
        LAUNCHER,
    ]
    options = [
        "BatchMode=yes",
        "IdentitiesOnly=yes",
        "StrictHostKeyChecking=yes",
        "PasswordAuthentication=no",
        "KbdInteractiveAuthentication=no",
        "NumberOfPasswordPrompts=0",
        "ConnectionAttempts=1",
        "ConnectTimeout=10",
        "ServerAliveInterval=5",
        "ServerAliveCountMax=3",
        "ControlMaster=no",
        "ControlPath=none",
        "ProxyCommand=none",
        "ProxyJump=none",
        "ClearAllForwardings=yes",
        "ForwardAgent=no",
        "ForwardX11=no",
        "RequestTTY=no",
        "PermitLocalCommand=no",
        "EscapeChar=none",
        "LogLevel=ERROR",
        "GlobalKnownHostsFile=/dev/null",
        "UserKnownHostsFile=" + plan["known_hosts_file"],
    ]
    argv = [
        str(binary),
        "-F",
        "/dev/null",
        "-T",
        "-i",
        plan["identity_file"],
        "-p",
        str(plan["port"]),
        "-l",
        plan["user"],
    ]
    for option in options:
        argv += ["-o", option]
    argv += ["--", plan["host"], shlex.join(remote)]
    return tuple(argv), config, (key_pin, host_pin)


class OriginalSSHInstallerTransport:
    def __init__(self, plan, check_current, directory):
        check(callable(check_current))
        self.plan = copy.deepcopy(plan)
        self.argv, self.remote, self.files = command(self.plan)
        self.check_current = check_current
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.directory = create_directory(Path(directory))
        self.evidence_pin = directory_pin(self.directory)
        self.child = self.startup = None
        self.attempted = False
        self.policy = (
            canonical(self.plan),
            self.argv,
            canonical(self.remote),
            self.files,
            id(check_current),
            str(self.directory),
            self.evidence_pin,
        )

    def current(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        argv, remote, files = command(self.plan)
        check(
            self.argv == argv
            and canonical(self.remote) == canonical(remote)
            and self.files == files
        )
        check(
            self.policy
            == (
                canonical(self.plan),
                argv,
                canonical(remote),
                files,
                id(self.check_current),
                str(self.directory),
                self.evidence_pin,
            )
        )
        current_directory(self.directory, self.evidence_pin)
        check(self.check_current() is True)  # Current operator/UID/boot/SSH/sudo authorization.
        argv, remote, files = command(self.plan)
        check(
            self.argv == argv
            and canonical(self.remote) == canonical(remote)
            and self.files == files
        )
        check(
            self.policy
            == (
                canonical(self.plan),
                argv,
                canonical(remote),
                files,
                id(self.check_current),
                str(self.directory),
                self.evidence_pin,
            )
        )

    def launch_once(self, fresh_identity, expected, *, timeout=30):
        self.current()
        check(not self.attempted and self.child is None)
        check(
            type(expected) is dict
            and set(expected)
            == {
                "cluster_uid",
                "node_uid",
                "boot_id",
                "namespace",
                "namespace_uid",
                "executor_subject",
                "attempt_id",
            }
        )
        for key in ("cluster_uid", "node_uid", "boot_id", "namespace_uid", "attempt_id"):
            check(str(UUID(expected[key])) == expected[key])
        check(callable(fresh_identity) and type(timeout) in (int, float) and 0 < timeout <= 60)
        check(
            expected["boot_id"] == self.plan["boot_id"]
            and expected["attempt_id"] == self.plan["attempt_id"]
        )
        self.attempted = True
        _write_new(
            self.directory / "launch-intent.json",
            canonical(
                dict(
                    attempt_id=self.plan["attempt_id"],
                    boot_id=self.plan["boot_id"],
                    remote_session=self.remote["session"],
                    automatic_retry=False,
                    credentials_recorded=False,
                    kubelet_restart_acceptance_claimed=False,
                )
            ),
            0o600,
        )
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        error_fd = os.open(
            self.directory / "stderr.private.log",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
        )
        try:
            self.child = _spawn(
                self.argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=error_fd,
                bufsize=0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        finally:
            os.close(error_fd)
        self.startup = OriginalInstallerStartup(
            self.child,
            fresh_identity,
            expected,
            timeout=timeout,
            credential_stage=self.remote["stage"],
            before_send=self.current,
        )
        return self.startup
