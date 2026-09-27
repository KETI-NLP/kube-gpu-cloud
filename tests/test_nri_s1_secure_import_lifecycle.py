"""Secure import object creation and cleanup remain UID-bound across restart."""

import base64
import copy
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_agent.kubernetes_http import KubernetesError
from test_render_nri_s1_secure_import import NOW, options, private, target

from scripts import nri_s1_secure_import_lifecycle as lifecycle
from scripts import render_nri_s1_secure_import as renderer

SUBJECT = "system:serviceaccount:gpu-platform-pilot-system-v0201:import-operator"


def setup(tmp_path):
    plan = tmp_path / "plan"
    renderer.write_plan(plan, renderer.render_plan(**options()), target=target())
    journal_dir = tmp_path / "journal"
    journal_dir.mkdir(mode=0o700)
    attempt = str(uuid4())
    journal = lifecycle.SecureImportLifecycleJournal(
        journal_dir,
        plan,
        target(),
        attempt,
        SUBJECT,
    )
    return plan, journal_dir, attempt, journal


def namespace(name, uid):
    return {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": name, "uid": uid},
    }


class API:
    def __init__(self, target_value):
        self.target = copy.deepcopy(target_value)
        self.scope_verified = True
        self.scope = {key: self.target[key] for key in ("context", "server", "ca_sha256")}
        self.subject = SUBJECT
        self.allowed = True
        self.objects = {}
        self.calls = []
        self.create_response_loss = None
        self.get_response_loss = None
        self.delete_response_loss = None
        self.async_delete = False
        self.vanish_after_delete_get = False
        self.deleted_pending = set()
        self.node = {
            "apiVersion": "v1",
            "kind": "Node",
            "metadata": {"name": self.target["node"], "uid": self.target["node_uid"]},
            "spec": {},
            "status": {
                "nodeInfo": {
                    "bootID": self.target["boot_id"],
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
        self.namespaces = {
            "kube-system": namespace("kube-system", self.target["cluster_uid"]),
            self.target["system_namespace"]: namespace(
                self.target["system_namespace"], self.target["system_namespace_uid"]
            ),
            self.target["trial_namespace"]: namespace(
                self.target["trial_namespace"], self.target["trial_namespace_uid"]
            ),
        }

    def request(self, method, path, body=None, *, patch=False):
        assert patch is False
        self.calls.append((method, path))
        if method == "GET" and path.startswith("/api/v1/namespaces/"):
            name = path.rsplit("/", 1)[-1]
            if name in self.namespaces:
                return copy.deepcopy(self.namespaces[name])
        if method == "GET" and path == "/api/v1/nodes/" + self.target["node"]:
            return copy.deepcopy(self.node)
        if method == "POST" and path == lifecycle.SELF_SUBJECT_REVIEW:
            return {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": self.subject}},
            }
        if method == "POST" and path == lifecycle.SELF_SUBJECT_ACCESS_REVIEW:
            return {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": copy.deepcopy(body["spec"]),
                "status": {"allowed": self.allowed},
            }
        if method == "GET":
            if path not in self.objects:
                raise KubernetesError(404)
            if path in self.deleted_pending:
                self.deleted_pending.remove(path)
                item = self.objects.pop(path)
                return copy.deepcopy(item)
            if self.get_response_loss == self.objects[path]["kind"]:
                self.get_response_loss = None
                raise OSError("simulated current GET response loss")
            return copy.deepcopy(self.objects[path])
        if method == "POST":
            item = copy.deepcopy(body)
            item_path = lifecycle._path(item)
            if item_path in self.objects:
                raise KubernetesError(409)
            item["metadata"]["uid"] = str(uuid4())
            item["metadata"]["resourceVersion"] = str(len(self.objects) + 100)
            self.objects[item_path] = item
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
            item["metadata"]["deletionTimestamp"] = "2026-09-27T00:00:00Z"
        elif self.vanish_after_delete_get:
            item["metadata"]["deletionTimestamp"] = "2026-09-27T00:00:00Z"
            self.deleted_pending.add(path)
        else:
            del self.objects[path]
        if self.delete_response_loss == kind:
            self.delete_response_loss = None
            raise OSError("simulated delete response loss")
        return 200, {
            "apiVersion": "v1",
            "kind": "Status",
            "status": "Success",
            "code": 200,
        }


def create_all(api, journal):
    return [
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
        for _index in range(4)
    ]


def delete_all(api, journal):
    return [
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT) for _index in range(4)
    ]


def reopen(plan, journal_dir, attempt, *, read_only=False):
    return lifecycle.SecureImportLifecycleJournal(
        journal_dir,
        plan,
        target(),
        attempt,
        SUBJECT,
        read_only=read_only,
    )


def test_full_create_restart_reverse_uid_cleanup_and_secret_free_receipt(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    api = API(target())
    created = create_all(api, journal)
    assert [row["kind"] for row in created] == list(lifecycle.KINDS)
    assert journal.snapshot()["plan_fully_created"] is True
    journal.close()

    journal = reopen(plan, journal_dir, attempt)
    deleted = delete_all(api, journal)
    assert [row["index"] for row in deleted] == [3, 2, 1, 0]
    snapshot = journal.snapshot()
    assert snapshot["ephemeral_objects_cleanup_complete"] is True
    assert snapshot["node_image_import_verified"] is False
    assert snapshot["physical_gpu_release_verified"] is False
    receipt_path = journal_dir / "receipt.json"
    receipt, receipt_digest = journal.write_receipt(receipt_path)
    assert len(receipt_digest) == 64
    assert receipt["snapshot"] == snapshot
    journal.close()

    token = b"a" * 64
    encoded = base64.b64encode(token)
    assert token not in (journal_dir / "secure-import-lifecycle.sqlite").read_bytes()
    assert encoded not in (journal_dir / "secure-import-lifecycle.sqlite").read_bytes()
    assert token not in receipt_path.read_bytes()
    assert encoded not in receipt_path.read_bytes()
    assert api.objects == {}


def test_create_response_loss_survives_restart_and_blocks_retry_cleanup(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    api = API(target())
    api.create_response_loss = "ConfigMap"
    with pytest.raises(OSError, match="create response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    head = journal.snapshot()["event_head"]
    assert journal.snapshot()["unknown_create_outcome"] is True
    journal.close()

    journal = reopen(plan, journal_dir, attempt)
    assert journal.snapshot()["event_head"] == head
    with pytest.raises(ValueError, match="UnknownCreateOutcome"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    with pytest.raises(ValueError, match="UnknownCreateOutcome"):
        journal.cleanup_plan()
    assert (
        len([call for call in api.calls if call[0] == "POST" and call[1].endswith("configmaps")])
        == 1
    )
    journal.close()


def test_two_writers_record_one_create_intent(tmp_path):
    plan, journal_dir, attempt, seed = setup(tmp_path)
    seed.close()
    barrier = Barrier(2)

    def writer():
        journal = reopen(plan, journal_dir, attempt)
        barrier.wait()
        try:
            return journal.begin_create(0)
        finally:
            journal.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "UnknownCreateOutcome"]
    journal = reopen(plan, journal_dir, attempt)
    assert journal.c.execute("SELECT count(*) FROM events").fetchone()[0] == 1
    journal.close()


def test_durable_create_response_can_reconcile_only_lost_followup_get(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    api = API(target())
    api.get_response_loss = "ConfigMap"
    with pytest.raises(OSError, match="current GET response loss"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    snapshot = journal.snapshot()
    assert snapshot["unknown_create_outcome"] is False
    assert snapshot["unconfirmed_create_current"] is True
    with pytest.raises(ValueError, match="CreateCurrentUnconfirmed"):
        journal.cleanup_plan()
    journal.close()

    journal = reopen(plan, journal_dir, attempt)
    result = lifecycle.reconcile_create_response(api, journal, expected_subject=SUBJECT)
    assert result["create_response_was_durable"] is True
    assert result["current_get_reconciled"] is True
    assert journal.snapshot()["unconfirmed_create_current"] is False
    assert (
        len([call for call in api.calls if call[0] == "POST" and call[1].endswith("configmaps")])
        == 1
    )
    assert (
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)["api_object_absent"]
        is True
    )
    journal.close()


def test_partial_known_create_can_cleanup_but_never_claim_import(tmp_path):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    created = lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    assert created["kind"] == "ConfigMap"
    cleanup = journal.cleanup_plan()
    assert [(row["index"], row["uid"]) for row in cleanup] == [(0, created["uid"])]
    result = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert result["api_object_absent"] is True
    snapshot = journal.snapshot()
    assert snapshot["ephemeral_objects_cleanup_complete"] is True
    assert snapshot["plan_fully_created"] is False
    assert snapshot["node_image_import_verified"] is False
    journal.close()


def test_delete_response_loss_reconciles_only_api_absence_after_restart(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    api = API(target())
    create_all(api, journal)
    api.delete_response_loss = "Pod"
    with pytest.raises(OSError, match="delete response loss"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert journal.snapshot()["unknown_delete_outcome"] is True
    journal.close()

    journal = reopen(plan, journal_dir, attempt)
    result = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert result == {
        "index": 3,
        "uid": journal.snapshot()["created"][3]["uid"],
        "reconciled_after_response_loss": True,
        "api_object_absent": True,
        "physical_or_node_release_verified": False,
    }
    assert journal.snapshot()["unknown_delete_outcome"] is False
    assert (
        len([call for call in api.calls if call == ("DELETE", lifecycle._path(journal.plan[3]))])
        == 1
    )
    journal.close()


def test_delete_disappearance_between_followup_get_and_inventory_is_reconciled(tmp_path):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    create_all(api, journal)
    api.vanish_after_delete_get = True

    first = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert first["api_object_absent"] is False
    assert journal.snapshot()["unknown_delete_outcome"] is True
    deletes = len([call for call in api.calls if call[0] == "DELETE"])

    complete = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert complete["reconciled_after_response_loss"] is True
    assert complete["api_object_absent"] is True
    assert len([call for call in api.calls if call[0] == "DELETE"]) == deletes
    journal.close()


def test_foreground_delete_terminating_uid_is_polled_without_reissue(tmp_path):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    create_all(api, journal)
    api.async_delete = True

    first = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert first["api_object_absent"] is False
    assert journal.snapshot()["unknown_delete_outcome"] is True
    deletes = len([call for call in api.calls if call[0] == "DELETE"])

    pending = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert pending["deletion_in_progress"] is True
    assert pending["delete_reissued"] is False
    assert len([call for call in api.calls if call[0] == "DELETE"]) == deletes

    del api.objects[lifecycle._path(journal.plan[3])]
    complete = lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert complete["reconciled_after_response_loss"] is True
    assert complete["api_object_absent"] is True
    journal.close()


def test_replacement_uid_is_never_deleted_or_adopted(tmp_path):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    create_all(api, journal)
    path = lifecycle._path(journal.plan[3])
    api.objects[path]["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="ReplacementProtected"):
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)
    assert not any(call[0] == "DELETE" for call in api.calls)
    assert journal.snapshot()["unknown_delete_outcome"] is False
    journal.close()


@pytest.mark.parametrize("change", ["subject", "access", "boot", "scope"])
def test_current_subject_access_target_and_transport_rechecked_before_intent(tmp_path, change):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    if change == "subject":
        api.subject = "other"
        message = "SubjectChanged"
    elif change == "access":
        api.allowed = False
        message = "AccessDenied"
    elif change == "boot":
        api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
        message = "TargetChanged"
    else:
        api.scope["server"] = "https://other.invalid"
        message = "TransportScopeMismatch"
    with pytest.raises(ValueError, match=message):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    assert journal.snapshot()["event_head"] == lifecycle.ZERO
    assert api.objects == {}
    journal.close()


def test_expired_transfer_plan_blocks_more_create_but_not_known_uid_cleanup(tmp_path):
    _plan, _journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    expired = NOW + timedelta(hours=2)
    with pytest.raises(ValueError, match="SecureImportReceiptInvalid"):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=expired)
    assert len(journal.cleanup_plan()) == 1
    assert (
        lifecycle.delete_next_object(api, journal, expected_subject=SUBJECT)["api_object_absent"]
        is True
    )
    journal.close()


def test_plan_tamper_scope_rebind_private_and_read_only_are_rejected(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    journal.close()
    secret = plan / "02-secret.json"
    raw = secret.read_bytes()
    secret.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="SecureImportReceiptInvalid"):
        reopen(plan, journal_dir, attempt)
    secret.write_bytes(raw)
    with pytest.raises(ValueError, match="ScopeChanged"):
        lifecycle.SecureImportLifecycleJournal(
            journal_dir,
            plan,
            target(),
            str(uuid4()),
            SUBJECT,
        )
    changed_target = target()
    changed_target["server"] = "https://other.example.invalid/k8s/clusters/local"
    with pytest.raises(ValueError, match="ScopeChanged"):
        lifecycle.SecureImportLifecycleJournal(
            journal_dir,
            plan,
            changed_target,
            attempt,
            SUBJECT,
        )
    journal = reopen(plan, journal_dir, attempt, read_only=True)
    with pytest.raises(ValueError, match="ReadOnly"):
        journal.begin_create(0)
    journal.close()
    journal_dir.chmod(0o750)
    with pytest.raises(ValueError, match="PrivateDirectoryRequired"):
        reopen(plan, journal_dir, attempt)


def test_immutable_chain_corruption_and_receipt_precondition(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    with pytest.raises(ValueError, match="CleanupIncomplete"):
        journal.write_receipt(journal_dir / "receipt.json")
    journal.begin_create(0)
    with pytest.raises(sqlite3.DatabaseError):
        journal.c.execute("UPDATE events SET body='{}' WHERE seq=1")
    journal.c.execute(
        "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES(?,?,?,?)",
        (2, "{}", "0" * 64, "0" * 64),
    )
    journal.close()
    with pytest.raises(ValueError, match="JournalCorrupt"):
        reopen(plan, journal_dir, attempt)


def test_journal_never_persists_secret_even_after_secret_create_response(tmp_path):
    _plan, journal_dir, _attempt, journal = setup(tmp_path)
    api = API(target())
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=NOW)
    journal.close()
    database = (journal_dir / "secure-import-lifecycle.sqlite").read_bytes()
    token = b"a" * 64
    assert token not in database
    assert base64.b64encode(token) not in database
    assert hashlib.sha256(token).hexdigest().encode() not in database


def test_cli_initializes_explicitly_and_status_is_read_only(tmp_path, capsys):
    plan = tmp_path / "plan"
    renderer.write_plan(plan, renderer.render_plan(**options()), target=target())
    journal_dir = tmp_path / "journal"
    journal_dir.mkdir(mode=0o700)
    target_file = private(tmp_path / "target.json", renderer.canonical(target()))
    attempt = str(uuid4())
    common = [
        "--journal-directory",
        str(journal_dir),
        "--plan-directory",
        str(plan),
        "--target",
        str(target_file),
        "--attempt-id",
        attempt,
        "--expected-subject",
        SUBJECT,
    ]

    with pytest.raises(FileNotFoundError):
        lifecycle.main([*common, "--status"])
    assert list(journal_dir.iterdir()) == []

    lifecycle.main([*common, "--initialize"])
    initialized = json.loads(capsys.readouterr().out)
    assert initialized["initialized"] is True
    assert initialized["cluster_mutation_performed"] is False
    database = journal_dir / "secure-import-lifecycle.sqlite"
    before = database.read_bytes()

    lifecycle.main([*common, "--status"])
    status = json.loads(capsys.readouterr().out)
    assert status["event_head"] == lifecycle.ZERO
    assert database.read_bytes() == before


def test_step_runner_verifies_two_snapshots_and_head_before_create_delete(tmp_path):
    plan, journal_dir, attempt, journal = setup(tmp_path)
    journal.close()
    api = API(target())
    ca_file = private(tmp_path / "cluster-ca.pem", b"test-ca")
    token_file = private(tmp_path / "cluster-token", b"test-token")
    factories = []

    def factory(config):
        assert config.target == target()
        api.scope_verified = False
        factories.append(config)
        return api

    created = lifecycle.run_lifecycle_step(
        journal_dir,
        plan,
        target(),
        attempt,
        SUBJECT,
        ca_file=str(ca_file),
        token_file=str(token_file),
        expected_event_head=lifecycle.ZERO,
        action="CreateNext",
        now=NOW,
        transport_factory=factory,
    )
    assert created["contract"] == lifecycle.STEP_CONTRACT
    assert created["transport"]["two_equal_target_snapshots"] is True
    assert created["actual_create_issued"] is True
    assert created["actual_delete_issued"] is False
    assert created["current_subject_and_access_verified"] is True
    assert created["accounting_or_credit_authority"] is False
    assert "test-token" not in json.dumps(created)
    assert len(factories) == 1

    with pytest.raises(ValueError, match="HeadChanged"):
        lifecycle.run_lifecycle_step(
            journal_dir,
            plan,
            target(),
            attempt,
            SUBJECT,
            ca_file=str(ca_file),
            token_file=str(token_file),
            expected_event_head=lifecycle.ZERO,
            action="DeleteNext",
            transport_factory=factory,
        )
    assert len(factories) == 1

    deleted = lifecycle.run_lifecycle_step(
        journal_dir,
        plan,
        target(),
        attempt,
        SUBJECT,
        ca_file=str(ca_file),
        token_file=str(token_file),
        expected_event_head=created["event_head_after"],
        action="DeleteNext",
        transport_factory=factory,
    )
    assert deleted["actual_create_issued"] is False
    assert deleted["actual_delete_issued"] is True
    assert deleted["current_subject_and_access_verified"] is True
    assert deleted["result"]["api_object_absent"] is True
    assert deleted["physical_or_gpu_release_verified"] is False
    assert api.objects == {}


def test_step_runner_requires_explicit_initialization_before_network(tmp_path):
    plan = tmp_path / "plan"
    renderer.write_plan(plan, renderer.render_plan(**options()), target=target())
    journal_dir = tmp_path / "journal"
    journal_dir.mkdir(mode=0o700)
    called = False

    def factory(_config):
        nonlocal called
        called = True
        return API(target())

    with pytest.raises(ValueError, match="InitializationRequired"):
        lifecycle.run_lifecycle_step(
            journal_dir,
            plan,
            target(),
            str(uuid4()),
            SUBJECT,
            ca_file=str(tmp_path / "unused-ca"),
            token_file=str(tmp_path / "unused-token"),
            expected_event_head=lifecycle.ZERO,
            action="CreateNext",
            now=NOW,
            transport_factory=factory,
        )
    assert called is False
    assert list(journal_dir.iterdir()) == []


def test_transport_target_drift_during_two_snapshot_promotion_fails_closed():
    class DriftingAPI(API):
        def __init__(self, target_value):
            super().__init__(target_value)
            self.scope_verified = False
            self.node_reads = 0

        def request(self, method, path, body=None, *, patch=False):
            if method == "GET" and path == "/api/v1/nodes/" + self.target["node"]:
                self.node_reads += 1
                if self.node_reads == 2:
                    self.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
            return super().request(method, path, body, patch=patch)

    api = DriftingAPI(target())
    with pytest.raises(ValueError, match="TargetChanged"):
        lifecycle.verify_transport_target(api, target())
    assert api.scope_verified is False
    assert not any(call[0] in {"POST", "DELETE"} for call in api.calls)
