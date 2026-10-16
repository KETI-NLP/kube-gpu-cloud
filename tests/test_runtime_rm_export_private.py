"""CPU/TEST opaque public exporter ABI and owned generation maps, not GPU proof."""

import copy
from io import StringIO

import pytest
import test_runtime_rm_resource_graph as prior
import test_runtime_target_driver_trace as bytecode
from gpu_platform_agent import runtime_rm_export_private as m
from gpu_platform_agent import runtime_rm_resource_graph as graph
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_evidence import runtime_rm_export_private as wire

OPS = 0xFFFF000012340000


class VM(prior.VM):
    def __init__(self):
        super().__init__("rm_system_pages")
        self.public_read_addresses = set()

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            77,
            4,
            kind,
            rm=True,
            rm_exported_private=True,
            rm_export_ops=OPS,
            rm_resource_generation=(21, 19, 23),
        )

    def enter(self, private=0x6000, *, tid=41, group=77, ops=OPS, info=0x5000):
        self.put(info + 16, ops)
        self.put(info + 48, private)
        self.public_read_addresses.update((info + 16, info + 48))
        self.event("create-entry", tid=tid, group=group, arguments=(info,))

    def allocate(self, private=0x6000, *, tid=41, group=77, ops=OPS, result=0xFFFF000088000000):
        self.enter(private, tid=tid, group=group, ops=ops)
        self.event("create-return", tid=tid, group=group, status=result)

    def release(self, private=0x6000, *, tid=100):
        self.event("destroy-entry", pid=99, tid=tid, group=999, arguments=(private,))
        self.event("destroy-return", pid=99, tid=tid, group=999)


def test_success_is_original_public_priv_not_return_buffer_or_later_info():
    v = VM()
    v.enter()
    v.put(0x5030, 0xDEAD)
    v.event("create-return", status=0xFFFF000088000000)
    assert v.history(1) == (0x6000, 17, 3, 0, 0, 0, 0, 0, 0)
    v.release(0xDEAD)  # Changed caller info and returned buffer are NOT adopted.
    assert v.history(1)[2] == 3
    v.release()
    assert v.history(1)[2] == 27 and v.counts[:5] == [1, 1, 1, 1, 0]


@pytest.mark.parametrize("ops,group", [(OPS + 8, 77), (0, 77), (OPS, 78)])
def test_foreign_ops_or_cgroup_is_not_selected(ops, group):
    v = VM()
    v.allocate(ops=ops, group=group)
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5


@pytest.mark.parametrize("result", [0, 2**64 - 1, 2**64 - 12, 2**64 - 4095])
def test_NULL_and_ERR_PTR_are_not_successful_export_or_NV_STATUS(result):
    v = VM()
    v.allocate(result=result)
    assert not v.objects and v.counts[4] == 1


@pytest.mark.parametrize("fault", ["null-private", "read", "threads-full", "objects-full", "limit"])
def test_incomplete_public_input_or_publication_rejects_without_history_erasure(fault):
    v = VM()
    v.read_error = fault == "read"
    v.full = fault == "threads-full"
    v.object_full = fault == "objects-full"
    if fault == "limit":
        v.put(0xF000, 1024)
    v.allocate(0 if fault == "null-private" else 0x6000)
    assert v.counts[4] > 0 and not v.objects


def test_callback_return_process_exit_and_FD_absence_are_not_private_free_events():
    v = VM()
    v.allocate()
    # No kfree event: an early-return nv_dma_buf_release, exporter death or FD
    # close cannot advance this generation. A peer may still hold the export.
    assert v.history(1)[2] == 3 and v.counts[2:4] == [0, 0]
    v.event("destroy-entry", pid=99, tid=100, group=999, arguments=(0x6000,))
    assert v.history(1)[2] == 11 and v.counts[3] == 0
    v.event("destroy-return", pid=99, tid=100, group=999)
    assert v.history(1)[2] == 27


@pytest.mark.parametrize("phase", [1, 2])
def test_live_or_free_inflight_reuse_cannot_replace_original_generation(phase):
    v = VM()
    v.allocate()
    if phase == 2:
        v.event("destroy-entry", pid=99, tid=100, group=999, arguments=(0x6000,))
    old = v.get(v.objects[0x6000])
    v.allocate(tid=42)
    assert v.get(v.objects[0x6000]) == old and v.counts[4] == 1
    assert v.history(2)[2] == 1


def test_reuse_preserves_old_history_and_stale_free_cannot_retire_new_generation():
    v = VM()
    v.allocate()
    v.event("destroy-entry", pid=99, tid=100, arguments=(0x6000,))
    frame = v.threads[99 << 32 | 100]
    v.event("destroy-return", pid=99, tid=100)
    old = v.history(1)
    v.allocate(tid=42)
    v.threads[99 << 32 | 100] = frame
    v.event("destroy-return", pid=99, tid=100)
    assert v.get(v.objects[0x6000]) == 33 and v.history(1) == old
    assert v.history(2)[2] == 3 and v.counts[4] == 1


def test_interleaved_threads_and_peer_thread_free_keep_exact_private_identity():
    v = VM()
    v.enter(0x6000, tid=41)
    v.enter(0x7000, tid=42, info=0x5100)
    for tid in (42, 41):
        v.event("create-return", tid=tid, status=0xFFFF000088000000 + tid * 16)
    for private in (0x6000, 0x7000):
        v.release(private)
    assert v.counts[:5] == [2, 2, 2, 2, 0] and not v.threads


def test_preexisting_private_is_not_adopted_by_new_observer():
    v = VM()
    v.release()
    assert not v.objects and v.counts[:5] == [0] * 5


def test_generation_CAS_loser_preserves_concurrent_winner_and_failed_history():
    v = VM()
    v.allocate()
    v.release()
    master = v.objects[0x6000]

    def concurrent(address, offset):
        if address == master and offset == 0 and v.get(master) == 19:
            v.put(master, 49)

    v.before_atomic = concurrent
    v.allocate(tid=42)
    assert v.get(master) == 49 and v.history(2)[2] == 1 and v.counts[4] == 1


def test_nested_selected_export_is_not_shared_thread_frame_or_new_generation():
    v = VM()
    v.enter()
    v.enter(0x7000)
    assert v.counts[4] == 1 and not v.objects


@pytest.mark.parametrize("fault", ["count", "pending", "positive", "reused", "unknown"])
def test_wire_rejects_incomplete_or_impossible_counts_and_unknown_fields(fault):
    value, _ = reader()
    result = value.sample()
    key = {
        "count": "created_entries",
        "pending": "pending_private_generations",
        "positive": "positive_same_generation_private_free_returns",
        "reused": "reused_generations",
        "unknown": "GPU_return",
    }[fault]
    result[key] = 2
    with pytest.raises(ValueError):
        wire.validate(result)


def test_wire_rejects_decreasing_history_but_allows_pending_to_fall_on_free():
    value, _ = reader()
    terminal = value.sample()
    before = terminal | {
        "destroy_entries": 0,
        "destroy_returns": 0,
        "positive_same_generation_private_free_returns": 0,
        "pending_private_generations": 1,
    }
    wire.advances(before, terminal)
    with pytest.raises(ValueError):
        wire.advances(terminal, before)


@pytest.mark.parametrize("bad", [None, True, 0, -1, 2**32 - 1, 2**64, "ops"])
def test_explicit_mode_requires_valid_original_opaque_ops_identity(bad):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_exported_private=True,
            rm_export_ops=bad,
            rm_resource_generation=(21, 19, 23),
        )


@pytest.mark.parametrize(
    "flag",
    [
        "rm_system_pages",
        "rm_dma",
        "rm_rwlock",
        "all_rm_blocks",
        "rm_imported_sgt",
        "rm_dmabuf_import",
    ],
)
def test_export_mode_cannot_alias_or_mix_existing_capture_profiles(flag):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_exported_private=True,
            rm_export_ops=OPS,
            rm_resource_generation=(21, 19, 23),
            **{flag: True},
        )


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_bytecode_is_structurally_reachable_and_no_jump_into_immediate_tail(monkeypatch, kind):
    compiler = target.instructions
    monkeypatch.setattr(
        bytecode.m,
        "instructions",
        lambda *args, **kw: compiler(
            *args,
            **kw,
            rm_exported_private=True,
            rm_export_ops=OPS,
            rm_resource_generation=(21, 19, 23),
        ),
    )
    bytecode.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def reader():
    value, state = prior.reader("rm_system_pages")
    value.__class__ = graph._Export
    value.failed = False
    value.coverage = lambda: [dict(kind="TEST original zero-miss coverage")]
    return value, state


def test_public_report_contains_counts_only_and_no_resource_return_authority():
    value, _ = reader()
    result = value.sample()
    assert result["positive_same_generation_private_free_returns"] == 1
    assert all(result[key] is False for key in wire.FALSE.split())
    assert not any(key in str(result) for key in ("0x6000", "pointer", "stamp", "ops_identity"))
    wire.advances(result, copy.deepcopy(result))


@pytest.mark.parametrize(
    "fault", ["read-error", "history-race", "coverage-race", "identity", "hidden-kind"]
)
def test_unknown_or_changed_history_latches_failure_after_ports_are_repaired(fault):
    value, state = reader()
    if fault == "read-error":
        state.raw[6] = 1
    elif fault == "identity":
        state.rows[1][0] = 0xDEAD
    elif fault == "hidden-kind":
        state.rows[1][7] = 1
    elif fault == "coverage-race":
        calls = iter([[1], [2]])
        value.coverage = lambda: next(calls)
    else:
        original = value._history
        count = []

        def changed():
            count.append(True)
            result = copy.deepcopy(original())
            if len(count) == 2:
                result[0]["TEST late observation"] = True
            return result

        value._history = changed
    with pytest.raises(ValueError):
        value.sample()
    assert value.failed
    with pytest.raises(ValueError):
        graph._Export._fresh(value)


@pytest.mark.parametrize("field", wire.FALSE.split())
def test_wire_can_never_assert_backing_whole_target_physical_or_accounting_authority(field):
    value, _ = reader()
    result = value.sample()
    result[field] = True
    with pytest.raises(ValueError):
        wire.validate(result)


def native(monkeypatch, *, fail_at=None, fault=None):
    value, state = prior.native(monkeypatch, graph._Export, fail_at=fail_at, fault=fault)
    value.export_ops, value.failed, value.KERNEL_MODULE = OPS, False, ""
    value.scope_pin = value._scope()
    original = bytecode.original_tests.m

    class Path(original.Path):
        def open(self):
            suffix = " [nvidia]" if fault == "wrong-module" else ""
            return StringIO(
                ""
                if fault == "notrace"
                else "".join(name[:-1].decode() + suffix + "\n" for name in graph._Export.FUNCTIONS)
            )

    monkeypatch.setattr(original, "Path", Path)
    return value, state


def test_core_kernel_exact_hooks_original_maps_zero_miss_and_owned_close(monkeypatch):
    value, state = native(monkeypatch)
    with value:
        assert len(value.coverage()) == 4 and len(state["shapes"]) == 5
    assert len(value.fds) == 17 and state["closed"] == list(reversed(value.fds))
    with pytest.raises(ValueError):
        value.__enter__()


@pytest.mark.parametrize("step", range(1, 31))
def test_every_partial_native_setup_failure_closes_only_original_FDs(monkeypatch, step):
    value, state = native(monkeypatch, fail_at=step)
    with pytest.raises(OSError):
        value.__enter__()
    assert state["closed"] == list(reversed(value.fds))


@pytest.mark.parametrize(
    "fault", ["wrong-module", "notrace", "probe-miss", "recursion", "cookie", "foreign-prog"]
)
def test_foreign_missing_or_missed_hook_never_becomes_complete(monkeypatch, fault):
    value, state = native(monkeypatch, fault=fault)
    with pytest.raises(ValueError):
        with value:
            value.coverage()
    assert state["closed"] == list(reversed(value.fds))


@pytest.mark.parametrize(
    "fault", ["missing", "alias", "two-addresses", "wrong-kind", "module-race"]
)
def test_factory_cannot_guess_or_adopt_exporter_ops_or_changed_module(monkeypatch, fault):
    monkeypatch.setattr(m, "_compiled_profile", lambda current: {"TEST": "build"})
    monkeypatch.setattr(m, "_public_layout", lambda current: (56, 16, 48))
    monkeypatch.setattr(
        m, "_text_base", lambda current: 99 if fault != "module-race" else next(bases)
    )
    bases = iter([99, 100])
    rows = [(OPS, (("r", "nv_dma_buf_ops"),))]
    if fault == "missing":
        rows = []
    elif fault == "alias":
        rows[0] = (OPS, (("r", "nv_dma_buf_ops"), ("r", "other_ops")))
    elif fault == "two-addresses":
        rows += [(OPS + 8, (("r", "nv_dma_buf_ops"),))]
    elif fault == "wrong-kind":
        rows[0] = (OPS, (("t", "nv_dma_buf_ops"),))
    monkeypatch.setattr(m, "_symbols", lambda current: rows)
    with pytest.raises(ValueError):
        m._ops(lambda: None)


def test_factory_preserves_current_module_and_public_layout_checks(monkeypatch):
    monkeypatch.setattr(m, "_compiled_profile", lambda current: {"TEST": "build"})
    monkeypatch.setattr(m, "_public_layout", lambda current: (56, 16, 48))
    monkeypatch.setattr(m, "_text_base", lambda current: 99)
    monkeypatch.setattr(
        m, "_symbols", lambda current: [(OPS, (("r", "$d.1"), ("r", "nv_dma_buf_ops")))]
    )

    def original():
        return None

    value = m.trace(original, 77, 4)
    assert value.export_ops == OPS and value.current() is None
    assert value.source_current is original
    monkeypatch.setattr(m, "_text_base", lambda current: 100)
    with pytest.raises(ValueError):
        value.current()


def test_original_export_source_current_is_in_immutable_native_scope(monkeypatch):
    value, state = native(monkeypatch)
    original = value.scope_pin
    value.source_current = lambda: None
    assert value._scope() != original
    with pytest.raises(ValueError):
        value._fresh()
    assert not state["closed"] and not value.fds


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("create-entry", "5fb54ce46a76c7ecfea9fdb1ec32f4bbb9213a71fe0286eb7c82d8df42aaa43d"),
        ("create-return", "ac932cf935f2a6660df9e72701afe058f561ad7f5722f7bd6649a2344d7bd152"),
        ("destroy-entry", "8ad8e2f6f53ee83d73795b4331ec31eb236812a4745cb098f2b14010aa6ff007"),
        ("destroy-return", "80f01293543d8833e7e5a35e0e50bccce007a964a781ad552f31f1b5f595cd96"),
    ],
)
def test_original_V5_DMA_bytecode_matches_independent_a5a59fb_baseline(kind, expected):
    import hashlib

    raw = target.instructions(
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
    assert hashlib.sha256(raw).hexdigest() == expected
