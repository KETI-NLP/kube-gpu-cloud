"""Public BTF declaration/loader gates, no kernel private-memory fixtures."""

import struct

import pytest
from gpu_platform_agent import rm_file_custody_capture as capture
from gpu_platform_agent.runtime_rm_export_private import _layout
from test_buffer_custody_capture import map_loader as map_loader  # noqa: F401
from test_rm_buffer_custody import OPS


def btf(*, offset=64, pointer=True, size=232, file_size=184, duplicate=False):
    strings = bytearray(b"\0")

    def name(value):
        index = len(strings)
        strings.extend(value.encode() + b"\0")
        return index

    file = struct.pack("<III", name("file"), 4 << 24, file_size)
    ptr = struct.pack("<III", 0, (2 if pointer else 8) << 24, 1)
    members = [
        ("size", 0),
        ("file", offset),
        ("attachments", 128),
        ("ops", 256),
        ("vmapping_counter", 320),
        ("vmap_ptr", 384),
        ("exp_name", 512),
        ("name", 576),
        ("name_lock", 640),
        ("owner", 704),
        ("list_node", 768),
        ("priv", 896),
        ("resv", 960),
        ("poll", 1024),
        ("cb_in", 1216),
        ("cb_out", 1536),
    ]
    buf = struct.pack("<III", name("dma_buf"), 4 << 24 | len(members), size)
    buf += b"".join(struct.pack("<III", name(n), 2, bits) for n, bits in members)
    types = file + ptr + buf + (buf if duplicate else b"")
    return (
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(types), len(types), len(strings))
        + types
        + strings
    )


def test_exact_public_file_pointer_type_and_offset_only():
    assert _layout(btf(), file_identity=True) == (232, 8, 184)


@pytest.mark.parametrize(
    "kw",
    [{"offset": 72}, {"pointer": False}, {"size": 240}, {"file_size": 192}, {"duplicate": True}],
)
def test_other_layout_has_no_best_effort_offset_or_type_fallback(kw):
    with pytest.raises(ValueError):
        _layout(btf(**kw), file_identity=True)


def test_new_loader_requires_public_layout_before_any_graph_or_GPU_effect(monkeypatch):
    t = object.__new__(capture._FileCapture)
    t._current = lambda: None
    checked = []
    monkeypatch.setattr(
        capture, "_public_layout", lambda current, **kw: (checked.append(kw), (1, 2, 3))[1]
    )
    with pytest.raises(ValueError):
        t._prepare()
    assert checked == [{"file_identity": True}]


def test_old_buffer_layout_remains_separate_and_new_hook_uses_core_module():
    assert capture._FileTrace.SHAPES[:4] == capture._BufferTrace.SHAPES
    assert capture._FileTrace.SYMBOLS["file-release"] == b"dma_buf_file_release\0"
    with pytest.raises(ValueError):
        _layout(btf())


def test_original_file_maps_shared_by_all_callbacks_and_identity_drift_rejected(map_loader):
    native, imported, _, calls, drift = map_loader
    birth = capture._FileTrace(native, imported, "birth", OPS)
    birth.extra_maps()
    assert tuple(calls[-6:]) == capture._FileTrace.SHAPES
    for event in ("get", "release", "file-release"):
        borrower = capture._FileTrace(native, imported, event, OPS, birth)
        borrower.extra_maps()
        borrower._fresh()
        assert borrower.shared == birth.shared and borrower.fds == []
        if event == "file-release":
            assert borrower.KERNEL_MODULE == "" and borrower.kinds() == (
                "destroy-return",
                "destroy-entry",
            )
    drift["value"] = True
    with pytest.raises(ValueError):
        birth._fresh()
