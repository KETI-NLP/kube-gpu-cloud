"""Borrow TEST original observer checks; real SQLite publisher CAS; no native authority."""

# ruff: noqa: F811
import hashlib
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_live_observation_publisher_lifecycle import live as running_status
from test_observation_node_relay_lifecycle import API
from test_observer_outbox_reader import reader, scenario  # noqa: F401
from test_runtime_observer_ready_files import reader as ready_reader  # noqa: F401

from scripts import live_observation_publisher_lifecycle as lifecycle
from scripts.runtime_live_publisher_link import LivePublisherLink


@pytest.fixture
def linked(reader, tmp_path):
    r = reader
    source = r.reads.registered
    original = r.reads.journal.target
    target = dict(
        **source["registration"]["scope"],
        node=original["node"],
        api_namespace="api-pilot",
        api_namespace_uid=str(uuid4()),
        api_selector={"app.kubernetes.io/component": "api"},
        relay_namespace=original["system_namespace"],
        relay_namespace_uid=original["system_namespace_uid"],
    )
    ca = b"TEST-public-CA"
    root = tmp_path / "publisher-link"
    plan = lifecycle.prepare(
        root,
        target,
        source,
        "TEST-source-only",
        ca,
        hashlib.sha256(ca).hexdigest(),
        str(uuid4()),
        "docker.io/library/nri:TEST-current",
        "sha256:" + "a" * 64,
        r.reads.journal.header["expected_subject"],
    )
    journal = lifecycle.PublisherJournal(root, plan["plan_sha256"])
    api = API()
    link = LivePublisherLink(api, journal, r.value, r.reads.read_runtime_ready)
    try:
        yield SimpleNamespace(link=link, api=api, journal=journal, reader=r)
    finally:
        journal.close()


def test_link_original_initialized_reads_before_every_first_effect_then_published_reads(linked):
    s = linked
    s.link.dry_run()
    for _ in range(4):
        s.link.create_next()
    receipt = s.reader.receipt
    pending = s.link.read_published_prefix(receipt["session_id"], 2, receipt["head"])
    assert not pending["synchronized_prefix_current"]
    running_status(s.api, s.journal)
    head = s.journal.snapshot()["event_head"]
    value = s.link.read_published_prefix(receipt["session_id"], 2, receipt["head"])
    assert (
        value["synchronized_prefix_current"] and value["uploaded"] == value["local_ACK_writes"] == 0
    )
    assert (
        s.journal.snapshot()["event_head"] == head
        and len([c for c in s.api.calls if c[0] == "create"]) == 4
    )
    assert len([a for a, b in s.reader.calls if a[0] == "exec"]) == 6


def test_link_lost_first_response_uses_same_original_readback_not_rePOST(linked):
    s = linked
    s.link.dry_run()
    s.api.fail_create = True
    with pytest.raises(OSError):
        s.link.create_next()
    s.api.fail_create = False
    s.link.recover_creation()
    assert len([c for c in s.api.calls if c[0] == "create"]) == 1


def test_known_uid_cleanup_does_not_require_live_observer_or_prefix(linked):
    s = linked
    s.link.dry_run()
    for _ in range(4):
        s.link.create_next()
    s.link.reader.initialized = lambda *a: pytest.fail("cleanup must not query old observer")
    s.link.reader.published = lambda *a: pytest.fail("cleanup must not query old source")
    s.api.node_current = False
    for _ in range(4):
        s.link.delete_next()
    assert (
        s.journal.snapshot()["cleanup_api_absence_verified"]
        and not s.journal.snapshot()["physical_release_verified"]
    )


def test_original_host_ready_reader_connects_to_existing_link_without_new_permissions(
    linked, ready_reader
):
    s = linked
    h = ready_reader
    assert h.reads.journal is s.reader.reads.journal
    s.link.read_runtime_ready = h.value
    s.link.dry_run()
    for _ in range(4):
        s.link.create_next()
    running_status(s.api, s.journal)
    ready, _ = h.value()
    result = s.link.read_published_prefix(ready["session_id"], ready["sequence"], ready["head"])
    assert result["synchronized_prefix_current"] and not result["accounting_eligible"]
    assert len([a for a, b in h.calls if a[0] == "exec"]) == 5
    assert len([c for c in s.api.calls if c[0] == "create"]) == 4


def test_original_ready_helper_drift_blocks_first_publisher_effect(linked, ready_reader):
    s = linked
    s.link.read_runtime_ready = ready_reader.value
    s.link.dry_run()
    ready_reader.pod["metadata"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        s.link.create_next()
    assert not any(c[0] == "create" for c in s.api.calls)
