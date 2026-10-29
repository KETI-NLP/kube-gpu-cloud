"""Original signed SQLite RO replay; managed marker is TEST, no GPU effects."""

from pathlib import Path

import pytest
import test_runtime_allocation_recovery as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_native_fd_custody as module

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup


def test_Raw_reader_rejects_retirement_None_mode_before_original_path_IO(monkeypatch):
    monkeypatch.setattr(
        bootstrap, "receipt", lambda *_: pytest.fail("None cannot open a native path")
    )
    with pytest.raises(ValueError):
        module.read_prefix({}, None)


@pytest.mark.parametrize("fault", [None, "sidecar", "pin", "key", "signature", "managed"])
def test_retirement_reader_reuses_same_strict_signed_public_prefix(setup, monkeypatch, fault):
    _, node, *_rest, receipt = setup
    journal = node.handler.authority.journal
    directory = str(journal.directory)
    body = bootstrap.receipt(directory, receipt)
    original_receipt = bootstrap.receipt
    monkeypatch.setattr(
        bootstrap, "receipt", lambda *args: original_receipt(*args) | {"gpu_managed": True}
    )
    ref = dict(
        directory=directory,
        directory_pin=body["directory_pin"],
        bootstrap_sha256=receipt,
        public_key=body["public_key"],
        plan_sha256=body["plan_sha256"],
        binding=journal.binding,
    )
    before = Path(directory, "boundary.sqlite3").read_bytes()
    state = journal.state()
    if fault == "sidecar":
        Path(directory, "boundary.sqlite3-journal").write_bytes(b"TEST uncertain")
    elif fault == "pin":
        ref["directory_pin"] = body["directory_pin"] | {"inode": body["directory_pin"]["inode"] + 1}
    elif fault == "key":
        ref["public_key"] = "0" * 64
    elif fault == "signature":
        ref["bootstrap_sha256"] = "0" * 64
    elif fault == "managed":
        monkeypatch.setattr(bootstrap, "receipt", original_receipt)
    monkeypatch.setattr(
        bootstrap, "load", lambda *_: pytest.fail("private key/native restore forbidden")
    )
    try:
        if fault is None:
            assert module.read_retirement_prefix(ref) == state
        else:
            with pytest.raises(ValueError):
                module.read_retirement_prefix(ref)
    finally:
        if fault == "sidecar":
            Path(directory, "boundary.sqlite3-journal").unlink()  # Exact own TEST sidecar only.
    assert Path(directory, "boundary.sqlite3").read_bytes() == before
    assert journal.state() == state
