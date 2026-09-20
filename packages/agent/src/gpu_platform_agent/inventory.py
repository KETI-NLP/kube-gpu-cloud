"""Bounded namespace inventory. Identification is never authority to delete/adopt."""

from urllib.parse import urlencode

from gpu_platform_agent.cpu_jobs import HASH, subset
from gpu_platform_agent.journal import ProtocolError, digest


def list_objects(api, path):
    items, continuation = [], ""
    for _ in range(10):
        page = api.request("GET", path + "?" + urlencode({"limit": 100, "continue": continuation}))
        if not isinstance(page.get("items"), list) or len(page["items"]) > 100:
            raise ProtocolError("invalid inventory page")
        items.extend(page["items"])
        continuation = page.get("metadata", {}).get("continue", "")
        if not continuation:
            return items
    raise ProtocolError("inventory exceeds bounded namespace limit")


def inspect_scope(backend, states):
    backend.preflight()
    namespace = backend.config["namespace"]
    jobs = list_objects(backend.api, f"/apis/batch/v1/namespaces/{namespace}/jobs")
    pods = list_objects(backend.api, f"/api/v1/namespaces/{namespace}/pods")
    services = (
        [
            # Core typed-list items omit TypeMeta. Derive missing fields from
            # this exact endpoint; explicit conflicting fields still fail validation.
            {"apiVersion": "v1", "kind": "Service", **obj}
            for obj in list_objects(backend.api, f"/api/v1/namespaces/{namespace}/services")
        ]
        if hasattr(backend, "ranks")
        else []
    )
    expected_jobs, expected_services, validators = {}, {}, {}
    for state in states:
        if not state.get("create_intent"):
            continue
        if "ranks" in state:
            for rank, part in zip(backend.ranks, state["ranks"], strict=True):
                expected_jobs[part["manifest"]["metadata"]["name"]] = part
                validators[part["manifest"]["metadata"]["name"]] = rank
            expected_services[state["manifest"]["service"]["metadata"]["name"]] = state
        elif "ranks" not in state["manifest"]:
            expected_jobs[state["manifest"]["metadata"]["name"]] = state
            validators[state["manifest"]["metadata"]["name"]] = backend
    issues = []

    def issue(kind, obj, reason):
        meta = obj["metadata"]
        issues.append({"kind": kind, "name": meta["name"], "uid": meta["uid"], "reason": reason})

    owners = {}
    seen_jobs = set()
    for job in jobs:
        meta = job["metadata"]
        seen_jobs.add(meta["name"])
        part = expected_jobs.get(meta["name"])
        if not part or not part.get("create_attempted"):
            issue("Job", job, "UnjournaledObject")
            continue
        manifest = part["manifest"]
        if part.get("job_uid") and meta["uid"] != part["job_uid"]:
            issue("Job", job, "UIDConflict")
        elif meta.get("annotations", {}).get(HASH) != manifest["metadata"]["annotations"][
            HASH
        ] or not subset(manifest["spec"]["template"], job.get("spec", {}).get("template", {})):
            issue("Job", job, "SpecConflict")
        elif (
            not validators[meta["name"]].valid_pod_spec(
                manifest["spec"]["template"]["spec"], job["spec"]["template"]["spec"]
            )
            or any(
                job["spec"].get(k) != manifest["spec"][k]
                for k in ("parallelism", "completions", "backoffLimit", "podReplacementPolicy")
            )
            or (
                job["spec"].get("suspend", False)
                and not getattr(backend, "supports_suspended", False)
            )
            or job["spec"].get("managedBy", "kubernetes.io/job-controller")
            != "kubernetes.io/job-controller"
            or job["spec"].get("activeDeadlineSeconds")
            not in (1, manifest["spec"]["activeDeadlineSeconds"])
        ):
            issue("Job", job, "SpecConflict")
        else:
            owners[meta["uid"]] = part
    for name, part in expected_jobs.items():
        if (
            name not in seen_jobs
            and part.get("create_attempted")
            and not part.get("release_verified")
        ):
            issue(
                "Job", {"metadata": {"name": name, "uid": part.get("job_uid")}}, "MissingEvidence"
            )
    for pod in pods:
        controllers = [r for r in pod["metadata"].get("ownerReferences", []) if r.get("controller")]
        part = owners.get(controllers[0]["uid"]) if len(controllers) == 1 else None
        if part is None:
            issue("Pod", pod, "UnjournaledOwner")
        elif part.get("release_verified") and pod["metadata"]["uid"] not in part["pod_uids"]:
            issue("Pod", pod, "LatePodAfterRelease")
        elif not validators[part["manifest"]["metadata"]["name"]].valid_pod_spec(
            part["manifest"]["spec"]["template"]["spec"], pod.get("spec", {})
        ):
            issue("Pod", pod, "SpecConflict")
    seen_pods = {pod["metadata"]["uid"] for pod in pods}
    for part in expected_jobs.values():
        if not part.get("release_verified"):
            for uid in sorted(set(part["pod_uids"]) - seen_pods):
                issue("Pod", {"metadata": {"name": None, "uid": uid}}, "MissingEvidence")
    seen_services = set()
    for service in services:
        meta = service["metadata"]
        seen_services.add(meta["name"])
        state = expected_services.get(meta["name"])
        if not state or not state.get("service_attempted"):
            issue("Service", service, "UnjournaledObject")
        elif state.get("service_uid") and state["service_uid"] != meta["uid"]:
            issue("Service", service, "UIDConflict")
        elif not backend.valid_service(state["manifest"]["service"], service):
            issue("Service", service, "SpecConflict")
    for name, state in expected_services.items():
        if (
            name not in seen_services
            and state.get("service_attempted")
            and not state.get("release_verified")
        ):
            issue(
                "Service",
                {"metadata": {"name": name, "uid": state.get("service_uid")}},
                "MissingEvidence",
            )
    issues.sort(key=lambda i: (i["kind"], i["name"] or "", i["uid"] or "", i["reason"]))
    report = {
        "schema_version": 1,
        "namespace_uid": backend.config["namespace_uid"],
        "counts": {"jobs": len(jobs), "pods": len(pods), "services": len(services)},
        "issues": issues,
        "objects_digest": digest(
            [
                [(o["metadata"]["uid"], o["metadata"].get("resourceVersion")) for o in group]
                for group in (jobs, pods, services)
            ]
        ),
    }
    if hasattr(backend, "extend_inventory"):
        backend.extend_inventory(states, report)
    return report
