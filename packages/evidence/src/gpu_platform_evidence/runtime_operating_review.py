"""Central retention of ORIGINAL operating journal bytes, never settlement authority.

The operator authenticates the prospective signer before any original GPU grant.
Later signed history must extend that exact prefix, not merely name its hash.
Replay validates relationships, NOT a remote kernel or independent backing proof.
"""

from cryptography.exceptions import InvalidSignature

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_permissions as permissions
from gpu_platform_evidence.node_observation import require, shape, uuid
from gpu_platform_evidence.runtime_allocation import INTENT

PROFILE = "gpu-platform-runtime-operating-review/v1"
PATH = "/internal/v1/runtime-operating-review:retain"
MAX_BYTES = dispatch.MAX_BYTES


def request(value):
    shape(value, "profile nonce reference mode phase journal")
    require(value["profile"] == PROFILE)
    uuid(value["nonce"])
    permissions.reference(value["reference"])
    require(value["reference"].get("allocation_binding_profile") == INTENT)
    require(value["mode"] in {"pin", "return"})
    require(value["phase"] in {"NewAdmission", "Owned"})
    require(value["mode"] == "pin" or value["phase"] == "Owned")
    require(len(canonical(value)) <= MAX_BYTES)
    return value


def replay(query):
    request(query)
    journal, ref = query["journal"], query["reference"]
    shape(journal, "schema_version scope journal_key records")
    scope = journal["scope"]
    require(
        all(
            scope[k] == ref[k]
            for k in ("target_sha256", "custody_sha256", "cluster_uid", "node_uid", "boot_id")
        )
    )
    try:
        state = dispatch.replay(journal, scope, journal["journal_key"])
    except InvalidSignature:
        raise ValueError("OperatingJournalSignatureInvalid") from None
    policy = state.get("gpu_operating_policy")
    require(policy is not None and policy["intent_sha256"] == ref["allocation_sha256"])
    require(policy["target_sha256"] == ref["target_sha256"])
    require(not state.get("gpu_claim_release_intent") and not state.get("gpu_claim_release_result"))
    if query["mode"] == "pin":
        require(
            not any(
                k in state
                for k in (
                    "gpu_allocation_attempt",
                    "gpu_allocation_open",
                    "gpu_allocation_close",
                    "allocation_snapshots",
                    "gpu_operational_facts",
                )
            )
        )
        # Retain the minimal immutable prefix, not mutable after-selection history.
        require(journal["records"][-1]["body"]["kind"] == "GPUOperatingPolicy")
    else:
        require(state.get("gpu_allocation_close") is not None)
        require(state.get("gpu_operational_facts"))
        a = state["gpu_allocation_close"]["snapshot"]["allocation"]
        require(
            all(
                a[k] == ref[k]
                for k in (
                    "allocation_id",
                    "group_id",
                    "attempt_id",
                    "generation",
                    "rank",
                    "node_uid",
                    "boot_id",
                    "pod_uid",
                    "container_id",
                )
            )
        )
    return state


def extends(pin, query):
    require(pin["reference"] == query["reference"])
    left, right = pin["journal"], query["journal"]
    require(all(left[k] == right[k] for k in ("schema_version", "scope", "journal_key")))
    require(right["records"][: len(left["records"])] == left["records"])


def response(value, query):
    request(query)
    shape(
        value,
        "profile request_sha256 target_sha256 custody_sha256 observed_at "
        "mode journal_sha256 head_hash sequence original_history_retained "
        "permission_current ownership_current " + " ".join(permissions.CEILING),
    )
    require(value["profile"] == PROFILE and value["request_sha256"] == digest(query))
    require(all(value[k] == query["reference"][k] for k in ("target_sha256", "custody_sha256")))
    require(value["mode"] == query["mode"])
    state = replay(query)
    require(value["journal_sha256"] == digest(query["journal"]))
    require(value["head_hash"] == state["head"] and value["sequence"] == state["sequence"])
    permissions.timestamp(value["observed_at"])
    require(
        value["original_history_retained"]
        is value["permission_current"]
        is value["ownership_current"]
        is True
    )
    require(all(value[k] is False for k in permissions.CEILING))
    return value
