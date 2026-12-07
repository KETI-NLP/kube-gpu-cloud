"""Build and sign DRA driver-return settlement attestations for the official CLI."""

from datetime import UTC, datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence.serving import sign


def build_dra_release_body(
    challenge: dict,
    source_id: str,
    source_revision: int,
    node_receipts: dict,
    closed_snapshot: dict | list,
    *,
    observed_at: datetime | None = None,
) -> dict:
    """Assemble a canonical serving-dra-release body from challenge and verified node receipts.

    node_receipts maps node_uid -> {
        "claim_uid": str,
        "device_uuid": str,
        "opening_sha256": str,
        "terminal_sha256": str,
    }
    """
    cbody = challenge["body"]
    earliest = max(
        datetime.fromisoformat(challenge["created_at"]),
        datetime.fromisoformat(cbody["report_observed_at"]),
    )
    now_ts = max(observed_at or datetime.now(UTC), earliest)
    stamp = now_ts.astimezone(UTC).isoformat()

    ranks = []
    for alloc in sorted(cbody["allocations"], key=lambda r: r["rank"]):
        receipt = node_receipts[alloc["node_uid"]]
        ranks.append(
            {
                "rank": alloc["rank"],
                "node_uid": alloc["node_uid"],
                "pod_uid": alloc["pod_uid"],
                "container_id": alloc["container_id"],
                "claim_uid": receipt["claim_uid"],
                "device_uuid": receipt["device_uuid"],
                "released_at": alloc["ended_at"],
                "checked_at": stamp,
                "journal_epoch": receipt["claim_uid"],
                "journal_sequence": 2,
                "opening_sha256": receipt["opening_sha256"],
                "terminal_sha256": receipt["terminal_sha256"],
                "dra_unprepared_verified": True,
                "claim_deallocated": True,
            }
        )
    if len(ranks) != 2:
        raise ValueError("Two rank allocations are required for DRA settlement attestation")

    return {
        "schema_version": 1,
        "kind": "serving-dra-release",
        "basis": "dra-driver-signed-unprepare-v1",
        "challenge_hash": challenge["body_hash"],
        "source_id": str(source_id),
        "source_revision": int(source_revision),
        "observed_at": stamp,
        "controller": {
            "cluster_uid": cbody["cluster_uid"],
            "namespace_uid": cbody["namespace_uid"],
            "lws_uid": cbody["lws_uid"],
            "api_absent": True,
            "checked_at": stamp,
            "snapshot_sha256": digest(closed_snapshot),
        },
        "ranks": ranks,
    }


def attest_dra_settlement(
    client,
    deployment_id: str,
    request_id: str,
    source_id: str,
    source_revision: int,
    node_receipts: dict,
    closed_snapshot: dict | list,
    read_key,
    *,
    reason: str,
    key: str,
) -> dict:
    """Fetch the pending settlement challenge, sign serving-dra-release evidence, and submit."""
    challenge = client.serving_settlement(deployment_id, request_id)
    if challenge.get("state") != "Pending":
        raise ValueError(f"Expected Pending settlement challenge, got {challenge.get('state')}")
    body = build_dra_release_body(
        challenge, source_id, source_revision, node_receipts, closed_snapshot
    )
    payload = {
        "body": body,
        "signature": sign(read_key(), "release", body),
        "reason": reason,
    }
    return client.attest_serving_settlement(
        deployment_id, request_id, payload, challenge["revision"], key
    )
