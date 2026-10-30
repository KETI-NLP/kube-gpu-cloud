"""Owner-mediated exact-command driver reusing the durable scope worker."""

import hashlib
from datetime import UTC, datetime
from uuid import UUID

from gpu_platform.application.serving_scopes import ServingScopeWorker
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_scopes import verify_stored_plan

IMMUTABLE_DESCRIPTOR_KEYS = {
    "contract",
    "scope_id",
    "tenant_id",
    "project_id",
    "plan_sha256",
    "objects_sha256",
    "objects",
    "cluster_uid",
    "namespace",
    "queue",
    "ownership_token",
    "approved_by",
    "approver_revision",
    "expires_at",
    "prepared_revision",
    "prepared_state",
    "prepared_event_head",
    "command_id",
    "command_goal",
    "command_requested_by",
    "command_automatic",
    "command_reason_sha256",
    "command_created_at",
}


def _iso(value):
    return value.astimezone(UTC).isoformat()


class ServingScopeOneShotOperator:
    """Drive one already-approved DB command; never plans or enqueues work."""

    def __init__(self, uow, runtime):
        self.uow, self.runtime = uow, runtime

    def _snapshot(
        self, scope_id, command_id=None, *, require_ready=False, for_completed_access=False
    ):
        with self.uow() as u:
            scope = u.serving_scopes.any(scope_id)
            if scope is None:
                raise Problem("ServingScopeMissing", 404, "실행 범위가 없습니다.")
            try:
                integrity = verify_stored_plan(scope, u.serving_scopes.objects(scope_id))
            except ValueError:
                raise Problem(
                    "ServingScopeOperatorPlanChanged",
                    409,
                    "DB의 불변 실행 범위 계획이 검증되지 않습니다.",
                ) from None
            if command_id is None:
                commands = u.serving_scopes.active_commands(scope_id)
                if len(commands) != 1:
                    raise Problem(
                        "ServingScopeCommandAmbiguous",
                        409,
                        "정확히 하나의 현재 command가 필요합니다.",
                    )
                command = commands[0]
            else:
                command = u.serving_scopes.command(scope_id, command_id)
            if require_ready and command["state"] != "Ready":
                raise Problem(
                    "ServingScopeCommandNotReady", 409, "Ready command만 준비할 수 있습니다."
                )
            superseded = u.serving_scopes.superseding_command(scope_id, command)
            completed_read_chain = (
                for_completed_access is True
                and scope["state"] == "Ready"
                and command["goal"] == "Apply"
                and command["state"] == "Done"
                and not u.serving_scopes.access_successor_conflict(scope_id, command)
            )
            if superseded and not completed_read_chain:
                raise Problem(
                    "ServingScopeOperatorSuperseded",
                    409,
                    "준비한 command 이후의 command가 존재합니다.",
                )
            return (
                scope,
                command,
                {
                    "contract": "gpu-platform-serving-scope-owner-plan/v1",
                    "scope_id": str(scope["id"]),
                    "tenant_id": str(scope["tenant_id"]),
                    "project_id": str(scope["project_id"]),
                    "plan_sha256": integrity["plan_sha256"],
                    "objects_sha256": integrity["objects_sha256"],
                    "objects": integrity["objects"],
                    "cluster_uid": str(scope["cluster_uid"]),
                    "namespace": scope["namespace"],
                    "queue": scope["queue"],
                    "ownership_token": str(scope["ownership_token"]),
                    "approved_by": str(scope["approved_by"]),
                    "approver_revision": scope["approver_revision"],
                    "expires_at": _iso(scope["expires_at"]),
                    "prepared_revision": scope["revision"],
                    "prepared_state": scope["state"],
                    "prepared_event_head": u.serving_scopes.event_head(scope_id),
                    "command_id": str(command["id"]),
                    "command_goal": command["goal"],
                    "command_requested_by": str(command["requested_by"]),
                    "command_automatic": command["automatic"],
                    "command_reason_sha256": hashlib.sha256(command["reason"].encode()).hexdigest(),
                    "command_created_at": _iso(command["created_at"]),
                },
            )

    @staticmethod
    def _require_descriptor(current, expected, *, initial=False):
        if set(expected) != IMMUTABLE_DESCRIPTOR_KEYS:
            raise ValueError("ServingScopeOperatorPlanInvalid")
        immutable = IMMUTABLE_DESCRIPTOR_KEYS - {
            "prepared_revision",
            "prepared_state",
            "prepared_event_head",
        }
        if any(current[key] != expected[key] for key in immutable):
            raise Problem(
                "ServingScopeOperatorPlanChanged", 409, "DB의 불변 실행 범위 계획이 변경되었습니다."
            )
        if (
            current["prepared_revision"] < expected["prepared_revision"]
            or current["prepared_event_head"] < expected["prepared_event_head"]
            or (initial and current["prepared_revision"] != expected["prepared_revision"])
        ):
            raise Problem(
                "ServingScopeOperatorStateChanged",
                409,
                "준비 이후 실행 범위 상태를 재검토해야 합니다.",
            )

    def prepare(self, scope_id, expected_cluster_uid, expected_plan_sha256):
        scope_id = UUID(str(scope_id))
        before_scope, _, before = self._snapshot(scope_id, require_ready=True)
        if (
            before["cluster_uid"] != str(UUID(str(expected_cluster_uid)))
            or before["plan_sha256"] != expected_plan_sha256
        ):
            raise Problem(
                "ServingScopeOperatorExpectationMismatch",
                409,
                "검토한 cluster 또는 plan hash와 현재 값이 다릅니다.",
            )
        self.runtime.assert_cluster(before_scope)
        _, _, after = self._snapshot(scope_id, UUID(before["command_id"]), require_ready=True)
        if before != after:
            raise Problem(
                "ServingScopeOperatorStateChanged", 409, "cluster 확인 중 DB 상태가 변경되었습니다."
            )
        return after

    def execute(self, descriptor, *, max_turns=64):
        if not 1 <= max_turns <= 128:
            raise ValueError("ServingScopeOperatorTurnLimitInvalid")
        scope_id = UUID(descriptor["scope_id"])
        command_id = UUID(descriptor["command_id"])
        scope, command, current = self._snapshot(scope_id, command_id)
        self._require_descriptor(current, descriptor)
        self.runtime.assert_cluster(scope)
        worker = ServingScopeWorker(self.uow, self.runtime)
        turns = 0
        while command["state"] not in {"Done", "Failed"}:
            if turns >= max_turns:
                raise Problem(
                    "ServingScopeOperatorTurnLimit",
                    503,
                    "bounded turn 안에 command가 종료되지 않았습니다.",
                )
            worked = worker.once(
                scope_id=scope_id,
                command_id=command_id,
                expected_plan_sha256=descriptor["plan_sha256"],
                expected_objects=descriptor["objects"],
            )
            scope, command, current = self._snapshot(scope_id, command_id)
            self._require_descriptor(current, descriptor)
            if not worked and command["state"] not in {"Done", "Failed"}:
                raise Problem(
                    "ServingScopeOperatorBusy",
                    409,
                    "다른 worker가 현재 command lease를 보유합니다.",
                )
            turns += int(worked)
        accepted = (command["goal"], command["state"], scope["state"]) in {
            ("Apply", "Done", "Ready"),
            ("Delete", "Done", "Absent"),
        }
        return {
            "contract": "gpu-platform-serving-scope-owner-result/v1",
            "scope_id": str(scope_id),
            "command_id": str(command_id),
            "command_goal": command["goal"],
            "command_state": command["state"],
            "scope_state": scope["state"],
            "scope_revision": scope["revision"],
            "event_head": current["prepared_event_head"],
            "turns": turns,
            "accepted": accepted,
            "completed_at": datetime.now(UTC).isoformat(),
        }
