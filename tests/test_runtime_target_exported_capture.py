"""V6 original actor/S1/pin integration. All kernel/authority positives are TEST."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_target_driver as f
import test_runtime_target_imported_capture as imported
from gpu_platform_agent import runtime_rm_export_private as factory
from gpu_platform_agent import runtime_rm_resource_graph as native
from gpu_platform_evidence import runtime_rm_export_private as exports
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence import runtime_target_trace_pins as pins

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
resource_kernel = imported.resource_kernel


def test_explicit_V6_owns_five_ports_without_expanding_legacy_actor_commands():
    from gpu_platform_agent.runtime_target_driver_actor import OriginalTargetTraceActor

    actor = OriginalTargetTraceActor("TEST-boot", 77, 4, profile=c.V6)
    assert actor.indices() == (0, 1, 2, 3, 4) and not actor.attempted
    for profile in c.PROFILES - {c.V6}:
        old = OriginalTargetTraceActor("TEST-boot", 77, 4, profile=profile)
        with pytest.raises(ValueError):
            old.call("state", 4)
        assert not old.attempted and not old.traces


def coverage():
    return [
        dict(
            kind=kind,
            link_id=3001 + i,
            program_id=3101 + i,
            program_tag="d" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(
            ("destroy-return", "destroy-entry", "create-return", "create-entry")
        )
    ]


def report(*, pending=False):
    return dict(
        profile=exports.PROFILE,
        created_entries=1,
        created_returns=1,
        destroy_entries=int(not pending),
        destroy_returns=int(not pending),
        errors=0,
        retained_generations=1,
        reused_generations=0,
        pending_private_generations=int(pending),
        positive_same_generation_private_free_returns=int(not pending),
        **{key: False for key in exports.FALSE.split()},
    )


@pytest.fixture
def export_kernel(monkeypatch, resource_kernel):
    control = dict(pending=False, fault=None, reads=0, started=0, closed=0, byfd={}, instances=[])

    def make(current, group_id, level, *, thread_bound=False):
        # A typed native syscall port, not an actual BPF attachment or authority.
        value = object.__new__(native._Export)
        value.current = value.source_current = current
        if control["fault"] == "origin":
            value.source_current = lambda: None
        value.group_id, value.level, value.thread_bound = group_id, level, thread_bound
        value.closed, value.fds, value.links = False, [], []
        value._fresh = current
        value.baseline_coverage = coverage()
        value.tid = threading.get_native_id()
        control["instances"].append(value)
        return value

    def enter(value):
        value.current()
        control["started"] += 1

        def fd(info):
            number = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
            value.fds.append(number)
            control["byfd"][number] = info
            return number

        for i, (field, kind, key, size, maximum) in enumerate(
            [
                ("map_fd", 2, 4, 64, 1),
                ("threads_fd", 1, 8, 72, 64),
                ("objects_fd", 1, 8, 8, 1024),
                ("counter_fd", 2, 4, 8, 1),
                ("history_fd", 2, 4, 72, 1025),
            ]
        ):
            setattr(
                value,
                field,
                fd(
                    dict(
                        kind="map",
                        id=5000 + i,
                        type=kind,
                        key_size=key,
                        value_size=size,
                        max_entries=maximum,
                        flags=0,
                    )
                ),
            )
        if control["fault"] == "start":
            raise OSError("TEST partial exporter setup")
        for i, row in enumerate(value.baseline_coverage):
            program = fd(
                dict(
                    kind="program",
                    id=row["program_id"],
                    type=2,
                    tag=row["program_tag"],
                    uid=os.getuid(),
                    map_ids=list(range(5000, 5005)),
                    recursion_missed=0,
                )
            )
            operation, phase = row["kind"].split("-")
            link = fd(
                dict(
                    kind="link",
                    id=row["link_id"],
                    type=7,
                    program_id=row["program_id"],
                    probe_type=4 if phase == "return" else 3,
                    name=pins.EXPORTED_FUNCTIONS["EXPORT"][operation == "destroy"],
                    cookie=i + 1,
                    probe_missed=0,
                )
            )
            value.links.append((program, link, row["kind"], i + 1))
        return value

    def covered(value):
        value.current()
        assert value.tid == threading.get_native_id() and not value.closed
        rows = coverage()
        if control["fault"] == "coverage":
            rows[-1]["kernel_probe_missed"] = 1
        return rows

    def sample(value):
        value.current()
        assert value.tid == threading.get_native_id() and not value.closed
        control["reads"] += 1
        if control["fault"] == "read":
            raise OSError("TEST exporter map lost")
        result = report(pending=control["pending"])
        if control["fault"] == "authority":
            result["physical_release_verified"] = True
        if control["fault"] == "race" and control["reads"] % 2 == 0:
            result = report(pending=not control["pending"])
        return result

    def close(value):
        if not value.closed:
            value.closed = True
            control["closed"] += 1
            for number in reversed(value.fds):
                os.close(number)

    monkeypatch.setattr(factory, "trace", make)
    monkeypatch.setattr(native._Export, "__enter__", enter)
    monkeypatch.setattr(native._Export, "coverage", covered)
    monkeypatch.setattr(native._Export, "sample", sample)
    monkeypatch.setattr(native._Export, "close", close)
    return control


@pytest.fixture
def installed(setup, monkeypatch, tmp_path, request, export_kernel):
    stream = f.installed.__wrapped__(
        setup, monkeypatch, tmp_path, SimpleNamespace(param=getattr(request, "param", c.V6))
    )
    value = next(stream)
    try:
        yield (*value, export_kernel)
    finally:
        next(stream, None)


@pytest.mark.parametrize("installed", [c.V6, (False, c.V6)], indirect=True)
def test_original_V6_42_hooks_signed_before_grant_and_no_return_authority(installed):
    capture, setup, state, control = installed
    ready = capture.authority.journal.state()["gpu_driver_capture_ready"]
    assert ready["observation_profile"] == c.V6 and not setup[3].gpu_claims
    assert len(capture.traces) == 5 and len(ready["capture"]["export_private_coverage"]) == 4
    setup[2].allocate()
    state["generation"] = 2
    pending = control["pending"] = True
    assert pending and not c.objects_drained(capture.retain())
    control["pending"] = False
    value = capture.retain()
    assert c.objects_drained(value) and value["RM_exports"] == report()
    assert all(value[key] is False for key in c.FALSE.split())
    assert capture.retain() == value
    capture.close()
    assert control["started"] == control["closed"] == 1


def test_V6_competing_callers_retain_one_actor_and_original_history(installed):
    capture, setup, state, control = installed
    setup[2].allocate()
    state["generation"] = 2
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda _: capture.retain(), range(4)))
    assert all(value == rows[0] for value in rows)
    capture.close()
    assert capture.actor.closed == {0, 1, 2, 3, 4}
    assert control["started"] == control["closed"] == 1
    with pytest.raises(ValueError):
        capture.actor.start()


@pytest.mark.parametrize("fault", ["read", "race", "coverage", "authority"])
def test_V6_exporter_loss_is_terminal_without_resampling_or_new_actor(installed, fault):
    capture, setup, _, control = installed
    setup[2].allocate()
    control["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        capture.retain()
    reads = control["reads"]
    control["fault"] = None
    with pytest.raises(ValueError):
        capture.retain()
    assert control["reads"] == reads and capture.closed and capture.failed
    assert control["started"] == control["closed"] == 1


@pytest.mark.parametrize("fault", ["missing", "authority", "V5", "regression", "hook", "private"])
def test_V6_signed_S1_rejects_exporter_laundering_atomically(installed, fault):
    capture, setup, _, _ = installed
    setup[2].allocate()
    value = capture.retain()
    changed = deepcopy(value)
    if fault == "missing":
        del changed["RM_exports"]
    elif fault == "authority":
        changed["RM_exports"]["physical_release_verified"] = True
    elif fault == "V5":
        changed["profile"] = c.V5
    elif fault == "regression":
        changed["RM_exports"].update(
            created_entries=0,
            created_returns=0,
            destroy_entries=0,
            destroy_returns=0,
            retained_generations=0,
            positive_same_generation_private_free_returns=0,
        )
    elif fault == "hook":
        changed["capture"]["export_private_coverage"][0]["program_id"] = 99999
    else:
        changed["RM_exports"]["private_address"] = 123
    journal = capture.authority.journal
    before = journal.state()
    with pytest.raises(ValueError):
        journal.append("GPUDriverObservation", c.record_id(journal.binding, changed), changed)
    assert journal.state() == before


@pytest.mark.parametrize("committed", [False, True])
def test_V6_ready_response_loss_preserves_prefix_without_grant_or_rearm(
    setup, monkeypatch, tmp_path, export_kernel, committed
):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal

    append = SignedDispatchJournal.append

    def lost(journal, kind, *args):
        if kind == "GPUDriverCaptureReady":
            if committed:
                append(journal, kind, *args)
            raise OSError("TEST lost V6 readiness")
        return append(journal, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V6))
    with pytest.raises(OSError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and not setup[3].gpu_claims
    assert capture.actor.closed == {0, 1, 2, 3, 4}
    assert export_kernel["started"] == export_kernel["closed"] == 1
    assert (
        capture.authority.journal.state().get("gpu_driver_capture_ready") is not None
    ) == committed


def test_partial_exporter_setup_closes_original_five_ports_without_grant(
    setup, monkeypatch, tmp_path, export_kernel
):
    export_kernel["fault"] = "start"
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V6))
    with pytest.raises(ValueError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.actor.closed == {0, 1, 2, 3, 4} and not setup[3].gpu_claims
    assert export_kernel["started"] == export_kernel["closed"] == 1


@pytest.fixture
def pin_setup(setup, monkeypatch, tmp_path, export_kernel, resource_kernel):
    value = imported.prior_pins.pin_setup.__wrapped__(
        setup, monkeypatch, tmp_path, resource_kernel, imported=True
    )
    export_kernel["byfd"] = value.state["byfd"]
    return value


@pytest.fixture
def pinned(pin_setup):
    stream = pin_setup.start(c.V6)
    value = next(stream)
    try:
        yield (*value, pin_setup)
    finally:
        next(stream, None)


def test_exact_original_V6_128_pins_with_core_hooks_and_unique_owned_maps(pinned):
    capture, setup, _, p = pinned
    state = capture.authority.journal.state()
    receipt = state["gpu_driver_capture_pins"]["receipt"]
    declaration = receipt["declaration"]
    assert declaration["profile"] == receipt["profile"] == pins.EXPORTED
    assert len(declaration["objects"]) == len(receipt["pins"]) == len(p.state["effects"]) == 128
    assert sum(row["object"]["kind"] == "map" for row in declaration["objects"]) == 44
    assert not setup[3].gpu_claims
    pins.validate_receipt(receipt, state["gpu_driver_capture_pin_intent"])
    for fault in ("missing", "shape", "alias", "callback", "foreign-map", "V5", "order"):
        changed = deepcopy(declaration)
        rows = {row["role"]: row["object"] for row in changed["objects"]}
        if fault == "missing":
            changed["objects"].pop()
        elif fault == "shape":
            rows["EXPORT/map-history"]["value_size"] = 24
        elif fault == "alias":
            rows["EXPORT/map-objects"]["id"] = rows["IMPORT/map-objects"]["id"]
        elif fault == "callback":
            rows["EXPORT/link-destroy-return"]["name"] = "nv_dma_buf_release"
        elif fault == "foreign-map":
            rows["EXPORT/program-create-entry"]["map_ids"].append(99999)
        elif fault == "V5":
            changed["profile"] = pins.IMPORTED
        else:
            changed["objects"][-2], changed["objects"][-1] = (
                changed["objects"][-1],
                changed["objects"][-2],
            )
        with pytest.raises(ValueError):
            pins._validate(changed)
    capture.close()
    assert len(list(p.directory.iterdir())) == 128
    assert capture.actor.closed == {0, 1, 2, 3, 4}


@pytest.mark.parametrize("lost", [116, 128])
def test_partial_or_last_export_pin_response_loss_never_forges_ready_or_refund(pin_setup, lost):
    p = pin_setup
    p.state["pin_loss"] = lost
    stream = p.start(c.V6)
    with pytest.raises((OSError, ValueError)):
        next(stream)
    capture = p.setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    state = capture.authority.journal.state()
    assert len(p.state["effects"]) == len(list(p.directory.iterdir())) == lost
    assert state.get("gpu_driver_capture_pins") is state.get("gpu_driver_capture_ready") is None
    assert not p.setup[3].gpu_claims and capture.failed and capture.closed


def test_export_source_callback_cannot_be_substituted_before_original_pin_effects(
    pin_setup, export_kernel
):
    export_kernel["fault"] = "origin"
    stream = pin_setup.start(c.V6)
    with pytest.raises(ValueError):
        next(stream)
    assert not pin_setup.state["effects"] and not pin_setup.setup[3].gpu_claims
    capture = pin_setup.setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed


def test_current_permission_loss_prevents_V6_sampling_and_never_rearms(installed, monkeypatch):
    capture, setup, _, control = installed
    setup[2].allocate()
    before = control["reads"]

    def revoked(*_):
        raise ValueError("TEST revoked current permission")

    monkeypatch.setattr(capture.authority, "current_reader", revoked)
    with pytest.raises(ValueError):
        capture.retain()
    assert control["reads"] == before and capture.closed and capture.failed


def test_pending_export_metadata_does_not_close_original_observation_or_release(
    installed, monkeypatch
):
    imported.prior_capture.test_pending_resource_never_closes_capture_on_original_close_until_positive_free(
        installed, monkeypatch
    )


@pytest.fixture
def original(pin_setup, tmp_path, monkeypatch):
    stream = imported.prior_pins.original.__wrapped__(
        pin_setup, tmp_path, monkeypatch, imported=True, profile=c.V6
    )
    s = next(stream)
    port = imported.prior_pins.ports.OriginalTargetTracePins
    raw_state, raw_read, raw_next = port._read_state, port._read_element, port._next_key

    def is_export(fd):
        return s.p.state["byfd"][fd]["id"] >= 5000

    def state(owner, fd, size, **kw):
        if is_export(fd):
            return dict(
                created_entries=1,
                created_returns=1,
                destroy_entries=1,
                destroy_returns=1,
                errors=0,
                captured_blocks=1,
            )
        return raw_state(owner, fd, size, **kw)

    def read(owner, fd, key, size):
        if is_export(fd):
            role = s.p.state["byfd"][fd]["id"] - 5000
            return (1,) if role == 3 else (19,) if role == 2 else (0xF000, 17, 27, 0, 0, 0, 0, 0, 0)
        return raw_read(owner, fd, key, size)

    def following(owner, fd, previous):
        if is_export(fd):
            return 0xF000 if previous is None else None
        return raw_next(owner, fd, previous)

    monkeypatch.setattr(port, "_read_state", state)
    monkeypatch.setattr(port, "_read_element", read)
    monkeypatch.setattr(port, "_next_key", following)
    try:
        yield s
    finally:
        next(stream, None)


def test_original_V6_owner_loss_keyless_RO_keeps_same_128_pins_and_signed_database(original):
    s = original
    recovery = imported.prior_pins.prior.recovery
    recovery.release(s)
    path = Path(s.value["directory"], "boundary.sqlite3")
    before = path.read_bytes()
    files = sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())
    for _ in range(2):
        with closing(recovery.reader(s)) as value:
            result = value.sample()
            assert result["RM_resources"]["positive_complete_import_SGT_DMA_chains"] == 1
            assert result["RM_exports"] == report()
            assert (
                not result["continuity_verified"] and not result["all_target_GPU_resources_proven"]
            )
    assert path.read_bytes() == before
    assert sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir()) == files
    assert len(s.p.state["effects"]) == 128
