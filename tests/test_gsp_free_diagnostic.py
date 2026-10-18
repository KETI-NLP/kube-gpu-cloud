"""Synthetic local packets, never kernel capture or physical/settlement evidence."""

import dataclasses
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from gpu_platform_agent import gsp_free_diagnostic as m


def binding():
    values = [str(UUID(int=n)) for n in range(1, 8)]
    return m.Binding(*values, 1, 100, 1, 1, 0x11223344, 0, 0x55667788)


def checksum(raw):
    """Independent u32 XOR is equivalent to the vendor u64-fold on LE input."""
    data = bytearray(raw)
    struct.pack_into("<I", data, 32, 0)
    value = 0
    for (word,) in struct.iter_unpack("<I", data):
        value ^= word
    struct.pack_into("<I", data, 32, value)
    return bytes(data)


def packet(direction="tx", **words):
    raw = bytearray(96)
    struct.pack_into("<3I", raw, 32, 0, 7 if direction == "tx" else 11, 1)
    struct.pack_into(
        "<8I",
        raw,
        48,
        0x03000000,
        0x43505256,
        48,
        10,
        0xFFFFFFFF if direction == "tx" else 0,
        0xFFFFFFFF,
        99,
        0,
    )
    struct.pack_into("<4I", raw, 80, 0x11223344, 0, 0x55667788, 0)
    offsets = dict(
        queue=36,
        count=40,
        version=48,
        signature=52,
        length=56,
        function=60,
        result=64,
        private=68,
        sequence=72,
        gfid=76,
        client=80,
        parent=84,
        object=88,
        status=92,
    )
    for name, value in words.items():
        struct.pack_into("<I", raw, offsets[name], value)
    return checksum(raw)


def copy(direction="tx", **overrides):
    return dataclasses.replace(
        m.Copy(
            binding(),
            0 if direction == "tx" else 1,
            direction,
            m.CALLSITES[direction],
            packet(direction),
        ),
        **overrides,
    )


def session():
    return m.FreeCopySession(binding(), tx_queue=7, rx_queue=11, rpc_sequence=99)


def observe(s, c=None, revision=None, current=binding):
    return s.observe(
        c or copy(),
        expected_revision=s.state.revision if revision is None else revision,
        current=current,
    )


def test_pair_retains_results_not_authority_or_ack():
    s = session()
    assert observe(s).phase == "await-rx"
    state = observe(s, copy("rx"))
    assert state.phase == "matched-copies" and state.revision == 2
    assert state.response.rpc_result == state.response.parameter_status == 0
    assert state.response.private_result == 0xFFFFFFFF  # not silently normalized
    assert state.physical_authority is state.accounting_eligible is False
    assert s.finish(expected_revision=2) == state
    with pytest.raises(dataclasses.FrozenInstanceError):
        state.physical_authority = True


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("version", 0x03010000, "rpc-abi"),
        ("signature", 0, "rpc-abi"),
        ("length", 47, "free-envelope"),
        ("length", 49, "free-envelope"),
        ("length", 0xFFFFFFFF, "free-envelope"),
        ("function", 9, "free-envelope"),
        ("gfid", 1, "free-envelope"),
        ("count", 0, "element-count"),
        ("count", 2, "element-count"),
        ("count", 0xFFFFFFFF, "element-count"),
        ("client", 0, "free-target"),
        ("parent", 1, "free-target"),
        ("object", 0x55667789, "free-target"),
        ("result", 0, "request-status"),
        ("private", 0, "request-status"),
        ("status", 1, "request-status"),
    ],
)
def test_wrong_abi_or_target_closed(field, value, reason):
    s = session()
    with pytest.raises(m.DiagnosticError, match="^" + reason + "$"):
        observe(s, copy(raw=packet(**{field: value})))
    assert s.state.phase == "gap" and not s.state.physical_authority


@pytest.mark.parametrize(
    "raw", [b"", bytes(95), bytes(97), bytes(4096), bytearray(96), memoryview(bytes(96))]
)
def test_exact_bounded_capture_only(raw):
    with pytest.raises(m.DiagnosticError, match="^capture-size$"):
        observe(session(), copy(raw=raw))


@pytest.mark.parametrize("offset", [0, 16, 32, 44, 60, 80, 95])
def test_corruption_never_compares_as_good(offset):
    raw = bytearray(packet())
    raw[offset] ^= 1
    with pytest.raises(m.DiagnosticError):
        observe(session(), copy(raw=bytes(raw)))


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("copied_bytes", 96, "copy-size"),
        ("copied_bytes", True, "copy-size"),
        ("returned", False, "partial-copy"),
        ("returned", 1, "partial-copy"),
        ("encrypted", True, "cc-unsupported"),
        ("encrypted", 0, "cc-unsupported"),
        ("lost_events", 1, "event-loss"),
        ("lost_events", False, "event-loss"),
        ("event", True, "event"),
        ("event", -1, "event"),
        ("callsite", ("GspMsgQueueSendCommand", 292), "callsite"),  # CC AAD copy
        ("callsite", ("portMemCopy", 32), "callsite"),
        ("callsite", ("GspMsgQueueSendCommand", 504), "callsite"),  # LR not CALL
        ("direction", "other", "direction"),
    ],
)
def test_capture_boundaries(field, value, reason):
    with pytest.raises(m.DiagnosticError, match="^" + reason + "$"):
        observe(session(), dataclasses.replace(copy(), **{field: value}))


@pytest.mark.parametrize(
    "field",
    [
        "cluster_uid",
        "node_uid",
        "boot_id",
        "source_uid",
        "execution_uid",
        "capture_epoch",
        "queue_epoch",
        "source_revision",
        "process_birth",
        "client_generation",
        "object_generation",
    ],
)
@pytest.mark.parametrize("where", ["packet", "current", "after"])
def test_original_generation_and_current_rechecked(field, where):
    b = binding()
    old = getattr(b, field)
    changed = dataclasses.replace(b, **{field: str(UUID(int=88)) if type(old) is str else old + 1})
    calls = []

    def current():
        calls.append(1)
        return changed if where == "current" or where == "after" and len(calls) == 2 else b

    s = session()
    with pytest.raises(m.DiagnosticError):
        observe(s, copy(binding=changed if where == "packet" else b), current=current)
    assert s.state.phase == "gap" and s.state.response is None


@pytest.mark.parametrize("direction", ["tx", "rx"])
@pytest.mark.parametrize(
    "word,value,reason",
    [
        ("queue", 6, "queue-sequence"),
        ("queue", 12, "queue-sequence"),
        ("sequence", 98, "rpc-sequence"),
        ("sequence", 100, "rpc-sequence"),
    ],
)
def test_dual_sequences_no_stale_or_future_resync(direction, word, value, reason):
    s = session()
    if direction == "rx":
        observe(s)
    with pytest.raises(m.DiagnosticError, match="^" + reason + "$"):
        observe(s, copy(direction, raw=packet(direction, **{word: value})))
    assert s.state.phase == "gap"
    with pytest.raises(m.DiagnosticError, match="^gap$"):
        observe(s)


@pytest.mark.parametrize(
    "result,private,status",
    [(0, 0, 0), (0, 0xFFFFFFFF, 0), (1, 0, 0), (0xFF100002, 0, 7), (0, 1, 9)],
)
def test_firmware_error_is_retained_not_claimed_success(result, private, status):
    s = session()
    observe(s)
    value = observe(s, copy("rx", raw=packet("rx", result=result, private=private, status=status)))
    r = value.response
    assert (r.rpc_result, r.private_result, r.parameter_status) == (result, private, status)
    assert not value.physical_authority and not value.accounting_eligible


def test_pending_response_is_not_completion():
    s = session()
    observe(s)
    with pytest.raises(m.DiagnosticError, match="^response-pending$"):
        observe(s, copy("rx", raw=packet("rx", result=0xFFFFFFFF)))


@pytest.mark.parametrize("phase", ["tx", "rx"])
def test_exact_retry_idempotent_and_revalidates_current(phase):
    s = session()
    if phase == "rx":
        observe(s)
    rev = s.state.revision
    c = copy(phase)
    state = observe(s, c, revision=rev)
    assert observe(s, c, revision=rev) is state
    assert observe(s, c, revision=state.revision) is state
    values = iter([binding(), dataclasses.replace(binding(), source_revision=2)])
    with pytest.raises(m.DiagnosticError, match="^current-binding$"):
        observe(s, c, revision=rev, current=lambda: next(values))
    assert s.state.phase == "gap"


def test_same_event_conflict_not_retransmission():
    s = session()
    observe(s)
    with pytest.raises(m.DiagnosticError, match="^replay-conflict$"):
        observe(s, copy(raw=packet(sequence=98)), revision=0)
    assert s.state.phase == "gap"


def test_stale_cas_competitor_does_not_erase_valid_state():
    s = session()
    state = observe(s)
    with pytest.raises(m.StaleRevision, match="stale-revision"):
        observe(s, copy("rx"), revision=0)
    assert s.state is state
    assert observe(s, copy("rx"), revision=1).phase == "matched-copies"


@pytest.mark.parametrize("phase", ["tx", "rx"])
def test_simultaneous_exact_competitors_commit_once(phase):
    s = session()
    if phase == "rx":
        observe(s)
    revision = s.state.revision
    barrier = threading.Barrier(8)

    def run(_):
        barrier.wait(timeout=10)
        return observe(s, copy(phase), revision=revision)

    with ThreadPoolExecutor(max_workers=8) as pool:
        states = list(pool.map(run, range(8)))
    assert all(state is states[0] for state in states)
    assert s.state.revision == revision + 1


def test_restart_response_without_original_request_is_gap():
    original = session()
    observe(original)
    restarted = session()  # no checkpoint API or implicit adoption of previous TX
    with pytest.raises(m.DiagnosticError, match="^order$"):
        observe(restarted, copy("rx"))
    assert restarted.state.phase == "gap" and original.state.phase == "await-rx"
    assert original.finish(expected_revision=1).reason == "incomplete-stream"


@pytest.mark.parametrize("event", [2, 0xFFFFFFFFFFFFFFFF])
def test_missing_event_order_is_gap(event):
    s = session()
    observe(s)
    with pytest.raises(m.DiagnosticError, match="^event-order$"):
        observe(s, copy("rx", event=event))


@pytest.mark.parametrize("phase", ["tx", "rx"])
def test_end_of_incomplete_stream_is_not_timeout_release(phase):
    s = session()
    if phase == "rx":
        observe(s)
    state = s.finish(expected_revision=s.state.revision)
    assert state.phase == "gap" and state.reason == "incomplete-stream"
    assert s.finish(expected_revision=state.revision) is state


@pytest.mark.parametrize("value", [True, -1, 0xFFFFFFFF, 2**32])
def test_unqualified_or_wrapping_anchor_refused(value):
    with pytest.raises(m.DiagnosticError, match="^sequence-anchor$"):
        m.FreeCopySession(binding(), tx_queue=value, rx_queue=11, rpc_sequence=99)


@pytest.mark.parametrize(
    "field,value",
    [
        ("client", True),
        ("client", 0),
        ("object", 2**32),
        ("parent", -1),
        ("client_generation", 0),
        ("process_birth", 2**64),
        ("source_revision", True),
        ("boot_id", "unknown"),
        ("profile", "physical"),
        ("module_sha256", "0" * 64),
    ],
)
def test_binding_shape_and_pinned_profile(field, value):
    with pytest.raises(m.DiagnosticError):
        dataclasses.replace(binding(), **{field: value})


def test_callback_error_does_not_leak_credentials_or_raw():
    def current():
        raise m.DiagnosticError("TEST-SECRET-DO-NOT-EMIT")

    s = session()
    with pytest.raises(m.DiagnosticError, match="^current-reader-failed$") as caught:
        observe(s, current=current)
    assert "TEST-SECRET" not in str(caught.value) + repr(s.state)
    assert "11223344" not in repr(copy()) + repr(binding())
    assert "55667788" not in repr(copy()) + repr(binding())


def test_packet_hash_not_payload_export_and_no_mutable_input():
    record = m.decode(copy(), binding())
    assert len(record.frame_sha256) == 64
    assert "raw" not in dataclasses.asdict(record)
    assert not hasattr(m, "main")  # no installed collector/physical backend


@pytest.mark.parametrize("revision", [True, -1, 5])
def test_finish_stale_revision_does_not_change_state(revision):
    s = session()
    before = s.state
    with pytest.raises(m.StaleRevision):
        s.finish(expected_revision=revision)
    assert s.state is before


def test_no_further_pair_or_delayed_request_after_matched_response():
    s = session()
    observe(s)
    observe(s, copy("rx"))
    with pytest.raises(m.DiagnosticError, match="^pair-closed$"):
        observe(s, copy(event=2))
    assert s.state.phase == "gap" and s.state.response is None


def test_duplicate_with_stale_cas_does_not_erase_diagnostic():
    s = session()
    observe(s)
    before = observe(s, copy("rx"))
    with pytest.raises(m.StaleRevision):
        observe(s, copy("rx"), revision=0)
    assert s.state is before


def test_two_different_simultaneous_events_do_not_create_two_requests():
    s = session()
    barrier = threading.Barrier(2)

    def run(event):
        barrier.wait(timeout=10)
        try:
            return observe(s, copy(event=event), revision=0).phase
        except m.DiagnosticError:
            return "refused"

    with ThreadPoolExecutor(max_workers=2) as pool:
        phases = list(pool.map(run, (0, 2)))
    assert phases.count("await-rx") <= 1
    assert s.state.phase in ("await-rx", "gap")
    assert not s.state.physical_authority


def test_current_reader_failure_after_decode_never_publishes_response():
    s = session()
    observe(s)
    count = 0

    def current():
        nonlocal count
        count += 1
        if count == 2:
            raise RuntimeError("TEST-secret")
        return binding()

    with pytest.raises(m.DiagnosticError, match="^current-reader-failed$"):
        observe(s, copy("rx"), current=current)
    assert s.state.phase == "gap" and s.state.response is None


def test_xor_checksum_is_not_authentication():
    s = session()
    observe(s)
    raw = bytearray(packet("rx"))
    # Cancelling bit flips in two words preserve XOR-fold, not origin/integrity.
    raw[64] ^= 1
    raw[68] ^= 1
    state = observe(s, copy("rx", raw=bytes(raw)))
    assert state.response.rpc_result == 1
    assert state.phase == "matched-copies" and not state.physical_authority


@pytest.mark.parametrize(
    "field,value",
    [
        ("event", True),
        ("raw", bytearray(packet("rx"))),
        ("copied_bytes", 4096.0),
        ("returned", 1),
        ("encrypted", 0),
        ("lost_events", False),
        ("callsite", ("GspMsgQueueReceiveStatus", 116.0)),
    ],
)
def test_equal_value_but_wrong_type_is_not_an_exact_retransmission(field, value):
    s = session()
    observe(s)
    rx = copy("rx")
    observe(s, rx)
    bad = dataclasses.replace(rx, **{field: value})
    assert bad == rx  # The reason equality must not bypass decode's strict schema.
    with pytest.raises(m.DiagnosticError):
        observe(s, bad)
    assert s.state.phase == "gap" and not s.state.physical_authority
