"""Pinned PUBLIC ELF rejection tests, not live GPU/queue authority."""

import pytest

from scripts import verify_gsp_queue_abi as m


@pytest.mark.parametrize("value", [b"", b"\x7fELF", b"\0" * 64, b"\x7fELF\x02\x01" + b"\0" * 100])
def test_not_the_pinned_public_module_cannot_supply_queue_registers(tmp_path, value):
    path = tmp_path / "untrusted-module-data"
    path.write_bytes(value)
    with pytest.raises(ValueError):
        m.verify(path)
