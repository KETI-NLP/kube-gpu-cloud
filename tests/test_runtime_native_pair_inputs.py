"""Pure preparation and local CPU failure tests; no cluster/native/GPU authority."""

import base64
import copy
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical
from test_runtime_first_bootstrap_transport import value as bootstrap
from test_runtime_first_store_config import value as store
from test_runtime_operator_native_pair_owner import rows as rows

from scripts import runtime_operator_native_pair as pair
from scripts import runtime_original_installer_startup as startup


@pytest.fixture
def inputs(rows):
    namespace = dict(name="test-current-native", uid=str(uuid4()))
    values = {}
    for row in rows:
        value = copy.deepcopy(store.__wrapped__())
        # Explicit TEST fixture composition; production never rewrites paths.
        old_prefix = value["prefix"]
        new_prefix = row["plan"]["prefix"]
        value = json.loads(canonical(value).replace(old_prefix.encode(), new_prefix.encode()))
        for section in ("static", "template"):
            raw = base64.b64decode(value[section]["runtime_config_base64"])
            value[section]["runtime_config_base64"] = base64.b64encode(
                raw.replace(old_prefix.encode(), new_prefix.encode())
            ).decode()
        value.update(copy.deepcopy(bootstrap.__wrapped__()))
        value["target"].update(
            {k: row["expected"][k] for k in ("cluster_uid", "node_uid", "boot_id")}
        )
        value.update(
            attempt_id=row["plan"]["attempt_id"],
            manifest_sha256=row["plan"]["manifest_sha256"],
            stage="/run/gp-original-ssh-stage-" + row["plan"]["attempt_id"].replace("-", ""),
            user_runtime=dict(namespace=copy.deepcopy(namespace)),
            executor_subject="system:serviceaccount:test-current-native:agent-execution",
            native_token="TEST-memory-only-token",
        )
        values[row["name"]] = value
    return values


def construct(rows, inputs, directory):
    observer = SimpleNamespace(
        **{name: lambda *_: None for name in ("preflight", "prepare", "ready", "advance_once")}
    )
    return pair.OriginalOperatorNativePair.from_inputs(
        rows,
        inputs,
        lambda _: True,
        lambda _: None,
        observer,
        directory,
        password_reader=lambda _: pytest.fail("preparation must not prompt"),
    )


def test_complete_pair_prepared_without_credentials_persistence_or_launch(rows, inputs, tmp_path):
    original = canonical(dict(rows=rows, inputs=inputs))
    owner = construct(rows, inputs, tmp_path / "prepared")
    assert not owner.transports and not owner.startups
    assert list(owner.directory.iterdir()) == []
    assert "TEST-memory-only-token" not in repr(vars(owner))
    assert canonical(dict(rows=rows, inputs=inputs)) == original
    assert {r["expected"]["namespace"] for r in owner.rows} == {"test-current-native"}


@pytest.mark.parametrize(
    "fault",
    [
        "prefix",
        "manifest",
        "stage",
        "code",
        "code-hash",
        "driver-probe-code",
        "old-config-root",
        "old-store-pin",
        "bootstrap-dns",
        "namespace",
        "subject",
        "node",
        "boot",
        "attempt",
        "extra-input-node",
        "missing-input-node",
    ],
)
def test_bad_second_declaration_rejected_before_any_pair_directory_or_prompt(
    rows, inputs, tmp_path, fault
):
    value = inputs[rows[1]["name"]]
    if fault == "prefix":
        value["prefix"] += "-old"
    elif fault == "manifest":
        value["manifest_sha256"] = "0" * 64
    elif fault == "stage":
        value["stage"] += "-old"
    elif fault in {"code", "code-hash", "driver-probe-code"}:
        key = {
            "code": "first_driver_code",
            "code-hash": "first_driver_sha256",
            "driver-probe-code": "driver_probe_code",
        }[fault]
        value[key] = "TEST-injected"
    elif fault == "old-config-root":
        value["template"]["runtime_config_base64"] = value["static"]["runtime_config_base64"]
    elif fault == "old-store-pin":
        value["image_store"]["root_pin"]["inode"] += 1
    elif fault == "bootstrap-dns":
        value["bootstrap_connect_address"] = "test.invalid"
    elif fault == "namespace":
        value["user_runtime"]["namespace"]["uid"] = str(uuid4())
    elif fault == "subject":
        value["executor_subject"] += "-other"
    elif fault in {"node", "boot"}:
        value["target"]["node_uid" if fault == "node" else "boot_id"] = str(uuid4())
    elif fault == "attempt":
        value["attempt_id"] = str(uuid4())
    elif fault == "extra-input-node":
        inputs["unexpected-node"] = copy.deepcopy(value)
    else:
        del inputs[rows[1]["name"]]
    with pytest.raises((ValueError, ProtocolError)):
        construct(rows, inputs, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()


def test_shared_validator_rejects_wire_edits_and_is_side_effect_free(rows, inputs, tmp_path):
    owner = construct(rows, inputs, tmp_path / "prepared")
    row = owner.rows[0]
    value = inputs[row["name"]]
    raw = startup.packet(value)
    startup.validate_packet(raw, row["expected"], credential_stage=value["stage"])
    loader, body, _ = raw.split(b"\n")
    changed = json.loads(body)
    changed["driver_probe_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        startup.validate_packet(loader + b"\n" + canonical(changed) + b"\n", row["expected"])
    assert not owner.transports and list(owner.directory.iterdir()) == []


def test_caller_input_mutation_not_adopted_as_owner_identity(rows, inputs, tmp_path):
    owner = construct(rows, inputs, tmp_path / "prepared")
    before = canonical(owner.rows)
    inputs[rows[0]["name"]]["executor_subject"] = "TEST-other"
    rows[0]["plan"]["manifest_sha256"] = "0" * 64
    assert canonical(owner.rows) == before
    owner._owner()
    assert not owner.transports


def test_restart_cannot_adopt_an_existing_pair_directory(rows, inputs, tmp_path):
    construct(rows, inputs, tmp_path / "prepared")
    with pytest.raises(FileExistsError):
        construct(rows, inputs, tmp_path / "prepared")
