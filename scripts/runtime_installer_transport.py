"""Launch ONCE on the exact approved holder, directly in the owning caller.

No Pod creation, credential issuance, privilege/egress expansion, native owner
discovery, retry, automatic termination or physical/accounting authority.
The caller retains this object and its original child through checked closure.
"""

import copy
import ipaddress
import os
import re
import subprocess
import threading
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_original_installer_startup import LAUNCHER, OriginalInstallerStartup


def check(value):
    if not value:
        raise ValueError("OriginalInstallerTransportRejected")


CALICO = "cni.projectcalico.org/"
CALICO_STATUS = frozenset(CALICO + name for name in ("containerID", "podIP", "podIPs"))


def holder_metadata(expected, current):
    """Declared metadata stays exact; only Calico's three status fields may arrive.

    These are NOT CNI input/permission, native identity, or allocation authority.
    Validate against current PodStatus. The transport retains their first full
    Running snapshot and rejects disappearance/change thereafter. No wildcard
    annotation allowance, metadata rewrite, process or owner adoption.
    """
    check(current["metadata"].get("labels", {}) == expected["metadata"].get("labels", {}))
    before = expected["metadata"].get("annotations", {})
    after = current["metadata"].get("annotations", {})
    check(type(before) is dict and type(after) is dict)
    check(all(type(k) is str and type(v) is str for a in (before, after) for k, v in a.items()))
    check(all(after.get(k) == v for k, v in before.items()))
    check(set(after) - set(before) <= CALICO_STATUS)
    network = {k: v for k, v in after.items() if k in CALICO_STATUS}
    if not network:
        return None
    check(set(network) == CALICO_STATUS)
    check(re.fullmatch(r"[a-f0-9]{64}", network[CALICO + "containerID"]) is not None)
    raw = network[CALICO + "podIPs"]
    check(0 < len(raw) <= 128)
    values = raw.split(",")
    check(1 <= len(values) <= 2 and network[CALICO + "podIP"] == values[0])
    addresses = []
    for value in values:
        try:
            address = ipaddress.ip_interface(value)
        except ValueError:
            raise ValueError("OriginalInstallerTransportRejected") from None
        check(
            str(address) == value
            and address.network.prefixlen == address.max_prefixlen
            and (address.version == 4 or address.ip.scope_id is None)
            and not any(
                (
                    address.ip.is_unspecified,
                    address.ip.is_multicast,
                    address.ip.is_loopback,
                    address.ip.is_link_local,
                )
            )
        )
        addresses.append(address)
    check(len({a.version for a in addresses}) == len(addresses))
    ips = [str(a.ip) for a in addresses]
    status = current["status"]
    check(status.get("podIP") == ips[0] and status.get("podIPs") == [{"ip": ip} for ip in ips])
    return canonical(dict(annotations=network, pod_ips=ips))


def credential_stage_path(pod, *, _planning=False):
    """Exact private Memory mount request, not host tmpfs or execution proof."""
    spec = pod["spec"]
    check(len(spec["containers"]) == 1 and spec["containers"][0]["name"] == "installer")
    check(not spec.get("initContainers") and not spec.get("ephemeralContainers"))
    volumes = spec["volumes"]
    check(type(volumes) is list and len({v["name"] for v in volumes}) == len(volumes))
    stage = [v for v in volumes if v["name"] == "stage"]
    check(len(stage) == 1 and set(stage[0]) == {"name", "emptyDir"})
    directory = stage[0]["emptyDir"]
    check(type(directory) is dict and set(directory) <= {"medium", "sizeLimit"})
    check(directory.get("sizeLimit") == "256Mi")
    check(
        directory.get("medium", "") in ("", "Memory")
        if _planning
        else directory.get("medium") == "Memory"
    )
    mounts = spec["containers"][0]["volumeMounts"]
    check(type(mounts) is list and len({m["name"] for m in mounts}) == len(mounts))
    paths = [m["mountPath"] for m in mounts]
    check(all(type(p) is str for p in paths) and len(set(paths)) == len(paths))
    selected = [m for m in mounts if m["name"] == "stage"]
    check(len(selected) == 1 and set(selected[0]) <= {"name", "mountPath", "readOnly"})
    check(selected[0].get("readOnly", False) is False)
    path = selected[0]["mountPath"]
    check(re.fullmatch(r"/host/var/lib/gpu-platform/runtime-first-stage-[a-z0-9-]{1,100}", path))
    check(not any(p.startswith(path + "/") for p in paths))
    return path.removeprefix("/host")


def plan_credential_stage(pod):
    """Before Pod creation only: change one existing stage's medium, no new mounts."""
    result = copy.deepcopy(pod)
    credential_stage_path(result, _planning=True)
    next(v for v in result["spec"]["volumes"] if v["name"] == "stage")["emptyDir"]["medium"] = (
        "Memory"
    )
    credential_stage_path(result)
    return result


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
        self.directory = create_directory(Path(directory))
        self.evidence_pin = directory_pin(self.directory)
        self.child = self.startup = None
        self.attempted = False
        self.network_pin: bytes | None = None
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
            str(self.directory),
            self.evidence_pin,
        )

    def _owner(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        check(self.pin == self._policy())
        current_directory(self.directory, self.evidence_pin)

    def current(self):
        self._owner()
        row = self.read_current()
        self._owner()
        expected = self.holder["object"]
        meta = row["metadata"]
        check(meta["uid"] == self.holder["uid"] and not meta.get("deletionTimestamp"))
        check(all(meta[k] == expected["metadata"][k] for k in ("name", "namespace")))
        network = holder_metadata(expected, row)
        check(self.network_pin is None or network == self.network_pin)
        check(row["spec"] == expected["spec"])
        status = row["status"]
        check(status["phase"] == "Running" and len(status["containerStatuses"]) == 1)
        container = status["containerStatuses"][0]
        check(container["name"] == "installer" and container["ready"] is True)
        check(type(container["restartCount"]) is int and container["restartCount"] == 0)
        check(set(container["state"]) == {"running"} and bool(container["state"]["running"]))
        check(container["imageID"] == self.holder["image_id"])
        if self.read_gpu_runtime_class is not None:
            from scripts.runtime_installer_gpu_access import native_readback

            native_readback(row, self.read_gpu_runtime_class())
            self._owner()
        # Only a fully checked Running/Ready holder can establish this pin.
        # A failed access/current read never relaxes declared metadata or spec.
        if network is not None:
            self.network_pin = network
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
        stage = credential_stage_path(self.holder["object"])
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
        def before_send():
            self.current()
            check(credential_stage_path(self.holder["object"]) == stage)
            check(self.check_exec() is True)
            self._owner()
            self.current()

        self.startup = OriginalInstallerStartup(
            self.child,
            fresh_identity,
            expected,
            timeout=timeout,
            credential_stage=stage,
            before_send=before_send,
        )
        return self.startup
