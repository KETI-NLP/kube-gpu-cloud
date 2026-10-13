"""Real CPU pipe bootstrap, TEST native/observer/admission replies; no GPU authority."""

# ruff: noqa: F811
import copy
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
