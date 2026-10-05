"""Actual local API/auth/fresh PG/ELF/pidfd/journal; native rights/Pod/TLS are fixtures.

No real pause/runc/GPU/deadline installation or pilot acceptance is asserted.
"""

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_sandbox_execution as execution
import test_runtime_sandbox_launch as launch
import test_runtime_sandbox_provision as first
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    reference,
)
from gpu_platform_agent.runtime_provision import ProvisionError
from gpu_platform_agent.runtime_sandbox_inputs import capture, validate_factory
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_evidence import canonical
from gpu_platform_evidence.boundary_events import signed
from runtime_member_fixture import member_fixture
from test_administration import membership
from test_runtime_allocation_head_api import APITransport
from test_runtime_permission_api import PATH, counts
from test_runtime_sandbox_member import (
    placement_case as placement_case,
)
from test_runtime_sandbox_member import (
    registry_case as registry_case,
)
from test_runtime_sandbox_member import (
    remote,
)
from test_runtime_sandbox_member import (
    sandbox as sandbox,
)

elf = first.elf
oracle = launch.oracle


@pytest.fixture
def setup(h, sandbox, tmp_path, elf, monkeypatch):
    member, now = sandbox
    central = remote(h, now)
    prepared = central.prepare_member(member, current=lambda: None)
    monkeypatch.setattr(
        execution, "member_fixture", lambda target: member_fixture(target, prepared)
    )
    fixture = first.setup.__wrapped__(member, tmp_path, elf, monkeypatch)
    s = next(fixture)
    original = OriginalSandboxMemberPreparation(
        member,
        central,
        s["original"].graph.upstream,
        creation_lease=s["original"].creation_lease,
        current=lambda: None,
    )
    receipt = json.loads(s["original"].graph.receipt)
    original.accept(receipt)
    s["original"] = original
    s["remote"] = central
    s["now"] = now
    s["kwargs"]["clock"] = lambda: now
    s["kwargs"]["permission_remote"] = central
    try:
        yield s
    finally:
        fixture.close()


def restore(s, receipt, **kwargs):
    options = dict(
        current_reader=lambda *_: s["state"][0],
        sandbox_preparation=s["original"],
        permission_remote=s["remote"],
        clock=lambda: s["now"],
    )
    return bootstrap.restore(s["directory"], receipt, **(options | kwargs))


def test_CPU_first_real_central_before_claim_bound_before_handler_signed_bootstrap(h, setup):
    s = setup
    before = counts(h)
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        permissions = handler.authority.current_reader
        assert type(permissions) is CentralRuntimePermissions
        assert permissions.remote is s["remote"] and permissions.peer_sha256 == original.sha256
        assert first.calls(s["root"]) == []
        body, _, _, _ = bootstrap.load(s["directory"], receipt)
        descriptor = body["sandbox_permissions"]
        assert descriptor == permissions.cpu_binding
        assert descriptor["reference"] == reference(s["target"], handler.custody_sha256)
        assert descriptor["peer_sha256"] == original.sha256
        assert descriptor["origin"] == "http://127.0.0.1"
        assert s["remote"].transport.token not in canonical(descriptor).decode()
        assert before == counts(h)
        assert handler.invoke("create")["native_invoked"]
        assert not handler.invoke("create")["native_invoked"]
        old = handler.authority.journal.bundle()
        handler.authority.close()
        with restore(s, receipt) as retained:
            assert retained.authority.journal.bundle() == old
            assert type(retained.authority.current_reader) is CentralRuntimePermissions
            assert not retained.invoke("create")["native_invoked"]
            assert retained.invoke("start")["native_invoked"]
    assert first.calls(s["root"]) == ["create", "start"]


@pytest.mark.parametrize("bad", ["missing", "callback", "different-remote", "origin", "kind"])
def test_CPU_signed_reader_cannot_be_omitted_or_rebased_on_restore(h, setup, bad):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        old = handler.authority.journal.bundle()
        handler.authority.close()
        options = {}
        if bad == "missing":
            options["permission_remote"] = None
        elif bad == "callback":
            options["permission_remote"] = lambda *_: True
        elif bad == "different-remote":
            options["permission_remote"] = remote(h, s["now"])
        elif bad == "origin":
            s["remote"].transport.server = "http://localhost"
        else:
            s["remote"].transport.kind = "release"
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            restore(s, receipt, **options)
        assert first.calls(s["root"]) == []
        assert not old["records"]
        assert bootstrap.inspect(s["directory"], receipt)["operations"] == {}


@pytest.mark.parametrize("field,value", [("server", "http://localhost"), ("kind", "release")])
def test_CPU_restore_rechecks_signed_origin_after_authority_construction(
    setup, monkeypatch, field, value
):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        handler.authority.close()
        before = bootstrap.inspect(s["directory"], receipt)
        authority_init = bootstrap.RuntimeDispatchAuthority.__init__
        previous = getattr(s["remote"].transport, field)

        def changed_after_validation(authority, *args, **kwargs):
            authority_init(authority, *args, **kwargs)
            setattr(s["remote"].transport, field, value)

        with monkeypatch.context() as patch:
            patch.setattr(bootstrap.RuntimeDispatchAuthority, "__init__", changed_after_validation)
            with pytest.raises(bootstrap.RuntimeBootstrapError):
                with restore(s, receipt):
                    pass
        assert first.calls(s["root"]) == []
        assert bootstrap.inspect(s["directory"], receipt) == before
        setattr(s["remote"].transport, field, previous)
        with restore(s, receipt) as retained:
            assert (
                retained.authority.current_reader.cpu_binding
                == bootstrap.load(s["directory"], receipt)[0]["sandbox_permissions"]
            )


def test_CPU_same_origin_credential_rotation_rechecks_current_auth_and_preserves_owned(h, setup):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        assert handler.invoke("create")["native_invoked"]
        handler.authority.close()
        previous = s["remote"].transport.token
        s["remote"].transport.token = "revoked-fixture-credential"
        with restore(s, receipt) as retained:
            with pytest.raises(RuntimeHandlerError):
                retained.invoke("kill")
        s["remote"].transport.token = previous
        assert membership(h).status_code == 200
        s["original"].lost = True
        s["state"][0] = replace(
            s["state"][0],
            source_current=False,
            independent_deadline_current=False,
            launch_fenced=True,
        )
        with restore(s, receipt, recovery_only=True) as retained:
            assert not retained.invoke("create")["native_invoked"]
            assert retained.invoke("kill")["native_invoked"]
            with pytest.raises(RuntimeHandlerError):
                retained.invoke("start")
    assert first.calls(s["root"]) == ["create", "kill"]


@pytest.mark.parametrize("loss", ["network", "nonce", "ceiling", "denied"])
def test_CPU_final_central_reply_loss_is_before_first_claim(h, setup, loss):
    s = setup

    class Changed(APITransport):
        def open(self, request, timeout):
            if request.full_url.endswith(PATH):
                if loss in {"network", "denied"}:
                    raise OSError("private fixture operator credential")
                value = json.loads(super().open(request, timeout).read())
                value["request_sha256" if loss == "nonce" else "execution_enabled"] = (
                    "0" * 64 if loss == "nonce" else True
                )
                return io.BytesIO(json.dumps(value).encode())
            return super().open(request, timeout)

    s["remote"].transport.http = Changed(h.client)
    with first.caller(s) as (original, scope), pytest.raises(ProvisionError):
        first.create(s, original, scope)
    first.unclaimed(s)


@pytest.mark.parametrize(
    "bit",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
        "origin",
    ],
)
def test_CPU_rechecks_native_caller_and_origin_after_first_central_IO(setup, bit):
    s = setup
    inspect = s["remote"].inspect

    def changed(*args):
        value = inspect(*args)
        if bit == "origin":
            s["remote"].transport.server = "http://localhost"
        else:
            s["state"][0] = replace(s["state"][0], **{bit: bit == "launch_fenced"})
        return value

    s["remote"].inspect = changed
    with first.caller(s) as (original, scope), pytest.raises(ProvisionError):
        first.create(s, original, scope)
    first.unclaimed(s)


@pytest.mark.parametrize("bad", ["callback", "other-remote"])
def test_CPU_factory_requires_same_original_preparation_remote_before_io(h, setup, bad):
    s = setup
    value = (lambda *_: True) if bad == "callback" else remote(h, s["now"])
    with first.caller(s) as (original, scope), pytest.raises(ProvisionError):
        first.create(s, original, scope, permission_remote=value)
    first.unclaimed(s)


def test_CPU_32_first_contenders_same_central_one_signed_claim(setup):
    s = setup
    with first.caller(s) as (original, scope):

        def attempt(i):
            try:
                return first.create(s, original, scope, journal_directory=s["directory"] + str(i))
            except ProvisionError:
                return None

        with ThreadPoolExecutor(max_workers=32) as pool:
            results = list(pool.map(attempt, range(32)))
        assert len([r for r in results if r is not None]) == 1
        assert first.calls(s["root"]) == []


@pytest.mark.parametrize("phase,committed", [("Receipt", False), ("Receipt", True)])
def test_CPU_response_loss_retains_same_signed_policy_and_no_second_effect(
    setup, monkeypatch, phase, committed
):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        append = handler.authority.journal.append

        def failed(kind, *args, **kwargs):
            if kind == phase:
                if committed:
                    append(kind, *args, **kwargs)
                raise OSError("private fixture receipt loss")
            return append(kind, *args, **kwargs)

        monkeypatch.setattr(handler.authority.journal, "append", failed)
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")
        handler.authority.close()
        with restore(s, receipt) as retained:
            if committed:
                assert not retained.invoke("create")["native_invoked"]
            else:
                with pytest.raises(RuntimeHandlerError):
                    retained.invoke("create")
        assert first.calls(s["root"]) == ["create"]


@pytest.mark.parametrize(
    "field", ["peer_sha256", "reference", "profile", "origin", "transport_kind"]
)
def test_CPU_signed_descriptor_corruption_or_signature_loss_is_closed(setup, field):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = first.create(s, original, scope)
        handler.authority.close()
        path = Path(s["directory"]) / bootstrap.NAME
        envelope = json.loads(path.read_bytes())
        if field == "reference":
            envelope["body"]["sandbox_permissions"][field]["custody_sha256"] = "0" * 64
        else:
            envelope["body"]["sandbox_permissions"][field] = "bad"
        path.write_bytes(canonical(signed(s["key"], bootstrap.DOMAIN, envelope["body"])))
        altered = hashlib.sha256(path.read_bytes()).hexdigest()
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            bootstrap.load(s["directory"], altered)
        assert first.calls(s["root"]) == []


def test_CPU_closed_source_factory_accepts_only_same_typed_remote(setup):
    s = setup
    factory = {k: v for k, v in s["kwargs"].items() if k != "bundle_pin"}
    factory.update(preparation=s["original"], creation_lease=s["original"].creation_lease)
    validate_factory(factory)
    for fields in (
        {"permission_remote": lambda *_: True},
        {"peer_sha256": "0" * 64},
        {"head_reader": object()},
    ):
        with pytest.raises(ValueError):
            validate_factory(factory | fields)


def test_CPU_original_source_first_authorizer_forwards_same_central_reader(
    h, sandbox, tmp_path, elf, oracle, monkeypatch
):
    launch.original_go_manager.__wrapped__(oracle, monkeypatch)
    member, now = sandbox
    central = remote(h, now)

    def approved_fixture(target):
        return member_fixture(target, central.prepare_member(target, current=lambda: None))

    monkeypatch.setattr(execution, "member_fixture", approved_fixture)
    monkeypatch.setattr(launch, "NOW", now)
    fixture = launch.setup.__wrapped__(member, tmp_path, elf, monkeypatch)
    s = next(fixture)
    try:
        original = OriginalSandboxMemberPreparation(
            s["source"].member,
            central,
            s["original"].graph.upstream,
            creation_lease=s["original"].creation_lease,
            current=lambda: None,
        )
        original.accept(json.loads(s["original"].graph.receipt))
        s["original"] = original
        s["factory"].update(preparation=original, permission_remote=central)
        s["plan"] = capture(s["source"], original, **s["arguments"])
        assert not s["rootfs"].exists()
        launch.mount(s)
        with launch.origin_scope(s) as origin, launch.child(s) as (pid, prefix):
            authorizer = launch.first(s, origin, prefix)
            with launch.scope(authorizer, pid, launch.argv(s)) as (handler, current):
                assert type(handler.authority.current_reader) is CentralRuntimePermissions
                assert handler.authority.current_reader.remote is central
                assert handler.invoke("create")["native_invoked"]
                current()
        body, _, _, _ = bootstrap.load(str(s["factory"]["journal_directory"]), authorizer.receipt)
        assert body["sandbox_permissions"]["peer_sha256"] == authorizer.original.sha256
        assert launch.calls(s["root"]) == ["create"]
    finally:
        fixture.close()
