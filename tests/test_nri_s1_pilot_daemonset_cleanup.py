"""DaemonSet Pod/CRI/source retention gates only the third rollback delete."""

import copy
import os
import socket
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_pilot_daemonset_cleanup import (
    S1HostCleanupReader,
    verify_daemonset_cleanup,
)
from gpu_platform_agent.nri_s1_pilot_delete import delete_next_pilot_object
from gpu_platform_agent.nri_s1_pilot_delete_journal import S1PilotDeleteJournal
from gpu_platform_agent.nri_s1_pilot_job_cleanup import verify_job_child_cleanup
from gpu_platform_agent.nri_s1_socket_lease import ZERO, S1SocketLease
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical
from test_nri_s1_pilot_create import SUBJECT
from test_nri_s1_pilot_job_cleanup import (
    CleanupAPI,
    pod,
)
from test_nri_s1_pilot_job_cleanup import (
    fixture as job_fixture,
)


class DaemonSetCleanupAPI(CleanupAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.system_pods = []
        self.system_list_resource_version = "202"

    def request(self, method, path, body=None):
        prefix = "/api/v1/namespaces/" + self.target["system_namespace"] + "/pods?"
        if method == "GET" and path.startswith(prefix):
            self.calls.append((method, path))
            query = parse_qs(urlsplit(path).query)
            offset = int(query.get("continue", ["0"])[0])
            size = min(int(query["limit"][0]), self.page_size)
            rows = copy.deepcopy(self.system_pods[offset : offset + size])
            following = offset + len(rows)
            return {
                "apiVersion": "v1",
                "kind": "PodList",
                "metadata": {
                    "resourceVersion": self.system_list_resource_version,
                    "continue": str(following) if following < len(self.system_pods) else "",
                },
                "items": rows,
            }
        return super().request(method, path, body)


class Runtime:
    def __init__(self, registered):
        self.registered = registered
        self.items = []

    def version(self):
        return {
            "runtimeName": self.registered["runtime_name"],
            "runtimeVersion": self.registered["runtime_version"],
            "runtimeApiVersion": "v1",
        }

    def containers_in_namespace(self, _namespace):
        return copy.deepcopy(self.items)


def runtime_container(target, *, pod_name="boundary-observer1-test"):
    return {
        "id": "a" * 64,
        "podSandboxId": "b" * 64,
        "metadata": {"name": "main", "attempt": 0},
        "labels": {
            "io.kubernetes.pod.uid": str(uuid4()),
            "io.kubernetes.pod.name": pod_name,
            "io.kubernetes.pod.namespace": target["system_namespace"],
            "io.kubernetes.container.name": "main",
        },
    }


def daemonset_pod(target, owner_uid, *, owner_name="boundary-observer1"):
    value = pod(target, owner_uid=None)
    value["metadata"]["namespace"] = target["system_namespace"]
    value["metadata"]["ownerReferences"] = [
        {
            "apiVersion": "apps/v1",
            "kind": "DaemonSet",
            "name": owner_name,
            "uid": owner_uid,
            "controller": True,
        }
    ]
    return value


def host_fixture(tmp_path, registered, target, *, attempted=True, socket_lease="absent"):
    root = tmp_path / "host" / "boundary-observer"
    journal = root / registered["registration"]["source_id"]
    journal.mkdir(parents=True, mode=0o700)
    journal.chmod(0o700)
    (journal / "registration.json").write_bytes(canonical(registered))
    (journal / "private.key").write_text("private-key-is-never-read")
    for path in (journal / "registration.json", journal / "private.key"):
        path.chmod(0o600)
    if attempted:
        (journal / "canary-attempt").write_bytes(b"single-attempt\n")
        (journal / "canary-attempt").chmod(0o600)
        outbox = ObservationOutbox(journal / "outbox", registered)
        outbox.close()
    socket_path = tmp_path / "host" / "nri.sock"
    bound = socket.socket(socket.AF_UNIX)
    bound.bind(str(socket_path))
    socket_path.chmod(0o600)
    alternate_groups = [value for value in os.getgroups() if value != os.getegid()]
    if socket_lease != "absent" and os.geteuid() != 0 and not alternate_groups:
        pytest.skip("socket group-transition test requires a supplementary group")
    leased_gid = (
        10001
        if os.geteuid() == 0
        else alternate_groups[0]
        if alternate_groups
        else os.getegid() + 1
    )
    lease_policy = {
        "original_uid": os.geteuid(),
        "original_gid": os.getegid(),
        "original_mode": 0o600,
        "leased_gid": leased_gid,
        "leased_mode": 0o660,
    }
    if socket_lease != "absent":
        lease = S1SocketLease.prepare(
            journal,
            registered,
            socket_path=socket_path,
            expected_source_uid=os.geteuid(),
            policy=lease_policy,
            boot_reader=lambda: registered["registration"]["scope"]["boot_id"],
        )
        applied = lease.apply(expected_event_head=ZERO)
        if socket_lease == "restored":
            lease.restore(expected_event_head=applied["event_head"])
        lease.close()
    runtime = Runtime(registered)
    reader = S1HostCleanupReader(
        runtime,
        socket_path=socket_path,
        journal_root=root,
        expected_uid=os.geteuid(),
        socket_lease_policy=lease_policy,
        boot_reader=lambda: registered["registration"]["scope"]["boot_id"],
    )
    return bound, reader, runtime, journal


def cleanup_fixture(tmp_path, *, attempted=True):
    registered, target, items, install, first, original = job_fixture(tmp_path)
    api = DaemonSetCleanupAPI(registered, target)
    api.conflicts = copy.deepcopy(original.conflicts)
    api.create_posts = copy.deepcopy(original.create_posts)
    first.close()
    first = S1PilotDeleteJournal(install)
    verify_job_child_cleanup(api, first)
    second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
    delete_next_pilot_object(api, second, expected_subject=SUBJECT)
    bound, reader, runtime, journal = host_fixture(
        tmp_path, registered, target, attempted=attempted
    )
    return registered, target, items, install, first, second, api, bound, reader, runtime, journal


@pytest.mark.parametrize("attempted", [True, False])
def test_daemonset_cleanup_gates_third_clusterrolebinding_delete(tmp_path, attempted):
    values = cleanup_fixture(tmp_path, attempted=attempted)
    _, _, _, install, first, second, api, bound, reader, _, _ = values
    try:
        report = verify_daemonset_cleanup(api, reader, second)
        assert report["source_journal_state"] == (
            "AttemptedRetained" if attempted else "NeverAttempted"
        )
        assert report["observer_runtime_absent"] is True
        assert report["runtime_socket_preserved"] is True
        assert report["nri_client_connection_absence_verified"] is False
        assert report["gpu_released"] is False
        third = S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
        try:
            assert third.operation["kind"] == "ClusterRoleBinding"
            result = delete_next_pilot_object(api, third, expected_subject=SUBJECT, host=reader)
            assert result["kind"] == "ClusterRoleBinding"
            assert result["cleanup_complete"] is False
            assert result["gpu_released"] is False
            assert len(api.delete_calls) == 2
        finally:
            third.close()
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_daemonset_cleanup_binds_restored_socket_lease(tmp_path):
    registered, target, items, install, first, original = job_fixture(tmp_path)
    api = DaemonSetCleanupAPI(registered, target)
    api.conflicts = copy.deepcopy(original.conflicts)
    api.create_posts = copy.deepcopy(original.create_posts)
    first.close()
    first = S1PilotDeleteJournal(install)
    verify_job_child_cleanup(api, first)
    second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
    delete_next_pilot_object(api, second, expected_subject=SUBJECT)
    bound, reader, _runtime, _journal = host_fixture(
        tmp_path, registered, target, socket_lease="restored"
    )
    try:
        report = verify_daemonset_cleanup(api, reader, second)
        assert report["host_cleanup_contract_verified"] is True
        assert (
            reader.inspect(
                registered,
                namespace=target["system_namespace"],
                daemonset_name="boundary-observer1",
            )["socket_lease"]["state"]
            == "Restored"
        )
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_daemonset_cleanup_rejects_unrestored_socket_lease(tmp_path):
    registered, target, _items, install, first, original = job_fixture(tmp_path)
    api = DaemonSetCleanupAPI(registered, target)
    api.conflicts = copy.deepcopy(original.conflicts)
    api.create_posts = copy.deepcopy(original.create_posts)
    first.close()
    first = S1PilotDeleteJournal(install)
    verify_job_child_cleanup(api, first)
    second = S1PilotDeleteJournal(install, operation_index=1, predecessor=first)
    delete_next_pilot_object(api, second, expected_subject=SUBJECT)
    bound, reader, _runtime, _journal = host_fixture(
        tmp_path, registered, target, socket_lease="leased"
    )
    try:
        with pytest.raises(ValueError, match="S1PilotSocketLeaseNotRestored"):
            verify_daemonset_cleanup(api, reader, second)
        assert second.snapshot()["child_cleanup_verified"] is False
    finally:
        socket_path = reader.socket_path
        socket_path.chmod(0o600)
        bound.close()
        second.close()
        first.close()
        install.close()


def test_owned_daemonset_pod_blocks_durable_cleanup(tmp_path):
    values = cleanup_fixture(tmp_path)
    _, target, _, install, first, second, api, bound, reader, _, _ = values
    try:
        api.system_pods = [daemonset_pod(target, second.operation["body"]["preconditions"]["uid"])]
        with pytest.raises(ValueError, match="S1PilotDaemonSetChildrenStillVisible"):
            verify_daemonset_cleanup(api, reader, second)
        assert second.snapshot()["child_cleanup_verified"] is False
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_cri_observer_container_blocks_cleanup(tmp_path):
    values = cleanup_fixture(tmp_path)
    _, target, _, install, first, second, api, bound, reader, runtime, _ = values
    try:
        runtime.items = [runtime_container(target)]
        with pytest.raises(ValueError, match="S1PilotObserverContainersStillVisible"):
            verify_daemonset_cleanup(api, reader, second)
        assert second.snapshot()["child_cleanup_verified"] is False
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


@pytest.mark.parametrize("fault", ["partial", "attempt", "database"])
def test_partial_or_changed_retained_source_blocks_cleanup(tmp_path, fault):
    values = cleanup_fixture(tmp_path)
    _, _, _, install, first, second, api, bound, reader, _, journal = values
    try:
        if fault == "partial":
            (journal / "canary-attempt").unlink()
        elif fault == "attempt":
            (journal / "canary-attempt").write_text("different\n")
        else:
            with (journal / "outbox" / "observation.sqlite").open("ab") as stream:
                stream.write(b"corrupt")
        with pytest.raises(ValueError):
            verify_daemonset_cleanup(api, reader, second)
        assert second.snapshot()["child_cleanup_verified"] is False
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_late_cri_container_blocks_third_delete_before_intent(tmp_path):
    values = cleanup_fixture(tmp_path)
    _, target, _, install, first, second, api, bound, reader, runtime, _ = values
    try:
        verify_daemonset_cleanup(api, reader, second)
        third = S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
        try:
            runtime.items = [runtime_container(target)]
            with pytest.raises(ValueError, match="S1PilotObserverContainersStillVisible"):
                delete_next_pilot_object(api, third, expected_subject=SUBJECT, host=reader)
            assert third.snapshot()["intent_durable"] is False
            assert len(api.delete_calls) == 1
        finally:
            third.close()
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_unrelated_host_snapshot_drift_blocks_third_delete_before_intent(tmp_path):
    values = cleanup_fixture(tmp_path)
    _, target, _, install, first, second, api, bound, reader, runtime, _ = values
    try:
        verify_daemonset_cleanup(api, reader, second)
        third = S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
        try:
            runtime.items = [runtime_container(target, pod_name="unrelated-pod")]
            with pytest.raises(ValueError, match="S1PilotHostCleanupEvidenceChanged"):
                delete_next_pilot_object(api, third, expected_subject=SUBJECT, host=reader)
            assert third.snapshot()["intent_durable"] is False
            assert len(api.delete_calls) == 1
        finally:
            third.close()
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()


def test_third_journal_requires_durable_daemonset_cleanup_and_host_reader(tmp_path):
    values = cleanup_fixture(tmp_path)
    _, _, _, install, first, second, api, bound, reader, _, _ = values
    try:
        with pytest.raises(ValueError, match="S1PilotDeletePredecessorIncomplete"):
            S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
        verify_daemonset_cleanup(api, reader, second)
        third = S1PilotDeleteJournal(install, operation_index=2, predecessor=second)
        try:
            with pytest.raises(ValueError, match="S1PilotHostCleanupReaderRequired"):
                delete_next_pilot_object(api, third, expected_subject=SUBJECT)
            assert third.snapshot()["intent_durable"] is False
        finally:
            third.close()
    finally:
        bound.close()
        second.close()
        first.close()
        install.close()
