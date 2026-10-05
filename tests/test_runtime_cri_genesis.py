"""Real origin/first journal/bootstrap; sole creator/current/OS/GPU are fixtures."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import test_runtime_cri_bundle as f
import test_runtime_provision as provision_f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_allocation as allocation
from test_runtime_allocation_intent import PermissionFixture
from test_runtime_cri_origin import command, managed

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
incoming = f.incoming


@pytest.fixture
def inputs(image_native, tmp_path, monkeypatch):
    values = provision_f.inputs.__wrapped__(image_native, tmp_path, monkeypatch)
    target, kwargs, old, current, counter = values
    intent = allocation.snapshot_intent(kwargs["allocation"])
    target = replace(
        target,
        allocation_binding_profile=allocation.INTENT,
        allocation_sha256=allocation.intent_sha256(intent),
    )
    kwargs["allocation"] = intent
    return target, kwargs, old, current, counter


@pytest.fixture
def genesis(incoming, tmp_path, monkeypatch):
    target, options, inputs = incoming
    # Fixture's first bundle is made by the existing compiler, not containerd.
    path = Path(options["directory"])
    final = path.with_name(target.container_id)
    path.rename(final)
    options["directory"] = str(final)
    monkeypatch.setattr(peer, "local_boot", lambda: target.boot_id)  # Explicit fixture boot.
    bundle = f.receive(incoming)  # Original validation ONLY, no claim/journal/native call.
    factory = provision_f.factory_kwargs(bundle, inputs, tmp_path)
    # One original cooperating TEST lease covers both existing paths.
    options["creation_lease"] = factory["creation_lease"]
    old = inputs[2]
    factory["head_reader"] = RuntimeAllocationHeadReader(
        old.head_reader.box,
        old.head_reader.remote,
        bundle.target,
        registration_sha256=digest(old.head_reader.box.registered),
        session_id=old.head_reader.session_id,
        max_age=old.head_reader.max_age,
        clock=old.clock,
        pending=True,
    )
    policy = PermissionFixture(old.clock)
    factory["permission_remote"] = RuntimePermissionRemote(
        AuthorityRemote(
            "allocation", "http://127.0.0.1", "local-genesis-policy-fixture", opener=policy
        ),
        clock=old.clock,
    )
    factory["cri"] = CRINativeOptions("/run/containerd/runc/k8s.io")
    inputs[3][0] = replace(
        inputs[3][0],
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    with managed(tmp_path, container_id=target.container_id, bundle=final) as (
        endpoint,
        process,
        identity,
    ):
        with endpoint.scope() as origin:
            yield target, options, factory, origin, process, policy, inputs


def create(genesis, **changes):
    target, options, factory, origin, *_ = genesis
    return handoff.create_cri_node(
        target, origin=origin, handoff=options, factory=factory | changes
    )


def test_original_genesis_binding_without_Connect_inside_Create_and_no_GPU_grant(genesis):
    target, options, factory, origin, process, _, inputs = genesis
    key = Path(factory["key_file"]).read_bytes()
    original_raw = Path(options["directory"], "config.json").read_bytes()
    node, receipt, identity = create(genesis)
    try:
        assert identity is origin.identity
        reader = node.handler.authority.current_reader
        assert type(reader) is CentralRuntimePermissions and reader.peer_sha256 == identity.sha256
        assert reader.original_reader is factory["current_reader"]
        assert node.handler.native.bundle == options["directory"]
        assert node.handler.authority.journal.state()["sequence"] == 0
        assert command(process, "count")["calls"] == 1
        assert node.handler.native.cri == factory["cri"]
        assert Path(factory["key_file"]).read_bytes() == key
        assert Path(options["directory"], "config.json").read_bytes() == original_raw
        raw = bootstrap.load(str(factory["journal_directory"]), receipt)[0]
        assert bootstrap.shim_identity(raw) == identity
        assert node.handler.original_shim is identity
        assert b"local-genesis-policy-fixture" not in json.dumps(raw).encode()
        with pytest.raises(RuntimeHandlerError):
            node.handler.invoke("create")  # No positive allocation/source/deadline supplied.
        assert provision_f.fixtures.calls(inputs[-1]) == []
        with pytest.raises(provision.ProvisionError):
            create(genesis)  # Cannot recapture original claim into any fresh journal.
        history = node.handler.authority.journal.bundle()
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
                restored.native.target,
                factory["permission_remote"],
                identity.sha256,
                program=restored.native.gpu_spec.program,
            )
            assert restored.original_shim == identity
            assert bootstrap.retain(restored, key_file=factory["key_file"]) == receipt
            assert restored.authority.journal.bundle() == history
            assert command(process, "count")["calls"] == 1
    finally:
        node.handler.authority.close()


@pytest.mark.parametrize(
    "bad",
    [
        "callback",
        "wrong-origin",
        "different-lease",
        "different-bundle",
        "different-pin",
        "user-peer",
        "no-central",
        "untyped-cri",
        "user-original",
    ],
)
def test_genesis_rejects_substitute_ports_before_original_claim(genesis, bad):
    target, options, factory, origin, process, _, _ = genesis
    options, factory = dict(options), dict(factory)
    if bad == "callback":

        def origin():
            return True
    elif bad == "wrong-origin":
        target = replace(target, container_id="f" * 64)
    elif bad == "different-lease":
        options["creation_lease"] = lambda *_: None
    elif bad == "different-bundle":
        options["directory"] += "-other"
    elif bad == "different-pin":
        options["directory_pin"] = replace(options["directory_pin"], inode=1)
    elif bad == "user-peer":
        factory["peer_sha256"] = "f" * 64
    elif bad == "no-central":
        factory.pop("permission_remote")
    elif bad == "user-original":
        factory["original_shim"] = origin.identity
    else:
        factory["cri"] = factory["cri"].record()
    with pytest.raises(provision.ProvisionError):
        handoff.create_cri_node(target, origin=origin, handoff=options, factory=factory)
    assert not factory["journal_directory"].exists()
    assert not Path(options["directory"], "initial-custody.json").exists()
    assert command(process, "count")["calls"] == 1


def test_32_genesis_competitors_one_original_journal_no_extra_Connect_or_effect(genesis):
    def attempt(_):
        try:
            return create(genesis)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        values = list(pool.map(attempt, range(32)))
    winners = [value for value in values if value is not None]
    assert len(winners) == 1
    try:
        assert winners[0][2] is genesis[3].identity
        assert winners[0][0].handler.authority.journal.state()["sequence"] == 0
        assert command(genesis[4], "count")["calls"] == 1
        assert provision_f.fixtures.calls(genesis[-1][-1]) == []
    finally:
        winners[0][0].handler.authority.close()


def test_origin_loss_after_first_factory_keeps_uncertain_original_history(genesis):
    _, options, factory, origin, process, policy, _ = genesis
    boot = Path(factory["journal_directory"], "runtime-bootstrap.json")

    def hook(_):
        if boot.exists():
            origin.close()  # Manager withdraws the active original handoff after claim.

    policy.hook = hook
    with pytest.raises(provision.ProvisionError):
        create(genesis)
    assert boot.exists()
    assert Path(factory["journal_directory"], "boundary.sqlite3").exists()
    assert Path(options["directory"], "initial-custody.json").exists()
    # Exact partial original bytes stay; no receipt/Unknown adoption or SQL cleanup.
    with pytest.raises(provision.ProvisionError):
        create(genesis, journal_directory=factory["journal_directory"].with_name("substitute"))
    assert not factory["journal_directory"].with_name("substitute").exists()


@pytest.mark.parametrize("bad", ["null", "extra", "pid", "boot", "namespace", "no-cri", "hash"])
def test_retained_identity_closed_schema_not_a_new_PID_capture(bad):
    identity = peer.ShimIdentity(
        1,
        0,
        1,
        "11111111-1111-4111-8111-111111111111",
        0,
        0,
        "a" * 64,
        "/",
        ((0, 1),) * 3,
    )  # Explicit record fixture only; NO /proc inspection or grant.
    body = {
        "original_shim": json.loads(json.dumps(asdict(identity))),
        "cri": {},
        "target": {"boot_id": identity.boot_id},
    }
    assert bootstrap.shim_identity(body) == identity
    if bad == "null":
        body["original_shim"] = None
    elif bad == "extra":
        body["original_shim"]["authority"] = True
    elif bad == "pid":
        body["original_shim"]["pid"] = True
    elif bad == "boot":
        body["target"]["boot_id"] = "22222222-2222-4222-8222-222222222222"
    elif bad == "namespace":
        body["original_shim"]["namespaces"][0][0] = True
    elif bad == "no-cri":
        body.pop("cri")
    else:
        body["original_shim"]["executable_sha256"] = "bad"
    with pytest.raises(ValueError):
        bootstrap.shim_identity(body)
    assert bootstrap.shim_identity({}) is None  # Legacy descriptor bytes/ports preserved.
