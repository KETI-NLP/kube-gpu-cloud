"""Accept independent termination testimony; preserve original outcome and all GPU accounting."""

from datetime import datetime

from gpu_platform_evidence import canonical, digest

from gpu_platform.application.credits import public
from gpu_platform.application.serving import ServingDeployments
from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.invocation_recovery import (
    ZERO,
    TerminationAuthority,
    TerminationEnvelope,
    recovery_context,
)
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import TOKEN_PREFIX


def view(invocation, backend, receipt):
    return public(
        {
            "invocation_id": invocation["id"],
            "deployment_id": invocation["deployment_id"],
            "group_id": invocation["group_id"],
            "stored_state": invocation["state"],
            "backend_id": backend["id"] if backend else None,
            "context_sha256": recovery_context(invocation, backend) if backend else None,
            "termination_verified": receipt is not None,
            "group_blocked_by_invocation": invocation["state"] != "Succeeded" and receipt is None,
            "receipt": {
                **{
                    k: receipt[k]
                    for k in ("source_id", "epoch", "sequence", "body_sha256", "created_at")
                },
                **{
                    k: receipt["envelope"]["body"][k]
                    for k in ("outcome", "terminal_at", "fence_id")
                },
            }
            if receipt
            else None,
            "automatic_resend_allowed": False,
            "allocation_release_verified": False,
        }
    )


class InvocationRecoveryService:
    def __init__(self, uow, verifier=None):
        self.uow, self.verifier = uow, verifier

    def verify(self, envelope, row, backend, now):
        try:
            return TerminationAuthority.model_validate(
                self.verifier.verify(envelope, row, backend, now)
            ).model_dump(mode="json")
        except Exception:
            raise Problem(
                "InvocationTerminationUnverified", 503, "현재 독립 종료 관측기와 증거가 필요합니다."
            ) from None

    def get(self, credential, deployment_id, invocation_id):
        with self.uow() as u:
            if credential.startswith(TOKEN_PREFIX):
                actor, _ = ServingInvocationService.access(u, credential, deployment_id)
            else:
                actor = ServingDeployments.actor(u, credential)
                row = u.serving.get(actor, deployment_id)
                if not actor.policy_admin:
                    u.identity.authorize(actor, row["project_id"], "submit")
            row = u.invocation_recovery.request(
                actor, deployment_id, invocation_id, admin=not credential.startswith(TOKEN_PREFIX)
            )
            return view(
                row,
                u.invocation_recovery.backend(row["id"]),
                u.invocation_recovery.receipt(row["id"]),
            )

    def accept(self, credential, deployment_id, invocation_id, envelope, key):
        try:
            if len(canonical(envelope)) > 16384:
                raise ValueError("oversized envelope")
            TerminationEnvelope.model_validate(envelope)
            envelope_hash, body_hash = digest(envelope), digest(envelope["body"])
        except Exception:
            raise Problem(
                "InvalidTerminationEvidence", 422, "유한 크기의 종료 증거가 필요합니다."
            ) from None
        with self.uow() as u:
            actor, deployment = ServingBackendService.admin(u, credential, deployment_id)
            row = u.invocation_recovery.request(
                actor, deployment_id, invocation_id, lock=True, admin=True
            )
            backend = u.invocation_recovery.backend(row["id"])
            action = f"serving.invocation-termination:{invocation_id}"
            u.operations.replay(actor, deployment["project_id"], action, key, envelope_hash)
            receipt = u.invocation_recovery.receipt(row["id"])
            if receipt is not None:
                if receipt["envelope_sha256"] != envelope_hash:
                    raise Problem(
                        "InvocationTerminationConflict",
                        409,
                        "이미 다른 종료 증거가 수용되었습니다.",
                    )
                u.operations.remember(
                    actor,
                    deployment["project_id"],
                    action,
                    key,
                    envelope_hash,
                    {"invocation_id": str(row["id"])},
                )
                u.commit()
                return view(row, backend, receipt)
            if self.verifier is None or backend is None:
                raise Problem(
                    "InvocationRecoveryUnavailable", 503, "수용된 독립 요청 종료 관측기가 없습니다."
                )
            now = u.credit_management.now()
            if row["state"] == "Succeeded" or (row["state"] == "Issued" and now < row["deadline"]):
                raise Problem(
                    "InvocationNotRecoverable", 409, "미확정 또는 만료된 요청만 복구할 수 있습니다."
                )
            # This trusted port performs local verification only; no engine I/O inside locks.
            authority = self.verify(envelope, row, backend, now)
            body = envelope["body"]
            if u.invocation_recovery.fence_used(body):
                raise Problem("InvocationFenceReused", 409, "다른 요청에 사용된 fence 증거입니다.")
            previous = u.invocation_recovery.previous(body)
            if (
                body["sequence"] != (previous["sequence"] + 1 if previous else 1)
                or body["previous_sha256"] != (previous["body_sha256"] if previous else ZERO)
                or (
                    previous
                    and (
                        authority != previous["authority"]
                        or datetime.fromisoformat(body["observed_at"])
                        < datetime.fromisoformat(previous["envelope"]["body"]["observed_at"])
                    )
                )
            ):
                raise Problem(
                    "InvocationTerminationChainChanged",
                    409,
                    "종료 증거의 현재 epoch·순서·이전 hash를 확인해야 합니다.",
                )
            if row["state"] == "Issued":
                row = u.serving_invocations.finish(
                    row["id"], "Unknown", reason="ResponseDeadlineElapsed"
                )
            receipt = u.invocation_recovery.insert(
                actor, row, envelope, authority, body_hash, envelope_hash
            )
            u.operations.audit(
                actor,
                deployment["project_id"],
                "serving.invocation-termination-accepted",
                row["id"],
                {"body_sha256": body_hash},
            )
            u.operations.remember(
                actor,
                deployment["project_id"],
                action,
                key,
                envelope_hash,
                {"invocation_id": str(row["id"])},
            )
            if self.verify(envelope, row, backend, u.credit_management.now()) != authority:
                raise Problem(
                    "InvocationTerminationUnverified", 503, "수용 중 관측기 권한이 변경되었습니다."
                )
            u.commit()
            return view(row, backend, receipt)
