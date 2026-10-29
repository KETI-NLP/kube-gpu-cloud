"""Real signed private SQLite/outbox/locks/CLI; GPU/kernel end is TEST only."""

import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_gpu_allocation_close as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_allocation_recovery import (
    PROFILE,
    AllocationRecoveryError,
    RuntimeAllocationRawRecovery,
)
from gpu_platform_agent.runtime_allocation_recovery import (
    inputs as recovery_inputs,
)
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as contract
from runtime_recovery_unwind_helpers import close_failure, construction_interruption
from test_allocation_outbox import Remote
from test_runtime_allocation_source import record
from test_user_serving_metering import metered_user  # noqa: F401

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
certificates = fixtures.certificates


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path)
    if request.node.name.startswith("test_transport_guard_actual_API_accept_loss"):
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


@pytest.mark.parametrize("stage", ["journal", "source", "prefix"])
@pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit])
def test_constructor_interrupt_releases_original_lock_and_source(
    retained, monkeypatch, stage, error_type
):
    from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource

    construction_interruption(
        RuntimeAllocationRawRecovery,
        RuntimeAllocationSource,
        retained[2],
        stage,
        error_type,
        monkeypatch,
    )


@pytest.mark.parametrize("error_type", [OSError, KeyboardInterrupt])
def test_source_close_failure_still_releases_original_lock_once(retained, monkeypatch, error_type):
    close_failure(RuntimeAllocationRawRecovery, retained[2], error_type, monkeypatch)


def test_primary_interrupt_survives_source_cleanup_failure(retained, monkeypatch):
    from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource

    construction_interruption(
        RuntimeAllocationRawRecovery,
        RuntimeAllocationSource,
        retained[2],
        "prefix",
        KeyboardInterrupt,
        monkeypatch,
        cleanup_failure=True,
    )


def declaration(setup, tmp_path):
    prepared, node, *_, receipt = setup
    source = record(
        prepared[2].directory,
        prepared[2].registered,
        prepared[2].private_key,
        prepared[4],
        tmp_path,
    )
    age = node.handler.head_reader.max_age
    source["max_age_us"] = (age.days * 86400 + age.seconds) * 1_000_000 + age.microseconds
    return {
        "profile": PROFILE,
        "directory": str(node.handler.authority.journal.directory),
        "bootstrap_sha256": receipt,
        "source": source,
    }


def close_without_transport(setup, monkeypatch):
    _, node, issuer, *_ = setup
    box = setup[0][2]
    original = box.append

    def lost(value):
        if value["allocation"]["ended_at"] is not None:
            raise OSError("TEST source copy unavailable after committed native Close")
        return original(value)

    with monkeypatch.context() as patch:
        patch.setattr(box, "append", lost)
        with pytest.raises(GPUAllocationError):
            issuer.close_allocation()
    assert node.handler.authority.journal.state()["gpu_allocation_close"]
    assert box.status()["retained"] == 1  # Keep testing genuinely UNCOPIED original Close.


@pytest.fixture
def retained(ended, tmp_path, monkeypatch):
    setup, scans = ended
    close_without_transport(setup, monkeypatch)
    value = declaration(setup, tmp_path)
    state = deepcopy(setup[1].handler.authority.journal.state())
    setup[1].handler.authority.close()
    return setup, scans, value, state


def test_owner_gone_recovers_exact_close_without_native_key_or_runtime(retained, h, monkeypatch):
    setup, scans, value, state = retained
    _, node, _, owner, _, calls, *_ = setup
    claims, effects = dict(owner.gpu_claims), len(calls)
    native = node.handler.native
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    Path(native.binary).unlink()
    Path(native.bundle).rename(Path(native.bundle + "-vanished"))
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    receipt = Path(value["directory"], bootstrap.NAME).read_bytes()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("native restore forbidden"))
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        result = recovery.recover()
        rows = recovery.source.box.c.execute("SELECT raw FROM snapshots ORDER BY seq").fetchall()
        assert json.loads(rows[-1][0]) == state["gpu_allocation_close"]["snapshot"]
        assert result["retained"] == 2 and result["acknowledged"] == 0
        assert recovery.recover() == result
        assert all(
            result[k] is False
            for k in (
                "execution_enabled",
                "accounting_eligible",
                "release_verified",
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
    finally:
        recovery.close()
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before
    assert Path(value["directory"], bootstrap.NAME).read_bytes() == receipt
    assert len(scans) == 2 and len(calls) == effects and owner.gpu_claims == claims
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0


def test_32_threads_and_competing_process_never_duplicate_or_steal_lock(retained):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda _: recovery.recover(), range(32)))
        assert all(r["retained"] == 2 for r in results)
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value)
        pid = os.fork()
        if pid == 0:
            try:
                recovery.recover()
            except AllocationRecoveryError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(pid, 0)[1] == 91 << 8
    finally:
        recovery.close()
    reopened = RuntimeAllocationRawRecovery(value)
    assert reopened.recover()["retained"] == 2
    reopened.close()


def test_live_original_owner_refused_before_source_open(ended, tmp_path):
    setup, _ = ended
    setup[2].close_allocation()
    value = declaration(setup, tmp_path)
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)
    assert setup[0][2].status() == before


@pytest.mark.parametrize("closed", [False, True])
def test_only_committed_close_may_be_recovered(ended, tmp_path, closed, monkeypatch):
    setup, _ = ended
    if closed:
        close_without_transport(setup, monkeypatch)
    value = declaration(setup, tmp_path)
    setup[1].handler.authority.close()
    if not closed:
        before = setup[0][2].status()
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value)
        assert setup[0][2].status() == before
    else:
        recovery = RuntimeAllocationRawRecovery(value)
        assert recovery.recover()["retained"] == 2
        recovery.close()


@pytest.mark.parametrize("suffix", ["-journal", "-wal", "-shm"])
def test_uncertain_sqlite_sidecar_never_repaired_or_read_as_commit(retained, suffix):
    setup, _, value, _ = retained
    file = Path(value["directory"], "boundary.sqlite3" + suffix)
    file.write_bytes(b"TEST uncertain transaction")
    file.chmod(0o600)
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError):
        RuntimeAllocationRawRecovery(value)
    assert file.read_bytes() == b"TEST uncertain transaction" and setup[0][2].status() == before


@pytest.mark.parametrize(
    "change",
    [
        "missing_lock",
        "lock_alias",
        "journal_alias",
        "schema",
        "signature",
        "bootstrap",
        "policy",
        "session",
        "extra",
        "raw",
    ],
)
def test_original_identity_signature_policy_and_closed_inputs_required(retained, change, tmp_path):
    setup, _, value, _ = retained
    root = Path(value["directory"])
    if change == "missing_lock":
        (root / "writer.lock").unlink()
    elif change == "lock_alias":
        os.link(root / "writer.lock", root / "alias")
    elif change == "journal_alias":
        os.link(root / "boundary.sqlite3", root / "alias")
    elif change in {"schema", "signature"}:
        with sqlite3.connect(root / "boundary.sqlite3") as db:
            if change == "schema":
                db.execute("DROP TRIGGER records_no_update")
            else:
                db.execute("DROP TRIGGER records_no_update")
                row = db.execute(
                    "SELECT sequence,body FROM records ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                altered = json.loads(row[1])
                altered["signature"] = "0" * 128
                db.execute(
                    "UPDATE records SET body=? WHERE sequence=?",
                    (canonical(altered).decode(), row[0]),
                )
                db.execute(
                    "CREATE TRIGGER records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END"
                )
    elif change == "bootstrap":
        value["bootstrap_sha256"] = "0" * 64
    elif change == "policy":
        value["source"]["max_age_us"] += 1
    elif change == "session":
        value["source"]["session_id"] = str(uuid4())
    else:
        value[change] = True
    before = setup[0][2].status()
    with pytest.raises(AllocationRecoveryError, match="^RuntimeAllocationRawRecoveryRejected$"):
        RuntimeAllocationRawRecovery(value)
    assert setup[0][2].status() == before
    if change == "missing_lock":
        assert not (root / "writer.lock").exists()


@pytest.mark.parametrize(
    "changed", ["key_file", "registration_file", "token_file", "database", "bootstrap", "lock"]
)
def test_drift_after_open_denies_before_source_append(retained, changed):
    setup, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        if changed in {"database", "bootstrap", "lock"}:
            name = {
                "database": "boundary.sqlite3",
                "bootstrap": bootstrap.NAME,
                "lock": "writer.lock",
            }[changed]
            path = Path(value["directory"], name)
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)
            path.chmod(0o600)
        else:
            path = Path(
                value["source"]["transport"][changed]
                if changed == "token_file"
                else value["source"][changed]
            )
            path.write_bytes(b"TEST changed secret must never escape")
        with pytest.raises(AllocationRecoveryError, match="^RuntimeAllocationRawRecoveryRejected$"):
            recovery.recover()
        assert setup[0][2].status()["retained"] == 1
    finally:
        recovery.close()


@pytest.mark.parametrize("committed", [False, True])
def test_outbox_response_loss_then_new_process_instance_exact_retry(retained, committed):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    append = recovery.source.box.append

    def lost(raw):
        if committed:
            append(raw)
        raise OSError("TEST secret response loss")

    recovery.source.box.append = lost
    with pytest.raises(AllocationRecoveryError):
        recovery.recover()
    recovery.close()
    restarted = RuntimeAllocationRawRecovery(value)
    assert restarted.recover()["retained"] == 2
    restarted.close()


@pytest.mark.parametrize("revoked", [False, True])
def test_flush_current_registration_and_existing_lost_reply_ack_engine(
    retained, monkeypatch, revoked
):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    remote = Remote(recovery.registered, lose=True)
    calls = []

    def registration():
        calls.append("registration")
        return {
            "registration": recovery.registered,
            "registration_digest": digest(recovery.registered),
            "current_registration": not revoked,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }

    monkeypatch.setattr(recovery.source.remote, "get_registration", registration)
    for name in ("list_sessions", "get_session", "get_receipt", "append_snapshot"):
        monkeypatch.setattr(recovery.source.remote, name, getattr(remote, name))
    try:
        if revoked:
            with pytest.raises(AllocationRecoveryError):
                recovery.flush()
            assert remote.values == {} and recovery.source.box.status()["acknowledged"] == 0
        else:
            with pytest.raises(AllocationRecoveryError):
                recovery.flush()  # Durable accept, reply lost; no guessed ACK.
            assert recovery.source.box.status()["acknowledged"] == 0
            assert recovery.flush()["acknowledged"] == 2
            assert recovery.flush()["acknowledged"] == 2
            assert len(remote.values) == 2 and len(calls) >= 4
    finally:
        recovery.close()


@pytest.mark.parametrize("bad", ["raw", "config"])
def test_conflicting_source_prefix_or_mutated_policy_cannot_publish(retained, bad):
    _, _, value, state = retained
    recovery = RuntimeAllocationRawRecovery(value)
    try:
        if bad == "config":
            recovery.value["source"]["max_age_us"] += 1
        else:
            foreign = deepcopy(state["gpu_allocation_close"]["snapshot"])
            foreign["allocation"]["rank"] += 1
            recovery.source.box.append(foreign)
        with pytest.raises(AllocationRecoveryError):
            recovery.recover()
    finally:
        recovery.close()


def test_source_ahead_of_native_copy_original_publisher_repairs_only_copy(retained):
    setup, _, value, original = retained
    prepared, node, issuer, _, _, calls, *_ = setup
    recovery = RuntimeAllocationRawRecovery(value)
    assert recovery.recover()["retained"] == 2
    recovery.close()
    factory = prepared[1]
    from gpu_platform_agent import runtime_gpu_node

    with runtime_gpu_node.restore(
        value["directory"],
        value["bootstrap_sha256"],
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
        kernel=node.device.kernel,
    ) as restored:
        before = len(calls)
        result = RuntimeAllocationPublisher(restored.handler.authority, issuer.target).recover()
        state = restored.handler.authority.journal.state()
        assert result["retained"] == result["journaled"] == 2
        assert state["gpu_allocation_close"] == original["gpu_allocation_close"]
        assert len(calls) == before


def test_real_storage_owner_exit_then_fresh_cli_preserves_native_bytes(retained, tmp_path):
    setup, _, value, state = retained
    key = bootstrap.key_at(setup[0][1]["key_file"])
    root = Path(value["directory"])
    before = (root / "boundary.sqlite3").read_bytes()
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        # Actual storage owner with original key/lock; GPU positive remains TEST.
        journal = SignedDispatchJournal(
            value["directory"],
            state["binding"] if "binding" in state else setup[1].handler.authority.journal.binding,
            key,
            contract=contract,
        )
        assert journal.state()["gpu_allocation_close"] == state["gpu_allocation_close"]
        os.write(write_fd, b"owned")
        os._exit(91)  # No context exit/close; kernel releases original flock.
    os.close(write_fd)
    assert os.read(read_fd, 10) == b"owned"
    os.close(read_fd)
    assert os.waitpid(pid, 0)[1] == 91 << 8
    path = tmp_path / "recovery-input.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.runtime_allocation_recovery",
            "--input",
            str(path),
        ],
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(result.stdout)["retained"] == 2
    assert (root / "boundary.sqlite3").read_bytes() == before


def test_bad_closed_config_is_rejected_without_io(monkeypatch):
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    with pytest.raises(AllocationRecoveryError):
        recovery_inputs({"profile": PROFILE, "raw": {}, "callback": "module.provider"})


def guarded_remote(recovery, monkeypatch, remote=None):
    from test_runtime_allocation_source_install import current as registration

    remote = remote or Remote(recovery.registered)
    monkeypatch.setattr(
        recovery.source.remote, "get_registration", lambda: registration(recovery.registered)
    )
    for name in ("list_sessions", "get_session", "get_receipt", "append_snapshot"):
        monkeypatch.setattr(recovery.source.remote, name, getattr(remote, name))
    return remote


def drift_fixture(value, fault):
    """Only disposable TEST files; restore originals for independent reopen assertions."""
    root = Path(value["directory"])
    if fault == "sidecar":
        path = root / "boundary.sqlite3-wal"
        path.touch(mode=0o600)
        return path.unlink
    if fault == "database":
        path, retained = root / "boundary.sqlite3", root / "TEST-original-boundary.sqlite3"
        path.rename(retained)
        shutil.copyfile(retained, path)
        path.chmod(0o600)
        return lambda: os.replace(retained, path)
    path = (
        root / bootstrap.NAME
        if fault == "bootstrap"
        else Path(value["source"]["transport"]["token_file"])
    )
    original = path.read_bytes()
    path.write_bytes(b"{}" if fault == "bootstrap" else b"TEST-rotated-secret-not-for-output")
    return lambda: path.write_bytes(original)


@pytest.mark.parametrize(
    "method", ["list_sessions", "get_session", "get_receipt", "append_snapshot"]
)
@pytest.mark.parametrize("fault", ["bootstrap", "database", "sidecar", "token"])
def test_transport_guard_rechecks_originals_after_every_remote_call(
    retained, monkeypatch, method, fault
):
    _, _, value, _ = retained
    native = Path(value["directory"], "boundary.sqlite3").read_bytes()
    recovery = RuntimeAllocationRawRecovery(value)
    remote = guarded_remote(recovery, monkeypatch)
    forward = getattr(remote, method)
    restore = []

    def changed(*args):
        result = forward(*args)
        if not restore:
            restore.append(drift_fixture(value, fault))
        return result

    monkeypatch.setattr(recovery.source.remote, method, changed)
    try:
        with pytest.raises(AllocationRecoveryError, match="^RuntimeAllocationRawRecoveryRejected$"):
            recovery.flush()
        assert restore
        # An already committed POST remains uncertain, never ACKed or followed
        # by a second POST. Read-side drift must precede ANY remote append.
        assert len(remote.values) == (1 if method == "append_snapshot" else 0)
        assert recovery.source.box.status()["acknowledged"] == 0
        assert recovery.source.box.status()["retained"] == 2
    finally:
        recovery.close()
        for original in restore:
            original()  # TEST restoration only; product never repairs these inputs.
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == native


@pytest.mark.parametrize("point", ["sessions", "post"])
def test_transport_guard_actual_API_accept_loss_then_fresh_recovery_no_duplicate_or_accounting(
    retained, h, point, monkeypatch
):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_allocation_authority_provider import register
    from test_runtime_allocation_head_api import APITransport

    _, _, value, _ = retained
    native = Path(value["directory"], "boundary.sqlite3").read_bytes()
    before = {
        name: query(h, f"SELECT count(*) AS n FROM control.{name}")[0]["n"]
        for name in ("ledger", "usage_intervals")
    }
    transport = APITransport(h.client)
    original_init = AuthorityRemote.__init__

    def reopen():
        def original_transport(self, *args, **kwargs):
            original_init(self, *args, **kwargs, opener=transport)

        with monkeypatch.context() as patch:
            patch.setattr(AuthorityRemote, "__init__", original_transport)
            return RuntimeAllocationRawRecovery(value)

    recovery = reopen()  # Pin the TEST API transport at construction, never replace _http.
    register(h, recovery.registered, recovery.source.remote.token)
    opened = transport.open
    restore = []

    def changed(request, timeout):
        result = opened(request, timeout)
        selected = (
            request.get_method() == "POST"
            if point == "post"
            else request.full_url.endswith("/allocation-authority-sessions")
        )
        if selected and not restore:
            restore.append(drift_fixture(value, "sidecar"))
        return result

    transport.open = changed
    try:
        with pytest.raises(AllocationRecoveryError):
            recovery.flush()
        assert restore and recovery.source.box.status()["acknowledged"] == 0
        posts = sum(method == "POST" for method, _ in transport.calls)
        assert posts == (1 if point == "post" else 0)
    finally:
        recovery.close()
        for original in restore:
            original()
    transport.open = opened
    recovery = reopen()
    try:
        result = recovery.flush()
        assert result["acknowledged"] == 2 and not result["settlement_authorized"]
        assert sum(method == "POST" for method, _ in transport.calls) == 2
        assert recovery.flush()["delivered"] == 0
        with h.db.uow() as u:
            u.allocation_authority.revoke(recovery.registered["registration"]["source_id"], 1)
            u.commit()
        with pytest.raises(AllocationRecoveryError):
            recovery.flush()
        assert {
            name: query(h, f"SELECT count(*) AS n FROM control.{name}")[0]["n"] for name in before
        } == before
        assert Path(value["directory"], "boundary.sqlite3").read_bytes() == native
    finally:
        recovery.close()


def test_transport_guard_lost_existing_receipt_never_guesses_ACK_and_reopen_looks_up(
    retained, monkeypatch
):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    recovery.recover()
    envelope = json.loads(
        recovery.source.box.c.execute("SELECT envelope FROM snapshots WHERE seq=1").fetchone()[0]
    )
    remote = guarded_remote(recovery, monkeypatch)
    remote.append_snapshot(envelope)  # Original remote accepted, local ACK still missing.
    get = remote.get_receipt
    restore = []

    def changed(*args):
        result = get(*args)
        if not restore:
            restore.append(drift_fixture(value, "sidecar"))
        return result

    monkeypatch.setattr(recovery.source.remote, "get_receipt", changed)
    try:
        with pytest.raises(AllocationRecoveryError):
            recovery.flush()
        assert recovery.source.box.status()["acknowledged"] == 0 and len(remote.values) == 1
    finally:
        recovery.close()
        for original in restore:
            original()
    recovery = RuntimeAllocationRawRecovery(value)
    guarded_remote(recovery, monkeypatch, remote)
    posts = []
    append = remote.append_snapshot

    def counted(item):
        posts.append(item["body"]["snapshot"]["sequence"])
        return append(item)

    monkeypatch.setattr(recovery.source.remote, "append_snapshot", counted)
    try:
        assert recovery.flush()["acknowledged"] == 2
        assert recovery.flush()["delivered"] == 0 and posts == [2]
    finally:
        recovery.close()


def test_transport_guard_32_flushes_reuse_existing_mutex_and_exact_ACKs(retained, monkeypatch):
    _, _, value, _ = retained
    recovery = RuntimeAllocationRawRecovery(value)
    remote = guarded_remote(recovery, monkeypatch)
    posts = []
    append = remote.append_snapshot

    def counted(item):
        posts.append(item["body"]["snapshot"]["sequence"])
        return append(item)

    monkeypatch.setattr(recovery.source.remote, "append_snapshot", counted)
    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda _: recovery.flush(), range(32)))
        assert all(row["acknowledged"] == 2 for row in results)
        assert sum(row["delivered"] for row in results) == 2
        assert posts == [1, 2] and len(remote.values) == 2
    finally:
        recovery.close()


@pytest.mark.parametrize("fault", ["signature", "foreign", "not_retained"])
def test_transport_guard_only_exact_retained_original_signed_envelope_may_send(
    retained, monkeypatch, fault
):
    from gpu_platform_agent import runtime_allocation_recovery as module
    from gpu_platform_evidence.allocation_authority import signed

    _, _, value, state = retained
    recovery = RuntimeAllocationRawRecovery(value)
    if fault != "not_retained":
        recovery.recover()
    remote = guarded_remote(recovery, monkeypatch)
    envelope = json.loads(
        recovery.source.box.c.execute("SELECT envelope FROM snapshots WHERE seq=1").fetchone()[0]
    )
    if fault == "signature":
        envelope["signature"] = "0" * 128
    elif fault == "foreign":
        changed = deepcopy(envelope["body"]["snapshot"])
        changed["allocation"]["rank"] = 1 - changed["allocation"]["rank"]
        envelope = signed(recovery.key, recovery.registered, changed)
    else:
        # Valid original end, but not yet present in THIS retained outbox prefix.
        envelope = signed(
            recovery.key, recovery.registered, state["gpu_allocation_close"]["snapshot"]
        )
    try:
        with pytest.raises(ValueError):
            module._CommittedRemote(recovery, recovery._state()).append_snapshot(envelope)
        assert not remote.values and recovery.source.box.status()["acknowledged"] == 0
    finally:
        recovery.close()


@pytest.mark.parametrize("closed", [False, True])
def test_transport_guard_real_blocked_storage_owner_SIGKILL_then_original_only_CLI(
    ended, tmp_path, monkeypatch, closed
):
    setup, _ = ended
    if closed:
        close_without_transport(setup, monkeypatch)
    value = declaration(setup, tmp_path)
    node = setup[1]
    key = bootstrap.key_at(setup[0][1]["key_file"])
    binding = node.handler.authority.journal.binding
    node.handler.authority.close()
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    ready_read, ready_write = os.pipe()
    blocked_read, blocked_write = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(ready_read)
        os.close(blocked_write)
        try:
            journal = SignedDispatchJournal(value["directory"], binding, key, contract=contract)
            assert bool(journal.state().get("gpu_allocation_close")) == closed
            os.write(ready_write, b"owned")
            os.read(blocked_read, 1)  # CPU stand-in for blocked IO, NOT an actual native call.
            os._exit(95)
        except BaseException:
            os.write(ready_write, b"failed")
            os._exit(94)
    os.close(ready_write)
    os.close(blocked_read)
    fd = os.pidfd_open(pid)
    waited = False
    try:
        assert os.read(ready_read, 10) == b"owned"
        with pytest.raises(AllocationRecoveryError):
            RuntimeAllocationRawRecovery(value)  # Live writer cannot be stolen.
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        status = os.waitpid(pid, 0)[1]
        waited = True
        assert status == signal.SIGKILL
    finally:
        if not waited:
            try:
                signal.pidfd_send_signal(fd, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)
        for descriptor in (fd, ready_read, blocked_write):
            os.close(descriptor)
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    path = tmp_path / "crash-recovery-input.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.runtime_allocation_recovery",
            "--input",
            str(path),
        ],
        capture_output=True,
        timeout=30,
    )
    if closed:
        assert result.returncode == 0
        output = json.loads(result.stdout)
        assert output["retained"] == 2 and not output["settlement_authorized"]
    else:
        assert result.returncode == 1 and not result.stdout
        assert result.stderr == b"RuntimeAllocationRawRecoveryRejected\n"
        assert setup[0][2].status()["retained"] == 1
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before


@pytest.mark.parametrize("fault", [None, "sidecar", "target", "key", "signature", "pin", "managed"])
def test_parent_read_only_original_prefix_while_writer_remains_held(setup, monkeypatch, fault):
    from gpu_platform_agent import runtime_native_fd_custody as publication

    prepared, node, *_rest, receipt = setup
    journal = node.handler.authority.journal
    directory = str(journal.directory)
    body = bootstrap.receipt(directory, receipt)
    # Existing provisioning fixture is not a host GPU/root installation. Only
    # its managed marker is projected TEST; signatures/schema/raw/writer real.
    original_receipt = bootstrap.receipt
    monkeypatch.setattr(
        bootstrap, "receipt", lambda *args: original_receipt(*args) | {"gpu_managed": True}
    )
    ref = dict(
        directory=directory,
        directory_pin=body["directory_pin"],
        bootstrap_sha256=receipt,
        public_key=body["public_key"],
        plan_sha256=body["plan_sha256"],
        binding=journal.binding,
    )
    execution = dict(
        binding=body["target"]["binding"],
        start_before=body["target"]["start_before"],
        allocation_plan={k: v for k, v in prepared[6].items() if k != "container_id"},
    )
    before = Path(directory, "boundary.sqlite3").read_bytes()
    state = journal.state()
    if fault == "sidecar":
        Path(directory, "boundary.sqlite3-journal").write_bytes(b"TEST uncertain")
    elif fault == "target":
        execution["allocation_plan"]["allocation_id"] = str(uuid4())
    elif fault == "key":
        ref["public_key"] = "0" * 64
    elif fault == "signature":
        ref["bootstrap_sha256"] = "0" * 64
    elif fault == "pin":
        ref["directory_pin"] = ref["directory_pin"] | {"inode": body["directory_pin"]["inode"] + 1}
    elif fault == "managed":
        monkeypatch.setattr(bootstrap, "receipt", original_receipt)
    try:
        if fault is None:
            # Prove no native/private key load and no lifetime writer adoption.
            monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("private native restore"))
            assert publication.read_prefix(ref, execution) == state
        else:
            with pytest.raises(ValueError):
                publication.read_prefix(ref, execution)
    finally:
        if fault == "sidecar":
            Path(directory, "boundary.sqlite3-journal").unlink()  # Own TEST file only.
    assert Path(directory, "boundary.sqlite3").read_bytes() == before
    assert journal.state() == state


@pytest.mark.parametrize("point", ["before", "during", None])
def test_retained_parent_current_guard_brackets_original_transport(retained, monkeypatch, point):
    import threading

    from gpu_platform_agent.runtime_allocation_recovery import _CommittedRemote
    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    _, _, value, state = retained
    parent = object.__new__(OriginalNativeCustodian)
    flags = dict(current=True, checks=0, remote=0)

    def original():
        flags["checks"] += 1
        if not flags["current"]:
            raise ValueError("TEST original parent/S1 replaced")
        return dict(reference={k: value[k] for k in ("directory", "bootstrap_sha256")}), state, {}

    parent.recovery_original = original  # TEST privileged parent; native raw/locks/outbox real.
    parent.lock = threading.RLock()
    recovery = RuntimeAllocationRawRecovery(value, parent_custody=parent)
    try:
        before = recovery.source.box.status()

        def remote():
            flags["remote"] += 1
            if point == "during":
                flags["current"] = False
            return {"TEST": True}

        monkeypatch.setattr(recovery.source.remote, "get_registration", remote)
        if point == "before":
            flags["current"] = False
        if point is None:
            assert _CommittedRemote(recovery, state).get_registration() == {"TEST": True}
        else:
            with pytest.raises(ValueError):
                _CommittedRemote(recovery, state).get_registration()
        assert flags["remote"] == (0 if point == "before" else 1)
        assert recovery.source.box.status() == before
    finally:
        recovery.close()


def test_original_parent_port_copies_committed_allocation_and_reopens_same_source(retained):
    import threading

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    _, _, value, state = retained
    parent = object.__new__(OriginalNativeCustodian)
    parent.lock = threading.RLock()
    parent.pid = os.getpid()
    parent.startup = canonical(dict(execution=dict(source=value["source"])))
    parent.recovery_original = lambda: (
        dict(reference={k: value[k] for k in ("directory", "bootstrap_sha256")}),
        state,
        {},
    )
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    assert parent.recover_raw()["retained"] == 2
    result = parent.recover_raw()
    assert result["retained"] == 2 and not result["physical_release_verified"]
    assert result["original_parent_custody_retained"]
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before
