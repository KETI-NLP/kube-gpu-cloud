"""Supplied-reader orchestration; fake operator plus LOCAL TLS, no live authority."""

import copy
import json
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_serving_access_reader import upstream as upstream
from test_serving_access_targets import serving as serving
from test_serving_reader_supply import Cluster, fixture
from test_user_serving_routes import route_case as route_case

from scripts import probe_release_pilot_serving_reader as tool
from scripts.install_release_pilot_bundle import Installer
from scripts.supply_release_pilot_serving_reader import apply, load, render


class Provider:
    def __init__(self, values):
        self.values = values
        self.calls = []
        self.fault = None
        self.hook = lambda: None

    def verify(self):
        self.calls.append("verify")
        self.hook()
        if self.fault == "auth":
            raise ValueError("TEST private upstream body never printed")
        return {"identity": "Matched", "permission_checks": 34, "actual_negative_requests": False}

    def get(self, path):
        self.calls.append(path)
        kind = "StatefulSetList" if "statefulsets" in path else "PodList"
        result = dict(kind=kind, metadata={}, items=[])
        if self.fault == "continue":
            result["metadata"]["continue"] = "private-page"
        elif self.fault == "type":
            result["kind"] = "SecretList"
        elif self.fault == "namespace":
            result["items"] = [dict(metadata=dict(namespace="foreign"))]
        elif self.fault == "large":
            result["items"] = [dict(metadata=dict(namespace=self.values["namespace"]))] * 129
        return result


@pytest.fixture
def case(tmp_path, monkeypatch):
    receipt, bodies, remote, history = fixture(tmp_path)
    supplied = apply(receipt, bodies, remote, history, {}, "TEST-operator")
    values = dict(receipt["binding"], service_account_uid=supplied["objects"][0]["uid"])
    provider = Provider(values)
    monkeypatch.setattr(tool.ServingObjectProvider, "load", lambda data: provider)
    return SimpleNamespace(
        receipt=receipt,
        bodies=bodies,
        remote=remote,
        history=history,
        supplied=supplied,
        values=values,
        provider=provider,
    )


def run(c, **changes):
    args = dict(
        receipt=c.receipt,
        bodies=c.bodies,
        remote=c.remote,
        history=c.history,
        target={},
        subject="TEST-operator",
        values=c.values,
        provider_sha256=digest(c.values),
    )
    return tool.probe(**(args | changes))


def test_probe_reuses_original_history_and_readback_without_grant_mutation(case):
    first = run(case)
    again = run(case)
    assert first == again and case.remote.model.posts == 5
    assert first["supply_event_head"] == case.supplied["event_head"]
    assert first["verification_rounds"] == 2 and first["native_credential_authenticated"]
    assert first["bounded_lists"] == [dict(kind="StatefulSet", count=0), dict(kind="Pod", count=0)]
    for key in (
        "credential_issuance",
        "actual_negative_requests",
        "all_effective_permissions_proven",
        "LWS_UID_chain_or_user_journey_accepted",
        "central_provider_activated",
        "GPU_or_accounting_authority",
    ):
        assert first[key] is False
    assert len(case.provider.calls) == 8


@pytest.mark.parametrize("fault", ["auth", "continue", "type", "namespace", "large"])
def test_reader_auth_and_nonbounded_lists_rejected_without_mutation(case, fault):
    case.provider.fault = fault
    with pytest.raises(ValueError):
        run(case)
    assert case.remote.model.posts == 5


@pytest.mark.parametrize(
    "field",
    [
        "project_id",
        "serving_group_id",
        "serving_lws_uid",
        "cluster_uid",
        "namespace",
        "namespace_uid",
    ],
)
def test_foreign_provider_binding_rejected_before_native_IO(case, field):
    values = case.values | {field: "foreign"}
    with pytest.raises(ValueError, match="ProviderBindingChanged"):
        run(case, values=values, provider_sha256=digest(values))
    assert case.provider.calls == [] and case.remote.model.posts == 5


def test_provider_hash_or_account_mismatch_rejected_before_native_IO(case):
    with pytest.raises(ValueError, match="ProviderChanged"):
        run(case, provider_sha256="0" * 64)
    values = case.values | {"service_account_uid": str(uuid4())}
    with pytest.raises(ValueError, match="AccountChanged"):
        run(case, values=values, provider_sha256=digest(values))
    assert case.provider.calls == []


def test_missing_history_does_not_create_session(case, tmp_path):
    absent = tmp_path / "missing"
    absent.mkdir(mode=0o700)
    with pytest.raises(ValueError):
        run(case, history=absent)
    assert list(absent.iterdir()) == [] and case.provider.calls == []


def test_incomplete_history_cannot_create_missing_grants(case, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir(mode=0o700)
    installer = Installer(
        empty,
        dict(
            contract=tool.CONTRACT,
            receipt_sha256=digest(case.receipt),
            target_sha256=digest({}),
            expected_subject="TEST-operator",
        ),
    )
    installer.close()
    with pytest.raises(ValueError, match="IncompleteHistory"):
        run(case, history=empty)
    assert case.remote.model.posts == 5 and not case.provider.calls


def test_probe_cannot_bypass_held_installer_lock(case):
    holder = Installer(
        case.history,
        dict(
            contract=tool.CONTRACT,
            receipt_sha256=digest(case.receipt),
            target_sha256=digest({}),
            expected_subject="TEST-operator",
        ),
    )
    try:
        with pytest.raises(BlockingIOError):
            run(case)
    finally:
        holder.close()
    assert not case.provider.calls


@pytest.mark.parametrize("fault", ["uid", "rules", "annotation", "missing"])
def test_supply_drift_during_native_probe_rejected_without_repair(case, fault):
    original = copy.deepcopy(case.remote.model.objects)
    key = tuple(case.supplied["objects"][1]["key"])

    def drift():
        if fault == "uid":
            case.remote.model.objects[key]["metadata"]["uid"] = str(uuid4())
        elif fault == "rules":
            case.remote.model.objects[key]["rules"][0]["verbs"].append("watch")
        elif fault == "annotation":
            case.remote.model.objects[key]["metadata"]["annotations"].clear()
        else:
            case.remote.model.objects.pop(key, None)

    case.provider.hook = drift
    with pytest.raises(ValueError):
        run(case)
    assert case.remote.model.posts == 5 and case.remote.model.objects != original


def test_cli_sanitizes_upstream_failure(case, monkeypatch, capsys, tmp_path):
    config = tmp_path / "provider.json"
    config.write_bytes(canonical(case.values))
    config.chmod(0o600)
    monkeypatch.setattr(tool, "_target", lambda path: {})
    monkeypatch.setattr(tool, "ReaderKubernetes", lambda *args: case.remote)
    monkeypatch.setattr(tool, "_private_regular", lambda path: os.open(config, os.O_RDONLY))
    case.provider.fault = "auth"
    monkeypatch.setattr(
        "sys.argv",
        [
            "probe",
            "--directory",
            str(tmp_path / "bundle"),
            "--receipt-sha256",
            digest(case.receipt),
            "--history",
            str(case.history),
            "--kubeconfig",
            str(config),
            "--target",
            str(config),
            "--provider-config",
            str(config),
            "--provider-sha256",
            digest(case.values),
            "--expected-subject",
            "TEST-operator",
        ],
    )
    with pytest.raises(SystemExit) as error:
        tool.main()
    assert error.value.code == 1
    assert json.loads(capsys.readouterr().out) == dict(
        error="ServingReaderProbeRejected", automatic_retry=False
    )


def test_real_local_TLS_reader_probe_with_existing_supplied_journal(upstream, tmp_path):
    values = upstream.values
    root = tmp_path / "probe"
    root.mkdir(mode=0o700)
    rendered = render(
        {k: values[k] for k in tool.ServingBinding.__dataclass_fields__}, root / "bundle"
    )
    receipt, bodies = load(root / "bundle", rendered["receipt_sha256"])
    history = root / "history"
    history.mkdir(mode=0o700)
    remote = Cluster(bodies)
    created = apply(receipt, bodies, remote, history, {}, "TEST-operator")
    values["service_account_uid"] = created["objects"][0]["uid"]
    result = tool.probe(
        receipt, bodies, remote, history, {}, "TEST-operator", values, digest(values)
    )
    assert result["native_credential_authenticated"] and result["verification_rounds"] == 2
    assert result["bounded_lists"] == [dict(kind="StatefulSet", count=1), dict(kind="Pod", count=2)]
    assert len(upstream.calls) == 76 and remote.model.posts == 5
