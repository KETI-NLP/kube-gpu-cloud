"""Real SQLite, concurrent callers and process death at intent/effect/result boundaries."""

import multiprocessing
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.callback_inbox import CallbackInbox, CallbackRequest, response_bytes
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import (
    PROFILE_CAPS,
    AllocationIdentity,
    ClaimBinding,
    NodeScope,
    SourceRegistration,
)


def uid():
    return str(uuid4())


@pytest.fixture
def inbox_setup(tmp_path):
    scope = NodeScope(uid(), uid(), uid())
    identity = AllocationIdentity(uid(), 0, uid(), uid(), 0, uid(), "worker", "GPU-" + uid(), scope)
    registration = SourceRegistration(
        uid(),
        uid(),
        1,
        "fixture-authority-v2",
        "a" * 64,
        "b" * 64,
        "authority",
        scope,
        "c" * 64,
        (identity.device_uuid,),
        PROFILE_CAPS["fixture-authority-v2"],
    )
    request = CallbackRequest(
        identity, "Prepare", "stable-prepare", canonical({"device": identity.device_uuid})
    )
    return tmp_path / "inbox", registration, request


class Source:
    def __init__(self, registration, directory, *, phase=None):
        self.registration = registration
        self.directory = Path(directory)
        self.phase = phase
        self.calls = []

    def apply(self, key, request):
        self.calls.append("apply")
        if self.phase == "before_effect":
            os._exit(71)
        # Durable source result lives independently of the callback inbox.
        with (self.directory / "effects").open("ab") as log:
            log.write((key + "\n").encode())
            log.flush()
            os.fsync(log.fileno())
        result = response_bytes(key, request, {"state": "FixturePrepared"})
        with (self.directory / (key + ".receipt")).open("wb") as receipt:
            receipt.write(result)
            receipt.flush()
            os.fsync(receipt.fileno())
        if self.phase == "after_effect":
            os._exit(71)
        return result

    def lookup(self, key, request):
        self.calls.append("lookup")
        path = self.directory / (key + ".receipt")
        return path.read_bytes() if path.exists() else None


def test_twenty_simultaneous_callbacks_one_effect_and_byte_identical_response(inbox_setup):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        with ThreadPoolExecutor(max_workers=20) as pool:
            responses = list(pool.map(lambda _: inbox.handle(request, source), range(20)))
        assert len(set(responses)) == 1 and responses[0] is not None
        assert source.calls == ["apply"]
        before = inbox.snapshot()
        assert before["sequence"] == 3 and len(before["operations"]) == 1
        assert not before["accounting_eligible"] and not before["release_verified"]
    with CallbackInbox(path, registration) as reopened:
        assert reopened.snapshot() == before
        assert reopened.handle(request, source) == responses[0]
        assert source.calls == ["apply"]


def _process_callback(path, registration, request, phase=None):
    class CrashInbox(CallbackInbox):
        def _append(self, kind, key, payload=None):
            super()._append(kind, key, payload)
            if phase == "after_" + kind.lower():
                os._exit(71)

        def _store_result(self, key, raw):
            if phase == "before_result":
                os._exit(71)
            super()._store_result(key, raw)

    with CrashInbox(path, registration) as inbox:
        result = inbox.handle(request, Source(registration, path.parent, phase=phase))
        assert result is not None


def test_twenty_processes_share_one_committed_operation(inbox_setup):
    path, registration, request = inbox_setup
    with CallbackInbox(path, registration, create=True):
        pass
    context = multiprocessing.get_context("spawn")
    processes = [
        context.Process(target=_process_callback, args=(path, registration, request))
        for _ in range(20)
    ]
    for process in processes:
        process.start()
    for process in processes:
        process.join(20)
        assert process.exitcode == 0
    assert len((path.parent / "effects").read_text().splitlines()) == 1
    with CallbackInbox(path, registration) as inbox:
        assert inbox.snapshot()["sequence"] == 3


@pytest.mark.parametrize(
    "phase",
    [
        "after_intent",
        "after_dispatch",
        "before_effect",
        "after_effect",
        "before_result",
        "after_result",
    ],
)
def test_process_death_recovery_never_reapplies_dispatched_effect(inbox_setup, phase):
    path, registration, request = inbox_setup
    with CallbackInbox(path, registration, create=True):
        pass
    process = multiprocessing.get_context("spawn").Process(
        target=_process_callback, args=(path, registration, request, phase)
    )
    process.start()
    process.join(20)
    assert process.exitcode == 71
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration) as inbox:
        result = inbox.handle(request, source)
        if phase in ("after_dispatch", "before_effect"):
            assert result is None and source.calls == ["lookup"]
            assert not (path.parent / "effects").exists()
        else:
            assert result is not None
            expected = (
                ["apply"]
                if phase == "after_intent"
                else []
                if phase == "after_result"
                else ["lookup"]
            )
            assert source.calls == expected
            assert len((path.parent / "effects").read_text().splitlines()) == 1


@pytest.mark.parametrize("failure_kind", ["Intent", "Dispatch", "Result"])
def test_database_failure_before_or_after_effect_is_recoverable(inbox_setup, failure_kind):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        inbox.db.execute(f"""CREATE TRIGGER inject_failure BEFORE INSERT ON events
            WHEN json_extract(NEW.body, '$.kind')='{failure_kind}'
            BEGIN SELECT RAISE(ABORT,'injected disk failure'); END""")
        with pytest.raises(sqlite3.IntegrityError, match="injected disk failure"):
            inbox.handle(request, source)
        assert source.calls == (["apply"] if failure_kind == "Result" else [])
        inbox.db.execute("DROP TRIGGER inject_failure")
    with CallbackInbox(path, registration) as inbox:
        assert inbox.handle(request, source) is not None
        assert source.calls == (["apply", "lookup"] if failure_kind == "Result" else ["apply"])
    assert len((path.parent / "effects").read_text().splitlines()) == 1


@pytest.mark.parametrize("change", ["payload", "identity", "callback_id"])
def test_same_operation_with_different_request_quarantines_and_preserves_result(
    inbox_setup, change
):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    changes = {
        "payload": {"payload": canonical({"different": True})},
        "identity": {"identity": replace(request.identity, pod_uid=uid())},
        "callback_id": {"callback_id": "different"},
    }
    with CallbackInbox(path, registration, create=True) as inbox:
        receipt = inbox.handle(request, source)
        with pytest.raises(ValueError, match="RequestConflict"):
            inbox.handle(replace(request, **changes[change]), source)
        state = inbox.snapshot()
        assert (
            state["quarantined"]
            and state["operations"][request.key(registration)]["response"] == receipt
        )
        with pytest.raises(ValueError, match="InboxQuarantined"):
            inbox.handle(request, source)
    assert source.calls == ["apply"]


def test_new_generation_is_new_operation_not_cached_claim_result(inbox_setup):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        first = inbox.handle(request, source)
        newer = replace(request, identity=replace(request.identity, generation=1))
        assert newer.key(registration) != request.key(registration)
        assert inbox.handle(newer, source) != first
        assert len(inbox.snapshot()["operations"]) == 2
    # The inbox separates operation identities; reducer/admission owns device/claim reuse.
    assert source.calls == ["apply", "apply"]


def test_claim_canonicalization_survives_reopen(inbox_setup):
    path, registration, request = inbox_setup
    identity = request.identity
    claim = ClaimBinding("ns", "claim", uid(), "d" * 64, (identity.pod_uid,))
    request = replace(request, identity=replace(identity, claim=claim))
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        result = inbox.handle(request, source)
    with CallbackInbox(path, registration) as inbox:
        assert inbox.handle(request, source) == result
    assert source.calls == ["apply"]


@pytest.mark.parametrize("change", ["revision", "epoch", "boot", "revoked"])
def test_changed_source_cannot_execute_or_reopen_old_inbox(inbox_setup, change):
    path, registration, request = inbox_setup
    changes = {
        "revision": {"revision": 2},
        "epoch": {"epoch": uid()},
        "revoked": {"revoked": True},
        "boot": {"scope": replace(registration.scope, boot_id=uid())},
    }
    changed = replace(registration, **changes[change])
    source = Source(changed, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        with pytest.raises(ValueError, match="SourceRegistrationChanged"):
            inbox.handle(request, source)
        assert inbox.snapshot()["sequence"] == 0
    with pytest.raises(ValueError, match="SourceRegistrationChanged"):
        CallbackInbox(path, changed)
    assert not source.calls


def test_revoked_registration_preserves_empty_journal_but_denies_effect(inbox_setup):
    path, registration, request = inbox_setup
    registration = replace(registration, revoked=True)
    with CallbackInbox(path, registration, create=True) as inbox:
        with pytest.raises(ValueError, match="SourceRevoked"):
            inbox.handle(request, Source(registration, path.parent))
        assert inbox.snapshot()["sequence"] == 0


@pytest.mark.parametrize(
    "raw", [b"{}", b'{"secret":NaN}', b"null", pytest.param(b"x" * 65537, id="oversized")]
)
def test_invalid_source_response_quarantines_without_cached_success(inbox_setup, raw):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    source.apply = lambda *args: raw
    with CallbackInbox(path, registration, create=True) as inbox:
        with pytest.raises(ValueError):
            inbox.handle(request, source)
        assert inbox.snapshot()["quarantined"]
        assert inbox.snapshot()["operations"][request.key(registration)]["response"] is None


def test_lookup_timeout_keeps_dispatch_and_never_reissues(inbox_setup):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    original = source.apply

    def lose_response(key, request):
        original(key, request)
        raise TimeoutError("response lost")

    source.apply = lose_response
    with CallbackInbox(path, registration, create=True) as inbox:
        with pytest.raises(TimeoutError):
            inbox.handle(request, source)
    with CallbackInbox(path, registration) as inbox:
        assert inbox.handle(request, source) is not None
    assert source.calls == ["apply", "lookup"]


def test_missing_lookup_does_not_enable_retry_flag(inbox_setup):
    path, registration, request = inbox_setup
    source = Source(registration, path.parent)
    source.apply = lambda *args: None
    with CallbackInbox(path, registration, create=True) as inbox:
        assert inbox.handle(request, source) is None
        assert inbox.handle(request, source) is None
        assert source.calls == ["lookup"]
        with pytest.raises(TypeError):
            inbox.handle(request, source, retry_apply=True)


def test_observation_profile_can_cache_callbacks_but_cannot_allocate(inbox_setup):
    path, registration, request = inbox_setup
    registration = replace(
        registration, profile="nri-observation-v2", capabilities=PROFILE_CAPS["nri-observation-v2"]
    )
    source = Source(registration, path.parent)
    with CallbackInbox(path, registration, create=True) as inbox:
        with pytest.raises(ValueError, match="CapabilityDenied"):
            inbox.handle(request, source)
        first = replace(request, verb="Create", callback_id="session:1")
        assert inbox.handle(first, source) is not None
        assert inbox.handle(first, source) is not None
        assert len(inbox.snapshot()["operations"]) == 1
        assert not inbox.snapshot()["execution_enabled"]


def test_journal_immutable_and_private(inbox_setup):
    path, registration, request = inbox_setup
    with CallbackInbox(path, registration, create=True) as inbox:
        inbox.handle(request, Source(registration, path.parent))
        for table in ("identity", "events"):
            with pytest.raises(sqlite3.IntegrityError, match="immutable"):
                inbox.db.execute("DELETE FROM " + table)
        assert (path.stat().st_mode & 0o777) == 0o700
        assert ((path / "inbox.sqlite3").stat().st_mode & 0o777) == 0o600
    alternate = path.parent / "link"
    alternate.symlink_to(path, target_is_directory=True)
    with pytest.raises(ValueError, match="PrivatePathRequired"):
        CallbackInbox(alternate, registration)
