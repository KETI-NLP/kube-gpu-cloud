"""CPU/TEST original public SGT ABI/CAS/custody, never real GPU evidence."""

import copy

import pytest
import test_runtime_rm_resource_graph as original
import test_runtime_target_driver_trace as trace_tests
from gpu_platform_agent import runtime_rm_imported_sgt as m
from gpu_platform_agent import runtime_rm_resource_graph as graph
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_evidence import runtime_rm_imported_sgt as wire


class VM(original.VM):
    def __init__(self):
        super().__init__("rm_dma")

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            77,
            4,
            kind,
            rm=True,
            rm_imported_sgt=True,
            rm_resource_generation=(21, 19, 23),
            rm_import_backing=24,
        )

    def enter(self, *, tid=41, state=0x8000, pages=4, imported=0xA000, group=77):
        self.event(
            "create-entry",
            tid=tid,
            group=group,
            arguments=(state, 0x9000, pages, 0, 0x5000, 0xB000, imported, 0),
        )

    def allocate(self, pointer=0x6000, *, tid=41, status=0, **kw):
        self.enter(tid=tid, **kw)
        self.put(0x5000, pointer)
        self.event("create-return", tid=tid, status=status)

    def release(self, pointer=0x6000, *, tid=100, state=0x8000):
        self.event(
            "destroy-entry", pid=99, tid=tid, group=999, arguments=(state, 0x7000, 0x7008, pointer)
        )
        self.event("destroy-return", pid=99, tid=tid, group=999)


def test_public_output_slot_five_input_seven_and_foreign_thread_unregister():
    v = VM()
    v.backing(1, 49)  # original import master, NOT a system-page map
    v.allocate()
    assert v.history(1) == (0x6000, 17, 3, 0x8000, 4, 0xA000, 49, 3, 0)
    v.release()
    assert v.history(1)[2] == 27 and v.counts[:5] == [1, 1, 1, 1, 0]
    assert not v.threads


@pytest.mark.parametrize("phase", [0, 2, 3])
def test_preexisting_missing_or_nonlive_import_stays_unknown(phase):
    v = VM()
    if phase:
        v.backing(1, 16 + phase)
    v.allocate()
    assert v.history(1)[5:8] == (0xA000, 0, 0) and v.counts[4] == 0


def test_null_import_for_other_SGT_registration_is_not_an_import_match():
    v = VM()
    v.allocate(imported=0)
    assert v.history(1)[5:8] == (0, 0, 0)


@pytest.mark.parametrize("change", ["later", "free-entry", "free-return", "reuse", "missing"])
def test_import_entry_stamp_rechecked_without_late_address_adoption(change):
    v = VM()
    if change != "later":
        v.backing(1, 17)
    v.enter()
    if change == "missing":
        v.linked_tables[24][0].clear()
    else:
        v.backing(1, {"later": 17, "free-entry": 18, "free-return": 19, "reuse": 33}[change])
    v.put(0x5000, 0x6000)
    v.event("create-return")
    if change == "later":
        assert v.history(1)[6:8] == (0, 0) and v.counts[4] == 0
    else:
        assert not v.objects and v.counts[4] == 1


def test_reused_registration_keeps_original_import_generation_immutable():
    v = VM()
    v.backing(1, 17)
    v.allocate()
    v.release()
    old = v.history(1)
    v.backing(1, 33)
    v.allocate(tid=42)
    v.release(tid=101)
    assert v.history(1) == old and v.history(2)[5:8] == (0xA000, 33, 3)


@pytest.mark.parametrize("phase", [1, 2])
def test_live_or_unregistering_reuse_is_not_replacement(phase):
    v = VM()
    v.allocate()
    if phase == 2:
        v.event("destroy-entry", pid=99, tid=100, arguments=(0x8000, 0x7000, 0x7008, 0x6000))
    old = v.get(v.objects[0x6000])
    v.allocate(tid=42)
    assert v.get(v.objects[0x6000]) == old and v.counts[4] == 1


def test_late_unregister_return_cannot_close_new_registration():
    v = VM()
    v.allocate()
    v.event("destroy-entry", pid=99, tid=100, arguments=(0x8000, 0x7000, 0x7008, 0x6000))
    key = 99 << 32 | 100
    frame = v.threads[key]
    v.event("destroy-return", pid=99, tid=100)
    v.allocate(tid=42)
    row = v.history(2)
    v.threads[key] = frame
    v.event("destroy-return", pid=99, tid=100)
    assert v.get(v.objects[0x6000]) == 33 and v.history(2) == row and v.counts[4] == 1


def test_CAS_loser_does_not_replace_winner_or_erase_failed_generation():
    v = VM()
    v.allocate()
    v.release()
    master = v.objects[0x6000]
    v.before_atomic = lambda address, offset: (
        v.put(master, 49) if (address, offset) == (master, 0) else None
    )
    v.allocate(tid=42)
    assert v.get(master) == 49 and v.history(2)[2] == 1 and v.counts[4] == 1


def test_foreign_and_restarted_observers_never_adopt_existing_registration():
    v = VM()
    v.allocate(group=78)
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5
    v = VM()
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5


@pytest.mark.parametrize(
    "fault",
    ["status", "read", "threads-full", "objects-full", "limit", "state", "pages", "null-output"],
)
def test_failed_setup_or_output_is_not_successful_registration(fault):
    v = VM()
    v.full = fault == "threads-full"
    v.object_full = fault == "objects-full"
    v.read_error = fault == "read"
    if fault == "limit":
        v.put(0xF000, 1024)
    v.allocate(
        pointer=0 if fault == "null-output" else 0x6000,
        status=int(fault == "status"),
        state=0 if fault == "state" else 0x8000,
        pages=0 if fault == "pages" else 4,
    )
    assert v.counts[4] > 0 and not v.objects


def test_unregister_requires_original_public_nv_state():
    v = VM()
    v.allocate()
    v.release(state=0x8001)
    assert v.history(1)[2] != 27 and v.counts[4] > 0


@pytest.mark.parametrize("bad", [None, True, -1, 2**31, 17, 18, 19, 21, 23, (24,)])
def test_only_distinct_original_import_master_port_is_accepted(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_imported_sgt=True,
            rm_resource_generation=(21, 19, 23),
            rm_import_backing=bad,
        )


@pytest.mark.parametrize(
    "bad",
    [
        dict(rm=False),
        dict(rm_imported_sgt=1),
        dict(rm_resource_generation=None),
        dict(rm_dma=True),
        dict(rm_dmabuf_import=True),
        dict(all_rm_blocks=True),
        dict(rm_page_backings=(25, 26)),
    ],
)
def test_new_mode_is_explicit_closed_and_not_a_legacy_mode_alias(bad):
    kw = dict(
        rm=True, rm_imported_sgt=True, rm_resource_generation=(21, 19, 23), rm_import_backing=24
    )
    with pytest.raises(ValueError):
        target.instructions(17, 18, 19, 77, 4, "create-entry", **(kw | bad))


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_all_instructions_reachable_and_no_jump_into_ldimm_tail(monkeypatch, kind):
    compile_original = target.instructions
    monkeypatch.setattr(
        trace_tests.m,
        "instructions",
        lambda *a, **kw: compile_original(
            *a,
            **kw,
            rm_imported_sgt=True,
            rm_resource_generation=(21, 19, 23),
            rm_import_backing=24,
        ),
    )
    trace_tests.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def reader():
    trace, state = original.reader("rm_dma")
    trace.__class__ = graph._SGT
    state.rows[1][6:8] = [17, 3]
    return trace, state


def snapshots():
    imported, state = original.reader("rm_dmabuf_import")
    state.rows[1][0] = 0xA000
    state.master = {0xA000: 19}
    registered, _ = reader()
    return [imported._history(), registered._history()]


def test_original_decoder_and_public_report_preserve_import_edge_without_raw_identity():
    registered, _ = reader()
    assert registered.sample()["resource_kind"] == "rm_imported_sgt"
    report = m.assemble(snapshots())
    assert (
        report["prospective_import_SGT_edges"]
        == report["positive_unregister_and_import_release"]
        == 1
    )
    assert not report["physical_release_verified"] and not report["settlement_authorized"]
    assert "0xA000" not in str(report) and 0xA000 not in report.values()


def test_missing_edge_is_not_reconstructed_from_a_later_matching_address():
    values = snapshots()
    row = list(values[1][1][1])
    row[6:8] = [0, 0]
    values[1][1][1] = tuple(row)
    report = m.assemble(values)
    assert report["prospective_import_SGT_edges"] == 0 and report["unresolved_SGT_inputs"] == 1


@pytest.mark.parametrize("fault", ["stamp", "pointer", "kind", "missing"])
def test_wrong_original_import_generation_cannot_be_reported_as_a_link(fault):
    values = snapshots()
    if fault == "missing":
        values[0][1].clear()
    else:
        row = list(values[1][1][1])
        row[{"stamp": 6, "pointer": 5, "kind": 7}[fault]] += 16 if fault == "stamp" else 1
        values[1][1][1] = tuple(row)
    with pytest.raises(ValueError):
        m.assemble(values)


@pytest.mark.parametrize("fault", ["kind", "creator", "quantity", "phase"])
def test_original_history_rejects_malformed_SGT_metadata(fault):
    trace, state = reader()
    state.rows[1][{"kind": 7, "creator": 8, "quantity": 4, "phase": 2}[fault]] = (
        1 if fault in {"kind", "creator"} else 0
    )
    with pytest.raises(ValueError):
        trace._history()


@pytest.mark.parametrize("field", [*wire.FALSE.split(), "extra"])
def test_wire_cannot_grant_authority_or_accept_open_fields(field):
    report = m.assemble(snapshots())
    report[field] = True
    with pytest.raises(ValueError):
        wire.validate(report)


def native(monkeypatch, **kw):
    trace, state = original.native(monkeypatch, graph._SGT, **kw)
    imported = object.__new__(graph._Import)
    imported.current, imported.group_id, imported.level = trace.current, 77, 4
    imported.owner, imported.cpus, imported.closed, imported.started = (
        trace.owner,
        trace.cpus,
        False,
        True,
    )
    imported.objects_fd, imported._fresh = 24, lambda: None
    trace.imported = imported
    trace.scope_pin = trace._scope()
    return trace, state


def test_native_owned_SGT_maps_four_hooks_reverse_close_and_no_restart(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4 and len(trace.fds) == 17
    assert state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("step", range(1, 31))
def test_every_partial_native_attachment_failure_closes_original_FDs(monkeypatch, step):
    trace, state = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["notrace", "probe-miss", "recursion", "cookie", "foreign-prog"])
def test_unsupported_or_missing_hook_never_qualifies_observation(monkeypatch, fault):
    trace, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("field", ["history_fd", "map_fd", "group_id", "imported"])
def test_scope_and_import_owner_changes_reject_with_owned_cleanup(monkeypatch, field):
    trace, state = native(monkeypatch)
    trace.__enter__()
    setattr(trace, field, None if field == "imported" else 999)
    with pytest.raises(ValueError):
        trace._fresh()
    trace.close()
    assert state["closed"] == list(reversed(trace.fds))


def composite():
    trace = m.RMImportedSGTGraphTrace(lambda: None, 77, 4)
    trace.started = True
    for i, snapshot in enumerate(snapshots()):
        t = type("TESTPort", (), {})()
        t._history = lambda snapshot=snapshot: snapshot
        t.baseline_coverage = [dict(link_id=i * 4 + n, program_id=i * 4 + n) for n in range(4)]
        t.coverage = lambda t=t: t.baseline_coverage
        trace.traces.append(t)
    trace.trace_pins = tuple(trace.traces)
    return trace


@pytest.mark.parametrize("fault", ["history", "coverage", "port", "scope"])
def test_composite_race_or_failure_is_sticky_without_replacing_owned_ports(fault):
    trace = composite()
    if fault == "history":
        old = trace.traces[0]._history()
        changed = copy.deepcopy(old)
        changed[1][1] = (*old[1][1][:2], 3, *old[1][1][3:])
        count = []
        trace.traces[0]._history = lambda: (
            old if not count.append(1) and len(count) == 1 else changed
        )
    elif fault == "coverage":
        trace.traces[0].coverage = lambda: []
    elif fault == "port":
        trace.traces[0] = trace.traces[1]
    else:
        trace.level = 3
    with pytest.raises(ValueError):
        trace.sample()
    assert trace.failed and not trace.closed
    with pytest.raises(ValueError):
        trace.sample()


def test_composite_stable_history_and_zero_miss_report():
    assert composite().sample() == m.assemble(snapshots())


@pytest.mark.parametrize(
    "mode_kind,expected_SHA",
    [
        (
            "rm_system_pages:create-entry",
            "5474e5c8f11f31f7ead5dab4715cbdc857f0022d88525f90dbf6cad67b8a6ab0",
        ),
        (
            "rm_system_pages:create-return",
            "28da064fb993896c4f810fd4284f7f11ba354212f960d0853f6acc91e119a529",
        ),
        (
            "rm_system_pages:destroy-entry",
            "1d8072973b10cdb5208d51f38112aa2f6497fd3abc57444115b97550fdfc22cb",
        ),
        (
            "rm_system_pages:destroy-return",
            "bd8f9c5736a4f99d0d3b331be7adfd347cfcf1dee5a0aa330ecec177c260ed08",
        ),
        ("rm_dma:create-entry", "fe83bcf2db6d6f9fa332b93b55386013e3ee7765d1db646dc529a3b5b7eef345"),
        (
            "rm_dma:create-return",
            "a259871c444a9e52f243d0b79827fceda398b1f68066edded44356199392e86f",
        ),
        (
            "rm_dma:destroy-entry",
            "8ad8e2f6f53ee83d73795b4331ec31eb236812a4745cb098f2b14010aa6ff007",
        ),
        (
            "rm_dma:destroy-return",
            "80f01293543d8833e7e5a35e0e50bccce007a964a781ad552f31f1b5f595cd96",
        ),
        (
            "rm_dmabuf_import:create-entry",
            "a2ef28d196d5ee19d1c7a01066014b36a1039aa6db746055c5f36e0083924319",
        ),
        (
            "rm_dmabuf_import:create-return",
            "285d2aea671e68025af208d87de9662b1fc1294ac3a594dc0b83ad584565035d",
        ),
        (
            "rm_dmabuf_import:destroy-entry",
            "04b5a3ac3fb57d02245e7e0b2ece61b68f232c60816cedb437ef8ff7b4dd56a4",
        ),
        (
            "rm_dmabuf_import:destroy-return",
            "bd8f9c5736a4f99d0d3b331be7adfd347cfcf1dee5a0aa330ecec177c260ed08",
        ),
    ],
)
def test_existing_V4_resource_bytecodes_match_baseline_b25aa16(mode_kind, expected_SHA):
    import hashlib

    mode, kind = mode_kind.split(":")
    raw = target.instructions(
        17,
        18,
        19,
        77,
        4,
        kind,
        rm=True,
        **{mode: True},
        rm_resource_generation=(21, 19, 23),
        rm_page_backings=(24, 25) if mode == "rm_dma" else None,
    )
    assert hashlib.sha256(raw).hexdigest() == expected_SHA


@pytest.mark.parametrize(
    "fault", ["none", "foreign-type", "callback", "group", "level", "not-started", "closed"]
)
def test_constructor_rejects_foreign_import_before_native_resources(fault):
    def current():
        pass

    imported = object.__new__(graph._Import)
    imported.current, imported.group_id, imported.level = current, 77, 4
    imported.started, imported.closed = True, False
    if fault == "none":
        imported = None
    elif fault == "foreign-type":
        imported = object()
    elif fault == "callback":
        imported.current = lambda: None
    elif fault == "group":
        imported.group_id = 78
    elif fault == "level":
        imported.level = 5
    elif fault == "not-started":
        imported.started = False
    else:
        imported.closed = True
    with pytest.raises(ValueError):
        graph._SGT(current, 77, 4, imported=imported)


@pytest.mark.parametrize("fail_at", [None, 1, 2])
def test_composite_orders_original_import_before_registration_and_closes_partial(
    monkeypatch, fail_at
):
    events, traces = [], []

    class Fake:
        def __init__(self, current, group, level, *, thread_bound, imported):
            self.closed = False
            self.index = len(traces) + 1
            assert (group, level, thread_bound) == (77, 4, True)
            assert imported is traces[0] if self.index == 2 else imported is None
            traces.append(self)

        def __enter__(self):
            events.append(("start", self.index))
            if self.index == fail_at:
                raise OSError("TEST partial setup")
            return self

        def close(self):
            if not self.closed:
                self.closed = True
                events.append(("close", self.index))

        def __exit__(self, *_):
            self.close()

    for name in ("_Import", "_SGT"):
        monkeypatch.setattr(m, name, type(name, (Fake,), {}))
    trace = m.RMImportedSGTGraphTrace(lambda: None, 77, 4, thread_bound=True)
    if fail_at is None:
        with trace:
            assert trace.trace_pins == tuple(traces)
    else:
        with pytest.raises(OSError):
            trace.__enter__()
        assert trace.failed
    assert trace.closed and all(t.closed for t in traces)
    assert [i for action, i in events if action == "close"] == list(range(len(traces), 0, -1))
    with pytest.raises(ValueError):
        trace.__enter__()


def test_one_original_import_can_back_many_registrations_and_old_generations_remain():
    values = snapshots()
    counters, rows, latest = values[1]
    counters = dict(
        counters,
        captured_blocks=2,
        created_entries=2,
        created_returns=2,
        destroy_entries=2,
        destroy_returns=2,
    )
    rows = dict(rows)
    rows[2] = (0x6001, 33, 27, *rows[1][3:])
    report = m.assemble([values[0], (counters, rows, {**latest, 0x6001: 2})])
    assert report["prospective_import_SGT_edges"] == 2
    assert report["positive_unregister_and_import_release"] == 2
    assert report["resources"][0]["positive_free_returns"] == 1
    wire.advances(m.assemble(values), report)
    with pytest.raises(ValueError):
        wire.advances(report, m.assemble(values))


@pytest.mark.parametrize("field", wire.COUNTS.split())
@pytest.mark.parametrize("value", [True, -1, 1025])
def test_wire_rejects_noncounts_and_out_of_bounds(field, value):
    report = m.assemble(snapshots())
    report[field] = value
    with pytest.raises(ValueError):
        wire.validate(report)
