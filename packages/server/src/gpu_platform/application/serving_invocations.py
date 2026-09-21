"""One durable send per caller key; external inference is never run inside a DB transaction."""

import re
from datetime import timedelta

from gpu_platform.application.credits import public
from gpu_platform.application.service import Service
from gpu_platform.application.serving import ServingDeployments
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import TOKEN_PREFIX, require_backend, select_backend
from gpu_platform.domain.serving_invocations import (
    CompletionBackend,
    CompletionInput,
    DisabledCompletionBackend,
    completion_output,
    validate_witness,
)


def invocation_view(row, now):
    result = {
        k: row[k]
        for k in (
            "id",
            "deployment_id",
            "group_id",
            "state",
            "deadline",
            "created_at",
            "completed_at",
            "response",
            "reason",
        )
    }
    if row["state"] == "Issued" and row["deadline"] <= now:
        result.update(state="Unknown", reason="ResponseDeadlineElapsed")
    if row.get("withdrawn_at") is not None:
        result.update(
            state="Withheld",
            response=None,
            reason="ResponseErased" if row.get("response_erased_at") else "CallerWithdrawn",
        )
    return public({**result, "automatic_resend_allowed": False})


class ServingInvocationService:
    def __init__(self, uow, backend: CompletionBackend | None = None, catalog=None):
        if backend is not None and catalog is not None:
            raise ValueError("choose a registered catalog or an explicit isolated test backend")
        self.uow = uow
        self.backend = backend or DisabledCompletionBackend()
        self.catalog = catalog

    @staticmethod
    def access(u, credential, deployment_id, *, lock=False):
        actor = (
            u.serving_backends.authenticate(credential, deployment_id, u.identity)
            if credential.startswith(TOKEN_PREFIX)
            else ServingDeployments.actor(u, credential)
        )
        row = u.serving.get(actor, deployment_id)
        u.identity.authorize(actor, row["project_id"], "submit")
        if lock:
            # Match the serving stop/worker lock order. Release before all backend I/O.
            u.credit_execution.lock(actor.tenant_id)
            row = u.serving.get(actor, deployment_id, lock=True)
            if credential.startswith(TOKEN_PREFIX):
                # Rotation uses this same guard. The credential may have changed while
                # waiting for it, so the pre-lock authentication is not sufficient.
                actor = u.serving_backends.authenticate(credential, deployment_id, u.identity)
        return actor, row

    @staticmethod
    def live(u, actor, deployment, group):
        if deployment["profile"] == "user-lws-v1":
            raise Problem(
                "UserServingGatewayNotAccepted",
                409,
                "사용자 추론 protocol과 인증된 gateway 수용이 필요합니다.",
            )
        owner = u.identity.for_admission(actor.tenant_id, deployment["owner_id"])
        u.identity.authorize(owner, deployment["project_id"], "submit")
        workload = u.workloads.get(owner, group["workload_id"])
        if (
            deployment["state"] != "Submitted"
            or group["state"] != "Submitted"
            or group["lws_uid"] is None
            or workload["desired"] != "Run"
            or u.identity.workload_revoked(workload)
            or group["deadline"] <= u.credit_management.now()
        ):
            raise Problem("ServingNotInvocable", 409, "현재 호출 가능한 실행 그룹이 없습니다.")

    @staticmethod
    def replay(u, actor, deployment_id, key, digest):
        row = u.serving_invocations.by_key(actor, deployment_id, key)
        if row is not None:
            if row["request_digest"] != digest:
                raise Problem("IdempotencyConflict", 409, "같은 key의 추론 입력이 다릅니다.")
            return invocation_view(row, u.credit_management.now())
        return None

    def get(self, credential, deployment_id, invocation_id):
        with self.uow() as u:
            actor, _ = self.access(u, credential, deployment_id)
            row = u.serving_invocations.get(actor, deployment_id, invocation_id)
            if row["engine_witness"].get("contract") == "user-serving-json-witness-v1":
                raise Problem("NotFound", 404, "사용자 추론 요청 전용 경로를 사용하세요.")
            return invocation_view(row, u.credit_management.now())

    def complete(self, credential, deployment_id, values, key):
        body = CompletionInput.model_validate(values).model_dump()
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", key):
            raise Problem("InvalidIdempotencyKey", 400, "유효한 추론 요청 key가 필요합니다.")
        digest = Service.digest(body)
        with self.uow() as u:
            actor, deployment = self.access(u, credential, deployment_id)
            replay = self.replay(u, actor, deployment_id, key, digest)
            if replay is not None:
                return replay
            group = u.serving_groups.get(actor.tenant_id, deployment_id)
            self.live(u, actor, deployment, group)
            registration, backend = select_backend(
                u.serving_backends, self.catalog, group, self.backend
            )
            if u.serving_invocations.busy(group["id"]):
                raise Problem(
                    "ServingInvocationUnresolved", 409, "진행 중 또는 미확정 요청이 있습니다."
                )
        witness = backend.witness(group)
        with self.uow() as u:
            actor, deployment = self.access(u, credential, deployment_id, lock=True)
            group = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
            replay = self.replay(u, actor, deployment_id, key, digest)
            if replay is not None:
                return replay
            self.live(u, actor, deployment, group)
            require_backend(u.serving_backends, self.catalog, group, registration)
            now = u.credit_management.now()
            witness = validate_witness(witness, group, now)
            if u.serving_invocations.busy(group["id"]):
                raise Problem(
                    "ServingInvocationUnresolved", 409, "진행 중 또는 미확정 요청이 있습니다."
                )
            deadline = min(group["deadline"], now + timedelta(seconds=30))
            row = u.serving_invocations.issue(actor, group, key, digest, witness, deadline, now)
            if registration is not None:
                u.serving_backends.bind(row["id"], registration["id"])
            u.operations.audit(
                actor,
                group["project_id"],
                "serving.invocation-issued",
                row["id"],
                {"group_id": str(group["id"])},
            )
            u.commit()

        try:
            output = completion_output(
                backend.complete(group, str(row["id"]), body, deadline), body["max_tokens"]
            )
            after = backend.witness(group)
        except Exception:
            # Do not retain upstream exception text, prompts, tokens, or raw engine responses.
            return self.failed(credential, deployment_id, row, "Unknown", "RuntimeOutcomeUnknown")

        try:
            with self.uow() as u:
                actor, deployment = self.access(u, credential, deployment_id, lock=True)
                current = u.serving_groups.get(actor.tenant_id, deployment_id, lock=True)
                self.live(u, actor, deployment, current)
                require_backend(u.serving_backends, self.catalog, current, registration)
                now = u.credit_management.now()
                after = validate_witness(after, current, now)
                if now >= deadline or any(
                    after[k] != witness[k] for k in ("group_id", "lws_uid", "pod_uids", "model")
                ):
                    raise Problem(
                        "ServingInvocationChanged",
                        409,
                        "호출 중 실행 신원 또는 기한이 변경되었습니다.",
                    )
                final = u.serving_invocations.finish(row["id"], "Succeeded", response=output)
                if final is None:
                    raise Problem(
                        "ServingInvocationChanged", 409, "추론 요청 결과가 이미 확정됐습니다."
                    )
                u.operations.audit(
                    actor,
                    current["project_id"],
                    "serving.invocation-succeeded",
                    row["id"],
                    {"group_id": str(current["id"])},
                )
                u.commit()
                return invocation_view(final, now)
        except Problem as error:
            self.failed(
                credential,
                deployment_id,
                row,
                "Withheld",
                "CurrentAuthorizationOrEngineChanged",
                read_result=False,
            )
            raise error

    def failed(self, credential, deployment_id, row, state, reason, *, read_result=True):
        with self.uow() as u:
            # Only the durable intent id created by this call can be finalized here.
            u.serving_invocations.finish(row["id"], state, reason=reason)
            u.commit()
        if read_result:
            return self.get(credential, deployment_id, row["id"])
        return None
