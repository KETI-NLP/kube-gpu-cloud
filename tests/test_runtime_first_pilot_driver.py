"""Real CPU pipe bootstrap, TEST native/observer/admission replies; no GPU authority."""

# ruff: noqa: F811
import copy
import hashlib
import json
import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_runtime_original_installer_startup import factory  # noqa: F401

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
