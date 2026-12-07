"""Incident intake in the existing immutable group journal; no accounting writes."""

from gpu_platform_contracts import incident_pre_native as pre_native
from gpu_platform_contracts.incident_custody import EVENTS as CUSTODY_EVENTS
from gpu_platform_contracts.serving_incidents import (
    DRIVER_READ_EVENT,
    EVENT,
    READMITTED_EVENT,
    REPLAN_EVENT,
    RESOLVED_EVENT,
)
from gpu_platform_evidence import digest
from gpu_platform_evidence import incident_device_epoch as device_epoch
from gpu_platform_evidence import incident_driver as driver
from gpu_platform_evidence import incident_maintenance as maintenance
from gpu_platform_evidence import incident_reboot as reboot
from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.serving_incident_invocations import exposure
from gpu_platform.domain.incident_source_handover import derive as source_handover
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_incident_scope import registered_scope

# Correlated to original incident e. Only a matching independently audited decision counts.
AUDITED_READMISSION_SQL = """FROM control.serving_group_events r
JOIN control.audit a ON a.target_id=r.group_id
  AND a.action='user-serving.incident-readmit:' || (e.body->'target'->>'deployment_id')
  AND a.project_id::text=e.body->'target'->>'project_id'
  AND a.tenant_id::text=e.body->'target'->>'tenant_id'
  AND a.actor_id::text=r.body->>'reviewer_id'
  AND a.detail->>'readmission_id'=r.body->>'id'
  AND a.detail->>'review_sha256'=r.body->>'review_sha256'
  AND a.detail->'receipt'=r.body
WHERE r.group_id=e.group_id AND r.kind='LostEvidenceIncidentFutureAllocationsReadmitted'
  AND r.body->>'incident_id'=e.body->>'id'
  AND r.body->>'attempt_id'=e.body->'target'->>'attempt_id'
  AND r.body->>'profile'='incident-future-allocations/v1'"""


class ServingIncidents:
    def __init__(self, conn):
        self.c = conn

    def invocation_exposure(self, group):
        return exposure(self.c, group)

    def task_exit_witness(self, target, reference, content_hash):
        return self.c.execute(
            """SELECT e.actor_id FROM control.investigation_events e
               JOIN control.investigations i ON i.id=e.case_id AND i.tenant_id=e.tenant_id
               WHERE i.tenant_id=%s AND i.project_id=%s AND i.workload_id=%s AND i.attempt_id=%s
               AND i.state='Open' AND e.kind='RecordEvidence' AND e.evidence_ref=%s
               AND e.evidence_sha256=%s ORDER BY e.revision LIMIT 1""",
            (
                target["tenant_id"],
                target["project_id"],
                target["workload_id"],
                target["attempt_id"],
                reference,
                content_hash,
            ),
        ).fetchone()

    def original_invocation(self, target, invocation_id):
        return self.c.execute(
            """SELECT * FROM control.serving_invocations WHERE id=%s AND tenant_id=%s
               AND deployment_id=%s AND group_id=%s""",
            (invocation_id, target["tenant_id"], target["deployment_id"], target["group_id"]),
        ).fetchone()

    def task_return_snapshots(self, group):
        return self.c.execute(
            """SELECT x.rank,x.envelope,x.snapshot_hash,x.receipt,x.session_id,s.source_id,s.epoch,s.head_hash,
                      s.conflict,s.head_sequence,s.maximum_sequence,a.revoked,a.body AS registration
               FROM control.allocation_authority_snapshots x
               JOIN control.allocation_authority_sessions s ON s.id=x.session_id
               JOIN control.allocation_authority_sources a ON a.id=s.source_id AND a.epoch=s.epoch
               WHERE x.group_id=%s AND x.attempt_id=%s ORDER BY x.rank,x.sequence LIMIT 5
               FOR SHARE OF s,a""",
            (group["id"], group["attempt_id"]),
        ).fetchall()

    def latest(self, group_id):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind IN (%s,%s) ORDER BY position DESC LIMIT 1""",
            (group_id, EVENT, REPLAN_EVENT),
        ).fetchone()

    def device_epoch(self, group_id, scope_sha256):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
               WHERE group_id=%s AND kind=%s AND body->>'scope_sha256'=%s
               ORDER BY position DESC LIMIT 1""",
            (group_id, device_epoch.EVENT, scope_sha256),
        ).fetchone()

    def resolution(self, group_id):
        return self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind=%s",
            (group_id, RESOLVED_EVENT),
        ).fetchone()

    def readmission(self, group_id):
        return self.c.execute(
            f"""SELECT matched.body FROM control.serving_group_events e
                CROSS JOIN LATERAL (SELECT r.body {AUDITED_READMISSION_SQL}) matched
                WHERE e.group_id=%s AND e.kind=%s""",
            (group_id, EVENT),
        ).fetchone()

    def gpu_quota_release(self, group_id, action):
        return self.c.execute(
            "SELECT detail FROM control.audit WHERE target_id=%s AND action=%s", (group_id, action)
        ).fetchone()

    def deployment_for_reservation(self, reservation_id):
        row = self.c.execute(
            """SELECT g.deployment_id FROM control.reservations r
               JOIN control.serving_groups g ON g.attempt_id=r.attempt_id
               WHERE r.id=%s LIMIT 1""",
            (reservation_id,),
        ).fetchone()
        return row["deployment_id"] if row else None

    def current_cpu_reviews(self, group_id, action):
        return self.c.execute(
            """SELECT a.detail FROM control.audit a
               WHERE a.target_id=%s AND a.action=%s AND NOT EXISTS (
                 SELECT 1 FROM control.audit next WHERE next.target_id=a.target_id
                 AND next.action=a.action AND next.project_id=a.project_id
                 AND next.detail->>'supersedes_deployment_id'=a.detail->>'successor_deployment_id'
               ) LIMIT 2""",
            (group_id, action),
        ).fetchall()

    def unused_cpu_successor(self, deployment_id):
        return (
            self.c.execute(
                """SELECT 1 FROM control.serving_deployments d
               JOIN control.serving_reservations s ON s.deployment_id=d.id
               JOIN control.reservations r ON r.attempt_id=s.attempt_id AND r.workload_id=s.workload_id
               JOIN control.credit_holds h ON h.attempt_id=s.attempt_id AND h.workload_id=s.workload_id
               WHERE d.id=%s AND r.state='Released' AND h.state='Released'
               AND h.provisional_microcredits=0
               AND (
                   (d.state='Stopped' AND h.finalized_microcredits=0
                    AND NOT EXISTS (SELECT 1 FROM control.serving_groups g WHERE g.deployment_id=d.id)
                    AND NOT EXISTS (SELECT 1 FROM control.ledger l WHERE l.attempt_id=s.attempt_id))
                   OR (h.unconsumed_microcredits=0
                       AND EXISTS (SELECT 1 FROM control.serving_groups g WHERE g.deployment_id=d.id AND g.state='Settled'))
               )""",
                (deployment_id,),
            ).fetchone()
            is not None
        )

    def record_readmission(self, group_id, receipt):
        self.c.execute(
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES (%s,%s,%s)",
            (group_id, READMITTED_EVENT, Jsonb(receipt)),
        )

    def custody(self, group_id):
        return self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind=ANY(%s) ORDER BY position DESC LIMIT 1",
            (group_id, list(CUSTODY_EVENTS)),
        ).fetchone()

    def record_resolution(self, group_id, response):
        return self.c.execute(
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES (%s,%s,%s) RETURNING position",
            (group_id, RESOLVED_EVENT, Jsonb(response)),
        ).fetchone()["position"]

    def release_resolved_slot(self, group_id, invocation_id):
        self.c.execute(
            "DELETE FROM control.serving_invocation_slots WHERE group_id=%s AND invocation_id=%s",
            (group_id, invocation_id),
        )

    def financial_cut(self, group):
        """Exact historical row digests, not estimates or invented allocation ends."""
        result = {}
        for name, statement in {
            "usage_intervals": "SELECT * FROM control.usage_intervals WHERE attempt_id=%s ORDER BY id",
            "ledger": "SELECT * FROM control.ledger WHERE attempt_id=%s ORDER BY id",
            "priced_usage": "SELECT u.* FROM control.priced_usage u JOIN control.ledger l ON l.id=u.ledger_id WHERE l.attempt_id=%s ORDER BY u.id",
            "credit_postings": "SELECT p.* FROM control.credit_postings p JOIN control.credit_rounding_groups r ON r.id=p.group_id WHERE r.workload_id=%s ORDER BY p.id",
        }.items():
            from gpu_platform.application.credits import public

            rows = self.c.execute(
                statement,
                (group["workload_id"] if name == "credit_postings" else group["attempt_id"],),
            ).fetchall()
            result[name] = dict(count=len(rows), sha256=digest(public(rows)))
        return result

    def has_only_original_allocations(self, group):
        # The caller locks the group. Include superseded and conflicted sessions,
        # which the projection of current signed heads deliberately omits.
        rows = self.c.execute(
            """SELECT rank, count(DISTINCT session_id) AS sessions
               FROM control.allocation_authority_snapshots WHERE group_id=%s GROUP BY rank""",
            (group["id"],),
        ).fetchall()
        return {row["rank"]: row["sessions"] for row in rows} == {0: 1, 1: 1}

    def original_source_identities(self, candidates):
        # registered_scope holds source locks and requires exactly one current
        # project registration of each kind per node; replay rechecks those rows.
        return self.c.execute(
            """SELECT id, body #>> '{registration,principal}' AS principal,
                      body #>> '{registration,public_key}' AS key
               FROM control.allocation_authority_sources WHERE id=ANY(%s::uuid[])
               UNION ALL SELECT id, body #>> '{registration,principal}',
                      body #>> '{registration,public_key}'
               FROM control.release_authority_sources WHERE id=ANY(%s::uuid[])""",
            (
                [c["allocation_source"]["source_id"] for c in candidates],
                [c["release_source"]["source_id"] for c in candidates],
            ),
        ).fetchall()

    def resolution_contributors(self, group):
        owners = self.contributors(group["id"], include_reviewers=False)
        rows = self.c.execute(
            """SELECT actor_id AS id FROM control.audit WHERE tenant_id=%s AND project_id=%s
            AND action IN ('allocation-authority.register','release-authority.register')
            AND target_id IN (
             SELECT id FROM control.allocation_authority_sources
              WHERE body->'registration'->'scope'->>'node_uid'=ANY(%s)
             UNION SELECT id FROM control.release_authority_sources
              WHERE body->'registration'->'scope'->>'node_uid'=ANY(%s))
            UNION SELECT owner_id AS id FROM control.serving_meter_sources WHERE group_id=%s
            UNION SELECT approved_by AS id FROM control.serving_backends WHERE group_id=%s
            UNION SELECT actor_id AS id FROM control.runtime_operating_pins WHERE group_id=%s
            UNION SELECT actor_id AS id FROM control.runtime_operating_returns WHERE group_id=%s""",
            (
                group["tenant_id"],
                group["project_id"],
                [str(n["uid"]) for n in group["binding"]["user_runtime"]["nodes"]],
                [str(n["uid"]) for n in group["binding"]["user_runtime"]["nodes"]],
                group["id"],
                group["id"],
                group["id"],
                group["id"],
            ),
        ).fetchall()
        return owners | {str(row["id"]) for row in rows}

    def slot_covered(self, group, cut):
        slot = cut["slot"]
        if slot is None:
            return True
        row = self.c.execute(
            """SELECT b.descriptor,i.engine_witness FROM control.serving_backends b
            JOIN control.serving_invocation_backend_bindings x ON x.backend_id=b.id
            JOIN control.serving_invocations i ON i.id=x.invocation_id
            WHERE x.invocation_id=%s FOR SHARE OF b""",
            (slot["invocation_id"],),
        ).fetchone()
        if row is None:
            return False  # No inferred remote-engine termination from local reboot.
        descriptor = row["descriptor"]
        runtime = group["binding"]["user_runtime"]
        return bool(
            descriptor.get("group_id") == str(group["id"])
            and descriptor.get("lws_uid") == str(group["lws_uid"])
            and descriptor.get("cluster_uid") == str(runtime["cluster_uid"])
            and descriptor.get("namespace_uid") == str(runtime["namespace"]["uid"])
            and (
                sorted(descriptor.get("node_uids", []))
                == sorted(str(n["uid"]) for n in runtime["nodes"])
                or (
                    descriptor.get("contract") == "user-serving-json-backend-v1"
                    and row["engine_witness"].get("contract") == "user-serving-json-witness-v1"
                    and row["engine_witness"].get("group_id") == str(group["id"])
                    and row["engine_witness"].get("lws_uid") == str(group["lws_uid"])
                )
            )
        )

    def lock_launch_scope(self, runtime):
        """Serialize incident intake and current serving launch checks by node.

        The key is physical cluster/node identity, NOT tenant, project,
        namespace, source epoch or an alias for the same device. This is a
        transaction boundary only, not a distributed or native fence.
        """
        nodes = sorted({str(node["uid"]) for node in runtime["nodes"]})
        for node in nodes:
            self.c.execute(
                "SELECT pg_advisory_xact_lock(681954068, hashtext(%s))",
                (str(runtime["cluster_uid"]) + ":" + node,),
            )
        return nodes

    def launch_quarantine(self, runtime, *, review_original_group=None):
        nodes = self.lock_launch_scope(runtime)
        rows = self.c.execute(
            f"""SELECT e.group_id FROM control.serving_group_events e
            WHERE e.kind=%s AND e.body->'target'->>'cluster_uid'=%s
            AND EXISTS (
                SELECT 1 FROM jsonb_array_elements(e.body->'target'->'nodes') n
                WHERE n->>'uid'=ANY(%s)
            ) AND NOT EXISTS(SELECT 1 FROM control.serving_group_events r
                WHERE r.group_id=e.group_id AND r.kind=%s
                 AND r.body->>'incident_id'=e.body->>'id')
            AND NOT EXISTS (
                SELECT 1 {AUDITED_READMISSION_SQL}
                AND e.group_id IS DISTINCT FROM %s::uuid
            ) LIMIT 65""",
            (EVENT, str(runtime["cluster_uid"]), nodes, RESOLVED_EVENT, review_original_group),
        ).fetchall()
        # Never disclose another tenant's incident/owner/body. A bounded count
        # is sufficient for this closed current launch decision.
        return dict(
            profile="incident-serving-launch-quarantine/v1",
            cluster_uid=str(runtime["cluster_uid"]),
            node_uids=nodes,
            blocked=bool(rows),
            blocking_incidents=min(len(rows), 64),
            count_truncated=len(rows) > 64,
            native_fence_verified=False,
            device_reaccepted=False,
        )

    def require_launch_allowed(self, runtime):
        if self.launch_quarantine(runtime)["blocked"]:
            raise Problem(
                "ServingIncidentQuarantined",
                409,
                "사고 복구 중인 노드에서는 새 실행을 허용하지 않습니다. 정리 경로를 사용하세요.",
            )

    def execution_retirement(self, group):
        """Permanent original-attempt denial, independent of node quarantine.

        Call under the existing group row lock. Intake takes that same lock,
        so a current runtime read cannot miss a committed intake. Use the
        ORIGINAL event, not a replan, mutable status or source/boot generation.
        This is a central refusal only; it proves no native termination.
        """
        row = self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s
              AND body->'target'->>'group_id'=%s
              AND body->'target'->>'attempt_id'=%s
            ORDER BY position LIMIT 1""",
            (group["id"], EVENT, str(group["id"]), str(group["attempt_id"])),
        ).fetchone()
        incident = row["body"] if row else None
        return dict(
            profile="incident-execution-retirement/v1",
            group_id=str(group["id"]),
            attempt_id=str(group["attempt_id"]),
            retired=incident is not None,
            incident_id=incident["id"] if incident else None,
            incident_request_sha256=digest(incident) if incident else None,
            native_fence_verified=False,
            device_reaccepted=False,
        )

    def require_runtime_launch_allowed(self, group):
        if self.execution_retirement(group)["retired"]:
            raise Problem(
                "ServingIncidentQuarantined",
                409,
                "원래 사고 실행은 영구적으로 새 실행을 거절합니다. 정리 경로를 사용하세요.",
            )
        self.require_launch_allowed(group["binding"]["user_runtime"])

    def maintenance(self, group_id):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=ANY(%s) ORDER BY position DESC LIMIT 1""",
            (group_id, list(maintenance.EVENTS)),
        ).fetchone()

    def release_key(self, source_id):
        return self.c.execute(
            "SELECT body FROM control.release_authority_sources WHERE id=%s FOR SHARE",
            (source_id,),
        ).fetchone()["body"]["registration"]["public_key"]

    def source_handover(self, group, before, current):
        # The same shared locks as snapshot exclude register/revoke phantoms.
        # Never expose credential/token hashes to the projection or API.
        for lock in (681954059, 681954060):
            self.c.execute("SELECT pg_advisory_xact_lock_shared(%s)", (lock,))
        records = {}
        for kind in ("allocation", "release"):
            rows = {}
            for label, candidate in (("before", before), ("current", current)):
                pin = candidate[kind + "_source"]
                row = self.c.execute(
                    f"""SELECT body FROM control.{kind}_authority_registrations
                    WHERE source_id=%s AND epoch=%s AND revision=%s""",
                    (pin["source_id"], pin["epoch"], pin["revision"]),
                ).fetchone()
                rows[label + "_registration"] = row["body"] if row else None
                rows[label + "_source"] = self.c.execute(
                    f"""SELECT id,epoch,revision,revoked,body
                    FROM control.{kind}_authority_sources
                    WHERE id=%s AND tenant_id=%s AND project_id=%s FOR SHARE""",
                    (pin["source_id"], group["tenant_id"], group["project_id"]),
                ).fetchone()
            records[kind] = rows
        return source_handover(group["binding"]["cluster_uid"], before, current, records)

    def driver_anchor(self, group_id):
        return self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind=%s ORDER BY position DESC LIMIT 1",
            (group_id, maintenance.OBSERVED),
        ).fetchone()

    def driver_probe(self, group_id):
        return self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind=ANY(%s) ORDER BY position DESC LIMIT 1",
            (group_id, list(driver.EVENTS)),
        ).fetchone()

    def pre_native_probe(self, group_id):
        return self.c.execute(
            "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind=ANY(%s) ORDER BY position DESC LIMIT 1",
            (group_id, [pre_native.RETAINED, pre_native.REVIEWED]),
        ).fetchone()

    def driver_read_context(self, token_hash, deployment_id, *, pre_native_read=False):
        if type(pre_native_read) is not bool:
            raise ValueError("InvalidIncidentReader")
        # Discovery ONLY, no permission or returned evidence. Do not lock a
        # source before tenant/credit/group: register/revoke use the other order.
        source = self.c.execute(
            """SELECT id,tenant_id,project_id,revoked FROM control.release_authority_sources
            WHERE token_hash=%s""",
            (token_hash,),
        ).fetchone()
        if not source or source["revoked"] or source["tenant_id"] is None:
            raise Problem("SourceUnauthenticated", 401, "현재 source 자격이 필요합니다.")
        delegation = self.c.execute(
            """SELECT e.body FROM control.serving_group_events e
            JOIN control.serving_groups g ON g.id=e.group_id
            WHERE g.deployment_id=%s AND g.tenant_id=%s AND g.project_id=%s
            AND e.kind=%s AND e.body->>'source_id'=%s
            ORDER BY e.position DESC LIMIT 1""",
            (
                deployment_id,
                source["tenant_id"],
                source["project_id"],
                pre_native.READ_EVENT if pre_native_read else DRIVER_READ_EVENT,
                str(source["id"]),
            ),
        ).fetchone()
        if not delegation:
            raise Problem("NotFound", 404, "현재 source의 위임된 입력이 없습니다.")
        return source, delegation["body"]

    def driver_read_delegation(self, group_id, source_id, *, pre_native_read=False):
        if type(pre_native_read) is not bool:
            raise ValueError("InvalidIncidentReader")
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s AND body->>'source_id'=%s
            ORDER BY position DESC LIMIT 1""",
            (
                group_id,
                pre_native.READ_EVENT if pre_native_read else DRIVER_READ_EVENT,
                str(source_id),
            ),
        ).fetchone()

    def lock_driver_read_tenant(self, tenant_id):
        # Match exclusive administrative authentication before issuer/group and
        # source locks; concurrent source readers must not upgrade SHARE locks
        # on the same source at the same time.
        self.c.execute("SELECT id FROM control.tenants WHERE id=%s FOR UPDATE", (tenant_id,))

    def reboot(self, group_id, node_uid):
        return self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s AND body->>'node_uid'=%s
            ORDER BY position DESC LIMIT 1""",
            (group_id, reboot.CONSUMED, str(node_uid)),
        ).fetchone()

    def now(self):
        return self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]

    def reboot_revoked(self, group_id, command_id):
        return (
            self.c.execute(
                """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=%s AND body->>'command_id'=%s LIMIT 1""",
                (group_id, reboot.REVOKED, str(command_id)),
            ).fetchone()
            is not None
        )

    def contributors(self, group_id, *, include_reviewers=True):
        rows = self.c.execute(
            """SELECT body FROM control.serving_group_events
            WHERE group_id=%s AND kind=ANY(%s)""",
            (
                group_id,
                [
                    EVENT,
                    REPLAN_EVENT,
                    READMITTED_EVENT,
                    device_epoch.EVENT,
                    DRIVER_READ_EVENT,
                    *CUSTODY_EVENTS,
                    *pre_native.EVENTS,
                    *maintenance.EVENTS,
                    *reboot.EVENTS,
                    *driver.EVENTS,
                ],
            ),
        ).fetchall()
        return {
            row["body"][name]
            for row in rows
            for name in (
                "requester_id",
                "replan_actor_id",
                "creator_id",
                "observer_id",
                "reviewer_id",
                "actor_id",
            )
            if name in row["body"] and (include_reviewers or name != "reviewer_id")
        }

    def snapshot(self, group, *, lock_sources=True):
        attempt = group["attempt_id"]
        reservation = self.c.execute(
            "SELECT * FROM control.reservations WHERE attempt_id=%s", (attempt,)
        ).fetchone()
        hold = self.c.execute(
            """SELECT id,state,initial_microcredits,unconsumed_microcredits,
            provisional_microcredits,finalized_microcredits,binding_revision,
            budget_snapshot,valid_until FROM control.credit_holds WHERE attempt_id=%s""",
            (attempt,),
        ).fetchone()
        if reservation is None or hold is None:
            raise Problem(
                "ServingIncidentExposureMissing", 409, "원래 예약과 Credit 보류가 필요합니다."
            )
        buckets = self.c.execute(
            """SELECT b.bucket_id,q.scope_type FROM control.reservation_buckets b
            JOIN control.quota_buckets q ON q.id=b.bucket_id
            WHERE b.reservation_id=%s ORDER BY b.bucket_id""",
            (reservation["id"],),
        ).fetchall()
        commands = self.c.execute(
            """SELECT id,action,state,lease_epoch FROM control.serving_commands
            WHERE group_id=%s ORDER BY action,id""",
            (group["id"],),
        ).fetchall()
        # Intake events do not invalidate their own captured snapshot. Actual
        # runtime events, reports and decisions remain part of the current cut.
        head = self.c.execute(
            """SELECT coalesce(max(position),0) AS position FROM control.serving_group_events
            WHERE group_id=%s AND NOT(kind=ANY(%s))""",
            (
                group["id"],
                [
                    EVENT,
                    REPLAN_EVENT,
                    READMITTED_EVENT,
                    device_epoch.EVENT,
                    *CUSTODY_EVENTS,
                    *pre_native.EVENTS,
                    DRIVER_READ_EVENT,
                    *maintenance.EVENTS,
                    *reboot.EVENTS,
                    *driver.EVENTS,
                ],
            ),
        ).fetchone()["position"]
        evidence = {}
        for name in (
            "runtime_operating_pins",
            "runtime_operating_returns",
            "serving_usage_reports",
            "serving_settlements",
        ):
            evidence[name] = self.c.execute(
                f"SELECT count(*) AS count FROM control.{name} WHERE group_id=%s",
                (group["id"],),
            ).fetchone()["count"]
        rows = {}
        nodes = [str(node["uid"]) for node in group["binding"]["user_runtime"]["nodes"]]
        if lock_sources:
            # Existing source register() exclusive advisory locks also cover
            # new IDs. Row locks alone cannot exclude a phantom second source.
            for lock in (681954059, 681954060):
                self.c.execute("SELECT pg_advisory_xact_lock_shared(%s)", (lock,))
        scope = dict(
            deployment_id=str(group["deployment_id"]),
            scope_id=group["binding"]["user_runtime"].get("scope_id"),
        )
        for kind in ("allocation", "release"):
            rows[kind] = self.c.execute(
                f"""SELECT id,epoch,revision,revoked,body,tenant_id,project_id
                FROM control.{kind}_authority_sources
                WHERE tenant_id=%s AND project_id=%s
                AND body->'registration'->'scope'->>'node_uid'=ANY(%s)
                AND (NOT body ? 'serving_scope' OR body->'serving_scope'=%s)
                ORDER BY id LIMIT 65"""
                + (" FOR SHARE" if lock_sources else ""),
                (group["tenant_id"], group["project_id"], nodes, Jsonb(scope)),
            ).fetchall()
            if len(rows[kind]) > 64:
                raise Problem(
                    "ServingIncidentSourceLimit", 409, "현재 source 대상 상한을 초과했습니다."
                )
        return dict(
            reservation={k: reservation[k] for k in ("id", "state", "gpu", "cpu", "memory")},
            credit_hold=hold,
            buckets=buckets,
            commands=commands,
            invocation_exposure=exposure(self.c, group),
            group_event_head=head,
            evidence_counts=evidence,
            registered_device_scope=registered_scope(group, rows, reservation["gpu"]),
        )
