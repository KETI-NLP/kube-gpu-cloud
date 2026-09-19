"""Local signature adapter for an independently accepted authority supplied by trusted code.

current() MUST be side-effect-free/local and return the currently accepted authority (or
raise on revocation). It must not accept an API caller's key, boolean or file hash as proof
of capability. The default server has no such provider. Runtime lookup/cancel is NOT added.
"""

from datetime import timedelta

from gpu_platform_evidence import digest
from gpu_platform_evidence.invocation_termination import verify

from gpu_platform.domain.invocation_recovery import (
    TerminationAuthority,
    TerminationEnvelope,
    recovery_context,
)
from gpu_platform.domain.models import Problem


class SignedTerminationVerifier:
    def __init__(self, current):
        if not callable(current):
            raise ValueError("independently accepted authority provider required")
        self.current = current

    def verify(self, envelope, invocation, backend, now):
        try:
            value = TerminationEnvelope.model_validate(envelope)
            authority = TerminationAuthority.model_validate(self.current())
            body = value.body
            if (
                str(authority.tenant_id) != str(invocation["tenant_id"])
                or str(authority.backend_id) != str(backend["id"])
                or authority.backend_descriptor_sha256 != digest(backend["descriptor"])
                or authority.valid_until <= now
                or body.source_id != authority.source_id
                or body.epoch != authority.epoch
                or str(body.backend_id) != str(backend["id"])
                or str(body.invocation_id) != str(invocation["id"])
                or str(body.group_id) != str(invocation["group_id"])
                or body.context_sha256 != recovery_context(invocation, backend)
                or str(body.credential_epoch) != backend["descriptor"]["credential_epoch"]
                or sorted(map(str, body.pod_uids))
                != sorted(invocation["engine_witness"]["pod_uids"])
                or not invocation["created_at"] <= body.terminal_at <= body.observed_at <= now
                or now - body.observed_at > timedelta(seconds=60)
            ):
                raise ValueError("termination authority or request binding changed")
            # The transport must preserve signed strings/UUID spelling: verify the original JSON.
            verify(authority.public_key, envelope["body"], value.signature)
            return authority.model_dump(mode="json")
        except Exception:
            raise Problem(
                "InvocationTerminationUnverified",
                503,
                "독립 요청 종료·재실행 차단 증거를 확인할 수 없습니다.",
            ) from None
