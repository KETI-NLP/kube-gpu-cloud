"""Bind authenticated two-rank training evidence to admission; never infer release from absence."""

import copy

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


def require(value):
    if not value:
        raise Problem("GroupIdentityConflict", 409, "승인된 학습 rank/자원/반환 증거와 다릅니다.")


class UserTrainingEvidence:
    def __init__(self, conn):
        self.c = conn

    def record(self, agent, command, result, seq):
        w = self.c.execute(
            "SELECT w.* FROM control.workloads w JOIN control.attempts a ON a.workload_id=w.id WHERE a.id=%s AND a.agent_id=%s",
            (command["attempt_id"], agent["id"]),
        ).fetchone()
        require(w and w["coordinator"] == "user-training" and not result.get("execution"))
        old = self.c.execute(
            "SELECT body FROM control.user_training_pins WHERE attempt_id=%s FOR UPDATE",
            (command["attempt_id"],),
        ).fetchone()
        group, allocations = result.get("group"), result["allocations"]
        if not group:
            older = self.c.execute(
                "SELECT EXISTS(SELECT 1 FROM control.agent_observations WHERE agent_id=%s AND seq>%s) AS older",
                (agent["id"], seq),
            ).fetchone()["older"]
            require(
                (not old or (older and not result["release_verified"]))
                and not allocations
                and not result.get("outcome")
            )
            require(not result["release_verified"] or result["desired"] == "Cancel")
            return
        route, spec = agent["routing"], w["spec"]
        require(group.get("contract") == "user-training-group-v1")
        require(
            group["attempt_id"] == str(command["attempt_id"])
            and group["namespace_uid"] == route["namespace_uid"]
            and group["configuration_sha256"] == route["configuration_sha256"]
            and group["revision_sha256"] == spec["revision_sha256"]
            and group["policy_sha256"] == spec["policy_sha256"]
        )
        # Only an actual durable Authorize for this attempt can establish a compiled identity.
        grant = self.c.execute(
            "SELECT body->'payload' AS payload FROM control.agent_commands WHERE agent_id=%s AND attempt_id=%s AND body->>'action'='Authorize'",
            (agent["id"], command["attempt_id"]),
        ).fetchone()
        require(grant and grant["payload"]["user_workload"]["route"] == route)
        checkpoint = grant["payload"]["user_workload"]["spec"]["checkpoint"]
        storage = group.get("checkpoint_storage")
        if checkpoint["mode"] == "sdk-v1":
            require(
                route.get("checkpoint_profile") == "user-checkpoint-v1"
                and storage
                and [r["rank"] for r in storage] == [0, 1]
                and all(r["storage_id"] == checkpoint["storage_id"] for r in storage)
            )
        else:
            require(storage is None)
        if old:
            require(old["body"].get("checkpoint_storage") == storage)
        merged = copy.deepcopy(group)
        if old:
            previous = old["body"]
            require(
                all(
                    previous[k] == group[k]
                    for k in (
                        "contract",
                        "attempt_id",
                        "namespace_uid",
                        "configuration_sha256",
                        "compiled_sha256",
                        "revision_sha256",
                        "policy_sha256",
                    )
                )
            )
            pairs = [
                (previous, merged, key) for key in ("podgroup_uid", "service_uid", "network_uid")
            ]
            for before, current in zip(previous["ranks"], merged["ranks"], strict=True):
                pairs.extend((before, current, key) for key in ("job_uid", "pod_uids"))
            for before, current, key in pairs:
                require(not before[key] or not current[key] or before[key] == current[key])
                current[key] = before[key] or current[key]
        refs = [merged[key] for key in ("podgroup_uid", "service_uid", "network_uid")]
        for rank in merged["ranks"]:
            require(not rank["pod_uids"] or rank["job_uid"])
            if rank["job_uid"]:
                require(all(refs[:3]))
            refs.extend([rank["job_uid"], *rank["pod_uids"]])
        refs = [r for r in refs if r]
        require(len(set(refs)) == len(refs))
        pods = {p for r in merged["ranks"] for p in r["pod_uids"]}
        by_id = {a["id"]: a for a in allocations}
        require(len(by_id) == len(allocations) and set(by_id) <= pods)
        r = spec["resources"]
        require(
            all(
                (a["gpu"], a["cpu"], a["memory"])
                == (r["gpu_per_node"], r["cpu_millicores_per_node"], r["memory_bytes_per_node"])
                for a in allocations
            )
        )
        require(not result.get("outcome") or result["release_verified"])
        known_allocations = {
            str(a["id"])
            for a in self.c.execute(
                "SELECT id FROM control.usage_intervals WHERE attempt_id=%s",
                (command["attempt_id"],),
            ).fetchall()
        }
        # Observation receipt precedes worker accounting. A newer snapshot must not
        # erase execution already received but not yet copied into usage_intervals.
        received = self.c.execute(
            "SELECT DISTINCT allocation->>'id' AS id,allocation->>'started_at' AS started_at,"
            "allocation->>'ended_at' AS ended_at FROM control.agent_observations o "
            "JOIN control.agent_commands c ON c.id=o.command_id "
            "CROSS JOIN LATERAL jsonb_array_elements(o.result->'allocations') allocation "
            "WHERE c.attempt_id=%s",
            (command["attempt_id"],),
        ).fetchall()
        for previous in received:
            known_allocations.add(previous["id"])
            if previous["id"] in by_id:
                current = by_id[previous["id"]]
                require(current["started_at"] == previous["started_at"])
                if current["ended_at"] is not None and previous["ended_at"] is not None:
                    require(current["ended_at"] == previous["ended_at"])
        for observed, pinned in zip(group["ranks"], merged["ranks"], strict=True):
            proofs = set(observed["nonexecution_pod_uids"])
            require(
                proofs <= set(observed["pod_uids"])
                and not proofs & (set(by_id) | known_allocations)
            )
            require(
                not observed["never_started"]
                or (observed["release_verified"] and not pinned["pod_uids"])
            )
            if result["release_verified"]:
                require(observed["release_verified"])
                require(
                    observed["job_uid"] == pinned["job_uid"]
                    and observed["pod_uids"] == pinned["pod_uids"]
                )
                if pinned["pod_uids"]:
                    require(not observed["never_started"])
                    require(
                        all(
                            p in proofs or (p in by_id and by_id[p]["ended_at"] is not None)
                            for p in pinned["pod_uids"]
                        )
                    )
                else:
                    require(observed["never_started"])
        self.c.execute(
            "INSERT INTO control.user_training_pins VALUES (%s,%s) ON CONFLICT(attempt_id) DO UPDATE SET body=excluded.body",
            (command["attempt_id"], Jsonb(merged)),
        )
