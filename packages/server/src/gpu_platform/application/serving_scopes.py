"""Operator API and restart-safe worker for product-owned serving scopes."""

from datetime import timedelta
from uuid import UUID, uuid4

from gpu_platform_contracts.serving_scopes import ServingScopeApprovalInput, ServingScopePlanInput

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_scopes import plan_digest, projected, render, verify_stored_plan


def scope_view(u, row):
    objects = u.serving_scopes.objects(row["id"])
    plan = row["plan"]
    return public(
        {
            "scope_id": row["id"],
            "tenant_id": row["tenant_id"],
            "project_id": row["project_id"],
            "revision": row["revision"],
            "state": row["state"],
            "plan_sha256": row["plan_sha256"],
            "cluster_uid": row["cluster_uid"],
            "namespace": row["namespace"],
            "queue": row["queue"],
            "service_account": plan["service_account"],
            "executor_service_account": plan["executor_service_account"],
            "approved_by": row["approved_by"],
            "approver_revision": row["approver_revision"],
            "expires_at": row["expires_at"],
            "plan_expires_at": plan["ttl"]["expires_at"],
            "resources": plan["resources"],
            **({"pod_defaults": plan["pod_defaults"]} if "pod_defaults" in plan else {}),
            "network": plan["network"],
            "permissions": plan["permissions"],
            "nodes": plan["nodes"],
            "secret_references": plan["secret_references"],
            "persistent_volume_claim_references": plan["persistent_volume_claim_references"],
            "persistent_volume_references": plan["persistent_volume_references"],
            "cleanup": plan["cleanup"],
            "objects": [
                {
                    key: value
                    for key, value in obj.items()
                    if key
                    in {
                        "logical_key",
                        "ordinal",
                        "api_version",
                        "kind",
                        "name",
                        "collection_path",
                        "object_path",
                        "desired_sha256",
                        "state",
                        "create_attempts",
                        "observed_uid",
                        "uncertain_reason",
                        "error_code",
                    }
                }
                for obj in objects
            ],
        }
    )


class ServingScopeService:
    def __init__(self, uow):
        self.uow = uow

    @staticmethod
    def access(u, credential, project_id, *, lock=False):
        actor = UserWorkloadService.actor(u, credential, exclusive=lock)
        u.identity.require_admin(actor)
        project = u.identity.project_exists(actor, project_id, lock=lock)
        return actor, project

    def plan(self, credential, project_id, scope_id, values, key):
        request = ServingScopePlanInput.model_validate(values)
        action = f"user-serving.scope-plan:{project_id}:{scope_id}"
        digest = Service.digest(request.model_dump(mode="json"))
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id, lock=True)
            u.serving_scopes.lock(scope_id)
            replay = u.operations.replay(actor, project_id, action, key, digest)
            if replay is not None:
                return scope_view(
                    u, u.serving_scopes.get(actor.tenant_id, project_id, replay["scope_id"])
                )
            if u.serving_scopes.any(scope_id) is not None:
                raise Problem("ServingScopeExists", 409, "같은 scope ID의 계획이 이미 있습니다.")
            now = u.credit_management.now()
            if not now + timedelta(seconds=60) <= request.expires_at <= now + timedelta(days=1):
                raise Problem(
                    "ServingScopeExpiryInvalid", 422, "범위 TTL은 현재부터 60초~24시간입니다."
                )
            owner = uuid4()
            plan, objects = render(scope_id, project_id, owner, request)
            plan_sha = plan_digest(plan, objects)
            row = u.serving_scopes.insert(
                actor,
                project_id,
                scope_id,
                plan,
                plan_sha,
                owner,
                request.expires_at,
                objects,
            )
            u.operations.audit(
                actor,
                project_id,
                "user-serving.scope-planned",
                scope_id,
                {
                    "plan_sha256": plan_sha,
                    "cluster_uid": str(request.cluster_uid),
                    "namespace": plan["namespace"],
                    "queue": plan["queue"],
                    "object_count": len(objects),
                },
            )
            u.operations.remember(
                actor, project_id, action, key, digest, {"scope_id": str(row["id"])}
            )
            u.commit()
            return scope_view(u, row)

    def get(self, credential, project_id, scope_id):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            return scope_view(u, u.serving_scopes.get(actor.tenant_id, project_id, scope_id))

    def installation(self, credential, project_id, scope_id, revision):
        """Return the approved create plan after the provisioner's initial CREATE was rejected."""
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            row = u.serving_scopes.get(actor.tenant_id, project_id, scope_id, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
            if (
                not u.serving_scopes.current_approver(row)
                or u.credit_management.now() >= row["expires_at"]
            ):
                raise Problem(
                    "ServingScopeApprovalInactive", 409, "유효한 실행 범위 승인이 필요합니다."
                )
            objects = sorted(u.serving_scopes.objects(scope_id), key=lambda obj: obj["ordinal"])
            if (
                row["state"] != "Failed"
                or not objects
                or objects[0]["logical_key"] != "namespace"
                or objects[0]["error_code"] != "CreateRejected"
                or any(obj["observed_uid"] is not None for obj in objects)
                or any(obj["state"] != "Planned" for obj in objects[1:])
                or u.serving_scopes.active_commands(scope_id)
            ):
                raise Problem(
                    "ServingScopeNotInstallable",
                    409,
                    "최초 네임스페이스 생성이 거절된 범위만 설치할 수 있습니다.",
                )
            try:
                verify_stored_plan(row, objects)
            except ValueError:
                raise Problem(
                    "ServingScopePlanChanged", 409, "원래 실행 범위 계획을 확인하세요."
                ) from None
            return public(
                dict(
                    scope_id=scope_id,
                    revision=revision,
                    cluster_uid=row["cluster_uid"],
                    plan_sha256=row["plan_sha256"],
                    expires_at=row["expires_at"],
                    manifests=[obj["desired_body"] for obj in objects],
                )
            )

    def listing(self, credential, project_id, after=None, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            rows = u.serving_scopes.listing(actor.tenant_id, project_id, after, limit + 1)
            return {
                "items": [scope_view(u, row) for row in rows[:limit]],
                "next_after_id": str(rows[limit - 1]["id"]) if len(rows) > limit else None,
            }

    def events(self, credential, project_id, scope_id, after=0, limit=50):
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id)
            u.serving_scopes.get(actor.tenant_id, project_id, scope_id)
            rows = u.serving_scopes.events(scope_id, after, limit + 1)
            return {
                "items": public(rows[:limit]),
                "next_after_position": rows[limit - 1]["position"] if len(rows) > limit else None,
            }

    def renew(self, credential, project_id, scope_id, values, revision, key):
        request = ServingScopeApprovalInput.model_validate(values)
        action = f"user-serving.scope-renew:{project_id}:{scope_id}"
        digest = Service.digest({"revision": revision, "body": request.model_dump(mode="json")})
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id, lock=True)
            u.serving_scopes.lock(scope_id)
            row = u.serving_scopes.get(actor.tenant_id, project_id, scope_id, lock=True)
            replay = u.operations.replay(actor, project_id, action, key, digest)
            if replay is not None:
                # A replay never refreshes a lease or returns current authority.
                return replay
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
            if row["state"] != "Ready" or u.serving_scopes.active_commands(scope_id):
                raise Problem(
                    "ServingScopeNotRenewable",
                    409,
                    "진행 중인 명령이 없는 Ready 범위만 재승인할 수 있습니다.",
                )
            objects = u.serving_scopes.objects(scope_id)
            try:
                verify_stored_plan(row, objects)
            except ValueError:
                raise Problem(
                    "ServingScopePlanChanged", 409, "원래 실행 범위 계획을 확인하세요."
                ) from None
            if any(obj["state"] != "Ready" or obj["observed_uid"] is None for obj in objects):
                raise Problem(
                    "ServingScopeNotRenewable",
                    409,
                    "원래 객체 UID가 확정된 범위만 재승인할 수 있습니다.",
                )
            now = u.credit_management.now()
            if not now + timedelta(seconds=60) <= request.expires_at <= now + timedelta(days=1):
                raise Problem(
                    "ServingScopeExpiryInvalid", 422, "범위 TTL은 현재부터 60초~24시간입니다."
                )
            if request.expires_at <= row["expires_at"]:
                raise Problem(
                    "ServingScopeExpiryInvalid", 422, "현재 승인보다 나중의 만료 시각이 필요합니다."
                )
            updated = u.serving_scopes.renew_approval(
                row, actor, request.expires_at, request.reason
            )
            response = scope_view(u, updated)
            u.operations.audit(
                actor,
                project_id,
                "user-serving.scope-renew",
                scope_id,
                {
                    "plan_sha256": row["plan_sha256"],
                    "revision": updated["revision"],
                    "previous_expires_at": row["expires_at"].isoformat(),
                    "expires_at": request.expires_at.isoformat(),
                    "reason": request.reason,
                },
            )
            u.operations.remember(actor, project_id, action, key, digest, response)
            u.commit()
            return response

    def action(self, credential, project_id, scope_id, revision, key, action, reason):
        if action not in {"Apply", "Reconcile", "Delete"}:
            raise ValueError("invalid action")
        operation = f"user-serving.scope-{action.lower()}:{project_id}:{scope_id}"
        request = Service.digest({"revision": revision, "reason": reason})
        with self.uow() as u:
            actor, _ = self.access(u, credential, project_id, lock=True)
            u.serving_scopes.lock(scope_id)
            replay = u.operations.replay(actor, project_id, operation, key, request)
            if replay is not None:
                return scope_view(u, u.serving_scopes.get(actor.tenant_id, project_id, scope_id))
            row = u.serving_scopes.get(actor.tenant_id, project_id, scope_id, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "실행 범위 revision이 변경되었습니다.")
            now = u.credit_management.now()
            if action == "Apply":
                if row["state"] != "Planned":
                    raise Problem(
                        "ServingScopeStateInvalid", 409, "Planned 범위만 적용할 수 있습니다."
                    )
                if not u.serving_scopes.current_approver(row) or now >= row["expires_at"]:
                    raise Problem(
                        "ServingScopeApprovalInactive",
                        409,
                        "현재 승인자와 TTL을 확인할 수 없습니다.",
                    )
                updated, command = u.serving_scopes.enqueue(row, actor, action, reason)
            elif action == "Delete":
                if row["state"] == "Absent":
                    raise Problem("ServingScopeStateInvalid", 409, "이미 회수된 범위입니다.")
                if u.serving_scopes.active_group(row):
                    raise Problem(
                        "ServingScopeInUse", 409, "실행/반환 미확정 그룹이 남아 회수할 수 없습니다."
                    )
                updated, command = u.serving_scopes.enqueue(row, actor, action, reason)
            else:
                if row["state"] not in {"Applying", "Ready", "Failed", "Unknown", "Deleting"}:
                    raise Problem(
                        "ServingScopeStateInvalid", 409, "조사할 실행 범위 상태가 아닙니다."
                    )
                updated, command = u.serving_scopes.enqueue_reconcile(row, actor, reason)
            u.operations.audit(
                actor,
                project_id,
                f"user-serving.scope-{action.lower()}",
                scope_id,
                {"command_id": str(command["id"]), "revision": updated["revision"]},
            )
            u.operations.remember(
                actor, project_id, operation, key, request, {"scope_id": str(scope_id)}
            )
            u.commit()
            return scope_view(u, updated)


class ServingScopeWorker:
    """One external request per turn; an expired lease always becomes reconciliation."""

    def __init__(self, uow, runtime):
        self.uow, self.runtime = uow, runtime

    def once(
        self,
        *,
        scope_id=None,
        command_id=None,
        expected_plan_sha256=None,
        expected_objects=None,
    ):
        if (expected_plan_sha256 is None) != (expected_objects is None):
            raise ValueError("ServingScopeWorkerPreparedPlanIncomplete")
        with self.uow() as u:
            if command_id is None:
                u.serving_scopes.expire_one(scope_id)
            command = u.serving_scopes.claim(scope_id, command_id)
            if command is None:
                return False
            u.commit()
        try:
            self._drive(command, expected_plan_sha256, expected_objects)
        except Exception as error:
            if isinstance(error, Problem) and error.code == "ServingScopeWorkerLeaseLost":
                return True
            try:
                self._unknown(command, type(error).__name__)
            except Problem as recovery_error:
                if recovery_error.code != "ServingScopeWorkerLeaseLost":
                    raise
        return True

    def _load(self, command, expected_plan_sha256=None, expected_objects=None):
        with self.uow() as u:
            u.serving_scopes.require_claimed(command)
            scope = u.serving_scopes.any(command["scope_id"], lock=True)
            if scope is None:
                return None, None
            objects = u.serving_scopes.objects(scope["id"], reverse=command["goal"] == "Delete")
            try:
                integrity = verify_stored_plan(scope, objects)
            except ValueError:
                u.serving_scopes.integrity_failed(command, "PlanIntegrityChanged")
                u.commit()
                return None, None
            if expected_plan_sha256 is not None and (
                integrity["plan_sha256"] != expected_plan_sha256
                or integrity["objects"] != expected_objects
            ):
                u.serving_scopes.integrity_failed(command, "PreparedPlanChanged")
                u.commit()
                return None, None
            if not command["automatic"] and not u.serving_scopes.current_approver(scope):
                self._fail_in(
                    u, command, objects[min(command["cursor"], len(objects) - 1)], "ApprovalChanged"
                )
                u.commit()
                return None, None
            if command["goal"] == "Apply" and u.credit_management.now() >= scope["expires_at"]:
                self._fail_in(
                    u, command, objects[min(command["cursor"], len(objects) - 1)], "ScopeExpired"
                )
                u.commit()
                return None, None
            if command["goal"] == "Delete" and u.serving_scopes.active_group(scope):
                self._fail_in(
                    u, command, objects[min(command["cursor"], len(objects) - 1)], "ScopeInUse"
                )
                u.commit()
                return None, None
            if command["cursor"] >= len(objects):
                u.serving_scopes.finish(
                    command, "Ready" if command["goal"] == "Apply" else "Absent"
                )
                u.commit()
                return None, None
            return scope, objects[command["cursor"]]

    def _drive(self, command, expected_plan_sha256=None, expected_objects=None):
        scope, obj = self._load(command, expected_plan_sha256, expected_objects)
        if scope is None:
            return
        self.runtime.assert_cluster(scope)
        if command["action"] == "Apply":
            self._apply(command, obj)
        elif command["action"] == "Delete":
            self._delete(command, obj)
        else:
            self._reconcile(command, obj)

    def _apply(self, command, obj):
        with self.uow() as u:
            obj = u.serving_scopes.object_begin(command, obj, "Applying")
            u.serving_scopes.event(
                command["scope_id"],
                "CreateIssued",
                {"attempt": obj["create_attempts"], "path": obj["object_path"]},
                command=command["id"],
                logical_key=obj["logical_key"],
            )
            u.commit()
        status, value = self.runtime.post(obj["collection_path"], obj["desired_body"])
        if status == 201:
            self._accept(command, obj, value, recovered=False)
        elif status == 409:
            self._reschedule(command, obj, "Reconcile", command["cursor"], "CreateConflict")
        elif status in {400, 401, 403, 404, 405, 422}:
            self._fail(command, obj, "CreateRejected")
        else:
            self._unknown(command, "CreateResponseUnknown", obj)

    def _accept(self, command, obj, value, *, recovered):
        meta = value.get("metadata", {})
        try:
            uid = UUID(meta.get("uid", ""))
        except (TypeError, ValueError):
            return self._fail(command, obj, "InvalidObjectUid")
        if not projected(obj["desired_body"], value):
            return self._fail(command, obj, "ObjectOwnershipOrSpecChanged")
        with self.uow() as u:
            u.serving_scopes.object_ready(command, obj, uid, recovered)
            u.serving_scopes.command_ready(command, command["action"], command["cursor"] + 1)
            u.commit()

    def _reconcile(self, command, obj):
        status, value = self.runtime.get(obj["object_path"])
        if status == 200:
            uid = value.get("metadata", {}).get("uid")
            if obj["observed_uid"] is not None and str(obj["observed_uid"]) != uid:
                return self._fail(command, obj, "ObjectUidChanged")
            if not projected(obj["desired_body"], value):
                return self._fail(command, obj, "ObjectOwnershipOrSpecChanged")
            if command["goal"] == "Delete":
                if obj["observed_uid"] is None:
                    with self.uow() as u:
                        u.serving_scopes.object_ready(command, obj, UUID(uid), recovered=True)
                        u.serving_scopes.command_ready(command, "Delete", command["cursor"])
                        u.commit()
                else:
                    self._reschedule(command, obj, "Delete", command["cursor"], "DeletePending")
            else:
                self._accept(command, obj, value, recovered=True)
        elif status == 404:
            if command["goal"] == "Delete":
                with self.uow() as u:
                    u.serving_scopes.object_absent(command, obj)
                    u.serving_scopes.command_ready(command, "Reconcile", command["cursor"] + 1)
                    u.commit()
            elif obj["observed_uid"] is None:
                with self.uow() as u:
                    u.serving_scopes.object_begin(command, obj, "Planned")
                    u.serving_scopes.command_ready(command, "Apply", command["cursor"])
                    u.commit()
            else:
                self._fail(command, obj, "OwnedObjectMissing")
        elif status in {401, 403}:
            self._fail(command, obj, "ReconcileForbidden")
        else:
            self._unknown(command, "ReconcileResponseUnknown", obj)

    def _delete(self, command, obj):
        if obj["observed_uid"] is None:
            return self._reschedule(command, obj, "Reconcile", command["cursor"], "UidUnknown")
        with self.uow() as u:
            obj = u.serving_scopes.object_begin(command, obj, "Deleting")
            u.serving_scopes.event(
                command["scope_id"],
                "DeleteIssued",
                {"uid": str(obj["observed_uid"]), "path": obj["object_path"]},
                command=command["id"],
                logical_key=obj["logical_key"],
            )
            u.commit()
        status, _ = self.runtime.delete(obj["object_path"], obj["observed_uid"])
        if status in {200, 202, 404}:
            self._reschedule(command, obj, "Reconcile", command["cursor"], "DeleteAwaitingRead")
        elif status in {409, 422}:
            self._fail(command, obj, "DeletePreconditionFailed")
        elif status in {400, 401, 403, 405}:
            self._fail(command, obj, "DeleteRejected")
        else:
            self._unknown(command, "DeleteResponseUnknown", obj)

    def _reschedule(self, command, obj, action, cursor, reason):
        with self.uow() as u:
            u.serving_scopes.object_unknown(command, obj, reason)
            u.serving_scopes.command_ready(command, action, cursor)
            u.commit()

    def _unknown(self, command, reason, obj=None):
        with self.uow() as u:
            objects = u.serving_scopes.objects(
                command["scope_id"], reverse=command["goal"] == "Delete"
            )
            target = obj or objects[min(command["cursor"], len(objects) - 1)]
            u.serving_scopes.object_unknown(command, target, reason)
            updated = u.serving_scopes.command_uncertain(command)
            if updated["state"] == "Failed":
                u.serving_scopes.event(
                    command["scope_id"],
                    "ReconcileExhausted",
                    {
                        "reason": reason,
                        "uncertain_attempts": updated["uncertain_attempts"],
                    },
                    command=command["id"],
                    logical_key=target["logical_key"],
                )
            u.commit()

    def _fail_in(self, u, command, obj, code):
        u.serving_scopes.object_failed(command, obj, code)
        u.serving_scopes.command_failed(command)

    def _fail(self, command, obj, code):
        with self.uow() as u:
            self._fail_in(u, command, obj, code)
            u.commit()
