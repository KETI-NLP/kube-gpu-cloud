"""Reject untrusted projection fields, authority escalation and incompatible signatures."""

import copy

import pytest
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import signed, verify
from test_observation_ingest import batches, registration


@pytest.mark.parametrize(
    "field", ["wire_preserved", "accounting_eligible", "release_verified", "execution_enabled"]
)
@pytest.mark.parametrize("value", [True, 0])
def test_false_authority_flags_are_strict_booleans(field, value):
    key, reg = registration()
    b = batches(reg)[0]
    b[field] = value
    with pytest.raises(ValueError):
        signed(key, reg, b)


@pytest.mark.parametrize(
    "mutation",
    [
        "sequence-bool",
        "sequence-zero",
        "sequence-limit",
        "rpc-even",
        "rpc-none",
        "origin",
        "metadata",
        "hash-only",
        "extra-envelope",
        "scope-boot",
        "scope-node",
        "epoch",
        "revision",
        "capability",
        "other-key",
        "oversize",
    ],
)
def test_envelope_and_registration_limits(mutation):
    key, reg = registration()
    b = batches(reg)[0]
    envelope = signed(key, reg, b)
    if mutation == "sequence-bool":
        envelope["body"]["batch"]["sequence"] = True
    if mutation == "sequence-zero":
        envelope["body"]["batch"]["sequence"] = 0
    if mutation == "sequence-limit":
        envelope["body"]["batch"]["sequence"] = 10001
    if mutation == "rpc-even":
        envelope["body"]["batch"]["rpc_stream"] = 2
    if mutation == "rpc-none":
        envelope["body"]["batch"]["rpc_stream"] = None
    if mutation == "origin":
        envelope["body"]["batch"]["origin"] = "reconcile"
    if mutation == "metadata":
        envelope["body"]["batch"]["projection"][0]["secret"] = "credential"
    if mutation == "hash-only":
        del envelope["body"]["batch"]
    if mutation == "extra-envelope":
        envelope["token"] = "private"
    if mutation == "scope-boot":
        reg["registration"]["scope"]["boot_id"] = "11111111-1111-4111-8111-111111111111"
    if mutation == "scope-node":
        reg["registration"]["scope"]["node_uid"] = "11111111-1111-4111-8111-111111111111"
    if mutation == "epoch":
        envelope["body"]["epoch"] = "11111111-1111-4111-8111-111111111111"
    if mutation == "revision":
        envelope["body"]["registration_revision"] = True
    if mutation == "capability":
        reg["registration"]["capabilities"] = ["physical_release"]
    if mutation == "other-key":
        envelope["signature"] = signed(registration()[0], reg, b)["signature"]
    if mutation == "oversize":
        envelope["body"]["batch"]["projection"] = [{"env": "x" * 40000}]
    with pytest.raises(ValueError):
        verify(envelope, reg)


def test_canonical_roundtrip_preserves_projection_body_and_domain():
    key, reg = registration()
    b = batches(reg)[0]
    envelope = signed(key, reg, b)
    import json

    actual = json.loads(canonical(envelope))
    assert verify(actual, copy.deepcopy(reg)) == b
    assert actual["body"]["batch_hash"] == digest(b)
