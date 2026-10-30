"""Original armed GPU deadline facts, not fence/driver/settlement authority.

The concrete producer must authenticate the original PID1 stream and held
kernel custody. Signed replay validates retained bytes, NOT live provenance.
"""

from datetime import UTC, datetime, timedelta

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape, uuid
from gpu_platform_evidence.release_authority import ZERO, fact, registration

PROFILE = "runtime-gpu-deadline-fact/v1"


def record_id(binding, value):
    return digest({"scope": binding, "kind": "GPUDeadlineFact", "payload": value})


def source_policy(source, binding, opened, *, capability="independent_deadline"):
    shape(source, "registered session_id bootstrap_sha256 native_installation_sha256")
    registration(source["registered"])
    uuid(source["session_id"])
    for k in ("bootstrap_sha256", "native_installation_sha256"):
        sha(source[k])
    r = source["registered"]["registration"]
    require(
        capability
        in {"independent_deadline", "launch_fence", "physical_release", "operational_release"}
    )
    require(r["capabilities"] == [capability])
    require(r["scope"] == {k: binding[k] for k in ("cluster_uid", "node_uid", "boot_id")})
    require(opened is not None)
    a = opened["registered"]["registration"]
    require(all(r[k] != a[k] for k in ("source_id", "principal", "public_key")))
    require(r["authority_binding"] == a["authority_binding"] and r["devices"] == a["devices"])


def validate(value, binding, operations, opened, closed, kernel, previous):
    shape(value, "profile source fact kernel_sha256 readback")
    require(value["profile"] == PROFILE)
    source = value["source"]
    source_policy(source, binding, opened)
    require(closed is not None and kernel is not None)
    raw = value["fact"]
    fact(raw, source["registered"])
    require(raw["session_id"] == source["session_id"])
    require(raw["allocation"] == closed["snapshot"]["allocation"])
    require(raw["sequence"] == (1 if previous is None else previous["fact"]["sequence"] + 1))
    require(raw["previous_hash"] == (ZERO if previous is None else digest(previous["fact"])))
    if previous is not None:
        require(source == previous["source"])
        require(
            datetime.fromisoformat(raw["observed_at"])
            > datetime.fromisoformat(previous["fact"]["observed_at"])
        )
    deadline = armed_readback(value, binding, operations, kernel)
    require(
        raw["evidence"]
        == {
            "deadline_at": deadline.isoformat(),
            "verified_at": raw["observed_at"],
            "deadline_verified": True,
        }
    )
    require(datetime.fromisoformat(raw["observed_at"]) < deadline)


def armed_readback(value, binding, operations, kernel):
    require(value["kernel_sha256"] == digest(kernel))
    require(kernel["target_sha256"] == binding["target_sha256"])
    require(
        not operations.keys()
        & {"deadline-stop-anchor", "deadline-stop-timer", "deadline-stop-helper"}
    )
    for role, field in (("anchor", "service_invocation"), ("timer", "timer_invocation")):
        installed = operations["deadline-" + role]
        require(installed["exit_code"] == 0 and installed["invocations"][role] == kernel[field])
    readback = value["readback"]
    shape(
        readback,
        "contract plan_sha256 target_sha256 deadline_us service_invocation timer_invocation native_metadata_matches production_OS_timer_metadata_current independent_deadline_verified allocation_authority_verified physical_release_verified settlement_authorized",
    )
    require(readback["contract"] == "gpu-platform-systemd-deadline-readback/v1")
    require(readback["plan_sha256"] == kernel["plan_sha256"])
    require(readback["target_sha256"] == binding["target_sha256"])
    require(
        readback["service_invocation"] == kernel["service_invocation"]
        and readback["timer_invocation"] == kernel["timer_invocation"]
    )
    require(
        readback["native_metadata_matches"] is True
        and readback["production_OS_timer_metadata_current"] is True
    )
    require(
        all(
            readback[k] is False
            for k in (
                "independent_deadline_verified",
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
    )
    require(type(readback["deadline_us"]) is int and 0 < readback["deadline_us"] < 2**63)
    deadline = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(microseconds=readback["deadline_us"])
    return deadline
