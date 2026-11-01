"""Local CAS lifecycle with fault-injected Kubernetes; no native host/source mutations."""

# ruff: noqa: F811
import copy
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_prepare_observation_node_relay import local, plan, private_file  # noqa: F401

from scripts import run_observation_node_relay as lifecycle
from scripts.prepare_observation_node_relay import PLAN


@pytest.fixture
def prepared(tmp_path, local):
    value = plan(local)
    directory = tmp_path / "private-plan"
    directory.mkdir(mode=0o700)
    private_file(directory / PLAN, canonical(value))
    return directory, value


def journal(prepared, *, read_only=False):
    return lifecycle.RelayJournal(prepared[0], prepared[1]["plan_sha256"], read_only=read_only)


class API:
    def __init__(self):
        self.objects, self.calls, self.log_bodies = {}, [], {}
        self.subject_current = self.namespace_current = self.node_current = True
        self.permission = True
        self.fail_create = self.fail_current = self.fail_delete = False
        self.replace_delete = False
        self.delay_delete = False

    def current(self, target, item, verb, *, creation=False, logs=False):
        self.calls.append(("current", item["kind"], verb, creation, logs))
        if not self.subject_current or not self.namespace_current or not self.permission:
            raise ValueError("FixtureAuthorityChanged")
        if creation and not self.node_current:
            raise ValueError("FixtureNodeChanged")
        if self.fail_current and any(c[0] == "create" for c in self.calls):
            raise OSError("fixture lost post-create current read")
        return digest(target)

    def optional(self, item):
        self.calls.append(("get", lifecycle.path(item)))
        return copy.deepcopy(self.objects.get(lifecycle.path(item)))

    def create(self, item, *, dry_run=False):
        self.calls.append(("dry-run" if dry_run else "create", lifecycle.path(item)))
        value = copy.deepcopy(item)
        if dry_run:
            # Native dry-run does not promise durable UID/resourceVersion.
            value["metadata"].pop("uid", None)
            value["metadata"].pop("resourceVersion", None)
        else:
            value["metadata"].update(uid=str(uuid4()), resourceVersion="101")
            self.objects[lifecycle.path(item)] = copy.deepcopy(value)
            if self.fail_create:
                raise OSError("fixture POST committed but response dropped")
        return value

    def delete(self, item, object_uid):
        self.calls.append(("delete", lifecycle.path(item), object_uid))
        stored = self.objects[lifecycle.path(item)]
        assert stored["metadata"]["uid"] == object_uid
        if not self.delay_delete:
            self.objects.pop(lifecycle.path(item))
        if self.replace_delete:
            replacement = copy.deepcopy(stored)
            replacement["metadata"]["uid"] = str(uuid4())
            self.objects[lifecycle.path(item)] = replacement
        if self.fail_delete:
            raise OSError("fixture DELETE committed but response dropped")
        return {
            "apiVersion": "v1",
            "kind": "Status",
            "status": "Success",
            "details": {"uid": object_uid},
        }

    def logs(self, item):
        self.calls.append(("logs", lifecycle.path(item)))
        return self.log_bodies[lifecycle.path(item)]


def head(j):
    return j.snapshot()["event_head"]


def call(function, api, j):
    return function(api, j, head(j))


def terminal(api, j, index, *, success=True):
    item = api.objects[lifecycle.path(j.items[index])]
    item["status"] = {
        "phase": "Succeeded" if success else "Failed",
        "containerStatuses": [
            {
                "name": "relay",
                "imageID": j.plan["image_id"],
                "restartCount": 0,
                "state": {"terminated": {"exitCode": 0 if success else 1}},
            }
        ],
        "initContainerStatuses": [
            {
                "name": "private-input",
                "imageID": j.plan["image_id"],
                "restartCount": 0,
                "state": {"terminated": {"exitCode": 0}},
            }
        ],
    }
    report = {
        "delivered": j.plan["target"]["retained_batches"] if index == 3 else 0,
        "submitted": 0,
        "retained": j.plan["target"]["retained_batches"],
        "acknowledged": j.plan["target"]["retained_batches"],
        "archive_witnesses": j.plan["target"]["retained_batches"],
        "before_database_sha256": "a" * 64 if index == 3 else "b" * 64,
        "after_database_sha256": "b" * 64,
        "head_hash": j.plan["target"]["head_hash"],
        "source_private_key_read": False,
        "accounting_eligible": False,
        "execution_enabled": False,
    }
    api.log_bodies[lifecycle.path(j.items[index])] = canonical(report) + b"\n"


def first_ready(api, j):
    call(lifecycle.dry_run, api, j)
    for _ in range(4):
        call(lifecycle.create_next, api, j)


def accepted(api, j):
    first_ready(api, j)
    terminal(api, j, 3)
    call(lifecycle.observe, api, j)
    call(lifecycle.create_next, api, j)
    terminal(api, j, 4)
    call(lifecycle.observe, api, j)


def test_two_pods_accepted_restart_private_history_and_reverse_known_uid_cleanup(prepared):
    j, api = journal(prepared), API()
    try:
        accepted(api, j)
        assert j.snapshot()["relay_restart_accepted"]
        responses = j.snapshot()["objects"]
        before = head(j)
        call(lifecycle.create_next, api, j)
        assert head(j) == before
        j.close()
        j = journal(prepared)
        for _ in range(5):
            call(lifecycle.delete_next, api, j)
        result = j.snapshot()
        assert result["cleanup_api_absence_verified"] and not result["physical_release_verified"]
        assert not result["accounting_eligible"] and not result["execution_enabled"]
        deletes = [x for x in api.calls if x[0] == "delete"]
        assert [x[1] for x in deletes] == [lifecycle.path(item) for item in reversed(j.items)]
        assert [x[2] for x in deletes] == [s["response"]["uid"] for s in reversed(responses)]
        assert not api.objects
        raw = (prepared[0] / lifecycle.JOURNAL).read_bytes()
        assert b"fixture-sensitive-token" not in raw
        assert b"Zml4dHVyZS1zZW5zaXRpdmUtdG9rZW4=" not in raw
        assert "fixture-sensitive-token" not in json.dumps(result)
    finally:
        j.close()


@pytest.mark.parametrize("rejected_index", range(5))
def test_server_admission_rejection_leaves_no_intent_and_preserves_plan_on_restart(
    prepared, rejected_index
):
    """RBAC permission does not imply admission; do not create a partial relay."""
    j, api = journal(prepared), API()
    original = api.create
    plan_bytes = (prepared[0] / PLAN).read_bytes()
    attempts = 0

    def reject(item, *, dry_run=False):
        nonlocal attempts
        assert dry_run
        if attempts == rejected_index:
            raise ValueError("FixtureAdmissionForbidden")
        attempts += 1
        return original(item, dry_run=True)

    api.create = reject
    try:
        initial_head = head(j)
        with pytest.raises(ValueError, match="FixtureAdmissionForbidden"):
            call(lifecycle.dry_run, api, j)
        assert head(j) == initial_head
        assert not j.snapshot()["dry_run_verified"]
        assert not any(s["intent"] or s["response"] for s in j.snapshot()["objects"])
        assert not api.objects
        assert not any(c[0] in {"create", "delete", "logs"} for c in api.calls)
        assert (prepared[0] / PLAN).read_bytes() == plan_bytes
        j.close()
        j = journal(prepared)
        with pytest.raises(ValueError, match="HeadChanged"):
            call(lifecycle.create_next, api, j)
        assert not any(s["intent"] for s in j.snapshot()["objects"])
        # A later authorized retry must run every server admission check again.
        api.create = original
        call(lifecycle.dry_run, api, j)
        assert j.snapshot()["dry_run_verified"]
        assert not any(s["intent"] for s in j.snapshot()["objects"])
        assert not api.objects
        assert (prepared[0] / PLAN).read_bytes() == plan_bytes
    finally:
        j.close()


def test_dry_run_uid_and_empty_ingress_native_defaults_not_false_barriers(prepared):
    j, api = journal(prepared), API()
    original = api.create

    def native(item, **kwargs):
        value = original(item, **kwargs)
        if item["kind"] == "NetworkPolicy":
            value["spec"].pop("ingress", None) if item["spec"].get("ingress") == [] else None
        if item["kind"] == "Pod":
            for name in ("hostIPC", "hostPID", "hostNetwork"):
                value["spec"].pop(name, None)
            value["spec"]["containers"][0]["volumeMounts"][1].pop("readOnly")
            if not kwargs.get("dry_run"):
                api.objects[lifecycle.path(item)] = copy.deepcopy(value)
        return value

    api.create = native
    try:
        call(lifecycle.dry_run, api, j)
        for _ in range(4):
            call(lifecycle.create_next, api, j)
        assert sum(s["current"] for s in j.snapshot()["objects"]) == 4
    finally:
        j.close()


@pytest.mark.parametrize("admission", [False, True])
@pytest.mark.parametrize("index", [3, 4])
def test_native_omitted_mount_false_keeps_pinned_plan_and_response_bytes(
    prepared, admission, index
):
    item = copy.deepcopy(prepared[1]["objects"][index])
    value = copy.deepcopy(item)
    value["metadata"].update(uid=str(uuid4()), resourceVersion="103")
    value["spec"]["containers"][0]["volumeMounts"][1].pop("readOnly")
    pinned_bytes, response_bytes = canonical(item), canonical(value)
    result = lifecycle.safe_object(item, value, admission=admission)
    assert result["uid"] == (None if admission else value["metadata"]["uid"])
    assert canonical(item) == pinned_bytes and canonical(value) == response_bytes


@pytest.mark.parametrize("admission", [False, True])
@pytest.mark.parametrize("value", [True, None, 0, 1, "false", []])
def test_native_outbox_mount_false_rejects_changed_or_non_boolean_value(prepared, admission, value):
    item = copy.deepcopy(prepared[1]["objects"][3])
    actual = copy.deepcopy(item)
    actual["metadata"].update(uid=str(uuid4()), resourceVersion="103")
    actual["spec"]["containers"][0]["volumeMounts"][1]["readOnly"] = value
    with pytest.raises(ValueError, match="ObjectChanged"):
        lifecycle.safe_object(item, actual, admission=admission)


@pytest.mark.parametrize("admission", [False, True])
@pytest.mark.parametrize("value", ["missing", False, None, 0, 1, "true"])
def test_native_input_mount_must_remain_explicit_boolean_read_only(prepared, admission, value):
    item = copy.deepcopy(prepared[1]["objects"][3])
    actual = copy.deepcopy(item)
    actual["metadata"].update(uid=str(uuid4()), resourceVersion="103")
    mount = actual["spec"]["initContainers"][0]["volumeMounts"][1]
    if value == "missing":
        mount.pop("readOnly")
    else:
        mount["readOnly"] = value
    with pytest.raises(ValueError, match="ObjectChanged"):
        lifecycle.safe_object(item, actual, admission=admission)


@pytest.mark.parametrize("stage", range(5))
def test_uncertain_create_commit_or_missing_name_never_reposts_adopts_or_deletes(prepared, stage):
    j, api = journal(prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        for _ in range(stage):
            call(lifecycle.create_next, api, j)
        if stage == 4:
            terminal(api, j, 3)
            call(lifecycle.observe, api, j)
        api.fail_create = True
        with pytest.raises(OSError):
            call(lifecycle.create_next, api, j)
        first_count = sum(x[0] == "create" for x in api.calls)
        j.close()
        j = journal(prepared)
        for exists in (True, False):
            if not exists:
                api.objects.pop(lifecycle.path(j.items[stage]))
            for function in (lifecycle.create_next, lifecycle.delete_next):
                with pytest.raises(ValueError, match="UnknownCreateOutcome"):
                    call(function, api, j)
        assert sum(x[0] == "create" for x in api.calls) == first_count
        assert not any(x[0] == "delete" for x in api.calls)
    finally:
        j.close()


def test_durable_create_response_can_reconcile_after_current_read_failure(prepared):
    j, api = journal(prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        api.fail_current = True
        with pytest.raises(OSError):
            call(lifecycle.create_next, api, j)
        state = j.snapshot()["objects"][0]
        assert state["response"] is not None and not state["current"]
        j.close()
        j = journal(prepared)
        api.fail_current = False
        result = call(lifecycle.create_next, api, j)
        assert result["objects"][0]["current"]
        assert sum(x[0] == "create" for x in api.calls) == 1
    finally:
        j.close()


def test_known_response_cleanup_does_not_need_postcreate_current_or_healthy_old_boot(prepared):
    j, api = journal(prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        api.fail_current = True
        with pytest.raises(OSError):
            call(lifecycle.create_next, api, j)
        api.fail_current = False
        api.node_current = False
        assert call(lifecycle.delete_next, api, j)["cleanup_api_absence_verified"]
        assert not j.snapshot()["physical_release_verified"]
    finally:
        j.close()


@pytest.mark.parametrize("scope", ["subject", "namespace", "permission", "node"])
def test_current_authority_rechecked_before_each_create_and_never_claims_success(prepared, scope):
    j, api = journal(prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        setattr(
            api,
            {
                "subject": "subject_current",
                "namespace": "namespace_current",
                "permission": "permission",
                "node": "node_current",
            }[scope],
            False,
        )
        before = head(j)
        with pytest.raises(ValueError):
            call(lifecycle.create_next, api, j)
        assert head(j) == before and not any(x[0] == "create" for x in api.calls)
    finally:
        j.close()


def test_second_pod_requires_first_accepted_and_running_is_not_terminal(prepared):
    j, api = journal(prepared), API()
    try:
        first_ready(api, j)
        before = head(j)
        assert call(lifecycle.observe, api, j)["event_head"] == before
        with pytest.raises(ValueError, match="FirstRelayNotAccepted"):
            call(lifecycle.create_next, api, j)
        assert not any(x[0] == "create" and x[1] == lifecycle.path(j.items[4]) for x in api.calls)
        terminal(api, j, 3, success=False)
        call(lifecycle.observe, api, j)
        with pytest.raises(ValueError, match="FirstRelayNotAccepted"):
            call(lifecycle.create_next, api, j)
        for _ in range(4):
            call(lifecycle.delete_next, api, j)
        assert (
            j.snapshot()["cleanup_api_absence_verified"]
            and not j.snapshot()["relay_restart_accepted"]
        )
    finally:
        j.close()


@pytest.mark.parametrize(
    "fault",
    [
        "image",
        "restart",
        "duplicate-status",
        "authority",
        "head",
        "bool-count",
        "missing-witness",
        "upload",
        "duplicate-json",
        "oversize",
        "unknown-field",
    ],
)
def test_terminal_and_log_drift_cannot_be_accepted(prepared, fault):
    j, api = journal(prepared), API()
    try:
        first_ready(api, j)
        terminal(api, j, 3)
        row = api.objects[lifecycle.path(j.items[3])]
        report = json.loads(api.log_bodies[lifecycle.path(j.items[3])])
        if fault == "image":
            row["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "f" * 64
        elif fault == "restart":
            row["status"]["containerStatuses"][0]["restartCount"] = True
        elif fault == "duplicate-status":
            row["status"]["initContainerStatuses"][0]["name"] = "relay"
        elif fault == "authority":
            report["execution_enabled"] = True
        elif fault == "head":
            report["head_hash"] = "f" * 64
        elif fault == "bool-count":
            report["submitted"] = False
        elif fault == "missing-witness":
            report["archive_witnesses"] -= 1
        elif fault == "upload":
            report["submitted"] = 1
        elif fault == "unknown-field":
            report["arbitrary"] = "fixture-private-extra"
        api.log_bodies[lifecycle.path(j.items[3])] = canonical(report)
        if fault == "duplicate-json":
            api.log_bodies[lifecycle.path(j.items[3])] = canonical(report)[:-1] + b',"delivered":0}'
        elif fault == "oversize":
            api.log_bodies[lifecycle.path(j.items[3])] = b"x" * 32769
        if fault in {"image", "restart", "duplicate-status"}:
            call(lifecycle.observe, api, j)
        else:
            with pytest.raises(ValueError):
                call(lifecycle.observe, api, j)
        assert not j.snapshot()["relay_restart_accepted"]
        assert (
            j.snapshot()["objects"][3]["terminal"] is None
            or not j.snapshot()["objects"][3]["terminal"]["accepted"]
        )
    finally:
        j.close()


def test_second_pod_db_digest_must_match_first_and_own_before_after(prepared):
    j, api = journal(prepared), API()
    try:
        first_ready(api, j)
        terminal(api, j, 3)
        call(lifecycle.observe, api, j)
        call(lifecycle.create_next, api, j)
        terminal(api, j, 4)
        report = json.loads(api.log_bodies[lifecycle.path(j.items[4])])
        report.update(before_database_sha256="c" * 64, after_database_sha256="c" * 64)
        api.log_bodies[lifecycle.path(j.items[4])] = canonical(report)
        with pytest.raises(ValueError, match="RestartOutboxChanged"):
            call(lifecycle.observe, api, j)
        assert not j.snapshot()["relay_restart_accepted"]
    finally:
        j.close()


@pytest.mark.parametrize("stage", range(5))
def test_uncertain_delete_requeries_known_uid_absence_and_preserves_foreign_resources(
    prepared, stage
):
    j, api = journal(prepared), API()
    try:
        accepted(api, j)
        for _ in range(stage):
            call(lifecycle.delete_next, api, j)
        api.fail_delete = True
        with pytest.raises(OSError):
            call(lifecycle.delete_next, api, j)
        count = sum(x[0] == "delete" for x in api.calls)
        j.close()
        j = journal(prepared)
        api.fail_delete = False
        call(lifecycle.delete_next, api, j)
        assert sum(x[0] == "delete" for x in api.calls) == count
        assert j.snapshot()["objects"][4 - stage]["absent"]
    finally:
        j.close()


def test_delete_retry_only_same_uid_with_current_authority_and_no_creation_health_gate(prepared):
    j, api = journal(prepared), API()
    try:
        accepted(api, j)
        api.delay_delete = api.fail_delete = True
        with pytest.raises(OSError):
            call(lifecycle.delete_next, api, j)
        api.permission = False
        with pytest.raises(ValueError):
            call(lifecycle.delete_next, api, j)
        api.permission = True
        api.node_current = False
        api.delay_delete = api.fail_delete = False
        call(lifecycle.delete_next, api, j)
        deletes = [x for x in api.calls if x[0] == "delete"]
        assert len(deletes) == 2 and deletes[0][2] == deletes[1][2]
        assert j.snapshot()["objects"][4]["absent"]
    finally:
        j.close()


@pytest.mark.parametrize("when", ["before", "after"])
def test_replacement_uid_never_adopted_or_deleted(prepared, when):
    j, api = journal(prepared), API()
    try:
        accepted(api, j)
        if when == "before":
            api.objects[lifecycle.path(j.items[4])]["metadata"]["uid"] = str(uuid4())
        else:
            api.replace_delete = True
        with pytest.raises(ValueError, match="ReplacementObject"):
            call(lifecycle.delete_next, api, j)
        replacement_uid = api.objects[lifecycle.path(j.items[4])]["metadata"]["uid"]
        assert all(x[2] != replacement_uid for x in api.calls if x[0] == "delete")
        assert not j.snapshot()["cleanup_api_absence_verified"]
    finally:
        j.close()


def test_two_current_operators_race_one_cas_intent_and_one_create(prepared):
    api = API()
    j = journal(prepared)
    call(lifecycle.dry_run, api, j)
    expected = head(j)
    j.close()

    def create(_):
        own = journal(prepared)
        try:
            try:
                lifecycle.create_next(api, own, expected)
                return True
            except ValueError:
                return False
        finally:
            own.close()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create, range(16)))
    assert sum(results) == 1 and sum(x[0] == "create" for x in api.calls) == 1


@pytest.mark.parametrize(
    "fault", ["scope", "schema", "event", "head", "hardlink", "public", "symlink"]
)
def test_private_history_corruption_or_unsafe_file_rejected(prepared, fault):
    j = journal(prepared)
    call(lifecycle.dry_run, API(), j)
    j.close()
    path = prepared[0] / lifecycle.JOURNAL
    if fault in {"scope", "schema", "event", "head"}:
        with sqlite3.connect(path) as c:
            if fault == "scope":
                c.execute("DROP TRIGGER scope_update")
                c.execute("UPDATE scope SET body='{}'")
            elif fault == "schema":
                c.execute("DROP TRIGGER event_delete")
            else:
                definition = c.execute(
                    "SELECT sql FROM sqlite_schema WHERE name='event_update'"
                ).fetchone()[0]
                c.execute("DROP TRIGGER event_update")
                c.execute(
                    "UPDATE events SET "
                    + ("body='{}'" if fault == "event" else "event_hash='invalid'")
                )
                c.execute(definition)
    elif fault == "hardlink":
        os.link(path, prepared[0] / "alias")
    elif fault == "public":
        path.chmod(0o644)
    else:
        moved = prepared[0] / "original.sqlite"
        path.rename(moved)
        path.symlink_to(moved)
    with pytest.raises((ValueError, OSError)):
        journal(prepared, read_only=True)


def test_readonly_history_and_sql_triggers_preserve_immutable_rows(prepared):
    j = journal(prepared)
    call(lifecycle.dry_run, API(), j)
    for statement in (
        "UPDATE scope SET body='{}'",
        "DELETE FROM scope",
        "UPDATE events SET body='{}'",
        "DELETE FROM events",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            j.c.execute(statement)
    j.close()
    j = journal(prepared, read_only=True)
    try:
        with pytest.raises(ValueError, match="ReadOnly"):
            j.record({"phase": "DryRun", "target_sha256": digest(j.plan["target"])}, head(j))
    finally:
        j.close()


def test_cli_init_status_no_credentials_output_and_external_actions_need_scoped_flag(prepared):
    directory, value = prepared
    command = [sys.executable, "-B", "-m", "scripts.run_observation_node_relay"]
    options = ["--directory", str(directory), "--plan-sha256", value["plan_sha256"]]
    for action in ("init", "status"):
        result = subprocess.run(
            [*command, action, *options], capture_output=True, text=True, timeout=30
        )
        assert result.returncode == 0, result.stderr
        assert not json.loads(result.stdout)["execution_enabled"]
        assert "fixture-sensitive-token" not in result.stdout + result.stderr
    result = subprocess.run(
        [*command, "dry-run", *options], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 1 and result.stdout == ""
    assert json.loads(result.stderr) == {"error": "NodeRelayLifecycleFailed"}
    assert str(directory) not in result.stderr


@pytest.mark.parametrize(
    "field",
    [
        "privileged",
        "extra-container",
        "extra-volume",
        "token",
        "host-network",
        "extra-secret",
        "empty-NP",
    ],
)
def test_native_object_drift_no_known_uid_authority(field, prepared):
    item = copy.deepcopy(
        prepared[1]["objects"][0 if field == "extra-secret" else 1 if field == "empty-NP" else 3]
    )
    value = copy.deepcopy(item)
    value["metadata"].update(uid=str(uuid4()), resourceVersion="103")
    if field == "privileged":
        value["spec"]["containers"][0]["securityContext"]["privileged"] = True
    elif field == "extra-container":
        value["spec"]["containers"].append(copy.deepcopy(value["spec"]["containers"][0]))
    elif field == "extra-volume":
        value["spec"]["volumes"].append({"name": "host", "hostPath": {"path": "/"}})
    elif field == "token":
        value["spec"]["automountServiceAccountToken"] = True
    elif field == "host-network":
        value["spec"]["hostNetwork"] = True
    elif field == "extra-secret":
        value["data"]["private.key"] = "fixture-foreign"
    else:
        value["spec"]["ingress"] = [{}]
    with pytest.raises(ValueError, match="ObjectChanged"):
        lifecycle.safe_object(item, value)


def test_native_delete_options_uid_only_and_no_timeout_physical_release_inference():
    object_uid = str(uuid4())
    options = lifecycle._delete_options(object_uid)
    assert options["preconditions"] == {"uid": object_uid}
    assert "resourceVersion" not in options["preconditions"]


def native_client(target, fault=None):
    client = lifecycle.RelayKubernetes.__new__(lifecycle.RelayKubernetes)
    calls = []

    def run(args, *, body=None):
        calls.append((args, body))
        if args[0] == "auth":
            value = {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
                "status": {"userInfo": {"username": target["expected_subject"]}},
            }
            if fault == "subject":
                value["status"]["userInfo"]["username"] = "foreign"
            elif fault == "subject-kind":
                value["kind"] = "Status"
        elif args[0] == "create":
            assert args == [
                "create",
                "--raw",
                "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
                "-f",
                "-",
            ]
            request = json.loads(body)
            assert request["kind"] == "SelfSubjectAccessReview"
            value = {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "status": {"allowed": True},
            }
            if fault == "permission":
                value["status"]["allowed"] = False
            elif fault == "permission-kind":
                value["kind"] = "Status"
        elif args[-1].startswith("/api/v1/namespaces/"):
            name = args[-1].rsplit("/", 1)[-1]
            field = (
                "cluster_uid"
                if name == "kube-system"
                else "relay_namespace_uid"
                if name == target.get("relay_namespace")
                else "namespace_uid"
            )
            value = {"metadata": {"uid": target[field]}}
            role = (
                "cluster"
                if name == "kube-system"
                else "relay-namespace"
                if name == target.get("relay_namespace")
                else "namespace"
            )
            if fault == role:
                value["metadata"]["uid"] = str(uuid4())
            elif fault == role + "-deleting":
                value["metadata"]["deletionTimestamp"] = "2026-10-03T00:00:00Z"
        else:
            assert args[-1] == "/api/v1/nodes/" + target["node"]
            value = {
                "metadata": {"uid": target["node_uid"]},
                "spec": {},
                "status": {
                    "nodeInfo": {"bootID": target["boot_id"]},
                    "conditions": [{"type": "Ready", "status": "True"}],
                },
            }
            if fault == "node":
                value["metadata"]["uid"] = str(uuid4())
            elif fault == "boot":
                value["status"]["nodeInfo"]["bootID"] = str(uuid4())
            elif fault == "cordoned":
                value["spec"]["unschedulable"] = True
            elif fault == "ready":
                value["status"]["conditions"][0]["status"] = "Unknown"
        return canonical(value)

    client._run = run
    return client, calls


@pytest.mark.parametrize("index", [0, 1, 3])
@pytest.mark.parametrize("verb", ["create", "get", "delete"])
def test_native_current_check_uses_exact_group_resource_subject_namespace_and_node(
    prepared, index, verb
):
    target = prepared[1]["target"]
    client, calls = native_client(target)
    client.current(target, prepared[1]["objects"][index], verb, creation=verb == "create")
    request = next(json.loads(body) for args, body in calls if args[0] == "create")
    attr = request["spec"]["resourceAttributes"]
    assert attr == {
        "namespace": target["namespace"],
        "group": "networking.k8s.io" if index == 1 else "",
        "resource": {0: "secrets", 1: "networkpolicies", 3: "pods"}[index],
        "verb": verb,
    }
    assert any(args[-1].startswith("/api/v1/nodes/") for args, _ in calls) == (verb == "create")


@pytest.mark.parametrize(
    "fault",
    [
        "subject",
        "subject-kind",
        "permission",
        "permission-kind",
        "cluster",
        "namespace",
        "namespace-deleting",
        "node",
        "boot",
        "cordoned",
        "ready",
    ],
)
def test_native_current_changes_or_malformed_authority_fail(prepared, fault):
    target = prepared[1]["target"]
    client, _ = native_client(target, fault)
    with pytest.raises(ValueError):
        client.current(target, prepared[1]["objects"][3], "create", creation=True)


def test_native_pod_log_permission_is_subresource_and_cleanup_skips_unhealthy_node(prepared):
    target = prepared[1]["target"]
    client, calls = native_client(target, "boot")
    client.current(target, prepared[1]["objects"][3], "get", logs=True)
    request = next(json.loads(body) for args, body in calls if args[0] == "create")
    assert request["spec"]["resourceAttributes"]["subresource"] == "log"
    assert not any(args[-1].startswith("/api/v1/nodes/") for args, _ in calls)


@pytest.mark.parametrize("creation", [False, True])
@pytest.mark.parametrize("failure", ["denied", "lost", "malformed", "duplicate"])
def test_native_raw_review_fresh_after_success_no_cache_retry_or_fallback(
    prepared, creation, failure
):
    target, item = prepared[1]["target"], prepared[1]["objects"][3]
    client, calls = native_client(target)
    client.current(target, item, "get", creation=creation)
    original, attempts = client._run, []

    def revoked(args, *, body=None):
        if args[0] != "create":
            return original(args, body=body)
        attempts.append((args, body))
        if failure == "lost":
            raise ValueError("PilotOidcKubernetesUnavailable")
        if failure == "malformed":
            return b'{"kind":"Status","status":{"allowed":true}}'
        if failure == "duplicate":
            return (
                b'{"apiVersion":"authorization.k8s.io/v1",'
                b'"kind":"SelfSubjectAccessReview",'
                b'"status":{"allowed":false,"allowed":true}}'
            )
        return canonical(
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "status": {"allowed": False},
            }
        )

    client._run = revoked
    with pytest.raises(ValueError):
        client.current(target, item, "get", creation=creation)
    assert len(attempts) == 1
    first = next((args, body) for args, body in calls if args[0] == "create")
    assert attempts[0] == first


def test_native_optional_forbidden_is_not_404_and_delete_body_is_uid_precondition(prepared):
    client = lifecycle.RelayKubernetes.__new__(lifecycle.RelayKubernetes)
    item = prepared[1]["objects"][0]
    calls = []

    def run(args, *, body=None):
        calls.append((args, body))
        if args[0] == "get":
            raise ValueError("fixture Forbidden")
        return canonical({"kind": "Status", "status": "Success"})

    client._run = run
    with pytest.raises(ValueError):
        client.optional(item)
    object_uid = str(uuid4())
    client.delete(item, object_uid)
    args, body = calls[-1]
    assert args[0] == "delete" and args[2] == lifecycle.path(item)
    assert json.loads(body)["preconditions"] == {"uid": object_uid}


@pytest.mark.parametrize("uid_in_body", [False, True])
def test_delete_status_success_is_request_bound_without_requiring_redundant_uid(
    prepared, uid_in_body
):
    j, api = journal(prepared), API()
    original = api.delete

    def deleted(item, object_uid):
        reply = original(item, object_uid)
        if not uid_in_body:
            reply.pop("details")
        return reply

    api.delete = deleted
    try:
        call(lifecycle.dry_run, api, j)
        call(lifecycle.create_next, api, j)
        assert call(lifecycle.delete_next, api, j)["cleanup_api_absence_verified"]
        assert not j.snapshot()["physical_release_verified"]
    finally:
        j.close()
