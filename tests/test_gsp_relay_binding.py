"""Pure prospective delivery-policy tests; no physical/source attestation."""

from copy import deepcopy

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import gsp_relay_binding as c
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_observation_ingest import registration


def policy():
    _, reg = registration()
    scope = reg["registration"]["scope"] | {"extra": "TEST-original"}
    pod = reg["pod_uids"][0]
    opened = dict(snapshot=dict(allocation=dict(pod_uid=pod)))
    ready = dict(TEST="ready")
    value = dict(
        profile=c.PROFILE,
        scope_sha256=digest(scope),
        open_sha256=digest(opened),
        ready_sha256=digest(ready),
        pod_uid=pod,
        registration=reg,
        outbox=dict(
            directory="/tmp/TEST-outbox",
            directory_pin=dict(device=1, inode=2, owner=1000, mode=0o40700),
            database_pin=dict(device=1, inode=3, owner=1000, mode=0o100600),
        ),
        destination=dict(server="http://127.0.0.1", ca_sha256=None),
        **{name: False for name in gsp.FALSE.split()},
    )
    return value, scope, "a" * 64, opened, ready, {}, {}


def test_exact_prospective_binding_and_digest_do_not_confer_authority():
    args = policy()
    assert c.replay(*args) is None
    assert c.record_id(args[1], args[0]) == c.record_id(args[1], deepcopy(args[0]))
    assert all(args[0][key] is False for key in gsp.FALSE.split())


@pytest.mark.parametrize("field", gsp.FALSE.split())
@pytest.mark.parametrize("value", [True, 0, None])
def test_all_authority_fields_require_exact_false(field, value):
    args = policy()
    args[0][field] = value
    with pytest.raises(ValueError):
        c.replay(*args)


@pytest.mark.parametrize("stage", ["read", "raw", "end", "cleanup"])
def test_binding_cannot_be_retrofitted_after_consumption_or_termination(stage):
    args = list(policy())
    args[-1] = {"allocation-request": {stage: {}}}
    with pytest.raises(ValueError):
        c.replay(*args)


@pytest.mark.parametrize(
    "operation",
    ["create", "start", "terminate", "kill", "delete", "device-deny", "deadline-stop-result"],
)
def test_binding_cannot_follow_native_execution(operation):
    args = list(policy())
    args[-2] = {operation: {}}
    with pytest.raises(ValueError):
        c.replay(*args)


@pytest.mark.parametrize(
    "fault",
    ["scope", "open", "ready", "pod", "native-key", "node", "registration", "pin", "path", "extra"],
)
def test_closed_original_identity_and_private_outbox_required(fault):
    args = list(policy())
    p = args[0]
    if fault in {"scope", "open", "ready"}:
        p[fault + "_sha256"] = "b" * 64
    elif fault == "pod":
        p["pod_uid"] = "00000000-0000-4000-8000-000000000001"
    elif fault == "native-key":
        args[2] = p["registration"]["registration"]["public_key"]
    elif fault == "node":
        p["registration"]["registration"]["scope"]["node_uid"] = (
            "00000000-0000-4000-8000-000000000001"
        )
    elif fault == "registration":
        p["registration"]["registration"]["revision"] = 0
    elif fault == "pin":
        p["outbox"]["database_pin"]["mode"] = 0o100644
    elif fault == "path":
        p["outbox"]["directory"] = "/tmp/../TEST-outbox"
    else:
        p["extra"] = True
    with pytest.raises(ValueError):
        c.replay(*args)


@pytest.mark.parametrize(
    "server,ca",
    [
        ("http://remote", None),
        ("https://example.org", None),
        ("https://a b", "a" * 64),
        ("https://example.org\n", "a" * 64),
        ("https://u:p@example.org", "a" * 64),
        ("https://example.org/path", "a" * 64),
        ("https://example.org?x=1", "a" * 64),
        ("https://example.org#frag", "a" * 64),
        ("https://example.org:0", "a" * 64),
        ("http://127.0.0.1", "a" * 64),
    ],
)
def test_destination_rejects_credential_path_nonlocal_plaintext_and_bad_tls(server, ca):
    with pytest.raises(ValueError):
        c.destination(dict(server=server, ca_sha256=ca))
