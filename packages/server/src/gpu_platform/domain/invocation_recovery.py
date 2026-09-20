"""Independent durable per-request fence testimony. Never proves GPU allocation release."""

from datetime import UTC

from gpu_platform_contracts.invocation_recovery import TerminationAuthority as TerminationAuthority
from gpu_platform_contracts.invocation_recovery import TerminationBody as TerminationBody
from gpu_platform_contracts.invocation_recovery import TerminationEnvelope as TerminationEnvelope
from gpu_platform_evidence import digest

ZERO = "0" * 64


def recovery_context(invocation, backend):
    return digest(
        {
            "invocation_id": str(invocation["id"]),
            "tenant_id": str(invocation["tenant_id"]),
            "deployment_id": str(invocation["deployment_id"]),
            "group_id": str(invocation["group_id"]),
            "request_digest": invocation["request_digest"],
            "created_at": invocation["created_at"].astimezone(UTC).isoformat(),
            "deadline": invocation["deadline"].astimezone(UTC).isoformat(),
            "engine_witness": invocation["engine_witness"],
            "backend_id": str(backend["id"]),
            "backend_descriptor": backend["descriptor"],
        }
    )
