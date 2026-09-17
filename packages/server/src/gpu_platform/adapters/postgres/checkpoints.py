from gpu_platform_sdk.checkpoint_v1 import digest, validate_manifest
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class Checkpoints:
    def __init__(self, conn):
        self.c = conn

    def request(self, workload, attempt):
        self.c.execute(
            "INSERT INTO control.checkpoints(id,workload_id) VALUES (%s,%s)", (attempt, workload)
        )

    def get(self, workload, checkpoint_id, lock=False):
        row = self.c.execute(
            "SELECT c.*,r.workload_id AS resumed_workload_id FROM control.checkpoints c LEFT JOIN control.checkpoint_resumes r ON r.checkpoint_id=c.id WHERE c.id=%s AND c.workload_id=%s"
            + (" FOR UPDATE OF c" if lock else ""),
            (checkpoint_id, workload["id"]),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "해당 작업의 checkpoint가 아닙니다.")
        if row["state"] != "Complete":
            row["state"] = (
                "Failed"
                if workload["phase"] == "Finished" and workload["outcome"] != "Succeeded"
                else "Unverified"
                if workload["phase"] == "Finished"
                else "Staging"
                if workload["phase"] == "Running"
                else "Requested"
            )
        return row

    def list(self, workload):
        rows = self.c.execute(
            "SELECT id FROM control.checkpoints WHERE workload_id=%s ORDER BY created_at",
            (workload["id"],),
        ).fetchall()
        return {"items": [self.get(workload, r["id"]) for r in rows]}

    def commit(self, agent, attempt, body):
        manifest = validate_manifest(body["manifest"])
        row = self.c.execute(
            "SELECT a.*,w.spec,g.body AS pins FROM control.attempts a JOIN control.workloads w ON w.id=a.workload_id LEFT JOIN control.attempt_group_pins g ON g.attempt_id=a.id WHERE a.id=%s AND a.agent_id=%s FOR SHARE OF a,w",
            (attempt, agent["id"]),
        ).fetchone()
        if (
            not row
            or str(attempt) != manifest["source_attempt"]
            or agent["checkpoint_profile"] != "rank-pvc-v1"
            or row["spec"].get("checkpoint", {}).get("mode") != "save"
            or row["phase"] != "Finished"
            or row["outcome"] != "Succeeded"
            or row["release_state"] != "ReleaseVerified"
            or not row["pins"]
        ):
            raise Problem(
                "CheckpointUnverified",
                409,
                "두 rank 종료와 checkpoint 실행 신원 확인이 필요합니다.",
            )
        pins = row["pins"]
        scope = pins["scope"]
        expected_binding = digest(
            {
                "cluster_uid": agent["cluster_uid"],
                "namespace_uid": scope["namespace_uid"],
                "ranks": scope["ranks"],
                "checkpoint_storage": scope.get("checkpoint_storage"),
            }
        )
        if (
            scope.get("checkpoint_execution") != {"mode": "save"}
            or manifest["binding_digest"] != expected_binding
            or len(body["receipts"]) != 2
        ):
            raise Problem("CheckpointScopeMismatch", 409, "저장소 또는 실행 명세가 다릅니다.")
        hashed = digest(manifest)
        for rank, receipt in enumerate(body["receipts"]):
            if receipt != {
                "rank": rank,
                "pod_uid": manifest["shards"][rank]["pod_uid"],
                "manifest_digest": hashed,
            } or pins["ranks"][rank]["pod_uids"] != [receipt["pod_uid"]]:
                raise Problem(
                    "CheckpointScopeMismatch", 409, "전체 rank의 저장·검증 증거가 필요합니다."
                )
        checkpoint = self.c.execute(
            "SELECT * FROM control.checkpoints WHERE id=%s FOR UPDATE", (attempt,)
        ).fetchone()
        if not checkpoint:
            raise Problem("CheckpointUnverified", 409, "checkpoint 요청이 없습니다.")
        if checkpoint["state"] == "Complete":
            if checkpoint["body_hash"] != digest(body):
                raise Problem("CheckpointConflict", 409, "완료 checkpoint는 변경할 수 없습니다.")
        else:
            self.c.execute(
                "UPDATE control.checkpoints SET state='Complete',body=%s,body_hash=%s,completed_at=clock_timestamp() WHERE id=%s",
                (Jsonb(body), digest(body), attempt),
            )
        return self.get(
            {"id": row["workload_id"], "phase": row["phase"], "outcome": row["outcome"]}, attempt
        )

    def link(self, checkpoint, parent, workload, attempt, remaining):
        self.c.execute(
            "INSERT INTO control.checkpoint_resumes(checkpoint_id,workload_id,attempt_id,parent_workload_id,baseline_step,remaining_ms) VALUES (%s,%s,%s,%s,2,%s)",
            (checkpoint["id"], workload, attempt, parent["id"], remaining),
        )

    def lineage(self, actor, workload):
        from gpu_platform.adapters.postgres.lineage import lineage

        return lineage(self.c, actor, workload)
