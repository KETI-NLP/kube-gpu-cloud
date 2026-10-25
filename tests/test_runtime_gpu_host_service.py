"""Actual local Go/store/socket service; host/S1/central/GPU positives TEST only."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_gpu_host_assembly as f
from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService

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


@contextmanager
def setup(planned, *, defer=False, metadata=False, hook=lambda _v: None):
    controls = {"live": True, "member_service": True, "service_defer": defer}
    seen = {}

    def assembly(values, member):
        remote = values["factory"]["permission_remote"]
        central = f.Central(remote, member, hook)
        new_remote = f.RuntimePermissionRemote(
            f.AuthorityRemote(
                remote.transport.kind,
                remote.transport.server,
                remote.transport.token,
                opener=central,
            ),
            clock=remote.clock,
        )
        values["factory"] = dict(values["factory"], permission_remote=new_remote)
        if metadata:
            values["factory"].pop("current_reader")
        seen["upstream"] = values["upstream"]
        seen["central"] = central

    controls["assembly_inputs"] = assembly
    with f.f.fixture.enrollment_setup(planned, gpu_host=controls) as result:
        obj = controls["original_service"]
        assert type(obj) is OriginalGPUHostService
        yield obj, result, controls, seen


def begin(obj, planned, records):
    with obj.lease.rpc():
        return f.f.fixture.begin(planned, records)


def test_same_service_four_original_listeners_real_enrollment_and_record(planned):
    with setup(planned) as (obj, (plan, _, records, *_), _, seen):
        assert obj.installed and obj.attempted and not seen["central"].calls
        assert obj.lease.gpu_host_member_service is obj
        assert set(obj.ports) == {"native", "launch", "source", "enroll"}
        assert obj.assembly is plan.builder.builder
        assert obj.assembly.ports == tuple(obj.ports[n] for n in ("native", "launch", "source"))
        assert obj.client_record()["socket_path"] == obj.ports["native"][1]
        obj.start()
        assert obj.owner.accept_ready.is_set()
        assert begin(obj, planned, records) == {"rejected": False}
        assert len(seen["central"].calls) == 1 and plan.member.begun
        assert plan.member is obj.assembly.member and plan.source is obj.assembly.source
        assert not obj.lease.owner.gpu_claims
        assert not Path(plan.member.factory["journal_directory"]).exists()
        obj.stop_worker()


def test_observation_control_cannot_adopt_a_Node_before_original_Create(planned):
    with setup(planned) as (obj, (_, _, records, *_), _, _):
        obj.start()
        before = {name: Path(port[1]).stat().st_ino for name, port in obj.ports.items()}
        assert begin(obj, planned, records) == {"rejected": False}
        assert obj.plan.member.control is None
        with pytest.raises(ValueError):
            obj.observation_control(None, authorize=lambda *_: None)
        assert obj.plan.member.control is None
        assert before == {name: Path(port[1]).stat().st_ino for name, port in obj.ports.items()}
        assert set(obj.ports) == {"native", "launch", "source", "enroll"}


def test_same_worker_restart_retains_all_originals_and_immutable_records(planned):
    with setup(planned) as (obj, (_, _, records, *_), _, seen):
        obj.start()
        original = (obj.plan, obj.owner, obj.assembly, dict(obj.ports))
        record = records / "enrollment/k8s.io" / (obj.plan.pod_uid + ".json")
        pin = record.read_bytes(), record.stat().st_ino
        obj.stop_worker()
        obj.start()
        assert original == (obj.plan, obj.owner, obj.assembly, obj.ports)
        assert (record.read_bytes(), record.stat().st_ino) == pin
        assert begin(obj, planned, records) == {"rejected": False}
        obj.stop_worker()
        obj.start()
        # The original Go TEST driver has a held, already begun source and
        # does not issue a second Begin. Replay the same stored enrollment.
        with obj.lease.rpc():
            assert obj.plan.install(json.loads(obj.plan.receipt))["state"] == "enrolled"
        assert len(seen["central"].calls) == 1
        obj.stop_worker()


@pytest.mark.parametrize(
    "field", ["clear-service", "replace-service", "input-bool", "ports", "host"]
)
def test_drift_rejected_before_publication_or_recomposition(planned, field):
    with setup(planned) as (obj, (_, _, records, *_), controls, seen):
        if field == "clear-service":
            obj.lease.gpu_host_member_service = None
        elif field == "replace-service":
            obj.lease.gpu_host_member_service = object()
        elif field == "input-bool":
            obj.inputs["handoff"]["gpu_managed"] = 1
        elif field == "ports":
            obj.ports = dict(obj.ports, native=obj.ports["source"])
        else:
            controls["live"] = False
        with pytest.raises(ValueError):
            obj.start()
        assert not list((records / "enrollment/k8s.io").iterdir())
        assert not seen["central"].calls and obj.plan.member is None


def test_concurrent_install_cannot_recreate_listeners_or_another_plan(planned):
    with setup(planned) as (obj, _, _, _):
        pins = {k: (Path(p[1]).stat().st_ino, p[0]) for k, p in obj.ports.items()}

        def denied(_):
            with pytest.raises(ValueError):
                obj.install()

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(denied, range(16)))
        assert pins == {k: (Path(p[1]).stat().st_ino, p[0]) for k, p in obj.ports.items()}


def test_closed_metadata_preserves_original_files_and_borrowed_host(planned):
    with setup(planned) as (obj, _, _, _):
        obj.start()
        paths = [Path(p[1]) for p in obj.ports.values()]
        pins = [p.stat().st_ino for p in paths]
        obj.close()
        assert obj.closed and [p.stat().st_ino for p in paths] == pins
        assert not obj.runtime.closed
        obj.lease.current()  # Same closed metadata reference does not deny owned cleanup.
        with pytest.raises(ValueError):
            obj.start()


@pytest.mark.parametrize("name", ["native", "launch", "source", "enroll"])
def test_partial_listener_collision_consumed_original_attempt_no_rebind(planned, name):
    with setup(planned, defer=True) as (obj, (_, _, records, *_), _, seen):
        path = Path(obj.layout.directory) / name
        with path.open("xb") as stream:
            stream.write(b"TEST original collision, never a live source")
        original = path.read_bytes(), path.stat().st_ino
        with pytest.raises(OSError):
            obj.install()
        assert obj.attempted and not obj.installed and obj.plan is obj.owner is None
        assert (
            list(obj.ports)
            == ["native", "launch", "source", "enroll"][
                : ["native", "launch", "source", "enroll"].index(name)
            ]
        )
        with pytest.raises(ValueError):
            obj.install()
        assert (path.read_bytes(), path.stat().st_ino) == original
        assert not seen["central"].calls and not list((records / "enrollment/k8s.io").iterdir())


def test_host_loss_after_partial_listen_retains_original_FDs_without_source(planned, monkeypatch):
    with setup(planned, defer=True) as (obj, _, controls, seen):
        original = OriginalGPUHostService._listen

        def lost(self, name):
            original(self, name)
            if self is obj and name == "launch":
                controls["live"] = False

        monkeypatch.setattr(OriginalGPUHostService, "_listen", lost)
        with pytest.raises(ValueError):
            obj.install()
        assert list(obj.ports) == ["native", "launch"] and obj.plan is None
        retained = {n: (p[0].fileno(), Path(p[1]).stat().st_ino) for n, p in obj.ports.items()}
        controls["live"] = True
        with pytest.raises(ValueError):
            obj.install()
        assert retained == {
            n: (p[0].fileno(), Path(p[1]).stat().st_ino) for n, p in obj.ports.items()
        }
        assert not seen["central"].calls


def test_same_lease_rejects_second_service_before_new_listener_IO(planned):
    with setup(planned, defer=True) as (obj, _, _, _):
        with pytest.raises(ValueError):
            obj.runtime.member_service(
                obj.binding,
                obj.allocation_plan,
                obj.start_before,
                creation_lease=obj.lease,
                policy=obj.policy,
                native_inputs=obj.native_inputs,
                member_inputs=obj.inputs,
                layout=obj.layout,
            )
        assert not obj.ports and not list(Path(obj.layout.directory).iterdir())
        assert obj.lease.gpu_host_member_service is obj


def test_concurrent_first_install_one_original_plan_and_four_listeners(planned):
    with setup(planned, defer=True) as (obj, _, _, seen):

        def install(_):
            try:
                obj.install()
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            assert sum(pool.map(install, range(16))) == 1
        assert obj.installed and len(obj.ports) == 4 and obj.plan.member is None
        assert not seen["central"].calls


def test_start_waits_for_actual_original_owner_validation(planned, monkeypatch):
    with setup(planned) as (obj, _, _, seen):
        entered, release = threading.Event(), threading.Event()
        original = type(obj.owner)._accept_current

        def paused(self):
            if self is obj.owner and not entered.is_set():
                entered.set()
                assert release.wait(10)
            return original(self)

        monkeypatch.setattr(type(obj.owner), "_accept_current", paused)
        with ThreadPoolExecutor(max_workers=1) as pool:
            startup = pool.submit(obj.start)
            try:
                assert entered.wait(5) and not obj.owner.accept_ready.is_set()
                assert not startup.done()
            finally:
                release.set()
                startup.result(timeout=15)
        assert obj.owner.accept_ready.is_set() and not seen["central"].calls
        obj.stop_worker()


@pytest.mark.parametrize("route", ["runtime", "direct-builder"])
def test_bound_service_cannot_be_bypassed_by_second_plan_builder(planned, route):
    from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

    with setup(planned, defer=True) as (obj, _, _, _):
        with pytest.raises(ValueError):
            if route == "runtime":
                obj.runtime.member_plan(
                    obj.binding,
                    obj.allocation_plan,
                    obj.start_before,
                    creation_lease=obj.lease,
                    policy=obj.policy,
                    native_inputs=obj.native_inputs,
                    build_member=lambda *_args, **_kwargs: None,
                )
            else:
                OriginalGPUHostMemberBuilder(
                    obj.runtime,
                    obj.lease,
                    obj.policy,
                    lambda *_args, **_kwargs: None,
                    native_inputs=obj.native_inputs,
                )
        assert not obj.ports and obj.lease.gpu_host_member_builder is None
        obj.install()
        assert obj.installed  # The denied foreign composition consumed no original effect.
