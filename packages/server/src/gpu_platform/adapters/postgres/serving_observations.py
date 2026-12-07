"""Immutable user-serving links to retained observation batches; no accounting writes."""

from datetime import UTC, datetime
from uuid import uuid4

from gpu_platform_evidence import digest
from psycopg.types.json import Jsonb

from gpu_platform.adapters.postgres.observation_review import ObservationReview
from gpu_platform.adapters.postgres.observations import Observations
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import context
from gpu_platform.domain.serving_observation_bridge import runtime_only_assessment


def _closed_ranks_end(group, ranks):
    if (
        group.get("state") != "ApiAbsent"
        or not isinstance(ranks, list)
        or len(ranks) != 2
        or not all(isinstance(r, dict) and isinstance(r.get("ended_at"), str) for r in ranks)
    ):
        return None
    try:
        return max(datetime.fromisoformat(r["ended_at"]) for r in ranks)
    except ValueError:
        return None


def _session_covered_closed(decision, closed_ended):
    if not isinstance(decision, dict):
        return False
    if decision.get("state") == "RecentReceipt":
        return True
    if (
        closed_ended is not None
        and decision.get("state") in ("Gap", "StaleReceipt")
        and not decision.get("missing_sequences")
        and decision.get("head_sequence") == decision.get("maximum_sequence")
        and (decision.get("head_sequence") or 0) > 0
    ):
        return True
    return False


class ServingObservations:
    def __init__(self, conn, archive_store=None):
        self.c = conn
        self.obs = Observations(conn, archive_store)
        self.review = ObservationReview(conn, archive_store)

    def graph(self, group_id):
        rows = self.c.execute(
            "SELECT body->'pod_uids' AS ids FROM control.serving_group_events "
            "WHERE group_id=%s AND kind='UidGraphObserved'",
            (group_id,),
        ).fetchall()
        return {pod for row in rows for pod in row["ids"]}

    def live_link_candidate(self, group, rank, pod_uid, container_id, boot_id):
        graph = self.graph(group["id"])
        if len(graph) != 2 or pod_uid not in graph:
            return None
        scope = {
            "cluster_uid": group["binding"]["cluster_uid"],
            "node_uid": group["binding"]["ranks"][rank]["node_uid"],
            "boot_id": boot_id,
        }
        sessions = self.c.execute(
            """SELECT ss.id AS session_id, ss.head_sequence, s.* FROM control.observation_sources s
            JOIN control.observation_sessions ss ON (ss.source_id,ss.epoch)=(s.id,s.epoch)
            WHERE s.tenant_id=%s AND s.project_id=%s AND NOT s.revoked AND NOT ss.conflict
            AND s.body->'pod_uids' ? %s AND s.body->'registration'->'scope' @> %s
            AND s.body->'registration'->>'profile'='nri-observation-v2'
            AND ss.head_sequence >= 2""",
            (group["tenant_id"], group["project_id"], pod_uid, Jsonb(scope)),
        ).fetchall()
        candidate = None
        projection = [
            {
                "pod": {"uid": pod_uid, "namespace": group["binding"]["namespace"]},
                "container": {"id": container_id},
            }
        ]
        for session in sessions:
            if self.review.current(session, session["session_id"])["state"] != "RecentReceipt":
                continue
            # Only retained live batches can start an automatic link. The normal create
            # endpoint verifies the exact projection, signed receipt and current graph again.
            row = self.c.execute(
                """SELECT sequence FROM control.observation_batches WHERE session_id=%s
                AND sequence BETWEEN 2 AND %s AND raw IS NOT NULL
                AND (convert_from(raw,'UTF8')::jsonb->'projection') @> %s
                ORDER BY sequence DESC LIMIT 1""",
                (session["session_id"], session["head_sequence"], Jsonb(projection)),
            ).fetchone()
            if row:
                if candidate is not None:
                    raise Problem("ServingObservationAmbiguous", 409, "두 관측 세션이 일치합니다.")
                candidate = dict(
                    source_id=str(session["id"]),
                    session_id=str(session["session_id"]),
                    sequence=row["sequence"],
                    rank=rank,
                    pod_uid=pod_uid,
                    container_id=container_id,
                )
        return candidate

    def create(self, actor, deployment, group, source, values):
        if deployment["profile"] != "user-lws-v1" or group["state"] != "Submitted":
            raise Problem("ServingObservationNotReady", 409, "실행 중인 사용자 LWS가 필요합니다.")
        if group["lws_uid"] is None or (source["tenant_id"], source["project_id"]) != (
            group["tenant_id"],
            group["project_id"],
        ):
            raise Problem("ServingObservationScopeMismatch", 409, "관측 source 범위가 다릅니다.")

        rank = values["rank"]
        registered = source["body"]
        registration = registered["registration"]
        scope = registration["scope"]
        expected_node = group["binding"]["ranks"][rank]["node_uid"]
        if (
            registration["profile"] != "nri-observation-v2"
            or registration["capabilities"] != ["runtime_events"]
            or scope["cluster_uid"] != group["binding"]["cluster_uid"]
            or scope["node_uid"] != expected_node
        ):
            raise Problem("ServingObservationScopeMismatch", 409, "rank와 node source가 다릅니다.")

        session = self.obs.source_session(source, values["session_id"])
        current = self.review.current(source, session["id"])
        if current["state"] != "RecentReceipt" or values["sequence"] > current["head_sequence"]:
            raise Problem("ServingObservationNotCurrent", 409, "최근 연속 관측 head가 필요합니다.")
        material = self.review.raw(session["id"], values["sequence"])
        batch = material["raw"]
        items = [
            item
            for item in batch["projection"]
            if item.get("pod", {}).get("uid") == str(values["pod_uid"])
            and item.get("container", {}).get("id") == values["container_id"]
        ]
        if batch["kind"] in {"Configure", "Gap"} or len(items) != 1:
            raise Problem(
                "ServingObservationScopeMismatch", 409, "정확한 Pod/container 원문이 필요합니다."
            )
        item = items[0]
        pod, container = item["pod"], item["container"]
        graph = self.graph(group["id"])
        if (
            len(graph) != 2
            or pod["uid"] not in graph
            or pod["namespace"] != group["binding"]["namespace"]
            or pod["uid"] not in registered["pod_uids"]
        ):
            raise Problem(
                "ServingObservationScopeMismatch", 409, "현재 전체 LWS Pod graph와 다릅니다."
            )

        active = self.c.execute(
            """SELECT l.rank,l.pod_uid,l.container_id FROM control.serving_observation_links l
            LEFT JOIN control.serving_observation_link_revocations r ON r.link_id=l.id
            WHERE l.group_id=%s AND r.link_id IS NULL FOR SHARE OF l""",
            (group["id"],),
        ).fetchall()
        if any(
            old["rank"] == rank
            or str(old["pod_uid"]) == pod["uid"]
            or old["container_id"] == container["id"]
            for old in active
        ):
            raise Problem("ServingObservationLinkExists", 409, "현재 rank 연결이 이미 있습니다.")

        receipt = material["receipt"]
        body = {
            "contract": "user-serving-observation-link-v1",
            "tenant_id": str(group["tenant_id"]),
            "project_id": str(group["project_id"]),
            "deployment_id": str(group["deployment_id"]),
            "group_id": str(group["id"]),
            "workload_id": str(group["workload_id"]),
            "attempt_id": str(group["attempt_id"]),
            "lws_uid": str(group["lws_uid"]),
            "manifest_sha256": digest(group["compiled_manifest"]),
            "context_hash": context(group),
            "rank": rank,
            "node_uid": expected_node,
            "pod_uid": pod["uid"],
            "namespace": pod["namespace"],
            "sandbox_id": pod["id"],
            "container_id": container["id"],
            "container_name": container["name"],
            "runtime_handler": pod["runtime_handler"],
            "source_id": str(source["id"]),
            "source_epoch": str(source["epoch"]),
            "source_revision": source["revision"],
            "source_profile": registration["profile"],
            "source_build_digest": registration["build_digest"],
            "source_authority_binding": registration["authority_binding"],
            "source_capabilities": registration["capabilities"],
            "cluster_uid": scope["cluster_uid"],
            "boot_id": scope["boot_id"],
            "session_id": str(session["id"]),
            "sequence": values["sequence"],
            "batch_hash": receipt["batch_hash"],
            "envelope_hash": receipt["envelope_hash"],
            "registration_digest": receipt["registration_digest"],
            "head_sequence_at_link": current["head_sequence"],
            "head_hash_at_link": current["head_hash"],
            "assessment": item.get("assessment", "CallbackObserved"),
            "wire_preserved": False,
            "allocation_generation": None,
        }
        ident = uuid4()
        self.c.execute(
            """INSERT INTO control.serving_observation_links
            (id,tenant_id,project_id,deployment_id,group_id,attempt_id,rank,source_id,
             source_epoch,source_revision,session_id,sequence,pod_uid,container_id,actor_id,body)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                ident,
                group["tenant_id"],
                group["project_id"],
                group["deployment_id"],
                group["id"],
                group["attempt_id"],
                rank,
                source["id"],
                source["epoch"],
                source["revision"],
                session["id"],
                values["sequence"],
                pod["uid"],
                container["id"],
                actor.id,
                Jsonb(body),
            ),
        )
        return self.link(ident, group["id"])

    def link(self, ident, group_id):
        row = self.c.execute(
            "SELECT * FROM control.serving_observation_links WHERE id=%s AND group_id=%s",
            (ident, group_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 관측 연결이 없습니다.")
        return row

    def revoke(self, actor, row, reason, expected):
        revoked = self.c.execute(
            "SELECT 1 FROM control.serving_observation_link_revocations WHERE link_id=%s",
            (row["id"],),
        ).fetchone()
        revision = 2 if revoked else 1
        if expected != revision or revoked:
            raise Problem("RevisionMismatch", 412, "관측 연결 revision이 변경되었습니다.")
        self.c.execute(
            "INSERT INTO control.serving_observation_link_revocations VALUES (%s,%s,%s)",
            (row["id"], actor.id, reason),
        )
        return self.view(row)

    def view(self, row):
        source = self.c.execute(
            "SELECT * FROM control.observation_sources WHERE id=%s", (row["source_id"],)
        ).fetchone()
        group = self.c.execute(
            "SELECT * FROM control.serving_groups WHERE id=%s", (row["group_id"],)
        ).fetchone()
        approver = self.c.execute(
            "SELECT disabled,policy_admin FROM control.principals WHERE id=%s",
            (row["actor_id"],),
        ).fetchone()
        revoked = self.c.execute(
            "SELECT 1 FROM control.serving_observation_link_revocations WHERE link_id=%s",
            (row["id"],),
        ).fetchone()
        decision = self.review.current(source, row["session_id"])
        graph = self.graph(row["group_id"])
        state = (
            "LinkRevoked"
            if revoked
            else "ApproverRevoked"
            if not approver or approver["disabled"] or not approver["policy_admin"]
            else "SourceRevokedOrSuperseded"
            if source["revoked"]
            or source["epoch"] != row["source_epoch"]
            or source["revision"] != row["source_revision"]
            else "GroupContextChanged"
            if group is None or context(group) != row["body"]["context_hash"]
            else "PodGraphChanged"
            if len(graph) != 2 or str(row["pod_uid"]) not in graph
            else "GroupNotRunning"
            if group["state"] != "Submitted"
            else decision["state"]
        )
        return {
            "id": str(row["id"]),
            "revision": 2 if revoked else 1,
            "body": row["body"],
            "current_state": state,
            "session_decision": decision,
            "accounting_eligible": False,
            "execution_enabled": False,
            "release_verified": False,
        }

    def page(self, group_id, after, limit):
        rows = self.c.execute(
            "SELECT * FROM control.serving_observation_links WHERE group_id=%s AND id>%s "
            "ORDER BY id LIMIT %s",
            (group_id, after, limit + 1),
        ).fetchall()
        return {
            "items": [self.view(row) for row in rows[:limit]],
            "next_after": str(rows[limit - 1]["id"]) if len(rows) > limit else None,
        }

    def evidence(self, row):
        material = self.review.raw(row["session_id"], row["sequence"])
        return {
            "link": self.view(row),
            "registration": material["registration"],
            "envelope": material["envelope"],
            "projection": material["raw"],
            "receipt": material["receipt"],
            "wire_preserved": False,
            "accounting_eligible": False,
            "release_verified": False,
        }

    def usage_candidate_inputs(self, group, publisher, allocations, body):
        """Build candidate inputs only from locked current central source rows.

        ``allocations`` is supplied by the separately configured allocation-source
        port.  This repository never derives allocation authority from NRI data.
        """
        rows = self.c.execute(
            """SELECT l.* FROM control.serving_observation_links l
            LEFT JOIN control.serving_observation_link_revocations r ON r.link_id=l.id
            WHERE l.group_id=%s AND r.link_id IS NULL ORDER BY l.rank FOR SHARE OF l""",
            (group["id"],),
        ).fetchall()
        links = []
        runtime_sources = []
        closed_ended = _closed_ranks_end(
            group, body.get("ranks") if isinstance(body, dict) else None
        )
        for row in rows:
            source = self.c.execute(
                "SELECT * FROM control.observation_sources WHERE id=%s FOR SHARE",
                (row["source_id"],),
            ).fetchone()
            view = self.view(row)
            if (
                closed_ended is not None
                and view["current_state"] == "GroupNotRunning"
                and _session_covered_closed(view.get("session_decision"), closed_ended)
            ):
                view = dict(view, current_state="RecentReceipt")
            links.append(view)
            registered = source["body"]["registration"] if source else {}
            registered_at_row = (
                self.c.execute(
                    "SELECT registered_at FROM control.observation_source_registration_times "
                    "WHERE source_id=%s AND epoch=%s FOR SHARE",
                    (source["id"], source["epoch"]),
                ).fetchone()
                if source
                else None
            )
            registered_at = registered_at_row["registered_at"] if registered_at_row else None
            runtime_sources.append(
                {
                    "rank": row["rank"],
                    "source": {
                        "source_id": str(source["id"]) if source else None,
                        "epoch": str(source["epoch"]) if source else None,
                        "revision": source["revision"] if source else None,
                        "profile": registered.get("profile"),
                        "principal": registered.get("principal"),
                        "public_key": registered.get("public_key"),
                        "authority_binding": registered.get("authority_binding"),
                        "capabilities": registered.get("capabilities"),
                        "current": view["current_state"] == "RecentReceipt",
                        "revoked": source["revoked"] if source else True,
                        "scope": registered.get("scope"),
                        "created_at": registered_at.astimezone(UTC).isoformat()
                        if registered_at
                        else None,
                    },
                }
            )
        return links, {
            "contract": "user-serving-o3-usage-candidate-v1",
            "runtime_sources": runtime_sources,
            "allocations": allocations,
            "publisher": {
                "source_id": str(publisher["id"]),
                "revision": publisher["revision"],
                "contract": publisher["contract"],
                "kind": publisher["kind"],
                "principal": str(publisher["owner_id"]),
                "public_key": publisher["public_key"],
                "current": not publisher["disabled"],
                "created_at": publisher["created_at"].astimezone(UTC).isoformat(),
            },
            "metering_body": body,
        }

    def release_candidate_sources_current(self, group, candidate, *, lock=True):
        """Recheck pinned runtime-source heads after the group has stopped.

        ``view`` intentionally reports ``GroupNotRunning`` after stop, so release
        review compares the immutable accepted provenance to current source/link
        rows directly instead of pretending a stopped group is still runnable.
        ``lock=False`` is reserved for a serializable read-only acceptance snapshot.
        """
        provenance = candidate.get("provenance") if type(candidate) is dict else None
        runtime = [
            row for row in provenance or () if type(row) is dict and row.get("kind") == "runtime"
        ]
        if len(runtime) != 2 or {row.get("rank") for row in runtime} != {0, 1}:
            return {"reasons": ["PinnedRuntimeCoverageIncomplete"], "sources": []}
        closed_ended = _closed_ranks_end(
            group,
            ((candidate.get("usage_projection") or {}).get("body") or {}).get("ranks")
            if type(candidate) is dict
            else None,
        )
        reasons = []
        sources = []
        for item in runtime:
            row = self.c.execute(
                """SELECT l.* FROM control.serving_observation_links l
                LEFT JOIN control.serving_observation_link_revocations r ON r.link_id=l.id
                WHERE l.id=%s AND l.group_id=%s AND r.link_id IS NULL"""
                + (" FOR SHARE OF l" if lock else ""),
                (item.get("link_id"), group["id"]),
            ).fetchone()
            source = (
                self.c.execute(
                    "SELECT * FROM control.observation_sources WHERE id=%s"
                    + (" FOR SHARE" if lock else ""),
                    (row["source_id"],),
                ).fetchone()
                if row
                else None
            )
            current = self.review.current(source, row["session_id"]) if source and row else None
            body = row["body"] if row else {}
            if (
                not row
                or not source
                or source["revoked"]
                or source["epoch"] != row["source_epoch"]
                or source["revision"] != row["source_revision"]
                or not current
                or not _session_covered_closed(current, closed_ended)
                or item.get("source_id") != str(row["source_id"])
                or item.get("registration_digest") != digest(source["body"])
                or item.get("session_id") != str(row["session_id"])
                or item.get("sequence") != row["sequence"]
                or item.get("batch_hash") != body.get("batch_hash")
                or item.get("envelope_hash") != body.get("envelope_hash")
                or item.get("registration_digest") != body.get("registration_digest")
                or item.get("head_sequence") != body.get("head_sequence_at_link")
                or item.get("head_hash") != body.get("head_hash_at_link")
            ):
                reasons.append(f"PinnedRuntimeSourceChanged:{item.get('rank')}")
            if source:
                registered = source["body"]["registration"]
                sources.append(
                    {
                        "rank": item.get("rank"),
                        "source_id": registered.get("source_id"),
                        "principal": registered.get("principal"),
                        "public_key": registered.get("public_key"),
                        "authority_binding": registered.get("authority_binding"),
                        "source_authority_binding": body.get("source_authority_binding"),
                    }
                )
        return {"reasons": reasons, "sources": sources}

    def assessment(self, group):
        rows = self.c.execute(
            """SELECT l.* FROM control.serving_observation_links l
            LEFT JOIN control.serving_observation_link_revocations r ON r.link_id=l.id
            WHERE l.group_id=%s AND r.link_id IS NULL ORDER BY l.rank""",
            (group["id"],),
        ).fetchall()
        return runtime_only_assessment(group, [self.view(row) for row in rows])
