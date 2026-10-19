"""Public module rejection; no live kernel authority."""

import pytest

from scripts.verify_gsp_receipt_queue_abi import verify


@pytest.mark.parametrize("raw", [b"", b"\x7fELF", b"\0" * 64, b"\x7fELF\x02\x01" + b"\0" * 100])
def test_unpinned_module_cannot_supply_saved_RPC_or_public_queue_field(tmp_path, raw):
    path = tmp_path / "module-data"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        verify(path)
