"""Existing source -> original final OCI/native/bootstrap; TEST host/GPU ports."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_gpu_host_inputs as f
from gpu_platform_agent import runtime_allocation_head as head_module
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_allocation_head import AllocationHeadError
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_allocation_source import (
    AllocationSourceError,
    RuntimeAllocationSource,
)
from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import digest
from test_runtime_allocation_intent import opened
from test_runtime_allocation_source import FixtureHTTP, record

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
ready = f.ready


@pytest.fixture
def declared(ready, tmp_path, monkeypatch):
    r = ready
    old = r["factory"].pop("head_reader")
    clock = r["s"]["prepared"][5]

    # Keep exact datetime instances required by aware(), including parsed raw.
    monkeypatch.setattr(
        head_module,
        "datetime",
        SimpleNamespace(now=lambda _tz: clock[0], fromisoformat=datetime.fromisoformat),
    )
    http = FixtureHTTP(old.remote)
    monkeypatch.setattr("urllib.request.build_opener", lambda *_: http)
    source = RuntimeAllocationSource(
        record(old.box.directory, old.box.registered, old.box.private_key, old.session_id, tmp_path)
    )
    original = r["config"]
    config = OriginalGPUHostNativeInputs(
        original.runtime,
        original.lease,
        binary=original.binary,
        binary_sha256=original.binary_sha256,
        root=original.root,
        root_pin=original.root_pin,
        manager=original.manager,
        allocation_head_inputs=source.head_inputs,
    )
    r["config"] = r["factory"]["gpu_native_inputs"] = config
    r.update(source=source, original_head=old, source_http=http)
    try:
        yield r
    finally:
        if config.reader is not None:
            config.reader.close()
        source.close()


def test_same_existing_source_final_head_bootstrap_and_existing_publisher(declared):
    r, source = declared, declared["source"]
    path = source.box.directory / "allocation.sqlite"
    before = path.read_bytes()
    node, receipt, _ = f.create(r)
    reader = node.handler.authority.allocation_head_reader
    assert reader is r["config"].head_reader
    assert reader.box is source.box and reader.remote is source.remote
    assert reader.session_id == source.head_inputs.session_id
    body = bootstrap.load(str(node.handler.authority.journal.directory), receipt)[0]
    assert body["source_policy"] == bootstrap.source_policy(reader)
    publisher = source.publisher(node.handler.authority, node.handler.native.target)
    assert type(publisher) is RuntimeAllocationPublisher
    assert publisher.box is source.box and publisher.reader is reader
    assert publisher.recover()["journaled"] == publisher.recover()["retained"] == 0
    assert path.read_bytes() == before and r["source_http"].calls == []
    with pytest.raises(AllocationHeadError):
        reader.inspect(node.handler.native.target)
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    assert node.handler.authority.journal.state()["sequence"] == 0


def test_original_writer_ack_visible_to_existing_connection_without_head_repair(declared):
    r, source = declared, declared["source"]
    node, _, _ = f.create(r)
    raw = opened(r["s"]["prepared"])
    result = r["config"].head_reader.inspect(node.handler.native.target)
    assert result.snapshot_sha256 == digest(raw)
    assert source.box.status()["retained"] == source.box.status()["acknowledged"] == 1
    assert all(method == "GET" for method, _ in r["source_http"].calls)
    assert node.handler.authority.journal.state()["sequence"] == 0


def test_other_source_policy_cannot_supply_publisher_or_native_positive(declared):
    r, source = declared, declared["source"]
    node, _, _ = f.create(r)
    authority = node.handler.authority
    original = authority.allocation_head_reader
    authority.allocation_head_reader = r["original_head"]
    with pytest.raises(AllocationSourceError):
        source.publisher(authority, node.handler.native.target)
    authority.allocation_head_reader = original
    assert source.box.status()["retained"] == 0
    assert not Path(authority.journal.directory, "allocation.sqlite").exists()


def test_borrowed_connection_concurrent_recovery_uses_original_authority_lease(declared):
    r, source = declared, declared["source"]
    node, _, _ = f.create(r)
    publisher = source.publisher(node.handler.authority, node.handler.native.target)
    original_connection = source.box.c
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: publisher.recover(), range(4)))
    assert all(result["journaled"] == result["retained"] == 0 for result in results)
    assert source.box.c is original_connection
    assert publisher.reader is r["config"].head_reader
    assert node.handler.authority.journal.state()["sequence"] == 0
