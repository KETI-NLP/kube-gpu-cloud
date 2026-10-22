"""Acceptance checks only; simulated restart is never physical authority."""

import copy
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from gpu_platform_client.client import ApiError

from scripts import verify_pilot_cluster_revocation as probe


@pytest.fixture
def case():
    time = [datetime(2026, 10, 22, tzinfo=UTC)]
    state = dict(id="lease", state="Approved", revision=2, credentials_available=True)
    calls, records = [], []

    class Client:
        failure = None

        def access_lease(self, lease):
            return copy.deepcopy(state)

        def cluster_session(self, lease):
            return dict(active=True)

        def issue_cluster_credential(self, lease):
            if state["state"] == "Revoked":
                raise ApiError(403, "AccessLeaseUnavailable", "private error")
            return dict(
                token="TEST-MAC-memory-only",
                audience="gpu-platform:cluster-reader:v1",
                lease_id="lease",
                expires_at=(time[0] + timedelta(seconds=60)).isoformat(),
            )

        def cluster_snapshot(self, token, lease, attempt, resource):
            calls.append(token)
            if self.failure:
                raise self.failure
            if state["state"] == "Revoked":
                raise ApiError(403, "AccessLeaseUnavailable", "private error")
            raise ApiError(503, "ProviderUpstreamUnavailable", "missing actual native LWS")

        def change_access_lease(self, lease, action, values, revision, key):
            assert records[-1][0] == "revoke-intent" and revision == state["revision"]
            state.update(state="Revoked", revision=3, credentials_available=False)
            return copy.deepcopy(state)

    owner, fresh = Client(), Client()
    replacement = dict(
        before=dict(pod_uid="old", deployment_uid="api", image_id="sha256:image"),
        after=dict(pod_uid="new", deployment_uid="api", image_id="sha256:image"),
    )
    restarted = []

    @contextmanager
    def reconnect(deadline):
        assert state["state"] == "Revoked" and records[-1][0] == "revoked-before-restart"
        restarted.append(deadline)
        yield fresh, replacement

    return SimpleNamespace(
        owner=owner,
        fresh=fresh,
        time=time,
        state=state,
        calls=calls,
        records=records,
        reconnect=reconnect,
        restarted=restarted,
        replacement=replacement,
    )


def run(c):
    return probe.verify(
        c.owner,
        c.owner,
        "lease",
        "attempt",
        c.reconnect,
        lambda n, v: c.records.append((n, v)),
        clock=lambda: c.time[0],
    )


def test_same_unexpired_token_and_specific_denial_without_native_success(case):
    c = case
    result = run(c)
    assert c.calls == ["TEST-MAC-memory-only"] * 3
    assert result["same_unexpired_MAC_denied403_before_and_after_restart"]
    assert not result["native_baseline_snapshot_succeeded"]
    assert "TEST-MAC" not in json.dumps(c.records)
    assert len(c.restarted) == 1


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "InvalidClusterCredential"),
        (403, "Forbidden"),
        (503, "ProviderUpstreamUnavailable"),
        (403, "ReaderProviderInactive"),
    ],
)
def test_other_errors_after_restart_are_not_revocation_proof(case, status, code):
    case.fresh.failure = ApiError(status, code, "private")
    with pytest.raises(ValueError, match="DenialNotProven"):
        run(case)
    assert not any(n == "accepted" for n, _ in case.records)


@pytest.mark.parametrize(
    "key,value", [("pod_uid", "old"), ("deployment_uid", "other"), ("image_id", "other")]
)
def test_same_pod_or_drifted_identity_does_not_count_as_restart(case, key, value):
    case.replacement["after"][key] = value
    with pytest.raises(ValueError, match="ReplacementNotProven"):
        run(case)


def test_expired_during_restart_is_not_denial_proof(case):
    c = case
    original = c.reconnect

    @contextmanager
    def expired(deadline):
        with original(deadline) as value:
            c.time[0] = deadline
            yield value

    c.reconnect = expired
    with pytest.raises(ValueError, match="ExpiredNotProven"):
        run(c)
    assert len(c.calls) == 2


def test_baseline_auth_failure_never_revokes_or_restarts(case):
    case.owner.failure = ApiError(401, "InvalidClusterCredential", "private")
    with pytest.raises(ValueError, match="BaselineNotAuthorized"):
        run(case)
    assert case.state["state"] == "Approved" and not case.restarted


def test_durable_intent_failure_never_revokes_or_restarts(case):
    def fail(*_):
        raise OSError("TEST-disk-full")

    with pytest.raises(OSError):
        probe.verify(
            case.owner,
            case.owner,
            "lease",
            "attempt",
            case.reconnect,
            fail,
            clock=lambda: case.time[0],
        )
    assert case.state["state"] == "Approved" and not case.restarted


@pytest.fixture
def native(monkeypatch, tmp_path):
    tmp_path.chmod(0o700)
    time = datetime.now(UTC)
    meta = dict(uid="old", name="api-abc", resourceVersion="17")
    before = dict(pod_uid="old", deployment_uid="api", image_id="image")
    after = before | dict(pod_uid="new")
    effects, guards = [], []
    api = SimpleNamespace(
        base=["TEST-kubectl"],
        _run=None,
        guard=lambda e: guards.append("guard"),
        current=lambda: guards.append("current"),
    )
    check = SimpleNamespace(
        meta=meta,
        before=before,
        after=after,
        effects=effects,
        allowed=True,
        lost=False,
        drift=False,
        not_ready=False,
        time=time,
    )

    def ready(*_):
        return (None if check.not_ready else after) if effects else before

    def get(base, path, **kw):
        current = dict(meta)
        if path.endswith("/pods"):
            return dict(items=[dict(metadata=current)])
        if check.drift:
            current["resourceVersion"] = "18"
        return dict(metadata=current)

    def command(argv, **kw):
        if "can-i" in argv:
            return b"yes\n" if check.allowed else b"no\n"
        assert "delete" in argv and not (tmp_path / "intent-api-pod-restart.json").is_symlink()
        intent = json.loads((tmp_path / "intent-api-pod-restart.json").read_bytes())
        assert json.loads(kw["body"]) == intent["body"]["options"]
        effects.append(kw["body"])
        if check.lost:
            raise subprocess.TimeoutExpired(argv, 1)
        return b"{}"

    monkeypatch.setattr(probe, "ready", ready)
    monkeypatch.setattr(probe, "object_get", get)
    monkeypatch.setattr(probe, "command", command)
    check.api, check.history, check.value, check.directory = (
        api,
        SimpleNamespace(events=[]),
        dict(plan_sha256="a" * 64, target=dict(namespace="pilot")),
        tmp_path,
    )
    return check


def restart(n, **kw):
    return probe.restart_api(
        n.api,
        n.history,
        n.value,
        n.directory,
        n.time + timedelta(seconds=50),
        clock=lambda: n.time,
        **kw,
    )


def test_native_exact_UID_RV_one_delete_preserves_existing_plan(native):
    n = native
    result = restart(n)
    assert result == dict(before=n.before, after=n.after)
    assert json.loads(n.effects[0])["preconditions"] == dict(uid="old", resourceVersion="17")
    with pytest.raises(ValueError, match="IntentExists"):
        restart(n)
    assert len(n.effects) == 1


@pytest.mark.parametrize("fault", ["denied", "drift", "lost", "timeout"])
def test_native_failure_does_not_redelete_or_claim_terminal(native, fault):
    n = native
    n.allowed, n.drift, n.lost, n.not_ready = (
        fault != "denied",
        fault == "drift",
        fault == "lost",
        fault == "timeout",
    )

    def pause(_):
        n.time += timedelta(seconds=51)

    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        restart(n, pause=pause)
    assert len(n.effects) == (1 if fault in {"lost", "timeout"} else 0)
    if (n.directory / "intent-api-pod-restart.json").exists():
        with pytest.raises(ValueError, match="IntentExists"):
            restart(n)
        assert len(n.effects) <= 1


def test_native_concurrent_attempts_have_one_effect(native):
    def attempt(_):
        try:
            restart(native)
            return True
        except (ValueError, FileExistsError):
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))
    assert results.count(True) == 1 and len(native.effects) == 1
