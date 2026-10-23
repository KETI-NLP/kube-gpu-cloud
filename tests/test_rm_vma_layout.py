"""Synthetic public declarations/local FD ports, never kernel object fixtures."""

import io
import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_export_private as btf
from gpu_platform_agent import runtime_rm_vma_layout as m


def declaration(fault=None):
    # Original BTF type IDs may be forward references; no pinned ordinal IDs.
    rows = [
        ["", 2, 0, []],
        ["file", 4, 184, [["private_data", 1, 192]]],
        ["mm_struct", 4, 1536, []],
        ["", 2, 3, []],
        [
            "vm_area_struct",
            4,
            192,
            [
                ["vm_mm", 4, 128],
                ["vm_ops", 8, 576],
                ["vm_file", 9, 704],
                ["vm_private_data", 1, 768],
            ],
        ],
        ["vm_operations_struct", 4, 128, [["open", 11, 0], ["close", 11, 64]]],
        ["", 10, 6, []],
        ["", 2, 7, []],
        ["", 2, 2, []],
        ["", 13, 0, [["", 12]]],
        ["", 2, 10, []],
        ["", 2, 5, []],
    ]
    selected = {"file": 1, "mm_struct": 2, "vm_area_struct": 4, "vm_operations_struct": 5}
    if fault and fault.startswith(("missing:", "duplicate:", "size:", "flag:")):
        action, name = fault.split(":")
        row = rows[selected[name]]
        if action == "missing":
            row[0] = "other"
        elif action == "duplicate":
            rows.append(row)
        elif action == "size":
            row[2] += 8
    elif fault and fault.startswith(("offset:", "field:")):
        action, name = fault.split(":")
        row = next(row for row in rows if any(member[0] == name for member in row[3]))
        member = next(member for member in row[3] if member[0] == name)
        if action == "offset":
            member[2] += 8
        else:
            row[3].append(member)
    elif fault == "mm-pointer":
        rows[3][2] = 5
    elif fault == "file-pointer":
        rows[8][2] = 3
    elif fault == "private-pointer":
        rows[0][2] = 2
    elif fault == "ops-not-const":
        rows[7][2] = 6
    elif fault == "ops-const-cycle":
        rows[6][2] = 7
    elif fault == "named-pointer":
        rows[10][0] = "not-an-anonymous-pointer"
    elif fault == "callback-return":
        rows[9][2] = 1
    elif fault == "callback-parameter":
        rows[11][2] = 2
    elif fault == "callback-varargs":
        rows[9][3].append(["", 0])
    elif fault == "callback-not-prototype":
        rows[9][1] = 4
        rows[9][3] = []
    strings = bytearray(b"\0")

    def name(value):
        index = len(strings)
        strings.extend(value.encode() + b"\0")
        return index

    types = bytearray()
    for label, kind, amount, members in rows:
        flag = fault == "flag:" + label
        types.extend(
            struct.pack("<III", name(label), flag << 31 | kind << 24 | len(members), amount)
        )
        for member in members:
            fmt = "<III" if kind == 4 else "<II"
            types.extend(struct.pack(fmt, name(member[0]), *member[1:]))
    return (
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(types), len(types), len(strings))
        + types
        + strings
    )


def test_exact_public_VMA_fields_and_void_callbacks_are_not_private_allocation_offsets():
    assert btf._layout(bytes(declaration()), vma_identity=True) == m.LAYOUT
    assert m.LAYOUT == (192, 16, 72, 88, 96, 128, 0, 8, 184, 24)
    assert m.SYMBOLS == ("nvidia_mmap", "nvidia_vma_open", "nvidia_vma_release")
    assert "nv_alloc_release" not in m.SYMBOLS


@pytest.mark.parametrize(
    "fault",
    [
        *(
            f"{action}:{name}"
            for action in ("missing", "duplicate", "size", "flag")
            for name in ("file", "mm_struct", "vm_area_struct", "vm_operations_struct")
        ),
        *(
            f"{action}:{name}"
            for action in ("offset", "field")
            for name in (
                "private_data",
                "vm_mm",
                "vm_ops",
                "vm_file",
                "vm_private_data",
                "open",
                "close",
            )
        ),
        "mm-pointer",
        "file-pointer",
        "private-pointer",
        "ops-not-const",
        "ops-const-cycle",
        "named-pointer",
        "callback-return",
        "callback-parameter",
        "callback-varargs",
        "callback-not-prototype",
    ],
)
def test_nearby_or_missing_BTF_never_supplies_guessed_offsets_or_callback_types(fault):
    with pytest.raises(ValueError):
        btf._layout(bytes(declaration(fault)), vma_identity=True)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"vma_identity": 1},
        {"vma_identity": None},
        *(
            {"vma_identity": True, flag: True}
            for flag in ("file_identity", "task_identity", "unix_file_identity")
        ),
    ],
)
def test_invalid_layout_mode_rejected_before_any_kernel_read(monkeypatch, kwargs):
    monkeypatch.setattr(btf.os, "open", lambda *a, **k: pytest.fail("invalid mode reached IO"))
    with pytest.raises(ValueError):
        btf._public_layout(lambda: None, **kwargs)


@pytest.mark.parametrize("fault", [None, "before", "after", "identity", "writable", "malformed"])
def test_same_bounded_reader_rechecks_current_and_closes_owned_fd(tmp_path, monkeypatch, fault):
    path = tmp_path / "TEST-public-VMA-BTF"
    path.write_bytes(b"bad" if fault == "malformed" else declaration())
    path.chmod(0o600)
    real_open, real_stat = os.open, os.fstat
    opened, checks, stats = [], [], []

    def source(name, flags):
        assert name == "/sys/kernel/btf/vmlinux"
        assert flags == os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
        fd = real_open(path, flags)
        opened.append(fd)
        return fd

    def identity(fd):
        value = real_stat(fd)
        stats.append(True)
        return SimpleNamespace(
            st_dev=value.st_dev,
            st_ino=value.st_ino + (fault == "identity" and len(stats) == 2),
            st_uid=0,
            st_mode=value.st_mode | (0o020 if fault == "writable" else 0),
        )

    def current():
        checks.append(True)
        if fault == "before" or fault == "after" and len(checks) == 2:
            raise ValueError("TEST current lost")

    monkeypatch.setattr(btf.os, "open", source)
    monkeypatch.setattr(btf.os, "fstat", identity)
    if fault is None:
        assert btf._public_layout(current, vma_identity=True) == m.LAYOUT
        assert len(checks) == 2
    else:
        with pytest.raises(ValueError):
            btf._public_layout(current, vma_identity=True)
    assert len(opened) == (0 if fault == "before" else 1)
    for fd in opened:
        with pytest.raises(OSError):
            real_stat(fd)


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "compiled",
        "BTF",
        "missing",
        "duplicate",
        "core",
        "long-line",
        "current",
        "loaded-drift",
    ],
)
def test_public_probe_precondition_checks_original_build_BTF_and_functions_without_attaching(
    monkeypatch, fault
):
    events = []

    def compiled(current):
        events.append("compiled")
        if fault == "compiled":
            raise ValueError("TEST wrong build")
        return {"build": 2 if fault == "loaded-drift" and events.count("compiled") == 2 else 1}

    def layout(current, **kw):
        events.append("BTF")
        assert kw == {"vma_identity": True}
        return () if fault == "BTF" else m.LAYOUT

    def functions(path):
        events.append("functions")
        assert str(path) == "/sys/kernel/tracing/available_filter_functions"
        names = m.SYMBOLS[:-1] if fault == "missing" else m.SYMBOLS
        text = "".join(f"{n} [nvidia]\n" for n in names)
        if fault == "duplicate":
            text += "nvidia_mmap [nvidia]\n"
        if fault == "core":
            text = text.replace(" [nvidia]", "")
        if fault == "long-line":
            text += "x" * 4096
        return io.StringIO(text)

    def current():
        events.append("current")
        if fault == "current":
            raise ValueError("TEST holder lost")

    monkeypatch.setattr(m, "_compiled_profile", compiled)
    monkeypatch.setattr(m, "_public_layout", layout)
    monkeypatch.setattr(m.Path, "open", functions)
    if fault is None:
        assert m.public_layout(current) == m.LAYOUT
        assert events == ["compiled", "BTF", "functions", "current", "compiled"]
    else:
        with pytest.raises(ValueError):
            m.public_layout(current)
        if fault == "compiled":
            assert events == ["compiled"]
        if fault == "BTF":
            assert events == ["compiled", "BTF"]


@pytest.mark.parametrize("valid", [False, True])
def test_new_process_reparses_declarations_not_previous_offsets_or_cached_permission(
    tmp_path, valid
):
    raw = declaration(None if valid else "file-pointer")
    code = """
import json,sys
from gpu_platform_agent.runtime_rm_export_private import _layout
try:value=_layout(bytes.fromhex(sys.stdin.read()),vma_identity=True)
except ValueError:value=None
print(json.dumps(value))
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=raw.hex(),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == (list(m.LAYOUT) if valid else None)
    assert not list(tmp_path.iterdir())


def test_four_independent_readers_share_no_mutable_layout_or_kernel_state():
    raw = bytes(declaration())
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: btf._layout(raw, vma_identity=True), range(4)))
    assert results == [m.LAYOUT] * 4
