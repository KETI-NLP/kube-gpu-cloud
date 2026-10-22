"""Synthetic API responses test supply mechanics, never actual reader/GPU authority."""

import copy
import json
import os
import subprocess
import sys
from uuid import uuid4

import pytest
from gpu_platform.adapters.serving_access_provider import ServingBinding, permissions, rbac
from gpu_platform_evidence import canonical, digest
from test_install_release_pilot_bundle import Remote

from scripts.install_release_pilot_bundle import Installer, object_key
from scripts.supply_release_pilot_serving_reader import (
    RESOURCES,
    ReaderKubernetes,
    apply,
    load,
    plan,
    render,
    strict_object,
)


def binding():
    return {
        "project_id": str(uuid4()),
        "serving_group_id": str(uuid4()),
        "serving_lws_uid": str(uuid4()),
        "cluster_uid": str(uuid4()),
        "namespace": "reader-project",
        "namespace_uid": str(uuid4()),
    }


class Cluster(ReaderKubernetes):
    def __init__(self, bodies):
        self.bodies = {tuple(object_key(body)): body for body in bodies}
        self.model = Remote()
        self.extra = None

    def guard(self, events):
        self.model.guard(events)

    def authorize(self, key):
        self.model.authorize(key)

    def call(self, args, body=None):
        if args[0] == "get":
            kind = next(k for k, resource in RESOURCES.items() if resource == args[1])
            namespace = args[args.index("-n") + 1] if "-n" in args else ""
            return self.model.get([kind, namespace, args[2]])
        assert args[0] == "create"
        desired = json.loads(body)
        value = (
            self.model.dry_run(desired)
            if "--dry-run=server" in args
            else self.model.create(desired)
        )
        if self.extra is not None and value["kind"] == "Role":
            value["rules"][0]["verbs"].append(self.extra)
        return value


def fixture(tmp_path):
    result = render(binding(), tmp_path / "bundle")
    receipt, bodies = load(tmp_path / "bundle", result["receipt_sha256"])
    history = tmp_path / "history"
    history.mkdir(mode=0o700)
    return receipt, bodies, Cluster(bodies), history


def test_render_is_exact_five_resource_get_list_only_and_no_credential(tmp_path):
    receipt, bodies, remote, _ = fixture(tmp_path)
    assert len(bodies) == 5
    assert sum(allowed for _, allowed in permissions(ServingBinding.load(receipt["binding"]))) == 5
    assert receipt["configured_permission_checks"] == 34
    assert not receipt["actual_reader_identity_or_permissions_validated"]
    assert not receipt["credential_issuance"]
    account = bodies[0]
    assert account["kind"] == "ServiceAccount" and account["automountServiceAccountToken"] is False
    for body in bodies:
        for rule in body.get("rules", []):
            assert set(rule["verbs"]) <= {"get", "list"}
            assert "*" not in canonical(rule).decode()
    before = copy.deepcopy(bodies)
    result = plan(receipt, bodies, remote)
    assert result["server_dry_runs"] == 5 and remote.model.posts == 0
    assert not result["actual_grants_created"] and bodies == before
    assert set(p.name for p in (tmp_path / "bundle").iterdir()) == {
        "reader-rbac.json",
        "receipt.json",
    }
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in (tmp_path / "bundle").iterdir())


@pytest.mark.parametrize("field", list(binding()))
def test_binding_rejects_missing_or_foreign_fields(field):
    value = binding()
    value.pop(field)
    with pytest.raises(ValueError, match="exact central"):
        ServingBinding.load(value)
    with pytest.raises(ValueError, match="exact central"):
        ServingBinding.load({**binding(), "agent_id": str(uuid4())})


@pytest.mark.parametrize(
    "namespace",
    ["default", "kube-system", "kube-public", "kube-node-lease", "Upper", "x/y", "", None],
)
def test_binding_rejects_reserved_or_invalid_namespace(namespace):
    with pytest.raises(ValueError):
        ServingBinding.load({**binding(), "namespace": namespace})


@pytest.mark.parametrize(
    "value", [None, True, 12, "not-a-uid", "FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF"]
)
def test_binding_rejects_noncanonical_uids(value):
    with pytest.raises(ValueError):
        ServingBinding.load({**binding(), "namespace_uid": value})


def test_restart_replay_keeps_original_uids_no_additional_posts(tmp_path):
    receipt, bodies, remote, history = fixture(tmp_path)
    first = apply(
        receipt,
        bodies,
        remote,
        history,
        {"cluster_uid": receipt["binding"]["cluster_uid"]},
        "TEST-operator",
    )
    assert remote.model.posts == 5 and first["actual_grants_created"]
    again = apply(
        receipt,
        bodies,
        remote,
        history,
        {"cluster_uid": receipt["binding"]["cluster_uid"]},
        "TEST-operator",
    )
    assert again["objects"] == first["objects"] and again["event_head"] == first["event_head"]
    assert remote.model.posts == 5 and not again["actual_grants_created"]
    assert again["grants_present_verified"] and not again["credential_issuance"]
    assert not again["actual_reader_identity_or_permissions_validated"]


@pytest.mark.parametrize("loss", ["before", "after", "revoke"])
def test_uncertain_create_never_blindly_reissued_after_restart(tmp_path, loss):
    receipt, bodies, remote, history = fixture(tmp_path)
    remote.model.lost = loss
    with pytest.raises((TimeoutError, ValueError)):
        apply(receipt, bodies, remote, history, {}, "TEST-operator")
    assert remote.model.posts == 1
    remote.model.lost = None
    remote.model.allowed = True
    if loss == "before":
        with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
            apply(receipt, bodies, remote, history, {}, "TEST-operator")
        assert remote.model.posts == 1
    else:
        result = apply(receipt, bodies, remote, history, {}, "TEST-operator")
        assert remote.model.posts == 5 and result["grants_present_verified"]


@pytest.mark.parametrize("fault", ["uid", "rules", "subject", "deleted", "namespace", "automount"])
def test_existing_grants_are_never_adopted_or_repaired(tmp_path, fault):
    receipt, bodies, remote, history = fixture(tmp_path)
    apply(receipt, bodies, remote, history, {}, "TEST-operator")
    body = bodies[0] if fault == "automount" else bodies[2] if fault == "subject" else bodies[1]
    live = remote.model.objects[tuple(object_key(body))]
    if fault == "uid":
        live["metadata"]["uid"] = str(uuid4())
    elif fault == "rules":
        live["rules"][0]["verbs"].append("watch")
    elif fault == "subject":
        live["subjects"].append(
            {
                "kind": "ServiceAccount",
                "name": "foreign",
                "namespace": body["metadata"]["namespace"],
            }
        )
    elif fault == "deleted":
        del remote.model.objects[tuple(object_key(body))]
    elif fault == "namespace":
        live["metadata"]["namespace"] = "foreign"
    else:
        live["automountServiceAccountToken"] = True
    with pytest.raises(ValueError):
        apply(receipt, bodies, remote, history, {}, "TEST-operator")
    assert remote.model.posts == 5


def test_broadened_dry_run_rejected_before_role_create(tmp_path):
    receipt, bodies, remote, history = fixture(tmp_path)
    remote.extra = "watch"
    with pytest.raises(ValueError, match="PrivilegesChanged"):
        apply(receipt, bodies, remote, history, {}, "TEST-operator")
    assert remote.model.posts == 1  # Only the unprivileged, non-automount SA.


@pytest.mark.parametrize("field", ["rules", "roleRef", "subjects", "aggregationRule"])
def test_extra_rbac_fields_not_hidden_by_subset_matching(field):
    body = rbac(ServingBinding.load(binding()))["items"][1]
    value = copy.deepcopy(body)
    value[field] = [{"unexpected": True}]
    with pytest.raises(ValueError, match="PrivilegesChanged"):
        strict_object(value, body)


def test_service_account_subject_api_group_default_is_harmless():
    body = rbac(ServingBinding.load(binding()))["items"][2]
    value = copy.deepcopy(body)
    value["subjects"][0]["apiGroup"] = ""
    assert strict_object(value, body) == value


def test_foreign_existing_account_not_adopted_or_deleted(tmp_path):
    receipt, bodies, remote, history = fixture(tmp_path)
    body = copy.deepcopy(bodies[0])
    body["metadata"]["uid"] = str(uuid4())
    remote.model.objects[tuple(object_key(body))] = body
    for action in (
        lambda: plan(receipt, bodies, remote),
        lambda: apply(receipt, bodies, remote, history, {}, "TEST-operator"),
    ):
        with pytest.raises(ValueError, match="ForeignObject"):
            action()
    assert remote.model.posts == 0


def test_history_lock_and_immutable_header_prevent_competing_scope(tmp_path):
    receipt, bodies, remote, history = fixture(tmp_path)
    header = {
        "contract": "gpu-platform-serving-reader-supply/v1",
        "receipt_sha256": digest(receipt),
        "target_sha256": digest({}),
        "expected_subject": "TEST-operator",
    }
    held = Installer(history, header)
    try:
        with pytest.raises(BlockingIOError):
            apply(receipt, bodies, remote, history, {}, "TEST-operator")
        assert remote.model.posts == 0
    finally:
        held.close()
    with pytest.raises(ValueError, match="ScopeChanged"):
        apply(receipt, bodies, remote, history, {}, "TEST-foreign-operator")
    assert remote.model.posts == 0


def test_manifest_tamper_rejected_before_remote_calls(tmp_path):
    receipt, bodies, remote, history = fixture(tmp_path)
    changed = copy.deepcopy(bodies)
    changed[1]["rules"][0]["verbs"].append("create")
    with pytest.raises(ValueError, match="ManifestChanged"):
        plan(receipt, changed, remote)
    with pytest.raises(ValueError, match="ManifestChanged"):
        apply(receipt, changed, remote, history, {}, "TEST-operator")
    assert remote.model.guards == 0
    path = tmp_path / "bundle/reader-rbac.json"
    path.write_bytes(canonical({"apiVersion": "v1", "kind": "List", "items": changed}))
    with pytest.raises(ValueError, match="ManifestChanged"):
        load(tmp_path / "bundle", digest(receipt))


def test_credential_path_replacement_revokes_even_still_open_fd(tmp_path):
    path = tmp_path / "kubeconfig"
    path.write_text("TEST-credential")
    path.chmod(0o600)
    remote = ReaderKubernetes.__new__(ReaderKubernetes)
    remote.kubeconfig = path
    remote.fd = os.open(path, os.O_RDONLY)
    try:
        remote.current_file()
        replacement = tmp_path / "replacement"
        replacement.write_text("TEST-credential")
        replacement.chmod(0o600)
        replacement.replace(path)
        with pytest.raises(ValueError, match="CredentialChanged"):
            remote.current_file()
    finally:
        os.close(remote.fd)


def test_render_cli_is_metadata_only_and_never_overwrites(tmp_path):
    value = binding()
    source = tmp_path / "binding.json"
    source.write_bytes(canonical(value))
    source.chmod(0o600)
    command = [
        sys.executable,
        "scripts/supply_release_pilot_serving_reader.py",
        "render",
        "--binding",
        str(source),
        "--directory",
        str(tmp_path / "output"),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["binding"] == value
    assert "TEST-credential" not in result.stdout + result.stderr
    replay = subprocess.run(command, capture_output=True, text=True)
    assert replay.returncode == 1
    assert not json.loads(replay.stdout)["automatic_retry_or_cleanup"]
