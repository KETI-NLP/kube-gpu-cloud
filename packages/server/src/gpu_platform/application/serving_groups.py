"""Internal group admission and separate dispatch; production launch remains disabled by default."""

from time import monotonic
from uuid import UUID

from gpu_platform.application.admission import reserve_resources
from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments, draft_view
from gpu_platform.domain.models import Actor, Problem
from gpu_platform.domain.serving_execution import DisabledServingLaunch, binding


def exposure_unknown(u, w):
    u.policy.unknown(w["attempt_id"])
    u.credit_execution.unknown(w["attempt_id"])
    u.workloads.release_unknown(w["id"])


def stop_group(u, actor, deployment, reason="Cancelled"):
    group = u.serving_groups.get(actor.tenant_id, deployment["id"], lock=True)
    w = u.workloads.get(actor, group["workload_id"], lock=True)
    u.policy.lock_reservation(w["attempt_id"])
    if u.serving_groups.unissued(group):
        u.serving_groups.cancel_ready(group["id"])
        w = u.workloads.cancel(w["id"], reason)
        u.policy.release(w["attempt_id"])
        u.credit_execution.sync(w, release=True)
        u.workloads.observe(w["id"], w["generation"], True)
        u.serving_groups.transition(group, "Stopped", "Stopped")
    else:
        if w["desired"] != "Cancel":
            u.workloads.cancel(w["id"], reason)
        exposure_unknown(u, w)
        if group["lws_uid"] is not None and group["state"] != "ApiAbsent":
            u.serving_groups.command(group["id"], "Delete")
            u.serving_groups.transition(group, "Stopping", "Stopping")
        else:
            u.serving_groups.transition(
                group,
                group["state"] if group["state"] == "ApiAbsent" else "Unknown",
                "ExecutionUnknown",
            )
    u.serving_groups.event(group["id"], "StopRequested", {"reason": reason})
    return u.serving.get(actor, deployment["id"])


class ServingGroupService:
    def __init__(self, uow):
        self.uow = uow

    def prepare(
        self,
        credential,
        deployment_id,
        revision,
        values,
        key,
        *,
        user_runtime=None,
        user_gateway=None,
        operator_profile=None,
        placement_record=None,
        placement_catalog=None,
    ):
        with self.uow() as u:
            if operator_profile is not None:
                from gpu_platform.application.user_serving_prepare import (
                    prepare_operation,
                    replay_view,
                )
                from gpu_platform.application.user_workloads import UserWorkloadService

                actor = UserWorkloadService.actor(u, credential, exclusive=True)
                u.identity.require_admin(actor)
                u.credit_execution.lock(actor.tenant_id)
                row = u.serving.get(actor, deployment_id, lock=True)
                if row["profile"] != "user-lws-v1":
                    raise Problem(
                        "UserServingProfileRequired", 409, "사용자 추론 배포가 필요합니다."
                    )
                action, digest = prepare_operation(deployment_id, revision, operator_profile)
                cached = u.operations.replay(actor, row["project_id"], action, key, digest)
                if cached is not None:
                    return replay_view(row, cached)
                latest = u.serving_placements.latest(
                    actor.tenant_id, deployment_id, operator_profile
                )
                if (latest["id"] if latest else None) != (
                    placement_record["id"] if placement_record else None
                ):
                    raise Problem(
                        "UserServingPlacementChanged",
                        409,
                        "조회 중 실행 위치 승인 세대가 변경되었습니다.",
                    )
                if latest:
                    u.serving_placements.active(latest, u.credit_management.now())
                    if (
                        placement_catalog is None
                        or placement_catalog.placement_stamp(latest["profile"])
                        != latest["catalog_sha256"]
                    ):
                        raise Problem(
                            "UserServingPlacementCatalogChanged",
                            409,
                            "준비할 transport가 변경되었습니다.",
                        )
            else:
                actor = ServingDeployments.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, row["project_id"], "cancel", row["owner_id"])
            owner = u.identity.for_admission(actor.tenant_id, row["owner_id"])
            u.identity.authorize(owner, row["project_id"], "submit")
            bound = binding(values, row)
            execution = None
            if row["profile"] == "user-lws-v1":
                from gpu_platform.application.user_serving import current_intent

                draft, policy = current_intent(u, owner, row)
                if user_runtime is None:
                    raise Problem(
                        "UserServingPlacementRequired", 422, "운영자 실행 바인딩이 필요합니다."
                    )
                execution = {
                    "draft": draft.model_dump(mode="json"),
                    "policy": policy["policy"],
                    "runtime": user_runtime,
                    "gateway": user_gateway,
                }
            elif user_runtime is not None or user_gateway is not None:
                raise Problem(
                    "ServingBindingInvalid", 422, "시험 profile은 사용자 바인딩을 받지 않습니다."
                )
            u.credit_execution.lock(actor.tenant_id)
            if operator_profile is None:
                action = f"serving.prepare:{deployment_id}"
                digest = Service.digest(
                    {
                        "revision": revision,
                        "binding": bound,
                        **(
                            {
                                "user_runtime": user_runtime,
                                **(
                                    {"user_gateway": user_gateway}
                                    if user_gateway is not None
                                    else {}
                                ),
                            }
                            if execution
                            else {}
                        ),
                    }
                )
                replay = u.operations.replay(actor, row["project_id"], action, key, digest)
                if replay is not None:
                    return replay
            row = u.serving.get(actor, deployment_id, lock=True)
            if row["revision"] != revision:
                raise Problem("RevisionMismatch", 412, "배포 revision이 변경되었습니다.")
            if row["state"] != "Reserved":
                raise Problem("ServingNotReserved", 409, "미전송 예약 상태가 필요합니다.")
            if row["max_allocated_seconds"] > 870:
                raise Problem("ServingDurationUnsupported", 422, "현재 그룹은 최대870초입니다.")
            link = u.serving.reservation(row["id"])
            old = u.workloads.get(owner, link["workload_id"], lock=True)
            u.policy.lock_reservation(old["attempt_id"])
            if u.identity.workload_revoked(old):
                raise Problem("PermissionRevoked", 403, "예약 이후 권한이 철회되었습니다.")
            if link["expires_at"] <= u.credit_management.now():
                raise Problem("StartWindowExpired", 409, "예약 시작 창이 만료되었습니다.")
            if old["attempt_id"] != link["attempt_id"] or not u.serving.unissued(old):
                raise Problem(
                    "ServingReleaseUnverified", 409, "기존 예약의 미전송 증명이 필요합니다."
                )
            if execution is not None:
                from gpu_platform_contracts.workload_bindings import PlacementBinding

                checked_runtime = PlacementBinding.model_validate(execution["runtime"])
                u.serving_incidents.require_launch_allowed(checked_runtime.model_dump(mode="json"))
            # Both releases and replacement admission roll back if any later step fails.
            old = u.workloads.cancel(old["id"])
            u.policy.release(old["attempt_id"])
            u.credit_execution.sync(old, release=True)
            u.workloads.observe(old["id"], old["generation"], True)
            wid, _ = u.workloads.create(owner, old["spec"], coordinator="serving-lws")
            workload = u.workloads.get(owner, wid, lock=True)
            grant = reserve_resources(
                u,
                owner,
                workload,
                row["max_allocated_seconds"] * 1000,
                successor_id=row["id"] if execution is not None else None,
                replacing_attempt_id=old["attempt_id"] if execution is not None else None,
            )
            group = u.serving_groups.create(row, workload, bound, grant, execution=execution)
            if placement_record:
                u.serving_placements.bind(group, placement_record)
            response = public(
                {"group_id": group["id"], "deployment": draft_view(u.serving.get(actor, row["id"]))}
            )
            u.operations.remember(actor, row["project_id"], action, key, digest, response)
            u.operations.audit(
                actor,
                row["project_id"],
                "serving.group-prepared",
                row["id"],
                {
                    "group_id": str(group["id"]),
                    "dispatch_enabled": False,
                    **(
                        {
                            "placement_profile_id": str(operator_profile),
                            "placement_record_id": str(placement_record["id"])
                            if placement_record
                            else None,
                            "placement_generation": placement_record["generation"]
                            if placement_record
                            else None,
                            "placement_sha256": Service.digest(
                                {
                                    "binding": bound,
                                    "runtime": user_runtime,
                                    "gateway": user_gateway,
                                }
                            ),
                        }
                        if operator_profile is not None
                        else {}
                    ),
                },
            )
            u.commit()
            return response

    def get(self, credential, deployment_id, *, after=None, limit=50):
        with self.uow() as u:
            actor = ServingDeployments.actor(u, credential)
            row = u.serving.get(actor, deployment_id)
            u.identity.authorize(actor, row["project_id"], "view")
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            if after is None:
                resolved = u.serving_incidents.resolution(group["id"])
                return public(
                    {
                        **{k: v for k, v in group.items() if k != "compiled_manifest"},
                        "endpoint_ready": False,
                        "release_verified": group["state"] == "Settled",
                        "reservation_released": group["state"] in {"Stopped", "Settled"}
                        or resolved is not None,
                        **({"incident_resolution": resolved["body"]} if resolved else {}),
                    }
                )
            rows = u.serving_groups.events(group["id"], after, limit + 1)
            return public(
                {
                    "items": rows[:limit],
                    "next_after_position": rows[limit - 1]["position"]
                    if len(rows) > limit
                    else None,
                }
            )


class ServingGroupWorker:
    def __init__(self, uow, runtime, authority=None):
        self.uow, self.runtime = uow, runtime
        self.authority = authority or DisabledServingLaunch()
        self.next_delete_absence_check = 0.0

    def candidates(self):
        after = None
        while True:
            with self.uow() as u:
                rows = u.serving_groups.candidates(after=after)
            if not rows:
                return
            yield from rows
            after = (rows[-1]["created_at"], rows[-1]["id"])

    @staticmethod
    def lock(u, candidate):
        actor = Actor(candidate["tenant_id"], candidate["submitter_id"], "serving-worker")
        u.credit_execution.lock(actor.tenant_id)
        deployment = u.serving.get(actor, candidate["deployment_id"], lock=True)
        group = u.serving_groups.get(actor.tenant_id, deployment["id"], lock=True)
        w = u.workloads.get(actor, group["workload_id"], lock=True)
        return actor, deployment, group, w

    def eligible(self, group):
        return True

    def once(self):
        for candidate in self.candidates():
            with self.uow() as u:
                command = u.serving_groups.next_command(candidate["id"])
            if command is None:
                continue
            if command["action"] == "Create":
                if not self.eligible(candidate):
                    continue
                self.authority.check(candidate)  # Outside the DB transaction; default rejects.
            with self.uow() as u:
                revoked = False
                if command["action"] == "Create":
                    try:
                        owner = u.identity.for_admission(
                            candidate["tenant_id"], candidate["submitter_id"]
                        )
                        u.identity.authorize(owner, candidate["project_id"], "submit")
                    except Problem as error:
                        if error.code not in {"PermissionRevoked", "NotFound"}:
                            raise
                        revoked = True
                actor, deployment, group, w = self.lock(u, candidate)
                if command["action"] == "Create" and not revoked:
                    from gpu_platform.application.user_serving import user_intent_revoked

                    revoked = user_intent_revoked(
                        u, owner, deployment, group["binding"].get("user_runtime")
                    )
                current = u.serving_groups.next_command(group["id"])
                if current is None or current["id"] != command["id"]:
                    continue
                if command["action"] == "Create" and "user_runtime" in group["binding"]:
                    if u.serving_incidents.launch_quarantine(group["binding"]["user_runtime"])[
                        "blocked"
                    ]:
                        continue  # Never starve another group's owned Delete/cleanup command.
                if command["action"] == "Create" and (
                    revoked
                    or u.identity.workload_revoked(w)
                    or w["desired"] != "Run"
                    or group["start_before"] <= u.credit_management.now()
                ):
                    stop_group(
                        u,
                        actor,
                        deployment,
                        "PermissionRevoked"
                        if revoked or u.identity.workload_revoked(w)
                        else "StartWindowExpired",
                    )
                    u.commit()
                    return True
                issued = u.serving_groups.issue(command)
                if issued is None:
                    continue
                u.policy.lock_reservation(w["attempt_id"])
                exposure_unknown(u, w)  # An external effect may occur after this durable commit.
                if command["action"] == "Create":
                    u.serving_groups.transition(group, "CreateIssued", "ExecutionPending")
                u.serving_groups.event(
                    group["id"],
                    "CommandIssued",
                    {"command_id": str(issued["id"]), "action": issued["action"]},
                )
                u.commit()
            try:
                result = (
                    self.runtime.create(group)
                    if issued["action"] == "Create"
                    else self.runtime.delete(group)
                )
            except Exception:
                self.uncertain(candidate, issued, "RuntimeOutcomeUnknown")
                return True
            self.accept(candidate, issued, result)
            return True
        return False

    def uncertain(self, candidate, command, reason):
        with self.uow() as u:
            actor, deployment, group, w = self.lock(u, candidate)
            if command["group_id"] != group["id"]:
                raise Problem("ServingCommandMismatch", 409, "실행 명령의 그룹이 다릅니다.")
            if not u.serving_groups.complete(command, "Unknown"):
                return
            exposure_unknown(u, w)
            u.serving_groups.transition(group, "Unknown", "ExecutionUnknown")
            u.serving_groups.event(
                group["id"], "CommandUnknown", {"command_id": str(command["id"]), "reason": reason}
            )
            u.commit()

    def accept(self, candidate, command, result):
        # Create never retries. Delete receipts must match the current lease epoch.
        if not isinstance(result, dict) or set(result) != (
            {"lws_uid"} if command["action"] == "Create" else {"api_absent"}
        ):
            raise Problem("ServingReceiptInvalid", 409, "실행 응답 계약이 다릅니다.")
        if command["action"] == "Create":
            try:
                UUID(result["lws_uid"])
            except (ValueError, TypeError, AttributeError):
                raise Problem(
                    "ServingReceiptInvalid", 409, "정규 UUID 응답이 필요합니다."
                ) from None
        with self.uow() as u:
            actor, deployment, group, w = self.lock(u, candidate)
            if command["group_id"] != group["id"]:
                raise Problem("ServingCommandMismatch", 409, "실행 명령의 그룹이 다릅니다.")
            if command["action"] == "Create":
                uid = result["lws_uid"]
                if group["lws_uid"] is not None and str(group["lws_uid"]) != str(uid):
                    raise Problem("ServingUidChanged", 409, "동일 명령의 UID가 변경되었습니다.")
            if not u.serving_groups.complete(command, "Done"):
                return False
            if command["action"] == "Create":
                u.serving_groups.bind_uid(group, uid)
                if w["desired"] == "Cancel" or group["deadline"] <= u.credit_management.now():
                    group["lws_uid"] = uid
                    stop_group(u, actor, deployment)
                else:
                    # A receipt resolves object identity, never unmeasured allocation exposure.
                    u.serving_groups.transition(
                        group,
                        "Submitted",
                        "Submitted"
                        if deployment["state"] == "ExecutionPending"
                        else "ExecutionUnknown",
                    )
            else:
                if result["api_absent"] is not True:
                    raise Problem(
                        "ServingDeleteUnverified", 409, "객체 부재가 확인되지 않았습니다."
                    )
                u.serving_groups.transition(group, "ApiAbsent", "ExecutionUnknown")
            u.serving_groups.event(
                group["id"],
                "CommandReceipt",
                {
                    "command_id": str(command["id"]),
                    **{k: str(v) if k == "lws_uid" else v for k, v in result.items()},
                },
            )
            u.operations.audit(
                actor,
                group["project_id"],
                "serving.command-receipt",
                group["deployment_id"],
                {"command_id": str(command["id"]), "action": command["action"]},
            )
            u.commit()
        return True

    def observe(self, candidate):
        with self.uow() as u:
            group = u.serving_groups.get(candidate["tenant_id"], candidate["deployment_id"])
        if group["lws_uid"] is None or group["state"] in {"ApiAbsent", "Stopped", "Settled"}:
            raise Problem("ServingUidMissing", 409, "관측 가능한 실행 UID가 없습니다.")
        result = self.runtime.observe(group)
        if (
            not isinstance(result, dict)
            or set(result) != {"state", "pod_uids", "endpoint_ready", "lws_uid"}
            or result["state"] not in {"GroupReady", "Pending"}
            or result["endpoint_ready"] is not False
            or result["lws_uid"] != str(group["lws_uid"])
            or not isinstance(result["pod_uids"], list)
            or len(result["pod_uids"]) > 16
        ):
            raise Problem("ServingObservationInvalid", 409, "실행 객체 관측 계약이 다릅니다.")
        try:
            for uid in result["pod_uids"]:
                UUID(uid)
        except (ValueError, TypeError, AttributeError):
            raise Problem(
                "ServingObservationInvalid", 409, "Pod UID 관측이 유효하지 않습니다."
            ) from None
        with self.uow() as u:
            actor, deployment, current, w = self.lock(u, candidate)
            if current["lws_uid"] != group["lws_uid"] or current["state"] in {
                "Stopped",
                "ApiAbsent",
                "Settled",
            }:
                raise Problem("ServingObservationStale", 409, "실행 관측이 오래되었습니다.")
            previous = u.serving_groups.last_observation(group["id"])
            if (
                len(result["pod_uids"]) > 2
                or previous
                and result["pod_uids"]
                and set(result["pod_uids"]) - set(previous["pod_uids"])
            ):
                stop_group(u, actor, deployment)
            u.serving_groups.event(group["id"], "UidGraphObserved", result)
            u.commit()
        return result

    def reconcile(self):
        changed = 0
        observe_absence = getattr(self.runtime, "observe_delete_absence", None)
        current_time = monotonic()
        if current_time < self.next_delete_absence_check:
            observe_absence = None
        elif observe_absence is not None:
            self.next_delete_absence_check = current_time + 30
        for candidate in self.candidates():
            absence_check = None
            with self.uow() as u:
                revoked = False
                try:
                    owner = u.identity.for_admission(
                        candidate["tenant_id"], candidate["submitter_id"]
                    )
                    u.identity.authorize(owner, candidate["project_id"], "submit")
                except Problem as error:
                    if error.code not in {"PermissionRevoked", "NotFound"}:
                        raise
                    revoked = True
                actor, deployment, group, w = self.lock(u, candidate)
                now = u.credit_management.now()
                if not revoked:
                    from gpu_platform.application.user_serving import user_intent_revoked

                    revoked = user_intent_revoked(
                        u, owner, deployment, group["binding"].get("user_runtime")
                    )
                expired = u.serving_groups.expired_command(group["id"], now)
                if expired:
                    u.serving_groups.complete(expired, "Unknown")
                    exposure_unknown(u, w)
                    u.serving_groups.transition(group, "Unknown", "ExecutionUnknown")
                    u.serving_groups.event(
                        group["id"], "LeaseExpired", {"command_id": str(expired["id"])}
                    )
                    deployment = u.serving.get(actor, deployment["id"])
                    changed += 1
                if w["desired"] == "Cancel" and group["lws_uid"] is not None:
                    changed += int(u.serving_groups.retry_delete(group["id"], now))
                    if observe_absence is not None and group["state"] in {"Unknown", "Stopping"}:
                        absence_check = u.serving_groups.exhausted_delete(group["id"], now)
                due = (
                    group["start_before"]
                    if not u.serving_groups.issued(group["id"])
                    else group["deadline"]
                ) <= now
                if w["desired"] == "Run" and (revoked or u.identity.workload_revoked(w) or due):
                    stop_group(
                        u,
                        actor,
                        deployment,
                        "PermissionRevoked"
                        if revoked or u.identity.workload_revoked(w)
                        else "TimedOut",
                    )
                    changed += 1
                u.commit()
            if absence_check is not None and observe_absence is not None:
                try:
                    absent = observe_absence(group)
                except Exception:
                    continue  # Stay Unknown and check again on a later read-only pass.
                if absent is True:
                    changed += int(self.accept(candidate, absence_check, {"api_absent": True}))
        return changed
