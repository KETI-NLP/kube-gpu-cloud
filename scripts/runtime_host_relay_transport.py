"""One original binary session through an independently hosted, pinned TLS relay."""

import ipaddress
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical

from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_original_installer_startup import OriginalInstallerStartup


def require(value):
    if not value:
        raise ValueError("OriginalHostRelayTransportRejected")


def pin_file(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path)
    info = path.lstat()
    require(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and not info.st_mode & 0o077
        and info.st_nlink == 1
        and 0 < info.st_size <= 65536
    )
    return info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns, info.st_size


def validate_plan(plan):
    require(
        type(plan) is dict
        and set(plan) == {"host", "prefix", "manifest_sha256", "boot_id", "attempt_id"}
    )
    require(str(ipaddress.ip_address(plan["host"])) == plan["host"])
    require(re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", plan["prefix"]))
    require(re.fullmatch(r"[a-f0-9]{64}", plan["manifest_sha256"]))
    for field in ("attempt_id", "boot_id"):
        require(str(UUID(plan[field])) == plan[field])


def command(plan, relay):
    validate_plan(plan)
    require(
        type(relay) is dict
        and set(relay) == {"port", "hostname", "server_sha256", "ca", "certificate", "key"}
    )
    require(type(relay["port"]) is int and 0 < relay["port"] < 65536)
    require(re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,251}[a-z0-9]", relay["hostname"]))
    require(re.fullmatch(r"[a-f0-9]{64}", relay["server_sha256"]))
    files = tuple(pin_file(relay[k]) for k in ("ca", "certificate", "key"))
    program = Path(__file__).with_name("runtime_host_relay_client.py")
    options = {
        "address": plan["host"],
        "attempt": plan["attempt_id"],
        "boot": plan["boot_id"],
        **relay,
    }
    argv = [sys.executable, "-I", "-B", str(program)]
    for key, value in options.items():
        argv.extend(("--" + key.replace("_", "-"), str(value)))
    return tuple(argv), files


class OriginalHostRelayTransport:
    def __init__(self, plan, relay, check_current, directory):
        self.plan, self.relay = dict(plan), dict(relay)
        self.check_current = check_current
        self.policy = command(self.plan, self.relay)
        self.directory = create_directory(Path(directory))
        self.directory_pin = directory_pin(self.directory)
        self.attempted = False
        self.child = None

    def current(self):
        current_directory(self.directory, self.directory_pin)
        require(command(self.plan, self.relay) == self.policy)
        require(self.check_current() is True)
        require(command(self.plan, self.relay) == self.policy)

    def launch_once(self, fresh_identity, expected, *, timeout=30):
        self.current()
        require(not self.attempted and self.child is None)
        require(all(expected[k] == self.plan[k] for k in ("boot_id", "attempt_id")))
        self.attempted = True
        attempt = UUID(self.plan["attempt_id"]).hex
        _write_new(
            self.directory / "launch-intent.json",
            canonical(
                {
                    "attempt_id": self.plan["attempt_id"],
                    "boot_id": self.plan["boot_id"],
                    "remote_session": self.plan["prefix"] + "/state/service-control-" + attempt,
                    "server_sha256": self.relay["server_sha256"],
                    "automatic_retry": False,
                    "credentials_recorded": False,
                }
            ),
            0o600,
        )
        journal = os.open(self.directory, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(journal)
        finally:
            os.close(journal)
        path = self.directory / "relay.private.log"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            self.child = subprocess.Popen(
                self.policy[0],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=fd,
                bufsize=0,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            )
        finally:
            os.close(fd)
        return OriginalInstallerStartup(
            self.child,
            fresh_identity,
            expected,
            timeout=timeout,
            credential_stage="/run/gp-original-ssh-stage-" + attempt,
            before_send=self.current,
        )
