"""TEST helper67 frames/map data; symbols never confer physical authority."""

import hashlib
import struct
from io import StringIO

import pytest
import test_runtime_rm_os_block_sizes as sizes
import test_runtime_target_driver_trace as prior
from gpu_platform_agent import runtime_rm_os_block_callers as m
from gpu_platform_agent import runtime_target_driver_trace as target


class VM(sizes.VM):
    THREAD_BYTES = 96
    OBJECT_BYTES = 88

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            77,
            4,
            kind,
            rm=True,
            all_rm_blocks=True,
            rm_block_sizes=True,
            rm_block_callers=True,
        )


@pytest.mark.parametrize("frames", [[0x9000], [0x9000, 0x9100], list(range(0x9000, 0x9008))])
def test_entry_frames_are_bound_to_exact_success_output_not_return_registers(frames):
    v = VM()
    v.stack_frames = frames
    v.put(0x5000, 0x6000)
    v.event("create-entry", size=40)
    v.stack_frames = [0xDEAD]
    v.event("create-return")
    a = v.objects[0x6000]
    assert (v.get(a), v.get(a + 8), v.get(a + 16)) == (1, 40, len(frames) * 8)
    assert [v.get(a + 24 + i * 8) for i in range(8)] == frames + [0] * (8 - len(frames))
    v.event("destroy-entry", pid=99, tid=100, group=999)
    assert v.get(a) == 2
    v.event("destroy-return", pid=99, tid=100, group=999)
    assert not v.objects and not v.threads and v.counts[:5] == [1, 1, 1, 1, 0]


@pytest.mark.parametrize("fault", ["empty", "error", "nested", "ABA", "full", "status"])
def test_helper_or_capture_failure_latches_error_without_adoption(fault):
    v = VM()
    v.stack_frames = [] if fault == "empty" else [0x9000]
    v.stack_error = fault == "error"
    v.full = fault == "full"
    v.put(0x5000, 0x6000)
    v.event("create-entry", size=40)
    if fault == "nested":
        v.event("create-entry", size=40)
    v.event("create-return", status=1 if fault == "status" else 0)
    if fault == "ABA":
        v.event("destroy-entry", tid=100)
        v.allocate(0x6000, 40, tid=42)
    assert v.counts[4] > 0


def test_interleaved_creation_frames_never_use_other_threads_stack():
    v = VM()
    for i in range(2):
        v.stack_frames = [0x9000 + i]
        v.event("create-entry", size=40, tid=41 + i, output=0x5100 + i * 8)
    for i in reversed(range(2)):
        v.put(0x5100 + i * 8, 0x6100 + i * 8)
        v.event("create-return", tid=41 + i, output=0x5100 + i * 8)
    assert sorted(v.get(a + 24) for a in v.objects.values()) == [0x9000, 0x9001]
    for k in list(v.objects):
        v.free(k)
    assert v.counts[:5] == [2, 2, 2, 2, 0]


@pytest.mark.parametrize(
    "missing", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_missing_hook_never_becomes_complete(missing):
    v = VM()
    v.put(0x5000, 0x6000)
    for event in ("create-entry", "create-return", "destroy-entry", "destroy-return"):
        if event != missing:
            v.event(event, size=40)
    assert v.counts[:5] != [1, 1, 1, 1, 0]


def test_previous_size_mode_four_bytecode_hashes_unchanged():
    assert [
        hashlib.sha256(sizes.VM().instructions(k)).hexdigest()
        for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
    ] == [
        "3129169214f43382bd774e2a875bceab513657a9f5856425084ff72a81ab6147",
        "fdb07fd82bf90cf0e833d805e54ac4514011d357a7e9c19e73249d2be274097f",
        "0c03032ed8bf3a9b9503f299508c6306e24e31dddd4520d457527847a8be9e9c",
        "a2245b3756548c0cdd74b1f9ce9f328f09298dca9f4953aaf249aee4bf0a7bc9",
    ]


@pytest.mark.parametrize("flag", [None, 0, 1, "callers"])
def test_callers_requires_explicit_bool_and_sizes(flag):
    with pytest.raises(ValueError):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            all_rm_blocks=True,
            rm_block_sizes=True,
            rm_block_callers=flag,
        )


def test_callers_cannot_be_implicitly_enabled_without_size_mode():
    with pytest.raises(ValueError):
        target.instructions(
            17, 18, 19, 77, 4, "create-entry", rm=True, all_rm_blocks=True, rm_block_callers=True
        )


@pytest.mark.parametrize(
    "kind", ["create-entry", "create-return", "destroy-entry", "destroy-return"]
)
def test_new_cfg_no_unreachable_or_ldimm_tail_jump(monkeypatch, kind):
    original = target.instructions

    def caller(*a, **kw):
        return original(*a, **kw, all_rm_blocks=True, rm_block_sizes=True, rm_block_callers=True)

    monkeypatch.setattr(prior.m, "instructions", caller)
    prior.test_no_structurally_unreachable_instructions_or_jump_into_ldimm_tail(True, kind)


def native(monkeypatch, **kw):
    trace, state = prior.native_backend(monkeypatch, True, **kw)
    trace.__class__ = m.RMOSBlockCallerTrace
    trace.text_base = 0x9000
    monkeypatch.setattr(m, "_text_base", lambda current: 0x9000)
    trace.scope_pin = trace._scope()
    return trace, state


def test_same_fifteen_fds_single_use_and_cleanup(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        assert len(trace.coverage()) == 4
    assert trace.closed and len(trace.fds) == 15 and state["closed"] == list(reversed(trace.fds))
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fail_at", range(1, 29))
def test_partial_setup_closes_only_original_fds(monkeypatch, fail_at):
    trace, state = native(monkeypatch, fail_at=fail_at)
    with pytest.raises(OSError):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


def test_reload_same_build_at_different_module_anchor_denied(monkeypatch):
    trace, state = native(monkeypatch)
    with trace:
        monkeypatch.setattr(m, "_text_base", lambda current: 0xA000)
        with pytest.raises(ValueError):
            trace._fresh()
    assert trace.closed


SYMBOLS = (
    (0x1000, (("t", "first"),)),
    (0x1100, (("T", "second"), ("t", "second_alias"))),
    (0x1200, (("r", "data"),)),
    (0x1300, (("t", "last_no_end"),)),
)


def test_symbolization_uses_exact_interval_return_pc_and_preserves_aliases():
    assert m._names([0x1000, 0x1100, 0x1101, 0x1201, 0x2000], SYMBOLS) == (
        "nvidia:first",
        "nvidia:first",
        "nvidia:second|second_alias",
        "unresolved-module-symbol",
        "outside-reviewed-module",
    )


def test_ARM_mapping_markers_never_become_function_names():
    symbols = (
        (0x1000, (("t", "$x"), ("t", "function"))),
        (0x1100, (("t", "$x.12"),)),
        (0x1200, (("r", "$d"),)),
    )
    assert m._names([0x1001, 0x1102], symbols) == ("nvidia:function", "unresolved-module-symbol")


@pytest.mark.parametrize("length", [0, 1, 7, 9, 65, 2**64 - 1])
def test_invalid_helper_length_denied_before_any_address_output(length):
    trace = object.__new__(m.RMOSBlockCallerTrace)
    trace.symbols = SYMBOLS
    with pytest.raises(ValueError):
        trace._decode(struct.pack("=QQQ8Q", 1, 40, length, *([0x1001] * 8)))


def test_only_names_not_addresses_leave_decoder_and_no_authority():
    trace = object.__new__(m.RMOSBlockCallerTrace)
    trace.symbols = SYMBOLS
    assert trace._decode(struct.pack("=QQQ8Q", 1, 40, 16, 0x1001, 0x1102, 0, 0, 0, 0, 0, 0)) == (
        1,
        40,
        ("nvidia:first", "nvidia:second|second_alias"),
    )
    result = trace._extra_fields(("nvidia:first",))
    assert result == dict(call_chain=["nvidia:first"], call_chain_complete=False)


@pytest.mark.parametrize("value", ["0x1000", "0x0", "0x10000000000000000", "invalid"])
def test_module_text_anchor_is_private_bounded_and_nonzero(monkeypatch, value):
    checks = []
    monkeypatch.setattr(m, "_loaded_profile", lambda current: checks.append(current()))
    monkeypatch.setattr(m, "Path", lambda path: type("P", (), {"read_text": lambda self: value})())
    if value == "0x1000":
        assert m._text_base(lambda: None) == 0x1000 and len(checks) == 2
    else:
        with pytest.raises(ValueError):
            m._text_base(lambda: None)


@pytest.mark.parametrize("changed", [False, True])
def test_symbol_table_build_requires_same_original_module_anchor(monkeypatch, changed):
    calls = []
    monkeypatch.setattr(m.RMOSBlockSizeTrace, "__init__", lambda *a: calls.append("init"))
    values = iter([0x1000, 0x2000 if changed else 0x1000])
    monkeypatch.setattr(m, "_text_base", lambda current: next(values))
    monkeypatch.setattr(m, "_symbols", lambda current: SYMBOLS)
    if changed:
        with pytest.raises(ValueError):
            m.RMOSBlockCallerTrace(lambda: None, 77, 4)
    else:
        assert m.RMOSBlockCallerTrace(lambda: None, 77, 4).symbols == SYMBOLS
    assert calls == ["init"]


def test_caller_sample_profile_cannot_be_resource_or_return_authority(monkeypatch):
    trace = object.__new__(m.RMOSBlockCallerTrace)
    trace.current = lambda: None
    monkeypatch.setattr(m, "_loaded_profile", lambda current: current())
    monkeypatch.setattr(
        m.RMOSBlockSizeTrace,
        "sample",
        lambda self: dict(physical_release_verified=False, accounting_or_execution_authority=False),
    )
    result = trace.sample()
    assert result["profile"] == "runtime-target-rm-os-block-callers/v1"
    assert result["call_chain_is_resource_identity_or_return_authority"] is False
    assert (
        result["physical_release_verified"] is result["accounting_or_execution_authority"] is False
    )


@pytest.mark.parametrize("frames", [[0, 0, 0, 0, 0, 0, 0, 0], [0x1001, 0xDEAD, 0, 0, 0, 0, 0, 0]])
def test_missing_or_nonzero_unused_frame_denied(frames):
    trace = object.__new__(m.RMOSBlockCallerTrace)
    trace.symbols = SYMBOLS
    with pytest.raises(ValueError):
        trace._decode(struct.pack("=QQQ8Q", 1, 40, 8, *frames))


@pytest.mark.parametrize(
    "raw,valid",
    [
        ("1000 t first [nvidia]\n1100 T end [nvidia]\n", True),
        ("0000 t hidden [nvidia]\n", False),
        ("1000 t other [other]\n", False),
        ("1000 t $x [nvidia]\n1100 r $d.1 [nvidia]\n", True),
    ],
)
def test_kallsyms_exact_reviewed_module_and_hidden_addresses_rejected(monkeypatch, raw, valid):
    monkeypatch.setattr(m, "_loaded_profile", lambda current: current())
    monkeypatch.setattr(
        m, "Path", lambda path: type("P", (), {"open": lambda self: StringIO(raw)})()
    )
    if valid and "$" in raw:
        assert m._symbols(lambda: None) == ((0x1000, (("t", "$x"),)), (0x1100, (("r", "$d.1"),)))
    elif valid:
        assert m._symbols(lambda: None) == ((0x1000, (("t", "first"),)), (0x1100, (("T", "end"),)))
    else:
        with pytest.raises(ValueError):
            m._symbols(lambda: None)


@pytest.mark.parametrize("name", [".L14472\x021", "invalid/name", "unsafe\x02suffix", "x" * 257])
def test_non_function_or_unsupported_symbol_keeps_boundary_but_never_name(monkeypatch, name):
    raw = "1000 t " + name + " [nvidia]\n1100 t end [nvidia]\n"
    monkeypatch.setattr(m, "_loaded_profile", lambda current: current())
    monkeypatch.setattr(
        m, "Path", lambda path: type("P", (), {"open": lambda self: StringIO(raw)})()
    )
    symbols = m._symbols(lambda: None)
    assert symbols[0] == (0x1000, (("t", ""),))
    assert m._names([0x1001], symbols) == ("unresolved-module-symbol",)
