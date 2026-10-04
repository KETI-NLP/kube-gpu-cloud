"""Stable approved user-program reference; no image unpack or runtime authority."""

import hashlib

from gpu_platform_contracts.planning import canonical, revision_document
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_contracts.workload_bindings import WorkloadBinding


def program_intent_sha256(draft, binding, rank):
    d = UserServingDraft.model_validate(draft)
    b = WorkloadBinding.model_validate(binding)
    if type(rank) is not int or rank not in {0, 1} or len(b.nodes) != 2:
        raise ValueError("RuntimeUserProgramRejected")
    body = d.model_dump(mode="json")
    body["spec"] = revision_document(d.spec)
    return hashlib.sha256(
        canonical(
            {
                "profile": "runtime-user-lws-intent/v1",
                "draft": body,
                "binding": b.model_dump(mode="json"),
                "rank": rank,
            }
        )
    ).hexdigest()
