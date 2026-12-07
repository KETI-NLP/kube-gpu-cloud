"""Pure evidence contracts. Signatures establish provenance, not physical truth by themselves."""

import re
from datetime import datetime, timedelta
from uuid import UUID

from gpu_platform_contracts.serving_resources import claim_references, pod_quantities
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest

from gpu_platform.domain.models import AllocationEvidence, Problem

ZERO = "0" * 64


def require(ok, code="ServingEvidenceInvalid"):
    if not ok:
        status = (
            412
            if code == "RevisionMismatch"
            else 403
            if code
            in {
                "ServingObserverRequired",
                "IndependentServingObserverRequired",
                "SeparationRequired",
            }
            else 409
        )
        raise Problem(code, status, "추론 사용/반환 증거 계약을 확인해야 합니다.")


def shape(value, keys):
    require(isinstance(value, dict) and set(value) == set(keys.split()))


def timestamp(value):
    try:
        require(isinstance(value, str) and len(value) <= 40)
        parsed = datetime.fromisoformat(value)
        require(parsed.tzinfo is not None and parsed.utcoffset() == timedelta(0))
        return parsed
    except (TypeError, ValueError):
        raise Problem("ServingEvidenceInvalid", 409, "UTC 증거 시각이 필요합니다.") from None


def uuid(value):
    try:
        require(isinstance(value, str) and str(UUID(value)) == value)
    except (TypeError, ValueError, AttributeError):
        raise Problem("ServingEvidenceInvalid", 409, "정규 UUID 증거가 필요합니다.") from None


def sha(value):
    require(isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None)


def context(group):
    return digest(
        {
            "group_id": str(group["id"]),
            "workload_id": str(group["workload_id"]),
            "attempt_id": str(group["attempt_id"]),
            "lws_uid": str(group["lws_uid"]),
            "binding": group["binding"],
            "manifest_sha256": digest(group["compiled_manifest"]),
        }
    )


def requires_nvidia_metering(runtime):
    return bool(runtime.get("gpu_resource")) and (
        (runtime.get("runtime_class") or {}).get("handler") == "nvidia"
        or bool((runtime.get("scope_resource_budget") or {}).get("claim_template"))
    )


def invocation_metering_blocker(group, pods_by_rank, assessment, meter):
    """Check live observation links against the latest accepted open allocation report."""
    group_id = str(group["id"])
    if (
        assessment["group_id"] != group_id
        or assessment["attempt_id"] != str(group["attempt_id"])
        or meter["group_id"] != group_id
    ):
        return "GroupContextChanged"
    links = {item["rank"]: item for item in assessment["provenance"]}
    if len(assessment["provenance"]) != 2 or set(links) != {0, 1}:
        return "RankObservationsMissing"
    for rank, link in links.items():
        if link["current_state"] != "RecentReceipt" or link["pod_uid"] != pods_by_rank[rank]:
            return "RankObservationChanged"
    sources = {s["kind"]: s for s in meter["sources"] if not s["disabled"]}
    if set(sources) != {"usage", "release"}:
        return "MeterSourcesMissing"
    report = meter["latest_report"]
    if report is None:
        return "UsageReportMissing"
    body = report["body"]
    if (
        report["body_hash"] != digest(body)
        or body["group_id"] != group_id
        or body["context_hash"] != meter["context_hash"]
        or body["source_id"] != str(sources["usage"]["id"])
        or body["source_revision"] != sources["usage"]["revision"]
    ):
        return "UsageReportChanged"
    ranks = {item["rank"]: item for item in body["ranks"]}
    if len(body["ranks"]) != 2 or set(ranks) != {0, 1}:
        return "RankAllocationsMissing"
    for rank, item in ranks.items():
        if (
            item["ended_at"] is not None
            or item["pod_uid"] != links[rank]["pod_uid"]
            or item["container_id"] != "containerd://" + links[rank]["container_id"]
            or item["node_uid"] != group["binding"]["ranks"][rank]["node_uid"]
        ):
            return "RankAllocationChanged"
    return None


def resources(group, deployment):
    """Use the immutable admitted plan; never infer quantities from an observer report."""
    plan = deployment["plan"]["resources"]
    expected = {
        "gpu": plan["gpu_per_node"],
        "cpu": plan["cpu_millicores_per_node"],
        "memory": plan["memory_bytes_per_node"],
    }
    require(
        plan["replica_groups"] == 1
        and plan["nodes_per_group"] == 2
        and all(type(v) is int and v >= (0 if k == "gpu" else 1) for k, v in expected.items()),
        "ServingResourcePlanMismatch",
    )
    if deployment["profile"] == "user-lws-v1":
        # This is our canonical compiler output, not arbitrary Kubernetes quantities.
        try:
            binding = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
            quantities = pod_quantities(binding, **expected)
            pod_claims, container_claims = claim_references(binding)
            template = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"]
            for name in ("leaderTemplate", "workerTemplate"):
                pod = template[name]["spec"]
                containers = pod["containers"]
                require(
                    len(containers) == 1
                    and not pod.get("initContainers")
                    and pod.get("resourceClaims", []) == pod_claims.get("resourceClaims", [])
                    and containers[0]["resources"]
                    == {"requests": quantities, "limits": quantities, **container_claims},
                    "ServingResourcePlanMismatch",
                )
        except (KeyError, TypeError, IndexError, ValueError):
            raise Problem(
                "ServingResourcePlanMismatch", 409, "승인 자원과 실행 명세가 다릅니다."
            ) from None
    return expected


def usage(body, group, source, previous, graph, earliest, now, expected_resources):
    shape(
        body,
        "schema_version kind group_id source_id source_revision sequence previous_hash context_hash observed_at ranks",
    )
    require(type(body["schema_version"]) is int and body["schema_version"] == 1)
    require(body["kind"] == "serving-usage" and body["group_id"] == str(group["id"]))
    require(body["context_hash"] == context(group), "ServingEvidenceScopeMismatch")
    require(
        body["source_id"] == str(source["id"])
        and type(body["source_revision"]) is int
        and body["source_revision"] == source["revision"]
    )
    seq = body["sequence"]
    require(type(seq) is int and 1 <= seq <= 10000)
    require(seq == (previous["sequence"] + 1 if previous else 1), "ServingEvidenceSequenceGap")
    require(
        body["previous_hash"] == (previous["body_hash"] if previous else ZERO),
        "ServingEvidenceChainChanged",
    )
    observed = timestamp(body["observed_at"])
    require(source["created_at"] <= observed <= now + timedelta(seconds=1))
    if previous:
        require(
            observed >= timestamp(previous["body"]["observed_at"]), "ServingEvidenceTimeRegressed"
        )
    ranks = body["ranks"]
    require(isinstance(ranks, list) and 1 <= len(ranks) <= 2)
    old = {r["rank"]: r for r in previous["body"]["ranks"]} if previous else {}
    seen = set()
    pods = set()
    containers = set()
    allocations = []
    for r in ranks:
        shape(r, "rank node_uid pod_uid container_id gpu cpu memory started_at ended_at")
        index = r["rank"]
        require(type(index) is int and index in {0, 1} and index not in seen)
        seen.add(index)
        uuid(r["pod_uid"])
        uuid(r["node_uid"])
        require(
            r["node_uid"] == group["binding"]["ranks"][index]["node_uid"],
            "ServingEvidenceScopeMismatch",
        )
        require(r["pod_uid"] in graph and r["pod_uid"] not in pods, "ServingEvidencePodMismatch")
        require(
            isinstance(r["container_id"], str)
            and re.fullmatch(r"containerd://[a-f0-9]{64}", r["container_id"]) is not None
        )
        require(r["container_id"] not in containers)
        pods.add(r["pod_uid"])
        containers.add(r["container_id"])
        require(all(type(r[k]) is int and r[k] == v for k, v in expected_resources.items()))
        start = timestamp(r["started_at"])
        end = timestamp(r["ended_at"]) if r["ended_at"] is not None else None
        require(earliest <= start <= observed and (end is None or start <= end <= observed))
        if index in old:
            require(
                {k: v for k, v in r.items() if k != "ended_at"}
                == {k: v for k, v in old[index].items() if k != "ended_at"},
                "ServingAllocationChanged",
            )
            require(
                old[index]["ended_at"] is None or old[index]["ended_at"] == r["ended_at"],
                "ServingAllocationReopened",
            )
            if old[index]["ended_at"] is None and end is not None:
                require(
                    end >= timestamp(previous["body"]["observed_at"]),
                    "ServingReleaseBeforeObservation",
                )
        allocations.append(
            AllocationEvidence(UUID(r["pod_uid"]), r["gpu"], r["cpu"], r["memory"], start, end)
        )
    require(set(old) <= seen, "ServingEvidenceIncomplete")
    return tuple(allocations), observed


def release(body, challenge, source, now):
    shape(
        body,
        "schema_version kind challenge_hash source_id source_revision observed_at controller ranks",
    )
    require(
        type(body["schema_version"]) is int
        and body["schema_version"] == 1
        and body["kind"] == "serving-release"
    )
    require(body["challenge_hash"] == challenge["body_hash"], "ServingChallengeMismatch")
    require(
        body["source_id"] == str(source["id"])
        and type(body["source_revision"]) is int
        and body["source_revision"] == source["revision"]
    )
    observed = timestamp(body["observed_at"])
    require(
        now < challenge["expires_at"]
        and challenge["created_at"] <= observed <= now + timedelta(seconds=1),
        "ServingEvidenceExpired",
    )
    expected = challenge["body"]
    controller = body["controller"]
    shape(controller, "cluster_uid namespace_uid lws_uid api_absent checked_at snapshot_sha256")
    require(
        all(controller[k] == expected[k] for k in ("cluster_uid", "namespace_uid", "lws_uid")),
        "ServingEvidenceScopeMismatch",
    )
    require(controller["api_absent"] is True)
    earliest = max(challenge["created_at"], timestamp(expected["report_observed_at"]))
    require(earliest <= timestamp(controller["checked_at"]) <= observed)
    sha(controller["snapshot_sha256"])
    ranks = body["ranks"]
    require(isinstance(ranks, list) and len(ranks) == 2)
    seen = set()
    for r in ranks:
        shape(
            r,
            "rank node_uid pod_uid container_id released_at checked_at journal_epoch journal_sequence journal_sha256 allocation_absent process_absent future_launch_fenced all_allocations_enumerated",
        )
        index = r["rank"]
        require(type(index) is int and index in {0, 1} and index not in seen)
        seen.add(index)
        old = next(v for v in expected["allocations"] if v["rank"] == index)
        require(
            all(r[k] == old[k] for k in ("node_uid", "pod_uid", "container_id")),
            "ServingEvidenceScopeMismatch",
        )
        require(r["released_at"] == old["ended_at"], "ServingReleaseTimeChanged")
        require(timestamp(r["released_at"]) <= timestamp(r["checked_at"]))
        require(earliest <= timestamp(r["checked_at"]) <= observed)
        require(
            all(
                r[k] is True
                for k in (
                    "allocation_absent",
                    "process_absent",
                    "future_launch_fenced",
                    "all_allocations_enumerated",
                )
            ),
            "ServingReleaseUnverified",
        )
        uuid(r["journal_epoch"])
        sha(r["journal_sha256"])
        require(type(r["journal_sequence"]) is int and 0 < r["journal_sequence"] < 2**63)
    return observed


def bounded(body):
    try:
        require(len(canonical(body)) <= 32768)
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise Problem("ServingEvidenceInvalid", 409, "유한 JSON 증거가 필요합니다.") from None
