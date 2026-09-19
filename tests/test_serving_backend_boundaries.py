"""Lock-wait authority races and real restore of backend/credential state."""

from uuid import uuid4

import pytest
from gpu_platform.adapters.completion_backend import PinnedCompletionBackend
from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from test_observation_archive_outbox import restored_db as _restored_db
from test_quota_accounting import query
from test_reader_provider_https import tls as _tls
from test_serving_backends import complete, issue, register, revoke
from test_serving_backends import registered as _registered
from test_serving_groups import group_row
from test_serving_invocations import answer

registered = _registered
restored_db = _restored_db
tls = _tls


@pytest.mark.parametrize("when", ["before-issue", "before-result"])
def test_token_rotated_while_waiting_for_guard_is_rechecked(h, registered, monkeypatch, when):
    f = registered
    assert register(h, f).status_code == 200
    secret = issue(h, f).json()["token"]
    original = CreditExecution.lock
    count = 0
    target = 1 if when == "before-issue" else 2

    def interleave(self, tenant):
        nonlocal count
        count += 1
        if count == target:
            f.service.issue_credential(h.token, f.row["id"])
        return original(self, tenant)

    monkeypatch.setattr(CreditExecution, "lock", interleave)
    result = complete(h, f, secret)
    assert result.status_code == 401, result.text
    assert "Paris" not in result.text
    stored = query(h, "SELECT * FROM control.serving_invocations")
    if when == "before-issue":
        assert not stored and not f.engine.calls
    else:
        assert stored[0]["state"] == "Withheld" and stored[0]["response"] is None
        assert len(f.engine.calls) == 1


@pytest.mark.parametrize("change", ["revoke", "epoch"])
def test_backend_changed_during_pre_send_witness_never_issues(h, registered, change):
    f = registered
    register(h, f)

    def changed(value):
        if change == "revoke":
            revoke(h, f)
        else:
            f.catalog.value["credential_epoch"] = str(uuid4())
        return value

    f.engine.proof = changed
    response = complete(h, f)
    assert response.status_code == 503, response.text
    assert not query(h, "SELECT * FROM control.serving_invocations")
    assert not f.engine.calls


def test_revoke_during_registration_witness_prevents_reactivation(h, registered):
    f = registered
    register(h, f)
    f.engine.proof = lambda v: (revoke(h, f), v)[1]
    response = register(h, f, revision=1, key="stale replacement")
    assert response.status_code == 412, response.text
    assert f.service.get(h.operator, f.row["id"])["state"] == "Revoked"
    assert len(query(h, "SELECT * FROM control.serving_backends")) == 1


@pytest.mark.parametrize("revoked", [False, True])
def test_restore_keeps_registration_credentials_and_request_binding(
    h, registered, restored_db, revoked
):
    f = registered
    registration = register(h, f).json()
    token = issue(h, f).json()["token"]
    value = complete(h, f, token).json()
    if revoked:
        registration = revoke(h, f)
    restored = restored_db()
    service = ServingBackendService(restored.uow, f.catalog)
    assert service.get(h.token, f.row["id"]) == registration
    manager = ServingInvocationService(restored.uow, catalog=f.catalog)
    assert (
        manager.complete(h.token, f.row["id"], {"prompt": "private registration input"}, "call")
        == value
    )
    if revoked:
        with pytest.raises(Problem, match="InvalidInvocationCredential"):
            manager.get(token, f.row["id"], value["id"])
    else:
        assert manager.get(token, f.row["id"], value["id"]) == value
    with restored.uow() as u:
        bound = u.conn.execute(
            "SELECT * FROM control.serving_invocation_backend_bindings"
        ).fetchone()
        assert str(bound["backend_id"]) == registration["id"]
    assert len(f.engine.calls) == 1


def test_registered_engine_tls_never_receives_user_or_delegated_credential(h, registered, tls):
    f = registered
    group = group_row(h, f.row)
    config = tls.values
    backend = PinnedCompletionBackend(
        config["server"],
        config["ca_file"],
        config["ca_sha256"],
        config["token_file"],
        str(group["id"]),
        str(group["lws_uid"]),
        f.engine.witness,
    )
    tls.snapshot = lambda _: answer()
    f.catalog.engine = backend
    try:
        assert register(h, f).status_code == 200
        credential = issue(h, f).json()["token"]
        response = complete(h, f, credential)
        assert response.status_code == 200 and response.json()["state"] == "Succeeded"
        assert tls.calls == [("POST", "/v1/completions", "Bearer fixture-dedicated-reader-secret")]
        assert credential not in str(tls.calls) and h.token not in str(tls.calls)
        assert complete(h, f, credential).json() == response.json()
        assert len(tls.calls) == 1
    finally:
        backend.close()
