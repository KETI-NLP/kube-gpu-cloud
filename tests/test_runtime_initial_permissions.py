"""Real original factory/journal/API; allocation/OS/GPU/creator are fixtures."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_runtime_allocation_intent as f
import test_runtime_permission_api as central
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
    reference,
)
from gpu_platform_evidence import canonical
from test_runtime_allocation_head_api import APITransport

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared


def policy(factory):
    return factory["permission_remote"].transport.http


def reject(*_):
    raise ValueError("private credential/body must not escape")


@pytest.mark.parametrize("change", ["missing", "callback", "peer", "bad-peer", "boolean-peer"])
def test_new_pending_factory_cannot_omit_typed_central_pair(prepared, change):
    bundle, factory, *_ = prepared
    kwargs = dict(factory)
    if change == "missing":
        kwargs.pop("permission_remote")
        kwargs.pop("peer_sha256")
    elif change == "callback":
        kwargs["permission_remote"] = lambda *_: True
    else:
        kwargs["peer_sha256"] = {"peer": None, "bad-peer": "bad", "boolean-peer": True}[change]
    key = Path(factory["key_file"]).read_bytes()
    with pytest.raises(provision.ProvisionError, match="^RuntimeInitialProvisionRejected$"):
        provision.create_node(bundle, **kwargs)
    assert not factory["journal_directory"].exists()
    assert not Path(bundle.directory, "initial-custody.json").exists()
    assert Path(factory["key_file"]).read_bytes() == key


def test_first_admission_before_claim_then_existing_reader_without_native_grant(prepared):
    bundle, factory, _, _, _, _, _, inputs = prepared
    transport = policy(factory)

    def before(query):
        if len(transport.calls) == 1:
            assert query["operation"] == "create" and query["phase"] == "NewAdmission"
            assert not factory["journal_directory"].exists()
            assert not Path(bundle.directory, "initial-custody.json").exists()

    transport.hook = before
    node, receipt = provision.create_node(bundle, **factory)
    try:
        p = node.handler.authority.current_reader
        assert type(p) is CentralRuntimePermissions
        assert p.remote is factory["permission_remote"] and p.peer_sha256 == factory["peer_sha256"]
        assert p.original_reader is factory["current_reader"]
        assert p.ref == reference(
            bundle.target, node.handler.custody_sha256, bundle.gpu_spec.program
        )
        assert all(query["reference"] == p.ref for query in transport.calls)
        assert len({query["nonce"] for query in transport.calls}) == len(transport.calls) >= 3
        assert node.handler.authority.journal.state()["sequence"] == 0
        assert Path(factory["journal_directory"], "runtime-bootstrap.json").exists()
        with pytest.raises(RuntimeHandlerError):
            node.handler.invoke("create")
        current = p(bundle.target, "create")
        assert not current.allocation_current and not current.independent_deadline_current
        assert current.launch_fenced and not current.source_current
        assert f.fixtures.fixtures.calls(inputs[-1]) == []
        assert b"local-initial-permission-fixture-token" not in canonical(
            bootstrap.load(str(factory["journal_directory"]), receipt)[0]
        )
    finally:
        node.handler.authority.close()


@pytest.mark.parametrize("loss", ["central", "permission", "ownership", "clock", "expired"])
def test_initial_central_io_rechecks_provider_and_time_before_claim(prepared, loss):
    bundle, factory, _, _, _, clock, _, inputs = prepared

    def revoke(_):
        if loss == "central":
            reject()
        elif loss in {"permission", "ownership"}:
            inputs[3][0] = replace(inputs[3][0], **{loss + "_current": False})
        elif loss == "clock":
            clock[0] -= timedelta(seconds=1)
        else:
            clock[0] += timedelta(hours=1)

    policy(factory).hook = revoke
    with pytest.raises(provision.ProvisionError, match="^RuntimeInitialProvisionRejected$"):
        provision.create_node(bundle, **factory)
    assert not factory["journal_directory"].exists()
    assert not Path(bundle.directory, "initial-custody.json").exists()
    assert f.fixtures.fixtures.calls(inputs[-1]) == []


@pytest.mark.parametrize("after_bootstrap", [False, True])
def test_revocation_after_claim_keeps_original_partial_history(prepared, after_bootstrap):
    bundle, factory, *_ = prepared
    boot = Path(factory["journal_directory"], "runtime-bootstrap.json")

    def revoke(_):
        if boot.exists() if after_bootstrap else factory["journal_directory"].exists():
            reject()

    policy(factory).hook = revoke
    with pytest.raises(provision.ProvisionError):
        provision.create_node(bundle, **factory)
    assert Path(bundle.directory, "initial-custody.json").exists()
    assert Path(factory["journal_directory"], "boundary.sqlite3").exists()
    assert boot.exists() is after_bootstrap
    policy(factory).hook = lambda *_: None
    with pytest.raises(provision.ProvisionError):
        provision.create_node(
            bundle,
            **(factory | {"journal_directory": factory["journal_directory"].with_name("another")}),
        )
    assert not factory["journal_directory"].with_name("another").exists()


def test_32_competing_first_admissions_still_have_one_original_custody(prepared):
    bundle, factory, *_ = prepared

    def create(_):
        try:
            return provision.create_node(bundle, **factory)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(create, range(32)))
    winners = [v for v in results if v is not None]
    assert len(winners) == 1
    try:
        assert type(winners[0][0].handler.authority.current_reader) is CentralRuntimePermissions
        assert winners[0][0].handler.authority.journal.state()["sequence"] == 0
    finally:
        winners[0][0].handler.authority.close()


def test_same_reader_uses_original_Known_Owned_and_restores_without_first_admission(prepared):
    bundle, factory, _, _, _, _, _, inputs = prepared
    node, receipt = provision.create_node(bundle, **factory)
    reader = policy(factory)
    try:
        f.opened(prepared)
        f.fixtures.install(node, inputs)
        inputs[3][0] = replace(
            inputs[3][0],
            allocation_current=True,
            independent_deadline_current=True,
            launch_fenced=False,
        )  # Explicit TEST native authority; central policy grants none of it.
        assert node.handler.invoke("create")["native_invoked"]

        def revoke(query):
            if query["phase"] == "NewAdmission":
                reject()

        reader.hook = revoke
        assert not node.handler.invoke("create")["native_invoked"]
        with pytest.raises(RuntimeHandlerError):
            node.handler.invoke("start")
        history = node.handler.authority.journal.bundle()
        peer_sha = node.handler.authority.current_reader.peer_sha256
        node.handler.authority.close()
        with bootstrap.restore(
            str(factory["journal_directory"]),
            receipt,
            current_reader=factory["current_reader"],
            head_reader=factory["head_reader"],
            os_reader=factory["os_reader"],
            clock=factory["clock"],
        ) as restored:
            CentralRuntimePermissions(
                restored.authority,
                bundle.target,
                factory["permission_remote"],
                peer_sha,
                program=bundle.gpu_spec.program,
            )
            assert restored.authority.journal.bundle() == history
            assert not restored.invoke("create")["native_invoked"]
            assert reader.calls[-1]["phase"] == "Owned"
            assert restored.invoke("kill")["native_invoked"]
            assert reader.calls[-1]["phase"] == "Owned"
    finally:
        node.handler.authority.close()


@pytest.mark.parametrize("credential", ["operator", "user"])
def test_real_central_auth_does_not_admit_unrelated_factory_before_claim(prepared, h, credential):
    bundle, factory, *_ = prepared
    transport = APITransport(h.client)
    remote = RuntimePermissionRemote(
        AuthorityRemote(
            "allocation",
            "http://127.0.0.1",
            h.operator if credential == "operator" else h.token,
            opener=transport,
        ),
        clock=factory["clock"],
    )
    accounting = central.counts(h)
    with pytest.raises(provision.ProvisionError):
        provision.create_node(bundle, **(factory | {"permission_remote": remote}))
    assert transport.calls == [("POST", "http://127.0.0.1" + central.PATH)]
    assert central.counts(h) == accounting
    assert not factory["journal_directory"].exists()
    assert not Path(bundle.directory, "initial-custody.json").exists()
