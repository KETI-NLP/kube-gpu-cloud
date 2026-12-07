"""Real CPU pipe bootstrap, TEST native/observer/admission replies; no GPU authority."""

# ruff: noqa: F811
import copy
import hashlib
import json
import time
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_runtime_original_installer_startup import factory  # noqa: F401
from test_runtime_submitted_members import submitted  # noqa: F401

from scripts import runtime_first_pilot_driver as module
from scripts import runtime_first_serving as sequence


@pytest.fixture
def pilot(factory, tmp_path):
    nodes = [factory(), factory()]
    events = []
    observer = SimpleNamespace(
        preflight=lambda: events.append("preflight"),
        prepare=lambda *a: events.append("prepare"),
        ready=lambda *a: False,
        advance_once=lambda uid: events.append(("advance", uid)) or "TEST-observer-pending",
    )
    starts = {n.expected["node_uid"]: n.start for n in nodes}
    boots = {n.expected["node_uid"]: n.expected["boot_id"] for n in nodes}
    driver = module.FirstPilotDriver(starts, observer, boots, tmp_path / "pilot")
    return SimpleNamespace(driver=driver, nodes=nodes, events=events, root=tmp_path / "pilot")


def bootstrap(p):
    p.driver.preflight()
    for value in p.nodes:
        uid = value.expected["node_uid"]
        p.driver.bootstrap_once(uid, value.inputs)
        assert p.driver.observe_bootstrap(uid) is value.start.port


def test_pair_sends_both_original_packets_before_any_ready_wait(pilot, monkeypatch):
    p = pilot
    for value in p.nodes:
        monkeypatch.setattr(value.start, "receive_ready", lambda: pytest.fail("premature wait"))
    p.driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in p.nodes})
    assert p.driver.pair_bootstrap_attempted and p.events == ["preflight"]
    assert all(n.start.sent and n.start.ready is None and n.child.poll() is None for n in p.nodes)
    with pytest.raises(ValueError):
        p.driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in p.nodes})
    assert not p.driver.admission_attempted and p.driver.sequence is None


@pytest.mark.parametrize("fault", ["keys", "node", "boot", "attempt", "executor", "namespace"])
def test_invalid_second_original_packet_cannot_send_first(pilot, fault):
    p = pilot
    inputs = {n.expected["node_uid"]: copy.deepcopy(n.inputs) for n in p.nodes}
    second = p.nodes[1].expected["node_uid"]
    if fault == "keys":
        inputs.pop(second)
    elif fault in ("node", "boot"):
        inputs[second]["target"][fault + "_id" if fault == "boot" else "node_uid"] = str(uuid4())
    elif fault in ("attempt", "executor"):
        inputs[second]["attempt_id" if fault == "attempt" else "executor_subject"] = str(uuid4())
    else:
        inputs[second]["user_runtime"]["namespace"]["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        p.driver.bootstrap_pair_once(inputs)
    assert not p.events and not p.driver.pair_bootstrap_attempted
    assert all(not n.start.write_attempted and n.child.poll() is None for n in p.nodes)
    assert len(list(p.root.glob("*.json"))) == 1  # Only original constructor receipt.


@pytest.mark.parametrize("index", [0, 1])
def test_partial_pair_send_preserves_originals_and_never_replays_pair(pilot, monkeypatch, index):
    p = pilot

    def lost(raw):
        raise OSError("TEST-partial-original-send")

    monkeypatch.setattr(p.nodes[index].start, "send", lost)
    inputs = {n.expected["node_uid"]: n.inputs for n in p.nodes}
    with pytest.raises(OSError):
        p.driver.bootstrap_pair_once(inputs)
    assert p.driver.pair_bootstrap_attempted and all(n.child.poll() is None for n in p.nodes)
    assert [n.start.sent for n in p.nodes] == ([False, False] if index == 0 else [True, False])
    with pytest.raises(ValueError):
        p.driver.bootstrap_pair_once(inputs)
    assert all(p.driver.startups[n.expected["node_uid"]] is n.start for n in p.nodes)
    assert not p.driver.admission_attempted and not p.driver.closed


def test_pair_retains_checked_private_bytes_across_preflight_callback(pilot):
    p = pilot
    inputs = {n.expected["node_uid"]: copy.deepcopy(n.inputs) for n in p.nodes}
    packets = {uid: module.packet(value) for uid, value in inputs.items()}
    p.driver.observer.preflight = lambda: inputs[next(iter(inputs))].update(extra="TEST-late-input")
    p.driver.bootstrap_pair_once(inputs)
    intents = [
        json.loads(path.read_bytes())
        for path in sorted(p.root.glob("*.json"))
        if path.name.endswith("-bootstrap-intent.json")
        and not path.name.endswith("-pair-bootstrap-intent.json")
    ]
    assert {r["node_uid"]: r["private_wire_sha256"] for r in intents} == {
        uid: hashlib.sha256(raw).hexdigest() for uid, raw in packets.items()
    }
    assert all(n.start.sent for n in p.nodes)


def test_pair_detects_second_policy_drift_across_preflight_before_first_write(pilot):
    p = pilot
    p.driver.observer.preflight = lambda: p.nodes[1].start.expected.update(attempt_id=str(uuid4()))
    with pytest.raises(ValueError):
        p.driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in p.nodes})
    assert all(not n.start.write_attempted and n.child.poll() is None for n in p.nodes)
    assert not p.driver.pair_bootstrap_attempted and not p.driver.admission_attempted


@pytest.mark.parametrize("mode", ["delay", "fragment"])
def test_pair_pending_reply_repolls_same_originals_without_resend(factory, tmp_path, mode):
    nodes = [factory(mode), factory()]
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda *a: None,
        ready=lambda *a: False,
        advance_once=lambda *a: None,
    )
    driver = module.FirstPilotDriver(
        {n.expected["node_uid"]: n.start for n in nodes},
        observer,
        {n.expected["node_uid"]: n.expected["boot_id"] for n in nodes},
        tmp_path / "pending-pair",
    )
    driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in nodes})
    uid = nodes[0].expected["node_uid"]
    nodes[0].start.port.timeout = 0.02
    with pytest.raises(TimeoutError):
        driver.observe_bootstrap(uid)
    assert nodes[0].start.port.pending == "startup" and nodes[0].child.poll() is None
    assert driver.observe_bootstrap(nodes[1].expected["node_uid"]) is nodes[1].start.port
    with pytest.raises(ValueError):
        driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in nodes})
    time.sleep(0.25)
    assert driver.observe_bootstrap(uid) is nodes[0].start.port
    assert all(
        s.ready is not None and s.port.child is n.child
        for s, n in zip(driver.startups.values(), nodes, strict=True)
    )
    driver.close()
    for n in nodes:
        n.child.wait(timeout=5)
    assert all(r["terminal_exit_code"] == 0 for r in driver.observe_closed().values())


def test_same_pair_retains_terminal_once_only_after_both_exits(pilot, monkeypatch):
    p = pilot
    bootstrap(p)
    p.driver.close()
    for node in p.nodes:
        node.child.wait(timeout=5)
    port = p.nodes[0].start.port
    observe = port.observe_closed
    pending = True

    def observe_first():
        row = observe()
        row["record"]["unexpected_detail"] = "TEST-private-only-output"
        if pending:
            row["terminal_exit_code"] = None
        return row

    monkeypatch.setattr(port, "observe_closed", observe_first)
    assert any(row["terminal_exit_code"] is None for row in p.driver.observe_closed().values())
    pattern = "*-original-terminals-observed.json"
    assert not list(p.root.glob(pattern))
    pending = False
    p.driver.observe_closed()
    (receipt,) = p.root.glob(pattern)
    original = receipt.read_bytes()
    assert b"TEST-private-only-output" not in original
    assert (receipt.stat().st_mode & 0o777) == 0o600
    results = json.loads(original)
    assert set(results) == set(p.driver.startups)
    assert all(row["record"]["original_FDs_closed"] for row in results.values())
    assert all(row["terminal_exit_code"] == 0 for row in results.values())
    assert not any(row["GPU_return_or_settlement"] for row in results.values())
    p.driver.observe_closed()
    assert list(p.root.glob(pattern)) == [receipt] and receipt.read_bytes() == original


def test_legacy_ready_never_begins_new_admission(factory, tmp_path, monkeypatch):
    nodes = [factory(legacy=True), factory()]
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda *a: None,
        ready=lambda *a: False,
        advance_once=lambda *a: None,
    )
    driver = module.FirstPilotDriver(
        {n.expected["node_uid"]: n.start for n in nodes},
        observer,
        {n.expected["node_uid"]: n.expected["boot_id"] for n in nodes},
        tmp_path / "legacy",
    )
    for n in nodes:
        driver.bootstrap_once(n.expected["node_uid"], n.inputs)
        driver.observe_bootstrap(n.expected["node_uid"])
    monkeypatch.setattr(sequence, "admit", lambda *a, **kw: pytest.fail("legacy admission"))
    with pytest.raises(ValueError):
        driver.request_admission()
    assert not driver.admission_attempted and driver.sequence is None


def closing_pair(factory, tmp_path, modes):
    nodes = [factory(mode) for mode in modes]
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda *a: pytest.fail("preparation close reached admission"),
        ready=lambda *a: pytest.fail("preparation close reached readiness"),
        advance_once=lambda *a: pytest.fail("preparation close reached observer"),
    )
    driver = module.FirstPilotDriver(
        {n.expected["node_uid"]: n.start for n in nodes},
        observer,
        {n.expected["node_uid"]: n.expected["boot_id"] for n in nodes},
        tmp_path / "closing-pair",
    )
    driver.bootstrap_pair_once({n.expected["node_uid"]: n.inputs for n in nodes})
    for n in nodes:
        driver.observe_bootstrap(n.expected["node_uid"])
    return driver, nodes


@pytest.mark.parametrize("mode", ["close-delay", "close-fragment"])
@pytest.mark.parametrize("index", [0, 1])
def test_preparation_close_timeout_observes_same_reply_then_closes_unsent_node(
    factory, tmp_path, monkeypatch, mode, index
):
    modes = ["normal", "normal"]
    modes[index] = mode
    driver, nodes = closing_pair(factory, tmp_path, modes)
    sends = []
    for i, n in enumerate(nodes):
        original = n.start.port._once

        def once(operation, *, i=i, original=original, **value):
            sends.append((i, operation))
            return original(operation, **value)

        monkeypatch.setattr(n.start.port, "_once", once)
    nodes[index].start.port.timeout = 0.02
    with pytest.raises(TimeoutError):
        driver.close()
    pending = nodes[index].start.port
    assert not driver.closed and pending.pending == "close" and pending.close_attempted
    assert sends == [(i, "close") for i in range(index + 1)]
    assert not driver.admission_attempted and driver.sequence is None
    # No current source/gateway/grant refresh is needed to close image-only
    # originals. Their SAME original port policy and native close still apply.
    driver.observer.preflight = lambda: pytest.fail("cleanup required new permission")
    monkeypatch.setattr(pending, "close", lambda: pytest.fail("duplicate close write"))
    pending.timeout = 2
    driver.close()
    assert driver.closed and sends == [(0, "close"), (1, "close")]
    for n in nodes:
        n.child.wait(timeout=5)
    result = driver.observe_closed()
    assert all(r["terminal_exit_code"] == 0 for r in result.values())
    assert all(not r["GPU_return_or_settlement"] for r in result.values())
    intents = list(driver.directory.glob("*-preparation-close-intent.json"))
    assert len(intents) == 2


@pytest.mark.parametrize("index", [0, 1])
def test_preparation_close_lost_transport_never_resends_or_claims_closed(
    factory, tmp_path, monkeypatch, index
):
    modes = ["normal", "normal"]
    modes[index] = "close-EOF"
    driver, nodes = closing_pair(factory, tmp_path, modes)
    with pytest.raises(EOFError):
        driver.close()
    assert nodes[index].start.port.transport_rejected and not driver.closed
    for n in nodes:
        monkeypatch.setattr(n.start.port, "close", lambda: pytest.fail("close resend"))
    with pytest.raises(ValueError):
        driver.close()
    assert not driver.closed and not driver.admission_attempted
    if index == 0:
        assert not nodes[1].start.port.close_attempted and nodes[1].child.poll() is None


@pytest.mark.parametrize("fault", ["pid", "thread", "port"])
def test_pending_preparation_close_rejects_changed_owner_without_io(
    factory, tmp_path, monkeypatch, fault
):
    driver, nodes = closing_pair(factory, tmp_path, ["close-delay", "normal"])
    nodes[0].start.port.timeout = 0.02
    with pytest.raises(TimeoutError):
        driver.close()
    if fault == "pid":
        monkeypatch.setattr(module.os, "getpid", lambda: driver.pid + 1)
    elif fault == "thread":
        monkeypatch.setattr(module.threading, "get_native_id", lambda: driver.tid + 1)
    else:
        nodes[0].start.port = nodes[1].start.port
    monkeypatch.setattr(
        nodes[0].start.port, "receive_pending", lambda: pytest.fail("changed owner read reply")
    )
    with pytest.raises(ValueError):
        driver.close()
    assert not driver.closed and not nodes[1].start.port.close_attempted


def test_same_parent_bootstrap_all_originals_before_existing_admission_and_close(
    pilot, monkeypatch
):
    p = pilot
    bootstrap(p)

    def denied(*a, **kw):
        raise ValueError("TEST-unissued-reserve-denial")

    monkeypatch.setattr(sequence, "admit", denied)
    with pytest.raises(ValueError, match="TEST-unissued-reserve-denial"):
        p.driver.request_admission(
            None,
            None,
            str(uuid4()),
            str(uuid4()),
            1,
            {},
            None,
            None,
            None,
            network=None,
            policy_hashes=None,
        )
    assert p.driver.admission_attempted and p.driver.sequence.phase == "uncertain"
    assert all(
        port is value.start.port
        for port, value in zip(p.driver.sequence.originals.values(), p.nodes, strict=True)
    )
    p.driver.close()
    for value in p.nodes:
        value.child.wait(timeout=5)
    result = p.driver.observe_closed()
    assert all(
        v["terminal_exit_code"] == 0 and not v["GPU_return_or_settlement"] for v in result.values()
    )
    raw = b"\n".join(path.read_bytes() for path in p.root.glob("*.json"))
    assert b"TEST-private-only-input" not in raw and b"private_wire_sha256" in raw


def test_no_admission_or_close_before_both_original_startups_confirmed(pilot):
    p = pilot
    first = p.nodes[0]
    uid = first.expected["node_uid"]
    p.driver.bootstrap_once(uid, first.inputs)
    p.driver.observe_bootstrap(uid)
    with pytest.raises(ValueError):
        p.driver.request_admission()
    assert not p.driver.admission_attempted and p.driver.sequence is None
    with pytest.raises(ValueError):
        p.driver.close()
    assert not p.driver.closed and all(v.child.poll() is None for v in p.nodes)


def test_repeated_bootstrap_does_not_send_second_wire_or_read_old_ready(pilot):
    p = pilot
    bootstrap(p)
    value = p.nodes[0]
    uid = value.expected["node_uid"]
    with pytest.raises(ValueError):
        p.driver.bootstrap_once(uid, value.inputs)
    with pytest.raises(ValueError):
        p.driver.observe_bootstrap(uid)
    assert value.child.poll() is None


@pytest.mark.parametrize("fault", ["observer", "boot", "startup"])
def test_parent_identity_or_ports_drift_never_reconstructs_originals(pilot, fault):
    p = pilot
    if fault == "observer":
        p.driver.observer = copy.copy(p.driver.observer)
    if fault == "boot":
        p.driver.boots[next(iter(p.driver.boots))] = str(uuid4())
    if fault == "startup":
        p.driver.startups[next(iter(p.driver.startups))] = p.nodes[1].start
    with pytest.raises(ValueError):
        p.driver.preflight()
    assert not p.events and not p.driver.admission_attempted


def test_observer_pump_uses_only_original_prepared_sequence(pilot, monkeypatch):
    p = pilot
    bootstrap(p)

    def admission(*a, **kw):
        return dict(
            deployment_id=a[2],
            group_id=str(uuid4()),
            start_requested=True,
            dispatch_confirmed=False,
        )

    monkeypatch.setattr(sequence, "admit", admission)
    p.driver.request_admission(
        None,
        None,
        str(uuid4()),
        str(uuid4()),
        1,
        {},
        None,
        None,
        None,
        network=None,
        policy_hashes=None,
    )
    uid = p.nodes[0].expected["node_uid"]
    with pytest.raises(ValueError):
        p.driver.advance_observer_once(uid)
    # TEST state reached by existing sequence member tests, never native evidence.
    p.driver.sequence.phase = "awaiting-observer"
    assert p.driver.advance_observer_once(uid) == "TEST-observer-pending"
    assert p.events[-1] == ("advance", uid)


@pytest.mark.parametrize("failure", [None, "TEST-source-revoked", "TEST-current-graph-drift"])
def test_independent_observer_does_not_poll_or_signal_native_ports(pilot, monkeypatch, failure):
    p = pilot
    bootstrap(p)
    # TEST prepared phase only. Actual graph/source checks belong to the
    # PairedObservationPreparation tests, not this synthetic observer adapter.
    p.driver.sequence = SimpleNamespace(phase="awaiting-observer")
    calls = []

    def advance(uid):
        calls.append(uid)
        if failure:
            raise ValueError(failure)
        return "TEST-independent-metadata-only"

    p.driver.observer.advance_once = advance
    for n in p.nodes:
        for name in ("current", "bind", "activate", "start", "close"):
            monkeypatch.setattr(n.start.port, name, lambda *a: pytest.fail("native IO"))
        monkeypatch.setattr(n.start, "current_bootstrap", lambda: pytest.fail("native poll"))
    uid = p.nodes[0].expected["node_uid"]
    if failure:
        with pytest.raises(ValueError, match=failure):
            p.driver.advance_observer_once(uid)
    else:
        assert p.driver.advance_observer_once(uid) == "TEST-independent-metadata-only"
    assert calls == [uid] and all(n.child.poll() is None for n in p.nodes)
    assert not p.driver.admission_attempted and not p.driver.closed
    assert p.driver.sequence.phase == "awaiting-observer"


@pytest.mark.parametrize("fault", ["pid", "thread", "observer", "boot", "startup", "closed"])
def test_observer_pump_rejects_changed_owner_before_observer_io(pilot, monkeypatch, fault):
    p = pilot
    p.driver.sequence = SimpleNamespace(phase="awaiting-observer")
    p.driver.observer.advance_once = lambda _: pytest.fail("changed owner reached observer")
    if fault == "pid":
        monkeypatch.setattr(module.os, "getpid", lambda: p.driver.pid + 1)
    elif fault == "thread":
        monkeypatch.setattr(module.threading, "get_native_id", lambda: p.driver.tid + 1)
    elif fault == "observer":
        p.driver.observer = copy.copy(p.driver.observer)
    elif fault == "boot":
        p.driver.boots[next(iter(p.driver.boots))] = str(uuid4())
    elif fault == "startup":
        p.driver.startups[next(iter(p.driver.startups))] = p.nodes[1].start
    else:
        p.driver.closed = True
    with pytest.raises(ValueError, match="FirstPilotDriverRejected"):
        p.driver.advance_observer_once(p.nodes[0].expected["node_uid"])
    assert not p.events


def test_observer_pump_rejects_actual_fork_without_inherited_io(pilot):
    from test_runtime_observer_process_owner import reject_in_child

    pilot.driver.sequence = SimpleNamespace(phase="awaiting-observer")
    reject_in_child(
        lambda: pilot.driver.advance_observer_once(pilot.nodes[0].expected["node_uid"]),
        "FirstPilotDriverRejected",
    )
    assert not pilot.events


def admitted_progress(p, monkeypatch):
    """Real original CPU pipes; TEST admission/observer scheduling only."""
    bootstrap(p)
    monkeypatch.setattr(
        sequence,
        "admit",
        lambda *a, **kw: dict(
            deployment_id=a[2],
            group_id=str(uuid4()),
            start_requested=True,
            dispatch_confirmed=False,
        ),
    )
    p.driver.request_admission(
        None,
        None,
        str(uuid4()),
        str(uuid4()),
        1,
        {},
        None,
        None,
        None,
        network=None,
        policy_hashes={},
    )
    p.driver.sequence.phase = "awaiting-observer"  # TEST phase, not a native/graph proof.


def test_operating_reads_the_late_original_without_resend(pilot, monkeypatch):
    p = pilot
    admitted_progress(p, monkeypatch)
    p.driver.sequence.phase = "frontend-started"
    p.driver.sequence.started = set(p.driver.startups)
    uid, other = p.driver.startups
    port = p.driver.startups[uid].port
    request = dict(operation="observation-reference")
    sent = []

    def send(payload):
        sent.append(payload)
        port.pending = "operating"
        raise TimeoutError

    def receive():
        assert port.pending == "operating"
        port.pending = None
        return dict(operation="operating", authority=False)

    monkeypatch.setattr(port, "operating", send)
    monkeypatch.setattr(port, "receive_pending", receive)
    with pytest.raises(TimeoutError):
        p.driver.operate(uid, request)
    with pytest.raises(ValueError):
        p.driver.operate(uid, request)
    with pytest.raises(ValueError):
        p.driver.observe_operating(other)
    assert p.driver.observe_operating(uid) == dict(operation="operating", authority=False)
    assert sent == [request]
    (intent,) = p.root.glob("*-operating-intent.json")
    (returned,) = p.root.glob("*-operating-returned.json")
    assert json.loads(intent.read_bytes()) == dict(node_uid=uid, request=request)
    assert json.loads(returned.read_bytes())["node_uid"] == uid
    assert (returned.stat().st_mode & 0o777) == 0o600


def test_operating_requires_full_frontend_and_an_existing_operation(pilot, monkeypatch):
    p = pilot
    admitted_progress(p, monkeypatch)
    uid = next(iter(p.driver.startups))
    monkeypatch.setattr(p.driver.startups[uid].port, "operating", lambda _: pytest.fail("sent"))
    with pytest.raises(ValueError):
        p.driver.operate(uid, {"operation": "observation-reference"})
    p.driver.sequence.phase = "frontend-started"
    p.driver.sequence.started = set(p.driver.startups)
    with pytest.raises(ValueError):
        p.driver.operate(uid, {"operation": "create"})
    assert not list(p.root.glob("*-operating-intent.json"))


@pytest.mark.parametrize("rounds", [0, -1, 65, True, 1.5, None])
def test_bounded_progress_invalid_budget_never_reaches_provider(pilot, monkeypatch, rounds):
    p = pilot
    admitted_progress(p, monkeypatch)
    p.driver.observer.advance_once = lambda _: pytest.fail("invalid budget reached provider")
    before = list(p.root.glob("*.json"))
    with pytest.raises(ValueError, match="FirstPilotDriverRejected"):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=rounds)
    assert list(p.root.glob("*.json")) == before and not p.driver.progressing


def test_bounded_progress_pending_resumes_same_sequence_without_native_poll_or_admission(
    pilot, monkeypatch
):
    p = pilot
    admitted_progress(p, monkeypatch)
    original = p.driver.sequence
    calls = []
    p.driver.observer.advance_once = lambda uid: calls.append(uid) or "StagePending"
    for startup in p.driver.startups.values():
        monkeypatch.setattr(startup.port, "current", lambda: pytest.fail("premature native poll"))
    monkeypatch.setattr(sequence, "admit", lambda *a, **kw: pytest.fail("admission replay"))
    for rounds in (2, 1):
        result = p.driver.progress_prepared(None, lambda _: [], max_rounds=rounds)
        assert result["rounds"] == rounds and result["observation_pending"]
        assert not result["frontend_requested"] and not result["physical_or_accounting_authority"]
        assert result["elapsed_ms"] >= 0
    assert calls == list(p.driver.startups) * 3
    assert p.driver.sequence is original and not p.driver.progressing
    assert all(n.child.poll() is None for n in p.nodes)


@pytest.mark.parametrize("index", [0, 1])
@pytest.mark.parametrize("error", [OSError, TimeoutError, ValueError])
def test_bounded_progress_provider_error_never_replays_or_launches(
    pilot, monkeypatch, index, error
):
    p = pilot
    admitted_progress(p, monkeypatch)
    calls, uids = [], list(p.driver.startups)

    def advance(uid):
        calls.append(uid)
        if uid == uids[index]:
            raise error("TEST-provider-detail-not-for-transcript")
        return "PublisherObjectsCurrent"

    p.driver.observer.advance_once = advance
    monkeypatch.setattr(p.driver, "launch_once", lambda: pytest.fail("partial round launch"))
    with pytest.raises(error):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=64)
    assert calls == uids[: index + 1] and not p.driver.progressing
    assert all(n.child.poll() is None for n in p.nodes)
    assert b"TEST-provider-detail-not-for-transcript" not in b"".join(
        path.read_bytes() for path in p.root.glob("*.json")
    )


def test_bounded_progress_labels_only_trigger_existing_fresh_launch_check(pilot, monkeypatch):
    p = pilot
    admitted_progress(p, monkeypatch)
    calls, available = [], [False]
    p.driver.observer.advance_once = lambda uid: (
        calls.append(("metadata", uid)) or "PublisherObjectsCurrent"
    )

    def launch():
        calls.append(("fresh-launch-check", None))
        if available[0]:
            p.driver.sequence.phase = "frontend-started"
        return available[0]

    monkeypatch.setattr(p.driver, "launch_once", launch)
    assert p.driver.progress_prepared(None, lambda _: [], max_rounds=1)["observation_pending"]
    available[0] = True
    result = p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert result["frontend_requested"] and not result["physical_or_accounting_authority"]
    assert calls == [("metadata", u) for u in p.driver.startups] + [
        ("fresh-launch-check", None)
    ] + [("metadata", u) for u in p.driver.startups] + [("fresh-launch-check", None)]
    with pytest.raises(ValueError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)


@pytest.mark.parametrize("phase", ["prepared", "uncertain", "frontend-started", "restored"])
def test_bounded_progress_terminal_or_uncertain_phase_never_creates(pilot, monkeypatch, phase):
    p = pilot
    admitted_progress(p, monkeypatch)
    p.driver.sequence.phase = phase
    p.driver.observer.advance_once = lambda _: pytest.fail("invalid phase reached provider")
    with pytest.raises(ValueError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert not p.driver.progressing


def test_bounded_progress_no_admission_and_reentrancy_are_rejected(pilot, monkeypatch):
    p = pilot
    with pytest.raises(ValueError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    admitted_progress(p, monkeypatch)
    calls = []

    def advance(uid):
        calls.append(uid)
        with pytest.raises(ValueError):
            p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
        return "ObserverPending"

    p.driver.observer.advance_once = advance
    assert p.driver.progress_prepared(None, lambda _: [], max_rounds=1)["observation_pending"]
    assert calls == list(p.driver.startups) and not p.driver.progressing


@pytest.mark.parametrize("label", ["TEST-secret-not-allowed", None, True])
def test_bounded_progress_unexpected_provider_label_is_not_retained(pilot, monkeypatch, label):
    p = pilot
    admitted_progress(p, monkeypatch)
    calls = []
    p.driver.observer.advance_once = lambda uid: calls.append(uid) or label
    with pytest.raises(ValueError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert len(calls) == 1 and not p.driver.progressing
    assert b"TEST-secret-not-allowed" not in b"".join(
        path.read_bytes() for path in p.root.glob("*.json")
    )


def test_bounded_progress_sequence_replacement_during_provider_blocks_peer_and_launch(
    pilot, monkeypatch
):
    p = pilot
    admitted_progress(p, monkeypatch)
    old, calls = p.driver.sequence, []

    def advance(uid):
        calls.append(uid)
        p.driver.sequence = copy.copy(old)
        return "PublisherObjectsCurrent"

    p.driver.observer.advance_once = advance
    monkeypatch.setattr(p.driver, "launch_once", lambda: pytest.fail("replaced sequence launch"))
    with pytest.raises(ValueError, match="FirstPilotDriverRejected"):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert len(calls) == 1 and not p.driver.progressing
    p.driver.sequence = old  # TEST cleanup only, no resumed/reconstructed native actor.


def test_bounded_progress_native_failure_stops_rounds_and_cannot_relaunch(pilot, monkeypatch):
    p = pilot
    admitted_progress(p, monkeypatch)
    calls = []
    p.driver.observer.advance_once = lambda uid: calls.append(uid) or "PublisherObjectsCurrent"

    def fail():
        p.driver.sequence.phase = "uncertain"
        raise TimeoutError("TEST-native-reply-pending")

    monkeypatch.setattr(p.driver, "launch_once", fail)
    with pytest.raises(TimeoutError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=64)
    with pytest.raises(ValueError):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert calls == list(p.driver.startups) and not p.driver.progressing


@pytest.mark.parametrize("fault", ["pid", "thread", "observer", "boot", "startup", "closed"])
def test_bounded_progress_wrong_owner_rejected_before_any_provider(pilot, monkeypatch, fault):
    p = pilot
    p.driver.observer.advance_once = lambda _: pytest.fail("wrong owner provider IO")
    if fault == "pid":
        monkeypatch.setattr(module.os, "getpid", lambda: p.driver.pid + 1)
    elif fault == "thread":
        monkeypatch.setattr(module.threading, "get_native_id", lambda: p.driver.tid + 1)
    elif fault == "observer":
        p.driver.observer = copy.copy(p.driver.observer)
    elif fault == "boot":
        p.driver.boots[next(iter(p.driver.boots))] = str(uuid4())
    elif fault == "startup":
        p.driver.startups[next(iter(p.driver.startups))] = p.nodes[1].start
    else:
        p.driver.closed = True
    with pytest.raises(ValueError, match="FirstPilotDriverRejected"):
        p.driver.progress_prepared(None, lambda _: [], max_rounds=1)
    assert not p.events


def test_bounded_progress_actual_fork_never_uses_inherited_originals(pilot):
    from test_runtime_observer_process_owner import reject_in_child

    reject_in_child(
        lambda: pilot.driver.progress_prepared(None, lambda _: [], max_rounds=1),
        "FirstPilotDriverRejected",
    )
    assert not pilot.events


@pytest.mark.parametrize("initially_ready", [True, False])
def test_bounded_progress_real_sequence_graph_and_cpu_pipes_keep_all_ready_barriers(
    factory, submitted, tmp_path, monkeypatch, initially_ready
):
    """Real sequence/CPU transport, TEST cluster/observer/native effects only."""
    group, pods, old_boots = submitted
    nodes = [factory(), factory()]
    raw = json.dumps((group, pods))
    for old_uid, node in zip(old_boots, nodes, strict=True):
        raw = raw.replace(old_uid, node.expected["node_uid"])
    group, pods = json.loads(raw)
    group.update(
        deployment_id=str(uuid4()), deadline=(datetime.now(UTC) + timedelta(seconds=60)).isoformat()
    )
    events, rounds = [], {}

    class Observer:
        available = initially_ready

        def preflight(self):
            events.append("preflight")

        def prepare(self, value, actual_pods, boots):
            assert value == group and actual_pods == pods
            assert set(boots) == set(driver.startups)
            events.append("prepare")

        def advance_once(self, uid):
            rounds[uid] = rounds.get(uid, 0) + 1
            events.append(("metadata", uid))
            return "RegistrationConfirmed" if rounds[uid] == 1 else "PublisherObjectsCurrent"

        def ready(self, *args):
            events.append("fresh-ready")
            return self.available

    observer = Observer()
    starts = {n.expected["node_uid"]: n.start for n in nodes}
    boots = {n.expected["node_uid"]: n.expected["boot_id"] for n in nodes}
    driver = module.FirstPilotDriver(starts, observer, boots, tmp_path / "integrated")
    bootstrap(SimpleNamespace(driver=driver, nodes=nodes))
    monkeypatch.setattr(
        sequence,
        "admit",
        lambda *a, **kw: dict(
            deployment_id=group["deployment_id"],
            group_id=group["id"],
            start_requested=True,
            dispatch_confirmed=False,
        ),
    )
    driver.request_admission(
        None,
        None,
        group["deployment_id"],
        str(uuid4()),
        1,
        {},
        None,
        None,
        None,
        network=None,
        policy_hashes={},
    )
    # These explicit TEST callbacks do not claim native/GPU permission. Current
    # polls and the real sequence's repeated Ready/graph/deadline checks stay live.
    for uid, startup in starts.items():
        for operation in (
            "bind",
            "activate",
            "observe_activation",
            "start",
            "stop",
            "restore",
            "restored_ready",
        ):
            monkeypatch.setattr(
                startup.port, operation, lambda *a, u=uid, op=operation: events.append((op, u))
            )
    owner = SimpleNamespace(serving_group=lambda _: copy.deepcopy(group))

    def read_pods(_):
        return copy.deepcopy(pods)

    first = driver.progress_prepared(owner, read_pods, max_rounds=2)
    if not initially_ready:
        assert first["observation_pending"] and driver.sequence.phase == "awaiting-observer"
        assert not driver.sequence.activated and not driver.sequence.started
        observer.available = True
        first = driver.progress_prepared(owner, read_pods, max_rounds=1)
    assert first["frontend_requested"] and not first["physical_or_accounting_authority"]
    assert driver.sequence.phase == "frontend-started"
    assert events.count("prepare") == 1
    # Each bind and activation rechecks the observer. The CRI handoff then
    # proceeds directly while the replacement kubelet is waiting for it.
    assert events.count("fresh-ready") == (4 if initially_ready else 5)
    for uid in starts:
        for operation in ("bind", "activate"):
            assert events[events.index((operation, uid)) - 1] == "fresh-ready"
        assert events[events.index(("start", uid)) - 1] == ("observe_activation", uid)
    assert driver.sequence.activated == driver.sequence.started == set(starts)
    driver.rollback()
    driver.close()
    for node in nodes:
        node.child.wait(timeout=5)
    assert all(v["terminal_exit_code"] == 0 for v in driver.observe_closed().values())


@pytest.mark.parametrize("index", [0, 1])
def test_native_current_failure_still_blocks_admission_before_any_effect(pilot, monkeypatch, index):
    p = pilot
    bootstrap(p)
    monkeypatch.setattr(sequence, "admit", lambda *a, **kw: pytest.fail("admission IO"))

    def fail():
        raise OSError("TEST-original-current-unverified")

    monkeypatch.setattr(p.nodes[index].start, "current_bootstrap", fail)
    with pytest.raises(OSError, match="TEST-original-current-unverified"):
        p.driver.request_admission()
    assert not p.driver.admission_attempted and p.driver.sequence is None
    assert all(n.child.poll() is None for n in p.nodes)


def test_driver_cannot_borrow_one_child_as_two_node_owners(factory, tmp_path):
    value = factory()
    observer = SimpleNamespace(
        preflight=lambda: None,
        prepare=lambda *a: None,
        ready=lambda *a: False,
        advance_once=lambda *a: None,
    )
    uid = value.expected["node_uid"]
    other = str(uuid4())
    with pytest.raises(ValueError):
        module.FirstPilotDriver(
            {uid: value.start, other: value.start},
            observer,
            {uid: value.expected["boot_id"], other: value.expected["boot_id"]},
            tmp_path / "rejected",
        )


def test_driver_lost_original_poll_can_stop_known_central_group_without_closing_child(
    pilot, monkeypatch
):
    p = pilot
    bootstrap(p)
    deployment, group = str(uuid4()), str(uuid4())
    monkeypatch.setattr(
        sequence,
        "admit",
        lambda *a, **kw: dict(
            deployment_id=deployment,
            group_id=group,
            start_requested=True,
            dispatch_confirmed=False,
        ),
    )
    p.driver.request_admission(
        None,
        None,
        deployment,
        str(uuid4()),
        1,
        {},
        None,
        None,
        None,
        network=None,
        policy_hashes={},
    )
    port = p.nodes[0].start.port
    monkeypatch.setattr(
        port, "current", lambda: (_ for _ in ()).throw(OSError("TEST-original-unverified"))
    )
    assert not p.driver.observe_originals_once()
    calls = []
    owner = SimpleNamespace(
        serving_group=lambda _: dict(id=group, deployment_id=deployment, state="ApiAbsent"),
        serving_deployment=lambda _: dict(id=deployment, revision=6, state="ExecutionUnknown"),
        stop_serving=lambda *a: (
            calls.append(a) or dict(id=deployment, revision=6, state="ExecutionUnknown")
        ),
    )
    assert p.driver.stop_group_once(owner, 6, str(uuid4()))["state"] == "ExecutionUnknown"
    assert not p.driver.observe_stop_once(owner)["physical_or_accounting_authority"]
    assert len(calls) == 1 and all(n.child.poll() is None for n in p.nodes)
