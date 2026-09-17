from uuid import uuid4

from gpu_platform.domain.models import Problem


class Investigations:
    """Mutations require the caller's workload lock. Events are append-only."""

    def __init__(self, conn):
        self.c = conn

    def get(self, workload):
        return self.c.execute(
            "SELECT * FROM control.investigations WHERE tenant_id=%s AND attempt_id=%s",
            (workload["tenant_id"], workload["attempt_id"]),
        ).fetchone()

    def event(
        self,
        case,
        actor,
        kind,
        *,
        reason=None,
        evidence_ref=None,
        evidence_sha256=None,
        result_digest=None,
    ):
        self.c.execute(
            "INSERT INTO control.investigation_events(case_id,tenant_id,revision,actor_id,kind,error_code,reason,evidence_ref,evidence_sha256,result_digest) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                case["id"],
                case["tenant_id"],
                case["revision"],
                actor.id,
                kind,
                case["error_code"],
                reason,
                evidence_ref,
                evidence_sha256,
                result_digest,
            ),
        )

    def open(self, workload, actor, code, result_digest=None):
        old = self.get(workload)
        if old and old["state"] == "Open" and old["error_code"] == code:
            return old, False
        if old:
            kind = "Reopened" if old["state"] == "Recovered" else "ErrorChanged"
            row = self.c.execute(
                "UPDATE control.investigations SET state='Open',error_code=%s,revision=revision+1,updated_at=clock_timestamp() WHERE id=%s RETURNING *",
                (code, old["id"]),
            ).fetchone()
        else:
            kind = "Opened"
            row = self.c.execute(
                "INSERT INTO control.investigations(id,tenant_id,project_id,workload_id,attempt_id,state,error_code) VALUES (%s,%s,%s,%s,%s,'Open',%s) RETURNING *",
                (
                    uuid4(),
                    workload["tenant_id"],
                    workload["project_id"],
                    workload["id"],
                    workload["attempt_id"],
                    code,
                ),
            ).fetchone()
        self.event(row, actor, kind, result_digest=result_digest)
        return row, True

    def recover(self, workload, actor):
        row = self.c.execute(
            "UPDATE control.investigations i SET state='Recovered',revision=revision+1,updated_at=clock_timestamp() WHERE i.attempt_id=%s AND i.state='Open' AND EXISTS (SELECT 1 FROM control.attempts a WHERE a.id=i.attempt_id AND a.release_state='ReleaseVerified') AND NOT EXISTS (SELECT 1 FROM control.reservations r WHERE r.attempt_id=i.attempt_id AND r.state<>'Released') RETURNING i.*",
            (workload["attempt_id"],),
        ).fetchone()
        if row:
            self.event(row, actor, "Recovered")
        return row

    def page(self, actor, project, limit, after):
        return self.c.execute(
            "SELECT * FROM control.investigations WHERE tenant_id=%s AND project_id=%s"
            + (" AND id>%s" if after else "")
            + " ORDER BY id LIMIT %s",
            (actor.tenant_id, project, *([after] if after else []), limit),
        ).fetchall()

    def events(self, case, limit, after):
        return self.c.execute(
            "SELECT revision,actor_id,kind,error_code,reason,evidence_ref,evidence_sha256,result_digest,created_at FROM control.investigation_events WHERE case_id=%s AND revision>%s ORDER BY revision LIMIT %s",
            (case["id"], after, limit),
        ).fetchall()

    def review(self, case, actor, revision, values):
        if case["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "조사 revision이 변경되었습니다.")
        row = self.c.execute(
            "UPDATE control.investigations SET revision=revision+1,updated_at=clock_timestamp() WHERE id=%s RETURNING *",
            (case["id"],),
        ).fetchone()
        self.event(
            row,
            actor,
            values["kind"],
            reason=values["reason"],
            evidence_ref=values.get("evidence_ref"),
            evidence_sha256=values.get("evidence_sha256"),
        )
        return row
