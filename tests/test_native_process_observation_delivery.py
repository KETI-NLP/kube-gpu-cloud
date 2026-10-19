"""Real local S1/outbox/API/archive; GPU, kernel and privileged current are TEST."""

# ruff: noqa: F811

import hashlib
import http.client
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_gpu_process_observation as f
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gsp_recovery as recovery
from gpu_platform_agent import runtime_sandbox_process as process
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, OriginalGSPRawJournal
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import gsp_relay_binding as relay
from gpu_platform_evidence import native_process_observation as contract
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gpu_process_observation as binding
from gpu_platform_evidence.observation import batch, signed, verify
from runtime_sandbox_process_fixture import configure_process
from test_observation_archive import change
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import admin
from test_observation_ingest import batches as nri_batches
from test_observation_remote import tls_origin  # noqa: F401
from test_observation_review import current, revoke
from test_runtime_gsp_observation import box_for
from test_runtime_gsp_recovery import original as recovery_original  # noqa: F401
from test_runtime_gsp_recovery import release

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
installed = f.installed
linked = f.linked


@pytest.fixture
def delivery(linked, tmp_path, request):
    s = linked
    recorder = OriginalGSPRawJournal(s["capture"])
    box = box_for((recorder,), tmp_path)
    publisher = OriginalGSPObservationPublisher(recorder, box)
    tls = (
        request.getfixturevalue("tls_origin") if getattr(request, "param", None) == "tls" else None
    )
    destination = (
        dict(server=tls[0], ca_sha256=hashlib.sha256(tls[1].read_bytes()).hexdigest())
        if tls
        else dict(server="http://127.0.0.1", ca_sha256=None)
    )
    publisher.bind(
        destination,
        expected_head=recorder.journal.state()["head"],
    )
    assert publisher.copy()["retained"] == 0
    f.invoke(s, "create")
    try:
        yield s | dict(recorder=recorder, box=box, publisher=publisher, tls=tls)
    finally:
        box.close()


def row(s):
    bundle = s["recorder"].journal.bundle()
    rows = contract.rows(bundle, s["recorder"].target.pod_uid, s["box"].registered)
    assert len(rows) == 1
    return next(iter(rows.values()))[0]


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_signed_pair_same_bound_source_and_stable_after_start_and_observation(delivery):
    s = delivery
    before = s["recorder"].journal.bundle()
    b = row(s)
    assert s["publisher"].copy() == dict(sessions=1, retained=1, physical_authority=False)
    p = b["projection"][0]
    assert [p[n] for n in ("policy", "process", "binding")] == [
        r
        for r in before["records"]
        if r["body"]["kind"] in {relay.KIND, "GPUProcess", binding.KIND}
    ]
    assert verify(signed(s["box"].private_key, s["box"].registered, b), s["box"].registered) == b
    retained = s["box"].c.execute("SELECT * FROM batches").fetchall()
    f.invoke(s, "start")
    s["capture"].retain()
    assert row(s) == b and s["publisher"].copy()["retained"] == 1
    assert s["box"].c.execute("SELECT * FROM batches").fetchall() == retained
    assert (
        contract.prefix([b], s["box"].registered)["process_provenance"]
        == p["binding"]["body"]["payload"]
    )
    assert not any(p[n] for n in contract.FALSE.split())


@pytest.mark.parametrize("committed", [False, True])
def test_copy_reply_loss_before_or_after_commit_retries_original_bytes_without_sampling(
    delivery, monkeypatch, committed
):
    s = delivery
    original, before = s["box"].append, s["recorder"].journal.bundle()

    def lost(record):
        if committed:
            original(record)
        raise OSError("TEST local copy response lost")

    with monkeypatch.context() as patch:
        patch.setattr(s["box"], "append", lost)
        with pytest.raises(GSPRawRejected):
            s["publisher"].copy()
    stored = s["box"].c.execute("SELECT raw,envelope FROM batches").fetchall()
    assert len(stored) == int(committed)
    monkeypatch.setattr(s["recorder"], "_current", lambda: pytest.fail("no resampling"))
    s["capture"].close()
    s["port"]["live"] = False
    assert s["publisher"].copy()["retained"] == 1
    if committed:
        assert s["box"].c.execute("SELECT raw,envelope FROM batches").fetchall() == stored
    assert s["recorder"].journal.bundle() == before


@pytest.mark.parametrize(
    "fault",
    [
        "signature",
        "native-key",
        "scope",
        "pod",
        "process-ref",
        "capture-ref-shape",
        "target",
        "birth",
        "FD-history",
        "authority",
        "sequence",
        "chain",
        "time",
        "operation",
        "outer-sequence",
        "outer-head",
        "session",
        "extra",
    ],
)
def test_receiver_rejects_corrupt_or_resigned_TEST_pair_and_preserves_original(delivery, fault):
    s = delivery
    b = row(s)
    original = canonical(b)
    item = b["projection"][0]
    body = item["binding"]["body"]
    payload = body["payload"]
    if fault == "signature":
        item["binding"]["signature"] = "0" * 128
    elif fault == "native-key":
        item["journal_key"] = "e" * 64
    elif fault == "scope":
        item["scope"]["node_uid"] = str(uuid4())
    elif fault == "pod":
        item["pod_uid"] = str(uuid4())
    elif fault == "process-ref":
        payload["process_sha256"] = "a" * 64
    elif fault == "capture-ref-shape":
        payload["capture_ready_sha256"] = "bad"
    elif fault == "target":
        payload["target_sha256"] = "a" * 64
    elif fault in {"birth", "FD-history", "authority"}:
        payload[
            {
                "birth": "process_birth_verified",
                "FD-history": "complete_FD_VMA_history",
                "authority": "physical_authority",
            }[fault]
        ] = True
    elif fault == "sequence":
        body["sequence"] = item["process"]["body"]["sequence"]
    elif fault == "chain":
        body["previous_hash"] = "0" * 64
    elif fault == "time":
        body["observed_ns"] = item["process"]["body"]["observed_ns"] - 1
    elif fault == "operation":
        body["operation_id"] = "a" * 64
    elif fault == "outer-sequence":
        b["sequence"] = 2
    elif fault == "outer-head":
        b["previous_hash"] = "a" * 64
    elif fault == "session":
        b["session_id"] = str(uuid4())
    else:
        item["extra"] = "TEST"
    if fault not in {
        "signature",
        "native-key",
        "scope",
        "pod",
        "outer-sequence",
        "outer-head",
        "session",
        "extra",
    }:
        body["payload_sha256"] = digest(payload)
        if fault != "operation":
            body["operation_id"] = binding.record_id(item["scope"], payload)
        item["binding"] = native.signed(s["recorder"].journal.key, native.JOURNAL, body)
        b["session_id"] = contract.session_id(item)
    with pytest.raises(ValueError):
        batch(b, s["box"].registered)
    assert canonical(row(s)) == original


def register(h, s, token="TEST-native-process-observer"):
    source = dict(
        project_id=h.project,
        registration=s["box"].registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST original process provenance",
    )
    r = h.client.post("/api/v1/observation-sources", json=source, headers=admin(h))
    assert r.status_code == 200, r.text
    return s["box"].private_key, s["box"].registered, token, source


def test_actual_local_API_lost_ACK_archive_restart_and_current_revoke_no_accounting(
    delivery, h, tmp_path, monkeypatch, submit
):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_quota_accounting import prepared as credit_prepared

    s = delivery
    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "provenance-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    obs = register(h, s)
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    remote = ArchiveRemote(h, obs)
    s["publisher"].copy()
    b = row(s)
    append = remote.append_batch

    def lost(envelope):
        append(envelope)
        raise OSError("TEST central committed; reply lost")

    monkeypatch.setattr(remote, "append_batch", lost)
    with pytest.raises(OSError):
        s["box"].flush(remote)
    assert s["box"].status()["acknowledged"] == 0
    central = query(h, "SELECT raw FROM control.observation_batches")
    assert json.loads(bytes(central[0]["raw"])) == b
    received = query(h, "SELECT received_at FROM control.observation_sessions")
    monkeypatch.setattr(remote, "append_batch", lambda _: pytest.fail("lookup-before-retry"))
    assert s["box"].flush(remote)["delivered"] == 1  # Newly retained ACK, no POST.
    assert s["box"].status()["acknowledged"] == 1
    a = obs, [b], h.db.archive_store
    for action in ("intent", "verify"):
        result = change(h, a, action)
        assert result.status_code == 200, result.text
    assert s["box"].flush(remote, verify_archives=True)["delivered"] == 0
    assert s["box"].c.execute("SELECT count(*) FROM archive_witnesses").fetchone()[0] == 1
    directory, reg = s["box"].directory, deepcopy(s["box"].registered)
    s["box"].close()
    # Same existing envelopes/ACK/archive, no source or native private key.
    s["box"] = ObservationOutbox(directory, reg, existing_only=True)
    assert s["box"].private_key is None
    assert s["box"].flush(remote)["delivered"] == 0
    assert query(h, "SELECT received_at FROM control.observation_sessions") == received
    review = current(h, b["session_id"]).json()
    assert review["event_freshness"] == "Unknown" and review["allocation_generation"] is None
    assert not review["accounting_eligible"] and not review["release_verified"]
    revoke(h, obs)
    assert current(h, b["session_id"]).json()["state"] == "RevokedOrSuperseded"
    assert (
        h.client.get(
            f"/internal/v1/observation-sessions/{b['session_id']}/receipts/1",
            headers=remote.headers,
        ).status_code
        == 401
    )
    assert {t: query(h, f"SELECT * FROM control.{t}") for t in tables} == before
    s["box"].close()


@pytest.mark.parametrize("fault", ["signature", "source", "pod", "ready", "order", "authority"])
def test_original_policy_signature_source_Pod_ready_order_and_flags(delivery, fault):
    s = delivery
    b = row(s)
    item = b["projection"][0]
    body = item["policy"]["body"]
    payload = body["payload"]
    if fault == "signature":
        item["policy"]["signature"] = "0" * 128
    else:
        if fault == "source":
            payload["registration"]["registration"]["revision"] += 1
        elif fault == "pod":
            payload["pod_uid"] = str(uuid4())
        elif fault == "ready":
            payload["ready_sha256"] = "f" * 64
        elif fault == "order":
            body["sequence"] = item["process"]["body"]["sequence"]
        else:
            payload["physical_authority"] = True
        body["payload_sha256"] = digest(payload)
        body["operation_id"] = relay.record_id(item["scope"], payload)
        item["policy"] = native.signed(s["recorder"].journal.key, native.JOURNAL, body)
    b["session_id"] = contract.session_id(item)
    with pytest.raises(ValueError):
        batch(b, s["box"].registered)
    assert contract.rows(
        s["recorder"].journal.bundle(), s["recorder"].target.pod_uid, s["box"].registered
    )


@pytest.mark.parametrize("delivery", ["tls"], indirect=True)
def test_same_prospectively_bound_TLS_origin_local_API_ACK_loss_and_archive(delivery, h, tmp_path):
    s = delivery
    obs = register(h, s, "scoped-token")
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    url, ca, state = s["tls"]
    lost = []

    def api(method, path, payload):
        response = h.client.request(
            method, path, json=payload, headers={"Authorization": "Bearer " + obs[2]}
        )
        if method == "POST" and response.status_code == 200 and not lost:
            lost.append(True)
            return 0, None
        return response.status_code, response.json()

    state["TEST_protocol"] = api
    remote = ObservationRemote(
        url,
        obs[2],
        ca_file=ca,
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    s["publisher"].copy()
    b = row(s)
    with pytest.raises(http.client.RemoteDisconnected):
        s["box"].flush(remote, verify_archives=True)
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 1
    assert s["box"].flush(remote, verify_archives=True)["acknowledged"] == 1
    for action in ("intent", "verify"):
        response = change(h, (obs, [b], h.db.archive_store), action)
        assert response.status_code == 200, response.text
    assert s["box"].flush(remote, verify_archives=True)["delivered"] == 0
    assert set(state["sni"]) == {"observation.pilot.test"}
    assert all(host == url.removeprefix("https://") for _, _, host in state["requests"])
    assert sum(method == "POST" for method, _, _ in state["requests"]) == 1


@pytest.mark.parametrize("first", ["nri", "process"])
def test_protocol_collision_is_retained_conflict_not_process_currentness(delivery, h, first):
    s = delivery
    obs = register(h, s)
    b = row(s)
    other = nri_batches(obs[1])[1]  # Valid seq2 arriving before Configure.
    other["session_id"] = b["session_id"]
    ordered = [other, b] if first == "nri" else [b, other]
    remote = ArchiveRemote(h, obs)
    receipts = [remote.append_batch(signed(obs[0], obs[1], candidate)) for candidate in ordered]
    assert receipts[-1]["decision"] == "Conflict"
    assert query(h, "SELECT conflict FROM control.observation_sessions")[0]["conflict"]
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 2


def test_central_duplicate_race_uses_one_immutable_pair_and_receipt(delivery, h):
    s = delivery
    obs = register(h, s)
    b = row(s)
    envelope = signed(obs[0], obs[1], b)

    def send(_):
        r = h.client.post(
            "/internal/v1/observation-batches",
            json=envelope,
            headers={"Authorization": "Bearer " + obs[2]},
        )
        assert r.status_code == 200, r.text
        return r.json()

    with ThreadPoolExecutor(max_workers=8) as pool:
        receipts = list(pool.map(send, range(24)))
    assert all(r == receipts[0] for r in receipts)
    assert receipts[0]["decision"] == "Accepted" and receipts[0]["head_sequence"] == 1
    assert len(query(h, "SELECT * FROM control.observation_batches")) == 1


def test_unbound_history_is_not_retrofitted_or_used_to_block_legacy_diagnostics(linked, tmp_path):
    s = linked
    recorder = OriginalGSPRawJournal(s["capture"])
    box = box_for((recorder,), tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        f.invoke(s, "create")
        before = recorder.journal.bundle()
        assert publisher.copy()["retained"] == 0
        with pytest.raises(GSPRawRejected):
            publisher.bind(
                dict(server="http://127.0.0.1", ca_sha256=None),
                expected_head=recorder.journal.state()["head"],
            )
        assert recorder.journal.bundle() == before
    finally:
        box.close()


def test_original_keyless_native_recovery_replays_new_pair_without_runtime_or_user(
    recovery_original, monkeypatch
):
    s = recovery_original
    node = s.setup[1]
    authority, adapter = node.handler.authority, node.handler.native
    port = configure_process(
        dict(
            target=adapter.target,
            adapter=adapter,
            root=Path(adapter.root),
            bundle=Path(adapter.bundle),
        ),
        monkeypatch,
    )
    group = s.capture.group_pin
    port["group"] = process.CgroupIdentity(group.device, group.inode + 1, 0, 0, 0o40755)
    central = authority.current_reader
    authority.current_reader = central.original_reader
    process.OriginalNativeCurrentReader(authority, adapter, clock=node.handler.clock)
    CentralRuntimePermissions(
        authority, adapter.target, central.remote, central.peer_sha256, program=central.program
    )
    s.setup[0][2].flush(s.setup[0][3])
    current = s.setup[0][7][3]
    current[0] = replace(current[0], independent_deadline_current=True, launch_fenced=False)
    s.publisher.bind(
        dict(server="http://127.0.0.1", ca_sha256=None),
        expected_head=s.recorder.journal.state()["head"],
    )
    adapter.invoke("create", clock=node.handler.clock)
    expected = contract.rows(s.recorder.journal.bundle(), adapter.target.pod_uid, s.box.registered)
    assert len(expected) == 1
    release(s)
    body = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    Path(body["key_file"]).unlink()  # TEST original fixture key; never product/retained key.
    database = Path(s.value["directory"], "boundary.sqlite3")
    before = database.read_bytes()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("no runtime reconstruction"))
    for _ in range(2):
        r = recovery.RuntimeGSPRawRecovery(s.value)
        try:
            result = r.recover()
            assert result["sessions"] == result["retained"] == 1
            assert not result["original_source_authenticated"] and not result["physical_authority"]
            assert [json.loads(v[0]) for v in r.box.c.execute("SELECT raw FROM batches")] == next(
                iter(expected.values())
            )
        finally:
            r.close()
    assert database.read_bytes() == before
