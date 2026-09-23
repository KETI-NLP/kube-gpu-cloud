"""Bounded Job-child cleanup evidence; never proves host or physical GPU release."""

from urllib.parse import urlencode

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.nri_s1_preflight import inspect_pilot_cluster


def _pod_pages(api, namespace):
    items = []
    continuation = ""
    resource_version = None
    for page_number in range(1, 11):
        query: dict[str, int | str] = {"limit": 100}
        if continuation:
            query["continue"] = continuation
        page = api.request("GET", "/api/v1/namespaces/" + namespace + "/pods?" + urlencode(query))
        check(
            type(page) is dict
            and page.get("apiVersion") == "v1"
            and page.get("kind") == "PodList"
            and type(page.get("metadata")) is dict
            and type(page["metadata"].get("resourceVersion")) is str
            and 0 < len(page["metadata"]["resourceVersion"]) <= 256
            and type(page.get("items")) is list
            and len(page["items"]) <= 100,
            "S1PilotPodListInvalid",
        )
        current_version = page["metadata"]["resourceVersion"]
        check(
            resource_version is None or current_version == resource_version,
            "S1PilotPodListSnapshotChanged",
        )
        resource_version = current_version
        for pod in page["items"]:
            metadata = pod.get("metadata") if type(pod) is dict else None
            check(
                type(pod) is dict
                and pod.get("apiVersion") == "v1"
                and pod.get("kind") == "Pod"
                and type(metadata) is dict
                and type(metadata.get("name")) is str
                and metadata.get("namespace") == namespace
                and type(metadata.get("uid")) is str
                and type(metadata.get("ownerReferences", [])) is list,
                "S1PilotPodListInvalid",
            )
            items.append(pod)
        continuation = page["metadata"].get("continue", "")
        check(type(continuation) is str and len(continuation) <= 4096, "S1PilotPodListInvalid")
        if not continuation:
            return items, resource_version, page_number
    raise ValueError("S1PilotPodListTooLarge")


def inspect_job_child_cleanup(api, delete_journal):
    """Read current Job/Pod absence without changing the durable journal."""
    install = delete_journal.install
    target = install.pilot_target
    check(getattr(api, "scope_verified", False) is True, "S1PilotCleanupTransportUnverified")
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotCleanupTransportScopeMismatch",
    )
    state = delete_journal.snapshot()
    check(
        delete_journal.operation_index == 0
        and delete_journal.operation["kind"] == "Job"
        and state["reply_durable"] is True
        and state["unknown_delete_outcome"] is False,
        "S1PilotJobCleanupDeleteReplyRequired",
    )
    progress = install.create_progress()
    expected = {
        (item["kind"], item["namespace"], item["name"]): item["uid"] for item in progress["created"]
    }
    job_key = (
        delete_journal.operation["kind"],
        delete_journal.operation["namespace"],
        delete_journal.operation["name"],
    )
    job_uid = delete_journal.operation["body"]["preconditions"]["uid"]
    check(expected.get(job_key) == job_uid, "S1PilotJobCleanupUIDChanged")
    expected.pop(job_key)
    before = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in before["name_conflicts"]
    }
    check(visible == expected, "S1PilotJobCleanupNameOrUIDChanged")
    pods, resource_version, pages = _pod_pages(api, target["trial_namespace"])
    check(
        len({pod["metadata"]["uid"] for pod in pods}) == len(pods)
        and len({pod["metadata"]["name"] for pod in pods}) == len(pods),
        "S1PilotPodListDuplicate",
    )
    owned = []
    for pod in pods:
        for owner in pod["metadata"].get("ownerReferences", []):
            check(type(owner) is dict, "S1PilotPodListInvalid")
            if owner.get("uid") == job_uid or (
                owner.get("kind") == "Job" and owner.get("name") == job_key[2]
            ):
                owned.append(pod["metadata"]["uid"])
                break
    check(not owned, "S1PilotJobChildrenStillVisible")
    after = inspect_pilot_cluster(api, install.registered, install.candidate_items, target)
    after_visible = {
        (item["kind"], item["namespace"], item["name"]): item["uid"]
        for item in after["name_conflicts"]
    }
    identity_fields = (
        "manifest_digest",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "runtime_version",
        "preexisting_namespace_uids",
    )
    check(
        after_visible == expected
        and all(before[field] == after[field] for field in identity_fields),
        "S1PilotJobCleanupSnapshotChanged",
    )
    evidence = {
        "job_uid": job_uid,
        "job_name_absent": True,
        "pod_list_resource_version": resource_version,
        "pod_list_pages": pages,
        "inspected_pods": len(pods),
        "owned_pod_uids": [],
        "identity_digest": digest({field: before[field] for field in identity_fields}),
    }
    return {
        **evidence,
        "child_cleanup_verified": True,
        "host_nri_cleanup_verified": False,
        "gpu_released": False,
        "unknown_reservation_or_credit_released": False,
    }


def verify_job_child_cleanup(api, delete_journal):
    """Retain one bounded current Job-child snapshot in the delete journal."""
    report = inspect_job_child_cleanup(api, delete_journal)
    evidence = {
        key: report[key]
        for key in (
            "job_uid",
            "job_name_absent",
            "pod_list_resource_version",
            "pod_list_pages",
            "inspected_pods",
            "owned_pod_uids",
            "identity_digest",
        )
    }
    check(
        delete_journal.record_child_cleanup(evidence) == "CleanupEvidenceDurable",
        "S1PilotJobCleanupEvidenceNotNew",
    )
    return report
