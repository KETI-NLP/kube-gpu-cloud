"""Local recovery core only: fake Kubernetes CAS, never runtime/fence authority."""

import base64
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical
from test_pilot_gateway_bundle import install_fixture
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_bundle import value as parent_value

from scripts import pilot_gateway_recovery as recovery
from scripts import pilot_serving_gateway_process as startup
from scripts import release_pilot_serving_gateway as gateway
from scripts.install_release_pilot_bundle import object_key


class API:
    def __init__(self, objects):
        self.objects = copy.deepcopy(objects)
        self.posts = self.dry_runs = self.guards = self.barriers = 0
        self.revoked = self.busy = False
        self.failure = None
        self.pause_entered = self.pause_release = None

    def guard(self, value):
        self.guards += 1
        if self.revoked:
            raise ValueError("TEST current authority revoked")

    def require_quiescence(self, value):
        self.barriers += 1
        if self.busy:
            raise ValueError("TEST runtime or DB consumers still present")

    def get(self, key):
        return copy.deepcopy(self.objects.get(tuple(key)))

    def dry_run(self, request):
        self.dry_runs += 1
        if self.failure == "dry-run":
            raise ValueError("TEST dry-run failure")
        if self.pause_entered:
            self.pause_entered.set()
            assert self.pause_release.wait(10)

    def replace(self, request):
        self.posts += 1
        key = tuple(object_key(request))
        current = self.objects[key]
        assert current["metadata"]["uid"] == request["metadata"]["uid"]
        assert current["metadata"]["resourceVersion"] == request["metadata"]["resourceVersion"]
        if self.failure == "before":
            raise TimeoutError("TEST response unknown before effect")
        self.objects[key] = copy.deepcopy(request)
        self.objects[key]["metadata"]["resourceVersion"] = str(
            int(current["metadata"]["resourceVersion"]) + 1
        )
        if self.failure == "after":
            raise TimeoutError("TEST response lost after effect")
        return self.get(key)


@pytest.fixture
def case(prepared):
    installer, remote = install_fixture(prepared)
    try:
        parent = parent_value(prepared)
        parent.update(
            api_tls={k: base64.b64encode(v).decode() for k, v in prepared.api_tls.items()},
            engine_tls={k: base64.b64encode(v).decode() for k, v in prepared.engine_tls.items()},
            startup_source=prepared.source,
        )
        current = copy.deepcopy(parent["plan"])
        current["node"]["boot_id"] = str(uuid4())
        for peer, address in (("database", "10.42.1.21"), ("identity", "10.42.1.31")):
            current[peer]["address"] = address
            current["peer_pods"][peer]["uid"] = str(uuid4())
        anchors = list(remote.objects.values())
        plan = recovery.build(
            parent, current, anchors, [p["metadata"]["uid"] for p in remote.pods], str(uuid4())
        )
        directory = prepared.tmp / "recovery"
        directory.mkdir(mode=0o700)
        yield plan, API(remote.objects), directory, remote, prepared
    finally:
        installer.close()


def test_plan_preserves_originals_keys_roles_TLS_and_only_declared_peer_refresh(case):
    plan, api, _, _, _ = case
    before = canonical(plan)
    assert recovery.validate(plan) == plan
    assert api.posts == 0 and before == canonical(plan)
    original = gateway.names(plan["parent"]["plan"])
    for key in ("api", "worker"):
        assert plan["config_names"][key] != original[key + "-config"]
        row = plan["changes"]["pause-" + key]
        assert row["desired"]["replicas"] == 0
        assert plan["changes"]["resume-" + key]["desired"]["replicas"] == 1
        assert (
            row["desired"]["template"]["spec"]["containers"]
            == row["original"]["template"]["spec"]["containers"]
        )


@pytest.mark.parametrize(
    "fault",
    [
        "gateway",
        "namespace",
        "node",
        "image",
        "DB-CA",
        "DB-port",
        "OIDC-name",
        "kubernetes",
        "frontend",
    ],
)
def test_refresh_cannot_expand_identity_trust_or_destinations_beyond_new_DB_OIDC_addresses(
    case, fault
):
    plan, api, _, _, _ = case
    changed = copy.deepcopy(plan["current_plan"])
    if fault == "gateway":
        changed["gateway_id"] = str(uuid4())
    elif fault == "namespace":
        changed["namespace"] = "gpu-platform-other"
    elif fault == "node":
        changed["node"]["uid"] = str(uuid4())
    elif fault == "image":
        changed["image"]["config_id"] = "sha256:" + "b" * 64
    elif fault == "DB-CA":
        changed["database"]["ca_sha256"] = "b" * 64
    elif fault == "DB-port":
        changed["database"]["port"] = 5433
    elif fault == "OIDC-name":
        changed["identity"]["server_name"] = "foreign.example.test"
    elif fault == "kubernetes":
        changed["kubernetes"]["address"] = "10.1.92.14"
    else:
        changed["frontend_address"] = "10.1.92.2"
    with pytest.raises(ValueError):
        recovery.build(
            plan["parent"], changed, plan["originals"], plan["retired_uids"], plan["generation"]
        )
    assert api.posts == 0


def test_all_five_CAS_steps_and_replays_preserve_old_projections(case):
    plan, api, directory, _, _ = case
    original = copy.deepcopy(api.objects)
    for step in recovery.ORDER:
        assert recovery.cas_step(api, directory, plan, step)["CAS"] == 1
        assert recovery.cas_step(api, directory, plan, step)["CAS"] == 0
    assert api.posts == 5 and api.barriers >= 3
    for step in recovery.ORDER:
        assert recovery.cas_step(api, directory, plan, step)["CAS"] == 0
    assert api.posts == 5
    for key, obj in original.items():
        if key[0] not in {"Deployment", "NetworkPolicy"}:
            assert api.objects[key] == obj


@pytest.mark.parametrize("failure", ["before", "after"])
def test_response_loss_reopens_same_intent_without_repeat_CAS(case, failure):
    plan, api, directory, _, _ = case
    api.failure = failure
    with pytest.raises(TimeoutError):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 1 and (directory / "intent-pause-api.json").exists()
    api.failure = None
    if failure == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            recovery.cas_step(api, directory, plan, "pause-api")
    else:
        assert recovery.cas_step(api, directory, plan, "pause-api")["CAS"] == 0
    assert api.posts == 1


@pytest.mark.parametrize("fault", ["revoked", "UID", "spec", "deleting", "version"])
def test_current_changes_fail_before_any_external_effect(case, fault):
    plan, api, directory, _, _ = case
    row = api.objects[tuple(plan["changes"]["pause-api"]["key"])]
    if fault == "revoked":
        api.revoked = True
    elif fault == "UID":
        row["metadata"]["uid"] = str(uuid4())
    elif fault == "spec":
        row["spec"]["replicas"] = 2
    elif fault == "deleting":
        row["metadata"]["deletionTimestamp"] = "2026-11-01T00:00:00Z"
    else:
        row["metadata"]["resourceVersion"] = ""
    with pytest.raises(ValueError):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 0


def test_positive_runtime_and_DB_quiescence_required_before_policy_and_resume(case):
    plan, api, directory, _, _ = case
    for step in recovery.ORDER[:2]:
        recovery.cas_step(api, directory, plan, step)
    api.busy = True
    with pytest.raises(ValueError, match="consumers still present"):
        recovery.cas_step(api, directory, plan, "policy")
    assert api.posts == 2 and not (directory / "intent-policy.json").exists()
    api.busy = False
    recovery.cas_step(api, directory, plan, "policy")
    api.busy = True
    with pytest.raises(ValueError):
        recovery.cas_step(api, directory, plan, "resume-api")
    assert api.posts == 3


def test_dry_run_failure_can_retry_because_no_effect_or_intent_was_issued(case):
    plan, api, directory, _, _ = case
    api.failure = "dry-run"
    with pytest.raises(ValueError):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 0 and not (directory / "intent-pause-api.json").exists()
    api.failure = None
    assert recovery.cas_step(api, directory, plan, "pause-api")["CAS"] == 1


def test_concurrent_writer_stops_before_second_CAS(case):
    plan, api, directory, _, _ = case
    api.pause_entered, api.pause_release = Event(), Event()
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(recovery.cas_step, api, directory, plan, "pause-api")
        try:
            assert api.pause_entered.wait(10)
            with pytest.raises(ValueError, match="AlreadyRunning"):
                recovery.cas_step(api, directory, plan, "pause-api")
        finally:
            api.pause_release.set()
        assert first.result(timeout=10)["CAS"] == 1
    assert api.posts == 1


def fresh(case):
    plan, _, _, remote, _ = case
    pods = copy.deepcopy(remote.pods)
    for pod, key in zip(pods, ("api", "worker"), strict=True):
        pod["metadata"]["uid"] = str(uuid4())
        pod["spec"] = copy.deepcopy(plan["changes"]["resume-" + key]["desired"]["template"]["spec"])
    return pods, copy.deepcopy(remote.sets)


def test_fresh_configuration_binds_new_UIDs_and_unchanged_role_inputs(case):
    plan, api, _, _, _ = case
    pods, sets = fresh(case)
    result = recovery.fresh_activation(plan, pods, sets)
    assert api.posts == 0 and not result["execution_or_release_or_accounting_authority"]
    assert result["binding"]["pod"]["uid"] == pods[0]["metadata"]["uid"]
    for document, key, role in zip(
        result["documents"], ("api", "worker"), recovery.ROLES, strict=True
    ):
        assert document["metadata"]["name"] == plan["config_names"][key]
        assert document["immutable"] is True
        config = json.loads(base64.b64decode(document["data"]["config.json"]))
        manifest = json.loads(base64.b64decode(document["data"]["gateway-startup.json"]))
        assert config["oidc"]["connect_address"] == plan["current_plan"]["identity"]["address"]
        assert all(
            manifest["files"][name] == hashlib.sha256(base64.b64decode(raw)).hexdigest()
            for name, raw in plan["parent"]["role_inputs"][role].items()
        )


@pytest.mark.parametrize("fault", ["retired", "restart", "image", "template", "owner", "extra"])
def test_foreign_or_restarted_Pod_cannot_receive_new_generation_configuration(case, fault):
    plan, _, _, _, _ = case
    pods, sets = fresh(case)
    if fault == "retired":
        pods[0]["metadata"]["uid"] = plan["retired_uids"][0]
    elif fault == "restart":
        pods[0]["status"]["containerStatuses"][0]["restartCount"] = 1
    elif fault == "image":
        pods[0]["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "b" * 64
    elif fault == "template":
        pods[0]["spec"]["hostPID"] = True
    elif fault == "owner":
        sets[0]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    else:
        pods.append(copy.deepcopy(pods[0]))
    with pytest.raises(ValueError):
        recovery.fresh_activation(plan, pods, sets)


@pytest.mark.parametrize("role", recovery.ROLES)
def test_new_generation_materializes_normal_role_without_reusing_old_runtime(case, role):
    from gpu_platform.entrypoints.deployment_config import load

    plan, _, _, _, prepared = case
    pods, sets = fresh(case)
    result = recovery.fresh_activation(plan, pods, sets)
    index = recovery.ROLES.index(role)
    document = result["documents"][index]
    source = prepared.tmp / "new-input"
    source.mkdir(mode=0o700)
    for name, raw in plan["parent"]["role_inputs"][role].items():
        startup.write_new(source / name, base64.b64decode(raw))
    for name, raw in document["data"].items():
        startup.write_new(source / name, base64.b64decode(raw))
    own = pods[index]["metadata"]
    startup.materialize(
        role,
        source,
        prepared.runtime,
        pod_uid=own["uid"],
        pod_name=own["name"],
        namespace=own["namespace"],
    )
    projected = prepared.tmp / "new-projected"
    projected.mkdir(mode=0o700)
    startup.write_new(
        projected / "ca.crt",
        base64.b64decode(plan["parent"]["role_inputs"][role]["cluster-ca.pem"]),
    )
    startup.write_new(projected / "token", b"TEST-current-new-generation-token")
    startup.refresh(projected, prepared.runtime)
    config = load(prepared.runtime / "config.json", role)
    assert (
        config["database_role"] == role
        and config["serving_control_gateway"]["binding"] == result["binding"]
    )
    assert not (prepared.runtime / "migration.dsn").exists()
    if role != "api":
        assert not (prepared.runtime / "api.key").exists()
        assert not (prepared.runtime / "api.dsn").exists()
    with pytest.raises(FileExistsError):
        startup.materialize(
            role,
            source,
            prepared.runtime,
            pod_uid=own["uid"],
            pod_name=own["name"],
            namespace=own["namespace"],
        )


@pytest.mark.parametrize("fault", ["spec", "uid", "path", "marker", "version"])
def test_changed_uncertain_intent_never_reissues_CAS(case, fault):
    plan, api, directory, _, _ = case
    api.failure = "after"
    with pytest.raises(TimeoutError):
        recovery.cas_step(api, directory, plan, "pause-api")
    path = directory / "intent-pause-api.json"
    record = json.loads(path.read_bytes())
    request = record["body"]
    if fault == "spec":
        request["spec"]["replicas"] = 2
    elif fault == "uid":
        request["metadata"]["uid"] = str(uuid4())
    elif fault == "path":
        request["metadata"]["namespace"] = "foreign"
    elif fault == "marker":
        request["metadata"]["annotations"][recovery.MARKER] = str(uuid4())
    else:
        request["metadata"]["resourceVersion"] = ""
    path.write_bytes(canonical(record))
    api.failure = None
    with pytest.raises(ValueError, match="IntentChanged"):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 1


def test_changed_completed_receipt_cannot_authorize_replay_or_next_step(case):
    plan, api, directory, _, _ = case
    recovery.cas_step(api, directory, plan, "pause-api")
    path = directory / "done-pause-api.json"
    record = json.loads(path.read_bytes())
    record["change_sha256"] = "f" * 64
    path.write_bytes(canonical(record))
    with pytest.raises(ValueError, match="HistoryChanged"):
        recovery.cas_step(api, directory, plan, "pause-worker")
    assert api.posts == 1


@pytest.mark.parametrize("step", recovery.ORDER[1:])
def test_missing_preceding_step_never_mutates_target(case, step):
    plan, api, directory, _, _ = case
    with pytest.raises(ValueError, match="PreviousStepIncomplete"):
        recovery.cas_step(api, directory, plan, step)
    assert api.posts == 0


def test_resource_version_race_after_dry_run_stops_before_replace(case):
    plan, api, directory, _, _ = case
    original = api.dry_run

    def race(request):
        original(request)
        api.objects[tuple(object_key(request))]["metadata"]["resourceVersion"] = "99"

    api.dry_run = race
    with pytest.raises(ValueError, match="CASChanged"):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 0


def test_current_authority_revoked_after_intent_stops_before_replace(case):
    plan, api, directory, _, _ = case
    original = api.guard

    def revoke(value):
        if api.guards == 2:
            api.revoked = True
        original(value)

    api.guard = revoke
    with pytest.raises(ValueError, match="revoked"):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 0 and (directory / "intent-pause-api.json").exists()


def test_directory_replacement_during_dry_run_cannot_redirect_intent_or_CAS(case):
    plan, api, directory, _, _ = case
    original = api.dry_run
    retained = directory.with_name("retained-original-recovery")

    def race(request):
        original(request)
        directory.rename(retained)
        directory.mkdir(mode=0o700)

    api.dry_run = race
    with pytest.raises(ValueError, match="JournalDirectoryChanged"):
        recovery.cas_step(api, directory, plan, "pause-api")
    assert api.posts == 0
    assert not (directory / "intent-pause-api.json").exists()
    assert (retained / "writer.lock").exists()


def test_authority_revoked_during_last_quiescence_check_prevents_policy_CAS(case):
    plan, api, directory, _, _ = case
    for step in recovery.ORDER[:2]:
        recovery.cas_step(api, directory, plan, step)
    original = api.require_quiescence

    def revoke(value):
        original(value)
        if api.barriers == 2:
            api.revoked = True

    api.require_quiescence = revoke
    with pytest.raises(ValueError, match="revoked"):
        recovery.cas_step(api, directory, plan, "policy")
    assert api.posts == 2
