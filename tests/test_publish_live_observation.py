"""Real /tmp DB/API/SQLite, TEST NRI producer; no cluster/native/GPU authority."""

# ruff: noqa: F811
import copy
import hashlib
import os
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import digest
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import batches, obs, registration  # noqa: F401
from test_observation_outbox import put

from scripts import publish_live_observation as module
from scripts import render_live_observation_publisher as render_module


@pytest.fixture
def live(h, obs, tmp_path):
    key, registered, _, _ = obs
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    directory = tmp_path / "outbox"
    writer = ObservationOutbox(directory, registered, key)
    rows = batches(registered)
    for row in rows[:2]:
        put(writer, row)
    remote = ArchiveRemote(h, obs)
    publisher = module.LivePublisher(directory, registered, remote)
    try:
        yield SimpleNamespace(
            writer=writer,
            publisher=publisher,
            rows=rows,
            remote=remote,
            registered=registered,
            directory=directory,
        )
    finally:
        publisher.close()
        writer.close()


def test_live_current_publisher_reuses_signed_rows_while_callback_writer_keeps_running(h, live):
    s = live
    before = {
        t: query(h, "SELECT * FROM control." + t)
        for t in ("ledger", "credit_holds", "reservations", "usage_intervals")
    }
    append = s.remote.append_batch
    posted = []

    def concurrent(envelope):
        seq = envelope["body"]["batch"]["sequence"]
        posted.append(seq)
        if seq == 1:
            s.writer.c.execute("PRAGMA busy_timeout=100")
            put(s.writer, s.rows[2])  # actual second SQLite writer DURING publisher remote call
        return append(envelope)

    s.remote.append_batch = concurrent
    first = s.publisher.cycle()
    assert first["acknowledged"] == 2 and first["retained"] == 3
    second = s.publisher.cycle()
    assert second["acknowledged"] == 3 and posted == [1, 2, 3]
    assert not second["source_private_key_read"] and not second["observer_closed"]
    assert s.writer.private_key is not None and s.publisher.box.private_key is None
    assert before == {t: query(h, "SELECT * FROM control." + t) for t in before}


def test_commit_then_ACK_loss_reopen_uses_existing_receipt_without_repost(h, live):
    s = live
    append = s.remote.append_batch
    posted = []

    def lost(envelope):
        posted.append(envelope["body"]["batch"]["sequence"])
        append(envelope)
        raise OSError("TEST response lost after commit")

    s.remote.append_batch = lost
    with pytest.raises(OSError):
        s.publisher.cycle()
    assert s.publisher.box.status()["acknowledged"] == 0 and s.writer.status()["retained"] == 2
    s.publisher.close()
    s.remote.append_batch = lambda envelope: (
        posted.append(envelope["body"]["batch"]["sequence"]),
        append(envelope),
    )[1]
    reopened = module.LivePublisher(s.directory, s.registered, s.remote)
    try:
        assert reopened.cycle()["acknowledged"] == 2 and posted == [1, 2]
        assert reopened.box.synchronized_prefix_current(
            s.remote, s.rows[0]["session_id"], 2, digest(s.rows[1])
        )["synchronized_prefix_current"]
    finally:
        reopened.close()


def test_bounded_publisher_end_does_not_append_Gap_close_observer_or_release(h, live):
    s = live
    s.publisher.close()
    clock = SimpleNamespace(value=0)

    def now():
        return clock.value

    def wait(seconds):
        clock.value += seconds

    result = module.publish(
        s.directory, s.registered, s.remote, 1, clock=now, wait=wait, period=0.25
    )
    assert result["cycles"] == 4 and result["publisher_window_ended"]
    assert not result["observer_closed"] and not result["GPU_return_or_settlement"]
    assert s.writer.status()["retained"] == 2
    assert s.writer.c.execute(
        "SELECT json_extract(raw,'$.kind') FROM batches ORDER BY seq"
    ).fetchall() == [("Configure",), ("Synchronize",)]


def test_original_Gap_is_published_and_retained_not_rewritten_as_continuity(live):
    s = live
    put(s.writer, s.rows[2])
    put(s.writer, s.rows[3])
    assert s.publisher.cycle()["acknowledged"] == 4
    assert not s.publisher.box.synchronized_prefix_current(
        s.remote, s.rows[0]["session_id"], 2, digest(s.rows[1])
    )["synchronized_prefix_current"]
    assert s.writer.status()["retained"] == 4


@pytest.mark.parametrize("duration", [0, -1, 601, True, "1"])
def test_invalid_duration_does_not_construct_or_contact_source(tmp_path, duration):
    with pytest.raises(ValueError):
        module.publish(tmp_path / "missing", {}, object(), duration)
    assert not (tmp_path / "missing").exists()


@pytest.mark.parametrize("duration", [151, 480, 600])
def test_capture_budget_reaches_renderer_and_publisher_without_restart(monkeypatch, duration):
    args = render_case()
    rendered = render_module.render(*args, duration_seconds=duration)
    pod = rendered["objects"][-1]
    command = pod["spec"]["containers"][0]["command"]
    assert command[command.index("--duration-seconds") + 1] == str(duration)
    assert pod["spec"]["activeDeadlineSeconds"] == duration + 20
    calls = []

    class Capture:
        def __init__(self, *args):
            calls.append("open")

        def cycle(self):
            calls.append("cycle")
            return {"accounting_eligible": False}

        def close(self):
            calls.append("close")

    monkeypatch.setattr(module, "LivePublisher", Capture)
    ticks = iter([0, 0, duration, duration])
    result = module.publish(
        "TEST-no-files",
        {},
        object(),
        duration,
        clock=lambda: next(ticks),
        wait=lambda _: pytest.fail("unexpected wait"),
    )
    assert calls == ["open", "cycle", "close"]
    assert result["publisher_window_ended"] and not result["GPU_return_or_settlement"]


@pytest.mark.parametrize(
    "fault",
    [
        "missing-directory",
        "missing-db",
        "empty-db",
        "partial-schema",
        "foreign-source",
        "symlink-db",
        "hardlink-db",
        "wrong-mode",
        "WAL",
    ],
)
def test_publisher_only_constructor_never_creates_repairs_or_rebinds_source(tmp_path, fault):
    key, registered = registration()
    directory = tmp_path / "outbox"
    if fault != "missing-directory":
        directory.mkdir(mode=0o700)
    path = directory / "observation.sqlite"
    if fault not in {"missing-directory", "missing-db", "empty-db", "partial-schema"}:
        writer = ObservationOutbox(directory, registered, key)
        writer.close()
    elif fault in {"empty-db", "partial-schema"}:
        path.touch(mode=0o600)
        if fault == "partial-schema":
            with sqlite3.connect(path) as c:
                c.execute("CREATE TABLE scope(body TEXT PRIMARY KEY)")
    if fault == "foreign-source":
        registered = copy.deepcopy(registered)
        registered["registration"]["epoch"] = str(uuid4())
    elif fault == "symlink-db":
        path.rename(directory / "saved.sqlite")
        path.symlink_to(directory / "saved.sqlite")
    elif fault == "hardlink-db":
        os.link(path, directory / "second.sqlite")
    elif fault == "wrong-mode":
        path.chmod(0o644)
    elif fault == "WAL":
        with sqlite3.connect(path) as c:
            c.execute("PRAGMA journal_mode=WAL")
    before = path.read_bytes() if path.exists() else None
    with pytest.raises((ValueError, OSError)):
        module.LivePublisher(directory, registered, object())
    if before is not None:
        assert path.read_bytes() == before
    else:
        assert not path.exists()


def test_existing_only_mode_has_no_SQL_changes_and_rejects_signing_key(tmp_path):
    key, registered = registration()
    directory = tmp_path / "outbox"
    writer = ObservationOutbox(directory, registered, key)
    writer.close()
    before = hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="ExistingOutboxSigningKeyForbidden"):
        ObservationOutbox(directory, registered, key, existing_only=True)
    box = ObservationOutbox(directory, registered, existing_only=True)
    try:
        assert box.c.total_changes == 0 and box.private_key is None
    finally:
        box.close()
    assert hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest() == before


@pytest.mark.parametrize("fault", ["source", "directory", "db"])
def test_same_live_source_and_original_inodes_required_before_remote_call(live, fault):
    s = live
    s.remote.list_sessions = lambda: pytest.fail("must reject BEFORE remote")
    if fault == "source":
        s.publisher.registered["registration"]["epoch"] = str(uuid4())
    elif fault == "directory":
        s.directory.rename(s.directory.with_name("saved"))
        s.directory.mkdir(mode=0o700)
    else:
        path = s.directory / "observation.sqlite"
        data = path.read_bytes()
        path.rename(s.directory / "saved.sqlite")
        path.write_bytes(data)
        path.chmod(0o600)
    with pytest.raises(ValueError):
        s.publisher.cycle()


def render_case():
    _, registered = registration()
    target = dict(
        **registered["registration"]["scope"],
        node="workstation1",
        api_namespace="api-pilot",
        api_namespace_uid=str(uuid4()),
        api_selector={"app.kubernetes.io/component": "api"},
        relay_namespace="system-pilot",
        relay_namespace_uid=str(uuid4()),
    )
    ca = b"TEST public CA bytes"
    return (
        target,
        registered,
        "TEST-observation-only-token",
        ca,
        hashlib.sha256(ca).hexdigest(),
        str(uuid4()),
        "docker.io/library/nri-observer:TEST-current",
    )


def test_initialized_reader_is_readonly_before_ACK_and_after_publication(h, live):
    s = live
    sid = s.rows[0]["session_id"]
    head = digest(s.rows[1])
    before = hashlib.sha256((s.directory / "observation.sqlite").read_bytes()).hexdigest()
    value = module.inspect_prefix(
        s.directory, s.registered, s.remote, sid, 2, head, published=False
    )
    assert value["initialized_prefix_current"] and not value["synchronized_prefix_current"]
    assert (
        value["uploaded"] == value["local_ACK_writes"] == 0
        and s.writer.status()["acknowledged"] == 0
    )
    assert hashlib.sha256((s.directory / "observation.sqlite").read_bytes()).hexdigest() == before
    s.publisher.cycle()
    before = hashlib.sha256((s.directory / "observation.sqlite").read_bytes()).hexdigest()
    value = module.inspect_prefix(s.directory, s.registered, s.remote, sid, 2, head, published=True)
    assert (
        value["synchronized_prefix_current"]
        and not value["source_private_key_read"]
        and not value["observer_closed"]
    )
    assert hashlib.sha256((s.directory / "observation.sqlite").read_bytes()).hexdigest() == before


def test_initialized_or_published_reader_never_turns_Gap_into_continuity(live):
    s = live
    put(s.writer, s.rows[2])
    put(s.writer, s.rows[3])
    sid = s.rows[0]["session_id"]
    head = digest(s.rows[1])
    for published in (False, True):
        value = module.inspect_prefix(
            s.directory, s.registered, s.remote, sid, 2, head, published=published
        )
        assert not value["initialized_prefix_current"] and not value["synchronized_prefix_current"]
    assert s.writer.status()["retained"] == 4 and s.writer.status()["acknowledged"] == 0


def test_reader_remote_failure_and_wrong_ready_prefix_do_not_write_or_recreate(live):
    s = live
    sid = s.rows[0]["session_id"]
    head = digest(s.rows[1])
    before = s.writer.status()
    with pytest.raises(ValueError):
        module.inspect_prefix(
            s.directory, s.registered, s.remote, sid, 2, "f" * 64, published=False
        )
    s.remote.archive_protocol = lambda: (_ for _ in ()).throw(OSError("TEST-revoked-or-lost-GET"))
    with pytest.raises(OSError):
        module.inspect_prefix(s.directory, s.registered, s.remote, sid, 2, head, published=False)
    assert s.writer.status() == before


def test_live_plan_mounts_only_existing_outbox_and_no_signing_key_root_or_SA_token():
    arguments = render_case()
    before = copy.deepcopy(arguments)
    plan = render_module.render(*arguments)
    assert arguments == before and len(plan["objects"]) == 4
    secret, egress, ingress, pod = plan["objects"]
    assert secret["metadata"]["namespace"] == pod["metadata"]["namespace"] == "system-pilot"
    assert set(secret["data"]) == {"registration.json", "source.token", "api-ca.pem"}
    assert ingress["metadata"]["namespace"] == "api-pilot" and egress["spec"]["ingress"] == []
    spec = pod["spec"]
    assert (
        not spec["hostPID"] and not spec["hostNetwork"] and not spec["automountServiceAccountToken"]
    )
    assert spec["activeDeadlineSeconds"] == 140 and spec["restartPolicy"] == "Never"
    host = [v["hostPath"] for v in spec["volumes"] if "hostPath" in v]
    assert host == [
        dict(
            path="/var/lib/gpu-platform/boundary-observer/" + plan["source_id"] + "/outbox",
            type="Directory",
        )
    ]
    for c in spec["containers"] + spec["initContainers"]:
        assert c["securityContext"]["runAsUser"] == 10001 and c["securityContext"][
            "capabilities"
        ] == {"drop": ["ALL"]}
    assert (
        not plan["cluster_mutation_performed"]
        and not plan["new_RBAC"]
        and not plan["source_private_key_mounted"]
    )
    command = spec["containers"][0]["command"]
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", command[4], "--help"], capture_output=True, timeout=10
    )
    assert result.returncode == 0 and b"--duration-seconds" in result.stdout


@pytest.mark.parametrize(
    "fault",
    [
        "node-uid",
        "boot",
        "api-relay-same",
        "namespace-uid-same",
        "selector",
        "image",
        "token",
        "ca",
        "duration",
    ],
)
def test_live_plan_rejects_scope_or_credential_destination_drift_without_effects(fault):
    args = list(render_case())
    target = args[0]
    duration = 120
    if fault == "node-uid":
        target["node_uid"] = str(uuid4())
    elif fault == "boot":
        target["boot_id"] = str(uuid4())
    elif fault == "api-relay-same":
        target["relay_namespace"] = target["api_namespace"]
    elif fault == "namespace-uid-same":
        target["relay_namespace_uid"] = target["api_namespace_uid"]
    elif fault == "selector":
        target["api_selector"] = {"app": "anything"}
    elif fault == "image":
        args[6] = "docker.io/library/anything:tag; invalid"
    elif fault == "token":
        args[2] = "TEST\nwrong"
    elif fault == "ca":
        args[4] = "0" * 64
    else:
        duration = 601
    with pytest.raises(ValueError):
        render_module.render(*args, duration_seconds=duration)


def test_terminal_drain_waits_for_original_gap_and_ack(live):
    s = live
    ticks = [0]

    def wait(seconds):
        ticks[0] += seconds
        if ticks[0] == 1:
            for row in s.rows[2:4]:
                put(s.writer, row)

    result = module.publish(
        s.directory,
        s.registered,
        s.remote,
        1,
        clock=lambda: ticks[0],
        wait=wait,
        period=1,
        drain_terminal=True,
    )
    assert result["acknowledged_terminal"] == {
        "session_id": s.rows[3]["session_id"],
        "sequence": 4,
        "head": digest(s.rows[3]),
    }
    assert s.writer.status()["acknowledged"] == 4
    assert not result["GPU_return_or_settlement"]


def test_terminal_drain_times_out_with_only_sync(live):
    s = live
    ticks = iter(range(40))
    with pytest.raises(ValueError, match="ObservationTerminalNotAcknowledged"):
        module.publish(
            s.directory,
            s.registered,
            s.remote,
            1,
            clock=lambda: next(ticks),
            wait=lambda _: None,
            drain_terminal=True,
        )
    assert s.writer.status()["retained"] == s.writer.status()["acknowledged"] == 2
