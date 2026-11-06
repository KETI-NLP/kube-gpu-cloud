"""TEST transports: partial settings never become a sealed activation or GPU proof."""

# ruff: noqa: F811

import copy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from test_gateway_maintenance_resume import paused, put  # noqa: F401
from test_live_pilot_gateway_recovery import adapter  # noqa: F401
from test_pilot_gateway_bundle import prepared  # noqa: F401
from test_pilot_gateway_maintenance import active  # noqa: F401
from test_pilot_gateway_scope_handoff import case  # noqa: F401

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_recovery as core
from scripts import resume_pilot_gateway as resume
from scripts import retire_partial_gateway as retire


@pytest.fixture
def partial(paused):
    s = paused.session
    for step in core.ORDER:
        core.cas_step(s, s.directory, s.plan, step)
    frame = core.fresh_activation(s.plan, paused.a.case.graph.pods, paused.a.case.graph.sets)
    put(s.directory / "activation.private.json", frame)
    directory = s.directory / "activation-history"
    directory.mkdir(mode=0o700)
    history = install.Installer(
        directory,
        dict(
            contract=resume.live.CONTRACT,
            plan_sha256=s.plan["plan_sha256"],
            activation_sha256=digest(frame),
            namespace=s.plan["current_plan"]["namespace"],
        ),
    )
    first = frame["documents"][0]
    key = install.object_key(first)
    history.record(dict(type="CreateIntent", key=key, body_sha256=digest(first)))
    body = copy.deepcopy(first)
    body["metadata"].setdefault("annotations", {}).update(
        {
            "gpu-platform.dev/fresh-install-session": history.session,
            "gpu-platform.dev/fresh-install-body": digest(first),
        }
    )
    row = paused.a.transport.create(body)
    history.close()
    before = (directory / "install-history.sqlite").read_bytes()
    pins = retire.configuration_pins(s, s.directory, frame)
    # The actual failure was after CREATE but before a completed Created event.
    assert pins[0]["uid"] == row["metadata"]["uid"] and pins[0]["completed_CREATE_count"] == 0
    assert pins[1]["uid"] is None and pins[1]["intent_count"] == 0
    target = dict(
        s.value["CPU_target"],
        retired_uids=sorted(frame["Pod_UIDs"].values()),
        retired_addresses=["10.42.2.70", "10.42.2.71"],
    )
    paths = [
        s.directory / name
        for name in (
            resume.live.CONTEXT,
            "recovery-plan.json",
            "activation.private.json",
            "activation-history/install-history.sqlite",
        )
    ]
    origin = dict(directory=str(s.directory), files={str(p): resume.sha(p) for p in paths})
    value = retire.build(s.plan, frame, origin, pins, target, str(uuid4()))
    output = s.directory.parent / "partial-retirement"
    output.mkdir(mode=0o700)
    put(output / retire.PLAN, value)
    s.__class__ = retire.Session
    s.stop_directory, s.retirement = output, value
    s.stop_current = s.stack.enter_context(core.journal_guard(output))

    class Remote:
        guard = staticmethod(lambda _: s.guard_retirement())
        get = staticmethod(s.get)
        dry_run = staticmethod(s.dry_run)
        replace = staticmethod(lambda body: s.replace(body))

    def step(name):
        return core.guarded_cas_step(
            Remote(),
            output,
            value,
            name,
            contract=retire.CONTRACT,
            marker=retire.MARKER,
            order=retire.ORDER,
        )

    yield SimpleNamespace(
        paused=paused,
        session=s,
        plan=value,
        frame=frame,
        origin=origin,
        pins=pins,
        target=target,
        directory=output,
        step=step,
        history=directory / "install-history.sqlite",
        before=before,
        first=first,
    )


def test_partial_stop_two_CAS_reopen_replay_and_preserve_uncompleted_CREATE(partial):
    before = partial.paused.a.transport.posts
    for name in retire.ORDER:
        assert partial.step(name)["CAS"] == 1
    for name in retire.ORDER:
        assert partial.step(name)["CAS"] == 0
    assert partial.paused.a.transport.posts == before + 2
    assert partial.history.read_bytes() == partial.before
    assert not (partial.session.directory / "sealed.json").exists()
    assert (
        retire.configuration_pins(partial.session, partial.session.directory, partial.frame)
        == partial.pins
    )
    assert len(partial.session.remote.objects) > 0  # no original config or data deletion


def test_partial_frame_cannot_read_any_other_Secret_before_rejection(partial, monkeypatch):
    frame = copy.deepcopy(partial.frame)
    frame["documents"][0]["metadata"]["name"] = "test-unrelated-secret"
    calls = []
    monkeypatch.setattr(partial.session.remote, "get", lambda key: calls.append(key))
    with pytest.raises(ValueError, match="ConfigurationTargetsChanged"):
        retire.configuration_pins(partial.session, partial.session.directory, frame)
    assert calls == []


@pytest.mark.parametrize("when", ["before", "after"])
def test_partial_stop_lost_response_never_blind_resends(partial, monkeypatch, when):
    original = partial.session.replace

    def lost(body):
        if when == "after":
            original(body)
        raise TimeoutError("TEST lost stop response")

    monkeypatch.setattr(partial.session, "replace", lost)
    with pytest.raises(TimeoutError):
        partial.step("pause-api")
    before = partial.paused.a.transport.posts
    monkeypatch.setattr(partial.session, "replace", original)
    if when == "before":
        with pytest.raises(ValueError, match="OutcomeUnknownNoResend"):
            partial.step("pause-api")
    else:
        assert partial.step("pause-api")["CAS"] == 0
    assert partial.paused.a.transport.posts == before


@pytest.mark.parametrize(
    "fault",
    [
        "authority",
        "config_UID",
        "config_body",
        "history",
        "source",
        "sealed",
        "stop_plan",
        "unexplained_zero",
    ],
)
def test_partial_retirement_refuses_changed_roots_before_effect(partial, fault):
    s = partial.session
    a = partial.paused.a
    if fault == "authority":
        a.state.revoked = True
    elif fault in {"config_UID", "config_body"}:
        row = a.transport.objects[tuple(install.object_key(partial.first))]
        if fault == "config_UID":
            # With an uncompleted CREATE the observed UID is still pinned by the stop plan.
            row["metadata"]["uid"] = str(uuid4())
        else:
            row["data"]["config.json"] = "changed"
    elif fault == "history":
        with partial.history.open("ab") as f:
            f.write(b"changed")
    elif fault == "source":
        with (s.directory / "activation.private.json").open("ab") as f:
            f.write(b" ")
    elif fault == "sealed":
        put(s.directory / "sealed.json", {})
    elif fault == "stop_plan":
        put(partial.directory / retire.PLAN, {})
    else:
        row = a.transport.objects[tuple(partial.plan["changes"]["pause-api"]["key"])]
        row["spec"]["replicas"] = 0
    before = a.transport.posts
    with pytest.raises(ValueError):
        partial.step("pause-api")
    assert a.transport.posts == before


@pytest.mark.parametrize(
    "fault", ["boot", "node", "Pod_UID", "namespace", "config_coverage", "source_coverage"]
)
def test_partial_retirement_pure_plan_has_no_other_target_or_origin(partial, fault):
    target = copy.deepcopy(partial.target)
    pins = copy.deepcopy(partial.pins)
    origin = copy.deepcopy(partial.origin)
    if fault in {"boot", "node", "Pod_UID", "namespace"}:
        if fault == "Pod_UID":
            target["retired_uids"][0] = str(uuid4())
        else:
            target[{"boot": "boot_id", "node": "node_uid", "namespace": "namespace"}[fault]] = str(
                uuid4()
            )
    elif fault == "config_coverage":
        pins.reverse()
    else:
        origin["files"].pop(next(iter(origin["files"])))
    with pytest.raises(ValueError):
        retire.build(partial.session.plan, partial.frame, origin, pins, target, str(uuid4()))
