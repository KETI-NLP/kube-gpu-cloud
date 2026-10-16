"""CPU/TEST original import/SGT/DMA generations, never GPU authority."""

import copy
import hashlib
from types import SimpleNamespace

import pytest
import test_runtime_rm_imported_sgt as sgt_tests
import test_runtime_rm_resource_graph as prior
import test_runtime_target_driver_trace as trace_tests
from gpu_platform_agent import runtime_rm_imported_resource_graph as m
from gpu_platform_agent import runtime_rm_resource_graph as traces
from gpu_platform_agent import runtime_rm_resource_report as legacy
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_evidence import runtime_rm_imported_resource_graph as wire


class VM(prior.VM):
    def __init__(self):
        super().__init__("rm_dma")
        self.linked_tables[26] = ({}, 8)

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            77,
            4,
            kind,
            rm=True,
            rm_dma=True,
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25),
            rm_sgt_backing=26,
        )


def test_original_SGT_generation_captured_before_DMA_and_positive_unmap():
    v = VM()
    v.backing(3, 49)
    v.allocate()
    assert v.history(1)[5:8] == (0xA000, 49, 3)
    v.release()
    v.backing(3, 65)
    assert v.history(1)[5:8] == (0xA000, 49, 3) and v.history(1)[2] == 27


@pytest.mark.parametrize("phase", [0, 2, 3])
def test_preexisting_or_nonlive_registration_stays_unknown(phase):
    v = VM()
    if phase:
        v.backing(3, 16 + phase)
    v.allocate()
    assert v.history(1)[6:8] == (0, 0) and v.counts[4] == 0


@pytest.mark.parametrize(
    "change", ["later", "unregister-entry", "unregister-return", "reuse", "missing"]
)
def test_registration_generation_change_during_mapping_cannot_join_later_identity(change):
    v = VM()
    if change != "later":
        v.backing(3, 17)
    v.put(0x5000, 0xA000)
    v.event("create-entry", arguments=(0x8000, 4, 0x9000, 0, 0, 0x5000))
    if change == "missing":
        v.linked_tables[26][0].clear()
    else:
        v.backing(
            3, {"later": 17, "unregister-entry": 18, "unregister-return": 19, "reuse": 33}[change]
        )
    v.put(0x5000, 0x6000)
    v.event("create-return")
    if change == "later":
        assert v.history(1)[6:8] == (0, 0) and v.counts[4] == 0
    else:
        assert not v.objects and v.counts[4] == 1


@pytest.mark.parametrize("page_kind", [1, 2])
def test_page_and_registration_ambiguity_rejects_not_prefers_new_kind(page_kind):
    v = VM()
    v.backing(page_kind, 17)
    v.backing(3, 17)
    v.allocate()
    assert not v.objects and v.counts[4] == 1


@pytest.mark.parametrize("bad", [True, -1, 2**31, 17, 18, 19, 21, 23, 24, 25, (26,)])
def test_SGT_master_must_be_original_distinct_map_port(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_dma=True,
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25),
            rm_sgt_backing=bad,
        )


@pytest.mark.parametrize("mode", ["rm_system_pages", "rm_dmabuf_import", "rm_imported_sgt"])
def test_third_backing_is_not_accepted_by_unrelated_mode(mode):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            **{mode: True},
            rm_resource_generation=(21, 19, 23),
            rm_import_backing=24 if mode == "rm_imported_sgt" else None,
            rm_sgt_backing=26,
        )


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_explicit_five_resource_bytecode_has_closed_reachable_CFG(monkeypatch, kind):
    original = target.instructions
    monkeypatch.setattr(
        trace_tests.m,
        "instructions",
        lambda *a, **kw: original(
            *a,
            **kw,
            rm_dma=True,
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25),
            rm_sgt_backing=26,
        ),
    )
    trace_tests.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def snapshots(*, unresolved_DMA=False, unresolved_import=False):
    system, state = prior.reader("rm_system_pages")
    state.rows.clear()
    state.master.clear()
    state.count = 0
    state.raw = [0] * 8
    empty = system._history()
    dma, ds = prior.reader("rm_dma")
    dma.registered = SimpleNamespace()
    ds.rows[1][5:8] = [0xA000, 0 if unresolved_DMA else 17, 0 if unresolved_DMA else 3]
    imported, ins = prior.reader("rm_dmabuf_import")
    ins.rows[1][0] = 0xB000
    ins.master = {0xB000: 19}
    registered, rs = sgt_tests.reader()
    rs.rows[1][0] = 0xA000
    rs.master = {0xA000: 19}
    rs.rows[1][5:8] = [0xB000, 0 if unresolved_import else 17, 0 if unresolved_import else 3]
    return [empty, copy.deepcopy(empty), dma._history(), imported._history(), registered._history()]


def test_complete_original_import_registration_mapping_chain_is_only_metadata():
    values = snapshots()
    report = m.assemble(values)
    assert report["prospective_SGT_DMA_edges"] == report["prospective_import_SGT_edges"] == 1
    assert report["positive_complete_import_SGT_DMA_chains"] == 1
    assert wire.tracked_drained(report)
    assert all(report[k] is False for k in wire.FALSE.split())
    assert "0xA000" not in str(report) and "0xB000" not in str(report)
    with pytest.raises(ValueError):
        legacy.assemble(values[:4])


@pytest.mark.parametrize("unknown", ["DMA", "import"])
def test_unknown_intermediate_never_turns_into_a_complete_chain(unknown):
    report = m.assemble(
        snapshots(unresolved_DMA=unknown == "DMA", unresolved_import=unknown == "import")
    )
    assert report["positive_complete_import_SGT_DMA_chains"] == 0
    assert (
        report[
            "unresolved_or_preexisting_DMA_inputs" if unknown == "DMA" else "unresolved_SGT_inputs"
        ]
        == 1
    )
    assert not report["physical_release_verified"] and not report["settlement_authorized"]


@pytest.mark.parametrize("stage", [2, 4])
@pytest.mark.parametrize("fault", ["missing", "address", "stamp"])
def test_missing_or_reused_middle_generation_cannot_be_late_joined(stage, fault):
    values = snapshots()
    if fault == "missing":
        values[4 if stage == 2 else 3][1].clear()
    else:
        rows = values[stage][1]
        row = list(rows[1])
        row[5 if fault == "address" else 6] += 16
        rows[1] = tuple(row)
    with pytest.raises(ValueError):
        m.assemble(values)


def test_Distinct_mapping_quantities_are_not_an_unproven_equal_size_gate():
    values = snapshots()
    rows = values[2][1]
    row = list(rows[1])
    row[4] = 2
    rows[1] = tuple(row)
    assert m.assemble(values)["positive_complete_import_SGT_DMA_chains"] == 1


@pytest.mark.parametrize("field", wire.FALSE.split())
def test_wire_never_grants_any_authority(field):
    report = m.assemble(snapshots())
    report[field] = True
    with pytest.raises(ValueError):
        wire.validate(report)


@pytest.mark.parametrize("field", wire.COUNTS.split())
@pytest.mark.parametrize("value", [True, -1, 1025])
def test_graph_counts_are_bounded_exact_integers(field, value):
    report = m.assemble(snapshots())
    report[field] = value
    with pytest.raises(ValueError):
        wire.validate(report)


def test_V4_decoder_refuses_new_DMA_kind_even_when_five_resource_mode_would_read_it():
    trace, state = prior.reader("rm_dma")
    state.rows[1][7] = 3
    with pytest.raises(ValueError):
        trace._history()
    trace.registered = SimpleNamespace()
    assert trace._history()[1][1][7] == 3


def native(monkeypatch, **kw):
    trace, state = prior.native(monkeypatch, traces._DMA, **kw)
    registered = object.__new__(traces._SGT)
    registered.current, registered.group_id, registered.level = trace.current, 77, 4
    registered.owner, registered.cpus, registered.started, registered.closed = (
        trace.owner,
        trace.cpus,
        True,
        False,
    )
    registered.objects_fd, registered._fresh = 26, lambda: None
    trace.registered = registered
    trace.scope_pin = trace._scope()
    return trace, state


def test_native_DMA_cross_map_keeps_original_SGT_port_and_closes_own_FDs(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("step", range(1, 31))
def test_native_partial_setup_preserves_original_dependency_and_closes_own_FDs(monkeypatch, step):
    trace, state = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        trace.__enter__()
    assert state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fail_at", [None, 1, 2, 3, 4, 5])
def test_five_node_setup_order_and_reverse_partial_cleanup(monkeypatch, fail_at):
    built = []
    events = []

    class Fake:
        def __init__(self, current, group, level, *, thread_bound, pages, imported, registered):
            self.index = len(built)
            self.closed = False
            built.append(self)
            assert pages == tuple(built[:2]) if self.index == 4 else pages is None
            assert imported is built[2] if self.index == 3 else imported is None
            assert registered is built[3] if self.index == 4 else registered is None

        def __enter__(self):
            if self.index + 1 == fail_at:
                raise OSError("TEST partial")
            return self

        def close(self):
            if not self.closed:
                self.closed = True
                events.append(self.index)

        def __exit__(self, *_):
            self.close()

    for name in ("_System", "_Contiguous", "_Import", "_SGT", "_DMA"):
        monkeypatch.setattr(m, name, type(name, (Fake,), {}))
    trace = m.RMImportedResourceGraphTrace(lambda: None, 77, 4)
    if fail_at is None:
        with trace:
            assert trace.traces == [built[i] for i in (0, 1, 4, 2, 3)]
    else:
        with pytest.raises(OSError):
            trace.__enter__()
        assert trace.failed
    assert all(t.closed for t in built) and events == list(reversed(range(len(built))))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("create-entry", "c4c711dfe3726d8693e3715e8992c373c285376d097820ea7212bf8f211483cf"),
        ("create-return", "87edeb92d3f9fa22f22068ab22bfc840bcc34597f8a3660e9255ffd8fc7a32ee"),
        ("destroy-entry", "fef821b2dcf32d4e47165bf0a24bd10a822c457b990861a6ed7379dcbf6aff25"),
        ("destroy-return", "bd8f9c5736a4f99d0d3b331be7adfd347cfcf1dee5a0aa330ecec177c260ed08"),
    ],
)
def test_existing_SGT_bytecode_matches_independently_generated_d32a566(kind, expected):
    raw = target.instructions(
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
    assert hashlib.sha256(raw).hexdigest() == expected


@pytest.mark.parametrize("fault", ["type", "current", "group", "level", "not-started", "closed"])
def test_DMA_constructor_rejects_foreign_or_inactive_original_registration(fault):
    def current():
        pass

    pages = tuple(object.__new__(cls) for cls in (traces._System, traces._Contiguous))
    for page in pages:
        page.current, page.group_id, page.level = current, 77, 4
        page.started, page.closed = True, False

    registered = object.__new__(traces._SGT)
    registered.current, registered.group_id, registered.level = current, 77, 4
    registered.started, registered.closed = True, False
    # Positive control: reach registration validation, not the earlier page gate.
    trace = traces._DMA(current, 77, 4, pages=pages, registered=registered)
    assert trace.registered is registered and not trace.started
    if fault == "type":
        registered = SimpleNamespace(**registered.__dict__)
    elif fault == "current":
        registered.current = lambda: None
    elif fault == "group":
        registered.group_id = 78
    elif fault == "level":
        registered.level = 3
    elif fault == "not-started":
        registered.started = False
    else:
        registered.closed = True
    with pytest.raises(ValueError):
        traces._DMA(current, 77, 4, pages=pages, registered=registered)
