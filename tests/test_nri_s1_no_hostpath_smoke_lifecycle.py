"""No-hostPath smoke create, terminal evidence, and UID cleanup survive restart."""

import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from test_nri_s1_secure_import_lifecycle import API as BaseAPI
from test_nri_s1_secure_import_lifecycle import SUBJECT
from test_verify_nri_s1_node_import import Runner, run, scenario

from scripts import nri_s1_no_hostpath_smoke_lifecycle as lifecycle
from scripts import render_nri_s1_no_hostpath_smoke as renderer


class API(BaseAPI):
    def __init__(self, target):
        super().__init__(target)
        self.logs = ""

    def logs_scoped(self, namespace, pod, container):
        self.calls.append(("LOG", f"{namespace}/{pod}/{container}"))
        assert namespace == self.target["trial_namespace"]
        assert pod == renderer.POD_NAME
        assert container == "smoke"
        return self.logs


def setup(tmp_path):
    imported = scenario(tmp_path)
    run(imported, Runner(imported["responses"]))
    pod, binding = renderer.render_plan(
        target=imported["target"],
        import_plan_directory=imported["plan_directory"],
        import_receipt_path=imported["output"],
    )
    smoke_plan = tmp_path / "smoke-plan"
    renderer.write_plan(smoke_plan, pod, target=imported["target"], binding=binding)
    journal_directory = tmp_path / "smoke-journal"
    journal_directory.mkdir(mode=0o700)
    attempt_id = str(uuid4())
    journal = lifecycle.NoHostPathSmokeJournal(
        journal_directory,
        smoke_plan,
        imported["target"],
        imported["plan_directory"],
        imported["output"],
        attempt_id,
        SUBJECT,
    )
    return imported, smoke_plan, journal_directory, attempt_id, journal


def reopen(value, smoke_plan, journal_directory, attempt_id, *, read_only=False):
    return lifecycle.NoHostPathSmokeJournal(
        journal_directory,
        smoke_plan,
        value["target"],
        value["plan_directory"],
        value["output"],
        attempt_id,
        SUBJECT,
        read_only=read_only,
    )


def make_terminal(api, journal, *, success=True, marker=True):
    item = api.objects[lifecycle._path(journal.pod)]
    item["metadata"]["resourceVersion"] = "202"
    item["status"] = {
        "phase": "Succeeded" if success else "Failed",
        "containerStatuses": [
            {
                "name": "smoke",
                "image": journal.header["image_ref"],
                "imageID": journal.header["image_id"],
                "restartCount": 0 if success else 1,
                "state": {
                    "terminated": {
                        "exitCode": 0 if success else 17,
                        "reason": "Completed" if success else "Error",
                        "finishedAt": "2026-09-28T01:02:03Z",
                    }
                },
            }
        ],
    }
    expected = renderer.marker(
        {"image_ref": journal.header["image_ref"], "image_id": journal.header["image_id"]}
    )
    api.logs = (expected if marker else "wrong marker") + "\n"


def create(api, journal):
    return lifecycle.create_smoke(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_head=journal.snapshot()["event_head"],
    )


def observe(api, journal):
    return lifecycle.observe_smoke(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_head=journal.snapshot()["event_head"],
    )


def delete(api, journal):
    return lifecycle.delete_smoke(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_head=journal.snapshot()["event_head"],
    )


def test_success_restart_terminal_and_uid_cleanup_receipt(tmp_path):
    value, smoke_plan, journal_directory, attempt_id, journal = setup(tmp_path)
    api = API(value["target"])
    created = create(api, journal)
    assert created["cluster_object_current"] is True
    uid = created["uid"]
    journal.close()

    journal = reopen(value, smoke_plan, journal_directory, attempt_id)
    make_terminal(api, journal)
    observed = observe(api, journal)
    assert observed["smoke_accepted"] is True
    assert observed["runtime_image_id"] == journal.header["image_id"]
    cleaned = delete(api, journal)
    assert cleaned["api_object_absent"] is True
    assert cleaned["node_image_removed"] is False
    receipt = journal.write_receipt(journal_directory / "receipt.json")
    assert receipt["snapshot"]["smoke_accepted"] is True
    assert (
        receipt["snapshot"]["terminal_evidence"]["runtime_image_id"] == journal.header["image_id"]
    )
    assert len(receipt["snapshot"]["terminal_evidence"]["log_sha256"]) == 64
    assert receipt["snapshot"]["api_object_absent"] is True
    assert receipt["snapshot"]["physical_or_gpu_release_verified"] is False
    assert receipt["snapshot"]["accounting_or_credit_authority"] is False
    assert receipt["snapshot"]["uid"] == uid
    journal.close()

    journal = reopen(value, smoke_plan, journal_directory, attempt_id, read_only=True)
    assert journal.snapshot() == receipt["snapshot"]
    journal.close()
    assert api.objects == {}


def test_terminal_accepts_only_docker_canonical_spelling_of_pinned_image(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    make_terminal(api, journal)
    status = api.objects[lifecycle._path(journal.pod)]["status"]["containerStatuses"][0]
    status["image"] = "docker.io/library/" + journal.header["image_ref"]

    assert observe(api, journal)["smoke_accepted"] is True
    delete(api, journal)
    journal.close()


def test_terminal_rejects_different_image_name_even_with_matching_config_id(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    make_terminal(api, journal)
    status = api.objects[lifecycle._path(journal.pod)]["status"]["containerStatuses"][0]
    status["image"] = "docker.io/library/different:tag"

    with pytest.raises(ValueError, match="NoHostPathSmokeLifecycleTerminalInvalid"):
        observe(api, journal)
    delete(api, journal)
    journal.close()


def test_api_added_cni_annotations_do_not_change_expected_smoke_identity(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)

    class CNIAPI(API):
        def request(self, method, path, body=None, *, patch=False):
            response = super().request(method, path, body, patch=patch)
            if method == "POST" and path.endswith("/pods"):
                extras = {
                    "cni.projectcalico.org/containerID": "a" * 64,
                    "cni.projectcalico.org/podIP": "",
                }
                response["metadata"].setdefault("annotations", {}).update(extras)
                self.objects[lifecycle._path(journal.pod)]["metadata"].setdefault(
                    "annotations", {}
                ).update(extras)
            return response

    api = CNIAPI(value["target"])
    created = create(api, journal)
    assert created["cluster_object_current"] is True
    delete(api, journal)
    journal.close()


def test_api_omitted_false_host_flags_are_defaults_but_true_is_rejected(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)

    class DefaultingAPI(API):
        def request(self, method, path, body=None, *, patch=False):
            response = super().request(method, path, body, patch=patch)
            if method == "POST" and path.endswith("/pods"):
                stored = self.objects[lifecycle._path(journal.pod)]
                for field in ("hostIPC", "hostNetwork", "hostPID"):
                    response["spec"].pop(field, None)
                    stored["spec"].pop(field, None)
            return response

    api = DefaultingAPI(value["target"])
    created = create(api, journal)
    assert created["cluster_object_current"] is True
    item = api.objects[lifecycle._path(journal.pod)]
    item["spec"]["hostPID"] = True
    with pytest.raises(ValueError, match="NoHostPathSmokeCurrentPodChanged"):
        observe(api, journal)
    item["spec"].pop("hostPID")
    delete(api, journal)
    journal.close()


def test_unknown_create_response_blocks_retry_and_cleanup(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    api.create_response_loss = "Pod"
    with pytest.raises(OSError, match="create response loss"):
        create(api, journal)
    assert journal.snapshot()["unknown_create_outcome"] is True
    with pytest.raises(ValueError, match="CreateAlreadyStarted"):
        create(api, journal)
    with pytest.raises(ValueError, match="UnknownOrMissingCreate"):
        delete(api, journal)
    posts = [call for call in api.calls if call[0] == "POST" and call[1].endswith("/pods")]
    assert len(posts) == 1
    journal.close()


def test_durable_response_reconciles_only_lost_followup_get(tmp_path):
    value, smoke_plan, directory, attempt, journal = setup(tmp_path)
    api = API(value["target"])
    api.get_response_loss = "Pod"
    with pytest.raises(OSError, match="current GET response loss"):
        create(api, journal)
    assert journal.snapshot()["unconfirmed_create_current"] is True
    journal.close()

    journal = reopen(value, smoke_plan, directory, attempt)
    result = lifecycle.reconcile_create(
        api,
        journal,
        expected_subject=SUBJECT,
        expected_head=journal.snapshot()["event_head"],
    )
    assert result["current_get_reconciled"] is True
    assert journal.snapshot()["unconfirmed_create_current"] is False
    assert len([call for call in api.calls if call[0] == "POST" and call[1].endswith("/pods")]) == 1
    delete(api, journal)
    journal.close()


@pytest.mark.parametrize(
    "failure",
    ["exit", "marker", "image", "spec", "subject", "access"],
)
def test_terminal_failure_or_current_authority_change_never_accepts(tmp_path, failure):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    make_terminal(api, journal, success=failure != "exit", marker=failure != "marker")
    item = api.objects[lifecycle._path(journal.pod)]
    if failure == "image":
        item["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "f" * 64
    elif failure == "spec":
        item["spec"]["containers"][0]["securityContext"]["privileged"] = True
    elif failure == "subject":
        api.subject = "replacement"
    elif failure == "access":
        api.allowed = False
    if failure in {"exit", "marker"}:
        result = observe(api, journal)
        assert result["smoke_accepted"] is False
        assert journal.snapshot()["terminal_observed"] is True
    else:
        with pytest.raises(ValueError):
            observe(api, journal)
        assert journal.snapshot()["terminal_observed"] is False
    if failure == "spec":
        item["spec"] = copy.deepcopy(journal.pod["spec"])
    elif failure == "subject":
        api.subject = SUBJECT
    elif failure == "access":
        api.allowed = True
    delete(api, journal)
    receipt = journal.write_receipt(journal.directory / "receipt.json")
    assert receipt["snapshot"]["smoke_accepted"] is False
    journal.close()


def test_running_is_read_only_pending_and_stale_head_cannot_accept(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    current = api.objects[lifecycle._path(journal.pod)]
    current["status"] = {"phase": "Running"}
    head = journal.snapshot()["event_head"]
    result = lifecycle.observe_smoke(api, journal, expected_subject=SUBJECT, expected_head=head)
    assert result["terminal_observed"] is False
    assert journal.snapshot()["event_head"] == head

    make_terminal(api, journal)
    journal.begin_delete(head)
    with pytest.raises(ValueError, match="HeadChanged|ObserveStateInvalid"):
        lifecycle.observe_smoke(api, journal, expected_subject=SUBJECT, expected_head=head)
    delete(api, journal)
    journal.close()


def test_delete_response_loss_reconciles_absence_without_second_delete(tmp_path):
    value, smoke_plan, directory, attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    make_terminal(api, journal)
    observe(api, journal)
    api.delete_response_loss = "Pod"
    with pytest.raises(OSError, match="delete response loss"):
        delete(api, journal)
    assert journal.snapshot()["unknown_delete_outcome"] is True
    journal.close()

    journal = reopen(value, smoke_plan, directory, attempt)
    result = delete(api, journal)
    assert result["reconciled_after_response_loss"] is True
    assert result["api_object_absent"] is True
    assert len([call for call in api.calls if call[0] == "DELETE"]) == 1
    journal.close()


def test_replacement_uid_and_target_drift_block_cleanup(tmp_path):
    value, _plan, _directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    current = api.objects[lifecycle._path(journal.pod)]
    current["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError, match="ReplacementProtected"):
        delete(api, journal)
    current["metadata"]["uid"] = journal.snapshot()["uid"]
    api.node["status"]["nodeInfo"]["bootID"] = str(uuid4())
    with pytest.raises(ValueError, match="TargetChanged"):
        delete(api, journal)
    assert journal.snapshot()["delete_intent_durable"] is False
    journal.close()


def test_competing_create_intent_has_one_winner_and_journal_is_immutable(tmp_path):
    value, smoke_plan, directory, attempt, seed = setup(tmp_path)
    seed.close()
    barrier = Barrier(2)

    def writer():
        journal = reopen(value, smoke_plan, directory, attempt)
        barrier.wait()
        try:
            try:
                return journal.begin_create(lifecycle.ZERO)
            except ValueError as error:
                return str(error)
        finally:
            journal.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "NoHostPathSmokeLifecycleHeadChanged"]

    journal = reopen(value, smoke_plan, directory, attempt)
    with pytest.raises(sqlite3.DatabaseError, match="immutable event"):
        journal.c.execute("UPDATE events SET body='{}' WHERE seq=1")
    with pytest.raises(sqlite3.DatabaseError, match="retained scope"):
        journal.c.execute("DELETE FROM scope")
    assert journal.snapshot()["unknown_create_outcome"] is True
    journal.close()


def test_receipt_requires_cleanup_and_is_o_excl(tmp_path):
    value, _plan, directory, _attempt, journal = setup(tmp_path)
    api = API(value["target"])
    create(api, journal)
    with pytest.raises(ValueError, match="CleanupIncomplete"):
        journal.write_receipt(directory / "receipt.json")
    delete(api, journal)
    first = journal.write_receipt(directory / "receipt.json")
    assert first["snapshot"]["terminal_observed"] is False
    assert journal.verify_receipt(directory / "receipt.json") == first
    with pytest.raises(ValueError, match="ReceiptWriteFailed"):
        journal.write_receipt(directory / "receipt.json")
    changed = json.loads((directory / "receipt.json").read_text())
    changed["snapshot"]["smoke_accepted"] = True
    (directory / "receipt.json").write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        journal.verify_receipt(directory / "receipt.json")
    journal.close()


def test_scope_or_source_change_cannot_reopen_journal(tmp_path):
    value, smoke_plan, directory, attempt, journal = setup(tmp_path)
    journal.close()
    target = copy.deepcopy(value["target"])
    target["boot_id"] = str(uuid4())
    with pytest.raises(ValueError, match="ImportBindingInvalid|ReceiptInvalid"):
        lifecycle.NoHostPathSmokeJournal(
            directory,
            smoke_plan,
            target,
            value["plan_directory"],
            value["output"],
            attempt,
            SUBJECT,
        )

    plan = json.loads((smoke_plan / renderer.PLAN_FILE).read_text())
    plan["spec"]["hostNetwork"] = True
    (smoke_plan / renderer.PLAN_FILE).write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="PlanInvalid"):
        reopen(value, smoke_plan, directory, attempt)


def test_run_step_verifies_transport_scope_and_head_before_one_create(tmp_path):
    value, smoke_plan, directory, attempt, journal = setup(tmp_path)
    journal.close()
    api = API(value["target"])
    api.scope_verified = False

    def factory(_config):
        return api

    result = lifecycle.run_step(
        directory,
        smoke_plan,
        value["target"],
        value["plan_directory"],
        value["output"],
        attempt,
        SUBJECT,
        ca_file="/tmp/synthetic-ca-not-opened-by-factory",
        token_file="/tmp/synthetic-token-not-opened-by-factory",
        expected_event_head=lifecycle.ZERO,
        action="Create",
        transport_factory=factory,
    )
    assert result["actual_create_issued"] is True
    assert result["actual_delete_issued"] is False
    assert result["transport"]["two_equal_target_snapshots"] is True
    assert result["result"]["cluster_object_current"] is True
    assert result["node_image_mutation_performed"] is False
    assert result["accounting_or_credit_authority"] is False
    assert len([call for call in api.calls if call[0] == "POST" and call[1].endswith("/pods")]) == 1

    api.scope_verified = False
    with pytest.raises(ValueError, match="HeadChanged"):
        lifecycle.run_step(
            directory,
            smoke_plan,
            value["target"],
            value["plan_directory"],
            value["output"],
            attempt,
            SUBJECT,
            ca_file="/tmp/synthetic-ca-not-opened-by-factory",
            token_file="/tmp/synthetic-token-not-opened-by-factory",
            expected_event_head=lifecycle.ZERO,
            action="Create",
            transport_factory=factory,
        )
