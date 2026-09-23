"""Read-only S1 host and cluster snapshots; neither grants install authority."""

import argparse
import json
import os
import stat
from pathlib import Path

from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.nri_canary import _owner_file, _unique_pairs, current_boot_id
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate

S1_SOCKET = Path("/run/nri/nri.sock")
S1_JOURNAL_ROOT = Path("/var/lib/gpu-platform/boundary-observer")
S1_UID = 10001


def _lstat(path):
    try:
        return os.lstat(path)
    except FileNotFoundError:
        return None


def _directory_chain(path, uid):
    """Reject symlinked or POSIX-inaccessible ancestors without reading contents."""
    if not path.is_absolute():
        return False
    for parent in reversed((path, *path.parents)):
        info = _lstat(parent)
        if info is None or not stat.S_ISDIR(info.st_mode):
            return False
        if info.st_uid == uid:
            executable = info.st_mode & stat.S_IXUSR
        elif info.st_gid == uid:
            executable = info.st_mode & stat.S_IXGRP
        else:
            executable = info.st_mode & stat.S_IXOTH
        if not executable:
            return False
    return True


def _private_file(path, owner, limit):
    info = _lstat(path)
    return bool(
        info is not None
        and stat.S_ISREG(info.st_mode)
        and info.st_uid == owner
        and info.st_nlink == 1
        and info.st_mode & 0o077 == 0
        and bool(info.st_mode & stat.S_IRUSR)
        and 0 < info.st_size <= limit
    )


def _posix_socket_write(info, uid):
    if info.st_uid == uid:
        return bool(info.st_mode & stat.S_IWUSR)
    if info.st_gid == uid:
        return bool(info.st_mode & stat.S_IWGRP)
    return bool(info.st_mode & stat.S_IWOTH)


def inspect_host(
    registered,
    *,
    socket_path=S1_SOCKET,
    journal_root=S1_JOURNAL_ROOT,
    expected_uid=S1_UID,
    boot_reader=None,
):
    """Inspect exact local files with lstat; never dial, create, chmod or read a key."""
    registration(registered)
    check(type(expected_uid) is int and expected_uid > 0, "InvalidS1HostUID")
    socket_path, journal_root = Path(socket_path), Path(journal_root)
    boot_id = (boot_reader or current_boot_id)()
    journal = journal_root / registered["registration"]["source_id"]
    socket_info = _lstat(socket_path)
    journal_info = _lstat(journal)
    checks = {
        "local_boot_matches_registration": boot_id
        == registered["registration"]["scope"]["boot_id"],
        "socket_parents_traversable_for_uid": _directory_chain(socket_path.parent, expected_uid),
        "socket_is_not_symlink_and_is_socket": bool(
            socket_info is not None and stat.S_ISSOCK(socket_info.st_mode)
        ),
        "socket_posix_mode_allows_uid_write": bool(
            socket_info is not None
            and stat.S_ISSOCK(socket_info.st_mode)
            and _posix_socket_write(socket_info, expected_uid)
        ),
        "journal_parents_traversable_for_uid": _directory_chain(journal_root, expected_uid),
        "journal_is_private_owner_directory": bool(
            journal_info is not None
            and stat.S_ISDIR(journal_info.st_mode)
            and journal_info.st_uid == expected_uid
            and journal_info.st_mode & 0o077 == 0
            and journal_info.st_mode & 0o700 == 0o700
        ),
        "registration_file_private": _private_file(
            journal / "registration.json", expected_uid, 32768
        ),
        "signing_key_file_private": _private_file(journal / "private.key", expected_uid, 128),
        "outbox_not_preexisting": _lstat(journal / "outbox") is None,
        "attempt_not_preexisting": _lstat(journal / "canary-attempt") is None,
    }
    return {
        "source_id": registered["registration"]["source_id"],
        "expected_uid": expected_uid,
        "node_name": "workstation1",
        "local_boot_id": boot_id,
        "checks": checks,
        "posix_snapshot_passed": all(checks.values()),
        "host_node_identity_verified": False,
        "socket_connect_or_lsm_verified": False,
        "projected_token_verified": False,
        "install_authorized": False,
    }


def _object_path(row):
    kind, name = row["kind"], row["metadata"]["name"]
    namespace = row["metadata"].get("namespace")
    if kind == "Namespace":
        return "/api/v1/namespaces/" + name
    prefixes = {
        "ServiceAccount": ("/api/v1", "serviceaccounts"),
        "ConfigMap": ("/api/v1", "configmaps"),
        "DaemonSet": ("/apis/apps/v1", "daemonsets"),
        "Role": ("/apis/rbac.authorization.k8s.io/v1", "roles"),
        "RoleBinding": ("/apis/rbac.authorization.k8s.io/v1", "rolebindings"),
        "ClusterRole": ("/apis/rbac.authorization.k8s.io/v1", "clusterroles"),
        "ClusterRoleBinding": ("/apis/rbac.authorization.k8s.io/v1", "clusterrolebindings"),
        "Job": ("/apis/batch/v1", "jobs"),
    }
    prefix, plural = prefixes[kind]
    return prefix + ("/namespaces/" + namespace if namespace else "") + "/" + plural + "/" + name


def inspect_cluster(api, registered, items):
    """GET only; 404 means name absent at this instant, not create/rollback authority."""
    registration(registered)
    review_candidate(items, registered, node_name="workstation1")
    cluster = api.request("GET", "/api/v1/namespaces/kube-system")
    node = api.request("GET", "/api/v1/nodes/workstation1")
    scope = registered["registration"]["scope"]
    try:
        check(
            cluster["metadata"]["uid"] == scope["cluster_uid"]
            and cluster["metadata"].get("deletionTimestamp") is None,
            "S1ClusterUIDChanged",
        )
        check(
            node["metadata"]["name"] == "workstation1"
            and node["metadata"]["uid"] == scope["node_uid"]
            and node["metadata"].get("deletionTimestamp") is None,
            "S1NodeUIDChanged",
        )
        check(node["status"]["nodeInfo"]["bootID"] == scope["boot_id"], "S1NodeBootChanged")
        check(
            node["spec"].get("unschedulable") is not True
            and any(
                value["type"] == "Ready" and value["status"] == "True"
                for value in node["status"]["conditions"]
            ),
            "S1NodeNotReady",
        )
        check(
            node["status"]["nodeInfo"]["containerRuntimeVersion"].startswith(
                registered["runtime_name"] + "://"
            ),
            "S1RuntimeChanged",
        )
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("InvalidS1ClusterSnapshot") from error
    conflicts = []
    for row in items:
        try:
            existing = api.request("GET", _object_path(row))
        except KubernetesError as error:
            if error.status == 404:
                continue
            raise
        conflicts.append(
            {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
                "uid": existing.get("metadata", {}).get("uid"),
            }
        )
    return {
        "cluster_uid": scope["cluster_uid"],
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
        "node_name": "workstation1",
        "inspected_object_names": len(items),
        "name_conflicts": conflicts,
        "name_snapshot_clear": not conflicts,
        "credential_subject_verified": False,
        "rbac_psa_egress_or_server_dry_run_verified": False,
        "install_authorized": False,
    }


def _pilot_identity_snapshot(api, registered, pilot_target):
    """Read one exact pilot identity snapshot without conferring authority."""
    system, trial, node_name = pilot_scope(pilot_target, registered)
    scope = registered["registration"]["scope"]
    identity_paths = (
        "/api/v1/namespaces/kube-system",
        "/api/v1/namespaces/" + system,
        "/api/v1/namespaces/" + trial,
        "/api/v1/nodes/" + node_name,
    )
    cluster, system_row, trial_row, node = (api.request("GET", path) for path in identity_paths)
    try:
        for row, name, uid in (
            (cluster, "kube-system", scope["cluster_uid"]),
            (system_row, system, pilot_target["system_namespace_uid"]),
            (trial_row, trial, pilot_target["trial_namespace_uid"]),
        ):
            check(
                row["kind"] == "Namespace"
                and row["metadata"]["name"] == name
                and row["metadata"]["uid"] == uid
                and row["metadata"].get("deletionTimestamp") is None,
                "S1PilotNamespaceIdentityChanged",
            )
        check(
            node["kind"] == "Node"
            and node["metadata"]["name"] == node_name
            and node["metadata"]["uid"] == scope["node_uid"]
            and node["metadata"].get("deletionTimestamp") is None,
            "S1PilotNodeIdentityChanged",
        )
        info = node["status"]["nodeInfo"]
        runtime = info["containerRuntimeVersion"]
        check(info["bootID"] == scope["boot_id"], "S1PilotNodeBootChanged")
        check(
            runtime.startswith(registered["runtime_name"] + "://")
            and node.get("spec", {}).get("unschedulable") is not True
            and any(
                value["type"] == "Ready" and value["status"] == "True"
                for value in node["status"]["conditions"]
            ),
            "S1PilotNodeNotReady",
        )
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("InvalidS1PilotClusterSnapshot") from error
    return {
        "cluster_uid": scope["cluster_uid"],
        "node_name": node_name,
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
        "runtime_version": runtime,
        "preexisting_namespace_uids": {
            system: pilot_target["system_namespace_uid"],
            trial: pilot_target["trial_namespace_uid"],
        },
    }


def inspect_pilot_identity(api, registered, pilot_target):
    """Require two equal exact-GET identity rounds; never authorize installation."""
    first = _pilot_identity_snapshot(api, registered, pilot_target)
    second = _pilot_identity_snapshot(api, registered, pilot_target)
    check(first == second, "S1PilotIdentityChangedDuringSnapshot")
    return {
        **first,
        "exact_identity_snapshot": True,
        "api_endpoint_and_ca_verified": False,
        "credential_subject_verified": False,
        "namespace_isolation_verified": False,
        "install_authorized": False,
    }


def inspect_pilot_cluster(api, registered, items, pilot_target):
    """Exact GET-only snapshot for eight objects in two pre-existing namespaces."""
    _, _, node_name = pilot_scope(pilot_target, registered)
    review = review_candidate(items, registered, node_name=node_name, pilot_target=pilot_target)

    before = _pilot_identity_snapshot(api, registered, pilot_target)
    conflicts = []
    for row in items:
        try:
            existing = api.request("GET", _object_path(row))
        except KubernetesError as error:
            if error.status == 404:
                continue
            raise
        check(type(existing) is dict, "InvalidS1PilotObjectSnapshot")
        conflicts.append(
            {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
                "uid": existing.get("metadata", {}).get("uid"),
            }
        )
    after = _pilot_identity_snapshot(api, registered, pilot_target)
    check(
        before["runtime_version"] == after["runtime_version"],
        "S1PilotRuntimeChangedDuringSnapshot",
    )
    check(before == after, "S1PilotIdentityChangedDuringSnapshot")
    return {
        "manifest_digest": review["manifest_digest"],
        **before,
        "inspected_object_names": len(items),
        "name_conflicts": conflicts,
        "name_snapshot_clear": not conflicts,
        "identity_current_snapshot": True,
        "api_endpoint_and_ca_verified": False,
        "source_registration_live_verified": False,
        "namespace_isolation_verified": False,
        "credential_subject_verified": False,
        "rbac_psa_egress_or_server_dry_run_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only S1 host metadata snapshot")
    parser.add_argument("--registration-file", required=True)
    args = parser.parse_args(argv)
    registered = json.loads(
        _owner_file(Path(args.registration_file), 32768), object_pairs_hook=_unique_pairs
    )
    print(
        json.dumps(
            inspect_host(
                registered,
                socket_path=S1_SOCKET,
                journal_root=S1_JOURNAL_ROOT,
                expected_uid=S1_UID,
            ),
            sort_keys=True,
        )
    )
