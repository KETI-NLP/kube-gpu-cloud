"""Immutable user rank commit metadata; opaque bytes remain on the approved storage."""

from gpu_platform_sdk.user_checkpoint import PROGRESS_KEYS, digest, validate_manifest, validate_pair
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


def require(value, code="UserCheckpointUnverified"):
    if not value:
        raise Problem(
            code, 409, "사용자 checkpoint 신원·보고·종료·저장소 증거를 확인할 수 없습니다."
        )


class UserCheckpoints:
    def __init__(self, conn):
        self.c = conn

    def group(self, attempt):
        return self.c.execute(
            "SELECT * FROM control.user_checkpoint_groups WHERE attempt_id=%s", (attempt,)
        ).fetchone()

    def restore(self, submission):
        return self.c.execute(
            "SELECT * FROM control.user_checkpoint_restores WHERE submission_id=%s", (submission,)
        ).fetchone()

    def link(self, child, parent, group, remaining):
        require(
            not self.c.execute(
                "SELECT submission_id FROM control.user_checkpoint_restores WHERE source_attempt_id=%s",
                (group["attempt_id"],),
            ).fetchone(),
            "UserCheckpointAlreadyRestored",
        )
        self.c.execute(
            "INSERT INTO control.user_checkpoint_restores(submission_id,source_attempt_id,parent_submission_id,agent_id,context,remaining_ms) VALUES (%s,%s,%s,%s,%s,%s)",
            (
                child["id"],
                group["attempt_id"],
                parent["id"],
                parent["execution"]["agent_id"],
                Jsonb(group["body"]),
                remaining,
            ),
        )

    def view(self, submission):
        execution, lineage = submission.get("execution"), self.restore(submission["id"])
        ranks, group = [], None
        if execution:
            ranks = self.c.execute(
                "SELECT body,body_hash FROM control.user_checkpoint_ranks WHERE attempt_id=%s ORDER BY rank",
                (execution["attempt_id"],),
            ).fetchall()
            group = self.group(execution["attempt_id"])
        return {
            "submission_id": str(submission["id"]),
            "state": "NotEnabled"
            if submission["spec"]["checkpoint"]["mode"] == "none"
            else "Restorable"
            if group
            else "Preparing"
            if ranks
            else "Unverified"
            if execution and execution["phase"] == "Finished"
            else "Requested",
            "manifests": [r["body"] for r in ranks],
            "manifest_sha256": group["body_hash"] if group else None,
            "restored_from": {
                "parent_submission_id": str(lineage["parent_submission_id"]),
                "source_attempt_id": str(lineage["source_attempt_id"]),
                "remaining_ms": lineage["remaining_ms"],
            }
            if lineage
            else None,
            "verification": "authenticated-sdk-receipts",
            "artifact_bytes_read_by_server": False,
        }

    def commit(self, agent, attempt, body):
        manifest = validate_manifest(body)
        row = self.c.execute(
            "SELECT a.*,r.spec,r.id AS submission_id,p.body AS pins FROM control.attempts a "
            "JOIN control.user_workload_executions e ON e.attempt_id=a.id "
            "JOIN control.user_workload_revisions r ON r.id=e.submission_id "
            "JOIN control.user_training_pins p ON p.attempt_id=a.id "
            "WHERE a.id=%s AND a.agent_id=%s FOR UPDATE OF a",
            (attempt, agent["id"]),
        ).fetchone()
        require(
            row
            and agent["runtime"] == "kubernetes-user-training-experimental"
            and agent["routing"].get("checkpoint_profile") == "user-checkpoint-v1"
            and row["spec"]["checkpoint"]["mode"] == "sdk-v1"
            and str(attempt) == manifest["attempt_id"]
            and row["phase"] == "Finished"
            and row["outcome"] == "Succeeded"
            and row["release_state"] == "ReleaseVerified"
        )
        pins, rank = row["pins"], manifest["rank"]
        require(
            manifest["storage_id"] == row["spec"]["checkpoint"]["storage_id"]
            and pins["ranks"][rank]["pod_uids"] == [manifest["pod_uid"]]
            and pins.get("checkpoint_storage")
        )
        report = self.c.execute(
            "SELECT p.*,r.body FROM control.report_producers p JOIN control.progress_reports r ON r.producer_id=p.id WHERE p.id=%s AND r.seq=%s",
            (manifest["producer_id"], manifest["report_seq"]),
        ).fetchone()
        require(
            report
            and report["source"] == "kubernetes-user-training-log-v1"
            and str(report["attempt_id"]) == str(attempt)
            and str(report["agent_id"]) == str(agent["id"])
            and report["rank"] == rank
            and {k: report["body"][k] for k in PROGRESS_KEYS} == manifest["progress"]
        )
        old = self.c.execute(
            "SELECT body_hash FROM control.user_checkpoint_ranks WHERE attempt_id=%s AND rank=%s",
            (attempt, rank),
        ).fetchone()
        if old:
            require(old["body_hash"] == digest(body), "UserCheckpointConflict")
        else:
            self.c.execute(
                "INSERT INTO control.user_checkpoint_ranks(attempt_id,rank,body,body_hash) VALUES (%s,%s,%s,%s)",
                (attempt, rank, Jsonb(body), digest(body)),
            )
        manifests = [
            r["body"]
            for r in self.c.execute(
                "SELECT body FROM control.user_checkpoint_ranks WHERE attempt_id=%s ORDER BY rank",
                (attempt,),
            ).fetchall()
        ]
        if len(manifests) == 2 and not self.group(attempt):
            try:
                validate_pair(manifests)
            except (ValueError, KeyError, TypeError):
                raise Problem(
                    "UserCheckpointConflict", 409, "양 rank의 checkpoint 진척/형식이 다릅니다."
                ) from None
            group = {
                "manifests": manifests,
                "storage": pins["checkpoint_storage"],
                "configuration_sha256": pins["configuration_sha256"],
                "revision_sha256": pins["revision_sha256"],
            }
            self.c.execute(
                "INSERT INTO control.user_checkpoint_groups(attempt_id,body,body_hash) VALUES (%s,%s,%s)",
                (attempt, Jsonb(group), digest(group)),
            )
        return {
            "attempt_id": str(attempt),
            "rank": rank,
            "manifest_sha256": digest(body),
            "state": "Restorable" if self.group(attempt) else "Preparing",
        }
