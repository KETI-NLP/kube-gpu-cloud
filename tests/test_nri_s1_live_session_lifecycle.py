"""Fresh live-session objects keep durable UID and terminal boundaries."""

import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_evidence import canonical, digest
from test_render_nri_s1_live_session import fixture

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import render_nri_s1_live_session as renderer

SUBJECT = "user-fixture"


def namespace(name, uid):
    return {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": name, "uid": uid},
    }


def omit_server_defaulted_false_volume_mounts(value):
    if type(value) is dict:
        for mount in value.get("volumeMounts", []):
            if mount.get("readOnly") is False:
                del mount["readOnly"]
        for child in value.values():
            omit_server_defaulted_false_volume_mounts(child)
    elif type(value) is list:
        for child in value:
            omit_server_defaulted_false_volume_mounts(child)


class API:
    def __init__(self, target):
        self.target = copy.deepcopy(target)
        self.scope_verified = True
        self.scope = {key: target[key] for key in ("context", "server", "ca_sha256")}
        self.subject = SUBJECT
        self.allowed = True
        self.objects = {}
        self.stage_pods = []
        self.logs = {}
        self.calls = []
        self.access_requests = []
        self.create_response_loss = None
        self.get_response_loss = None
        self.delete_response_loss = None
        self.async_delete = False
        self.keep_stage_children = False
        self.namespaces = {
            "kube-system": namespace("kube-system", target["cluster_uid"]),
            target["system_namespace"]: namespace(
                target["system_namespace"], target["system_namespace_uid"]
            ),
            target["trial_namespace"]: namespace(
                target["trial_namespace"], target["trial_namespace_uid"]
            ),
        }
        self.node = {
            "apiVersion": "v1",
            "kind": "Node",
            "metadata": {"name": target["node"], "uid": target["node_uid"]},
            "spec": {},
            "status": {
                "nodeInfo": {
                    "bootID": target["boot_id"],
                    "architecture": "amd64",
                    "containerRuntimeVersion": "containerd://2.2.3-k3s1",
                },
                "conditions": [
                    {"type": "Ready", "status": "True"},
                    {"type": "MemoryPressure", "status": "False"},
                    {"type": "DiskPressure", "status": "False"},
                    {"type": "PIDPressure", "status": "False"},
                ],
            },
        }

    def request(self, method, path, body=None, *, patch=False):
        assert patch is False
        self.calls.append((method, path))
        if method == "GET" and path == "/api/v1/nodes/" + self.target["node"]:
            return copy.deepcopy(self.node)
        if method == "GET" and path.startswith("/api/v1/namespaces/") and "/pods?" not in path:
            name = path.rsplit("/", 1)[-1]
            if name in self.namespaces:
                return copy.deepcopy(self.namespaces[name])
        if method == "GET" and "/pods?labelSelector=" in path:
            return {"apiVersion": "v1", "kind": "PodList", "items": copy.deepcopy(self.stage_pods)}
        if method == "POST" and path == lifecycle.SELF_SUBJECT_REVIEW:
            return {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": self.subject}},
            }
        if method == "POST" and path == lifecycle.SELF_SUBJECT_ACCESS_REVIEW:
            self.access_requests.append(copy.deepcopy(body["spec"]["resourceAttributes"]))
            return {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": copy.deepcopy(body["spec"]),
                "status": {"allowed": self.allowed},
            }
        if method == "GET":
            if path not in self.objects:
                raise KubernetesError(404)
            item = self.objects[path]
            if self.get_response_loss == item["kind"]:
                self.get_response_loss = None
                raise OSError("simulated current GET response loss")
            return copy.deepcopy(item)
        if method == "POST":
            item = copy.deepcopy(body)
            path = lifecycle._path(item)
            if path in self.objects:
                raise KubernetesError(409)
            item["metadata"]["uid"] = str(uuid4())
            item["metadata"]["resourceVersion"] = str(100 + len(self.objects))
            if item["kind"] == "NetworkPolicy" and item["spec"].get("ingress") == []:
                del item["spec"]["ingress"]
            omit_server_defaulted_false_volume_mounts(item)
            self.objects[path] = item
            if self.create_response_loss == item["kind"]:
                self.create_response_loss = None
                raise OSError("simulated create response loss")
            return copy.deepcopy(item)
        raise AssertionError((method, path))

    def delete_with_status(self, path, body):
        self.calls.append(("DELETE", path))
        item = self.objects[path]
        assert body["preconditions"] == {"uid": item["metadata"]["uid"]}
        kind = item["kind"]
        if self.async_delete:
            item["metadata"]["deletionTimestamp"] = "2026-09-28T00:00:00Z"
        else:
            del self.objects[path]
            if kind == "Job" and not self.keep_stage_children:
                self.stage_pods.clear()
        if self.delete_response_loss == kind:
            self.delete_response_loss = None
            raise OSError("simulated delete response loss")
        return 200, {
            "apiVersion": "v1",
            "kind": "Status",
            "status": "Success",
            "code": 200,
        }

    def logs_scoped(self, namespace, pod, container):
        self.calls.append(("LOG", f"{namespace}/{pod}/{container}"))
        return self.logs[(namespace, pod, container)]


def setup(tmp_path):
    target, source, options = fixture(tmp_path)
    plan = tmp_path / "plan"
    renderer.render_plan(plan, **options)
    journal_directory = tmp_path / "journal"
    journal_directory.mkdir(mode=0o700)
    journal = lifecycle.LiveSessionLifecycleJournal(
        journal_directory,
        plan,
        options,
        SUBJECT,
    )
    return target, source, options, plan, journal_directory, journal


def reopen(options, plan, directory, *, read_only=False):
    return lifecycle.LiveSessionLifecycleJournal(
        directory,
        plan,
        options,
        SUBJECT,
        read_only=read_only,
    )


def create_to_stage(api, journal):
    return [
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
        for _index in range(lifecycle.STAGE_INDEX + 1)
    ]


def stage_terminal(api, journal, *, success=True, image_id=None):
    job = api.objects[lifecycle._path(journal.plan[lifecycle.STAGE_INDEX])]
    job["status"] = {
        "conditions": [{"type": "Complete" if success else "Failed", "status": "True"}],
        "succeeded": 1 if success else 0,
        "failed": 0 if success else 1,
    }
    pod_name = job["metadata"]["name"] + "-fixture"
    pod = {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": pod_name,
            "namespace": job["metadata"]["namespace"],
            "uid": str(uuid4()),
            "resourceVersion": "501",
            "ownerReferences": [
                {
                    "apiVersion": "batch/v1",
                    "kind": "Job",
                    "name": job["metadata"]["name"],
                    "uid": job["metadata"]["uid"],
                    "controller": True,
                }
            ],
        },
        "spec": {"nodeName": journal.target["node"]},
        "status": {
            "phase": "Succeeded" if success else "Failed",
            "containerStatuses": [
                {
                    "name": "source-stage",
                    "image": journal.header["image_ref"],
                    "imageID": image_id or journal.header["image_id"],
                    "restartCount": 0,
                    "state": {
                        "terminated": {
                            "exitCode": 0 if success else 17,
                            "reason": "Completed" if success else "Error",
                            "finishedAt": "2026-09-28T01:02:03Z",
                        }
                    },
                }
            ],
        },
    }
    api.stage_pods = [pod]
    result = {
        "contract": "gpu-platform-nri-s1-live-source-stage/v1",
        "source_id": journal.header["source_id"],
        "registration_digest": journal.header["registration_digest"],
        "journal_directory": renderer.JOURNAL_ROOT + "/" + journal.header["source_id"],
        "socket_changed": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
        "session_prepared": False,
    }
    api.logs[(journal.target["system_namespace"], pod_name, "source-stage")] = (
        json.dumps(result, sort_keys=True) + "\n"
    )
    return pod


def observe_stage(api, journal):
    return lifecycle.observe_stage(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )


def create_session(api, journal):
    return lifecycle.create_next_object(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )


def session_terminal(api, journal, *, success=True):
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    pod["status"] = {
        "phase": "Succeeded" if success else "Failed",
        "initContainerStatuses": [
            {
                "name": "identity-stage",
                "image": journal.header["image_ref"],
                "imageID": journal.header["image_id"],
                "restartCount": 0,
                "state": {
                    "terminated": {
                        "exitCode": 0,
                        "reason": "Completed",
                        "finishedAt": "2026-09-28T01:02:59Z",
                    }
                },
            },
            {
                "name": "socket-coordinator",
                "image": journal.header["image_ref"],
                "imageID": journal.header["image_id"],
                "restartCount": 0,
                "state": {
                    "terminated": {
                        "exitCode": 0,
                        "reason": "Completed",
                        "finishedAt": "2026-09-28T01:03:05Z",
                    }
                },
            },
        ],
        "containerStatuses": [
            {
                "name": "observer",
                "image": journal.header["image_ref"],
                "imageID": journal.header["image_id"],
                "restartCount": 0,
                "state": {
                    "terminated": {
                        "exitCode": 0 if success else 9,
                        "reason": "Completed" if success else "Error",
                        "finishedAt": "2026-09-28T01:03:04Z",
                    }
                },
            }
        ],
    }
    result = {
        "session_id": str(uuid4()),
        "state": "Closed" if success else "Gap",
        "gap_reason": None if success else "FixtureGap",
        "sequence": 2,
        "head": "a" * 64,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
        "runtime_synchronized": success,
        "ready_receipt_sha256": "b" * 64 if success else None,
    }
    api.logs[(journal.target["system_namespace"], pod["metadata"]["name"], "observer")] = (
        json.dumps(result, sort_keys=True) + "\n"
    )
    coordinator = {
        "contract": lifecycle.SOCKET_SESSION_RECEIPT_CONTRACT,
        "attempt_id": journal.header["attempt_id"],
        "source_id": journal.header["source_id"],
        "registration_digest": journal.header["registration_digest"],
        "node_uid": journal.target["node_uid"],
        "boot_id": journal.target["boot_id"],
        "plan_sha256": "c" * 64,
        "decision_sha256": "d" * 64,
        "decision": "ReadyObserved" if success else "TimedOut",
        "ready_receipt_sha256": result["ready_receipt_sha256"] if success else None,
        "lease_event_head": "e" * 64,
        "socket_restored": True,
        "runtime_synchronized": success,
        "accepted": success,
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }
    coordinator["receipt_sha256"] = lifecycle.digest(coordinator)
    api.logs[
        (journal.target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
    ] = json.dumps(coordinator, sort_keys=True) + "\n"


def session_running(api, journal):
    # TEST receipt only; the real barrier never promotes it to native authority.
    session_terminal(api, journal)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    pod["status"]["phase"] = "Running"
    observer = pod["status"]["containerStatuses"][0]
    observer.update(
        ready=True,
        containerID="containerd://fixture",
        state={"running": {"startedAt": "2026-09-28T01:03:00Z"}},
    )
    return pod


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "pending",
        "observer-restart",
        "observer-image",
        "observer-not-ready",
        "observer-exited",
        "coordinator-missing",
        "coordinator-failed",
        "receipt-source",
        "receipt-node",
        "receipt-digest",
        "receipt-timeout",
        "receipt-authority",
        "pod-replaced",
        "head",
        "permission",
        "subject",
    ],
)
def test_inflight_ready_requires_same_live_observer_and_exact_non_authority_report(tmp_path, fault):
    target, _, _, _, _, journal = setup(tmp_path)
    api = API(target)
    try:
        create_to_stage(api, journal)
        stage_terminal(api, journal)
        observe_stage(api, journal)
        create_session(api, journal)
        pod = session_running(api, journal)
        observer = pod["status"]["containerStatuses"][0]
        coordinator = pod["status"]["initContainerStatuses"][1]
        key = (target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
        report = json.loads(api.logs[key])
        if fault == "pending":
            pod["status"]["phase"] = "Pending"
        elif fault == "observer-restart":
            observer["restartCount"] = 1
        elif fault == "observer-image":
            observer["imageID"] = "sha256:" + "0" * 64
        elif fault == "observer-not-ready":
            observer["ready"] = False
        elif fault == "observer-exited":
            observer["state"] = {"terminated": {"exitCode": 0}}
        elif fault == "coordinator-missing":
            pod["status"]["initContainerStatuses"].pop()
        elif fault == "coordinator-failed":
            coordinator["state"]["terminated"]["exitCode"] = 1
        elif fault in {"receipt-source", "receipt-node"}:
            report["source_id" if fault == "receipt-source" else "node_uid"] = str(uuid4())
        elif fault == "receipt-timeout":
            report.update(
                accepted=False,
                runtime_synchronized=False,
                decision="TimedOut",
                ready_receipt_sha256=None,
            )
        elif fault == "receipt-authority":
            report["allocation_or_fence_authority"] = True
        elif fault == "pod-replaced":
            pod["metadata"]["uid"] = str(uuid4())
        elif fault == "permission":
            api.allowed = False
        elif fault == "subject":
            api.subject = "foreign"
        report["receipt_sha256"] = lifecycle.digest(
            {k: v for k, v in report.items() if k != "receipt_sha256"}
        )
        if fault == "receipt-digest":
            report["receipt_sha256"] = "0" * 64
        api.logs[key] = json.dumps(report) + "\n"
        before = journal.snapshot()
        args = dict(
            expected_subject=SUBJECT,
            expected_event_head=before["event_head"] if fault != "head" else "0" * 64,
        )
        calls = len(api.calls)
        if fault == "observer-exited":
            with pytest.raises(lifecycle.ObserverExitedBeforeReady) as failure:
                lifecycle.observe_session_ready(api, journal, **args)
            assert failure.value.pod_uid == pod["metadata"]["uid"]
            assert failure.value.phase == "Running" and failure.value.exit_code == 0
        elif fault in {"pod-replaced", "head", "permission", "subject"}:
            with pytest.raises(ValueError):
                lifecycle.observe_session_ready(api, journal, **args)
        else:
            result = lifecycle.observe_session_ready(api, journal, **args)
            assert result["observer_ready"] is (fault is None)
            assert (
                result["terminal_observed"]
                is result["allocation_or_fence_authority"]
                is result["accounting_or_credit_authority"]
                is False
            )
        assert journal.snapshot() == before
        assert all(
            method in {"GET", "LOG"}
            or path in {lifecycle.SELF_SUBJECT_REVIEW, lifecycle.SELF_SUBJECT_ACCESS_REVIEW}
            for method, path in api.calls[calls:]
        )
    finally:
        journal.close()


@pytest.mark.parametrize("race", ["uid", "exit", "restart", "node-boot", "head", "read-loss"])
def test_inflight_ready_rechecks_pod_target_and_journal_after_log_read(tmp_path, race):
    target, _, _, _, _, journal = setup(tmp_path)
    api = API(target)
    try:
        create_to_stage(api, journal)
        stage_terminal(api, journal)
        observe_stage(api, journal)
        create_session(api, journal)
        pod = session_running(api, journal)
        original = api.logs_scoped

        def logs(*args):
            result = original(*args)
            if race == "uid":
                pod["metadata"]["uid"] = str(uuid4())
            elif race == "exit":
                pod["status"]["phase"] = "Succeeded"
            elif race == "restart":
                pod["status"]["containerStatuses"][0]["restartCount"] = 1
            elif race == "node-boot":
                api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
            elif race == "head":
                pass
            else:
                raise OSError("TEST read response loss")
            return result

        api.logs_scoped = logs
        head = journal.snapshot()["event_head"]
        if race == "exit":
            with pytest.raises(lifecycle.ObserverExitedBeforeReady):
                lifecycle.observe_session_ready(
                    api, journal, expected_subject=SUBJECT, expected_event_head=head
                )
        elif race == "restart":
            assert not lifecycle.observe_session_ready(
                api, journal, expected_subject=SUBJECT, expected_event_head=head
            )["observer_ready"]
        elif race == "head":
            # Force a different observed head without making an effect/terminal inference.
            original_snapshot = journal.snapshot
            journal.snapshot = lambda: {**original_snapshot(), "event_head": "0" * 64}
            with pytest.raises(ValueError):
                lifecycle.observe_session_ready(
                    api, journal, expected_subject=SUBJECT, expected_event_head=head
                )
        else:
            with pytest.raises(OSError if race == "read-loss" else ValueError):
                lifecycle.observe_session_ready(
                    api, journal, expected_subject=SUBJECT, expected_event_head=head
                )
    finally:
        journal.close()


@pytest.mark.parametrize("phase", ["Running", "Failed", "Succeeded"])
@pytest.mark.parametrize("exit_code", [0, 1, None])
def test_exited_observer_is_not_pending_and_does_not_record_cleanup_or_authority(
    tmp_path, phase, exit_code
):
    target, _, _, _, _, journal = setup(tmp_path)
    api = API(target)
    try:
        create_to_stage(api, journal)
        stage_terminal(api, journal)
        observe_stage(api, journal)
        create_session(api, journal)
        pod = session_running(api, journal)
        pod["status"]["phase"] = phase
        observer = pod["status"]["containerStatuses"][0]
        observer["state"] = {"terminated": {"reason": "TEST exited"}}
        if exit_code is not None:
            observer["state"]["terminated"]["exitCode"] = exit_code
        before = journal.snapshot()
        calls = len(api.calls)
        # Restarting the local reader does not turn a terminal Pod into Pending
        # or create a new observer/session, terminal fact or restore receipt.
        for _ in range(2):
            with pytest.raises(lifecycle.ObserverExitedBeforeReady) as failure:
                lifecycle.observe_session_ready(
                    api,
                    journal,
                    expected_subject=SUBJECT,
                    expected_event_head=before["event_head"],
                )
            assert str(failure.value) == "LiveSessionObserverExitedBeforeReady"
            assert failure.value.pod_uid == pod["metadata"]["uid"]
            assert failure.value.phase == phase and failure.value.exit_code == exit_code
            assert journal.snapshot() == before
        assert before["session_terminal"] is None
        assert not before["api_objects_cleanup_complete"]
        assert all(
            method in {"GET", "LOG"}
            or path in {lifecycle.SELF_SUBJECT_REVIEW, lifecycle.SELF_SUBJECT_ACCESS_REVIEW}
            for method, path in api.calls[calls:]
        )
    finally:
        journal.close()


def recovery_files(tmp_path, journal):
    source_id = journal.header["source_id"]
    registration = json.loads(
        (Path(journal.options["source_directory"]) / "registration.json").read_text()
    )
    plan = {
        "contract": lifecycle.SOCKET_SESSION_PLAN_CONTRACT,
        "revision": 1,
        "source_id": source_id,
        "epoch": registration["registration"]["epoch"],
        "registration_digest": journal.header["registration_digest"],
        "node_uid": journal.target["node_uid"],
        "boot_id": journal.target["boot_id"],
        "attempt_id": journal.header["attempt_id"],
        "issued_at": "2026-09-28T01:00:00+00:00",
        "deadline": "2026-09-28T01:00:20+00:00",
        "socket_path": "/run/nri/nri.sock",
        "original_socket": {
            "device": 26,
            "inode": 123,
            "uid": 0,
            "gid": 0,
            "mode": 0o755,
            "ctime_ns": 1,
        },
        "policy": {
            "original_uid": 0,
            "original_gid": 0,
            "original_mode": 0o755,
            "leased_gid": 10001,
            "leased_mode": 0o770,
        },
        "ready_file": f"{renderer.JOURNAL_ROOT}/{source_id}/nri-runtime-ready.json",
        "timeout_seconds": 20,
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }
    decision = {
        "contract": lifecycle.SOCKET_SESSION_DECISION_CONTRACT,
        "decision": "TimedOut",
        "plan_sha256": digest(plan),
        "lease_event_head": "1" * 64,
        "ready_receipt_sha256": None,
        "accounting_eligible": False,
        "release_verified": False,
    }
    receipt = {
        "contract": lifecycle.SOCKET_SESSION_RECEIPT_CONTRACT,
        "source_id": source_id,
        "attempt_id": journal.header["attempt_id"],
        "registration_digest": journal.header["registration_digest"],
        "node_uid": journal.target["node_uid"],
        "boot_id": journal.target["boot_id"],
        "plan_sha256": digest(plan),
        "decision_sha256": digest(decision),
        "decision": "TimedOut",
        "ready_receipt_sha256": None,
        "lease_event_head": "2" * 64,
        "socket_restored": True,
        "runtime_synchronized": False,
        "accepted": False,
        "runtime_authority": False,
        "allocation_or_fence_authority": False,
        "gpu_released": False,
        "accounting_touched": False,
    }
    paths = []
    for name, value in (("plan", plan), ("decision", decision), ("receipt", receipt)):
        path = tmp_path / f"recovery-{name}.json"
        path.write_bytes(canonical(value))
        path.chmod(0o600)
        paths.append(path)
    return (*paths, journal.options["host_impact_file"])


def delete_all(api, journal):
    results = []
    while journal.cleanup_plan():
        results.append(
            lifecycle.delete_next_object(
                api,
                journal,
                expected_subject=SUBJECT,
                expected_event_head=journal.snapshot()["event_head"],
            )
        )
    return results


@pytest.mark.parametrize("trial_state", ["deleting", "absent"])
def test_known_uid_cleanup_outlives_trial_namespace_and_resumes_response_loss(
    tmp_path, trial_state
):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    trial = journal.target["trial_namespace"]
    if trial_state == "absent":
        del api.namespaces[trial]
    else:
        api.namespaces[trial]["metadata"]["deletionTimestamp"] = "2026-10-02T02:34:00Z"
    api.delete_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="delete response loss"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    journal.close()
    journal = reopen(options, plan, directory)
    deleted = len([call for call in api.calls if call[0] == "DELETE"])
    result = lifecycle.delete_next_object(
        api, journal, expected_subject=SUBJECT, expected_event_head=journal.snapshot()["event_head"]
    )
    assert result["api_object_absent"] is True
    assert result["delete_request_issued"] is False
    assert len([call for call in api.calls if call[0] == "DELETE"]) == deleted
    snapshot = journal.snapshot()
    assert snapshot["api_objects_cleanup_complete"] is True
    for field in (
        "socket_restore_verified",
        "runtime_synchronized_verified",
        "physical_or_gpu_release_verified",
        "allocation_or_fence_authority",
        "accounting_or_credit_authority",
    ):
        assert snapshot[field] is False
    journal.close()


@pytest.mark.parametrize("failure", ["replacement", "subject", "access", "boot", "stale_head"])
def test_cleanup_trial_absence_keeps_identity_authorization_and_cas(tmp_path, failure):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    del api.namespaces[journal.target["trial_namespace"]]
    head = journal.snapshot()["event_head"]
    error = ""
    if failure == "replacement":
        api.namespaces[journal.target["trial_namespace"]] = namespace(
            journal.target["trial_namespace"], str(uuid4())
        )
        error = "TargetChanged"
    elif failure == "subject":
        api.subject = "other-subject"
        error = "SubjectChanged"
    elif failure == "access":
        api.allowed = False
        error = "AccessDenied"
    elif failure == "boot":
        api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
        error = "TargetChanged"
    else:
        head = "0" * 64
        error = "HeadChanged"
    with pytest.raises(ValueError, match=error):
        lifecycle.delete_next_object(
            api, journal, expected_subject=SUBJECT, expected_event_head=head
        )
    assert not any(call[0] == "DELETE" for call in api.calls)
    assert journal.snapshot()["created_count"] == 1
    journal.close()


@pytest.mark.parametrize("trial_state", ["deleting", "absent"])
def test_create_and_observation_transport_still_require_current_trial(tmp_path, trial_state):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    if trial_state == "absent":
        del api.namespaces[journal.target["trial_namespace"]]
    else:
        api.namespaces[journal.target["trial_namespace"]]["metadata"]["deletionTimestamp"] = "now"
    with pytest.raises((ValueError, KubernetesError)):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    assert not any(call[0] == "POST" for call in api.calls)
    api.scope_verified = False
    with pytest.raises((ValueError, KubernetesError)):
        lifecycle.verify_transport_target(api, journal.target, journal.expected_runtime)
    assert api.scope_verified is False
    journal.close()


def test_reviewed_cleanup_transport_uses_cleanup_only_snapshot(tmp_path, monkeypatch):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    del api.namespaces[journal.target["trial_namespace"]]
    head = journal.snapshot()["event_head"]
    journal.close()
    api.scope_verified = False
    monkeypatch.setattr(lifecycle, "PilotTLSConfig", lambda *args, **kwargs: object())
    result = lifecycle.run_lifecycle_step(
        directory,
        plan,
        options,
        SUBJECT,
        ca_file="/private/ca",
        token_file="/private/token",
        expected_event_head=head,
        action="DeleteNext",
        transport_factory=lambda _config: api,
    )
    assert result["transport"]["two_equal_target_snapshots"] is True
    assert result["actual_create_issued"] is False
    assert result["actual_delete_issued"] is True
    assert result["allocation_or_fence_authority"] is False
    assert result["accounting_or_credit_authority"] is False


@pytest.mark.parametrize("status", [403, 500, None])
def test_cleanup_does_not_treat_trial_transport_errors_as_absence(tmp_path, status):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    request = api.request

    def failing_request(method, path, body=None, **kwargs):
        if path == "/api/v1/namespaces/" + journal.target["trial_namespace"]:
            if status is None:
                return None  # Malformed 2xx response is not an exact404 absence.
            raise KubernetesError(status)
        return request(method, path, body, **kwargs)

    api.request = failing_request
    if status is None:
        with pytest.raises(ValueError, match="TargetChanged"):
            lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    else:
        with pytest.raises(KubernetesError) as caught:
            lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
        assert caught.value.status == status
    assert not any(call[0] == "DELETE" for call in api.calls)
    journal.close()


@pytest.mark.parametrize("changed_namespace", ["kube-system", "system"])
def test_cleanup_trial_absence_does_not_relax_owning_namespace_identity(
    tmp_path, changed_namespace
):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    del api.namespaces[journal.target["trial_namespace"]]
    name = journal.target["system_namespace"] if changed_namespace == "system" else "kube-system"
    api.namespaces[name]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="TargetChanged"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert not any(call[0] == "DELETE" for call in api.calls)
    journal.close()


def test_stage_barrier_full_create_terminal_and_reverse_uid_cleanup(tmp_path):
    _target, source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    created = create_to_stage(api, journal)
    assert [row["kind"] for row in created] == list(lifecycle.KINDS[:6])
    with pytest.raises(ValueError, match="StageNotAccepted"):
        create_session(api, journal)

    stage_terminal(api, journal)
    assert observe_stage(api, journal)["stage_accepted"] is True
    session = create_session(api, journal)
    assert session["kind"] == "Pod"
    session_terminal(api, journal)
    observed = lifecycle.observe_session(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )
    assert observed["session_api_terminal_success"] is True
    snapshot = journal.snapshot()
    assert snapshot["plan_fully_created"] is True
    assert snapshot["socket_restore_verified"] is False
    assert snapshot["runtime_synchronized_verified"] is False
    journal.close()

    journal = reopen(options, plan, directory)
    deleted = delete_all(api, journal)
    assert [row["index"] for row in deleted] == list(reversed(range(7)))
    assert journal.snapshot()["api_objects_cleanup_complete"] is True
    receipt_path = directory / "receipt.json"
    receipt, receipt_sha256 = journal.write_receipt(receipt_path)
    assert len(receipt_sha256) == 64
    assert receipt["header"]["secret_value_or_hash_recorded"] is False
    journal.close()

    secret = json.loads((plan / renderer.PLAN_FILES[1]).read_text())
    private_key_encoded = secret["data"]["private.key"].encode()
    assert private_key_encoded not in (directory / "live-session-lifecycle.sqlite").read_bytes()
    assert private_key_encoded not in receipt_path.read_bytes()
    assert api.objects == {}
    assert api.stage_pods == []
    assert source["directory"].exists()


def test_unknown_create_response_blocks_retry_and_cleanup(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.create_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="create response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    assert journal.snapshot()["unknown_create_outcome"] is True
    with pytest.raises(ValueError, match="UnknownCreateOutcome"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    with pytest.raises(ValueError, match="UnknownCreateOutcome"):
        journal.cleanup_plan()
    assert len([row for row in api.calls if row[0] == "POST" and "serviceaccounts" in row[1]]) == 1
    journal.close()


def test_durable_response_lost_get_reconciles_without_second_post(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.get_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="current GET response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    assert journal.snapshot()["unconfirmed_create_current"] is True
    head = journal.snapshot()["event_head"]
    result = lifecycle.reconcile_create_response(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=head,
    )
    assert result["current_get_reconciled"] is True
    assert len([row for row in api.calls if row[0] == "POST" and "serviceaccounts" in row[1]]) == 1
    delete_all(api, journal)
    journal.close()


def test_two_writers_record_one_create_intent(tmp_path):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    journal.close()
    barrier = Barrier(2)

    def writer():
        current = reopen(options, plan, directory)
        barrier.wait()
        try:
            return current.begin_create(0)
        finally:
            current.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "UnknownCreateOutcome"]


def test_failed_or_wrong_image_stage_is_durable_and_blocks_session(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal, image_id="sha256:" + "f" * 64)
    result = observe_stage(api, journal)
    assert result["stage_accepted"] is False
    assert journal.snapshot()["stage_terminal"]["accepted"] is False
    with pytest.raises(ValueError, match="StageNotAccepted"):
        create_session(api, journal)
    delete_all(api, journal)
    journal.close()


def test_stage_job_absence_waits_for_child_absence_without_delete_reissue(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    api.keep_stage_children = True

    first = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert first["api_object_absent"] is True
    assert first["children_absent"] is False
    deletes = len([row for row in api.calls if row[0] == "DELETE"])

    second = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert second["children_absent"] is False
    assert len([row for row in api.calls if row[0] == "DELETE"]) == deletes
    api.stage_pods.clear()
    third = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert third["children_absent"] is True
    assert len([row for row in api.calls if row[0] == "DELETE"]) == deletes
    delete_all(api, journal)
    journal.close()


def test_delete_response_loss_reconciles_absence_without_release_claim(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    api.delete_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="delete response loss"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    deletes = len([row for row in api.calls if row[0] == "DELETE"])
    result = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert result["api_object_absent"] is True
    assert result["delete_reissued"] is False
    assert len([row for row in api.calls if row[0] == "DELETE"]) == deletes
    snapshot = journal.snapshot()
    assert snapshot["physical_or_gpu_release_verified"] is False
    assert snapshot["accounting_or_credit_authority"] is False
    journal.close()


def test_replacement_uid_and_authority_drift_fail_closed(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    path = lifecycle._path(journal.plan[0])
    api.objects[path]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="ReplacementProtected|UIDChanged"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    api.objects[path]["metadata"]["uid"] = journal.snapshot()["created"][0]["uid"]
    api.subject = "different"
    with pytest.raises(ValueError, match="SubjectChanged"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    journal.close()


def test_plan_secret_change_scope_change_and_journal_tamper_are_rejected(tmp_path):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    journal.close()
    secret_path = plan / renderer.PLAN_FILES[1]
    secret = json.loads(secret_path.read_text())
    secret["data"]["private.key"] = "changed"
    secret_path.write_bytes(canonical(secret))
    with pytest.raises(ValueError, match="PlanInvalid|ReceiptInvalid"):
        reopen(options, plan, directory)

    fresh = tmp_path / "fresh"
    fresh.mkdir(mode=0o700)
    _target, _source, options, plan, directory, journal = setup(fresh)
    journal.close()
    changed = {**options, "image_id": "sha256:" + "e" * 64}
    with pytest.raises(ValueError, match="CurrentBindingMismatch|PlanInvalid"):
        reopen(changed, plan, directory)
    database = sqlite3.connect(directory / "live-session-lifecycle.sqlite")
    database.execute("DROP TRIGGER scope_update")
    database.execute("UPDATE scope SET body='{}'")
    database.commit()
    database.close()
    with pytest.raises(ValueError, match="ScopeChanged"):
        reopen(options, plan, directory, read_only=True)


def test_session_terminal_is_api_evidence_not_socket_restore(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal)
    result = lifecycle.observe_session(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )
    assert result["session_api_terminal_success"] is True
    snapshot = journal.snapshot()
    assert snapshot["session_api_terminal_success"] is True
    assert snapshot["socket_restore_verified"] is False
    assert snapshot["runtime_synchronized_verified"] is False
    assert snapshot["allocation_or_fence_authority"] is False
    journal.close()


def test_reviewed_terminal_read_unlocks_known_uid_cleanup_after_trial_disappears(
    tmp_path, monkeypatch
):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal)
    del api.namespaces[journal.target["trial_namespace"]]
    head = journal.snapshot()["event_head"]
    journal.close()
    api.calls.clear()
    api.scope_verified = False
    monkeypatch.setattr(lifecycle, "PilotTLSConfig", lambda *args, **kwargs: object())

    result = lifecycle.run_lifecycle_step(
        directory,
        plan,
        options,
        SUBJECT,
        ca_file="/private/ca",
        token_file="/private/token",
        expected_event_head=head,
        action="ObserveSession",
        transport_factory=lambda _config: api,
    )

    assert result["result"]["terminal_observed"] is True
    assert result["cluster_mutation_performed"] is False
    assert result["socket_restore_verified"] is False
    assert result["accounting_or_credit_authority"] is False
    assert all(
        method in {"GET", "LOG"}
        or (
            method == "POST"
            and path in {lifecycle.SELF_SUBJECT_REVIEW, lifecycle.SELF_SUBJECT_ACCESS_REVIEW}
        )
        for method, path in api.calls
    )
    journal = reopen(options, plan, directory, read_only=True)
    assert len(journal.cleanup_plan()) == 7
    journal.close()


def test_session_cleanup_waits_for_coordinator_final_restore_report(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal, success=False)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    coordinator = next(
        row for row in pod["status"]["initContainerStatuses"] if row["name"] == "socket-coordinator"
    )
    coordinator["state"] = {"running": {"startedAt": "2026-09-28T01:02:58Z"}}
    before = journal.snapshot()["event_head"]

    observed = lifecycle.observe_session(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=before,
    )

    assert observed["terminal_observed"] is False
    assert observed["coordinator_final_observed"] is False
    assert journal.snapshot()["event_head"] == before
    with pytest.raises(ValueError, match="SessionRestoreReportRequired"):
        journal.cleanup_plan()
    journal.close()


@pytest.mark.parametrize(
    "case",
    [
        "complete",
        "legacy-gap",
        "missing-duration",
        "wrong-duration",
        "boolean-duration",
        "missing-marker",
        "unplanned",
        "transport-gap",
        "no-terminal-batch",
        "ready-mismatch",
        "observer-restart",
        "observer-sigterm",
        "runtime-shutdown",
        "extra-field",
    ],
)
def test_bounded_capture_requires_exact_planned_report_and_keeps_authority_false(tmp_path, case):
    _target, _source, _options, _plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    # Native sidecar restarts alone are not proof of a failed observation;
    # its exact final restore receipt and the observer outcome remain required.
    pod["status"]["initContainerStatuses"][1]["restartCount"] = 2
    logkey = (journal.target["system_namespace"], pod["metadata"]["name"], "observer")
    report = json.loads(api.logs[logkey])
    report.update(
        state="Gap",
        gap_reason="LocalClose",
        sequence=3,
        observation_end="DurationElapsed",
        duration_seconds=lifecycle.DURATION_SECONDS,
    )
    if case == "legacy-gap":
        del report["observation_end"], report["duration_seconds"]
    elif case == "missing-duration":
        del report["duration_seconds"]
    elif case == "wrong-duration":
        report["duration_seconds"] += 1
    elif case == "boolean-duration":
        report["duration_seconds"] = True
    elif case == "missing-marker":
        del report["observation_end"]
    elif case == "unplanned":
        report["observation_end"] = "Unplanned"
    elif case == "transport-gap":
        report["gap_reason"] = "TransportEOF"
    elif case == "no-terminal-batch":
        report["sequence"] = 2
    elif case == "ready-mismatch":
        report["ready_receipt_sha256"] = "9" * 64
    elif case == "observer-restart":
        pod["status"]["containerStatuses"][0]["restartCount"] = 1
    elif case == "observer-sigterm":
        pod["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 143
    elif case == "runtime-shutdown":
        report.update(state="Closed", gap_reason=None, observation_end="Unplanned")
    elif case == "extra-field":
        report["claim_release"] = True
    api.logs[logkey] = json.dumps(report) + "\n"
    head = journal.snapshot()["event_head"]
    result = lifecycle.observe_session(
        api, journal, expected_subject=SUBJECT, expected_event_head=head
    )
    assert result["session_api_terminal_success"] is (case == "complete")
    recorded = journal.snapshot()
    assert recorded["session_terminal"]["raw_sequence"] == report["sequence"]
    assert recorded["session_terminal"]["raw_head"] == report["head"]
    assert recorded["session_terminal"]["observation_end_reported"] == report.get("observation_end")
    assert not any(
        recorded[field]
        for field in (
            "runtime_synchronized_verified",
            "socket_restore_verified",
            "allocation_or_fence_authority",
            "accounting_or_credit_authority",
            "physical_or_gpu_release_verified",
        )
    )
    journal.close()
    reopened = lifecycle.LiveSessionLifecycleJournal(directory, _plan, _options, SUBJECT)
    try:
        assert reopened.snapshot() == recorded
        with pytest.raises(ValueError, match="HeadChanged"):
            reopened.record_terminal(
                lifecycle.SESSION_INDEX,
                pod["metadata"]["uid"],
                {"accepted": True},
                expected_event_head=head,
            )
        assert reopened.snapshot() == recorded
        with pytest.raises(ValueError, match="SessionObserveStateInvalid"):
            lifecycle.observe_session(
                api, reopened, expected_subject=SUBJECT, expected_event_head=head
            )
        assert reopened.snapshot() == recorded
    finally:
        reopened.close()


def test_independent_recovery_chain_allows_only_failed_session_uid_cleanup(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal, success=False)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    coordinator = next(
        row for row in pod["status"]["initContainerStatuses"] if row["name"] == "socket-coordinator"
    )
    coordinator["state"] = {
        "terminated": {
            "exitCode": 137,
            "reason": "Error",
            "finishedAt": "2026-09-28T01:03:05Z",
        }
    }
    api.logs[
        (journal.target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
    ] = ""
    plan_path, decision_path, receipt_path, impact_path = recovery_files(tmp_path, journal)

    result = lifecycle.record_session_recovery(
        api,
        journal,
        expected_subject=SUBJECT,
        recovery_plan=plan_path,
        recovery_decision=decision_path,
        recovery_receipt=receipt_path,
        post_recovery_host_impact=impact_path,
        expected_event_head=journal.snapshot()["event_head"],
    )

    assert result["recovery_restore_verified"] is True
    snapshot = journal.snapshot()
    assert snapshot["socket_restore_verified"] is True
    assert snapshot["session_api_terminal_success"] is False
    assert journal.cleanup_plan()[0]["uid"] == pod["metadata"]["uid"]
    journal.close()


def test_recovery_chain_source_or_receipt_drift_keeps_cleanup_blocked(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal, success=False)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    api.logs[
        (journal.target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
    ] = ""
    plan_path, decision_path, receipt_path, impact_path = recovery_files(tmp_path, journal)
    receipt = json.loads(receipt_path.read_text())
    receipt["source_id"] = str(uuid4())
    receipt_path.write_bytes(canonical(receipt))

    with pytest.raises(ValueError, match="RecoveryEvidenceInvalid"):
        lifecycle.record_session_recovery(
            api,
            journal,
            expected_subject=SUBJECT,
            recovery_plan=plan_path,
            recovery_decision=decision_path,
            recovery_receipt=receipt_path,
            post_recovery_host_impact=impact_path,
            expected_event_head=journal.snapshot()["event_head"],
        )
    with pytest.raises(ValueError, match="SessionRestoreReportRequired"):
        journal.cleanup_plan()
    journal.close()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("epoch", str(uuid4()), id="epoch"),
        ("deadline", "2026-09-28T01:00:21+00:00"),
        ("ready_file", "/var/lib/gpu-platform/nri-s1/other/nri-runtime-ready.json"),
    ],
)
def test_recovery_chain_rejects_unbound_plan_identity_or_window(tmp_path, field, value):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal, success=False)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    api.logs[
        (journal.target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
    ] = ""
    plan_path, decision_path, receipt_path, impact_path = recovery_files(tmp_path, journal)
    plan = json.loads(plan_path.read_text())
    decision = json.loads(decision_path.read_text())
    receipt = json.loads(receipt_path.read_text())
    plan[field] = value
    decision["plan_sha256"] = digest(plan)
    receipt["plan_sha256"] = digest(plan)
    receipt["decision_sha256"] = digest(decision)
    plan_path.write_bytes(canonical(plan))
    decision_path.write_bytes(canonical(decision))
    receipt_path.write_bytes(canonical(receipt))

    with pytest.raises(ValueError, match="RecoveryEvidenceInvalid"):
        lifecycle.record_session_recovery(
            api,
            journal,
            expected_subject=SUBJECT,
            recovery_plan=plan_path,
            recovery_decision=decision_path,
            recovery_receipt=receipt_path,
            post_recovery_host_impact=impact_path,
            expected_event_head=journal.snapshot()["event_head"],
        )
    with pytest.raises(ValueError, match="SessionRestoreReportRequired"):
        journal.cleanup_plan()
    journal.close()


def test_session_cleanup_rejects_coordinator_receipt_without_restore(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal, success=False)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    key = (journal.target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
    report = json.loads(api.logs[key])
    report["socket_restored"] = False
    body = {name: value for name, value in report.items() if name != "receipt_sha256"}
    report["receipt_sha256"] = lifecycle.digest(body)
    api.logs[key] = json.dumps(report, sort_keys=True) + "\n"

    observed = lifecycle.observe_session(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )

    assert observed["terminal_observed"] is False
    with pytest.raises(ValueError, match="SessionRestoreReportRequired"):
        journal.cleanup_plan()
    journal.close()


def test_nonterminal_stage_is_read_only_and_uses_log_subresource_review(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    job = api.objects[lifecycle._path(journal.plan[lifecycle.STAGE_INDEX])]
    job["status"] = {"active": 1}
    before = journal.snapshot()["event_head"]

    result = lifecycle.observe_stage(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=before,
    )

    assert result == {
        "terminal_observed": False,
        "event_head": before,
        "cluster_mutation_performed": False,
    }
    assert journal.snapshot()["event_head"] == before
    assert {
        "group": "",
        "resource": "pods",
        "verb": "get",
        "namespace": journal.target["system_namespace"],
        "subresource": "log",
    } in api.access_requests
    journal.close()


def test_malformed_session_report_is_durably_rejected(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal)
    pod = api.objects[lifecycle._path(journal.plan[lifecycle.SESSION_INDEX])]
    key = (journal.target["system_namespace"], pod["metadata"]["name"], "observer")
    report = json.loads(api.logs[key])
    report["accounting_eligible"] = True
    api.logs[key] = json.dumps(report, sort_keys=True) + "\n"

    result = lifecycle.observe_session(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_event_head=journal.snapshot()["event_head"],
    )

    assert result["session_api_terminal_success"] is False
    assert result["evidence"]["runtime_synchronized_reported"] is True
    assert journal.snapshot()["session_terminal"]["accepted"] is False
    journal.close()


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("name", "replacement-node"),
        ("architecture", "arm64"),
        ("runtime", "containerd://2.2.4"),
    ),
)
def test_target_node_identity_architecture_and_runtime_drift_fail_closed(tmp_path, field, value):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    if field == "name":
        api.node["metadata"]["name"] = value
    elif field == "architecture":
        api.node["status"]["nodeInfo"]["architecture"] = value
    else:
        api.node["status"]["nodeInfo"]["containerRuntimeVersion"] = value

    with pytest.raises(ValueError, match="TargetChanged"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    assert journal.snapshot()["created_count"] == 0
    journal.close()


@pytest.mark.parametrize("drift", ("subject", "access"))
def test_reconcile_rechecks_bound_subject_and_current_get_access(tmp_path, drift):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.get_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="current GET response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    before = journal.snapshot()["event_head"]
    if drift == "subject":
        api.subject = "different"
        error = "SubjectChanged"
    else:
        api.allowed = False
        error = "AccessDenied"

    with pytest.raises(ValueError, match=error):
        lifecycle.reconcile_create_response(
            api,
            journal,
            expected_subject=SUBJECT,
            expected_event_head=before,
        )
    assert journal.snapshot()["event_head"] == before
    journal.close()


def test_reviewed_step_reverifies_transport_and_reports_only_actual_create(tmp_path, monkeypatch):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.scope_verified = False
    head = journal.snapshot()["event_head"]
    journal.close()
    monkeypatch.setattr(
        lifecycle,
        "PilotTLSConfig",
        lambda target, *, ca_file, token_file: {
            "target": target,
            "ca_file": ca_file,
            "token_file": token_file,
        },
    )

    result = lifecycle.run_lifecycle_step(
        directory,
        plan,
        options,
        SUBJECT,
        ca_file="/private/ca.crt",
        token_file="/private/token",
        expected_event_head=head,
        action="CreateNext",
        transport_factory=lambda _config: api,
    )

    assert result["action"] == "CreateNext"
    assert result["transport"]["two_equal_target_snapshots"] is True
    assert result["actual_create_issued"] is True
    assert result["actual_delete_issued"] is False
    assert result["cluster_mutation_performed"] is True
    assert result["host_source_cleanup_verified"] is False
    assert result["socket_restore_verified"] is False
    assert result["accounting_or_credit_authority"] is False
    status = reopen(options, plan, directory, read_only=True)
    assert status.snapshot()["created_count"] == 1
    status.close()


def test_unknown_create_can_only_be_uid_quarantined_not_adopted(tmp_path):
    _target, _source, options, plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.create_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="create response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    item = journal.plan[0]
    uid = api.objects[lifecycle._path(item)]["metadata"]["uid"]
    head = journal.snapshot()["event_head"]
    deletes = len([row for row in api.calls if row[0] == "DELETE"])

    with pytest.raises(ValueError, match="QuarantineUIDChanged"):
        lifecycle.quarantine_unknown_create(
            api,
            journal,
            expected_subject=SUBJECT,
            expected_uid=str(uuid4()),
            expected_event_head=head,
        )
    assert len([row for row in api.calls if row[0] == "DELETE"]) == deletes

    result = lifecycle.quarantine_unknown_create(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_uid=uid,
        expected_event_head=head,
    )
    assert result["containment_complete"] is True
    assert result["unknown_create_adopted"] is False
    snapshot = journal.snapshot()
    assert snapshot["unknown_create_outcome"] is True
    assert snapshot["unknown_create_quarantined"] is True
    assert snapshot["created_count"] == 0
    assert journal.cleanup_plan() == []
    with pytest.raises(ValueError, match="CleanupIncomplete"):
        journal.write_receipt(directory / "normal-receipt.json")
    receipt, receipt_sha256 = journal.write_quarantine_receipt(
        directory / "quarantine-receipt.json"
    )
    assert len(receipt_sha256) == 64
    assert receipt["lifecycle_accepted"] is False
    assert receipt["containment_complete"] is True
    journal.close()

    status = reopen(options, plan, directory, read_only=True)
    assert status.snapshot()["unknown_create_quarantined"] is True
    status.close()


def test_unknown_quarantine_delete_response_loss_reconciles_without_reissue(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    api.create_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="create response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    uid = api.objects[lifecycle._path(journal.plan[0])]["metadata"]["uid"]
    api.delete_response_loss = "ServiceAccount"
    with pytest.raises(OSError, match="delete response loss"):
        lifecycle.quarantine_unknown_create(
            api,
            journal,
            expected_subject=SUBJECT,
            expected_uid=uid,
            expected_event_head=journal.snapshot()["event_head"],
        )
    deletes = len([row for row in api.calls if row[0] == "DELETE"])

    result = lifecycle.quarantine_unknown_create(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_uid=uid,
        expected_event_head=journal.snapshot()["event_head"],
    )

    assert result["containment_complete"] is True
    assert result["delete_request_issued"] is False
    assert len([row for row in api.calls if row[0] == "DELETE"]) == deletes
    assert journal.snapshot()["unknown_create_quarantined"] is True
    journal.close()


def test_quarantined_later_create_allows_reverse_cleanup_of_known_prefix(tmp_path):
    _target, _source, _options, _plan, directory, journal = setup(tmp_path)
    api = API(journal.target)
    for _index in range(4):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    api.create_response_loss = "NetworkPolicy"
    with pytest.raises(OSError, match="create response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
    uid = api.objects[lifecycle._path(journal.plan[4])]["metadata"]["uid"]

    result = lifecycle.quarantine_unknown_create(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_uid=uid,
        expected_event_head=journal.snapshot()["event_head"],
    )
    assert result["containment_complete"] is True
    deleted = delete_all(api, journal)
    assert [row["index"] for row in deleted] == [3, 2, 1, 0]
    receipt, _digest = journal.write_quarantine_receipt(
        directory / "prefix-quarantine-receipt.json"
    )
    assert receipt["containment_complete"] is True
    assert receipt["lifecycle_accepted"] is False
    assert api.objects == {}
    journal.close()


def test_unknown_session_create_cannot_be_quarantined_before_restore_report(tmp_path):
    _target, _source, _options, _plan, _directory, journal = setup(tmp_path)
    api = API(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    api.create_response_loss = "Pod"
    with pytest.raises(OSError, match="create response loss"):
        create_session(api, journal)
    item = journal.plan[lifecycle.SESSION_INDEX]
    path = lifecycle._path(item)
    uid = api.objects[path]["metadata"]["uid"]
    head = journal.snapshot()["event_head"]

    with pytest.raises(ValueError, match="SessionRestoreReportRequired"):
        lifecycle.quarantine_unknown_create(
            api,
            journal,
            expected_subject=SUBJECT,
            expected_uid=uid,
            expected_event_head=head,
        )
    assert path in api.objects
    assert not any(call[0] == "DELETE" and call[1] == path for call in api.calls)

    session_terminal(api, journal, success=False)
    result = lifecycle.quarantine_unknown_create(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_uid=uid,
        expected_event_head=head,
    )
    assert result["containment_complete"] is True
    assert path not in api.objects
    journal.close()
