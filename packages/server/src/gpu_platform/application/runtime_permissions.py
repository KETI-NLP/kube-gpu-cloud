"""Current policy reads and explicit immutable operating history retention.

No native execution grant or settlement decision is issued by these endpoints.
"""

from copy import deepcopy
from uuid import UUID

from gpu_platform_contracts.runtime_program import program_intent_sha256
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_member_preparation as member_preparation
from gpu_platform_evidence import runtime_member_resolution as resolution
from gpu_platform_evidence import runtime_operating_review as operating_review
from gpu_platform_evidence import runtime_permissions as contract
from gpu_platform_evidence import runtime_program_preparation as preparation
from gpu_platform_evidence import runtime_sandbox_preparation as sandbox_preparation
from gpu_platform_evidence import runtime_settlement_receipt as settlement_receipt

from gpu_platform.application.user_serving import current_intent
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem


def check(value):
    if not value:
        raise Problem("RuntimePermissionChanged", 409, "원래 실행 주체와 현재 정책을 확인하세요.")


class RuntimePermissionService:
    def __init__(self, uow):
        self.uow = uow

    def inspect(self, credential, values):
        return self._inspect(credential, values, program_read=False)

    def prepare_program(self, credential, values):
        return self._inspect(credential, values, program_read=True)

    def prepare_member(self, credential, values):
        return self._inspect(credential, values, program_read=False, member_read=True)

    def settlement_receipt(self, credential, values):
        return self._inspect(credential, values, program_read=False, settlement_read=True)

    def retain_operating(self, credential, values):
        return self._inspect(credential, values, program_read=False, operating_read=True)

    def _inspect(
        self,
        credential,
        values,
        *,
        program_read,
        member_read=False,
        settlement_read=False,
        operating_read=False,
    ):
        operating_query = values if operating_read else None
        if operating_read:
            try:
                operating_review.request(values)
            except (ValueError, TypeError, KeyError):
                raise Problem(
                    "OperatingReviewInvalid", 422, "원래 운영 기록 계약과 다릅니다."
                ) from None
            values = {
                "profile": contract.PROFILE,
                "nonce": values["nonce"],
                "reference": values["reference"],
                "operation": "device-allow" if values["phase"] == "NewAdmission" else "state",
                "phase": values["phase"],
            }
        receipt_query = values if settlement_read else None
        if settlement_read:
            try:
                settlement_receipt.request(values)
            except (ValueError, TypeError, KeyError):
                raise Problem(
                    "RuntimeSettlementReceiptInvalid", 422, "정산 수용 조회 계약과 다릅니다."
                ) from None
            values = {
                "profile": contract.PROFILE,
                "nonce": values["nonce"],
                "reference": values["reference"],
                "operation": "state",
                "phase": "Owned",
            }
        resolve_query = (
            values if member_read and values.get("profile") == resolution.PROFILE else None
        )
        sandbox_execution = (
            not member_read
            and not program_read
            and values.get("profile") == contract.SANDBOX_PROFILE
        )
        sandbox_read = (
            member_read
            and values.get("profile") in {sandbox_preparation.PROFILE, resolution.PROFILE}
        ) or sandbox_execution
        member_contract = sandbox_preparation if sandbox_read else member_preparation
        try:
            (
                resolution
                if resolve_query
                else member_contract
                if member_read
                else preparation
                if program_read
                else contract
            ).request(values)
        except (ValueError, TypeError, KeyError):
            raise Problem(
                "RuntimePermissionInvalid", 422, "실행 권한 조회 계약과 다릅니다."
            ) from None
        ref = values["reference"]
        with self.uow() as u:
            if settlement_read:
                u.credit_management.read_snapshot()
            actor = UserWorkloadService.actor(u, credential, exclusive=True)
            u.identity.require_admin(actor)
            original = u.serving_groups.by_id(UUID(ref["group_id"]))
            if original is None or original["tenant_id"] != actor.tenant_id:
                raise Problem("NotFound", 404, "접근 가능한 실행 주체가 없습니다.")
            u.identity.authorize(
                actor,
                original["project_id"],
                "cancel",
                u.serving.get(actor, original["deployment_id"])["owner_id"],
            )
            # Same lock order as serving mutations. No transaction is held over
            # node/native I/O; this is a point-in-time read, not distributed fence.
            u.credit_execution.lock(actor.tenant_id)
            deployment = u.serving.get(actor, original["deployment_id"], lock=True)
            group = u.serving_groups.get(actor.tenant_id, deployment["id"], lock=True)
            w = u.workloads.get(actor, group["workload_id"], lock=True)
            check(str(group["id"]) == ref["group_id"] and deployment["profile"] == "user-lws-v1")
            # Incident intake is immutable. Neither restored user policy nor
            # caller-selected Owned phase can revive launches on its nodes.
            # Keep original cleanup/observation reads; do not masquerade this
            # CENTRAL refusal as a positive native termination/release fact.
            if values["operation"] not in {
                "state",
                "terminate",
                "kill",
                "delete",
                "device-deny",
                "deadline-stop-anchor",
                "deadline-stop-timer",
                "deadline-stop-helper",
            }:
                u.serving_incidents.require_launch_allowed(group["binding"]["user_runtime"])
            try:
                b = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
                check(len(b.nodes) == 2 and b.queue is not None)
                assert b.queue is not None  # narrowed after the explicit runtime check above
                if resolve_query is not None:
                    # Read actual admitted values under the SAME current group,
                    # workload, Credit and reservation locks. Caller supplies
                    # observed Pod/boot selectors, NOT their authority proof.
                    target = {
                        "profile": sandbox_preparation.TARGET_PROFILE,
                        "binding": b.model_dump(mode="json"),
                        "group_id": str(group["id"]),
                        "generation": w["generation"],
                        "rank": ref["rank"],
                        "boot_id": ref["boot_id"],
                        "pod_uid": ref["pod_uid"],
                        "start_before": contract.timestamp(
                            group["start_before"].isoformat()
                        ).isoformat(),
                    }
                    values = resolution.bound_query(resolve_query, target)
                    ref = values["reference"]
                check(ref["binding_sha256"] == digest(b.model_dump(mode="json")))
                check(ref["attempt_id"] == str(group["attempt_id"]) == str(b.attempt_id))
                check(ref["cluster_uid"] == str(b.cluster_uid) == group["binding"]["cluster_uid"])
                check(
                    group["binding"]["namespace"] == b.namespace.name
                    and group["binding"]["namespace_uid"] == str(b.namespace.uid)
                    and group["binding"]["scope_id"] == str(b.scope_id)
                    and group["binding"]["queue"] == b.queue.name
                    and group["binding"]["queue_uid"] == str(b.queue.uid)
                )
                node = b.nodes[ref["rank"]]
                check(ref["node_uid"] == str(node.uid))
                check(
                    group["binding"]["ranks"]
                    == [
                        {
                            "node_name": n.name,
                            "node_uid": str(n.uid),
                            "architecture": n.architecture,
                        }
                        for n in b.nodes
                    ]
                )
                check(contract.timestamp(ref["start_before"]) == group["start_before"])
                check(contract.timestamp(ref["deadline"]) == group["deadline"] == b.deadline)
                target_body = {
                    "binding": b.model_dump(mode="json"),
                    **{
                        name: ref[name]
                        for name in (
                            ("group_id", "generation", "rank", "boot_id", "pod_uid")
                            if sandbox_read
                            else (
                                "group_id",
                                "allocation_id",
                                "generation",
                                "rank",
                                "boot_id",
                                "pod_uid",
                                "container_id",
                                "spec_sha256",
                                "allocation_sha256",
                            )
                        )
                    },
                    "start_before": contract.timestamp(ref["start_before"]).isoformat(),
                }
                if sandbox_read:
                    target_body["profile"] = sandbox_preparation.TARGET_PROFILE
                    check(b.runtime_class is not None)
                if "allocation_binding_profile" in ref:
                    target_body["allocation_binding_profile"] = ref["allocation_binding_profile"]
                if sandbox_execution:
                    check(digest(target_body) == ref["member_sha256"])
                    execution_body = {
                        "profile": contract.SANDBOX_EXECUTION_PROFILE,
                        "member": target_body,
                        **{
                            k: ref[k]
                            for k in (
                                "receipt_sha256",
                                "container_id",
                                "spec_sha256",
                                "policy_sha256",
                            )
                        },
                    }
                    check(digest(execution_body) == ref["target_sha256"])
                else:
                    check(digest(target_body) == ref["target_sha256"])
                check(ref["generation"] <= w["generation"])
            except (ValueError, TypeError, KeyError, IndexError):
                raise Problem(
                    "RuntimePermissionChanged", 409, "원래 실행 바인딩과 다릅니다."
                ) from None
            now = u.credit_management.now()
            if "program_intent_sha256" in ref:
                # Bind image/argv/literal env/resources AND serving options to
                # the original immutable user intent, including owned cleanup.
                # No Secret material or OCI/rootfs proof crosses this endpoint.
                intent = u.serving.user_intent(deployment["id"])
                check(intent is not None)
                check(
                    ref["program_intent_sha256"]
                    == program_intent_sha256(intent["draft"], b, ref["rank"])
                )
                check(ref["program_options_sha256"] == deployment["plan"]["options_sha256"])
            if settlement_read:
                assert receipt_query is not None
                try:
                    args = (group, UUID(receipt_query["settlement_id"]), ref)
                    snapshot, allocation = (
                        u.serving_metering.current_receipt(*args, operating=True)
                        if receipt_query["profile"] == settlement_receipt.OPERATING_PROFILE
                        else u.serving_metering.current_receipt(*args)
                    )
                    result = {
                        "profile": receipt_query["profile"],
                        "request_sha256": digest(receipt_query),
                        "target_sha256": ref["target_sha256"],
                        "custody_sha256": ref["custody_sha256"],
                        "observed_at": snapshot["database_snapshot_at"],
                        "permission_current": True,
                        "ownership_current": True,
                        "central_settlement_approved": True,
                        "snapshot": snapshot,
                        "snapshot_sha256": digest(snapshot),
                        "allocation": allocation,
                        **contract.CEILING,
                    }
                    settlement_receipt.response(result, receipt_query)
                except (ValueError, TypeError, KeyError, StopIteration):
                    raise Problem(
                        "RuntimeSettlementReceiptUnavailable",
                        409,
                        "현재 원래 정산 수용을 검증할 수 없습니다.",
                    ) from None
                return result  # No commit, history, accounting or native claim write.
            if values["phase"] == "NewAdmission":
                check(w["desired"] == "Run" and ref["generation"] == w["generation"])
                check(group["state"] == "Submitted" and group["lws_uid"] is not None)
                check(now < group["start_before"] and now < group["deadline"])
                owner = u.identity.for_admission(actor.tenant_id, deployment["owner_id"])
                u.identity.authorize(owner, group["project_id"], "submit")
                check(not u.identity.workload_revoked(w))
                draft, policy = current_intent(u, owner, deployment)
                check(policy["policy_sha256"] == b.policy_sha256)
                reservation = u.policy.lock_reservation(group["attempt_id"])
                check(reservation is not None and reservation["state"] != "Released")
                check(w["credit_enforced"] and u.credit_execution.mode(actor.tenant_id)["enabled"])
            if operating_read:
                assert operating_query is not None
                try:
                    state = u.serving_metering.retain_operating_history(
                        u, actor, group, operating_query
                    )
                    result = {
                        "profile": operating_review.PROFILE,
                        "request_sha256": digest(operating_query),
                        "target_sha256": ref["target_sha256"],
                        "custody_sha256": ref["custody_sha256"],
                        "observed_at": now.isoformat(),
                        "mode": operating_query["mode"],
                        "journal_sha256": digest(operating_query["journal"]),
                        "head_hash": state["head"],
                        "sequence": state["sequence"],
                        "original_history_retained": True,
                        "permission_current": True,
                        "ownership_current": True,
                        **contract.CEILING,
                    }
                    operating_review.response(result, operating_query)
                except (ValueError, TypeError, KeyError, IndexError):
                    raise Problem(
                        "OperatingReviewInvalid", 409, "원래 운영 기록을 검증할 수 없습니다."
                    ) from None
                u.commit()
                return result  # Immutable retention only; no settlement/reservation/claim change.
            if member_read:
                # Original approved LWS UID/rank template exists before task
                # Create. Requiring Ready/containerID here would be circular.
                # Same actor/locks/current intent/reservation/Credit checks above.
                try:
                    manifest = deepcopy(group["compiled_manifest"])
                    original_sha = manifest["metadata"]["annotations"].pop(
                        "gpu-platform.dev/manifest-sha256"
                    )
                    check(digest(manifest) == original_sha)
                    check(manifest["metadata"]["namespace"] == b.namespace.name)
                    layout = manifest["spec"]["leaderWorkerTemplate"]
                    check(layout["size"] == 2)
                    template_name = "leaderTemplate" if ref["rank"] == 0 else "workerTemplate"
                    template = layout[template_name]
                    expected_runtime = b.runtime_class.object.name if b.runtime_class else None
                    check(template["spec"].get("runtimeClassName") == expected_runtime)
                except (ValueError, TypeError, KeyError):
                    raise Problem(
                        "RuntimePermissionChanged", 409, "원래 컴파일된 실행 자료와 다릅니다."
                    ) from None
                member = {
                    "group_id": str(group["id"]),
                    "lws_uid": str(group["lws_uid"]),
                    "namespace": b.namespace.model_dump(mode="json"),
                    "node": b.nodes[ref["rank"]].model_dump(mode="json"),
                    "runtime_class": b.runtime_class.model_dump(mode="json")
                    if b.runtime_class
                    else None,
                    "template": template,
                    "template_sha256": digest(template),
                }
                result = {
                    "profile": member_contract.PROFILE,
                    "request_sha256": digest(values),
                    "target_sha256": ref["target_sha256"],
                    "binding_sha256": ref["binding_sha256"],
                    "deployment_id": str(deployment["id"]),
                    "observed_at": now.isoformat(),
                    "member": member,
                    "permission_current": True,
                    "ownership_current": True,
                    **contract.CEILING,
                }
                member_contract.response(result, values)
                if resolve_query is not None:
                    result.update(
                        profile=resolution.PROFILE,
                        request_sha256=digest(resolve_query),
                        target=target,
                    )
                    resolution.response(result, resolve_query)
                return result  # No enrollment, commit/audit/history/accounting write.
            if program_read:
                # SAME actor, group locks, original user admission/plan/policy,
                # not an independent reader that skips revoked user authority.
                # Custody/spec do not exist yet: no fake custody digest or grant.
                result = {
                    "profile": preparation.PROFILE,
                    "request_sha256": digest(values),
                    "target_sha256": ref["target_sha256"],
                    "deployment_id": str(deployment["id"]),
                    "observed_at": now.isoformat(),
                    "draft": draft.model_dump(mode="json"),
                    "program_intent_sha256": program_intent_sha256(draft, b, ref["rank"]),
                    "program_options_sha256": deployment["plan"]["options_sha256"],
                    "permission_current": True,
                    "ownership_current": True,
                    **contract.CEILING,
                }
                preparation.response(result, values)
                return result  # no commit/audit/history or accounting writes
            result = {
                "profile": values["profile"],
                "request_sha256": digest(values),
                "target_sha256": ref["target_sha256"],
                "custody_sha256": ref["custody_sha256"],
                "observed_at": now.isoformat(),
                "permission_current": True,
                "ownership_current": True,
                **contract.CEILING,
            }
            contract.response(result, values)
            return result  # no commit, audit, grant, history or accounting mutation
