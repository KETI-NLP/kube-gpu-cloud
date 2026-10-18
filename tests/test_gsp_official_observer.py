"""Official descriptor/actor/outbox integration. Kernel IO TEST, S1/SQLite real."""

import json
import multiprocessing
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
import test_runtime_gsp_recovery as f
from gpu_platform_agent import gsp_actor_port as ports
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_host_runtime as host
from gpu_platform_agent import runtime_gsp_observer as m
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent.gsp_origin_trace import _OriginTrace
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_gsp_allocation_origin import VM
from test_gsp_origin_trace import configure
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gsp_raw import begin_ready, coverage, projection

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
original = f.original


def descriptor():
    return dict(
        directory="/TEST/existing-outbox",
        registration_file="/TEST/registration",
        registration_sha256="a" * 64,
        key_file="/TEST/key",
        transport=dict(server="http://127.0.0.1", token_file="/TEST/token"),
    )


@pytest.mark.parametrize(
    "fault", ["none", "extra", "relative", "remote-http", "no-CA", "inline-token", "provider"]
)
def test_closed_descriptor_refused_without_file_io(monkeypatch, fault):
    value = descriptor()
    if fault == "none":
        value = None
    elif fault == "extra":
        value["epoch"] = "caller-selected"
    elif fault == "relative":
        value["key_file"] = "relative"
    elif fault == "remote-http":
        value["transport"]["server"] = "http://remote.invalid"
    elif fault == "no-CA":
        value["transport"]["server"] = "https://remote.invalid"
    elif fault == "inline-token":
        value["transport"]["token"] = "TEST forbidden inline"
    else:
        value["provider"] = "caller-selected"
    monkeypatch.setattr(m.bootstrap, "receipt", lambda *_: pytest.fail("input validator IO"))
    with pytest.raises(ValueError):
        m.inputs(value)


def test_official_pending_independent_bound_preserve_closed_observer_and_require_GSP(
    declaration, monkeypatch
):
    from gpu_platform_agent import runtime_member_resolution as resolution
    from runtime_member_fixture import member_fixture
    from test_runtime_member_resolution_startup import pending, reader

    declaration.update(
        target_driver_observation=V2,
        gsp_origin_observation=origin.PROFILE,
        gsp_observer=descriptor(),
    )
    assert execution.inputs(declaration)["gsp_observer"] == descriptor()
    value, member = pending(declaration)
    assert resolution.declaration(value)["gsp_observer"] == descriptor()
    independent = {k: v for k, v in value.items() if k != "member_selector"}
    independent["rpc"] = {k: v for k, v in independent["rpc"].items() if k != "pod_name"}
    assert resolution.independent_declaration(independent)["gsp_observer"] == descriptor()
    remote, _ = reader(member)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: member_fixture(member)[0].upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert execution.inputs(bound)["gsp_observer"] == descriptor()
    for name in ("gsp_origin_observation", "target_driver_observation"):
        bad = deepcopy(declaration)
        del bad[name]
        with pytest.raises(ValueError):
            execution.inputs(bad)


@pytest.fixture
def relay(original):
    s = original
    value = m.OriginalGSPObserverRelay(s.recorder, s.value["observer"], s.value["bootstrap_sha256"])
    value.bind(expected_head=s.recorder.journal.state()["head"])
    return s, value


def test_same_original_source_cross_worker_copy_exact_prefix_without_shared_SQLite(relay):
    s, value = relay
    begin_ready(s.raw)
    s.recorder.retain(
        "allocation-request",
        lambda: (projection(), coverage()),
        expected_head=s.recorder.journal.state()["head"],
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: value.copy(), range(6)))
    assert all(row == dict(sessions=1, retained=4, physical_authority=False) for row in results)
    rows = s.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall()
    assert len(rows) == 4 and value.copy()["retained"] == 4
    assert s.box.c.execute("SELECT raw,envelope FROM batches ORDER BY seq").fetchall() == rows
    assert "TEST-token" not in repr(value)


@pytest.mark.parametrize("fault", ["configuration", "registration", "key", "token", "database"])
def test_current_original_files_or_config_drift_refused_and_native_history_unchanged(
    relay, monkeypatch, fault
):
    from pathlib import Path

    s, value = relay
    before = s.recorder.journal.bundle()
    if fault == "configuration":
        value.value["transport"]["server"] = "http://localhost"
    elif fault == "database":
        p = s.box.directory / "observation.sqlite"
        p.rename(p.with_suffix(".before"))
        f.private(p, b"TEST wrong inode")
        monkeypatch.setattr(
            m, "read_registration", lambda *_: pytest.fail("credentials before inode")
        )
    else:
        field = {"registration": "registration_file", "key": "key_file"}.get(fault)
        p = Path(
            s.value["observer"][field] if field else s.value["observer"]["transport"]["token_file"]
        )
        p.rename(p.with_suffix(".before"))
        f.private(p, b"TEST changed file")
    with pytest.raises(GSPRawRejected):
        value.copy()
    assert s.recorder.journal.bundle() == before


def test_fork_rejected_before_metadata_lock_and_parent_remains_live(relay):
    s, value = relay
    ctx = multiprocessing.get_context("fork")
    read, write = ctx.Pipe(duplex=False)

    def child():
        try:
            value.copy()
        except GSPRawRejected:
            write.send("rejected")

    try:
        with s.recorder.owner.metadata:
            proc = ctx.Process(target=child)
            proc.start()
            proc.join(timeout=5)
            assert not proc.is_alive() and proc.exitcode == 0
            assert read.poll() and read.recv() == "rejected"
        assert value.copy()["retained"] == 0
    finally:
        read.close()
        write.close()


@pytest.fixture
def official(original, monkeypatch):
    s, states, connections = original, [], []
    current = host.OriginalGPUHostRuntime.__new__(host.OriginalGPUHostRuntime)
    current._local = lambda: None
    frame = execution.OriginalGPUHostExecution.__new__(execution.OriginalGPUHostExecution)
    frame._local = lambda: None
    frame.value = dict(
        target_driver_observation=V2,
        gsp_origin_observation=origin.PROFILE,
        gsp_observer=s.value["observer"],
    )
    current.execution = frame
    init = _OriginTrace.__init__
    flags = dict(bound=False)
    bind = m.OriginalGSPObserverRelay.bind

    def bound(self, **kw):
        result = bind(self, **kw)
        flags["bound"] = True
        return result

    monkeypatch.setattr(m.OriginalGSPObserverRelay, "bind", bound)

    def install(self, cb, scope):
        from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared

        assert flags["bound"]  # NO S1/authority reads on the FD actor thread.
        monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
        init(self, cb, scope)
        states.append(configure(monkeypatch, self))

    monkeypatch.setattr(_OriginTrace, "__init__", install)
    monkeypatch.setattr(ports, "_compiled_profile", lambda cb: cb())
    monkeypatch.setattr(ports, "resolve_send", lambda cb: (cb(), 0x1000000)[1])
    open_writer = m.ObservationOutbox.existing_writer

    def writer(cls, *args):
        box = open_writer(*args)
        tid, close = threading.get_native_id(), box.close

        def closed():
            assert tid == threading.get_native_id()
            close()
            connections.append(tid)

        box.close = closed
        return box

    monkeypatch.setattr(m.ObservationOutbox, "existing_writer", classmethod(writer))
    return s, current, states, connections


def test_official_binds_before_attach_then_copies_Read_and_terminal_cleanup_after_FDs(official):
    s, current, states, connections = official
    value = current._prepare_gsp_origin(s.capture, bootstrap_sha256=s.value["bootstrap_sha256"])
    relay = s.capture.gsp_relay
    vm = VM(value.actor.origin.trace.scope)
    vm.tx()
    states[0]["raw"] = vm.raw
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(
            s.capture.retain_gsp_origin, expected_head=s.recorder.journal.state()["head"]
        ).result(timeout=10)
    assert result["status"]["phase"] == 2
    assert len(s.box.c.execute("SELECT raw FROM batches").fetchall()) == 4
    assert (
        current._prepare_gsp_origin(s.capture, bootstrap_sha256=s.value["bootstrap_sha256"])
        is value
    )
    assert s.capture.gsp_relay is relay
    s.capture.close()
    assert not s.capture.actor.thread.is_alive()
    assert len(s.box.c.execute("SELECT raw FROM batches").fetchall()) == 6
    kinds = [row["body"]["kind"] for row in s.recorder.journal.bundle()["records"]]
    assert kinds.index("GSPRelayBound") < kinds.index("GSPDiagnosticBegin")
    assert len(states) == 1 and len(set(connections)) >= 2


def test_observer_copy_failure_cannot_strand_any_owned_FDs(official, monkeypatch):
    s, current, states, _ = official
    value = current._prepare_gsp_origin(s.capture, bootstrap_sha256=s.value["bootstrap_sha256"])
    with monkeypatch.context() as patch:

        def failed(_):
            assert value.closed and not s.capture.actor.thread.is_alive()
            raise OSError("TEST local outbox unavailable AFTER FD cleanup")

        patch.setattr(m.OriginalGSPObserverRelay, "copy", failed)
        with pytest.raises(ValueError):
            s.capture.close()
    assert s.capture.relay_gsp_origin()["retained"] == 4  # Begin/Ready/Gap/Cleanup, no Raw.


def test_uncertain_binding_retains_same_objects_no_attach_or_automatic_retry(original, monkeypatch):
    s = original
    current = host.OriginalGPUHostRuntime.__new__(host.OriginalGPUHostRuntime)
    current._local = lambda: None
    frame = execution.OriginalGPUHostExecution.__new__(execution.OriginalGPUHostExecution)
    frame._local = lambda: None
    frame.value = dict(
        target_driver_observation=V2,
        gsp_origin_observation=origin.PROFILE,
        gsp_observer=s.value["observer"],
    )
    current.execution = frame
    bind = m.OriginalGSPObserverRelay.bind

    def uncertain(self, **kw):
        bind(self, **kw)
        raise OSError("TEST binding COMMIT response lost")

    with monkeypatch.context() as patch:
        patch.setattr(m.OriginalGSPObserverRelay, "bind", uncertain)
        with pytest.raises(OSError):
            current._prepare_gsp_origin(s.capture, bootstrap_sha256=s.value["bootstrap_sha256"])
    relay, diagnostic = s.capture.gsp_relay, s.capture.gsp_origin
    assert not diagnostic.started and s.capture.actor.origin.trace is None
    with pytest.raises(ValueError):
        current._prepare_gsp_origin(s.capture, bootstrap_sha256=s.value["bootstrap_sha256"])
    assert s.capture.gsp_relay is relay and s.capture.gsp_origin is diagnostic
    assert s.recorder.journal.state()["gsp_relay_binding"] == json.loads(relay.bound)
    assert "create" not in s.recorder.journal.state()["operations"]


def test_live_relay_uses_existing_API_ACK_archive_revocation_without_holding_metadata(
    relay, h, tmp_path, monkeypatch, submit
):
    import hashlib
    import io
    import urllib.error
    from urllib.parse import urlsplit
    from uuid import uuid4

    from conftest import query
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credits
    from test_observation_archive import verify
    from test_observation_ingest import admin
    from test_observation_review import revoke
    from test_quota_accounting import prepared as budget

    s, value = relay
    f.populate(s, 6)
    reg, key = deepcopy(s.box.registered), s.box.private_key
    response = h.client.post(
        "/api/v1/observation-sources",
        json=dict(
            project_id=h.project,
            registration=reg,
            reason="TEST original observer relay",
            token_hash=hashlib.sha256(b"TEST-token").hexdigest(),
        ),
        headers=admin(h),
    )
    assert response.status_code == 200, response.text
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    credits(h)
    attempt = budget(h, submit, "TEST-live-gsp-budget")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    calls, loss, locks = [], [True], []

    class Wire:
        def open(self, request, timeout):
            if not locks:

                def unlocked():
                    held = s.recorder.owner.metadata.acquire(blocking=False)
                    if held:
                        s.recorder.owner.metadata.release()
                    return held

                with ThreadPoolExecutor(max_workers=1) as pool:
                    assert pool.submit(unlocked).result(timeout=2)
                locks.append(True)
            path = urlsplit(request.full_url).path
            calls.append(request.get_method())
            r = h.client.request(
                request.get_method(),
                path,
                content=request.data,
                headers=dict(request.header_items()),
            )
            if r.status_code >= 400:
                raise urllib.error.HTTPError(
                    request.full_url, r.status_code, "TEST", {}, io.BytesIO()
                )
            if request.data is not None and loss[0]:
                loss[0] = False
                raise OSError("TEST committed ACK lost")
            return io.BytesIO(r.content)

    remote = m.ObservationRemote
    monkeypatch.setattr(
        m,
        "ObservationRemote",
        lambda server, token, **kw: remote(server, token, opener=Wire(), **kw),
    )
    with pytest.raises(GSPRawRejected):
        value.flush()
    assert value.flush()["delivered"] == 6
    assert calls.count("POST") == 6
    rows = [
        json.loads(bytes(row["raw"]))
        for row in query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
    ]
    obs = key, reg, "TEST-token"
    assert verify(h, (obs, rows, None))["state"] == "ArchiveVerified"
    assert value.flush()["delivered"] == 0
    revoke(h, obs)
    with pytest.raises(GSPRawRejected):
        value.flush()
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
