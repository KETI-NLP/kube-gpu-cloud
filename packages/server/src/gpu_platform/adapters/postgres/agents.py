import hashlib
import hmac
import json
from datetime import timedelta

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem
from gpu_platform.domain.volcano_training import (
    CHECKPOINT_CAPABILITY,
    CHECKPOINT_PROFILE,
    checkpoint_spec,
)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class Agents:
    def __init__(self, conn):
        self.c = conn

    def get(self, actor, agent_id):
        row = self.c.execute(
            "SELECT id,project_id,source_id,cluster_uid,namespace,disabled,revision,ack_seq,last_seen_at,runtime,report_profile,checkpoint_profile,rendezvous_profile,fault_probe_profile,volcano_checkpoint_profile,routing FROM control.agents WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, agent_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 agent가 없습니다.")
        return row

    def register(self, actor, values):
        if values.get("routing"):
            from gpu_platform_contracts.training_routes import TrainingAgentRoute, parse_route

            route = parse_route(values["routing"])
            expected_runtime = (
                "kubernetes-user-training-experimental"
                if isinstance(route, TrainingAgentRoute)
                else "kubernetes-user-cpu-experimental"
            )
            now = self.c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
            if values["runtime"] != expected_runtime or route.valid_until <= now:
                raise Problem("AgentRouteInvalid", 422, "유효한 사용자 실행 route가 필요합니다.")
        if values["runtime"] == "kubernetes-user-training-experimental" and not values.get(
            "routing"
        ):
            raise Problem("AgentRouteInvalid", 422, "학습 전용 route가 필요합니다.")
        volcano_cp = values.get("volcano_checkpoint_profile")
        if volcano_cp and (
            values["runtime"] != "kubernetes-ddp-volcano-experimental"
            or volcano_cp != CHECKPOINT_CAPABILITY
            or values.get("report_profile") != "pod-log-v2"
            or values.get("checkpoint_profile") != "rank-pvc-v1"
            or values.get("rendezvous_profile") != "cluster-ip-v1"
        ):
            raise Problem(
                "CheckpointUnavailable", 422, "Volcano checkpoint 기능 전체 등록이 필요합니다."
            )
        if (
            values.get("fault_probe_profile")
            and values["runtime"] != "kubernetes-ddp-volcano-experimental"
        ):
            raise Problem("FaultProbeUnavailable", 422, "Volcano runtime 전용 진단 profile입니다.")
        if (
            (
                values.get("report_profile")
                or values.get("checkpoint_profile")
                or values.get("rendezvous_profile")
            )
            and values["runtime"] != "kubernetes-ddp-experimental"
            and not volcano_cp
        ):
            raise Problem("ReportProfileUnavailable", 422, "DDP runtime 전용 보고 profile입니다.")
        project = self.c.execute(
            "SELECT id FROM control.projects WHERE tenant_id=%s AND id=%s FOR UPDATE",
            (actor.tenant_id, values["project_id"]),
        ).fetchone()
        if project is None:
            raise Problem("NotFound", 404, "접근 가능한 project가 없습니다.")
        inserted = self.c.execute(
            "INSERT INTO control.agents(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash,runtime,report_profile,checkpoint_profile,rendezvous_profile,fault_probe_profile,volcano_checkpoint_profile,routing) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
            (
                values["id"],
                actor.tenant_id,
                values["project_id"],
                values["source_id"],
                values["cluster_uid"],
                values["namespace"],
                values["token_digest"],
                values["runtime"],
                values.get("report_profile"),
                values.get("checkpoint_profile"),
                values.get("rendezvous_profile"),
                values.get("fault_probe_profile"),
                volcano_cp,
                Jsonb(values["routing"]) if values.get("routing") else None,
            ),
        ).fetchone()
        if not inserted:
            raise Problem(
                "AgentBindingConflict", 409, "이미 사용 중인 등록 식별자 또는 실행 범위입니다."
            )
        return self.get(actor, values["id"])

    def disable(self, actor, agent_id, revision, disabled):
        self.get(actor, agent_id)
        row = self.c.execute(
            "SELECT * FROM control.agents WHERE id=%s FOR UPDATE", (agent_id,)
        ).fetchone()
        if row["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "agent revision이 변경되었습니다.")
        self.c.execute(
            "UPDATE control.agents SET disabled=%s,revision=revision+1 WHERE id=%s",
            (disabled, agent_id),
        )
        return self.get(actor, agent_id)

    def authenticate(self, agent_id, token_hash, write=False):
        row = self.c.execute(
            "SELECT * FROM control.agents WHERE id=%s" + (" FOR UPDATE" if write else " FOR SHARE"),
            (agent_id,),
        ).fetchone()
        if row is None or row["disabled"] or not hmac.compare_digest(row["token_hash"], token_hash):
            raise Problem("Unauthenticated", 401, "유효한 agent credential이 필요합니다.")
        return row

    def binding(self, attempt_id):
        row = self.c.execute(
            "SELECT agent_id FROM control.attempts WHERE id=%s", (attempt_id,)
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "attempt가 없습니다.")
        return row["agent_id"]

    def enqueue(self, delivery):
        agent_id = self.binding(delivery.attempt_id)
        agent = self.c.execute(
            "SELECT * FROM control.agents WHERE id=%s FOR SHARE", (agent_id,)
        ).fetchone()
        if agent is None or agent["disabled"]:
            raise Problem("AgentUnavailable", 503, "agent 전달이 비활성화되었습니다.", True)
        # IDs and payload are obtained exclusively from the durable central outbox.
        body = {
            "schema_version": 1,
            "agent_id": str(agent_id),
            "source_id": str(agent["source_id"]),
            "cluster_uid": agent["cluster_uid"],
            "namespace": agent["namespace"],
            "command_id": str(delivery.command_id),
            "workload_id": str(delivery.workload_id),
            "attempt_id": str(delivery.attempt_id),
            "epoch": delivery.epoch,
            "generation": delivery.generation,
            "action": delivery.action,
            "payload": delivery.payload,
        }
        if delivery.action == "Authorize":
            scope = self.c.execute(
                "SELECT 1 FROM control.inventory_scopes WHERE agent_id=%s", (agent_id,)
            ).fetchone()
            if scope:
                from gpu_platform.adapters.postgres.inventory import Inventory

                inventory = Inventory(self.c)
                current = inventory.get(agent_id)
                if (
                    current["state"] != "Clear"
                    or not inventory.clean(current)
                    or not inventory.fresh(current)
                    or not inventory.authorized(inventory.request(current))
                ):
                    raise Problem(
                        "InventoryQuarantined", 503, "중앙 scope 해제 확인이 필요합니다.", True
                    )
            spec = self.c.execute(
                "SELECT spec FROM control.workloads WHERE id=%s", (delivery.workload_id,)
            ).fetchone()["spec"]
            if (
                spec.get("kind") == "ddp-volcano-smoke"
                and spec.get("template", {}).get("version") == 2
            ):
                if agent["fault_probe_profile"] != "gpu-ready-delay-v1":
                    raise Problem(
                        "FaultProbeUnavailable", 409, "진단 profile 지원 agent가 필요합니다."
                    )
                body["payload"] = {**body["payload"], "fault_probe_profile": "gpu-ready-delay-v1"}
            if spec.get("kind") == "ddp-smoke" and spec.get("template", {}).get("version") == 2:
                if agent["report_profile"] not in {"pod-log-v1", "pod-log-v2"}:
                    raise Problem(
                        "ReportProfileUnavailable",
                        409,
                        "등록 agent가 Pod 보고를 지원하지 않습니다.",
                    )
                body["payload"] = {**body["payload"], "report_profile": "pod-log-v1"}
            if checkpoint_spec(spec) or (
                spec.get("kind") == "ddp-smoke"
                and spec.get("template", {}).get("version") in {3, 4, 5}
            ):
                if checkpoint_spec(spec):
                    if agent["volcano_checkpoint_profile"] != CHECKPOINT_CAPABILITY:
                        raise Problem(
                            "CheckpointUnavailable", 409, "Volcano checkpoint agent가 필요합니다."
                        )
                    body["payload"] = {
                        **body["payload"],
                        "volcano_checkpoint_profile": CHECKPOINT_CAPABILITY,
                    }
                if agent["checkpoint_profile"] != "rank-pvc-v1":
                    raise Problem("CheckpointUnavailable", 409, "checkpoint agent가 필요합니다.")
                if checkpoint_spec(spec) or spec["template"]["version"] in {4, 5}:
                    if agent["report_profile"] != "pod-log-v2":
                        raise Problem(
                            "ReportProfileUnavailable", 409, "checkpoint 보고 agent가 필요합니다."
                        )
                    body["payload"] = {**body["payload"], "report_profile": "pod-log-v2"}
                if checkpoint_spec(spec) or spec["template"]["version"] == 5:
                    if agent["rendezvous_profile"] != "cluster-ip-v1":
                        raise Problem(
                            "RendezvousUnavailable",
                            409,
                            "ClusterIP rendezvous 지원 agent가 필요합니다.",
                        )
                    body["payload"] = {**body["payload"], "rendezvous_profile": "cluster-ip-v1"}
                selection = spec["checkpoint"]
                context = {"mode": selection["mode"]}
                if selection["mode"] == "restore":
                    checkpoint = self.c.execute(
                        "SELECT body FROM control.checkpoints WHERE id=%s AND state='Complete'",
                        (selection["checkpoint_id"],),
                    ).fetchone()
                    lineage = self.c.execute(
                        "SELECT checkpoint_id FROM control.checkpoint_resumes WHERE workload_id=%s",
                        (delivery.workload_id,),
                    ).fetchone()
                    if (
                        not checkpoint
                        or not lineage
                        or str(lineage["checkpoint_id"]) != selection["checkpoint_id"]
                    ):
                        raise Problem(
                            "CheckpointUnavailable", 409, "승인된 복원 계보가 필요합니다."
                        )
                    context["restore"] = checkpoint["body"]["manifest"]
                body["payload"] = {**body["payload"], "checkpoint": context}
        hashed = digest(body)
        old = self.c.execute(
            "SELECT body_hash FROM control.agent_commands WHERE id=%s", (delivery.command_id,)
        ).fetchone()
        if old and old["body_hash"] != hashed:
            raise Problem("CommandConflict", 409, "명령 내용이 변경되었습니다.")
        self.c.execute(
            "INSERT INTO control.agent_commands(id,agent_id,attempt_id,body,body_hash) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (delivery.command_id, agent_id, delivery.attempt_id, Jsonb(body), hashed),
        )
        snapshot = self.snapshot(delivery.attempt_id, delivery.command_id, required=False)
        if snapshot and agent["runtime"] in {
            "kubernetes-cpu-experimental",
            "kubernetes-user-cpu-experimental",
            "kubernetes-user-training-experimental",
            "kubernetes-gpu-experimental",
            "kubernetes-ddp-experimental",
            "kubernetes-ddp-volcano-experimental",
        }:
            if (
                delivery.action == "Authorize"
                and not snapshot["allocations"]
                and not snapshot.get("outcome")
                and not snapshot.get("stop_reason")
            ):
                return None
            if delivery.action == "Stop" and not snapshot["release_verified"]:
                return None
        return snapshot

    def poll(self, agent, limit):
        rows = self.c.execute(
            "SELECT c.body,c.body_hash FROM control.agent_commands c JOIN control.outbox o ON o.command_id=c.id WHERE c.agent_id=%s AND o.state<>'Done' ORDER BY CASE WHEN c.body->>'action'='Stop' THEN 0 ELSE 1 END,c.created_at,c.id LIMIT %s",
            (agent["id"], limit),
        ).fetchall()
        return {"items": rows, "source_id": str(agent["source_id"]), "ack_seq": agent["ack_seq"]}

    def ingest(self, agent, source_id, seq, command_id, result):
        if result.get("outcome") and agent["runtime"] not in {
            "kubernetes-cpu-experimental",
            "kubernetes-user-cpu-experimental",
            "kubernetes-user-training-experimental",
            "kubernetes-gpu-experimental",
            "kubernetes-ddp-experimental",
            "kubernetes-ddp-volcano-experimental",
        }:
            raise Problem("UnsupportedOutcome", 409, "이 runtime은 자연 완료를 지원하지 않습니다.")
        if result["evidence"] != agent["runtime"]:
            raise Problem("EvidenceRuntimeMismatch", 409, "등록된 runtime과 관측 증거가 다릅니다.")
        if source_id != agent["source_id"]:
            raise Problem("SourceMismatch", 409, "등록된 journal source와 다릅니다.")
        if seq > agent["ack_seq"] + 1024:
            raise Problem("SequenceGapTooLarge", 409, "연속 ACK보다 관측 seq가 너무 큽니다.")
        command = self.c.execute(
            "SELECT * FROM control.agent_commands WHERE agent_id=%s AND id=%s",
            (agent["id"], command_id),
        ).fetchone()
        if command is None:
            raise Problem("NotFound", 404, "이 agent의 명령이 아닙니다.")
        if agent["runtime"] == "kubernetes-user-training-experimental":
            duplicate = self.c.execute(
                "SELECT body_hash FROM control.agent_observations WHERE agent_id=%s AND seq=%s",
                (agent["id"], seq),
            ).fetchone()
            if duplicate:
                if duplicate["body_hash"] != digest(
                    {"command_id": str(command_id), "result": result}
                ):
                    raise Problem("ObservationConflict", 409, "같은 seq의 관측 내용이 다릅니다.")
                return {"source_id": str(source_id), "ack_seq": agent["ack_seq"], "stored_seq": seq}
        group = result.get("group")
        from gpu_platform.adapters.postgres.user_training_evidence import UserTrainingEvidence
        from gpu_platform.domain.volcano_training import validate_observation

        if agent["runtime"] == "kubernetes-user-training-experimental":
            UserTrainingEvidence(self.c).record(agent, command, result, seq)
        else:
            if group and group.get("contract") == "user-training-group-v1":
                raise Problem("EvidenceRuntimeMismatch", 409, "학습 전용 그룹 증거입니다.")
            validate_observation(agent["runtime"], result)
        if group and agent["runtime"] != "kubernetes-user-training-experimental":
            if agent["runtime"] not in {
                "kubernetes-ddp-experimental",
                "kubernetes-ddp-volcano-experimental",
            }:
                raise Problem("EvidenceRuntimeMismatch", 409, "DDP 전용 실행 식별자입니다.")
            spec = self.c.execute(
                "SELECT w.spec FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE a.id=%s",
                (command["attempt_id"],),
            ).fetchone()["spec"]
            if agent["runtime"] == "kubernetes-ddp-volcano-experimental":
                expected_probe = spec.get("template", {}).get("version") == 2
                expected_profile = (
                    CHECKPOINT_PROFILE
                    if checkpoint_spec(spec)
                    else "ddp-volcano-fault-probe-v1"
                    if expected_probe
                    else "ddp-volcano-smoke-v1"
                )
                if group["scope"]["volcano"]["profile"] != expected_profile:
                    raise Problem(
                        "GroupIdentityConflict", 409, "승인된 Volcano profile과 다릅니다."
                    )
            expected_rendezvous = (
                "cluster-ip-v1"
                if checkpoint_spec(spec) or spec.get("template", {}).get("version") == 5
                else None
            )
            if group["scope"].get("rendezvous_profile") != expected_rendezvous:
                raise Problem("GroupIdentityConflict", 409, "승인된 rendezvous profile과 다릅니다.")
            if checkpoint_spec(spec):
                from gpu_platform.domain.volcano_training import validate_checkpoint_scope

                validate_checkpoint_scope(group["scope"], spec)
                if spec["checkpoint"]["mode"] == "restore":
                    original = self.c.execute(
                        "SELECT body FROM control.checkpoints WHERE id=%s AND state='Complete'",
                        (spec["checkpoint"]["checkpoint_id"],),
                    ).fetchone()
                    if (
                        not original
                        or group["scope"]["checkpoint_execution"].get("restore")
                        != original["body"]["manifest"]
                    ):
                        raise Problem(
                            "GroupIdentityConflict", 409, "승인된 복원 manifest와 다릅니다."
                        )
            old_group = self.c.execute(
                "SELECT body FROM control.attempt_group_pins WHERE attempt_id=%s",
                (command["attempt_id"],),
            ).fetchone()
            merged = json.loads(json.dumps(group))
            if old_group:
                old_refs = old_group["body"]
                pairs = [(old_refs, merged, "service_uid")]
                if agent["runtime"] == "kubernetes-ddp-volcano-experimental":
                    pairs.append((old_refs, merged, "podgroup_uid"))
                for old_rank, new_rank in zip(old_refs["ranks"], merged["ranks"], strict=True):
                    pairs.extend((old_rank, new_rank, k) for k in ("job_uid", "pod_uids"))
                if old_refs["scope"] != merged["scope"]:
                    raise Problem("GroupIdentityConflict", 409, "고정 실행 범위가 변경되었습니다.")
                for previous, current, key in pairs:
                    if previous[key] and current[key] and previous[key] != current[key]:
                        raise Problem(
                            "GroupIdentityConflict", 409, "고정 Job/Pod 식별자가 변경되었습니다."
                        )
                    current[key] = previous[key] or current[key]
            self.c.execute(
                "INSERT INTO control.attempt_group_pins VALUES (%s,%s) "
                "ON CONFLICT(attempt_id) DO UPDATE SET body=excluded.body",
                (command["attempt_id"], Jsonb(merged)),
            )
        hashed = digest({"command_id": str(command_id), "result": result})
        old = self.c.execute(
            "SELECT body_hash FROM control.agent_observations WHERE agent_id=%s AND seq=%s",
            (agent["id"], seq),
        ).fetchone()
        if old and old["body_hash"] != hashed:
            raise Problem("ObservationConflict", 409, "같은 seq의 관측 내용이 다릅니다.")
        self.c.execute(
            "INSERT INTO control.agent_observations(agent_id,seq,command_id,body_hash,result) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (agent["id"], seq, command_id, hashed, Jsonb(result)),
        )
        from gpu_platform.adapters.postgres.execution_objects import ExecutionObjects

        ExecutionObjects(self.c).record(agent, command, seq, result)
        ack = agent["ack_seq"]
        rows = self.c.execute(
            "SELECT seq FROM control.agent_observations WHERE agent_id=%s AND seq>%s ORDER BY seq LIMIT 1024",
            (agent["id"], ack),
        ).fetchall()
        for row in rows:
            if row["seq"] != ack + 1:
                break
            ack = row["seq"]
        self.c.execute(
            "UPDATE control.agents SET ack_seq=%s,last_seen_at=clock_timestamp() WHERE id=%s",
            (ack, agent["id"]),
        )
        return {"source_id": str(source_id), "ack_seq": ack, "stored_seq": seq}

    def snapshot(self, attempt_id, command_id=None, required=True):
        row = self.c.execute(
            "SELECT o.result,o.received_at,a.disabled,clock_timestamp() AS now FROM control.agent_observations o JOIN control.agents a ON a.id=o.agent_id JOIN control.agent_commands c ON c.id=o.command_id WHERE c.attempt_id=%s AND o.seq<=a.ack_seq"
            + (" AND c.id=%s" if command_id else "")
            + " ORDER BY o.seq DESC LIMIT 1",
            (attempt_id, *([command_id] if command_id else [])),
        ).fetchone()
        if (
            row is None
            or row["disabled"]
            or row["now"] - row["received_at"] > timedelta(seconds=30)
        ):
            if required:
                raise Problem("AgentObservationUnknown", 503, "최근 agent 관측이 없습니다.", True)
            return None
        return row["result"]
