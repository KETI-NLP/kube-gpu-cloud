"""Actual Go/pidfd/socket/store composition; central/Pod/host/GPU TEST only."""

import io
import json
import weakref
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_gpu_host_member as f
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_gpu_host_assembly import OriginalGPUHostMemberAssembly, _snapshot
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_member_preparation as contract
from gpu_platform_evidence.runtime_permissions import CEILING

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
incoming = f.incoming
genesis = f.genesis
planned = f.planned
oracle = f.oracle
original_go_manager = f.original_go_manager


class Central:
    def __init__(self, remote, member, hook):
        self.remote, self.member, self.hook, self.calls = remote, member, hook, []

    def open(self, request, timeout):
        if not request.full_url.endswith(contract.PATH):
            return self.remote.transport.http.open(request, timeout)
        query = json.loads(request.data)
        contract.request(query)
        self.calls.append(query)
        value = dict(
            profile=contract.PROFILE,
            request_sha256=digest(query),
            target_sha256=query["reference"]["target_sha256"],
            binding_sha256=query["reference"]["binding_sha256"],
            deployment_id="11111111-1111-4111-8111-111111111111",
            observed_at=self.remote.clock().isoformat(),
            member=self.member,
            permission_current=True,
            ownership_current=True,
            **dict.fromkeys(CEILING, False),
        )
        self.hook(value)
        return io.BytesIO(json.dumps(value).encode())


@contextmanager
def setup(planned, *, mutate=lambda _v: None, hook=lambda _v: None):
    controls, seen = {"live": True}, {}

    def prepare(values, member):
        remote = values["factory"]["permission_remote"]
        central = Central(remote, member, hook)
        new_remote = RuntimePermissionRemote(
            AuthorityRemote(
                remote.transport.kind,
                remote.transport.server,
                remote.transport.token,
                opener=central,
            ),
            clock=remote.clock,
        )
        values["factory"] = dict(values["factory"], permission_remote=new_remote)
        seen.update(values=values, central=central)
        mutate(values)

    controls["assembly_inputs"] = prepare
    with f.fixture.enrollment_setup(planned, gpu_host=controls) as result:
        seen["assembly"] = result[0].builder.builder
        assert type(seen["assembly"]) is OriginalGPUHostMemberAssembly
        yield result, controls, seen


def test_concrete_builder_original_store_and_central_read_without_callback_or_GPU(planned):
    with setup(planned) as ((plan, owner, records, _, calls, _, _), _, seen):
        assembly = seen["assembly"]
        assert not assembly.attempted and not seen["central"].calls
        assert f.enroll(planned, owner, records) == {"rejected": False}
        assert not calls  # The old TEST build callback was not invoked.
        assert len(seen["central"].calls) == 1
        assert assembly.member is plan.member and assembly.source is plan.source
        assert plan.member.membership is assembly.graph
        assert assembly.graph.prepared is assembly.prepared
        assert plan.member.endpoint_reader is assembly.endpoint
        assert plan.member.creator is plan.creation_lease.owner.creator
        assert plan.source.daemon_handle is plan.creation_lease.owner.daemon_handle
        assert plan.member.begun and plan.member.control is None
        assert not plan.creation_lease.owner.gpu_claims
        assert repr(assembly) == "OriginalGPUHostMemberAssembly()"
        assert not Path(plan.member.factory["journal_directory"]).exists()
        with plan.creation_lease.rpc():
            assert f.fixture.supply_f.command(planned[0], "supply-finish") == {"rejected": False}
        with pytest.raises(ValueError):
            plan.builder(plan.target, {})
        assert len(seen["central"].calls) == 1


@pytest.mark.parametrize("drift", ["bool", "equal-pin", "equal-clock", "equal-opener"])
def test_equal_but_substituted_installation_input_denied_before_central_IO(planned, drift):
    class EqualPort:
        def __init__(self, original):
            self.original = original

        def __eq__(self, _other):
            return True  # TEST adversarial equality, never current authority.

        def __call__(self, *args, **kwargs):
            return self.original(*args, **kwargs)

        def open(self, *args, **kwargs):
            return self.original.open(*args, **kwargs)

    with setup(planned) as ((plan, _, _, _, _, _, _), _, seen):
        assembly = seen["assembly"]
        if drift == "bool":
            assembly.handoff["gpu_managed"] = 1
        elif drift == "equal-pin":
            assembly.bundle_root_pin = replace(assembly.bundle_root_pin)
        elif drift == "equal-clock":
            assembly.remote.clock = EqualPort(assembly.remote.clock)
        else:
            assembly.remote.transport.http = EqualPort(assembly.remote.transport.http)
        with pytest.raises(ValueError):
            assembly.current()
        assert not assembly.attempted and not plan.attempted
        assert not seen["central"].calls and assembly.member is assembly.source is None
        assert not plan.creation_lease.owner.gpu_claims


@pytest.mark.parametrize("left,right", [(False, 0), (True, 1), (1, 1.0), ({"a": []}, [("a", [])])])
def test_installation_snapshot_preserves_nested_types(left, right):
    assert _snapshot({"nested": [left]}) != _snapshot({"nested": [right]})


def test_opaque_snapshot_does_not_execute_external_equality():
    class Port:
        def __eq__(self, _other):
            raise AssertionError("TEST equality must not be consulted")

    first, second = Port(), Port()
    assert _snapshot({"port": first}) == _snapshot({"port": first})
    assert _snapshot({"port": first}) != _snapshot({"port": second})


def test_opaque_snapshot_retains_original_object_against_identity_recycling():
    class Port:
        pass

    original = Port()
    reference = weakref.ref(original)
    pin = _snapshot({"port": original})
    del original
    assert reference() is not None
    del pin
    assert reference() is None


@pytest.mark.parametrize("key", [1, None])
def test_snapshot_rejects_non_string_installation_keys(key):
    with pytest.raises(ValueError):
        _snapshot({key: "TEST invalid installation input"})


@pytest.mark.parametrize("bad", ["nonce", "ceiling", "permission", "template", "lost"])
def test_failed_original_central_read_consumed_no_member_no_recomposition(planned, bad):
    def hook(value):
        if bad == "nonce":
            value["request_sha256"] = "f" * 64
        elif bad == "ceiling":
            value[next(iter(CEILING))] = True
        elif bad == "permission":
            value["permission_current"] = False
        elif bad == "template":
            value["member"]["template_sha256"] = "f" * 64
        else:
            raise ValueError("TEST reply lost; no authority")

    with setup(planned, hook=hook) as ((plan, owner, records, _, calls, _, _), _, seen):
        assert f.enroll(planned, owner, records, rejected=True) == {"rejected": True}
        assembly = seen["assembly"]
        assert plan.attempted and plan.builder.attempted and assembly.attempted
        assert assembly.member is assembly.source is None and not calls
        assert not (records / "k8s.io" / (planned[0][0].container_id + ".json")).exists()
        assert not plan.creation_lease.owner.gpu_claims
        with pytest.raises(ValueError):
            plan.builder(plan.target, {})
        assert len(seen["central"].calls) == 1


@pytest.mark.parametrize(
    "bad", ["origin", "nested-handoff", "host", "port", "parent", "lease", "bool", "equal-pin"]
)
def test_drift_during_central_IO_denied_before_member_construction(planned, bad):
    holder = {}

    def hook(_value):
        assembly = holder["assembly"]
        if bad == "origin":
            assembly.remote.transport.server = "http://localhost"
        elif bad == "nested-handoff":
            assembly.handoff["mounts"].append({"TEST": "substituted during I/O"})
        elif bad == "host":
            holder["controls"]["live"] = False
        elif bad == "port":
            assembly.ports[0][0].setblocking(True)
        elif bad == "lease":
            assembly.lease._lost = True
        elif bad == "bool":
            assembly.handoff["gpu_managed"] = 1
        elif bad == "equal-pin":
            assembly.bundle_root_pin = replace(assembly.bundle_root_pin)
        else:
            path = Path(assembly.launch_root)
            path.rename(path.with_name("original-launch-retained"))
            path.mkdir(mode=0o700)

    with setup(planned, hook=hook) as ((plan, owner, records, _, _, _, _), controls, seen):
        holder.update(assembly=seen["assembly"], controls=controls)
        assert f.enroll(planned, owner, records, rejected=True) == {"rejected": True}
        assert seen["assembly"].attempted and seen["assembly"].member is None
        assert seen["assembly"].prepared is None
        assert not plan.creation_lease.owner.gpu_claims
        controls["live"] = True
        assert len(seen["central"].calls) == 1


@pytest.mark.parametrize("bad", ["bool", "foreign-allocation"])
def test_wrong_intent_rejected_before_central_IO(planned, monkeypatch, bad):
    original = OriginalGPUHostMemberAssembly.__call__

    def wrong(self, target, intent, **host_inputs):
        intent["rank" if bad == "bool" else "allocation_id"] = (
            False if bad == "bool" else "33333333-3333-4333-8333-333333333333"
        )
        return original(self, target, intent, **host_inputs)

    with setup(planned) as ((plan, owner, records, _, _, _, _), _, seen):
        monkeypatch.setattr(OriginalGPUHostMemberAssembly, "__call__", wrong)
        assert f.enroll(planned, owner, records, rejected=True) == {"rejected": True}
        assert plan.builder.attempted and not seen["assembly"].attempted
        assert not seen["central"].calls and seen["assembly"].member is None
        assert not list((records / "k8s.io").iterdir())


def test_intent_detached_before_central_IO_preserves_original_member(planned, monkeypatch):
    original, holder = OriginalGPUHostMemberAssembly.__call__, {}

    def observe(self, target, intent, **host_inputs):
        holder["intent"] = intent
        holder["original_generation"] = intent["generation"]
        return original(self, target, intent, **host_inputs)

    def hook(_value):
        holder["intent"]["generation"] += 1

    with setup(planned, hook=hook) as ((plan, owner, records, _, _, _, _), _, seen):
        monkeypatch.setattr(OriginalGPUHostMemberAssembly, "__call__", observe)
        assert f.enroll(planned, owner, records) == {"rejected": False}
        assembly = seen["assembly"]
        assert assembly.member is not None and assembly.source is not None
        assert assembly.member.handoff["allocation"]["generation"] == holder["original_generation"]
        assert len(list((records / "k8s.io").iterdir())) == 1
        assert assembly.member is plan.member and assembly.member.control is None
        assert not plan.creation_lease.owner.gpu_claims and len(seen["central"].calls) == 1


def test_metadata_concurrent_same_receipt_reuses_original_assembly_once(planned):
    with setup(planned) as ((plan, _, _, _, _, _, _), _, seen):
        from runtime_member_fixture import member_fixture

        receipt = member_fixture(planned[0][0])[1]
        with plan.creation_lease.rpc(), ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: plan.install(receipt), range(16)))
        assert all(value == results[0] for value in results)
        assert len(seen["central"].calls) == 1 and seen["assembly"].attempted
        assert plan.member is seen["assembly"].member
        assert not plan.creation_lease.owner.gpu_claims


def test_original_enrollment_owner_restart_reuses_member_records_and_central_read(planned):
    from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonEnrollmentOwner

    with setup(planned) as ((plan, owner, records, _, _, _, _), _, seen):
        assert f.enroll(planned, owner, records) == {"rejected": False}
        path = records / "k8s.io" / planned[0][0].container_id
        path = path.with_suffix(".json")
        original = path.read_bytes(), path.stat().st_ino
        listener = owner.channel.dup()  # Same held original, never pathname rebind/adoption.
        owner.close()
        with listener:
            restarted = OriginalDaemonEnrollmentOwner(
                plan, listener, owner.path, owner.parent_pin, owner.socket_pin
            )
            try:
                with plan.creation_lease.rpc():
                    reply = plan.install(json.loads(plan.receipt))
                assert reply["state"] == "enrolled"
                assert (path.read_bytes(), path.stat().st_ino) == original
                assert seen["assembly"].member is plan.member and len(seen["central"].calls) == 1
            finally:
                restarted.close()


def test_partial_member_retained_after_source_constructor_failure_no_retry(planned, monkeypatch):
    from gpu_platform_agent import runtime_gpu_host_assembly as module

    def fail(*_args, **_kwargs):
        raise ValueError("TEST original source constructor failed")

    with setup(planned) as ((plan, owner, records, _, _, _, _), _, seen):
        monkeypatch.setattr(module, "OriginalDaemonOwner", fail)
        assert f.enroll(planned, owner, records, rejected=True) == {"rejected": True}
        assembly = seen["assembly"]
        assert assembly.member is not None and assembly.source is None
        assert plan.member is plan.source is None and assembly.attempted
        assert not list((records / "k8s.io").iterdir())
        assert not plan.creation_lease.owner.gpu_claims
        with pytest.raises(ValueError):
            plan.builder(plan.target, {})
        assert len(seen["central"].calls) == 1


def test_attempt_consumption_cannot_be_cleared_after_success(planned):
    with setup(planned) as ((plan, owner, records, _, _, _, _), _, seen):
        assert f.enroll(planned, owner, records) == {"rejected": False}
        assembly = seen["assembly"]
        assembly.attempted = False
        with pytest.raises(ValueError):
            assembly.current()
        assert assembly.member is plan.member and assembly.source is plan.source
        assert len(seen["central"].calls) == 1 and assembly.attempted_pin


@pytest.mark.parametrize(
    "bad", ["legacy-os", "bound-directory", "alias-port", "options", "namespaces"]
)
def test_invalid_installer_inputs_rejected_without_central_read(planned, bad):
    def mutate(values):
        if bad == "legacy-os":
            values["factory"]["os_reader"] = object()
        elif bad == "bound-directory":
            values["handoff"]["directory"] = "/TEST/no-discovery"
        elif bad == "alias-port":
            values["source_port"] = values["native_port"]
        elif bad == "options":
            values["options"] = b""
        else:
            values["shim_namespaces"] = ((True, 1),) * 3

    with pytest.raises(ValueError), setup(planned, mutate=mutate):
        pytest.fail("invalid installer input accepted")
