"""Fresh /tmp PG and synthetic NRI/LWS; no live GPU or release authority."""

from uuid import UUID

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.identity import Identity
from gpu_platform.adapters.postgres.observation_review import ObservationReview
from gpu_platform.application.serving_observations import ServingObservationService
from test_user_serving_observations import (
    accounting_state,
    create_link,
)
from test_user_serving_observations import (
    metered_user as metered_user,
)
from test_user_serving_observations import (
    observed as observed,
)


def read(h, f, linked, mode, *, credential=None):
    service = ServingObservationService(h.db.uow)
    deployment_id = f["group"]["deployment_id"]
    credential = credential or h.token
    if mode == "assessment":
        return service.assess(credential, deployment_id)
    return service.read(
        credential,
        deployment_id,
        link_id=UUID(linked["id"]) if mode == "evidence" else None,
        after=UUID(int=0),
    )


def state(value, mode):
    if mode == "assessment":
        return value["provenance"][0]["current_state"]
    return (value["link"] if mode == "evidence" else value["items"][0])["current_state"]


def path(f, linked, mode):
    base = f"/api/v1/serving-deployments/{f['group']['deployment_id']}"
    if mode == "assessment":
        return base + "/observation-assessment"
    return base + "/observation-links" + ("/" + linked["id"] if mode == "evidence" else "")


@pytest.mark.parametrize("mode", ["page", "evidence", "assessment"])
@pytest.mark.parametrize("revoked", ["source", "link"])
def test_coherent_snapshot_during_atomic_revocation_and_session_change(
    h, observed, monkeypatch, mode, revoked
):
    f = observed
    response = create_link(h, f)
    assert response.status_code == 200, response.text
    linked = response.json()
    before = accounting_state(h)
    original = ObservationReview.current
    changes = []

    def interleaved(repo, source, sid):
        # view() has already read source/group/approver/revocation. Commit a
        # DIFFERENT transaction before it reads the session. A torn response
        # would claim Conflict using old source/link approval plus new session.
        if not changes:
            with psycopg.connect(h.dsn) as writer:
                writer.execute("SET LOCAL lock_timeout='1s'")
                if revoked == "source":
                    writer.execute(
                        "UPDATE control.observation_sources SET revoked=true,revision=revision+1 "
                        "WHERE id=%s",
                        (source["id"],),
                    )
                else:
                    writer.execute(
                        "INSERT INTO control.serving_observation_link_revocations "
                        "SELECT %s,id,'TEST concurrent revocation' FROM control.principals "
                        "WHERE subject='local-operator'",
                        (linked["id"],),
                    )
                writer.execute(
                    "UPDATE control.observation_sessions SET conflict=true WHERE id=%s", (sid,)
                )
            changes.append(True)
        return original(repo, source, sid)

    monkeypatch.setattr(ObservationReview, "current", interleaved)
    first = read(h, f, linked, mode)
    assert changes == [True]
    assert state(first, mode) == "RecentReceipt"
    if mode != "assessment":
        view = first["link"] if mode == "evidence" else first["items"][0]
        assert view["session_decision"]["state"] == "RecentReceipt"
        assert view["session_decision"]["current_source_revision"] == 1
        assert not view["accounting_eligible"] and not view["release_verified"]
    else:
        assert first["usage_projection"] is first["release_projection"] is None

    # Recreate service/UoW: a snapshot is per request, never a cached grant.
    again = read(h, f, linked, mode)
    if mode == "assessment" and revoked == "link":
        assert not again["provenance"]
        assert "RankLinkMissing:0" in again["reason_codes"]
    else:
        assert state(again, mode) == (
            "SourceRevokedOrSuperseded" if revoked == "source" else "LinkRevoked"
        )
    assert accounting_state(h) == before
    assert query(h, "SELECT count(*) AS n FROM control.serving_observation_links")[0]["n"] == 1


@pytest.mark.parametrize("mode", ["page", "evidence", "assessment"])
def test_current_auth_race_retries_snapshot_and_denies_revoked_reader(
    h, observed, monkeypatch, mode
):
    response = create_link(h, observed)
    assert response.status_code == 200, response.text
    linked = response.json()
    before = accounting_state(h)
    original = Identity.authenticate
    races = []
    retries = []
    calls = []

    def authenticate(repo, token_hash, exclusive=False):
        calls.append(True)
        if not races:
            # Establish a snapshot before the external revocation. The original
            # FOR SHARE auth lock must force a serialization retry, not return
            # the old principal's approval from the repeatable-read snapshot.
            repo.c.execute("SELECT 1")
            changed = query(
                h,
                "UPDATE control.principals SET disabled=true,revision=revision+1 "
                "WHERE subject='alice' RETURNING id",
            )
            assert len(changed) == 1
            races.append(True)
        try:
            return original(repo, token_hash, exclusive=exclusive)
        except psycopg.errors.SerializationFailure:
            retries.append(True)
            raise

    monkeypatch.setattr(Identity, "authenticate", authenticate)
    result = h.client.get(path(observed, linked, mode), headers=h.headers)
    assert result.status_code == 401, result.text
    assert result.json()["error"]["code"] == "Unauthenticated"
    assert races == [True]
    assert retries == [True] and len(calls) == 2
    assert accounting_state(h) == before


@pytest.mark.parametrize("mode", ["page", "evidence", "assessment"])
def test_failed_snapshot_rolls_back_and_next_request_rechecks_authority(
    h, observed, monkeypatch, mode
):
    response = create_link(h, observed)
    assert response.status_code == 200, response.text
    linked = response.json()
    before = accounting_state(h)
    original = ObservationReview.current
    attempts = []

    def fail(repo, source, sid):
        isolation = repo.c.execute("SHOW transaction_isolation").fetchone()["transaction_isolation"]
        assert isolation == "repeatable read"
        if not attempts:
            attempts.append(True)
            raise RuntimeError("TEST abandoned observation read")
        return original(repo, source, sid)

    monkeypatch.setattr(ObservationReview, "current", fail)
    with pytest.raises(RuntimeError, match="TEST abandoned observation read"):
        read(h, observed, linked, mode)
    assert accounting_state(h) == before
    # Read paths must not append audit/idempotency rows even before failure.
    history = query(h, "SELECT count(*) AS n FROM control.audit")[0]["n"]
    query(
        h,
        "UPDATE control.observation_sources SET revoked=true,revision=revision+1 "
        "WHERE id=%s RETURNING id",
        (observed["values"]["source_id"],),
    )
    resumed = read(h, observed, linked, mode)
    assert state(resumed, mode) == "SourceRevokedOrSuperseded"
    assert query(h, "SELECT count(*) AS n FROM control.audit")[0]["n"] == history
    assert accounting_state(h) == before
