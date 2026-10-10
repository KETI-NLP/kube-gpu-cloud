"""Real private SQLite/process reopen; host/member/native authority are TEST.

No actual cluster/GPU/physical return/settlement or whole kubelet recovery.
"""

import hashlib
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_host_cri_custody as custody
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import incoming_request, message
from runtime_gpu_reference_fixture import retained
from test_runtime_cri_request_order import reordered

target = execution.target
declaration = execution.declaration
EXECUTION = "e" * 64


def wire(value):
    return value.SerializeToString(deterministic=True)


def packet_pair(target, sid="1" * 64, cid="2" * 64):
    run = message("RunPodSandboxRequest")()
    run.runtime_handler = target.binding.runtime_class.handler
    run.config.metadata.name = "original-pod"
    run.config.metadata.uid = target.pod_uid
    run.config.metadata.namespace = target.binding.namespace.name
    run.config.linux.SetInParent()
    create = message("CreateContainerRequest")()
    create.pod_sandbox_id = sid
    create.sandbox_config.CopyFrom(run.config)
    create.config.metadata.name = "engine"
    create.config.image.image = "TEST/image@sha256:" + "a" * 64
    create.config.envs.add(key="TEST_PRIVATE", value="TEST-not-a-real-secret")
    start = message("StartContainerRequest")(container_id=cid)
    return (wire(run), wire(create), wire(start)), (
        wire(message("RunPodSandboxResponse")(pod_sandbox_id=sid)),
        wire(message("CreateContainerResponse")(container_id=cid)),
        b"",
    )


@pytest.fixture
def stored(tmp_path, declaration):
    target = execution.module._target(declaration)
    journal, plan = retained(tmp_path, target.scope, ShimIdentity.inspect_kernel(os.getpid()))
    try:
        yield journal, plan, target, packet_pair(target)
    finally:
        journal.close()


def append(stored, index=0, phase="HostCRIIntent", raw=None, execution_sha256=EXECUTION):
    j, plan, target, pair = stored
    return j.host_cri_event(
        plan.record(),
        execution_sha256,
        target.record(),
        custody.METHODS[index],
        phase,
        pair[phase == "HostCRIResult"][index] if raw is None else raw,
    )


def complete(stored, count=3):
    for index in range(count):
        assert append(stored, index) == "Recorded"
        assert append(stored, index, "HostCRIResult") == "Recorded"


def capture_for(journal, plan, target, *, sandbox=None, gpu=None):
    """Explicit TEST only frame local/host ports, no fake production callback."""
    frame = object.__new__(OriginalGPUHostExecution)
    frame.runtime = SimpleNamespace(host=SimpleNamespace(journal=journal, plan=plan))
    frame.value, frame.target = {"TEST": "immutable-declaration"}, target
    frame.sandbox, frame.gpu = sandbox, gpu
    frame._local = lambda: None
    return custody.OriginalHostCRICapture(frame)


def test_first_wire_private_immutable_status_hashes_only(stored):
    j, _, _, pair = stored
    raw = reordered(pair[0][0], message("RunPodSandboxRequest").DESCRIPTOR)
    assert raw != pair[0][0] and incoming_request(raw, "RunPodSandboxRequest") == pair[0][0]
    assert append(stored, raw=raw) == "Recorded"
    assert append(stored, raw=raw) == "AlreadyRecorded"
    before = j.host_read()
    with pytest.raises(ValueError):
        append(stored)  # Canonical-equivalent bytes cannot replace FIRST wire.
    assert j.host_read() == before and j.host_read()["unknown_request_outcome"]
    assert j.host_cri_wire(EXECUTION, custody.METHODS[0], "HostCRIIntent") == raw
    assert append(stored, phase="HostCRIResult") == "Recorded"
    complete_tail(stored)
    public = canonical(j.host_read())
    assert b"TEST-not-a-real-secret" not in public and b"wire_base64" not in public
    assert b"TEST_PRIVATE" not in public and not j.host_read()["unknown_request_outcome"]
    assert j.host_cri_wire(EXECUTION, custody.METHODS[1], "HostCRIIntent") == pair[0][1]
    assert os.stat(j.directory / "s1-install.sqlite").st_mode & 0o077 == 0


def complete_tail(stored):
    for index in (1, 2):
        append(stored, index)
        append(stored, index, "HostCRIResult")


@pytest.mark.parametrize("count", [0, 1, 2, 3])
def test_actual_new_process_reopen_original_wire_and_Unknown_no_resend(stored, count):
    j, plan, target, pair = stored
    complete(stored, count)
    if count < 3:
        append(stored, count)
    before = j.host_read()
    code = """
import hashlib,json,sys
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
v=json.load(sys.stdin)
j=S1InstallJournal(**v['args'])
assert j.host_read()==v['snapshot']
for m,h in v['hashes'].items():
    raw=j.host_cri_wire(v['execution'],m,'HostCRIIntent')
    assert (None if raw is None else hashlib.sha256(raw).hexdigest())==h
assert j.host_cri_event(**v['original'])=='AlreadyRecorded'
assert j.host_read()==v['snapshot']
j.close()
print('NewProcessOriginalStoreAndWireVerifiedNoRPC')
"""
    payload = dict(
        args=j.read_view_args,
        snapshot=before,
        execution=EXECUTION,
        hashes={
            m: hashlib.sha256(pair[0][i]).hexdigest() if i <= count else None
            for i, m in enumerate(custody.METHODS)
        },
        original=dict(
            plan=plan.record(),
            execution_sha256=EXECUTION,
            member=target.record(),
            method=custody.METHODS[0],
            phase="HostCRIIntent",
            raw=pair[0][0].hex(),
        ),
    )
    code = code.replace(
        "assert j.host_cri_event(**v['original'])",
        "v['original']['raw']=bytes.fromhex(v['original']['raw'])\nassert j.host_cri_event(**v['original'])",
    )
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        input=canonical(payload),
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout.strip() == b"NewProcessOriginalStoreAndWireVerifiedNoRPC"
    assert j.host_read() == before


@pytest.mark.parametrize("bad", ["pod", "namespace", "handler", "unknown", "duplicate"])
def test_bad_Run_rolls_back_no_history_or_effect(stored, bad):
    j, _, _, pair = stored
    request = message("RunPodSandboxRequest").FromString(pair[0][0])
    if bad == "pod":
        request.config.metadata.uid = "foreign"
    elif bad == "namespace":
        request.config.metadata.namespace = "foreign"
    elif bad == "handler":
        request.runtime_handler = "foreign"
    raw = wire(request)
    if bad == "unknown":
        raw += b"\x98\x06\x01"
    elif bad == "duplicate":
        raw += raw
    before = j.host_read()
    with pytest.raises(ValueError):
        append(stored, raw=raw)
    assert j.host_read() == before


@pytest.mark.parametrize(
    "bad", ["order", "missing-result", "sid", "sandbox", "execution", "member", "start-cid"]
)
def test_foreign_or_unconfirmed_Create_Start_never_adopted(stored, bad):
    j, plan, target, pair = stored
    if bad != "order":
        append(stored)
        if bad != "missing-result":
            append(stored, phase="HostCRIResult")
    index, raw, ex, member = 1, pair[0][1], EXECUTION, target.record()
    if bad in {"sid", "sandbox"}:
        request = message("CreateContainerRequest").FromString(raw)
        if bad == "sid":
            request.pod_sandbox_id = "f" * 64
        else:
            request.sandbox_config.metadata.name = "foreign"
        raw = wire(request)
    elif bad == "execution":
        ex = "f" * 64
    elif bad == "member":
        member = deepcopy(member)
        member["pod_uid"] = "foreign"
    elif bad == "start-cid":
        append(stored, 1)
        append(stored, 1, "HostCRIResult")
        index, raw = 2, wire(message("StartContainerRequest")(container_id="f" * 64))
    before = j.host_read()
    with pytest.raises(ValueError):
        j.host_cri_event(plan.record(), ex, member, custody.METHODS[index], "HostCRIIntent", raw)
    assert j.host_read() == before


@pytest.mark.parametrize("raw", [b"", b"\x0a\x01x", b"\x98\x06\x01"])
def test_invalid_response_never_closes_Unknown(stored, raw):
    j = stored[0]
    append(stored)
    before = j.host_read()
    with pytest.raises(ValueError):
        append(stored, phase="HostCRIResult", raw=raw)
    assert j.host_read() == before and before["unknown_request_outcome"]


def test_actual_32_worker_race_one_first_intent_no_resend(stored):
    j, plan, target, pair = stored
    capture = capture_for(j, plan, target)

    def begin(_):
        try:
            capture.begin(custody.METHODS[0], pair[0][0])
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=32) as pool:
        assert sum(pool.map(begin, range(32))) == 1
    assert j.host_read()["unknown_request_outcome"]
    assert (
        len(j.c.execute("SELECT body FROM events WHERE body LIKE '%HostCRIIntent%'").fetchall())
        == 1
    )


def test_commit_ack_loss_durable_Unknown_no_retry_or_next_effect(stored, monkeypatch):
    j, plan, target, pair = stored
    capture = capture_for(j, plan, target)
    original = j.host_cri_event

    def lost(*a, **kw):
        original(*a, **kw)
        raise OSError("TEST after durable commit")

    monkeypatch.setattr(j, "host_cri_event", lost)
    with pytest.raises(OSError):
        capture.begin(custody.METHODS[0], pair[0][0])
    monkeypatch.setattr(j, "host_cri_event", original)
    before = j.host_read()
    for index in (0, 1):
        with pytest.raises(ValueError):
            capture.begin(custody.METHODS[index], pair[0][index])
    assert j.host_read() == before and before["unknown_request_outcome"]


def test_append_failure_atomic_no_intent_or_new_database(stored, monkeypatch):
    j = stored[0]
    before = j.host_read()
    original = j._append

    def fail(*a):
        original(*a)
        raise OSError("TEST before commit")

    monkeypatch.setattr(j, "_append", fail)
    with pytest.raises(OSError):
        append(stored)
    assert (
        j.host_read() == before
        and j.host_cri_wire(EXECUTION, custody.METHODS[0], "HostCRIIntent") is None
    )


@pytest.mark.parametrize(
    "change", ["readonly", "path", "plan", "execution", "pid", "captured-key", "captured-member"]
)
def test_custody_drift_rejected_before_record(stored, change):
    j, plan, target, pair = stored
    capture = capture_for(j, plan, target)
    before = j.host_read()
    if change == "readonly":
        reader = S1InstallJournal(**j.read_view_args, read_only=True)
        try:
            with pytest.raises(ValueError):
                reader.host_cri_event(
                    plan.record(),
                    EXECUTION,
                    target.record(),
                    custody.METHODS[0],
                    "HostCRIIntent",
                    pair[0][0],
                )
        finally:
            reader.close()
    else:
        if change == "path":
            j.read_view_args["attempt_id"] = "foreign"
        elif change == "plan":
            capture.frame.runtime.host.plan = None
        elif change == "execution":
            capture.frame.value["TEST"] = "foreign"
        elif change == "captured-key":
            capture.execution = "f" * 64
        elif change == "captured-member":
            capture.target = None
        else:
            capture.pid += 1
        with pytest.raises(ValueError):
            capture.begin(custody.METHODS[0], pair[0][0])
    assert j._validate_full()[2] == before["event_head"]


def test_late_response_preserved_after_daemon_stop_no_new_intent(stored):
    j, plan, _, _ = stored
    append(stored)
    request = j.host_read()["operations"]["daemon"]["request"]
    j.host_daemon_event(plan.record(), request, "HostDaemonStopIntent")
    assert append(stored, phase="HostCRIResult") == "Recorded"
    before = j.host_read()
    with pytest.raises(ValueError):
        append(stored, 1)
    assert j.host_read() == before


def test_missing_and_foreign_lookup_no_scan_or_write(stored):
    j = stored[0]
    before = j.host_read()
    assert j.host_cri_wire("f" * 64, custody.METHODS[1], "HostCRIIntent") is None
    with pytest.raises(ValueError):
        j.host_cri_wire(EXECUTION, "StopContainer", "HostCRIIntent")
    assert j.host_read() == before


def test_immutable_SQL_and_raw_chain_corruption_fail_closed(stored):
    j = stored[0]
    append(stored)
    with pytest.raises(sqlite3.IntegrityError):
        j.c.execute("UPDATE events SET body='{}' WHERE seq=(SELECT MAX(seq) FROM events)")
    with pytest.raises(sqlite3.IntegrityError):
        j.c.execute("DELETE FROM events WHERE seq=(SELECT MAX(seq) FROM events)")
    j.c.execute("DROP TRIGGER event_update")  # TEST malicious corruption, never repair.
    j.c.execute("UPDATE events SET body='{}' WHERE seq=(SELECT MAX(seq) FROM events)")
    with pytest.raises(ValueError):
        j.host_cri_wire(EXECUTION, custody.METHODS[0], "HostCRIIntent")
    with pytest.raises(ValueError):
        append(stored, phase="HostCRIResult")


def test_actual_forked_inherited_store_view_refused_before_lock_or_SQL(stored):
    j = stored[0]
    before = j.host_read()
    pid = os.fork()
    if pid == 0:
        try:
            j.host_cri_wire(EXECUTION, custody.METHODS[0], "HostCRIIntent")
        except ValueError:
            os._exit(0)
        os._exit(1)
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 0 and j.host_read() == before


def test_store_mode_drift_or_replacement_never_recreated(stored):
    j = stored[0]
    path = j.directory / "s1-install.sqlite"
    path.chmod(0o644)
    with pytest.raises(ValueError):
        append(stored)
    path.chmod(0o600)
    old = j.directory / "original-preserved.sqlite"
    path.rename(old)
    with pytest.raises(FileNotFoundError):
        append(stored)
    assert old.exists() and not path.exists()


def test_closed_profile_opt_in_no_unknown_configuration_IO(declaration, monkeypatch):
    from gpu_platform_agent.runtime_gpu_host_execution import inputs

    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    declared = deepcopy(declaration)
    declared["rpc"]["request_custody"] = custody.PROFILE
    assert canonical(inputs(declared)) == canonical(declared)
    for invalid in (True, None, "provider", {"profile": custody.PROFILE}):
        declared["rpc"]["request_custody"] = invalid
        with pytest.raises(ValueError):
            inputs(declared)
