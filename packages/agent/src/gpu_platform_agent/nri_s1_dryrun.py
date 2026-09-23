"""Narrow S1 server-dry-run port; never applies or records generated UIDs."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_s1_pilot_create import _current_authority
from gpu_platform_agent.nri_s1_preflight import _object_path, inspect_cluster, inspect_pilot_cluster
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate

DRY_RUN_QUERY = "?dryRun=All&fieldValidation=Strict"
FIRST_PHASE_KINDS = {"Namespace", "ClusterRole", "ClusterRoleBinding"}
FIRST_PHASE_ORDER = {"Namespace": 0, "ClusterRole": 1, "ClusterRoleBinding": 2}
PILOT_ORDER = {
    "ServiceAccount": 0,
    "ConfigMap": 1,
    "Role": 2,
    "ClusterRole": 3,
    "RoleBinding": 4,
    "ClusterRoleBinding": 5,
    "DaemonSet": 6,
    "Job": 7,
}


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


def _dry_run_pilot_candidate(api, registered, items, pilot_target, *, expected_subject=None):
    """Individually dry-run eight CREATEs in two pre-existing pilot namespaces.

    No credential discovery, real CREATE, retry, UID recording, apply, rollback,
    or accounting occurs. A live caller must separately authorize admission POSTs.
    """
    registration(registered)
    _, _, node_name = pilot_scope(pilot_target, registered)
    review = review_candidate(items, registered, node_name=node_name, pilot_target=pilot_target)
    before = inspect_pilot_cluster(api, registered, items, pilot_target)
    check(before["name_snapshot_clear"], "S1PilotDryRunNameConflict")
    passed = []
    for row in sorted(items, key=lambda item: PILOT_ORDER[item["kind"]]):
        metadata = row["metadata"]
        path = _object_path(row)
        if expected_subject is not None:
            _current_authority(api, row, expected_subject)
        answer = api.request("POST", path.rsplit("/", 1)[0] + DRY_RUN_QUERY, row)
        check(
            type(answer) is dict
            and answer.get("apiVersion") == row["apiVersion"]
            and answer.get("kind") == row["kind"]
            and type(answer.get("metadata")) is dict
            and answer["metadata"].get("name") == metadata["name"]
            and answer["metadata"].get("namespace") == metadata.get("namespace"),
            "S1PilotDryRunResponseMismatch",
        )
        check(_absent(api, path), "S1PilotDryRunObjectPersistedOrNameOccupied")
        passed.append(
            {
                "kind": row["kind"],
                "name": metadata["name"],
                "namespace": metadata.get("namespace"),
                "request_digest": digest(row),
            }
        )
    after = inspect_pilot_cluster(api, registered, items, pilot_target)
    check(after["name_snapshot_clear"], "S1PilotDryRunNameConflict")
    check(
        all(
            before[key] == after[key]
            for key in (
                "manifest_digest",
                "cluster_uid",
                "node_uid",
                "boot_id",
                "runtime_version",
                "preexisting_namespace_uids",
            )
        ),
        "S1PilotDryRunIdentityChanged",
    )
    return {
        "manifest_digest": review["manifest_digest"],
        "cluster_uid": before["cluster_uid"],
        "node_name": before["node_name"],
        "node_uid": before["node_uid"],
        "boot_id": before["boot_id"],
        "preexisting_namespace_uids": before["preexisting_namespace_uids"],
        "individual_dry_runs_passed": passed,
        "all_eight_individual_dry_runs_passed": True,
        "combined_admission_or_dependency_order_verified": False,
        "generated_uids_recorded": False,
        "credential_subject_verified": expected_subject is not None,
        "current_create_access_verified": expected_subject is not None,
        "host_socket_or_journal_verified": False,
        "install_authorized": False,
    }


def dry_run_pilot_candidate(api, registered, items, pilot_target):
    """Review-only injected port retained for local fixtures and offline composition."""
    return _dry_run_pilot_candidate(api, registered, items, pilot_target)


def verify_pilot_admission(api, registered, items, pilot_target, *, expected_subject):
    """Run eight individual server dry-runs with current subject/access checks.

    The transport must already have verified its endpoint/CA and exact target
    identity.  This never issues a non-dry-run CREATE, records generated UIDs,
    authorizes installation, or touches accounting.
    """
    registration(registered)
    _, _, node_name = pilot_scope(pilot_target, registered)
    review_candidate(items, registered, node_name=node_name, pilot_target=pilot_target)
    check(
        type(expected_subject) is str
        and 0 < len(expected_subject) <= 256
        and expected_subject.strip() == expected_subject,
        "S1PilotDryRunSubjectInvalid",
    )
    check(
        getattr(api, "scope_verified", False) is True,
        "S1PilotDryRunTransportUnverified",
    )
    check(
        getattr(api, "scope", None)
        == {key: pilot_target[key] for key in ("context", "server", "ca_sha256")},
        "S1PilotDryRunTransportScopeMismatch",
    )
    report = _dry_run_pilot_candidate(
        api,
        registered,
        items,
        pilot_target,
        expected_subject=expected_subject,
    )
    return {
        **report,
        "server_dry_run_only": True,
        "actual_create_issued": False,
        "central_accounting_touched": False,
    }
