"""Acceptance of the same unexpired MAC across a scoped API Pod replacement.

No token persistence, new approval, accounting change or physical-return claim.
Callers supply official authenticated Clients and an owned reconnect context.
The native restart reuses the accepted supply guard and durable intent format.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from uuid import uuid4

from gpu_platform_client.client import ApiError
from gpu_platform_evidence import canonical, digest

from scripts import run_pilot_access_supply as supply
from scripts.run_release_pilot_credential_operator import _directory, _intent, _lock
from scripts.update_release_pilot_secret import check, command, object_get

CONTRACT = "gpu-platform-pilot-same-MAC-revocation-restart/v1"


def now():
    return datetime.now(UTC)


def verify(owner, operator, lease_id, attempt_id, reconnect, record, *, clock=now):
    """Revoke an existing active owner session; reconnect must actually replace API.

    record must durably store sanitized intent before each mutation. Neither
    401/expiry nor TLS/network/unknown errors count as a revocation denial.
    A missing native LWS may establish the baseline authorization gate only;
    it never establishes a successful live object snapshot.
    """
    lease = owner.access_lease(lease_id)
    check(lease["state"] == "Approved", "RevocationCheckActiveLeaseRequired")
    check(owner.cluster_session(lease_id)["active"], "RevocationCheckActiveSessionRequired")
    issued = owner.issue_cluster_credential(lease_id)
    credential = issued["token"]
    expiry = datetime.fromisoformat(issued["expires_at"].replace("Z", "+00:00"))
    check(
        issued["audience"] == "gpu-platform:cluster-reader:v1"
        and str(issued["lease_id"]) == str(lease_id)
        and 0 < (expiry - clock()).total_seconds() <= 61,
        "RevocationCheckCredentialInvalid",
    )

    def unexpired():
        check(clock() < expiry, "RevocationCheckExpiredNotProven")

    baseline_live = True
    try:
        owner.cluster_snapshot(credential, lease_id, attempt_id, "pods")
    except ApiError as error:
        check(
            (error.status, error.code) == (503, "ProviderUpstreamUnavailable"),
            "RevocationCheckBaselineNotAuthorized",
        )
        baseline_live = False
    unexpired()
    key = str(uuid4())
    record("revoke-intent", dict(lease_id=str(lease_id), revision=lease["revision"], key=key))
    revoked = operator.change_access_lease(
        lease_id,
        "revoke",
        {"reason": "Verify same bounded MAC denial across same-pilot API restart"},
        lease["revision"],
        key,
    )
    check(
        revoked["state"] == "Revoked"
        and revoked["revision"] > lease["revision"]
        and str(revoked["id"]) == str(lease_id),
        "RevocationCheckRevokeNotProven",
    )

    def denied(client):
        unexpired()
        try:
            client.cluster_snapshot(credential, lease_id, attempt_id, "pods")
        except ApiError as error:
            check(
                (error.status, error.code) == (403, "AccessLeaseUnavailable"),
                "RevocationCheckDenialNotProven",
            )
        else:
            raise ValueError("RevocationCheckCredentialAccepted")
        unexpired()

    denied(owner)
    record("revoked-before-restart", dict(lease_id=str(lease_id), expires_at=expiry.isoformat()))
    with reconnect(expiry) as (fresh, replacement):
        check(
            replacement["before"]["pod_uid"] != replacement["after"]["pod_uid"]
            and all(
                replacement["before"][k] == replacement["after"][k]
                for k in ("deployment_uid", "image_id")
            ),
            "RevocationCheckReplacementNotProven",
        )
        denied(fresh)
        current = fresh.access_lease(lease_id)
        check(
            current["state"] == "Revoked" and not current["credentials_available"],
            "RevocationCheckLeaseChanged",
        )
        try:
            fresh.issue_cluster_credential(lease_id)
        except ApiError as error:
            check(
                (error.status, error.code) == (403, "AccessLeaseUnavailable"),
                "RevocationCheckFreshIssueNotProven",
            )
        else:
            raise ValueError("RevocationCheckFreshCredentialIssued")
        unexpired()
        result = dict(
            contract=CONTRACT,
            lease_id=str(lease_id),
            same_unexpired_MAC_denied403_before_and_after_restart=True,
            credential_expires_at=expiry.isoformat(),
            checked_at=clock().isoformat(),
            fresh_issuance_denied403=True,
            native_baseline_snapshot_succeeded=baseline_live,
            replacement=replacement,
            physical_GPU_or_accounting_authority=False,
        )
    record("accepted", result)
    return result


def ready(api, value):
    row = value["deployments"][supply.API]
    spec = row["desired"]
    metadata = spec["template"]["metadata"]
    return supply.runtime._ready_evidence(
        api.base,
        value["target"]["namespace"],
        supply.API,
        row["uid"],
        supply.runtime._image_rows(spec)[0][2],
        value["target"]["runtime_image_id"],
        metadata["labels"]["gpu-platform.example/release"],
        metadata["annotations"]["gpu-platform.dev/release-manifest-sha256"],
        value["target"]["node"],
        runner=api._run,
        expected_spec_sha256=digest(spec),
    )


def restart_api(api, history, value, directory, deadline, *, clock=now, pause=time.sleep):
    """One exact UID/RV DELETE. Timeout/lost response never causes re-DELETE.

    No Deployment spec/Secret/worker/DB mutation. Pod termination and Ready
    receipts are application-restart evidence only, not GPU return or a fence.
    An existing intent requires read-only reconciliation, not a new attempt.
    """
    with _lock(_directory(directory)):
        return _restart_api(api, history, value, directory, deadline, clock=clock, pause=pause)


def _restart_api(api, history, value, directory, deadline, *, clock, pause):
    directory = _directory(directory)
    check(not (directory / "intent-api-pod-restart.json").exists(), "RevocationRestartIntentExists")
    api.guard(history.events)
    before = ready(api, value)
    check(before is not None and clock() < deadline, "RevocationRestartNotReady")
    ns = value["target"]["namespace"]
    pods = object_get(api.base, f"/api/v1/namespaces/{ns}/pods", runner=api._run)["items"]
    found = [p for p in pods if p["metadata"]["uid"] == before["pod_uid"]]
    check(len(found) == 1, "RevocationRestartPodChanged")
    meta = found[0]["metadata"]
    path = f"/api/v1/namespaces/{ns}/pods/{meta['name']}"
    check(
        command(
            [*api.base, "auth", "can-i", "delete", "pod/" + meta["name"], "-n", ns], runner=api._run
        )
        == b"yes\n",
        "RevocationRestartAccessDenied",
    )
    options = dict(
        apiVersion="v1",
        kind="DeleteOptions",
        preconditions=dict(uid=meta["uid"], resourceVersion=meta["resourceVersion"]),
    )
    _intent(
        directory, value, "api-pod-restart", dict(path=path, options=options), contract=CONTRACT
    )
    api.guard(history.events)
    current = object_get(api.base, path, runner=api._run)["metadata"]
    check(
        all(current.get(k) == meta[k] for k in ("uid", "resourceVersion"))
        and not current.get("deletionTimestamp")
        and clock() < deadline,
        "RevocationRestartPodChanged",
    )
    command(
        [*api.base, "delete", "--raw", path, "-f", "-"], body=canonical(options), runner=api._run
    )
    while clock() < deadline:
        api.current()
        after = ready(api, value)
        if after is not None and after["pod_uid"] != before["pod_uid"]:
            api.guard(history.events)
            return dict(before=before, after=after)
        pause(0.25)
    raise ValueError("RevocationRestartObservationExpiredNotTerminal")
