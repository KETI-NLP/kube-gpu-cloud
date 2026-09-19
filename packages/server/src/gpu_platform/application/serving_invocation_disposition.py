"""Caller-owned withdrawal and explicit output erasure; neither resolves runtime uncertainty."""

from gpu_platform.application.credits import public
from gpu_platform.application.serving_invocations import ServingInvocationService


def disposition_view(row):
    return public(
        {
            "invocation_id": row["id"],
            "deployment_id": row["deployment_id"],
            "stored_state": row["state"],
            "withdrawn_at": row["withdrawn_at"],
            "response_erased_at": row["response_erased_at"],
            "response_sha256": row["erased_response_sha256"],
            "output_retained": row["response"] is not None,
            "output_deliverable": row["response"] is not None and row["withdrawn_at"] is None,
            "group_blocked_by_invocation": row["state"] != "Succeeded"
            and row.get("terminated_invocation_id") is None,
            "automatic_resend_allowed": False,
            "engine_cancellation_verified": False,
            "allocation_release_verified": False,
            "retention_policy": "caller-managed-v1",
        }
    )


class ServingInvocationDisposition:
    def __init__(self, uow):
        self.uow = uow

    def get(self, credential, deployment_id, invocation_id):
        with self.uow() as u:
            actor, _ = ServingInvocationService.access(u, credential, deployment_id)
            return disposition_view(u.serving_invocations.get(actor, deployment_id, invocation_id))

    def change(self, credential, deployment_id, invocation_id, *, erase=False):
        with self.uow() as u:
            actor, deployment = ServingInvocationService.access(
                u, credential, deployment_id, lock=True
            )
            # Use the deployment lock shared by result finalization, plus a row lock. A retry
            # after an acknowledged or lost commit only reads the immutable disposition.
            row = u.serving_invocations.get(actor, deployment_id, invocation_id, lock=True)
            if row["withdrawn_at"] is None:
                u.serving_invocations.withdraw(actor, row["id"])
                u.operations.audit(
                    actor, deployment["project_id"], "serving.invocation-withdrawn", row["id"], {}
                )
            if erase and row["response"] is not None:
                u.serving_invocations.erase(actor, row["id"])
                u.operations.audit(
                    actor,
                    deployment["project_id"],
                    "serving.invocation-output-erased",
                    row["id"],
                    {},
                )
            result = disposition_view(
                u.serving_invocations.get(actor, deployment_id, invocation_id)
            )
            u.commit()
            return result
