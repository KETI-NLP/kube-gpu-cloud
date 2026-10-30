"""Original member lifetime/grant end for a prospectively selected operating basis.

No global host inventory, backing-memory statement or reservation deletion.
Replay checks immutable bytes/relationships, not live kernel provenance.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.runtime_gpu_allocation import (
    close_prerequisites,
    close_snapshot,
    retired_proof,
)

PROFILE = "runtime-gpu-operating-close/v1"


def end(proof, binding, operations, opened, kernel):
    shape(
        proof,
        "boundary deny_program anchor_invocation anchor_sha256 original_anchor anchor_exit member_end",
    )
    require(kernel is not None and proof["original_anchor"] == kernel)
    require(proof["boundary"] == opened["boundary"])
    require(proof["anchor_invocation"] == kernel["service_invocation"])
    require(proof["anchor_sha256"] == digest(kernel))
    retired_proof(proof, binding, operations, opened)
    if proof["member_end"]["state"] == "Empty":
        deny = operations["device-deny"]
        require(deny["exit_code"] == 0 and deny["plan_sha256"] == opened["plan_sha256"])
        require(deny["cgroup"] == opened["cgroup"] and proof["deny_program"]["owner"] == 0)
        require(
            deny["policy_sha256"]
            == digest({"profile": "cgroup-character-device-policy/v1", "rules": []})
        )


def validate(value, binding, operations, opened, previous, policy, kernel):
    shape(
        value, "profile target_sha256 open_sha256 operating_policy_sha256 proof registered snapshot"
    )
    require(value["profile"] == PROFILE and policy is not None)
    require(value["target_sha256"] == policy["target_sha256"] == binding["target_sha256"])
    require(value["open_sha256"] == digest(opened))
    require(value["operating_policy_sha256"] == digest(policy))
    require(opened["intent_sha256"] == policy["intent_sha256"])
    require(opened["boundary"]["creator_sha256"] == policy["creator_sha256"])
    require(opened["registered"] == policy["allocation_source"])
    require(opened["snapshot"]["allocation"]["device_uuids"] == policy["device_uuids"])
    close_prerequisites(operations, retired=True)
    end(value["proof"], binding, operations, opened, kernel)
    close_snapshot(value, opened, previous)


def receipts(binding, policy, operations, opened, closed, proof):
    """Bodies retained in the same journal fact; hashes are not proof by themselves."""
    common = {
        "scope": binding,
        "operating_policy_sha256": digest(policy),
        "allocation_close_sha256": digest(closed),
    }
    runtime_end = common | {
        "profile": "runtime-gpu-original-operating-end/v1",
        **{k: proof[k] for k in ("original_anchor", "anchor_exit", "member_end")},
    }
    fence = common | {
        "profile": "runtime-gpu-original-operating-fence/v1",
        "runtime_end_sha256": digest(runtime_end),
        "creator_sha256": opened["boundary"]["creator_sha256"],
        "intent_sha256": opened["intent_sha256"],
    }
    ownership = common | {
        "profile": "runtime-gpu-original-grant-return/v1",
        "launch_fence_sha256": digest(fence),
        "grant": operations["device-allow"],
        "boundary": proof["boundary"],
        "member_end": proof["member_end"],
        "deny_program": proof["deny_program"],
    }
    return {"runtime_end": runtime_end, "launch_fence": fence, "ownership_release": ownership}
