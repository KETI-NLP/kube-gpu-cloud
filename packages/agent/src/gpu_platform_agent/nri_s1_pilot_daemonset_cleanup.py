"""DaemonSet Pod/CRI/source-retention checks; never proves GPU release."""

import hashlib
import os
import stat
from pathlib import Path

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_pilot_job_cleanup import _pod_pages
from gpu_platform_agent.nri_s1_preflight import (
    S1_JOURNAL_ROOT,
    S1_SOCKET,
    S1_UID,
    _directory_chain,
    _lstat,
    _private_file,
    inspect_pilot_cluster,
)
from gpu_platform_agent.nri_s1_socket_lease import (
    JOURNAL_NAME as SOCKET_LEASE_JOURNAL,
)
from gpu_platform_agent.nri_s1_socket_lease import S1_POLICY, S1SocketLease
from gpu_platform_agent.observation_outbox import inspect_retained_outbox
from gpu_platform_agent.strict_json import decode_json


def _read_private(path, owner, limit, reason):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == owner
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0
            and 0 < info.st_size <= limit,
            reason,
        )
        raw = os.read(descriptor, limit + 1)
        check(len(raw) == info.st_size and not os.read(descriptor, 1), reason)
        return raw
    finally:
        os.close(descriptor)


class S1HostCleanupReader:
    """Read exact local runtime/files after the observer DaemonSet is absent."""

    def __init__(
        self,
        runtime,
        *,
        socket_path=S1_SOCKET,
        journal_root=S1_JOURNAL_ROOT,
        expected_uid=S1_UID,
        socket_lease_policy=S1_POLICY,
        boot_reader,
    ):
        self.runtime = runtime
        self.socket_path = Path(socket_path)
        self.journal_root = Path(journal_root)
        self.expected_uid = expected_uid
        self.socket_lease_policy = socket_lease_policy
        self.boot_reader = boot_reader

    def inspect(self, registered, *, namespace, daemonset_name):
        registration(registered)
        check(
            type(self.expected_uid) is int
            and self.expected_uid >= 0
            and type(namespace) is str
            and type(daemonset_name) is str,
            "S1PilotHostCleanupInvalid",
        )
        scope = registered["registration"]["scope"]
        source_id = registered["registration"]["source_id"]
        boot_id = self.boot_reader()
        check(boot_id == scope["boot_id"], "S1PilotHostBootChanged")
        socket_info = _lstat(self.socket_path)
        check(
            socket_info is not None
            and stat.S_ISSOCK(socket_info.st_mode)
            and _directory_chain(self.socket_path.parent, self.expected_uid),
            "S1PilotRuntimeSocketChanged",
        )
        journal = self.journal_root / source_id
        journal_info = _lstat(journal)
        check(
            journal_info is not None
            and stat.S_ISDIR(journal_info.st_mode)
            and journal_info.st_uid == self.expected_uid
            and journal_info.st_mode & 0o077 == 0
            and journal_info.st_mode & 0o700 == 0o700
            and _directory_chain(self.journal_root, self.expected_uid)
            and _private_file(journal / "registration.json", self.expected_uid, 32768)
            and _private_file(journal / "private.key", self.expected_uid, 128),
            "S1PilotSourceJournalChanged",
        )
        retained_registration = decode_json(
            _read_private(
                journal / "registration.json",
                self.expected_uid,
                32768,
                "S1PilotSourceJournalChanged",
            ),
            "retained source registration",
        )
        check(retained_registration == registered, "S1PilotSourceJournalChanged")

        lease_path = journal / SOCKET_LEASE_JOURNAL
        if _lstat(lease_path) is None:
            socket_lease = {"state": "NotPresent"}
        else:
            lease = S1SocketLease.open(
                journal,
                registered,
                socket_path=self.socket_path,
                expected_source_uid=self.expected_uid,
                policy=self.socket_lease_policy,
                boot_reader=self.boot_reader,
                read_only=True,
            )
            try:
                lease_snapshot = lease.snapshot()
            finally:
                lease.close()
            check(
                lease_snapshot["state"] == "Restored"
                and lease_snapshot["physical_state"] == "Original"
                and lease_snapshot["currentness_verified"] is True
                and lease_snapshot["restored_durable"] is True
                and all(
                    lease_snapshot["actual_socket"][key] == lease_snapshot["original"][key]
                    for key in ("device", "inode", "uid", "gid", "mode")
                ),
                "S1PilotSocketLeaseNotRestored",
            )
            socket_lease = {
                key: lease_snapshot[key]
                for key in (
                    "contract",
                    "source_id",
                    "node_uid",
                    "boot_id",
                    "state",
                    "physical_state",
                    "event_head",
                    "original",
                    "leased",
                    "currentness_verified",
                    "restored_durable",
                )
            }

        attempt = journal / "canary-attempt"
        outbox = journal / "outbox"
        attempt_exists = _lstat(attempt) is not None
        outbox_exists = _lstat(outbox) is not None
        check(attempt_exists == outbox_exists, "S1PilotSourceAttemptPartial")
        if attempt_exists:
            attempt_raw = _read_private(
                attempt, self.expected_uid, 64, "S1PilotSourceAttemptChanged"
            )
            check(attempt_raw == b"single-attempt\n", "S1PilotSourceAttemptChanged")
            outbox_report = inspect_retained_outbox(
                outbox, registered, expected_uid=self.expected_uid
            )
            source_state = "AttemptedRetained"
            attempt_digest = hashlib.sha256(attempt_raw).hexdigest()
        else:
            outbox_report = None
            source_state = "NeverAttempted"
            attempt_digest = None

        runtime = self.runtime.version()
        check(
            type(runtime) is dict
            and runtime.get("runtimeName") == registered["runtime_name"]
            and runtime.get("runtimeVersion") == registered["runtime_version"]
            and runtime.get("runtimeApiVersion") == "v1"
            and type(runtime.get("runtimeVersion")) is str
            and 0 < len(runtime["runtimeVersion"]) <= 128,
            "S1PilotRuntimeChanged",
        )
        containers = self.runtime.containers_in_namespace(namespace)
        check(
            type(containers) is list
            and len(containers) <= 1024
            and len({container["id"] for container in containers}) == len(containers),
            "S1PilotRuntimeContainerSnapshotInvalid",
        )
        active = []
        for container in containers:
            labels = container["labels"]
            check(
                labels["io.kubernetes.pod.namespace"] == namespace,
                "S1PilotRuntimeNamespaceFilterChanged",
            )
            pod_name = labels["io.kubernetes.pod.name"]
            if pod_name == daemonset_name or pod_name.startswith(daemonset_name + "-"):
                active.append(container["id"])
        check(not active, "S1PilotObserverContainersStillVisible")
        socket_after = _lstat(self.socket_path)
        check(
            socket_after is not None
            and (
                socket_after.st_dev,
                socket_after.st_ino,
                socket_after.st_uid,
                socket_after.st_gid,
                stat.S_IMODE(socket_after.st_mode),
            )
            == (
                socket_info.st_dev,
                socket_info.st_ino,
                socket_info.st_uid,
                socket_info.st_gid,
                stat.S_IMODE(socket_info.st_mode),
            )
            and self.boot_reader() == boot_id,
            "S1PilotHostSnapshotChanged",
        )
        body = {
            "source_id": source_id,
            "node_uid": scope["node_uid"],
            "boot_id": boot_id,
            "runtime": runtime,
            "inspected_containers": len(containers),
            "active_observer_container_ids": active,
            "runtime_socket": {
                "device": socket_info.st_dev,
                "inode": socket_info.st_ino,
                "owner_uid": socket_info.st_uid,
                "owner_gid": socket_info.st_gid,
                "mode": stat.S_IMODE(socket_info.st_mode),
            },
            "runtime_socket_preserved": True,
            "socket_lease": socket_lease,
            "source_journal_state": source_state,
            "attempt_sha256": attempt_digest,
            "outbox": outbox_report,
            "observer_runtime_absent": True,
            # CRI container absence does not enumerate Unix peer file descriptors.
            "nri_client_connection_absence_verified": False,
            "gpu_released": False,
        }
        return {**body, "host_evidence_digest": digest(body)}


def inspect_daemonset_cleanup(api, host, delete_journal):
    """Re-read DaemonSet/Pod/CRI state without changing the durable journal."""
    install = delete_journal.install
    target = install.pilot_target
    check(getattr(api, "scope_verified", False) is True, "S1PilotCleanupTransportUnverified")
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotCleanupTransportScopeMismatch",
    )
    state = delete_journal.snapshot()
    check(
        delete_journal.operation_index == 1
        and delete_journal.operation["kind"] == "DaemonSet"
        and state["reply_durable"] is True
        and state["unknown_delete_outcome"] is False,
        "S1PilotDaemonSetCleanupDeleteReplyRequired",
    )
    progress = install.create_progress()
    expected = {
        (item["kind"], item["namespace"], item["name"]): item["uid"] for item in progress["created"]
    }
    for prior in delete_journal.prior_operations:
        expected.pop((prior["kind"], prior["namespace"], prior["name"]))
    key = (
        delete_journal.operation["kind"],
        delete_journal.operation["namespace"],
        delete_journal.operation["name"],
    )
    daemonset_uid = delete_journal.operation["body"]["preconditions"]["uid"]
    check(expected.get(key) == daemonset_uid, "S1PilotDaemonSetCleanupUIDChanged")
    expected.pop(key)
    before = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in before["name_conflicts"]
    }
    check(visible == expected, "S1PilotDaemonSetCleanupNameOrUIDChanged")
    pods, resource_version, pages = _pod_pages(api, target["system_namespace"])
    check(
        len({pod["metadata"]["uid"] for pod in pods}) == len(pods)
        and len({pod["metadata"]["name"] for pod in pods}) == len(pods),
        "S1PilotPodListDuplicate",
    )
    owned = []
    for pod in pods:
        for owner in pod["metadata"].get("ownerReferences", []):
            check(type(owner) is dict, "S1PilotPodListInvalid")
            if owner.get("uid") == daemonset_uid or (
                owner.get("kind") == "DaemonSet" and owner.get("name") == key[2]
            ):
                owned.append(pod["metadata"]["uid"])
                break
    check(not owned, "S1PilotDaemonSetChildrenStillVisible")
    host_report = host.inspect(
        install.registered, namespace=target["system_namespace"], daemonset_name=key[2]
    )
    check(
        type(host_report) is dict
        and set(host_report)
        == {
            "source_id",
            "node_uid",
            "boot_id",
            "runtime",
            "inspected_containers",
            "active_observer_container_ids",
            "runtime_socket",
            "runtime_socket_preserved",
            "socket_lease",
            "source_journal_state",
            "attempt_sha256",
            "outbox",
            "observer_runtime_absent",
            "nri_client_connection_absence_verified",
            "gpu_released",
            "host_evidence_digest",
        }
        and host_report["host_evidence_digest"]
        == digest(
            {key: value for key, value in host_report.items() if key != "host_evidence_digest"}
        ),
        "S1PilotHostCleanupEvidenceInvalid",
    )
    check(
        host_report["source_id"] == install.registered["registration"]["source_id"]
        and host_report["node_uid"] == before["node_uid"]
        and host_report["boot_id"] == before["boot_id"]
        and host_report["observer_runtime_absent"] is True
        and host_report["active_observer_container_ids"] == []
        and host_report["runtime_socket_preserved"] is True
        and host_report["nri_client_connection_absence_verified"] is False
        and host_report["gpu_released"] is False,
        "S1PilotHostCleanupScopeChanged",
    )
    if state["host_evidence_digest"] is not None:
        check(
            state["host_evidence_digest"] == host_report["host_evidence_digest"],
            "S1PilotHostCleanupEvidenceChanged",
        )
    after = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    after_visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in after["name_conflicts"]
    }
    identity_fields = (
        "manifest_digest",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "runtime_version",
        "preexisting_namespace_uids",
    )
    check(
        after_visible == expected
        and all(before[field] == after[field] for field in identity_fields),
        "S1PilotDaemonSetCleanupSnapshotChanged",
    )
    outbox = host_report["outbox"]
    evidence = {
        "daemonset_uid": daemonset_uid,
        "daemonset_name_absent": True,
        "pod_list_resource_version": resource_version,
        "pod_list_pages": pages,
        "inspected_pods": len(pods),
        "owned_pod_uids": [],
        "identity_digest": digest({field: before[field] for field in identity_fields}),
        "host_evidence_digest": host_report["host_evidence_digest"],
        "source_journal_state": host_report["source_journal_state"],
        "retained_outbox_sha256": None if outbox is None else outbox["database_sha256"],
        "observer_runtime_absent": True,
        "runtime_socket_preserved": host_report["runtime_socket_preserved"],
        "nri_client_connection_absence_verified": False,
    }
    return {
        **evidence,
        "child_cleanup_verified": True,
        "host_cleanup_contract_verified": True,
        "gpu_released": False,
        "unknown_reservation_or_credit_released": False,
    }


def verify_daemonset_cleanup(api, host, delete_journal):
    """Durably bind current Pod/CRI/source retention evidence to DELETE #2."""
    report = inspect_daemonset_cleanup(api, host, delete_journal)
    evidence = {
        key: report[key]
        for key in (
            "daemonset_uid",
            "daemonset_name_absent",
            "pod_list_resource_version",
            "pod_list_pages",
            "inspected_pods",
            "owned_pod_uids",
            "identity_digest",
            "host_evidence_digest",
            "source_journal_state",
            "retained_outbox_sha256",
            "observer_runtime_absent",
            "runtime_socket_preserved",
            "nri_client_connection_absence_verified",
        )
    }
    check(
        delete_journal.record_child_cleanup(evidence) == "CleanupEvidenceDurable",
        "S1PilotDaemonSetCleanupEvidenceNotNew",
    )
    return report
