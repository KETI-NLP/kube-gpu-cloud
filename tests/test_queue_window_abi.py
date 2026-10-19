"""Public module DATA rejection, not actual lifecycle/allocator proof."""

import pytest

from scripts.verify_gsp_queue_window_abi import verify


@pytest.mark.parametrize("raw", [b"", b"\x7fELF", b"\0" * 64, b"\x7fELF\x02\x01" + b"\0" * 100])
def test_unpinned_public_module_cannot_select_global_transition_sites(tmp_path, raw):
    path = tmp_path / "module-data"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        verify(path)
