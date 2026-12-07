"""Install the current operator-approved serving scope through the Kubernetes API."""

import argparse
import json
import ssl
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from gpu_platform.domain.serving_scopes import plan_digest, projected, render
from gpu_platform_client.client import Client

from scripts.pilot_gateway_scope_handoff import scope_input
from scripts.run_release_pilot_scope_operator import KubectlProxyAPI


def install(central, kubeconfig, subject, project, scope, revision):
    """Create approved, missing objects. The shared worker records UIDs during reconcile."""
    view = central.serving_scope(project, scope)

    def current():
        return central.serving_scope_installation(project, scope, revision)

    approved = current()
    if (
        str(scope) != approved["scope_id"]
        or str(project) != view["project_id"]
        or revision != approved["revision"]
        or view["revision"] != revision
        or approved["cluster_uid"] != view["cluster_uid"]
        or approved["plan_sha256"] != view["plan_sha256"]
    ):
        raise ValueError("ScopeInstallationBindingMismatch")
    manifests = approved["manifests"]
    owner = UUID(manifests[0]["metadata"]["annotations"]["gpu-platform.dev/provisioning-owner"])
    plan, objects = render(UUID(str(scope)), UUID(str(project)), owner, scope_input(view))
    if plan_digest(plan, objects) != approved["plan_sha256"] or manifests != [
        obj["desired_body"] for obj in objects
    ]:
        raise ValueError("ScopeInstallationPlanChanged")
    cluster_path = "/api/v1/namespaces/kube-system"
    allowed = {cluster_path: {"GET"}}
    for obj in objects:
        allowed[obj["object_path"]] = {"GET"}
        allowed[obj["collection_path"]] = {"POST"}
    seen = {}
    with closing(KubectlProxyAPI(Path(kubeconfig), subject, allowed)) as api:
        status, cluster = api.request("GET", cluster_path)
        if status != 200 or cluster["metadata"]["uid"] != approved["cluster_uid"]:
            raise ValueError("ScopeInstallationClusterChanged")
        for obj in objects:
            if current() != approved or datetime.now(UTC) >= datetime.fromisoformat(
                approved["expires_at"]
            ):
                raise ValueError("ScopeInstallationApprovalChanged")
            path, desired = obj["object_path"], obj["desired_body"]
            status, value = api.request("GET", path)
            if status == 404:
                status, value = api.request("POST", obj["collection_path"], desired)
                if status == 409:
                    status, value = api.request("GET", path)
            if (
                status not in (200, 201)
                or value["metadata"].get("deletionTimestamp")
                or not projected(desired, value)
            ):
                raise ValueError(f"ScopeInstallationRejected:{obj['logical_key']}:{status}")
            seen[obj["logical_key"]] = str(UUID(value["metadata"]["uid"]))
        if current() != approved:
            raise ValueError("ScopeInstallationApprovalChanged")
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--api-ca", type=Path, required=True)
    parser.add_argument("--operator-token-file", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--kubernetes-subject", required=True)
    parser.add_argument("--project", type=UUID, required=True)
    parser.add_argument("--scope", type=UUID, required=True)
    parser.add_argument("--revision", type=int, required=True)
    args = parser.parse_args()
    url = urlsplit(args.api_url)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        parser.error("--api-url requires an HTTPS server")
    trust = ssl.create_default_context(cafile=str(args.api_ca))
    with Client(
        args.api_url, args.operator_token_file.read_text().strip(), verify=trust
    ) as central:
        observed = install(
            central,
            args.kubeconfig,
            args.kubernetes_subject,
            args.project,
            args.scope,
            args.revision,
        )
    print(json.dumps(observed, sort_keys=True))


if __name__ == "__main__":
    main()
