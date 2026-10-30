"""Explicit operating return body; never asserts independent backing release."""

from datetime import timedelta

from gpu_platform_evidence.operational_release import BASIS, RECEIPTS

from gpu_platform.domain.serving_metering import require, sha, shape, timestamp, uuid

KIND = "serving-operating-release"
HASHES = (
    "target_sha256",
    "operating_policy_sha256",
    "pin_sha256",
    "operating_journal_sha256",
    *RECEIPTS,
)


def release(body, challenge, source, now):
    shape(
        body,
        "schema_version kind basis physical_backing_verified challenge_hash "
        "source_id source_revision observed_at controller ranks",
    )
    require(type(body["schema_version"]) is int and body["schema_version"] == 1)
    require(body["kind"] == KIND and body["basis"] == BASIS)
    require(body["physical_backing_verified"] is False, "OperatingNotPhysicalBacking")
    require(body["challenge_hash"] == challenge["body_hash"], "ServingChallengeMismatch")
    require(
        body["source_id"] == str(source["id"])
        and type(body["source_revision"]) is int
        and body["source_revision"] == source["revision"]
    )
    observed = timestamp(body["observed_at"])
    require(
        now < challenge["expires_at"]
        and challenge["created_at"] <= observed <= now + timedelta(seconds=1),
        "ServingEvidenceExpired",
    )
    expected = challenge["body"]
    controller = body["controller"]
    shape(controller, "cluster_uid namespace_uid lws_uid api_absent checked_at snapshot_sha256")
    require(
        all(controller[k] == expected[k] for k in ("cluster_uid", "namespace_uid", "lws_uid")),
        "ServingEvidenceScopeMismatch",
    )
    # API absence is lifecycle context only, not GPU return evidence.
    require(controller["api_absent"] is True)
    earliest = max(challenge["created_at"], timestamp(expected["report_observed_at"]))
    require(earliest <= timestamp(controller["checked_at"]) <= observed)
    sha(controller["snapshot_sha256"])
    ranks = body["ranks"]
    require(type(ranks) is list and len(ranks) == 2)
    seen = set()
    for row in ranks:
        shape(
            row,
            "rank node_uid pod_uid container_id released_at checked_at journal_epoch "
            "journal_sequence journal_sha256 execution_ended future_launch_fenced "
            "device_ownership_released " + " ".join(HASHES),
        )
        rank = row["rank"]
        require(type(rank) is int and rank in {0, 1} and rank not in seen)
        seen.add(rank)
        old = next(r for r in expected["allocations"] if r["rank"] == rank)
        require(
            all(row[k] == old[k] for k in ("node_uid", "pod_uid", "container_id")),
            "ServingEvidenceScopeMismatch",
        )
        require(row["released_at"] == old["ended_at"], "ServingReleaseTimeChanged")
        require(timestamp(row["released_at"]) <= timestamp(row["checked_at"]))
        require(earliest <= timestamp(row["checked_at"]) <= observed)
        require(
            all(
                row[k] is True
                for k in ("execution_ended", "future_launch_fenced", "device_ownership_released")
            ),
            "ServingReleaseUnverified",
        )
        uuid(row["journal_epoch"])
        require(type(row["journal_sequence"]) is int and 0 < row["journal_sequence"] < 2**63)
        for key in ("journal_sha256", *HASHES):
            sha(row[key])
    return observed
