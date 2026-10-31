from datetime import timedelta
from uuid import uuid4

from gpu_platform_evidence import digest
from psycopg.types.json import Jsonb

from gpu_platform.application.credits import public
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import ZERO, context, require


class ServingMetering:
    def __init__(self, conn):
        self.c = conn

    def operating_histories_current(self, group):
        """Recheck original history using this repository's caller-owned transaction."""
        from gpu_platform.adapters.postgres.runtime_operating_review import current

        return current(self.c, group)

    def retain_operating_history(self, unit, actor, group, query):
        """Keep retention, audit and current-head locks in the SAME original UoW."""
        from gpu_platform.adapters.postgres.runtime_operating_review import retain

        require(
            unit.conn is self.c and unit.serving_metering is self,
            "OperatingHistoryTransactionMismatch",
        )
        return retain(unit, actor, group, query)

    def current_receipt(self, group, settlement_id, reference, *, operating=False):
        """Reuse reconciliation on the SAME caller-owned UoW connection."""
        from gpu_platform.adapters.postgres.runtime_settlement_receipt import current_receipt

        return (
            current_receipt(self.c, group, settlement_id, reference, operating=operating)
            if operating
            else current_receipt(self.c, group, settlement_id, reference)
        )

    def sources(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.serving_meter_sources WHERE group_id=%s ORDER BY kind",
            (group_id,),
        ).fetchall()

    def register(self, actor, group, values):
        require(
            not self.sources(group["id"])
            or all(s["kind"] != values["kind"] for s in self.sources(group["id"])),
            "ServingSourceAlreadyBound",
        )
        self.c.execute(
            "INSERT INTO control.serving_meter_sources(id,group_id,tenant_id,owner_id,kind,public_key,contract) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (
                values["id"],
                group["id"],
                actor.tenant_id,
                values["owner_id"],
                values["kind"],
                values["public_key"],
                values["contract"],
            ),
        )
        return self.source(group["id"], values["id"])

    def source(self, group_id, source_id, lock=False):
        row = self.c.execute(
            "SELECT * FROM control.serving_meter_sources WHERE group_id=%s AND id=%s"
            + (" FOR UPDATE" if lock else ""),
            (group_id, source_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "추론 증거 관측자가 없습니다.")
        return row

    @staticmethod
    def _verified_candidate(row):
        if row is None:
            return None
        snapshot = row["snapshot"]
        projection = snapshot.get("usage_projection") if type(snapshot) is dict else None
        require(
            type(projection) is dict
            and digest(projection.get("body")) == row["body_hash"]
            and digest(snapshot.get("provenance")) == row["provenance_digest"]
            and digest(
                {
                    "previous_candidate_digest": row["previous_candidate_digest"],
                    "snapshot": snapshot,
                }
            )
            == row["candidate_digest"],
            "ServingUsageCandidateHistoryChanged",
        )
        return row

    def candidate_head(self, group_id):
        row = self.c.execute(
            "SELECT * FROM control.serving_usage_candidate_provenance "
            "WHERE group_id=%s ORDER BY sequence DESC LIMIT 1",
            (group_id,),
        ).fetchone()
        row = self._verified_candidate(row)
        return row["candidate_digest"] if row else ZERO

    def candidate(self, group_id, sequence):
        row = self.c.execute(
            "SELECT * FROM control.serving_usage_candidate_provenance "
            "WHERE group_id=%s AND sequence=%s",
            (group_id, sequence),
        ).fetchone()
        return self._verified_candidate(row)

    def pin_candidate(self, group, source, assessment, expected_head):
        require(
            assessment.get("state") == "EligibleForMeteringValidation"
            and assessment.get("accounting_eligible") is False
            and assessment.get("release_verified") is False,
            "ServingUsageCandidateIneligible",
        )
        projection = assessment["usage_projection"]
        body = projection["body"]
        require(
            self.candidate_head(group["id"]) == expected_head, "ServingUsageCandidateCASChanged"
        )
        candidate_digest = digest(
            {"previous_candidate_digest": expected_head, "snapshot": assessment}
        )
        self.c.execute(
            """INSERT INTO control.serving_usage_candidate_provenance
            (group_id,sequence,source_id,source_revision,body_hash,provenance_digest,
             previous_candidate_digest,candidate_digest,snapshot)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(group_id,sequence) DO NOTHING""",
            (
                group["id"],
                body["sequence"],
                source["id"],
                source["revision"],
                projection["body_hash"],
                projection["provenance_digest"],
                expected_head,
                candidate_digest,
                Jsonb(assessment),
            ),
        )
        row = self.candidate(group["id"], body["sequence"])
        require(
            row is not None
            and row["candidate_digest"] == candidate_digest
            and row["body_hash"] == projection["body_hash"],
            "ServingUsageCandidateConflict",
        )
        return row

    @staticmethod
    def _verified_release_candidate(row):
        if row is None:
            return None
        snapshot = row["snapshot"]
        projection = snapshot.get("release_projection") if type(snapshot) is dict else None
        require(
            type(projection) is dict
            and digest(projection.get("body")) == row["body_hash"]
            and digest(snapshot.get("provenance")) == row["provenance_digest"]
            and digest(snapshot) == row["candidate_digest"],
            "ServingReleaseCandidateHistoryChanged",
        )
        return row

    def release_candidate(self, settlement_id):
        row = self.c.execute(
            "SELECT * FROM control.serving_release_candidate_provenance WHERE settlement_id=%s",
            (settlement_id,),
        ).fetchone()
        return self._verified_release_candidate(row)

    def pin_release_candidate(self, group, settlement, source, assessment):
        require(
            assessment.get("state") == "EligibleForSettlementReview"
            and assessment.get("accounting_eligible") is False
            and assessment.get("release_verified") is False
            and assessment.get("settlement_authorized") is False,
            "ServingReleaseCandidateIneligible",
        )
        projection = assessment["release_projection"]
        candidate_digest = digest(assessment)
        self.c.execute(
            """INSERT INTO control.serving_release_candidate_provenance
            (settlement_id,group_id,source_id,source_revision,body_hash,
             provenance_digest,candidate_digest,snapshot)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(settlement_id) DO NOTHING""",
            (
                settlement["id"],
                group["id"],
                source["id"],
                source["revision"],
                projection["body_hash"],
                assessment["provenance_digest"],
                candidate_digest,
                Jsonb(assessment),
            ),
        )
        row = self.release_candidate(settlement["id"])
        require(
            row is not None
            and row["candidate_digest"] == candidate_digest
            and row["body_hash"] == projection["body_hash"],
            "ServingReleaseCandidateConflict",
        )
        return row

    def revoke(self, row):
        self.c.execute(
            "UPDATE control.serving_meter_sources SET disabled=true,revision=revision+1 WHERE id=%s",
            (row["id"],),
        )
        return self.source(row["group_id"], row["id"])

    def latest(self, group_id):
        return self.c.execute(
            "SELECT * FROM control.serving_usage_reports WHERE group_id=%s ORDER BY sequence DESC LIMIT 1",
            (group_id,),
        ).fetchone()

    def report(self, group_id, sequence):
        return self.c.execute(
            "SELECT * FROM control.serving_usage_reports WHERE group_id=%s AND sequence=%s",
            (group_id, sequence),
        ).fetchone()

    def append(self, group, source, body, signature):
        self.c.execute(
            "INSERT INTO control.serving_usage_reports(group_id,sequence,source_id,body,body_hash,signature) VALUES (%s,%s,%s,%s,%s,%s)",
            (group["id"], body["sequence"], source["id"], Jsonb(body), digest(body), signature),
        )
        return self.report(group["id"], body["sequence"])

    def graph(self, group_id):
        rows = self.c.execute(
            "SELECT body->'pod_uids' AS ids FROM control.serving_group_events WHERE group_id=%s AND kind='UidGraphObserved'",
            (group_id,),
        ).fetchall()
        ids = {p for row in rows for p in row["ids"]}
        require(len(ids) == 2, "ServingAllocationGraphIncomplete")
        return sorted(ids)

    def grant_start(self, attempt_id):
        return self.c.execute(
            """SELECT greatest(g.created_at,(
            SELECT min(e.created_at) FROM control.serving_group_events e
            JOIN control.serving_groups s ON s.id=e.group_id
            WHERE s.attempt_id=g.attempt_id AND e.kind='CommandIssued' AND e.body->>'action'='Create')) AS created_at
            FROM control.grants g WHERE g.attempt_id=%s""",
            (attempt_id,),
        ).fetchone()["created_at"]

    def snapshot(self, group, w):
        require(
            group["state"] == "ApiAbsent"
            and w["desired"] == "Cancel"
            and w["release_state"] == "ReleaseUnknown",
            "ServingSettlementNotReady",
        )
        commands = self.c.execute(
            "SELECT action,state,lease_epoch FROM control.serving_commands WHERE group_id=%s ORDER BY action",
            (group["id"],),
        ).fetchall()
        require(
            len(commands) == 2 and all(c["state"] == "Done" for c in commands),
            "ServingCommandsUnresolved",
        )
        latest = self.latest(group["id"])
        require(
            latest is not None
            and len(latest["body"]["ranks"]) == 2
            and all(r["ended_at"] is not None for r in latest["body"]["ranks"]),
            "ServingEvidenceIncomplete",
        )
        require(
            {r["pod_uid"] for r in latest["body"]["ranks"]} == set(self.graph(group["id"])),
            "ServingEvidencePodMismatch",
        )
        sources = self.sources(group["id"])
        require(len(sources) == 2, "ServingSourcesRequired")
        return public(
            {
                "context_hash": context(group),
                "generation": w["generation"],
                "commands": commands,
                "report_hash": latest["body_hash"],
                "report_observed_at": latest["body"]["observed_at"],
                "sequence": latest["sequence"],
                "allocations": latest["body"]["ranks"],
                "sources": [
                    {
                        "id": s["id"],
                        "revision": s["revision"],
                        "kind": s["kind"],
                        "disabled": s["disabled"],
                    }
                    for s in sources
                ],
            }
        )

    def challenge(self, actor, group, w, snapshot, reason, now):
        sources = {s["kind"]: s for s in self.sources(group["id"])}
        request_id = uuid4()
        expires = now + timedelta(minutes=10)
        body = public(
            {
                "schema_version": 1,
                "kind": "serving-settlement-challenge",
                "id": request_id,
                "group_id": group["id"],
                "attempt_id": group["attempt_id"],
                "workload_id": group["workload_id"],
                "tenant_id": actor.tenant_id,
                "project_id": group["project_id"],
                "lws_uid": group["lws_uid"],
                **{k: group["binding"][k] for k in ("cluster_uid", "namespace_uid")},
                **snapshot,
                "created_at": now,
                "expires_at": expires,
            }
        )
        self.c.execute(
            "INSERT INTO control.serving_settlements(id,group_id,tenant_id,requester_id,usage_source_id,release_source_id,body,body_hash,source_hash,reason,created_at,expires_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                request_id,
                group["id"],
                actor.tenant_id,
                actor.id,
                sources["usage"]["id"],
                sources["release"]["id"],
                Jsonb(body),
                digest(body),
                digest(snapshot),
                reason,
                now,
                expires,
            ),
        )
        return self.get(group["id"], request_id)

    SELECT = """SELECT s.*,CASE WHEN d.id IS NOT NULL THEN d.decision WHEN e.id IS NOT NULL THEN 'EvidenceReady' ELSE 'Pending' END AS state,
    CASE WHEN d.id IS NOT NULL THEN 3 WHEN e.id IS NOT NULL THEN 2 ELSE 1 END AS revision,
    d.actor_id AS decider_id FROM control.serving_settlements s
    LEFT JOIN control.serving_release_evidence e ON e.id=s.id
    LEFT JOIN control.serving_settlement_decisions d ON d.id=s.id """

    def get(self, group_id, request_id):
        row = self.c.execute(
            self.SELECT + " WHERE s.group_id=%s AND s.id=%s", (group_id, request_id)
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "추론 정산 요청이 없습니다.")
        return row

    def page(self, group_id, after, limit):
        return self.c.execute(
            self.SELECT
            + " WHERE s.group_id=%s AND (%s::uuid IS NULL OR s.id>%s::uuid) ORDER BY s.id LIMIT %s",
            (group_id, after, after, limit),
        ).fetchall()

    def attach(self, row, body, signature):
        self.c.execute(
            "INSERT INTO control.serving_release_evidence(id,body,body_hash,signature) VALUES (%s,%s,%s,%s)",
            (row["id"], Jsonb(body), digest(body), signature),
        )

    def evidence(self, row):
        return self.c.execute(
            "SELECT * FROM control.serving_release_evidence WHERE id=%s", (row["id"],)
        ).fetchone()

    def decide(self, actor, row, decision, reason):
        self.c.execute(
            "INSERT INTO control.serving_settlement_decisions(id,tenant_id,actor_id,decision,reason) VALUES (%s,%s,%s,%s,%s)",
            (row["id"], actor.tenant_id, actor.id, decision, reason),
        )
