"""Real API/auth/fresh /tmp PG + local OCI bytes; creator/GPU remain fixtures."""

import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_permission_api as f
import test_user_serving_metering as metering
from gpu_platform_agent import runtime_cri_inputs as inputs
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionError,
    RuntimePermissionRemote,
    binding_reference,
)
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_evidence import runtime_program_preparation as contract
from test_administration import OPERATOR, membership, principal
from test_runtime_allocation_head_api import APITransport
from test_runtime_image import make_archive, rootfs

metered_user = f.metered_user
target = f.target
oidc = f.oidc
signing_keys = f.signing_keys


@pytest.fixture(autouse=True)
def original_image(tmp_path, monkeypatch):
    archive, approved, *_ = make_archive(tmp_path)
    approved = approved.replace("local.test", "ghcr.io")  # Same manifest digest, approved registry.
    original = metering.draft

    def draft(h):
        value = original(h)
        for image in value["spec"]["images"]:
            image["reference"] = approved
        return value

    monkeypatch.setattr(metering, "draft", draft)
    return archive, approved, str(rootfs(tmp_path))


@pytest.fixture
def pending(target):
    return replace(target, allocation_binding_profile="intent-v2", spec_sha256="0" * 64)


def query(target):
    return {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": binding_reference(target),
        "operation": "create",
        "phase": "NewAdmission",
    }


def post(h, value, token=None):
    return h.client.post(
        contract.PATH, json=value, headers={"Authorization": "Bearer " + (token or h.operator)}
    )


@pytest.fixture
def setup(h, pending, metered_user, original_image, tmp_path):
    bundle = tmp_path / pending.container_id
    bundle.mkdir(mode=0o700)
    transport = APITransport(h.client)
    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport),
        clock=lambda: metered_user["now"],
    )
    lock = threading.RLock()  # Explicit fixture, NOT actual sole creator/allocation authority.
    held = [0]
    state = [CurrentRuntime(pending.sha256, pending.scope, True, True, False, False, False, True)]

    @contextmanager
    def lease(t):
        assert t is pending
        with lock:
            held[0] += 1
            try:
                yield
            finally:
                held[0] -= 1

    def current(t, op):
        assert t is pending and op == "create" and held[0]
        return state[0]

    return (
        pending,
        {
            "remote": remote,
            "creation_lease": lease,
            "current_reader": current,
            "clock": lambda: metered_user["now"],
            "runtime_environment": {"LWS_WORKER_INDEX": str(pending.rank), "LWS_GROUP_SIZE": "2"},
            "archive": original_image[0],
            "root": original_image[2],
            "bundle": str(bundle),
            "bundle_pin": DirectoryPin.capture(str(bundle)),
        },
        state,
        transport,
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_original_central_program_is_read_before_custody_without_new_accounting(
    h, pending, metered_user, original_image, rank
):
    t = replace(pending, rank=rank)
    value = query(t)
    before = f.counts(h)
    response = post(h, value)
    assert response.status_code == 200
    contract.response(response.json(), value)
    assert response.json()["deployment_id"] == str(metered_user["row"]["id"])
    assert response.json()["draft"]["spec"]["images"][0]["reference"] == original_image[1]
    assert "custody_sha256" not in value["reference"] and "custody_sha256" not in response.json()
    assert all(response.json()[n] is False for n in f.contract.CEILING)
    assert response.headers["cache-control"] == "no-store"
    assert f.counts(h) == before


@pytest.mark.parametrize("token", ["user", "other", "source", "unknown"])
def test_program_read_requires_current_operator_not_user_or_ingest(h, pending, token):
    credential = {
        "user": h.token,
        "other": h.bob,
        "source": "allocation-source-fixture",
        "unknown": "unknown-fixture",
    }[token]
    response = post(h, query(pending), credential)
    assert response.status_code in {401, 403}
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("field", ["binding_sha256", "group_id", "node_uid", "generation", "rank"])
def test_changed_original_reference_cannot_select_a_different_program(h, pending, field):
    value = query(pending)
    if field.endswith("sha256"):
        value["reference"][field] = "f" * 64
    elif field in {"generation", "rank"}:
        value["reference"][field] += 1
    else:
        value["reference"][field] = str(uuid4())
    assert post(h, value).status_code in {404, 409, 422}


@pytest.mark.parametrize(
    "bad", ["custody", "program", "snapshot", "spec", "Owned", "start", "extra", "bool"]
)
def test_preparation_contract_has_no_owned_or_native_admission_bypass(h, pending, bad):
    value = query(pending)
    if bad == "custody":
        value["reference"]["custody_sha256"] = "0" * 64
    elif bad == "program":
        value["reference"]["program_intent_sha256"] = "a" * 64
    elif bad == "snapshot":
        value["reference"].pop("allocation_binding_profile")
    elif bad == "spec":
        value["reference"]["spec_sha256"] = "a" * 64
    elif bad == "Owned":
        value["phase"] = "Owned"
    elif bad == "start":
        value["operation"] = "start"
    elif bad == "extra":
        value["allocation_authority_verified"] = True
    else:
        value["reference"]["generation"] = True
    response = post(h, value)
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("loss", ["user", "membership", "operator-membership", "policy"])
def test_current_policy_revocation_denies_new_program_read_and_preserves_owned(h, pending, loss):
    if loss == "user":
        assert principal(h).status_code == 200
    elif loss == "membership":
        assert membership(h).status_code == 200
    elif loss == "operator-membership":
        assert membership(h, target=OPERATOR).status_code == 200
    else:
        from test_user_submissions import policy, publish

        p = policy(h, 2)
        p["enabled"] = False
        assert publish(h, p, revision=1).status_code == 200
    before = f.counts(h)
    response = post(h, query(pending))
    assert response.status_code in {401, 403, 404, 409}
    assert response.headers["cache-control"] == "no-store"
    value = f.request(pending, phase="Owned", operation="kill")
    # Existing project-authority checks intentionally mask revoked membership with 404.
    assert f.post(h, value).status_code == (404 if loss == "operator-membership" else 200)
    assert f.counts(h) == before


def test_provider_independent_OIDC_program_read_and_current_database_revocation(
    h, pending, oidc, signing_keys
):
    client, _ = oidc
    headers = f.oidc_fixtures.auth(signing_keys, "admin")
    value = query(pending)
    result = client.post(contract.PATH, json=value, headers=headers)
    assert result.status_code == 200
    contract.response(result.json(), value)
    assert membership(h).status_code == 200
    assert client.post(contract.PATH, json=query(pending), headers=headers).status_code in {
        403,
        404,
        409,
    }


def test_actual_API_program_and_local_image_feed_same_original_inputs(h, setup):
    t, kwargs, _, transport = setup
    before = f.counts(h)
    result = inputs.prepare(t, **kwargs)
    assert result.current() is result
    assert result.image.reference == result.program.binding(t)
    assert result.program.command(t)[0] == result.program.draft.spec.argv[0]
    assert Path(kwargs["bundle"]).stat().st_ino == kwargs["bundle_pin"].inode
    assert list(Path(kwargs["bundle"]).iterdir()) == []
    assert len(transport.calls) == 3 and all(
        url.endswith(contract.PATH) for _, url in transport.calls
    )
    assert "private-" not in repr(result) and repr(result) == "PreparedCRIInputs()"
    assert f.counts(h) == before


@pytest.mark.parametrize(
    "bad",
    ["image", "warm-custody", "warm-pid", "boot", "permission", "missing-lease", "untyped-remote"],
)
def test_bad_original_inputs_never_write_or_adopt(setup, bad):
    t, kwargs, state, transport = setup
    retained = None
    if bad == "image":
        Path(kwargs["root"], "bin/program").write_bytes(b"changed original image")
    elif bad in {"warm-custody", "warm-pid"}:
        retained = Path(
            kwargs["bundle"], "initial-custody.json" if bad == "warm-custody" else "init.pid"
        )
        retained.write_bytes(b"retained original bytes")
        retained.chmod(0o600)
    elif bad == "boot":
        state[0] = replace(state[0], scope=replace(t.scope, boot_id=str(uuid4())))
    elif bad == "permission":
        state[0] = replace(state[0], permission_current=False)
    elif bad == "missing-lease":
        kwargs["creation_lease"] = None
    else:
        kwargs["remote"] = lambda *_: True
    with pytest.raises(inputs.CRIInputsError, match="^RuntimeCRIInputsRejected$"):
        inputs.prepare(t, **kwargs)
    if retained is not None:
        assert retained.read_bytes() == b"retained original bytes"
    if bad != "image":
        assert transport.calls == []


def test_user_revocation_during_first_API_IO_is_rechecked_after_image_work(h, setup):
    t, kwargs, _, transport = setup
    original = transport.open

    def changed(req, timeout):
        result = original(req, timeout)
        if len(transport.calls) == 1:
            assert membership(h).status_code == 200
        return result

    transport.open = changed
    with pytest.raises(inputs.CRIInputsError):
        inputs.prepare(t, **kwargs)
    assert len(transport.calls) == 2 and list(Path(kwargs["bundle"]).iterdir()) == []


@pytest.mark.parametrize("mutation", ["image", "claim", "boot", "reader", "central"])
def test_original_input_loss_during_central_IO_cannot_publish_prepared_inputs(h, setup, mutation):
    t, kwargs, state, transport = setup
    original = transport.open

    def changed(req, timeout):
        result = original(req, timeout)
        if len(transport.calls) == 2:
            if mutation == "image":
                Path(kwargs["root"], "bin/program").write_bytes(b"changed during IO")
            elif mutation == "claim":
                Path(kwargs["bundle"], "initial-custody.json").write_bytes(b"retained claim")
            elif mutation == "boot":
                state[0] = replace(state[0], scope=replace(t.scope, boot_id=str(uuid4())))
            elif mutation == "reader":
                state[0] = replace(state[0], ownership_current=False)
            else:
                assert membership(h).status_code == 200
        return result

    transport.open = changed
    if mutation == "central":
        # Point-in-time read is not a distributed fence. The NEXT current read,
        # not the old successful response, must reject this revoked authority.
        result = inputs.prepare(t, **kwargs)
        with pytest.raises(inputs.CRIInputsError):
            result.current()
    else:
        with pytest.raises(inputs.CRIInputsError):
            inputs.prepare(t, **kwargs)


@pytest.mark.parametrize("bad", ["nonce", "draft", "intent", "options", "grant", "extra", "clock"])
def test_remote_closed_program_response_is_not_authority(h, setup, bad):
    t, kwargs, _, transport = setup
    original = transport.open

    def tampered(req, timeout):
        response = original(req, timeout)
        value = json.loads(response.read())
        if bad == "nonce":
            value["request_sha256"] = "f" * 64
        elif bad == "draft":
            value["draft"]["options"]["worker_argv"] = ["attacker"]
        elif bad == "intent":
            value["program_intent_sha256"] = "f" * 64
        elif bad == "options":
            value["program_options_sha256"] = "f" * 64
        elif bad == "grant":
            value["execution_enabled"] = True
        elif bad == "extra":
            value["Secret"] = "not-real-secret"
        else:
            value["observed_at"] = "2000-01-01T00:00:00+00:00"
        return io.BytesIO(json.dumps(value).encode())

    transport.open = tampered
    with (
        kwargs["creation_lease"](t),
        pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"),
    ):
        kwargs["remote"].prepare_program(t, kwargs["runtime_environment"], current=lambda: None)


def test_32_current_reads_and_service_reopen_keep_same_image_program_and_no_journal(h, setup):
    t, kwargs, _, transport = setup
    result = inputs.prepare(t, **kwargs)
    before = f.counts(h)
    with ThreadPoolExecutor(max_workers=16) as pool:
        values = list(pool.map(lambda _: result.current(), range(32)))
    assert all(v is result for v in values)
    reopened = inputs.prepare(t, **kwargs)  # Before native claim; NOT manager-crash recovery.
    assert reopened.program.sha256 == result.program.sha256
    assert reopened.image.record() == result.image.record()
    assert list(Path(kwargs["bundle"]).iterdir()) == [] and f.counts(h) == before
    assert len(transport.calls) == 36
