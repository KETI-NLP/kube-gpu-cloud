"""Original resource pins/recovery; native maps, hooks and permissions TEST only."""

import os
from contextlib import closing
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_target_generation_pins as prior
import test_runtime_target_resource_capture as capture_tests
from gpu_platform_agent import runtime_rm_resource_graph as native
from gpu_platform_agent import runtime_rm_retirement_trace as generations
from gpu_platform_agent import runtime_target_trace_pins as ports
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence import runtime_target_trace_pins as contract

NativeRetirementTrace = generations.RMRetirementTrace

target = prior.target
elf = prior.elf
native_setup = prior.native_setup
native_os = prior.native_os
head = prior.head
handler_setup = prior.handler_setup
gpu_setup = prior.gpu_setup
image_native = prior.image_native
inputs = prior.inputs
prepared = prior.prepared
setup = prior.setup
resource_kernel = capture_tests.resource_kernel


@pytest.fixture
def pin_setup(setup, monkeypatch, tmp_path, resource_kernel, *, imported=False):
    p = prior.pin_setup.__wrapped__(setup, monkeypatch, tmp_path)
    if imported:
        from gpu_platform_agent.runtime_rm_imported_resource_graph import (
            RMImportedResourceGraphTrace as graph_type,
        )
    else:
        graph_type = native.RMResourceGraphTrace
    enter, close = graph_type.__enter__, graph_type.close
    scopes = contract.IMPORTED_SCOPES if imported else contract.RESOURCE_SCOPES
    functions = contract.IMPORTED_FUNCTIONS if imported else contract.RESOURCE_FUNCTIONS
    types = (native._System, native._Contiguous, native._DMA, native._Import) + (
        (native._SGT,) if imported else ()
    )

    def entered(pack):
        enter(pack)
        for i, (scope, cls) in enumerate(
            zip(
                scopes,
                types,
                strict=True,
            )
        ):
            tr = object.__new__(cls)
            pack.traces.append(tr)
            tr.group_id, tr.level, tr.current = pack.group_id, pack.level, pack.current
            tr.closed = False
            tr.fds, tr.links = [], []
            tr.baseline_coverage = pack.baseline_coverage[4 * i : 4 * (i + 1)]
            tr._fresh = pack.current
            tr.coverage = lambda tr=tr: tr.baseline_coverage

            def fd(info, tr=tr):
                n = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
                tr.fds.append(n)
                p.state["byfd"][n] = info
                return n

            for j, (field, kind, key, size, maximum) in enumerate(
                [
                    ("map_fd", 2, 4, 64, 1),
                    ("threads_fd", 1, 8, 72, 64),
                    ("objects_fd", 1, 8, 8, 1024),
                    ("counter_fd", 2, 4, 8, 1),
                    ("history_fd", 2, 4, 72, 1025),
                ]
            ):
                setattr(
                    tr,
                    field,
                    fd(
                        dict(
                            kind="map",
                            id=4000 + i * 10 + j,
                            type=kind,
                            key_size=key,
                            value_size=size,
                            max_entries=maximum,
                            flags=0,
                        )
                    ),
                )
            maps = [4000 + i * 10 + j for j in range(5)]
            if scope == "DMA":
                maps += [4002, 4012]
                if imported:
                    maps += [4042]
                tr.pages = tuple(pack.traces[:2])
            if scope == "SGT":
                maps += [4032]
            for k, row in enumerate(tr.baseline_coverage):
                program = fd(
                    dict(
                        kind="program",
                        id=row["program_id"],
                        type=2,
                        tag=row["program_tag"],
                        uid=os.getuid(),
                        map_ids=sorted(maps),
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
                        name=functions[scope][operation == "destroy"],
                        cookie=k + 1,
                        probe_missed=0,
                    )
                )
                tr.links.append((program, link, row["kind"], k + 1))
        if imported:
            pack.traces[2].registered = pack.traces[4]
            pack.traces[4].imported = pack.traces[3]
        pack.trace_pins = tuple(pack.traces)
        return pack

    def closed(pack):
        was = pack.closed
        close(pack)
        if not was:
            for tr in pack.traces:
                tr.closed = True
                for fd in tr.fds:
                    os.close(fd)

    monkeypatch.setattr(graph_type, "__enter__", entered)
    monkeypatch.setattr(graph_type, "close", closed)
    return p


@pytest.fixture
def pinned(pin_setup):
    stream = pin_setup.start(c.V4)
    result = next(stream)
    try:
        yield (*result, pin_setup)
    finally:
        next(stream, None)


def test_original_v4_exact_102_objects_same_signed_ready_and_no_borrowed_alias(pinned):
    capture, setup, _, p = pinned
    st = capture.authority.journal.state()
    intent, known = st["gpu_driver_capture_pin_intent"], st["gpu_driver_capture_pins"]
    declaration = intent["declaration"]
    assert declaration["profile"] == known["receipt"]["profile"] == contract.RESOURCES
    assert (
        len(declaration["objects"])
        == len(known["receipt"]["pins"])
        == len(p.state["effects"])
        == 102
    )
    assert len([r for r in declaration["objects"] if r["object"]["kind"] == "map"]) == 34
    assert not setup[3].gpu_claims
    contract.validate_receipt(known["receipt"], intent)
    assert contract.byte_limit(contract.RESOURCES) == 65536
    assert (
        contract.byte_limit(contract.PROFILE) == contract.byte_limit(contract.GENERATIONS) == 32768
    )
    assert len(canonical(known["receipt"])) > 32768
    for fault in ("missing", "history", "foreign", "aliased", "name", "downgrade", "miss"):
        d = deepcopy(declaration)
        rows = {r["role"]: r["object"] for r in d["objects"]}
        if fault == "missing":
            d["objects"].pop()
        elif fault == "history":
            rows["SP/map-history"]["value_size"] = 24
        elif fault == "foreign":
            rows["DMA/program-create-entry"]["map_ids"] += [99999]
        elif fault == "aliased":
            rows["DMA/map-objects"]["id"] = rows["SP/map-objects"]["id"]
        elif fault == "name":
            rows["IMPORT/link-create-entry"]["name"] = "nv_alloc_system_pages"
        elif fault == "downgrade":
            d["profile"] = contract.GENERATIONS
        else:
            rows["CP/link-destroy-return"]["probe_missed"] = 1
        with pytest.raises(ValueError):
            contract._validate(d)
    capture.close()
    assert len(list(p.directory.iterdir())) == 102
    assert capture.actor.closed == {0, 1, 2, 3}


@pytest.mark.parametrize("threaded", [False, True])
def test_v4_retirement_binding_matches_native_owned_callback_interface(pin_setup, threaded):
    def current():
        return None

    actual = NativeRetirementTrace(current, 1, 1)
    assert not hasattr(actual, "current") and actual.os_blocks.current is current
    stream = pin_setup.start(c.V4 if threaded else (False, c.V4))
    capture, setup, _ = next(stream)
    try:
        traces = capture.actor.traces if threaded else capture.traces
        assert not hasattr(traces[2], "current")
        assert traces[3].current == traces[2].os_blocks.current == traces[2].locks.current
        state = capture.authority.journal.state()
        assert len(state["gpu_driver_capture_pins"]["receipt"]["pins"]) == 102
        assert state["gpu_driver_capture_ready"] and not setup[3].gpu_claims
    finally:
        next(stream, None)


@pytest.mark.parametrize("side", ["os_blocks", "locks"])
@pytest.mark.parametrize("fault", ["missing", "foreign"])
def test_v4_foreign_or_missing_owned_generation_callback_denied_before_pin(
    pin_setup, monkeypatch, side, fault
):
    install = pin_setup.state["generation_setup"]

    def changed():
        install()
        enter = generations.RMRetirementTrace.__enter__

        def entered(pack):
            result = enter(pack)
            owner = getattr(pack, side)
            if fault == "missing":
                del owner.current
            else:
                owner.current = lambda: None
            return result

        monkeypatch.setattr(generations.RMRetirementTrace, "__enter__", entered)

    pin_setup.state["generation_setup"] = changed
    stream = pin_setup.start(c.V4)
    with pytest.raises((AttributeError, ValueError)):
        next(stream)
    assert not pin_setup.state["effects"] and not pin_setup.setup[3].gpu_claims


@pytest.fixture
def original(pin_setup, tmp_path, monkeypatch, *, imported=False, profile=None):
    # Existing signed bootstrap + ORIGINAL cooperating-writer exclusion/current.
    # Use the existing original bootstrap/lock fixture with explicit V4.
    stream = prior.recovery.original.__wrapped__(
        pin_setup,
        tmp_path,
        monkeypatch,
        SimpleNamespace(param=profile if profile is not None else c.V5 if imported else c.V4),
    )
    s = next(stream)
    raw_state = ports.OriginalTargetTracePins._read_state

    def state(owner, fd, size, **kw):
        identity = s.p.state["byfd"][fd]["id"]
        if identity >= 4000 and kw.get("captured"):
            return dict(
                created_entries=1,
                created_returns=1,
                destroy_entries=1,
                destroy_returns=1,
                errors=0,
                captured_blocks=1,
            )
        value = raw_state(owner, fd, size, **kw)
        if kw.get("captured") and identity == 3010:
            value.update(
                created_entries=1,
                created_returns=1,
                destroy_entries=1,
                destroy_returns=1,
                captured_blocks=1,
            )
        return value

    def read(owner, fd, key, size):
        identity = s.p.state["byfd"][fd]["id"]
        if identity < 4000:
            return (
                (2,)
                if identity == 3003
                else (43,)
                if size == 8
                else (0x1234, 17, 27)
                if key.value == 1
                else (0x1234, 41, 31)
            )
        scope, role = divmod(identity - 4000, 10)
        if role == 3:
            return (1,)
        if role == 2:
            return (19,)
        assert role == 4 and size == 72
        return (
            0xA000 + scope * 0x1000,
            17,
            27,
            0x8000 if scope >= 2 else 0,
            4 if scope in ({2, 4} if imported else {2}) else 5 if scope == 3 else 0,
            (0xE000 if scope == 2 else 0xD000 if scope == 4 else 0)
            if imported
            else (0xA000 if scope == 2 else 0),
            17 if scope in ({2, 4} if imported else {2}) else 0,
            (3 if scope in {2, 4} else 0) if imported else (1 if scope == 2 else 0),
            99 if scope == 3 else 0,
        )

    def next_key(owner, fd, previous):
        identity = s.p.state["byfd"][fd]["id"]
        return (
            None
            if previous is not None
            else 0x1234
            if identity < 4000
            else 0xA000 + ((identity - 4000) // 10) * 0x1000
        )

    monkeypatch.setattr(ports.OriginalTargetTracePins, "_read_state", state)
    monkeypatch.setattr(ports.OriginalTargetTracePins, "_read_element", read)
    monkeypatch.setattr(ports.OriginalTargetTracePins, "_next_key", next_key)
    try:
        yield s
    finally:
        next(stream, None)


def test_owner_loss_keyless_restart_reads_original_typed_history_without_reconstruction(original):
    from pathlib import Path

    s = original
    prior.recovery.release(s)
    path = Path(s.value["directory"], "boundary.sqlite3")
    before = path.read_bytes()
    pins = sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())
    for _ in range(2):
        with closing(prior.recovery.reader(s)) as reader:
            result = reader.sample()
            value = result["RM_resources"]
            assert value["positive_unmap_and_same_generation_page_free"] == 1
            assert value["resources"][3]["positive_free_returns"] == 1
            assert (
                not result["continuity_verified"] and not result["all_target_GPU_resources_proven"]
            )
    assert path.read_bytes() == before
    assert sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir()) == pins
    assert len(s.p.state["effects"]) == 102


def test_partial_resource_pin_response_loss_keeps_original_intent_and_never_grants(pin_setup):
    p = pin_setup
    p.state["pin_loss"] = 52  # after V3's original50, inside the first typed scope
    stream = p.start(c.V4)
    with pytest.raises((OSError, ValueError)):
        next(stream)
    capture = p.setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    state = capture.authority.journal.state()
    assert len(p.state["effects"]) == len(list(p.directory.iterdir())) == 52
    assert state["gpu_driver_capture_start"] is not None
    assert len(state["gpu_driver_capture_pin_intent"]["declaration"]["objects"]) == 102
    assert state.get("gpu_driver_capture_pins") is None
    assert state.get("gpu_driver_capture_ready") is None
    assert capture.failed and capture.closed and not capture.actor.thread.is_alive()
    assert not p.setup[3].gpu_claims
