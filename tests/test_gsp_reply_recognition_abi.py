"""Pinned PUBLIC module data checks only; not actual loader/GPU acceptance."""

from pathlib import Path

import pytest

from scripts import verify_gsp_reply_recognition_abi as m


@pytest.mark.parametrize("data", [b"", b"\x7fELF", b"\0" * 64, b"\x7fELF\x02\x01" + b"\0" * 100])
def test_not_an_exact_public_module_is_rejected_before_any_offset_interpretation(tmp_path, data):
    path = tmp_path / "public-data-only.ko"
    path.write_bytes(data)
    with pytest.raises(ValueError, match="^public-recognition-ABI-mismatch$"):
        m.verify(path)


def test_oracle_requires_explicit_path_not_live_kernel_or_discovered_object():
    assert set(m.FUNCTIONS) == {
        "_kgspRpcRecvPoll",
        "_kgspCompleteRpcHistoryEntry",
        "osGetTimestamp",
    }
    assert all(size % 4 == 0 and len(sha) == 64 for size, sha in m.FUNCTIONS.values())
    assert len(m.MODULE_SHA256) == 64
    # No filesystem enumeration, live module loading or arbitrary compiler program.
    text = Path(m.__file__).read_text()
    assert "/proc/kcore" not in text and "ctypes" not in text and "subprocess" not in text
