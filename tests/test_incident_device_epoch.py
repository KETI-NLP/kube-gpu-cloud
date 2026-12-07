from copy import deepcopy
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform_evidence.incident_device_epoch import sign, transitioned, verify


@pytest.fixture
def attested():
    key = Ed25519PrivateKey.generate()
    pod, boot, witness = [str(uuid4()) for _ in range(3)]
    scope = dict(
        public_key=key.public_key().public_bytes_raw().hex(),
        pod_uids=[pod],
        device_uuids=["GPU-test"],
        boot_id=boot,
        incident_id=str(uuid4()),
    )
    reading = dict(
        boot_id=boot,
        witness_pod_uid=witness,
        pod_cgroups={pod: "absent"},
        devices={"GPU-test": dict(status="measured", uptime_seconds=20)},
        monotonic_ns=30 * 10**9,
        boottime_ns=30 * 10**9,
    )
    return key.private_bytes_raw(), scope, reading


def test_verified_transition_requires_original_scope_and_decreasing_driver_uptime(attested):
    k, s, r = attested
    packet = sign(s, r, k)
    first = verify(packet, s)
    second = deepcopy(r)
    second.update(monotonic_ns=r["monotonic_ns"] + 10**9, boottime_ns=r["boottime_ns"] + 10**9)
    second["devices"]["GPU-test"]["uptime_seconds"] = 1
    second["started_ns"] = first["monotonic_ns"]
    assert not transitioned(first, verify(sign(s, second, k), s))
    second["started_ns"] += 1
    assert transitioned(first, verify(sign(s, second, k), s))
    assert not transitioned(first, first)
    assert not transitioned(second, first)
    with pytest.raises(ValueError):
        verify(packet, dict(s, incident_id=str(uuid4())))
    tampered = deepcopy(packet)
    tampered["body"]["reading"]["devices"]["GPU-test"]["uptime_seconds"] = 1
    with pytest.raises(InvalidSignature):
        verify(tampered, s)


@pytest.mark.parametrize(
    "missing",
    ["unavailable", "unsupported", "original_present", "no_reset", "wrapped", "bad_witness"],
)
def test_no_approval_from_inconclusive_observations(attested, missing):
    k, scope, r = attested
    other = deepcopy(r)
    other.update(monotonic_ns=r["monotonic_ns"] + 10**9, boottime_ns=r["boottime_ns"] + 10**9)
    other["devices"]["GPU-test"]["uptime_seconds"] = 1
    other["started_ns"] = r["monotonic_ns"] + 1
    if missing in ("unavailable", "unsupported"):
        other["devices"]["GPU-test"] = dict(status=missing, uptime_seconds=None)
    elif missing == "original_present":
        other["pod_cgroups"][scope["pod_uids"][0]] = "populated"
    elif missing == "no_reset":
        other["devices"]["GPU-test"]["uptime_seconds"] = 21
    elif missing == "wrapped":
        other["boottime_ns"] = 2**32 * 10**9
    else:
        other["witness_pod_uid"] = scope["pod_uids"][0]
    if missing in ("wrapped", "bad_witness"):
        with pytest.raises(ValueError):
            verify(sign(scope, other, k), scope)
    else:
        assert not transitioned(r, verify(sign(scope, other, k), scope))


def test_relay_and_readmission_recheck_both_original_node_signatures(monkeypatch, attested):
    from contextlib import nullcontext
    from types import SimpleNamespace

    from gpu_platform.application import serving_incident_device_epoch as central
    from gpu_platform.domain.models import Problem
    from gpu_platform_evidence import digest

    akey, a, raw = attested
    bkey = Ed25519PrivateKey.generate()
    attempt = str(uuid4())
    a.update(
        node_uid=str(uuid4()),
        source={"source_id": str(uuid4())},
        retirement_sha256="a" * 64,
        plan_sha256="b" * 64,
    )
    b = dict(
        a,
        node_uid=str(uuid4()),
        source={"source_id": str(uuid4())},
        public_key=bkey.public_key().public_bytes_raw().hex(),
    )
    scopes = [a, b]
    hold = {"state": "Held", "unconsumed_microcredits": "1020"}
    group = {"id": str(uuid4()), "attempt_id": attempt}
    events = {}

    def record(gid, kind, receipt):
        assert gid == group["id"]
        events[receipt["scope_sha256"]] = {"body": receipt}

    u = SimpleNamespace(
        serving_groups=SimpleNamespace(event=record),
        serving_incidents=SimpleNamespace(device_epoch=lambda gid, sha: events.get(sha)),
        operations=SimpleNamespace(audit=lambda *args: None),
        commit=lambda: None,
    )
    monkeypatch.setattr(central, "scopes", lambda *args: (scopes, {"credit_hold": hold}))
    monkeypatch.setattr(central, "current", lambda *args: {"profile": "test-current"})
    actor = SimpleNamespace(id=str(uuid4()))
    monkeypatch.setattr(
        central.UserServingRecoveryService,
        "locked",
        lambda *args: (actor, {"project_id": "test"}, group, {}),
    )
    service = central.DeviceEpochService(lambda: nullcontext(u), None)
    for index, (key, scope) in enumerate([(akey, a), (bkey.private_bytes_raw(), b)]):
        if index == 1:
            early = deepcopy(raw)
            early["pod_cgroups"][scope["pod_uids"][0]] = "populated"
            early["monotonic_ns"] -= 10
            service.retain("test", "test", sign(scope, early, key))
            raw = deepcopy(raw)
            raw["devices"]["GPU-test"] = dict(status="unsupported", uptime_seconds=None)
        first = sign(scope, raw, key)
        receipt = service.retain("test", "test", first)
        assert not receipt["transition_verified"]
        assert service.retain("test", "test", first) == receipt
        if index == 1:
            with pytest.raises(Problem, match="IncidentDeviceEpochUnconfirmed"):
                central.review(u, None, {}, group, {})
        r = deepcopy(raw)
        r.update(
            started_ns=r["monotonic_ns"] + 1,
            monotonic_ns=r["monotonic_ns"] + 5,
            boottime_ns=r["boottime_ns"] + 8,
        )
        r["devices"]["GPU-test"]["uptime_seconds"] = 0
        if index == 1:
            r["started_ns"] += 1_000_000
            r["monotonic_ns"] += 1_000_000
            r["boottime_ns"] += 1_000_000
            r["devices"]["GPU-test"]["uptime_seconds"] = None
            r["module_init"] = dict(
                status="matched",
                banner="NVIDIA UNIX Open Kernel Module test",
                source_us=raw["monotonic_ns"] // 1000 + 1,
                identified_devices=["GPU-test"],
            )
        saved = service.retain("test", "test", sign(scope, r, key))
        assert saved["transition_verified"]
    review, _ = central.review(u, None, {}, group, {})
    assert review["credit_hold"] == hold and len(review["driver_evidence"]["nodes"]) == 2
    events[digest(b)]["body"]["observation"] = events[digest(a)]["body"]["observation"]
    with pytest.raises(Problem, match="IncidentDeviceEpochEvidenceRequired"):
        central.review(u, None, {}, group, {})


def test_kernel_module_initialization_must_follow_original_absence_on_same_boot(attested):
    key, scope, first = attested
    first["devices"]["GPU-test"] = dict(status="unsupported", uptime_seconds=None)
    second = deepcopy(first)
    second.update(started_ns=40 * 10**9, monotonic_ns=41 * 10**9, boottime_ns=41 * 10**9)
    event = dict(
        status="matched",
        banner="NVIDIA UNIX Open Kernel Module for x86_64  610.43.02",
        source_us=35 * 10**6,
        identified_devices=["GPU-test"],
    )
    second["module_init"] = event
    assert transitioned(
        verify(sign(scope, first, key), scope), verify(sign(scope, second, key), scope)
    )
    for field, value in (
        ("source_us", 10**6),
        ("source_us", 30 * 10**6),
        ("identified_devices", []),
    ):
        changed = dict(second, module_init=dict(event, **{field: value}))
        assert not transitioned(first, verify(sign(scope, changed, key), scope))
    for bad in (
        dict(source_us=42 * 10**6),
        dict(status="no_match"),
        dict(banner="GPU restart requested"),
        dict(identified_devices=["GPU-other"]),
    ):
        with pytest.raises(ValueError):
            verify(sign(scope, dict(second, module_init={**event, **bad}), key), scope)
    unavailable = dict(second, module_init=dict(event, status="no_match", source_us=None))
    assert not transitioned(first, verify(sign(scope, unavailable, key), scope))
    first["pod_cgroups"][scope["pod_uids"][0]] = "populated"
    assert not transitioned(first, second)
