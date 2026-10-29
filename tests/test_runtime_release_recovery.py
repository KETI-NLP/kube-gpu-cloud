"""Real original S1/locks/release outbox/CLI; GPU/driver/end are explicit TEST."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_gpu_physical_fact as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_release_recovery as m
from gpu_platform_agent.runtime_allocation_source_install import NAME
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import signed
from runtime_recovery_unwind_helpers import close_failure, construction_interruption
from test_release_outbox import Remote
from test_runtime_allocation_source_install import current as registered_response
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
certificates = fixtures.certificates
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.fence_installed
physical_installed = fixtures.installed
ORIGINAL_RECEIPT = bootstrap.receipt


@pytest.mark.parametrize("stage", ["journal", "source", "prefix"])
@pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit])
def test_constructor_interrupt_releases_original_lock_and_source(
    retained, monkeypatch, stage, error_type
):
    from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource

    construction_interruption(
        m.RuntimeReleaseRawRecovery,
        RuntimeReleaseSource,
        retained["value"],
        stage,
        error_type,
        monkeypatch,
    )


@pytest.mark.parametrize("error_type", [OSError, KeyboardInterrupt])
def test_source_close_failure_still_releases_original_lock_once(retained, monkeypatch, error_type):
    close_failure(m.RuntimeReleaseRawRecovery, retained["value"], error_type, monkeypatch)


def test_primary_interrupt_survives_source_cleanup_failure(retained, monkeypatch):
    from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource

    construction_interruption(
        m.RuntimeReleaseRawRecovery,
        RuntimeReleaseSource,
        retained["value"],
        "prefix",
        KeyboardInterrupt,
        monkeypatch,
        cleanup_failure=True,
    )


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path, request)
    if (
        request.node.name
        == "test_recovered_raw_real_API_PG_ACK_no_settlement_and_current_revocation"
    ):
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


@pytest.fixture
def ended(setup, monkeypatch):
    setup, scans = fixtures.ended.__wrapped__(setup, monkeypatch)
    # TEST provisioning before any release issuer/fact: persist the metadata
    # that the older deadline fixture supplies only in memory. Fresh CLI must
    # use the real signature/hash/receipt reader, not inherit that test double.
    node = setup[1]
    directory = str(node.handler.authority.journal.directory)
    body = ORIGINAL_RECEIPT(directory, setup[-1])
    body.update(
        gpu_managed=True,
        gpu_native_installation={
            "TEST_ONLY_original_installation": True,
            "target_sha256": node.target_sha256,
        },
    )
    envelope = signed(bootstrap.key_at(body["key_file"]), bootstrap.DOMAIN, body)
    Path(directory, bootstrap.NAME).write_bytes(canonical(envelope))
    setup = (*setup[:-1], digest(envelope))
    return setup, scans


def declaration(source, issuer):
    # This NEW TEST provisioning receipt precedes the fact/owner loss. Do not
    # retrofit source.json into any actual/historical installation.
    value = deepcopy(source._value)
    fd = os.open(str(Path(value["directory"], NAME)), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, canonical(value))
        os.fsync(fd)
    finally:
        os.close(fd)
    return dict(
        profile=m.PROFILE,
        directory=str(issuer.authority.journal.directory),
        bootstrap_sha256=issuer.policy["bootstrap_sha256"],
        capability=issuer.capability,
        session_id=issuer.policy["session_id"],
        source_declaration_sha256=digest(value),
        source=value,
    )


@pytest.fixture
def retained(request, monkeypatch):
    capability = getattr(request, "param", "physical_release")
    fixture_name = {
        "physical_release": "physical_installed",
        "launch_fence": "fence_installed",
        "independent_deadline": "deadline_installed",
    }[capability]
    data = request.getfixturevalue(fixture_name)
    setup, source, issuer = data[:3]
    value = declaration(source, issuer)

    def lost(*_):
        raise OSError("TEST outbox copy lost AFTER native fact commit")

    with monkeypatch.context() as patch:
        patch.setattr(source.box, "append", lost)
        with pytest.raises(ValueError):
            issuer.observe()
    state = issuer.authority.journal.state()
    rows = deepcopy(state[m.ROWS[capability]])
    assert rows and source.box.status()["retained"] == 0
    monkeypatch.setattr(bootstrap, "receipt", ORIGINAL_RECEIPT)
    source.close()
    issuer.authority.close()
    root = Path(value["directory"])
    return dict(
        setup=setup,
        issuer=issuer,
        value=value,
        state=state,
        rows=rows,
        native_before=(root / "boundary.sqlite3").read_bytes(),
        bootstrap_before=(root / bootstrap.NAME).read_bytes(),
        declaration_before=Path(value["source"]["directory"], NAME).read_bytes(),
    )


@pytest.mark.parametrize(
    "retained", ["independent_deadline", "launch_fence", "physical_release"], indirect=True
)
def test_original_parent_port_recovers_only_same_committed_release_source(retained):
    import threading

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    f = retained
    value, state = f["value"], f["state"]
    capability = value["capability"]
    parent = object.__new__(OriginalNativeCustodian)
    parent.lock = threading.RLock()
    parent.pid = os.getpid()
    parent.startup = canonical(
        dict(
            execution=dict(
                release_sources={
                    capability: dict(source=value["source"], session_id=value["session_id"])
                }
            )
        )
    )
    parent.recovery_original = lambda: (
        dict(reference={k: value[k] for k in ("directory", "bootstrap_sha256")}),
        state,
        {},
    )
    first = parent.recover_raw(capability=capability)
    second = parent.recover_raw(capability=capability)
    assert first["retained"] == second["retained"] == len(f["rows"])
    assert second["original_parent_custody_retained"] and not second["physical_release_verified"]
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == f["native_before"]


@pytest.mark.parametrize("point", ["before", "during"])
def test_original_parent_current_brackets_release_RPC_without_ACK(retained, monkeypatch, point):
    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    f = retained
    value, state = f["value"], f["state"]
    flags = dict(current=True, remote=0)
    parent = object.__new__(OriginalNativeCustodian)

    def original():
        if not flags["current"]:
            raise ValueError("TEST original parent/S1 drift")
        return dict(reference={k: value[k] for k in ("directory", "bootstrap_sha256")}), state, {}

    parent.recovery_original = original  # Privileged parent TEST; real native/raw/source contracts.
    recovery = m.RuntimeReleaseRawRecovery(value, parent_custody=parent)
    try:
        before = recovery.source.box.status()

        def remote():
            flags["remote"] += 1
            flags["current"] = False
            return {"TEST": True}

        monkeypatch.setattr(recovery.source.remote, "get_registration", remote)
        if point == "before":
            flags["current"] = False
        with pytest.raises(ValueError):
            m._CommittedRemote(recovery, state).get_registration()
        assert flags["remote"] == (0 if point == "before" else 1)
        assert recovery.source.box.status() == before
    finally:
        recovery.close()


@pytest.mark.parametrize(
    "retained", ["independent_deadline", "launch_fence", "physical_release"], indirect=True
)
def test_owner_gone_copies_only_original_fact_without_native_key_binary_or_new_clock(
    retained, monkeypatch
):
    f = retained
    node = f["setup"][1]
    claims, effects = dict(f["setup"][3].gpu_claims), len(f["setup"][5])
    value = f["value"]
    Path(bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]).unlink()
    Path(node.handler.native.binary).unlink()
    Path(node.handler.native.bundle).rename(node.handler.native.bundle + "-TEST-gone")
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("native restore forbidden"))
    recovery = m.RuntimeReleaseRawRecovery(value)
    try:
        result = recovery.recover()
        assert result["retained"] == 1 and result["acknowledged"] == 0
        assert recovery.recover() == result
        rows = recovery.source.box.c.execute(
            "SELECT raw FROM facts ORDER BY session,seq"
        ).fetchall()
        assert rows == [(canonical(f["rows"][0]["fact"]).decode(),)]
        assert all(
            result[k] is False
            for k in [
                "accounting_eligible",
                "release_verified",
                "settlement_authorized",
                "execution_enabled",
                "allocation_authority_verified",
                "independent_deadline_verified",
                "launch_fence_verified",
                "physical_release_verified",
            ]
        )
    finally:
        recovery.close()
    root = Path(value["directory"])
    assert (root / "boundary.sqlite3").read_bytes() == f["native_before"]
    assert (root / bootstrap.NAME).read_bytes() == f["bootstrap_before"]
    assert Path(value["source"]["directory"], NAME).read_bytes() == f["declaration_before"]
    assert f["setup"][3].gpu_claims == claims and len(f["setup"][5]) == effects


def test_live_original_writer_is_not_stolen_and_credentials_not_opened(
    physical_installed, monkeypatch
):
    _, source, issuer, *_ = physical_installed
    value = declaration(source, issuer)
    monkeypatch.setattr(
        m, "RuntimeReleaseSource", lambda *_a, **_k: pytest.fail("credentials before original lock")
    )
    with pytest.raises(m.ReleaseRecoveryError):
        m.RuntimeReleaseRawRecovery(value)
    assert issuer.authority.journal.state().get("gpu_physical_facts") is None


def test_close_only_does_not_create_missing_release_fact_or_source(physical_installed, monkeypatch):
    _, source, issuer, *_ = physical_installed
    value = declaration(source, issuer)
    issuer.authority.close()
    monkeypatch.setattr(
        m, "RuntimeReleaseSource", lambda *_a, **_k: pytest.fail("missing fact opened credentials")
    )
    with pytest.raises(m.ReleaseRecoveryError):
        m.RuntimeReleaseRawRecovery(value)
    assert source.box.status()["retained"] == 0


def test_32_threads_restart_and_competing_owner_copy_once_no_claim_effect(retained):
    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: recovery.recover(), range(32)))
        assert all(r["retained"] == 1 for r in results)
        with pytest.raises(m.ReleaseRecoveryError):
            m.RuntimeReleaseRawRecovery(retained["value"])
        pid = os.fork()
        if pid == 0:
            try:
                recovery.recover()
            except m.ReleaseRecoveryError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(pid, 0)[1] == 91 << 8
    finally:
        recovery.close()
    restarted = m.RuntimeReleaseRawRecovery(retained["value"])
    try:
        assert restarted.recover()["retained"] == 1
    finally:
        restarted.close()


@pytest.mark.parametrize("committed", [False, True])
def test_outbox_response_loss_preserves_same_fact_across_new_instance(
    retained, monkeypatch, committed
):
    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    original = recovery.source.box.append

    def lost(value):
        if committed:
            original(value)
        raise OSError("TEST durable copy response lost")

    monkeypatch.setattr(recovery.source.box, "append", lost)
    with pytest.raises(m.ReleaseRecoveryError):
        recovery.recover()
    recovery.close()
    restarted = m.RuntimeReleaseRawRecovery(retained["value"])
    try:
        assert restarted.recover()["retained"] == 1
        assert restarted.source.box.c.execute("SELECT raw FROM facts").fetchall() == [
            (canonical(retained["rows"][0]["fact"]).decode(),)
        ]
    finally:
        restarted.close()


@pytest.mark.parametrize(
    "fault",
    [
        "source-hash",
        "destination",
        "registration",
        "session",
        "capability",
        "native-bootstrap",
        "missing-declaration",
        "declaration-symlink",
        "declaration-hardlink",
        "declaration-public",
        "declaration-bytes",
    ],
)
def test_wrong_original_source_or_policy_rejects_before_credentials(
    retained, monkeypatch, fault, tmp_path
):
    value = deepcopy(retained["value"])
    path = Path(value["source"]["directory"], NAME)
    if fault == "source-hash":
        value["source_declaration_sha256"] = "f" * 64
    elif fault == "destination":
        value["source"]["transport"]["server"] = "http://127.0.0.1:64329"
    elif fault == "registration":
        value["source"]["registration_sha256"] = "f" * 64
    elif fault == "session":
        value["session_id"] = str(uuid4())
    elif fault == "capability":
        value["capability"] = "launch_fence"
    elif fault == "native-bootstrap":
        value["bootstrap_sha256"] = "f" * 64
    elif fault == "missing-declaration":
        path.rename(path.with_name("TEST-source-preserved"))
    elif fault == "declaration-symlink":
        moved = path.with_name("TEST-source-preserved")
        path.rename(moved)
        path.symlink_to(moved)
    elif fault == "declaration-hardlink":
        os.link(path, tmp_path / "TEST-extra-link")
    elif fault == "declaration-public":
        path.chmod(0o644)
    else:
        path.write_bytes(b"{}")
    monkeypatch.setattr(
        m,
        "RuntimeReleaseSource",
        lambda *_a, **_k: pytest.fail("invalid source opened credentials"),
    )
    with pytest.raises(m.ReleaseRecoveryError):
        m.RuntimeReleaseRawRecovery(value)


@pytest.mark.parametrize(
    "fault",
    ["source-json", "native-bootstrap", "config", "registration", "token", "key", "sidecar"],
)
def test_slow_IO_or_file_drift_blocks_before_copy(retained, fault):
    value = retained["value"]
    recovery = m.RuntimeReleaseRawRecovery(value)
    try:
        if fault == "source-json":
            Path(value["source"]["directory"], NAME).write_bytes(b"{}")
        elif fault == "native-bootstrap":
            path = Path(value["directory"], bootstrap.NAME)
            moved = path.with_name("TEST-bootstrap-preserved")
            path.rename(moved)
            path.write_bytes(retained["bootstrap_before"])
            path.chmod(0o600)
        elif fault == "config":
            recovery.value["session_id"] = str(uuid4())
        elif fault == "sidecar":
            Path(value["directory"], "boundary.sqlite3-wal").touch(mode=0o600)
        else:
            path = Path(
                value["source"][
                    {"registration": "registration_file", "token": "transport", "key": "key_file"}[
                        fault
                    ]
                ]["token_file"]
                if fault == "token"
                else value["source"][
                    {"registration": "registration_file", "key": "key_file"}[fault]
                ]
            )
            path.write_bytes(b"TEST-replaced")
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.recover()
        assert recovery.source.box.status()["retained"] == 0
    finally:
        recovery.close()


@pytest.mark.parametrize("bad", ["conflict", "ahead"])
def test_source_prefix_cannot_replace_or_extend_native_history(retained, bad):
    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    try:
        raw = deepcopy(retained["rows"][0]["fact"])
        if bad == "conflict":
            raw["allocation"]["rank"] += 1
            recovery.source.box.append(raw)
        else:
            recovery.source.box.append(raw)
            raw.update(
                sequence=2,
                previous_hash=digest(raw),
                observed_at=(
                    datetime.fromisoformat(raw["observed_at"]) + timedelta(seconds=1)
                ).isoformat(),
            )
            recovery.source.box.append(raw)
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.recover()
        assert (
            Path(retained["value"]["directory"], "boundary.sqlite3").read_bytes()
            == retained["native_before"]
        )
    finally:
        recovery.close()


def connect_remote(recovery, monkeypatch, *, revoked=False, lose=False):
    remote = Remote(recovery.registered, lose=lose)

    def registration():
        result = registered_response(recovery.registered)
        result["current_registration"] = not revoked
        return result

    monkeypatch.setattr(recovery.source.remote, "get_registration", registration)
    for name in ("list_sessions", "get_session", "get_receipt", "append_fact"):
        monkeypatch.setattr(recovery.source.remote, name, getattr(remote, name))
    return remote


@pytest.mark.parametrize("revoked", [False, True])
def test_existing_release_lookup_before_retry_ACK_and_current_revocation(
    retained, monkeypatch, revoked
):
    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    remote = connect_remote(recovery, monkeypatch, revoked=revoked, lose=True)
    try:
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.flush()
        assert recovery.source.box.status()["acknowledged"] == 0
        if revoked:
            assert not remote.values
        else:
            assert len(remote.values) == 1
            assert recovery.flush()["acknowledged"] == 1
            assert recovery.flush()["delivered"] == 0
            assert list(remote.values.values()) == [retained["rows"][0]["fact"]]
    finally:
        recovery.close()


@pytest.mark.parametrize("fault", ["declaration", "bootstrap", "sidecar"])
def test_native_or_declaration_drift_after_remote_read_never_sends(retained, monkeypatch, fault):
    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    remote = connect_remote(recovery, monkeypatch)

    def changed():
        value = retained["value"]
        if fault == "declaration":
            Path(value["source"]["directory"], NAME).write_bytes(b"{}")
        elif fault == "bootstrap":
            Path(value["directory"], bootstrap.NAME).write_bytes(b"{}")
        else:
            Path(value["directory"], "boundary.sqlite3-wal").touch(mode=0o600)
        return registered_response(recovery.registered)

    monkeypatch.setattr(recovery.source.remote, "get_registration", changed)
    try:
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.flush()
        assert not remote.values and recovery.source.box.status()["acknowledged"] == 0
    finally:
        recovery.close()


def test_fresh_CLI_after_real_storage_owner_exit_copies_same_raw(retained, tmp_path):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch

    value = retained["value"]
    key = bootstrap.key_at(
        bootstrap.receipt(value["directory"], value["bootstrap_sha256"])["key_file"]
    )
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        journal = SignedDispatchJournal(
            value["directory"],
            retained["issuer"].authority.journal.binding,
            key,
            contract=runtime_dispatch,
        )
        os.write(write_fd, b"owned")
        os.close(write_fd)
        assert journal.state() == retained["state"]
        os._exit(91)  # Real abrupt process exit; no journal close/unlock callback.
    os.close(write_fd)
    assert os.read(read_fd, 5) == b"owned"
    os.close(read_fd)
    assert os.waitpid(pid, 0)[1] == 91 << 8
    config = tmp_path / "TEST-private-release-recovery.json"
    fd = os.open(config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, canonical(value))
    finally:
        os.close(fd)
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.runtime_release_recovery",
            "--input",
            str(config),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0 and json.loads(result.stdout)["retained"] == 1
    assert result.stderr == "" and "TEST-token" not in result.stdout
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == retained["native_before"]


def test_recovered_raw_real_API_PG_ACK_no_settlement_and_current_revocation(retained, h):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_release_authority import register
    from test_runtime_allocation_head_api import APITransport

    recovery = m.RuntimeReleaseRawRecovery(retained["value"])
    try:
        source = recovery.source
        before = {
            t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"]
            for t in ("ledger", "usage_intervals")
        }
        register(h, recovery.registered, token=source.remote.token)
        transport = APITransport(h.client)
        open_response = transport.open
        lost = False

        def lose_after_accept(request, timeout):
            nonlocal lost
            response = open_response(request, timeout)
            if request.get_method() == "POST" and not lost:
                lost = True
                response.close()
                raise OSError("TEST API response lost AFTER durable accept")
            return response

        transport.open = lose_after_accept
        source.remote.http = transport
        # Fresh recovery constructs the real remote, not the live issuer TEST methods.
        assert source.remote.get_registration.__func__ is AuthorityRemote.get_registration
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.flush()
        assert lost and source.box.status()["acknowledged"] == 0
        recovery.close()
        recovery = m.RuntimeReleaseRawRecovery(retained["value"])
        source = recovery.source
        source.remote.http = transport
        assert recovery.flush()["acknowledged"] == 1
        assert sum(method == "POST" for method, _ in transport.calls) == 1
        raw = retained["rows"][0]["fact"]
        receipt = source.remote.get_receipt(raw["session_id"], raw["sequence"])
        assert receipt["decision"] == "Accepted"
        assert not receipt["settlement_authorized"] and not receipt["release_verified"]
        assert recovery.flush()["delivered"] == 0
        with h.db.uow() as u:
            u.release_authority.revoke(recovery.registered["registration"]["source_id"], 1)
            u.commit()
        with pytest.raises(m.ReleaseRecoveryError):
            recovery.flush()
        assert {
            t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in before
        } == before
        assert (
            Path(retained["value"]["directory"], "boundary.sqlite3").read_bytes()
            == retained["native_before"]
        )
    finally:
        recovery.close()


def test_closed_input_rejects_raw_provider_clock_without_IO(monkeypatch):
    monkeypatch.setattr(m, "opened", lambda *_a, **_k: pytest.fail("IO on invalid inputs"))
    for field in ("raw", "provider", "clock", "new_source"):
        with pytest.raises(m.ReleaseRecoveryError):
            m.inputs({"profile": m.PROFILE, field: {}})
