"""TEST Kubernetes/source/host; actual SQLite/policy reads, no GPU authority."""

# ruff: noqa: F811
import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_live_observation_publisher_lifecycle import live as running_status
from test_runtime_live_publisher_link import linked, reader, ready_reader, scenario  # noqa: F401

from scripts import live_observation_publisher_lifecycle as publisher
from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import runtime_serving_observation_barrier as barrier
from scripts.runtime_observation_read_batch import OriginalObservationReadBatch


@pytest.fixture
def batch(linked, ready_reader):
    s, files = linked, ready_reader
    assert files.reads.journal is s.reader.reads.journal
    s.link.dry_run()
    for _ in range(4):
        s.link.create_next()
    running_status(s.api, s.journal)
    s.link.read_runtime_ready = files.value
    value = OriginalObservationReadBatch(files.value, s.link)
    files.calls.clear()
    s.reader.calls.clear()
    return SimpleNamespace(value=value, files=files, linked=s, source=s.reader.reads)


def count_ready(monkeypatch):
    calls = []
    original = lifecycle.observe_session_ready

    def observe(*args, **kwargs):
        calls.append(args[1].header["source_id"])
        return original(*args, **kwargs)

    monkeypatch.setattr(lifecycle, "observe_session_ready", observe)
    return calls


def test_same_exact_reads_and_checks_with_two_not_seven_NRI_sandwich_reads(batch, monkeypatch):
    b = batch
    calls = count_ready(monkeypatch)
    report = lifecycle.observe_session_ready(
        b.source.api,
        b.source.journal,
        expected_subject=b.source.journal.header["expected_subject"],
        expected_event_head=b.source.journal.snapshot()["event_head"],
    )
    ready, plan = b.files.value()
    prefix = b.linked.link.read_published_prefix(
        ready["session_id"], ready["sequence"], ready["head"]
    )
    assert len(calls) == 7
    expected = dict(report=report, ready=ready, plan=plan, prefix=prefix)
    old_execs = sum(a[0] == "exec" for a, _ in b.files.calls + b.linked.reader.calls)
    assert old_execs == 3
    b.files.calls.clear()
    b.linked.reader.calls.clear()
    calls.clear()
    assert b.value() == expected
    assert len(calls) == 2
    assert sum(a[0] == "exec" for a, _ in b.files.calls + b.linked.reader.calls) == old_execs
    assert not b.value.reading
    assert not prefix["accounting_eligible"] and not prefix["execution_enabled"]


def test_relay_rechecks_receipt_files_and_prefix_without_kubelet(batch, monkeypatch):
    b = batch
    files = b.value.files
    reader = b.value.link.reader
    report = files.observe_ready(files.journal.snapshot()["event_head"])
    result, _ = files._read_original(report)
    ready = result["ready"]
    args = (report, ready["session_id"], ready["sequence"], ready["head"])
    prefixes = {
        published: reader._read_original_contents(*args, published=published)
        for published in (False, True)
    }
    coordinator = json.loads(
        b.source.api.logs_scoped(
            files.journal.target["system_namespace"],
            files.journal.plan[lifecycle.SESSION_INDEX]["metadata"]["name"],
            "socket-coordinator",
        )
    )
    operations = []

    def relay(request):
        operations.append(request["operation"])
        assert request["registered"] == files.registered
        if request["operation"] == "coordinator":
            return coordinator
        if request["operation"] == "files":
            return result
        return prefixes[request["published"]]

    files.relay, files.relay_pin = relay, id(relay)
    reader.relay_files, reader.relay_files_pin = files, id(files)
    value = OriginalObservationReadBatch(files, b.value.link)
    monkeypatch.setattr(b.source.api, "logs_scoped", lambda *_: pytest.fail("kubelet log"))
    b.files.calls.clear()
    b.linked.reader.calls.clear()
    assert value()["prefix"]["synchronized_prefix_current"]
    assert operations == ["coordinator", "files", "prefix", "prefix", "coordinator"]
    assert not any(command[0] == "exec" for command, _ in b.files.calls + b.linked.reader.calls)


def test_two_cross_node_rounds_use_one_source_before_after_and_fresh_next_call(batch, monkeypatch):
    b = batch
    calls = count_ready(monkeypatch)
    sources = dict(b.linked.reader.s.sources)
    uid = b.source.binding["node"]["uid"]
    sources[uid] = replace(
        sources[uid],
        read_current_batch=b.value,
        read_runtime_ready=lambda: pytest.fail("must use original checked batch"),
        read_published_prefix=lambda *_: pytest.fail("must use original checked batch"),
    )
    s = b.linked.reader.s
    for _ in range(2):
        calls.clear()
        assert barrier.serving_observation_ready(
            s.owner, s.read_pods, s.read_lws, s.group, s.pods, s.boots, sources
        )
        assert len(calls) == 2  # One begin+finish, not two per read round.
        assert not b.value.reading
    assert sum(a[0] == "exec" for a, _ in b.files.calls + b.linked.reader.calls) == 12


def test_two_rounds_bracket_original_publisher_once_and_still_read_all_contents(batch, monkeypatch):
    b = batch
    calls = []
    original = publisher.running

    def running(*args):
        calls.append((args[0], args[1], args[2]))
        return original(*args)

    monkeypatch.setattr(publisher, "running", running)
    # Legacy per-round path: three publisher checks for each actual read round.
    for _ in range(2):
        receipt, _ = b.files.value()
        report = lifecycle.observe_session_ready(
            b.source.api,
            b.source.journal,
            expected_subject=b.source.journal.header["expected_subject"],
            expected_event_head=b.source.journal.snapshot()["event_head"],
        )
        b.linked.link._read_original_prefix(report, receipt)
    assert len(calls) == 6
    expected_execs = len([a for a, _ in b.files.calls + b.linked.reader.calls if a[0] == "exec"])
    b.files.calls.clear()
    b.linked.reader.calls.clear()
    for _ in range(2):
        calls.clear()
        context = b.value.begin()
        try:
            for _round in range(2):
                result = context.read()
                assert result["prefix"]["synchronized_prefix_current"]
            context.finish()
        finally:
            context.close()
        assert (
            calls
            == [(b.linked.api, b.linked.journal, b.linked.journal.snapshot()["event_head"])] * 2
        )
    assert (
        len([a for a, _ in b.files.calls + b.linked.reader.calls if a[0] == "exec"])
        == expected_execs * 2
    )


@pytest.mark.parametrize(
    "fault", ["UID", "spec", "restart", "permission", "node", "head", "binding"]
)
def test_original_publisher_post_read_drift_poisoned_and_never_grants_ready(batch, fault):
    from scripts import run_observation_node_relay as relay

    b = batch
    context = b.value.begin()
    try:
        assert context.read()["prefix"]["synchronized_prefix_current"]
        pod = b.linked.api.objects[relay.path(b.linked.journal.items[-1])]
        if fault == "UID":
            pod["metadata"]["uid"] = str(uuid4())
        elif fault == "spec":
            pod["spec"]["containers"][0]["image"] += "-foreign"
        elif fault == "restart":
            pod["status"]["containerStatuses"][0]["restartCount"] = 1
        elif fault == "permission":
            b.linked.api.permission = False
        elif fault == "node":
            b.linked.api.node_current = False
        elif fault == "binding":
            b.linked.link.reader.publisher = (object(), b.linked.journal)
        else:
            b.linked.link.delete_next()  # Same journal changes; no stale head accepted.
        with pytest.raises((ValueError, PermissionError)):
            context.finish()
        with pytest.raises(ValueError):
            context.read()
    finally:
        if fault == "binding":
            b.linked.link.reader.publisher = (b.linked.api, b.linked.journal)
        context.close()
    assert not b.value.reading


def test_pending_publisher_cannot_upgrade_within_same_two_round_context(batch):
    from scripts import run_observation_node_relay as relay

    b = batch
    pod = b.linked.api.objects[relay.path(b.linked.journal.items[-1])]
    pod["status"]["containerStatuses"][0]["ready"] = False
    context = b.value.begin()
    try:
        assert not context.read()["prefix"]["synchronized_prefix_current"]
        running_status(b.linked.api, b.linked.journal)
        assert not context.read()["prefix"]["synchronized_prefix_current"]
        context.finish()
    finally:
        context.close()
    assert not b.linked.reader.calls  # No local/published reads on Pending's behalf.
    assert b.value()["prefix"]["synchronized_prefix_current"]  # Fresh entire call only.


@pytest.mark.parametrize("field", ["publisher_head", "publisher_ready"])
def test_publisher_context_policy_tamper_stays_poisoned_even_after_restore(batch, field):
    context = batch.value.begin()
    try:
        context.read()
        before = getattr(context, field)
        setattr(context, field, "b" * 64 if field == "publisher_head" else False)
        with pytest.raises(ValueError):
            context.finish()
        setattr(context, field, before)
        with pytest.raises(ValueError):
            context.read()
        with pytest.raises(ValueError):
            context.finish()
    finally:
        context.close()


def test_rebound_publisher_api_cannot_replace_original_even_with_matching_reader_binding(batch):
    b = batch
    b.linked.link.api = object()
    b.linked.link.reader.publisher = (b.linked.link.api, b.linked.journal)
    with pytest.raises(ValueError):
        b.value.begin()
    assert not b.value.reading and not b.files.calls and not b.linked.reader.calls


@pytest.mark.parametrize("fault", ["subject", "permission", "observer", "helper", "publisher"])
def test_previous_success_never_caches_authority_or_objects_for_another_call(batch, fault):
    b = batch
    assert b.value()["prefix"]["synchronized_prefix_current"]
    if fault == "subject":
        b.source.api.subject = "foreign"
    elif fault == "permission":
        b.source.api.allowed = False
    elif fault == "observer":
        b.source.api.objects[lifecycle._path(b.source.journal.plan[lifecycle.SESSION_INDEX])][
            "status"
        ]["containerStatuses"][0]["ready"] = False
    elif fault == "helper":
        b.files.pod["metadata"]["uid"] = str(uuid4())
    else:
        b.linked.api.permission = False
    b.files.calls.clear()
    b.linked.reader.calls.clear()
    if fault == "observer":
        # Same original, merely not ready: deny without private IO, not authority.
        result = b.value()
        assert not result["report"]["observer_ready"]
        assert result["ready"] is result["plan"] is result["prefix"] is None
        assert not b.files.calls and not b.linked.reader.calls
    else:
        with pytest.raises((ValueError, PermissionError)):
            b.value()
    assert not b.value.reading


@pytest.mark.parametrize(
    "fault",
    [
        "observer-UID",
        "helper-UID",
        "registration",
        "files-policy",
        "head",
        "permission",
        "source-response",
        "publisher-UID",
    ],
)
def test_mid_read_drift_fails_closed_without_native_write_or_retry(batch, monkeypatch, fault):
    b = batch
    run = b.files.value.kubernetes._run
    original_snapshot = b.source.journal.snapshot
    changed = False

    def snapshot():
        value = original_snapshot()
        if changed and fault == "head":
            value["event_head"] = "b" * 64
        return value

    monkeypatch.setattr(b.source.journal, "snapshot", snapshot)

    def modified(args, *, body=None):
        nonlocal changed
        raw = run(args, body=body)
        if args[0] == "exec":
            changed = True
            if fault == "observer-UID":
                b.source.api.objects[
                    lifecycle._path(b.source.journal.plan[lifecycle.SESSION_INDEX])
                ]["metadata"]["uid"] = str(uuid4())
            elif fault == "helper-UID":
                b.files.pod["metadata"]["uid"] = str(uuid4())
            elif fault == "registration":
                b.linked.reader.value.registered["registration"]["epoch"] = str(uuid4())
            elif fault == "files-policy":
                b.files.value.prefix += "-foreign"
            elif fault == "permission":
                b.source.api.allowed = False
            elif fault == "publisher-UID":
                b.linked.api.objects[next(k for k in b.linked.api.objects if "/pods/" in k)][
                    "metadata"
                ]["uid"] = str(uuid4())
            elif fault == "source-response":
                original = b.linked.reader.value.kubernetes._run

                def bad(args, *, body=None):
                    answer = original(args, body=body)
                    if args[0] == "exec":
                        value = json.loads(answer)
                        value["local_ACK_writes"] = 1
                        return json.dumps(value).encode()
                    return answer

                b.linked.reader.value.kubernetes._run = bad
        return raw

    monkeypatch.setattr(b.files.value.kubernetes, "_run", modified)
    with pytest.raises((ValueError, PermissionError)):
        b.value()
    assert sum(a[0] == "exec" for a, _ in b.files.calls) == 1
    assert not any(method not in {"GET", "POST", "LOG"} for method, _ in b.source.api.calls)


def test_read_context_is_bounded_not_reentrant_or_reusable_after_finish(batch):
    b = batch.value
    active = b.begin()
    try:
        with pytest.raises(ValueError):
            b.begin()
        first = active.read()
        second = active.read()
        assert first == second
        with pytest.raises(ValueError):
            active.read()
        active.finish()
        with pytest.raises(ValueError):
            active.read()
        with pytest.raises(ValueError):
            active.finish()
        with pytest.raises(ValueError):
            b.begin()
    finally:
        active.close()
    active.close()
    assert b() == first
    first["ready"]["head"] = "b" * 64
    assert b()["ready"]["head"] != first["ready"]["head"]


def test_thread_reuse_rejected_before_journal_or_private_IO(batch):
    before = (len(batch.files.calls), len(batch.linked.reader.calls))
    with ThreadPoolExecutor(max_workers=1) as pool:
        with pytest.raises(ValueError):
            pool.submit(batch.value).result()
    assert (len(batch.files.calls), len(batch.linked.reader.calls)) == before


def test_fork_reuse_rejected_before_inherited_journal_or_private_IO(batch):
    read_fd, write_fd = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(read_fd)
        try:
            batch.value()
        except ValueError:
            os.write(write_fd, b"blocked")
        finally:
            os._exit(0)
    os.close(write_fd)
    try:
        assert os.read(read_fd, 16) == b"blocked"
    finally:
        os.close(read_fd)
        assert os.waitpid(child, 0)[1] == 0


def test_fresh_context_after_aborted_read_still_checks_current_permission(batch):
    read = batch.value.begin()
    read.read()
    read.close()  # No finished/Ready result, no observer/native close.
    batch.source.api.allowed = False
    with pytest.raises(ValueError):
        batch.value()


@pytest.mark.parametrize("when", ["begin", "finish"])
def test_typed_observer_exit_remains_false_and_other_node_and_graph_checked(
    batch, monkeypatch, when
):
    b = batch
    s = b.linked.reader.s
    sources = dict(s.sources)
    uid = b.source.binding["node"]["uid"]
    sources[uid] = replace(sources[uid], read_current_batch=b.value)
    peer = next(k for k in sources if k != uid)
    other = sources[peer].read_published_prefix
    peer_reads = []

    def prefix(*args):
        peer_reads.append(args)
        return other(*args)

    sources[peer] = replace(sources[peer], read_published_prefix=prefix)
    original = lifecycle.observe_session_ready
    count = 0

    def observe(*args, **kwargs):
        nonlocal count
        count += 1
        if count == (1 if when == "begin" else 2):
            raise lifecycle.ObserverExitedBeforeReady(str(uuid4()), "Succeeded", 0)
        return original(*args, **kwargs)

    monkeypatch.setattr(lifecycle, "observe_session_ready", observe)
    assert not barrier.serving_observation_ready(
        s.owner, s.read_pods, s.read_lws, s.group, s.pods, s.boots, sources
    )
    assert len(peer_reads) == 2 and not b.value.reading


@pytest.mark.parametrize("fault", ["transport", "permission", "helper", "report", "head"])
def test_post_sandwich_drift_never_returns_ready_and_context_cannot_retry(
    batch, monkeypatch, fault
):
    b = batch
    active = b.value.begin()
    active.read()
    original = lifecycle.observe_session_ready

    def after(*args, **kwargs):
        if fault == "transport":
            raise TimeoutError("TEST source read timeout, not absence")
        if fault == "permission":
            b.source.api.allowed = False
        report = original(*args, **kwargs)
        if fault == "helper":
            b.files.pod["metadata"]["uid"] = str(uuid4())
        elif fault == "report":
            report["ready_receipt_sha256"] = "b" * 64
        elif fault == "head":
            snapshot = b.source.journal.snapshot

            def changed():
                value = snapshot()
                value["event_head"] = "b" * 64
                return value

            monkeypatch.setattr(b.source.journal, "snapshot", changed)
        return report

    monkeypatch.setattr(lifecycle, "observe_session_ready", after)
    try:
        with pytest.raises((ValueError, TimeoutError)):
            active.finish()
        with pytest.raises(ValueError):
            active.finish()
        with pytest.raises(ValueError):
            active.read()
    finally:
        active.close()
    assert not b.value.reading


def test_failed_prefix_read_poisoned_not_resumed_or_finished(batch, monkeypatch):
    active = batch.value.begin()

    def unavailable(*_):
        raise TimeoutError("TEST central head unavailable")

    monkeypatch.setattr(batch.linked.link, "_read_original_prefix_contents", unavailable)
    try:
        with pytest.raises(TimeoutError):
            active.read()
        with pytest.raises(ValueError):
            active.finish()
        with pytest.raises(ValueError):
            active.read()
    finally:
        active.close()


def test_batch_boolean_or_foreign_owner_cannot_substitute_original_checked_reads(batch):
    s = batch.linked.reader.s
    uid = batch.source.binding["node"]["uid"]
    sources = dict(s.sources)
    sources[uid] = replace(sources[uid], read_current_batch=lambda: True)
    with pytest.raises(ValueError):
        barrier.serving_observation_ready(
            s.owner, s.read_pods, s.read_lws, s.group, s.pods, s.boots, sources
        )
    assert not batch.value.reading


@pytest.mark.parametrize("becomes_ready", [False, True])
def test_pending_batch_is_false_no_private_IO_and_next_call_rechecks(
    batch, monkeypatch, becomes_ready
):
    b = batch
    s = b.linked.reader.s
    uid = b.source.binding["node"]["uid"]
    sources = dict(s.sources)
    sources[uid] = replace(sources[uid], read_current_batch=b.value)
    original = lifecycle.observe_session_ready
    count = 0

    def pending(*args, **kwargs):
        nonlocal count
        count += 1
        report = original(*args, **kwargs)
        if count == 1 or not becomes_ready:
            report.update(observer_ready=False, ready_receipt_sha256=None, socket_plan_sha256=None)
        return report

    monkeypatch.setattr(lifecycle, "observe_session_ready", pending)
    assert not barrier.serving_observation_ready(
        s.owner, s.read_pods, s.read_lws, s.group, s.pods, s.boots, sources
    )
    assert count == 2 and not b.files.calls and not b.linked.reader.calls
    assert not b.value.reading
    monkeypatch.setattr(lifecycle, "observe_session_ready", original)
    assert barrier.serving_observation_ready(
        s.owner, s.read_pods, s.read_lws, s.group, s.pods, s.boots, sources
    )
