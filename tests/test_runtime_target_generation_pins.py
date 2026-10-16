"""Original S1/actor/read-only recovery; every kernel and central positive TEST."""

import os
import threading
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_target_capture_recovery as recovery
import test_runtime_target_driver_pins as f
from gpu_platform_agent import runtime_rm_retirement_trace as traces
from gpu_platform_agent import runtime_target_trace_pins as ports
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence import runtime_target_trace_pins as contract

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
def pin_setup(setup, monkeypatch, tmp_path):
    p = f.pin_setup.__wrapped__(setup, monkeypatch, tmp_path)

    def install():
        cls = traces.RMRetirementTrace  # TEST type installed immediately before capture
        enter, close = cls.__enter__, cls.close

        def entered(pack):
            enter(pack)
            allmaps = {}
            for scope, tr in (("OS", pack.os_blocks), ("RW", pack.locks)):
                tr.fds, tr.links = [], []

                def fd(value, tr=tr):
                    n = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
                    tr.fds.append(n)
                    p.state["byfd"][n] = value
                    return n

                shapes = (
                    [
                        ("map_fd", 2, 4, 64, 1),
                        ("threads_fd", 1, 8, 32, 64),
                        ("objects_fd", 1, 8, 8, 1024),
                        ("counter_fd", 2, 4, 8, 1),
                        ("history_fd", 2, 4, 24, 1025),
                        ("rw_threads_fd", 1, 8, 32, 64),
                        ("failure_fd", 2, 4, 24, 64),
                    ]
                    if scope == "OS"
                    else [("map_fd", 2, 4, 64, 1)]
                )
                for i, (field, kind, key, size, maximum) in enumerate(shapes):
                    identity = 3000 + i + (10 if scope == "RW" else 0)
                    allmaps[scope + "/" + field] = identity
                    setattr(
                        tr,
                        field,
                        fd(
                            dict(
                                kind="map",
                                id=identity,
                                type=kind,
                                key_size=key,
                                value_size=size,
                                max_entries=maximum,
                                flags=0,
                            )
                        ),
                    )
                if scope == "OS":
                    tr.link_pin = (tr.counter_fd, tr.objects_fd, tr.history_fd, tr.rw_threads_fd)
                else:
                    tr.threads_fd, tr.objects_fd = (
                        pack.os_blocks.rw_threads_fd,
                        pack.os_blocks.objects_fd,
                    )
                mids = sorted(
                    allmaps[k]
                    for k in allmaps
                    if (
                        scope == "OS"
                        or k
                        in {
                            "RW/map_fd",
                            "OS/map_fd",
                            "OS/objects_fd",
                            "OS/history_fd",
                            "OS/rw_threads_fd",
                        }
                    )
                )
                for i, row in enumerate(tr.baseline_coverage):
                    program = fd(
                        dict(
                            kind="program",
                            id=row["program_id"],
                            type=2,
                            tag=row["program_tag"],
                            uid=os.getuid(),
                            map_ids=mids,
                            recursion_missed=0,
                        )
                    )
                    operation, phase = row["kind"].split("-")
                    name = ("os_alloc_" if operation == "create" else "os_free_") + (
                        "mem" if scope == "OS" else "rwlock"
                    )
                    link = fd(
                        dict(
                            kind="link",
                            id=row["link_id"],
                            type=7,
                            program_id=row["program_id"],
                            probe_type=4 if phase == "return" else 3,
                            name=name,
                            cookie=i + 1,
                            probe_missed=0,
                        )
                    )
                    tr.links.append((program, link, row["kind"], i + 1))
                tr.coverage = lambda tr=tr: tr.baseline_coverage
                tid = threading.get_native_id()

                def fresh(tr=tr, tid=tid):
                    assert threading.get_native_id() == tid and not tr.closed
                    pack.current()

                tr._fresh = fresh
            return pack

        def closed(pack):
            was = pack.closed
            try:
                close(pack)
            finally:
                if not was:
                    for tr in (getattr(pack, "os_blocks", None), getattr(pack, "locks", None)):
                        for fd in getattr(tr, "fds", []):
                            os.close(fd)

        monkeypatch.setattr(cls, "__enter__", entered)
        monkeypatch.setattr(cls, "close", closed)

    p.state["generation_setup"] = install
    return p


@pytest.fixture
def pinned(pin_setup):
    stream = pin_setup.start(c.V3)
    result = next(stream)
    try:
        yield (*result, pin_setup)
    finally:
        next(stream, None)


def test_original_v3_pins_exactly_fifty_with_single_borrowed_map_owner(pinned):
    capture, setup, counters, p = pinned
    state = capture.authority.journal.state()
    declaration = state["gpu_driver_capture_pin_intent"]["declaration"]
    receipt = state["gpu_driver_capture_pins"]["receipt"]
    assert declaration["profile"] == receipt["profile"] == contract.GENERATIONS
    assert len(declaration["objects"]) == len(receipt["pins"]) == len(p.state["effects"]) == 50
    assert (
        len({r["object"]["id"] for r in declaration["objects"] if r["object"]["kind"] == "map"})
        == 14
    )
    assert not setup[3].gpu_claims
    setup[2].allocate()
    counters["generation"] = 2
    value = capture.retain()
    assert value["RM_generations"]["generations"] == 2 and c.objects_drained(value)
    capture.close()
    assert len(list(p.directory.iterdir())) == 50
    assert capture.actor.closed == {0, 1, 2}


def test_generation_pin_contract_rejects_partial_foreign_or_duplicate_ownership(pinned):
    capture, _, _, _ = pinned
    declaration = capture.authority.journal.state()["gpu_driver_capture_pin_intent"]["declaration"]
    for fault in [
        "shared-alias",
        "missing",
        "shape",
        "foreign-map",
        "rw-owner",
        "downgrade",
        "partial-capacity",
    ]:
        reject_declaration(declaration, fault)


def reject_declaration(declaration, fault):
    d = deepcopy(declaration)
    objects = {r["role"]: r["object"] for r in d["objects"]}
    if fault == "shared-alias":
        objects["RW/map-state"]["id"] = objects["OS/map-state"]["id"]
    elif fault == "missing":
        d["objects"].pop()
    elif fault == "shape":
        objects["OS/map-history"]["max_entries"] = 1024
    elif fault == "foreign-map":
        objects["RW/program-create-entry"]["map_ids"] = [9000]
    elif fault == "rw-owner":
        d["objects"].append(dict(role="RW/map-history", object=deepcopy(objects["OS/map-history"])))
    elif fault == "downgrade":
        d["profile"] = contract.PROFILE
    else:
        objects["OS/program-create-entry"]["map_ids"] = objects["OS/program-create-entry"][
            "map_ids"
        ][:1]
    with pytest.raises(ValueError):
        contract._validate(d)


@pytest.fixture
def original(pin_setup, tmp_path, monkeypatch):
    stream = recovery.original.__wrapped__(
        pin_setup, tmp_path, monkeypatch, SimpleNamespace(param=c.V3)
    )
    s = next(stream)
    # Two generations use the same address; original ordinary free then RW free.
    monkeypatch.setattr(
        ports.OriginalTargetTracePins,
        "_read_element",
        lambda self, fd, key, size: (
            (2,)
            if size == 8 and s.p.state["byfd"][fd]["id"] == 3003
            else (43,)
            if size == 8
            else (0x1234, 17, 27)
            if key.value == 1
            else (0x1234, 41, 31)
        ),
    )
    monkeypatch.setattr(
        ports.OriginalTargetTracePins,
        "_next_key",
        lambda self, fd, previous: 0x1234 if previous is None else None,
    )
    raw_state = ports.OriginalTargetTracePins._read_state

    def counts(owner, fd, size, **kw):
        value = raw_state(owner, fd, size, **kw)
        if kw.get("captured") and s.p.state["byfd"][fd]["id"] == 3010:
            value.update(
                created_entries=1,
                created_returns=1,
                destroy_entries=1,
                destroy_returns=1,
                captured_blocks=1,
            )
        return value

    monkeypatch.setattr(ports.OriginalTargetTracePins, "_read_state", counts)
    try:
        yield s
    finally:
        next(stream, None)


def test_original_v3_keyless_restart_reads_same_history_no_reconstruction_or_write(
    original, monkeypatch
):
    s = original
    recovery.release(s)
    before = Path(s.value["directory"], "boundary.sqlite3").read_bytes()
    pins = sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())
    monkeypatch.setattr(recovery.bootstrap, "load", lambda *_: pytest.fail("reconstruction"))
    for _ in range(2):
        with closing(recovery.reader(s)) as reader:
            result = reader.sample()
            g = result["RM_generations"]
            assert g["generations"] == 2 and g["retained_prior_generations"] == 1
            assert g["positive_ordinary_free_returns"] == g["positive_RW_free_returns"] == 1
            assert not result["continuity_verified"] and not result["physical_release_verified"]
            from gpu_platform_evidence.runtime_rm_generation import validate

            validate(g)  # Closed pointer-free shape, no substring/hash coincidence.
    assert Path(s.value["directory"], "boundary.sqlite3").read_bytes() == before
    assert pins == sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())


@pytest.mark.parametrize("fault", ["permission", "master", "identity", "duplicate", "history-race"])
def test_restored_original_history_rejects_revocation_corruption_and_race(
    original, monkeypatch, fault
):
    s = original
    recovery.release(s)
    with closing(recovery.reader(s)) as reader:
        if fault == "permission":
            s.flags["fault"] = "denied"
        elif fault == "duplicate":
            monkeypatch.setattr(ports.OriginalTargetTracePins, "_next_key", lambda *_: 0x1234)
        else:
            old = ports.OriginalTargetTracePins._read_element
            calls = []

            def bad(owner, fd, key, size):
                value = old(owner, fd, key, size)
                calls.append(1)
                if fault == "master" and s.p.state["byfd"][fd]["id"] == 3002:
                    return (26,)
                if fault == "identity" and size == 24:
                    return (0x1234, 17, 7)
                if (
                    fault == "history-race"
                    and len(calls) > 3
                    and s.p.state["byfd"][fd]["id"] == 3003
                ):
                    return (3,)
                return value

            monkeypatch.setattr(ports.OriginalTargetTracePins, "_read_element", bad)
        with pytest.raises(ValueError):
            reader.sample()
