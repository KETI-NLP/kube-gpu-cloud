"""TEST Kubernetes/graph; real journals, fresh API/PG fixtures, no native authority."""

# ruff: noqa: F811
import copy
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from test_nri_s1_live_session_lifecycle import session_running, stage_terminal
from test_observer_outbox_reader import reader, scenario  # noqa: F401
from test_runtime_live_publisher_link import linked  # noqa: F401
from test_runtime_observer_ready_files import reader as ready_reader  # noqa: F401
from test_runtime_paired_observation_prepare import prepare, prepared  # noqa: F401

from scripts import runtime_observer_ready_files as files
from scripts import runtime_paired_observation_prepare as paired


def observer_pod(r):
    return r.reads.api.objects[
        files.lifecycle._path(r.reads.journal.plan[files.lifecycle.SESSION_INDEX])
    ]


def test_before_read_pending_has_no_helper_or_journal_effect_and_fresh_resume(ready_reader):
    r = ready_reader
    pod = observer_pod(r)
    snapshot = r.reads.journal.snapshot()
    pod["status"]["containerStatuses"][0]["ready"] = False
    with pytest.raises(files.RuntimeReadyPending):
        r.value()
    assert r.calls == [] and r.reads.journal.snapshot() == snapshot
    pod["status"]["containerStatuses"][0]["ready"] = True
    assert r.value()[0] == r.s.receipts[r.node]
    assert len([a for a, _ in r.calls if a[0] == "exec"]) == 1
    assert r.reads.journal.snapshot() == snapshot


def test_ready_pending_race_after_actual_read_never_returns_cached_ready(ready_reader):
    r = ready_reader
    pod = observer_pod(r)
    run = r.value.kubernetes._run
    snapshot = r.reads.journal.snapshot()

    def race(args, *, body=None):
        raw = run(args, body=body)
        if args[0] == "exec":
            pod["status"]["containerStatuses"][0]["ready"] = False
        return raw

    r.value.kubernetes._run = race
    with pytest.raises(files.RuntimeReadyPending):
        r.value()
    assert r.reads.journal.snapshot() == snapshot
    r.value.kubernetes._run = run
    pod["status"]["containerStatuses"][0]["ready"] = True
    assert r.value()[0] == r.s.receipts[r.node]
    assert len([a for a, _ in r.calls if a[0] == "exec"]) == 2


@pytest.mark.parametrize("fault", ["UID", "restart", "spec"])
def test_helper_drift_with_pending_is_an_error_not_a_scheduling_result(ready_reader, fault):
    r = ready_reader
    run = r.value.kubernetes._run

    def race(args, *, body=None):
        raw = run(args, body=body)
        if args[0] == "exec":
            observer_pod(r)["status"]["containerStatuses"][0]["ready"] = False
            if fault == "UID":
                r.pod["metadata"]["uid"] = str(uuid4())
            elif fault == "restart":
                r.pod["status"]["containerStatuses"][0]["restartCount"] = 1
            else:
                r.pod["spec"]["hostNetwork"] = True
        return raw

    r.value.kubernetes._run = race
    with pytest.raises(ValueError) as error:
        r.value()
    assert not isinstance(error.value, files.RuntimeReadyPending)


@pytest.mark.parametrize("value", [None, 0, "false", [], {}])
def test_malformed_ready_is_not_pending(ready_reader, monkeypatch, value):
    original = files.lifecycle.observe_session_ready

    def malformed(*args, **kw):
        result = original(*args, **kw)
        result["observer_ready"] = value
        return result

    monkeypatch.setattr(files.lifecycle, "observe_session_ready", malformed)
    with pytest.raises(ValueError) as error:
        ready_reader.value()
    assert not isinstance(error.value, files.RuntimeReadyPending)
    assert not ready_reader.calls


@pytest.mark.parametrize("terminal", [True, None, 0, "false"])
def test_terminal_or_malformed_terminal_never_becomes_pending(ready_reader, monkeypatch, terminal):
    original = files.lifecycle.observe_session_ready

    def invalid(*args, **kw):
        result = original(*args, **kw)
        result.update(observer_ready=False, terminal_observed=terminal)
        return result

    monkeypatch.setattr(files.lifecycle, "observe_session_ready", invalid)
    with pytest.raises(ValueError) as error:
        ready_reader.value()
    assert not isinstance(error.value, files.RuntimeReadyPending)
    assert not ready_reader.calls


def test_pending_link_leaves_same_publisher_journal_without_post_then_creates_once(linked):
    s = linked
    s.link.dry_run()
    original = s.link.read_runtime_ready
    before = s.journal.snapshot()

    def pending():
        raise files.RuntimeReadyPending()

    s.link.read_runtime_ready = pending
    with pytest.raises(files.RuntimeReadyPending):
        s.link.create_next()
    assert s.journal.snapshot() == before
    assert not any(c[0] == "create" for c in s.api.calls)
    s.link.read_runtime_ready = original
    s.link.create_next()
    assert len([c for c in s.api.calls if c[0] == "create"]) == 1


def at_publisher(p, monkeypatch):
    prepare(p)
    uid = next(iter(p.value.nodes))
    node = p.value.nodes[uid]
    assert p.value.advance_once(uid) == "RegistrationConfirmed"
    for _ in range(6):
        assert p.value.advance_once(uid) == "NRIObjectCreated"
    stage_terminal(node.api, node.journal)
    assert p.value.advance_once(uid) == "StageAccepted"
    assert p.value.advance_once(uid) == "ObserverCreated"
    session_running(node.api, node.journal)
    monkeypatch.setattr(
        paired.nri, "observe_session_ready", lambda *a, **kw: dict(observer_ready=True)
    )
    node.publisher.initialized = lambda _: True
    return uid, node


@pytest.mark.parametrize("already_created", [0, 1, 2, 3])
def test_inner_pending_preserves_partial_prefix_and_next_round_creates_only_next(
    prepared, monkeypatch, already_created
):
    p = prepared
    uid, node = at_publisher(p, monkeypatch)
    for _ in range(already_created):
        assert p.value.advance_once(uid) == "PublisherObjectCreated"
    before = node.publisher.journal.snapshot()
    calls = copy.deepcopy(node.publisher.api.calls)
    central = copy.deepcopy(p.calls)

    def pending(_):
        raise files.RuntimeReadyPending()

    node.publisher.initialized = pending
    assert p.value.advance_once(uid) == "ObserverPending"
    assert node.publisher.journal.snapshot() == before and node.publisher.api.calls == calls
    assert p.value.phase == "prepared" and not p.value.cleanup_started
    assert all(method == "GET" for method, *_ in p.calls[len(central) :])
    node.publisher.initialized = lambda _: True
    assert p.value.advance_once(uid) == "PublisherObjectCreated"
    assert len([c for c in node.publisher.api.calls if c[0] == "create"]) == already_created + 1


@pytest.mark.parametrize("error", [ValueError("identity drift"), OSError("unknown I/O")])
def test_other_initializer_errors_are_never_reclassified_or_retried(prepared, monkeypatch, error):
    p = prepared
    uid, node = at_publisher(p, monkeypatch)
    before = node.publisher.journal.snapshot()

    def failed(_):
        raise error

    node.publisher.initialized = failed
    with pytest.raises(type(error)) as caught:
        p.value.advance_once(uid)
    assert caught.value is error and node.publisher.journal.snapshot() == before
    assert not any(c[0] == "create" for c in node.publisher.api.calls)


def test_pending_cannot_hide_a_changed_publisher_journal(prepared, monkeypatch):
    p = prepared
    uid, node = at_publisher(p, monkeypatch)
    create = node.publisher.create_next

    def unsafe_provider():
        create()
        raise files.RuntimeReadyPending()

    monkeypatch.setattr(node.publisher, "create_next", unsafe_provider)
    with pytest.raises(ValueError, match="PairedObservationPreparationRejected"):
        p.value.advance_once(uid)
    assert len([c for c in node.publisher.api.calls if c[0] == "create"]) == 1


def test_pending_still_rechecks_actual_user_graph_before_return(prepared, monkeypatch):
    p = prepared
    uid, node = at_publisher(p, monkeypatch)

    def changed(_):
        p.s.live[1][0]["metadata"]["uid"] = str(uuid4())
        raise files.RuntimeReadyPending()

    node.publisher.initialized = changed
    with pytest.raises(ValueError) as error:
        p.value.advance_once(uid)
    assert not isinstance(error.value, files.RuntimeReadyPending)
    assert not any(c[0] == "create" for c in node.publisher.api.calls)


def test_foreign_thread_cannot_resume_pending_original(prepared, monkeypatch):
    p = prepared
    uid, node = at_publisher(p, monkeypatch)
    before = node.publisher.journal.snapshot()
    calls = copy.deepcopy(node.publisher.api.calls)
    with ThreadPoolExecutor(max_workers=1) as worker:
        future = worker.submit(p.value.advance_once, uid)
        with pytest.raises(ValueError, match="PairedObservationPreparationRejected"):
            future.result()
    assert node.publisher.journal.snapshot() == before and node.publisher.api.calls == calls
