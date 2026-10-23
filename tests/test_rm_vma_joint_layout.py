"""Synthetic builtin BTF declarations; no actual attach or physical evidence."""

import io
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_rm_export_private as btf
from gpu_platform_agent import runtime_rm_vma_layout as m
from test_rm_vma_layout import declaration


def joint_declaration(fault=None):
    original = declaration()
    _, _, _, _, _, size, _, _ = struct.unpack_from("<HBBIIIII", original)
    types = bytearray(original[24 : 24 + size])
    strings = bytearray(original[24 + size :])
    rows = [
        ["", 13, 12, [("vma", 12)]],
        ["vm_area_dup", 12, 13, []],
        ["", 13, 0, [("vma", 12)]],
        ["vm_area_free", 12, 15, []],
    ]
    if fault == "dup-return":
        rows[0][2] = 9
    elif fault == "free-return":
        rows[2][2] = 12
    elif fault == "parameter":
        rows[2][3] = [("vma", 9)]
    elif fault == "varargs":
        rows[0][3].append(("", 0))
    elif fault == "missing":
        rows[3][0] = "other"
    elif fault == "duplicate":
        rows.append(rows[3])
    elif fault == "not-function":
        rows[1][1] = 8
    elif fault == "not-prototype":
        rows[1][2] = 12
    elif fault == "named-prototype":
        rows[0][0] = "unexpected"

    def name(value):
        result = len(strings)
        strings.extend(value.encode() + b"\0")
        return result

    for label, kind, target, parameters in rows:
        types.extend(struct.pack("<III", name(label), kind << 24 | len(parameters), target))
        for label, typ in parameters:
            types.extend(struct.pack("<II", name(label), typ))
    return bytes(
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(types), len(types), len(strings))
        + types
        + strings
    )


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "dup-return",
        "free-return",
        "parameter",
        "varargs",
        "missing",
        "duplicate",
        "not-function",
        "not-prototype",
        "named-prototype",
    ],
)
def test_joint_requires_both_exact_builtin_function_prototypes(fault):
    raw = joint_declaration(fault)
    # The old mode never gains a new requirement or silently changes its ABI.
    assert btf._layout(raw, vma_identity=True) == m.LAYOUT
    if fault is None:
        assert btf._layout(raw, vma_identity=True, vma_joint=True) == m.LAYOUT
    else:
        with pytest.raises(ValueError):
            btf._layout(raw, vma_identity=True, vma_joint=True)


@pytest.mark.parametrize(
    "kwargs", [dict(vma_joint=True), dict(vma_joint=1), dict(vma_identity=True, vma_joint=None)]
)
def test_invalid_joint_selection_fails_before_IO(monkeypatch, kwargs):
    monkeypatch.setattr(btf.os, "open", lambda *a, **k: pytest.fail("invalid mode IO"))
    with pytest.raises(ValueError):
        btf._public_layout(lambda: None, **kwargs)
    with pytest.raises(ValueError):
        btf._layout(joint_declaration(), **kwargs)


@pytest.mark.parametrize(
    "fault", [None, "missing", "module", "duplicate", "BTF", "current", "build-drift"]
)
def test_joint_precondition_requires_core_symbols_and_current_original_build(monkeypatch, fault):
    events = []

    def compiled(current):
        events.append("build")
        return 2 if fault == "build-drift" and events.count("build") == 2 else 1

    def layout(current, **kwargs):
        assert kwargs == dict(vma_identity=True, vma_joint=True)
        events.append("BTF")
        return () if fault == "BTF" else m.LAYOUT

    def functions(path):
        events.append("symbols")
        text = "".join(f"{name} [nvidia]\n" for name in m.SYMBOLS)
        text += "vm_area_dup\n"
        if fault != "missing":
            text += "vm_area_free [nvidia]\n" if fault == "module" else "vm_area_free\n"
        if fault == "duplicate":
            text += "vm_area_dup\n"
        return io.StringIO(text)

    def current():
        events.append("current")
        if fault == "current":
            raise ValueError("TEST lost holder")

    monkeypatch.setattr(m, "_compiled_profile", compiled)
    monkeypatch.setattr(m, "_public_layout", layout)
    monkeypatch.setattr(m.Path, "open", functions)
    if fault is None:
        assert m.public_layout(current, joint=True) == m.LAYOUT
        assert events == ["build", "BTF", "symbols", "current", "build"]
    else:
        with pytest.raises(ValueError):
            m.public_layout(current, joint=True)
        if fault == "BTF":
            assert events == ["build", "BTF"]


def test_joint_layout_never_reuses_a_previous_reader_result():
    raw = joint_declaration()
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = tuple(
            pool.map(lambda _: btf._layout(raw, vma_identity=True, vma_joint=True), range(4))
        )
    assert values == (m.LAYOUT,) * 4
    with pytest.raises(ValueError):
        btf._layout(joint_declaration("free-return"), vma_identity=True, vma_joint=True)
