"""Original installer over existing OpenSSH, not a kubelet exec or new daemon.

Explicit operator-selected SSH identity/host key only. No SSH password prompt,
agent/proxy/forwarding/multiplexing, reconnect, process adoption or authority.
Actual GPU-free kubelet restart acceptance is required separately.
"""

import ast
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
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical

from scripts import runtime_native_child_envelope as native_envelope
from scripts import runtime_retained_installer_stream as retained
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_original_installer_startup import LAUNCHER, OriginalInstallerStartup
from scripts.runtime_sudo_authentication import SudoAuthentication, markers

_spawn = subprocess.Popen


def control_terminal_footer(directory):
    """Reuse the bounded inspector after relay; no remote install or authority."""
    from scripts import inspect_retained_installer_stream as inspector

    tree = ast.parse(inspect.getsource(inspector))
    imports = [
        n
        for n in tree.body
        if isinstance(n, ast.ImportFrom) and n.module == "scripts.runtime_retained_installer_stream"
    ]
    check(len(imports) == 1)
    tree.body.remove(imports[0])
    source = ast.unparse(tree)
    return (
        "\ninspection_namespace={k:globals()[k] for k in ('MAX_RECORDS','MAX_REPLY','MAX_TOTAL','STREAM_PROFILE','encoded','pin')}"
        "\ninspection_namespace.update(__name__='embedded_retained_inspection',__package__='embedded')"
        "\nexec(" + repr(source) + ",inspection_namespace)"
        "\nprint(json.dumps(dict(event='RetainedControlTerminal',inspection=inspection_namespace['inspect']("
        + repr(directory)
        + "))),flush=True)\n"
    )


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


def command(plan, *, sudo_token=None, purpose="native"):
    check(purpose in {"native", "kubelet-control"})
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
    authentication = ""
    sudo = ["/usr/bin/sudo", "-n", "--"] if plan["sudo"] else []
    if sudo_token is not None:
        check(plan["sudo"])
        prompt, _ = markers(sudo_token)
        sudo = ["/usr/bin/sudo", "-k", "-S", "-p", prompt.decode(), "--"]
        authentication = ",authentication_token=" + repr(sudo_token)
    code = inspect.getsource(retained) + (
        "\nraise SystemExit(remote_main(json.loads(sys.argv[1]),sys.argv[2]" + authentication + "))"
    )
    # Root SSH starts with the host's envelope, unlike the old bounded Pod.
    # Reduce only the newly-created native child BEFORE private input is read;
    # the retained wrapper and GPU-free control purpose are not changed.
    launcher = inspect.getsource(native_envelope) + "\nprepare()\n" + LAUNCHER
    if purpose == "kubelet-control":
        from scripts import runtime_kubelet_control_peer as control

        launcher = (
            inspect.getsource(control)
            + "\nmain("
            + repr(config["session"] + "-kubelet-signal")
            + ")\n"
        )
        code = (
            inspect.getsource(retained)
            + (
                "\ncontrol_status=remote_main(json.loads(sys.argv[1]),sys.argv[2]"
                + authentication
                + ")"
                "\nif control_status: raise SystemExit(control_status)"
            )
            + control_terminal_footer(config["session"])
        )
    remote = sudo + [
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
        launcher,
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
    def __init__(
        self, plan, check_current, directory, *, sudo_password_reader=None, purpose="native"
    ):
        check(callable(check_current))
        check(sudo_password_reader is None or callable(sudo_password_reader))
        self.plan = copy.deepcopy(plan)
        self.sudo_password_reader = sudo_password_reader
        self.sudo_token = None if sudo_password_reader is None else uuid4().hex
        self.purpose = purpose
        self.argv, self.remote, self.files = command(
            self.plan, sudo_token=self.sudo_token, purpose=self.purpose
        )
        self.check_current = check_current
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.directory = create_directory(Path(directory))
        self.evidence_pin = directory_pin(self.directory)
        self.child = self.startup = None
        self.authentication = None
        self.startup_inputs = None
        self.authentication_policy = None
        self.attempted = False
        self.policy = (
            canonical(self.plan),
            self.argv,
            canonical(self.remote),
            self.files,
            id(check_current),
            str(self.directory),
            self.evidence_pin,
            self.sudo_token,
            id(self.sudo_password_reader),
            self.purpose,
        )

    def current(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        argv, remote, files = command(self.plan, sudo_token=self.sudo_token, purpose=self.purpose)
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
                self.sudo_token,
                id(self.sudo_password_reader),
                self.purpose,
            )
        )
        current_directory(self.directory, self.evidence_pin)
        check(self.check_current() is True)  # Current operator/UID/boot/SSH/sudo authorization.
        argv, remote, files = command(self.plan, sudo_token=self.sudo_token, purpose=self.purpose)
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
                self.sudo_token,
                id(self.sudo_password_reader),
                self.purpose,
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
                    interactive_sudo=self.sudo_token is not None,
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
                stderr=error_fd if self.sudo_token is None else subprocess.PIPE,
                bufsize=0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        finally:
            os.close(error_fd)
        self.startup_inputs = (fresh_identity, copy.deepcopy(expected), timeout)
        if self.sudo_token is not None:
            self.authentication = SudoAuthentication(
                self.child, self.sudo_token, self.sudo_password_reader, self._authentication_current
            )
            self.authentication_policy = self._authentication_policy()
            return self.finish_authentication(timeout=timeout)
        return self._startup()

    def _authentication_policy(self):
        if self.startup_inputs is None or self.child is None:
            raise ValueError("OriginalSSHInstallerTransportRejected")
        fresh_identity, expected, timeout = self.startup_inputs
        return (
            id(self.authentication),
            id(self.child),
            self.child.pid,
            id(fresh_identity),
            canonical(expected),
            timeout,
        )

    def _authentication_current(self):
        self.current()
        check(self.authentication_policy == self._authentication_policy())
        return True

    def finish_authentication(self, *, timeout=30):
        """Observe the SAME pending authentication after timeout, never launch."""
        authentication = self.authentication
        if authentication is None or self.startup is not None:
            raise ValueError("OriginalSSHInstallerTransportRejected")
        self._authentication_current()
        authentication.poll(timeout=timeout)
        self._authentication_current()
        return self._startup()

    def _startup(self):
        if self.startup_inputs is None:
            raise ValueError("OriginalSSHInstallerTransportRejected")
        fresh_identity, expected, timeout = self.startup_inputs
        if self.purpose == "kubelet-control":
            from scripts.runtime_kubelet_control_session import KubeletControlSession

            self.startup = KubeletControlSession(self.child, self.current, timeout=timeout)
            return self.startup
        self.startup = OriginalInstallerStartup(
            self.child,
            fresh_identity,
            expected,
            timeout=timeout,
            credential_stage=self.remote["stage"],
            before_send=self.current,
        )
        return self.startup
