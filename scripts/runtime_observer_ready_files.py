"""Read exact original NRI ready/plan through an already-approved RO host helper.

The plan is root-owned 0600, while ready is observer-owned 0600. Do not weaken
their modes, copy a signing key, restart the coordinator or add another mount.
This is a read adapter for the existing paired barrier, never a native owner.
"""

import copy
import inspect
import os
import re

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts.run_release_pilot_scope_operator import _unique_json


def check(value):
    if not value:
        raise ValueError("OriginalRuntimeReadyReadRejected")


class RuntimeReadyPending(ValueError):
    """A verified live nonterminal observer is not Ready; no effect was requested.

    Only the original lifecycle reader can establish this scheduling result.
    Identity/authentication, terminal, helper and file failures remain errors.
    This carries no cached readiness, authority, retry or restart permission.
    """

    def __init__(self):
        super().__init__("OriginalRuntimeReadyPending")


def _ready_or_pending(value):
    check(type(value) is dict and type(value.get("observer_ready")) is bool)
    check(value.get("terminal_observed") is False)
    if not value["observer_ready"]:
        raise RuntimeReadyPending()


def read_original_files(value):
    """Embedded read-only function; imports only existing installed packages."""
    import hashlib
    import os
    import stat
    from contextlib import ExitStack
    from pathlib import Path

    from gpu_platform_agent.nri_s1_socket_lease import S1_OBSERVER_UID, S1_POLICY, S1_SOCKET
    from gpu_platform_agent.nri_s1_socket_lease_session import (
        PLAN_NAME,
        READY_NAME,
        _validate_plan,
        _validate_ready,
    )
    from gpu_platform_agent.scoped_runc import directory_identity, file_identity, opened
    from gpu_platform_agent.strict_json import decode_json
    from gpu_platform_evidence import digest
    from gpu_platform_evidence.node_observation import uuid

    def require(condition):
        if not condition:
            raise ValueError("OriginalRuntimeReadyFilesRejected")

    require(
        type(value) is dict
        and set(value)
        == {"registered", "attempt_id", "ready_sha256", "plan_sha256", "prefix", "manifest_sha256"}
    )
    registered = value["registered"]
    source = registered["registration"]["source_id"]
    uuid(source)
    uuid(value["attempt_id"])
    require(os.geteuid() == 0)
    require(
        Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        == registered["registration"]["scope"]["boot_id"]
    )
    prefix = Path(value["prefix"])
    require(
        prefix.parent == Path("/var/lib/gpu-platform") and prefix.name.startswith("runtime-pilot-")
    )
    manifest = prefix / "manifest.json"
    require(hashlib.sha256(manifest.read_bytes()).hexdigest() == value["manifest_sha256"])
    directory = Path("/var/lib/gpu-platform/boundary-observer") / source
    with ExitStack() as stack:
        parent = stack.enter_context(opened(str(directory), directory=True))
        parent_info = os.fstat(parent)
        parent_pin = directory_identity(parent_info)
        require(
            parent_info.st_uid == S1_OBSERVER_UID and stat.S_IMODE(parent_info.st_mode) == 0o700
        )
        pins, result = {}, {}
        for name, owner in ((PLAN_NAME, 0), (READY_NAME, S1_OBSERVER_UID)):
            fd = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=parent
            )
            stack.callback(os.close, fd)
            before = os.fstat(fd)

            def content(info):
                return (
                    file_identity(info),
                    info.st_gid,
                    info.st_nlink,
                    info.st_size,
                    info.st_mtime_ns,
                    info.st_ctime_ns,
                )

            require(
                stat.S_ISREG(before.st_mode)
                and before.st_uid == owner
                and stat.S_IMODE(before.st_mode) == 0o600
                and before.st_nlink == 1
                and 0 < before.st_size <= 32768
            )
            raw = os.read(fd, 32769)
            require(len(raw) == before.st_size and not os.read(fd, 1))
            require(content(os.fstat(fd)) == content(before))
            require(content(os.stat(name, dir_fd=parent, follow_symlinks=False)) == content(before))
            pins[name] = content(before)
            result[name] = decode_json(raw, "original NRI ready/plan")
        plan, ready = result[PLAN_NAME], result[READY_NAME]
        _validate_plan(plan, registered, directory=directory, attempt_id=value["attempt_id"])
        _validate_ready(ready, registered, plan)
        require(plan["socket_path"] == str(S1_SOCKET) and plan["policy"] == S1_POLICY)
        require(digest(plan) == value["plan_sha256"] and digest(ready) == value["ready_sha256"])
        for name, expected in pins.items():
            require(content(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected)
        with opened(str(directory), directory=True) as current:
            require(directory_identity(os.fstat(current)) == parent_pin)
        require(hashlib.sha256(manifest.read_bytes()).hexdigest() == value["manifest_sha256"])
        require(
            Path("/proc/sys/kernel/random/boot_id").read_text().strip()
            == registered["registration"]["scope"]["boot_id"]
        )
        return dict(ready=ready, plan=plan)


def current_helper(h, read):
    ns, name = h["metadata"]["namespace"], h["metadata"]["name"]
    namespace = read("/api/v1/namespaces/" + ns)
    check(
        namespace["metadata"]["uid"] == h["namespace_uid"]
        and not namespace["metadata"].get("deletionTimestamp")
    )
    pod = read("/api/v1/namespaces/" + ns + "/pods/" + name)
    check(
        pod["metadata"]["uid"] == h["metadata"]["uid"]
        and not pod["metadata"].get("deletionTimestamp")
    )
    check(digest(pod["spec"]) == h["spec_sha256"] and pod["spec"]["nodeName"] == h["node"])
    owners = [o for o in pod["metadata"]["ownerReferences"] if o.get("controller") is True]
    check(
        len(owners) == 1
        and owners[0]["kind"] == "DaemonSet"
        and owners[0]["uid"] == h["controller_uid"]
    )
    containers = [c for c in pod["spec"]["containers"] if c["name"] == h["container"]]
    check(len(containers) == 1 and containers[0]["image"] == h["image"])
    c = containers[0]
    mounts = [m for m in c["volumeMounts"] if m["mountPath"] == "/host"]
    check(
        len(mounts) == 1
        and mounts[0].get("readOnly") is True
        and not mounts[0].get("subPath")
        and not mounts[0].get("subPathExpr")
    )
    volumes = [v for v in pod["spec"]["volumes"] if v["name"] == mounts[0]["name"]]
    check(len(volumes) == 1 and volumes[0]["hostPath"]["path"] == "/")
    statuses = [r for r in pod["status"]["containerStatuses"] if r["name"] == h["container"]]
    check(pod["status"]["phase"] == "Running" and len(statuses) == 1)
    status = statuses[0]
    check(
        status["ready"] is True
        and status["imageID"] == h["image_id"]
        and status["containerID"] == h["container_id"]
        and type(status["restartCount"]) is int
        and status["restartCount"] == h["restart_count"]
        and bool(status.get("state", {}).get("running"))
    )
    return canonical((h["metadata"]["uid"], h["spec_sha256"], status))


class RuntimeReadyFilesReader:
    def __init__(
        self, kubernetes, api, journal, registered, helper, prefix, manifest_sha256, *, relay=None
    ):
        check(kubernetes.subject == journal.header["expected_subject"])
        check(digest(registered) == journal.header["registration_digest"])
        check(
            type(prefix) is str
            and re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-z0-9-]{1,100}", prefix)
        )
        sha(manifest_sha256)
        self.kubernetes, self.api, self.journal = kubernetes, api, journal
        self.registered, self.helper = copy.deepcopy((registered, helper))
        check(self.helper["metadata"]["namespace"] == "gpu-operator")
        check(self.helper["container"] == "nvidia-container-toolkit-ctr")
        self.prefix, self.manifest_sha256 = prefix, manifest_sha256
        self.pin = canonical((self.registered, self.helper, prefix, manifest_sha256))
        self.code = inspect.getsource(read_original_files)
        self.pid = os.getpid()
        self.relay = relay
        self.relay_pin = id(relay)

    def _owner(self):
        check(self.pid == os.getpid())  # Before inherited journal locks or host exec.
        check(id(self.relay) == self.relay_pin)

    def read_relay(self, operation, **fields):
        self._owner()
        check(
            self.relay is not None
            and digest(self.registered) == self.journal.header["registration_digest"]
        )
        return self.relay(
            dict(
                operation=operation,
                registered=self.registered,
                attempt_id=self.journal.header["attempt_id"],
                **fields,
            )
        )

    def observe_ready(self, head):
        options = {}
        if self.relay is not None:
            options["read_receipt"] = lambda: self.read_relay("coordinator")
        return lifecycle.observe_session_ready(
            self.api,
            self.journal,
            expected_subject=self.journal.header["expected_subject"],
            expected_event_head=head,
            **options,
        )

    def _current_helper(self):
        self._owner()
        check(
            canonical((self.registered, self.helper, self.prefix, self.manifest_sha256)) == self.pin
        )
        h = self.helper
        check(h["node"] == self.journal.target["node"])
        if self.relay is not None:
            return ("host-relay", self.relay_pin)
        ns = h["metadata"]["namespace"]
        for verb in ("get", "create"):
            lifecycle._authority(
                self.api,
                self.journal.header["expected_subject"],
                verb=verb,
                resource=("", "pods"),
                namespace=ns,
                subresource="exec" if verb == "create" else None,
            )
        return current_helper(h, lambda path: self.api.request("GET", path))

    def __call__(self):
        self._owner()
        head = self.journal.snapshot()["event_head"]
        before = self.observe_ready(head)
        _ready_or_pending(before)
        result, helper_before = self._read_original(before)
        after = self.observe_ready(head)
        check(self.journal.snapshot()["event_head"] == head)
        check(self._current_helper() == helper_before)
        # A live Ready -> Pending race is scheduling, not a successful read.
        # Still reject helper/head/identity drift before classifying it.
        for name in (
            "pod_uid",
            "source_id",
            "registration_digest",
            "node_uid",
            "boot_id",
            "event_head",
        ):
            check(before[name] == after[name])
        _ready_or_pending(after)
        check(before == after)
        check(
            canonical((self.registered, self.helper, self.prefix, self.manifest_sha256)) == self.pin
        )
        return copy.deepcopy((result["ready"], result["plan"]))

    def _read_original(self, before):
        """Read-only primitive inside an original NRI before/after sandwich.

        The checked batch owns that sandwich; this primitive returns no Ready
        or native authority. Helper GET/exec rights and exact files are still
        checked here, and the caller must recheck the returned helper pin.
        """
        self._owner()
        check(
            canonical((self.registered, self.helper, self.prefix, self.manifest_sha256)) == self.pin
        )
        check(before["observer_ready"] and not before["terminal_observed"])
        helper_before = self._current_helper()
        if self.relay is not None:
            result = self.read_relay(
                "files",
                ready_sha256=before["ready_receipt_sha256"],
                plan_sha256=before["socket_plan_sha256"],
            )
            check(type(result) is dict and set(result) == {"ready", "plan"})
            check(digest(result["ready"]) == before["ready_receipt_sha256"])
            check(digest(result["plan"]) == before["socket_plan_sha256"])
            return copy.deepcopy(result), helper_before
        check(self.code == inspect.getsource(read_original_files))
        who = _unique_json(
            self.kubernetes._run(["auth", "whoami", "-o", "json"]), "ReadyReaderSubjectInvalid"
        )
        check(
            who.get("status", {}).get("userInfo", {}).get("username")
            == self.journal.header["expected_subject"]
        )
        wire = dict(
            registered=self.registered,
            attempt_id=self.journal.header["attempt_id"],
            ready_sha256=before["ready_receipt_sha256"],
            plan_sha256=before["socket_plan_sha256"],
            prefix=self.prefix,
            manifest_sha256=self.manifest_sha256,
        )
        command = (
            "import json,sys;namespace={};exec(compile("
            + repr(self.code)
            + ",'<official-original-ready-reader>','exec'),namespace);print(json.dumps(namespace['read_original_files'](json.load(sys.stdin))))"
        )
        h = self.helper
        raw = self.kubernetes._run(
            [
                "exec",
                "-i",
                "-n",
                h["metadata"]["namespace"],
                h["metadata"]["name"],
                "-c",
                h["container"],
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
                "-c",
                command,
            ],
            body=canonical(wire),
        )
        check(type(raw) is bytes and 0 < len(raw) <= 65536)
        result = _unique_json(raw, "ReadyReaderResponseInvalid")
        check(type(result) is dict and set(result) == {"ready", "plan"})
        check(
            digest(result["ready"]) == before["ready_receipt_sha256"]
            and digest(result["plan"]) == before["socket_plan_sha256"]
        )
        check(
            canonical((self.registered, self.helper, self.prefix, self.manifest_sha256)) == self.pin
        )
        return copy.deepcopy(result), helper_before
