"""Investigator-only retained evidence and operator context, serialized by source lock."""

import json
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import verify
from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.observations import Observations
from gpu_platform.domain.models import Problem
from gpu_platform.domain.observation_review import DEFAULT_POLICY, decision, retention_plan


class ObservationReview:
    def __init__(self, conn):
        self.c = conn
        self.obs = Observations(conn)

    def now(self):
        return self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]

    def policy(self, source):
        row = self.c.execute(
            "SELECT revision,freshness_seconds,retention_days,hold FROM control.observation_policies WHERE source_id=%s",
            (source["id"],),
        ).fetchone()
        return dict(row) if row else dict(DEFAULT_POLICY)

    def set_policy(self, source, values, expected):
        if self.policy(source)["revision"] != expected:
            raise Problem("RevisionMismatch", 412, "보존 정책 revision이 변경되었습니다.")
        self.c.execute(
            "INSERT INTO control.observation_policies(source_id,revision,freshness_seconds,retention_days,hold) VALUES (%s,%s,%s,%s,%s) ON CONFLICT(source_id) DO UPDATE SET revision=excluded.revision,freshness_seconds=excluded.freshness_seconds,retention_days=excluded.retention_days,hold=excluded.hold,updated_at=clock_timestamp()",
            (
                source["id"],
                expected + 1,
                values["freshness_seconds"],
                values["retention_days"],
                values["hold"],
            ),
        )
        return self.policy(source)

    def current(self, source, sid):
        s = self.obs.session(sid)
        result = decision(s, source, self.policy(source), self.now())
        # Bounded per-session sequence space, without inventing missing events.
        rows = self.c.execute(
            "SELECT sequence FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
            (sid,),
        ).fetchall()
        present = {r["sequence"] for r in rows}
        result["missing_sequences"] = [
            n for n in range(1, s["maximum_sequence"] + 1) if n not in present
        ]
        return result

    def plan(self, source):
        sessions = self.c.execute(
            "SELECT * FROM control.observation_sessions WHERE source_id=%s", (source["id"],)
        ).fetchall()
        last = self.c.execute(
            "SELECT max(created_at) AS ts FROM control.observation_retained WHERE source_id=%s",
            (source["id"],),
        ).fetchone()["ts"]
        return retention_plan(source, sessions, self.policy(source), self.now(), last)

    def raw(self, sid, sequence):
        row = self.c.execute(
            "SELECT raw,envelope,receipt FROM control.observation_batches WHERE session_id=%s AND sequence=%s",
            (sid, sequence),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "보존된 배치가 없습니다.")
        envelope = json.loads(bytes(row["envelope"]))
        source = envelope["body"]["source_id"]
        epoch = envelope["body"]["epoch"]
        registration = self.c.execute(
            "SELECT body FROM control.observation_registrations WHERE source_id=%s AND epoch=%s",
            (source, epoch),
        ).fetchone()["body"]
        return {
            "registration": registration,
            "envelope": envelope,
            "raw": json.loads(bytes(row["raw"])),
            "receipt": row["receipt"],
            "wire_preserved": False,
        }

    def retain(self, source, actor, values):
        envelope = values["envelope"]
        body = envelope.get("body", {})
        try:
            epoch = UUID(body["epoch"])
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            raise Problem("InvalidObservation", 422, "유효한 원래 epoch가 필요합니다.") from error
        # Never allow an investigator to attach evidence to an unrelated source.
        row = self.c.execute(
            "SELECT body FROM control.observation_registrations WHERE source_id=%s AND epoch=%s",
            (source["id"], epoch),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "보존 등록이 없습니다.")
        try:
            b = verify(envelope, row["body"])
        except (ValueError, TypeError, KeyError) as error:
            raise Problem(
                "InvalidObservation", 422, "원래 등록의 유효 서명이 필요합니다."
            ) from error
        if not source["revoked"] and str(source["epoch"]) == body["epoch"]:
            raise Problem("CurrentSource", 409, "현재 source는 전용 ingest 경로를 사용합니다.")
        hashed = digest(envelope)
        old = self.c.execute(
            "SELECT receipt FROM control.observation_retained WHERE source_id=%s AND epoch::text=%s AND envelope_hash=%s",
            (source["id"], body["epoch"], hashed),
        ).fetchone()
        if old:
            return old["receipt"]
        raw = canonical(envelope)
        if not self.c.execute(
            "UPDATE control.observation_sources SET retained_bytes=retained_bytes+%s WHERE id=%s AND retained_bytes+%s<=67108864 RETURNING id",
            (len(raw), source["id"], len(raw)),
        ).fetchone():
            raise Problem("ObservationCapacity", 409, "source 보존 한도입니다.")
        receipt = {
            "id": str(uuid4()),
            "source_id": str(source["id"]),
            "epoch": body["epoch"],
            "session_id": b["session_id"],
            "sequence": b["sequence"],
            "envelope_hash": hashed,
            "registration_digest": digest(row["body"]),
            "decision": "RetainedUntrusted",
            "accounting_eligible": False,
            "execution_enabled": False,
        }
        self.c.execute(
            "INSERT INTO control.observation_retained(id,source_id,epoch,envelope_hash,envelope,actor_id,reason,receipt) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                receipt["id"],
                source["id"],
                body["epoch"],
                hashed,
                raw,
                actor.id,
                values["reason"],
                Jsonb(receipt),
            ),
        )
        return receipt

    def retained(self, source, ident):
        row = self.c.execute(
            "SELECT * FROM control.observation_retained WHERE id=%s AND source_id=%s",
            (ident, source["id"]),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "보존 조사 자료가 없습니다.")
        registration = self.c.execute(
            "SELECT body FROM control.observation_registrations WHERE source_id=%s AND epoch=%s",
            (source["id"], row["epoch"]),
        ).fetchone()["body"]
        return {
            "registration": registration,
            "envelope": json.loads(bytes(row["envelope"])),
            "receipt": row["receipt"],
            "retained_at": row["created_at"],
            "actor_id": str(row["actor_id"]),
        }

    def bind(self, source, actor, values):
        sid = values["session_id"]
        s = self.obs.source_session(source, sid)
        if source["revoked"] or s["conflict"] or values["sequence"] > s["head_sequence"]:
            raise Problem("BindingUnverified", 409, "현재 연속 관측 구간이 필요합니다.")
        raw = self.raw(sid, values["sequence"])
        items = [
            i
            for i in raw["raw"]["projection"]
            if i.get("container", {}).get("id") == values["container_id"]
        ]
        if len(items) != 1:
            raise Problem("BindingUnverified", 409, "정확한 보존 컨테이너가 필요합니다.")
        item = items[0]
        pod, container = item["pod"], item["container"]
        scope = source["body"]["registration"]["scope"]
        attempt = self.c.execute(
            "SELECT * FROM control.attempts WHERE id=%s AND tenant_id=%s AND project_id=%s FOR SHARE",
            (values["attempt_id"], source["tenant_id"], source["project_id"]),
        ).fetchone()
        obj = self.c.execute(
            "SELECT * FROM control.execution_objects WHERE attempt_id=%s AND resource='pods' AND object_uid=%s AND rank=%s AND cluster_uid=%s AND namespace=%s",
            (
                values["attempt_id"],
                pod["uid"],
                values["rank"],
                scope["cluster_uid"],
                pod["namespace"],
            ),
        ).fetchone()
        if not attempt or not obj:
            raise Problem(
                "BindingUnverified", 409, "중앙 실행 Pod UID·rank·project와 일치하지 않습니다."
            )
        body = {
            "relation": "OperatorBoundRuntimeObservation",
            "source_revision": source["revision"],
            "source_epoch": str(source["epoch"]),
            "scope": scope,
            "workload_id": str(attempt["workload_id"]),
            "attempt_id": str(attempt["id"]),
            "attempt_epoch": attempt["epoch"],
            "rank": values["rank"],
            "pod_uid": pod["uid"],
            "namespace": pod["namespace"],
            "container_id": container["id"],
            "container_name": container["name"],
            "sandbox_id": pod["id"],
            "runtime_handler": pod["runtime_handler"],
            "batch_hash": digest(raw["raw"]),
            "assessment": item.get("assessment", "CallbackObserved"),
            "agent_id": str(obj["agent_id"]),
            "execution_source_id": str(obj["source_id"]),
            "allocation_hash": None,
            "allocation_generation": None,
            "runtime_generation": None,
        }
        if self.c.execute(
            "SELECT 1 FROM control.observation_bindings WHERE session_id=%s AND attempt_id=%s AND body->>'container_id'=%s",
            (sid, attempt["id"], container["id"]),
        ).fetchone():
            raise Problem("BindingExists", 409, "이미 보존된 연결입니다.")
        if (
            self.c.execute(
                "SELECT count(*) AS n FROM control.observation_bindings WHERE session_id=%s", (sid,)
            ).fetchone()["n"]
            >= 256
        ):
            raise Problem("ObservationCapacity", 409, "session 연결 보존 한도입니다.")
        ident = uuid4()
        self.c.execute(
            "INSERT INTO control.observation_bindings VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (ident, source["id"], sid, values["sequence"], attempt["id"], actor.id, Jsonb(body)),
        )
        return {
            "id": str(ident),
            "body": body,
            "accounting_eligible": False,
            "execution_enabled": False,
        }

    def binding(self, source, ident):
        row = self.c.execute(
            "SELECT * FROM control.observation_bindings WHERE id=%s AND source_id=%s",
            (ident, source["id"]),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 연결이 없습니다.")
        return row

    def revoke_binding(self, source, actor, values):
        row = self.binding(source, values["binding_id"])
        self.c.execute(
            "INSERT INTO control.observation_binding_revocations(binding_id,actor_id,reason) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
            (row["id"], actor.id, values["reason"]),
        )
        return {"id": str(row["id"]), "revoked": True}

    def binding_view(self, source, row):
        current = self.current(source, row["session_id"])
        body = row["body"]
        approver = self.c.execute(
            "SELECT disabled,policy_admin FROM control.principals WHERE id=%s", (row["actor_id"],)
        ).fetchone()
        attempt = self.c.execute(
            "SELECT phase,epoch FROM control.attempts WHERE id=%s FOR SHARE", (row["attempt_id"],)
        ).fetchone()
        agent = self.c.execute(
            "SELECT disabled,source_id,cluster_uid,namespace FROM control.agents WHERE id=%s FOR SHARE",
            (body["agent_id"],),
        ).fetchone()
        reason = (
            "BindingRevoked"
            if self.c.execute(
                "SELECT 1 FROM control.observation_binding_revocations WHERE binding_id=%s",
                (row["id"],),
            ).fetchone()
            else "ApproverRevoked"
            if not approver or approver["disabled"] or not approver["policy_admin"]
            else "ExecutionSourceChanged"
            if not agent
            or agent["disabled"]
            or str(agent["source_id"]) != body["execution_source_id"]
            or agent["cluster_uid"] != body["scope"]["cluster_uid"]
            or agent["namespace"] != body["namespace"]
            else "AttemptFinishedOrChanged"
            if not attempt
            or attempt["phase"] == "Finished"
            or attempt["epoch"] != body["attempt_epoch"]
            else current["state"]
        )
        return {
            "id": str(row["id"]),
            "session_id": str(row["session_id"]),
            "sequence": row["sequence"],
            "body": body,
            "current_state": reason,
            "session_decision": current,
            "accounting_eligible": False,
            "execution_enabled": False,
        }

    def bindings(self, source, sid, after, limit):
        rows = self.c.execute(
            "SELECT * FROM control.observation_bindings WHERE source_id=%s AND session_id=%s AND id>%s ORDER BY id LIMIT %s",
            (source["id"], sid, after, limit + 1),
        ).fetchall()
        return {
            "items": [self.binding_view(source, r) for r in rows[:limit]],
            "next_after": str(rows[limit - 1]["id"]) if len(rows) > limit else None,
        }

    def events(self, source, ident, after, limit):
        row = self.binding(source, ident)
        binding = self.binding_view(source, row)
        b = row["body"]
        # Pagination advances over original session positions, including non-matching batches.
        rows = self.c.execute(
            "SELECT sequence,raw,batch_hash FROM control.observation_batches WHERE session_id=%s AND sequence>%s ORDER BY sequence LIMIT %s",
            (row["session_id"], after, limit + 1),
        ).fetchall()
        items = []
        for event in rows[:limit]:
            raw = json.loads(bytes(event["raw"]))
            for item in raw["projection"]:
                pod, c = item.get("pod", {}), item.get("container", {})
                if (
                    pod.get("uid"),
                    pod.get("id"),
                    pod.get("namespace"),
                    pod.get("runtime_handler"),
                    c.get("id"),
                    c.get("name"),
                    c.get("pod_sandbox_id"),
                ) == (
                    b["pod_uid"],
                    b["sandbox_id"],
                    b["namespace"],
                    b["runtime_handler"],
                    b["container_id"],
                    b["container_name"],
                    b["sandbox_id"],
                ):
                    items.append(
                        {
                            "sequence": event["sequence"],
                            "batch_hash": event["batch_hash"],
                            "within_contiguous_head": event["sequence"]
                            <= binding["session_decision"]["head_sequence"],
                            "kind": raw["kind"],
                            "origin": raw["origin"],
                            "assessment": item.get("assessment", "CallbackObserved"),
                            "container": c,
                        }
                    )
        return {
            "binding": binding,
            "items": items,
            "next_after_sequence": rows[limit - 1]["sequence"] if len(rows) > limit else None,
        }
