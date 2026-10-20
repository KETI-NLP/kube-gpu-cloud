"""Signed GPU restore + real retained listener; root/peer/OS/kernel are TEST ports.

No rootful peer authentication, native launch, GPU/fence/return/settlement or
whole-original-owner recovery is claimed. Legacy tests cover actual local IPC.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import copy
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_gpu_current as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_recovery as recovery
from gpu_platform_agent import runtime_gpu_current as current
from gpu_platform_agent import runtime_gpu_node as gpu_node
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.runtime_sandbox_process import (
    OriginalNativeCurrentReader,
    SandboxProcessError,
)
from gpu_platform_evidence import digest
from test_runtime_cri_recovery import retained_listener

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
setup = f.setup


@pytest.fixture
def retained(setup, monkeypatch):
    s = setup
    node, receipt = f.create(s)
    f.install(s, node)
    h = node.handler
    directory = str(h.authority.journal.directory)
    history = h.authority.journal.bundle()
    raw = Path(directory, "runtime-bootstrap.json").read_bytes()
    h.authority.close()
    authorizers = []

    class HeldShimTEST:
        def __init__(self):
            self.original = s["deadline"]["shim"]
            self.closed = False

        def inspect(self):
            assert not self.closed
            return s["flags"]["shim"]

    class AuthorizerTEST:
        def __init__(self, original, _binary, _prefix, *, permissions, original_handle):
            assert original_handle.inspect() == original
            assert type(permissions) is CentralRuntimePermissions
            self.permissions, self.closed = permissions, False
            authorizers.append(self)

        def __call__(self, *_):
            pytest.fail("TEST rootful peer must never authenticate an incoming request")

        def close(self):
            self.closed = True

    monkeypatch.setattr(recovery, "ProcessHandle", HeldShimTEST)
    monkeypatch.setattr(recovery, "CRIShimAuthorizer", AuthorizerTEST)
    return dict(
        s=s,
        directory=directory,
        receipt=receipt,
        history=history,
        raw=raw,
        handle=HeldShimTEST(),
        authorizers=authorizers,
    )


def reader(r):
    s = r["s"]
    return current.InstalledGPUCurrent(
        s["installation"], s["runtime"], s["lease"], original_shim=s["deadline"]["shim"]
    )


@contextmanager
def restored(r, installation, *, current_reader=None, **changes):
    owned = reader(r) if current_reader is None else current_reader
    listener, path, parent_pin, socket_pin = installation
    factory = r["s"]["factory"]
    try:
        with recovery.restore(
            r["directory"],
            r["receipt"],
            **(
                dict(
                    original_handle=r["handle"],
                    permission_remote=factory["permission_remote"],
                    caller_executable_sha256=r["handle"].original.executable_sha256,
                    argv_prefix=("/TEST/rootful-native",),
                    listener=listener,
                    path=path,
                    parent_pin=parent_pin,
                    socket_pin=socket_pin,
                    current_reader=owned,
                    head_reader=factory["head_reader"],
                    clock=factory["clock"],
                )
                | changes
            ),
        ) as owner:
            yield owner
    finally:
        if type(owned) is current.InstalledGPUCurrent:
            owned.close()


def unchanged(r):
    assert Path(r["directory"], "runtime-bootstrap.json").read_bytes() == r["raw"]
    body, *_ = bootstrap.load(r["directory"], r["receipt"])
    assert "gpu_native_installation" in body
    assert not r["handle"].closed
    assert all(a.closed for a in r["authorizers"])
    assert r["s"]["deadline"]["state"]["captures"] == 1


def test_gpu_node_restore_forwards_only_explicit_original_permission_remote(retained):
    r, factory = retained, retained["s"]["factory"]
    with_reader = reader(r)
    try:
        with gpu_node.restore(
            r["directory"],
            r["receipt"],
            current_reader=with_reader,
            head_reader=factory["head_reader"],
            permission_remote=factory["permission_remote"],
            clock=factory["clock"],
        ) as node:
            p = node.handler.authority.current_reader
            assert type(p) is CentralRuntimePermissions
            native_reader = p.original_reader
            assert type(native_reader) is OriginalNativeCurrentReader
            assert native_reader is node.handler.authority.gpu_native_reader
            assert native_reader.authority is node.handler.authority
            assert native_reader.native is node.handler.native
            assert native_reader.original_reader is with_reader
            native_reader._check()
            assert p.remote is factory["permission_remote"]
            fact = p(p.target, "state")
            assert fact.permission_current and fact.ownership_current
            assert not fact.allocation_current
            assert node.handler.authority.journal.bundle() == r["history"]
    finally:
        with_reader.close()
    unchanged(r)


def test_two_GPU_service_restores_reuse_one_mask_and_original_history_no_recapture(
    retained, monkeypatch
):
    r = retained
    count = []
    original_init = CentralRuntimePermissions.__init__

    def constructed(self, *args, **kwargs):
        count.append(self)
        original_init(self, *args, **kwargs)

    monkeypatch.setattr(CentralRuntimePermissions, "__init__", constructed)
    before = len(os.listdir("/proc/self/fd"))
    with retained_listener() as i:
        for _ in range(2):
            with restored(r, i) as owner:
                h = owner.node.handler
                assert owner.authorizer.permissions is h.authority.current_reader is count[-1]
                native_reader = count[-1].original_reader
                assert type(native_reader) is OriginalNativeCurrentReader
                assert native_reader is h.authority.gpu_native_reader
                assert type(native_reader.original_reader) is current.InstalledGPUCurrent
                assert owner._resolve(h.native.target.container_id) is h
                assert h.authority.journal.bundle() == r["history"]
                owner.stop.set()
                owner.run(owner.stop)
                assert owner.completed == owner.rejected == 0
            assert owner.closed and h.authority.closed and owner.channel.fileno() == -1
            assert i[0].fileno() >= 0
    assert len(count) == 2  # Bootstrap alone, never a second wrapping mask.
    assert len(os.listdir("/proc/self/fd")) == before
    unchanged(r)


@pytest.mark.parametrize(
    "mutation",
    ["reader", "remote", "peer", "target", "program", "ref", "binding", "authority", "shim"],
)
def test_activation_IO_cannot_pin_replacement_permission_policy(retained, mutation):
    r = retained
    owned = reader(r)
    mutations = []

    def lost(_query):
        p = owned.authority.current_reader
        if mutation == "reader":
            p.original_reader = lambda *_: True
        elif mutation == "remote":
            p.remote = None
        elif mutation == "peer":
            p.peer_sha256 = "f" * 64
        elif mutation == "target":
            p.target = replace(p.target, container_id="f" * 64)
        elif mutation == "program":
            p.program = None
        elif mutation == "ref":
            p.ref["custody_sha256"] = "f" * 64
        elif mutation == "binding":
            p.gpu_binding["origin"] = "http://localhost"
            p.gpu_binding_pin = digest(p.gpu_binding)
        elif mutation == "authority":
            p.authority.current_reader = lambda *_: True
        else:
            r["s"]["flags"]["shim"] = replace(r["handle"].original, start_ticks=777)
        mutations.append(mutation)

    r["s"]["factory"]["permission_remote"].transport.http.hook = lost
    with retained_listener() as i:
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(recovery.CRIRecoveryError), restored(r, i, current_reader=owned):
            pytest.fail("replacement policy activated")
        assert len(os.listdir("/proc/self/fd")) == before
        assert mutations == [mutation]
        assert not r["authorizers"] and i[0].fileno() >= 0
    unchanged(r)


@pytest.mark.parametrize("mutation", ["origin", "kind"])
def test_restore_bind_IO_must_still_match_original_signed_origin(retained, monkeypatch, mutation):
    r = retained
    original_bind = current.InstalledGPUCurrent.bind

    def bind_then_change(self, *args):
        original_bind(self, *args)
        transport = r["s"]["factory"]["permission_remote"].transport
        setattr(
            transport,
            "server" if mutation == "origin" else "kind",
            "http://localhost" if mutation == "origin" else "release",
        )

    monkeypatch.setattr(current.InstalledGPUCurrent, "bind", bind_then_change)
    with retained_listener() as i:
        with pytest.raises(recovery.CRIRecoveryError), restored(r, i):
            pytest.fail("new self-consistent origin replaced original signed history")
        assert not r["authorizers"] and i[0].fileno() >= 0
    unchanged(r)


@pytest.mark.parametrize("bad", ["missing-remote", "recovery-only", "callback", "OS-override"])
def test_marked_GPU_service_cannot_fallback_or_claim_whole_owner_recovery(retained, bad):
    r, changes = retained, {}
    if bad == "missing-remote":
        changes["permission_remote"] = None
    elif bad == "recovery-only":
        changes["recovery_only"] = True
    elif bad == "callback":
        changes["current_reader"] = lambda *_: True
    else:
        changes["os_reader"] = r["s"]["deadline"]["reader"]
    with retained_listener() as i:
        with pytest.raises(recovery.CRIRecoveryError), restored(r, i, **changes):
            pytest.fail("marked GPU degraded to a positive callback")
        assert not r["authorizers"] and i[0].fileno() >= 0
    unchanged(r)


def test_GPU_service_Unknown_create_is_not_reexecuted_after_metadata_restart(retained):
    r = retained
    with retained_listener() as i:
        with restored(r, i) as owner:
            h = owner.node.handler
            with h.authority.lease(h.native.target, "create") as lease:
                lease.intent()  # Explicit signed uncertainty TEST, no native effect.
            history = h.authority.journal.bundle()
        with restored(r, i) as owner:
            h = owner.node.handler
            with pytest.raises(RuntimeHandlerError):
                h.invoke("create")
            assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None
            assert h.authority.journal.bundle() == history
            assert not h.authority.journal.state().get("gpu_allocation_open")
    unchanged(r)


def test_16_GPU_service_competitors_one_original_listener_owner(retained):
    r = retained
    with retained_listener() as i:
        before = len(os.listdir("/proc/self/fd"))

        def attempt(_):
            context = restored(r, i)
            try:
                return context, context.__enter__()
            except recovery.CRIRecoveryError:
                return None

        with ThreadPoolExecutor(8) as pool:
            values = list(pool.map(attempt, range(16)))
        winners = [v for v in values if v is not None]
        assert len(winners) == 1
        context, owner = winners[0]
        assert owner.node.handler.authority.journal.bundle() == r["history"]
        context.__exit__(None, None, None)
        assert len(os.listdir("/proc/self/fd")) == before and i[0].fileno() >= 0
    unchanged(r)


@pytest.mark.parametrize("mutation", ["peer", "target", "binding"])
def test_active_GPU_owner_rejects_permission_policy_mutation_without_new_history(
    retained, mutation
):
    r = retained
    with retained_listener() as i:
        with restored(r, i) as owner:
            h, p = owner.node.handler, owner.authorizer.permissions
            if mutation == "peer":
                p.peer_sha256 = "f" * 64
            elif mutation == "target":
                with pytest.raises(ValueError):
                    replace(p.target, container_id="other-TEST")
                p.target = replace(p.target, container_id="f" * 64)
            else:
                p.gpu_binding["origin"] = "http://localhost"
                p.gpu_binding_pin = digest(p.gpu_binding)
            with pytest.raises(recovery.CRIRecoveryError):
                owner._resolve(h.native.target.container_id)
            assert h.authority.journal.bundle() == r["history"]
    unchanged(r)


def test_same_signed_origin_credential_rotation_is_not_a_new_authority(retained):
    r = retained
    remote = r["s"]["factory"]["permission_remote"]
    transport = copy(remote.transport)
    transport.token = "rotated-TEST-credential-not-a-secret"
    rotated = RuntimePermissionRemote(transport, clock=remote.clock)
    with retained_listener() as i:
        with restored(r, i, permission_remote=rotated) as owner:
            h, p = owner.node.handler, owner.authorizer.permissions
            assert p.remote is rotated
            assert p.gpu_binding["origin"] == remote.transport.server
            fact = p(p.target, "state")
            assert (
                fact.permission_current and fact.ownership_current and not fact.allocation_current
            )
            assert h.authority.journal.bundle() == r["history"]
    unchanged(r)


def test_current_central_denial_prevents_service_activation_without_claim_release(retained):
    r = retained

    def denied(_):
        raise OSError("TEST current central unavailable")

    r["s"]["factory"]["permission_remote"].transport.http.hook = denied
    with retained_listener() as i:
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(recovery.CRIRecoveryError), restored(r, i):
            pytest.fail("central denial was bypassed")
        assert len(os.listdir("/proc/self/fd")) == before
        assert not r["authorizers"] and i[0].fileno() >= 0
    unchanged(r)


NATIVE_CHAIN_FAULTS = (
    "bare-reader",
    "inner-reader",
    "native-authority",
    "native-object",
    "native-slot",
    "native-closed",
)


def break_native_chain(p, owned, mutation):
    native_reader = p.original_reader
    assert type(native_reader) is OriginalNativeCurrentReader
    assert native_reader is p.authority.gpu_native_reader
    if mutation == "bare-reader":
        p.original_reader = owned
    elif mutation == "inner-reader":
        native_reader.original_reader = lambda *_: True
    elif mutation == "native-authority":
        native_reader.authority = None
    elif mutation == "native-object":
        native_reader.native = copy(native_reader.native)
    elif mutation == "native-slot":
        p.authority.gpu_native_reader = None
    else:
        assert mutation == "native-closed"
        native_reader.closed = True


@pytest.mark.parametrize("stage", ["before-activation", "activation-IO"])
@pytest.mark.parametrize("mutation", NATIVE_CHAIN_FAULTS)
def test_original_native_guard_chain_cannot_be_omitted_or_replaced_during_GPU_recovery(
    retained, monkeypatch, stage, mutation
):
    r = retained
    owned = reader(r)
    observed = []
    queries = []

    def query(_):
        queries.append(stage)
        if stage == "activation-IO":
            break_native_chain(owned.authority.current_reader, owned, mutation)
            observed.append(mutation)

    r["s"]["factory"]["permission_remote"].transport.http.hook = query
    if stage == "before-activation":
        original_restore = gpu_node.restore

        @contextmanager
        def altered(*args, **kwargs):
            with original_restore(*args, **kwargs) as node:
                break_native_chain(node.handler.authority.current_reader, owned, mutation)
                observed.append(mutation)
                yield node

        monkeypatch.setattr(gpu_node, "restore", altered)
    with retained_listener() as installation:
        before = len(os.listdir("/proc/self/fd"))
        with (
            pytest.raises(recovery.CRIRecoveryError),
            restored(r, installation, current_reader=owned),
        ):
            pytest.fail("missing/replacement native guard activated")
        assert observed == [mutation]
        assert queries == ([] if stage == "before-activation" else [stage])
        assert not r["authorizers"] and installation[0].fileno() >= 0
        assert len(os.listdir("/proc/self/fd")) == before
    unchanged(r)


@pytest.mark.parametrize("mutation", NATIVE_CHAIN_FAULTS)
def test_active_GPU_recovery_keeps_nested_original_native_guard_current(retained, mutation):
    r = retained
    with retained_listener() as installation:
        with restored(r, installation) as owner:
            handler = owner.node.handler
            p = owner.authorizer.permissions
            owned = p.original_reader.original_reader
            history = handler.authority.journal.bundle()
            break_native_chain(p, owned, mutation)
            with pytest.raises(
                (
                    recovery.CRIRecoveryError,
                    current.GPUCurrentError,
                    SandboxProcessError,
                )
            ):
                owner._resolve(handler.native.target.container_id)
            assert handler.authority.journal.bundle() == history
            assert installation[0].fileno() >= 0
    unchanged(r)
