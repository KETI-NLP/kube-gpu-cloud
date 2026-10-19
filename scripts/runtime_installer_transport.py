"""Launch ONCE on the exact approved holder, directly in the owning caller.

No Pod creation, credential issuance, privilege/egress expansion, native owner
discovery, retry, automatic termination or physical/accounting authority.
The caller retains this object and its original child through checked closure.
"""

import copy
import os
import re
import subprocess
import threading
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from scripts.release_pilot_kubernetes_bundle import _private_output_directory, _write_new
from scripts.runtime_original_installer_startup import LAUNCHER, OriginalInstallerStartup


def check(value):
    if not value:
        raise ValueError("OriginalInstallerTransportRejected")


class OriginalInstallerTransport:
    def __init__(
        self,
        base,
        pass_fds,
        holder,
        read_current,
        check_exec,
        prefix,
        directory,
        *,
        read_gpu_runtime_class=None,
    ):
        check(type(base) is tuple and base and all(type(v) is str and v for v in base))
        check(type(pass_fds) is tuple and all(type(fd) is int and fd >= 0 for fd in pass_fds))
        check(callable(read_current) and callable(check_exec))
        check(type(holder) is dict and set(holder) == {"uid", "object", "image_id"})
        uuid(holder["uid"])
        check(type(holder["image_id"]) is str and 0 < len(holder["image_id"]) <= 1024)
        pod = holder["object"]
        check(pod["kind"] == "Pod" and pod["apiVersion"] == "v1")
        check(len(pod["spec"]["containers"]) == 1)
        check(pod["spec"]["containers"][0]["name"] == "installer")
        from scripts.runtime_installer_gpu_access import selected

        check(callable(read_gpu_runtime_class) if selected(pod) else read_gpu_runtime_class is None)
        self.read_gpu_runtime_class = read_gpu_runtime_class
        check(
            type(prefix) is str
            and re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-z0-9-]{1,100}", prefix)
        )
        self.base, self.pass_fds = base, pass_fds
        self.holder = copy.deepcopy(holder)
        self.read_current, self.check_exec, self.prefix = read_current, check_exec, prefix
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.directory = _private_output_directory(Path(directory))
        self.child = self.startup = None
        self.attempted = False
        self.pin = self._policy()
        _write_new(self.directory / "holder.json", canonical(self.holder), 0o600)

    def _policy(self):
        return (
            self.base,
            self.pass_fds,
            canonical(self.holder),
            id(self.read_current),
            id(self.check_exec),
            self.prefix,
            id(self.read_gpu_runtime_class),
        )

    def _owner(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        check(self.pin == self._policy())

    def current(self):
        self._owner()
        row = self.read_current()
        self._owner()
        expected = self.holder["object"]
        meta = row["metadata"]
        check(meta["uid"] == self.holder["uid"] and not meta.get("deletionTimestamp"))
        check(all(meta[k] == expected["metadata"][k] for k in ("name", "namespace")))
        check(
            all(
                meta.get(k, {}) == expected["metadata"].get(k, {})
                for k in ("labels", "annotations")
            )
        )
        check(row["spec"] == expected["spec"])
        status = row["status"]
        check(status["phase"] == "Running" and len(status["containerStatuses"]) == 1)
        container = status["containerStatuses"][0]
        check(container["name"] == "installer" and container["ready"] is True)
        check(type(container["restartCount"]) is int and container["restartCount"] == 0)
        check(set(container["state"]) == {"running"} and bool(container["state"]["running"]))
        check(container["imageID"] == self.holder["image_id"])
        if self.read_gpu_runtime_class is not None:
            from scripts.runtime_installer_gpu_access import readback

            readback(row, self.read_gpu_runtime_class())
            self._owner()
        return row

    def launch_once(self, fresh_identity, expected, *, timeout=30):
        self._owner()
        check(not self.attempted and self.child is None)
        expected = copy.deepcopy(expected)
        check(callable(fresh_identity) and type(timeout) in (int, float) and 0 < timeout <= 60)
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
            uuid(expected[key])
        self.current()
        check(self.check_exec() is True)  # current subject and pods/exec permission
        self._owner()
        self.current()  # UID/spec/restart race across access review
        meta = self.holder["object"]["metadata"]
        argv = (
            *self.base,
            "exec",
            "-i",
            "-n",
            meta["namespace"],
            meta["name"],
            "-c",
            "installer",
            "--",
            "env",
            "-u",
            "LD_PRELOAD",
            "-u",
            "LD_LIBRARY_PATH",
            "-u",
            "LD_AUDIT",
            "chroot",
            "/host",
            self.prefix + "/python/bin/python",
            "-I",
            "-B",
            "-u",
            "-c",
            LAUNCHER,
        )
        # Poison the durable operation BEFORE Popen; no adoption after restart.
        self.attempted = True
        _write_new(
            self.directory / "launch-intent.json",
            canonical(
                dict(
                    holder_uid=self.holder["uid"],
                    holder_sha256=digest(self.holder),
                    automatic_retry=False,
                    credentials_recorded=False,
                )
            ),
            0o600,
        )
        directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        error_fd = os.open(
            self.directory / "stderr.private.log",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
        )
        try:
            self.child = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=error_fd,
                pass_fds=self.pass_fds,
                bufsize=0,
            )
        finally:
            os.close(error_fd)
        # Store original child before adapter validation; rejection must not
        # orphan/terminate it or permit a second launch.
        self.startup = OriginalInstallerStartup(
            self.child, fresh_identity, expected, timeout=timeout
        )
        return self.startup
