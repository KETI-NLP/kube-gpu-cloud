"""Narrow S1 server-dry-run port; never applies or records generated UIDs."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_preflight import _object_path, inspect_cluster
from gpu_platform_agent.nri_s1_review import review_candidate

DRY_RUN_QUERY = "?dryRun=All&fieldValidation=Strict"
FIRST_PHASE_KINDS = {"Namespace", "ClusterRole", "ClusterRoleBinding"}
FIRST_PHASE_ORDER = {"Namespace": 0, "ClusterRole": 1, "ClusterRoleBinding": 2}


def _absent(api, path):
    try:
        api.request("GET", path)
    except KubernetesError as error:
        if error.status == 404:
            return True
        raise
    return False


def dry_run_cluster_scope(api, registered, items):
    """Dry-run four cluster-scoped CREATEs; block the six namespace dependencies.

    The caller supplies an explicit API port and authority. This function has no
    credential discovery, real CREATE, retry, apply, rollback, or accounting path.
    """
    registration(registered)
    review = review_candidate(items, registered, node_name="workstation1")
    before = inspect_cluster(api, registered, items)
    check(before["name_snapshot_clear"], "S1DryRunNameConflict")
    first = sorted(
        (row for row in items if row["kind"] in FIRST_PHASE_KINDS),
        key=lambda row: (FIRST_PHASE_ORDER[row["kind"]], row["metadata"]["name"]),
    )
    blocked = [row for row in items if row["kind"] not in FIRST_PHASE_KINDS]
    check(len(first) == 4 and len(blocked) == 6, "S1DryRunPhaseShape")
    passed = []
    for row in first:
        metadata = row["metadata"]
        path = _object_path(row)
        collection = path.rsplit("/", 1)[0]
        answer = api.request("POST", collection + DRY_RUN_QUERY, row)
        check(
            type(answer) is dict
            and answer.get("apiVersion") == row["apiVersion"]
            and answer.get("kind") == row["kind"]
            and type(answer.get("metadata")) is dict
            and answer["metadata"].get("name") == metadata["name"]
            and answer["metadata"].get("namespace") == metadata.get("namespace"),
            "S1DryRunResponseMismatch",
        )
        check(_absent(api, path), "S1DryRunObjectPersistedOrNameOccupied")
        passed.append(
            {
                "kind": row["kind"],
                "name": metadata["name"],
                "namespace": metadata.get("namespace"),
                "request_digest": digest(row),
            }
        )
    after = inspect_cluster(api, registered, items)
    check(after["name_snapshot_clear"], "S1DryRunNameConflict")
    return {
        "manifest_digest": review["manifest_digest"],
        "cluster_uid": before["cluster_uid"],
        "node_uid": before["node_uid"],
        "boot_id": before["boot_id"],
        "cluster_scope_dry_run_passed": passed,
        "namespaced_objects_blocked_until_real_namespaces_exist": [
            {
                "kind": row["kind"],
                "namespace": row["metadata"]["namespace"],
                "name": row["metadata"]["name"],
            }
            for row in blocked
        ],
        "generated_uids_recorded": False,
        "all_ten_admission_verified": False,
        "credential_subject_verified": False,
        "install_authorized": False,
    }
