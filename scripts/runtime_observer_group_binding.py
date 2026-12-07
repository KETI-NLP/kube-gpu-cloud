"""Bind a pre-reservation installer to the group returned by the serving API.

The installer reads a pre-created ConfigMap by UID. The operator seals that same
object after the group is submitted. Replacing the slot or a source S1 cannot
authorize an installation.
"""

import json
from datetime import UTC, datetime
from uuid import UUID

from gpu_platform_evidence import canonical, digest


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def uid(value):
    require(str(UUID(value)) == value, "InvalidObserverBindingUID")
    return value


def read_slot(get, approval):
    slot = approval["binding_slot"]
    ticket = uid(slot["s1_uid"])
    system = slot["namespace"]
    deployment = uid(slot["deployment_id"])
    scope = uid(approval["scope_id"])
    source_name = slot["s1_name"]
    require(
        source_name in ("gp-s1-" + deployment, f"gp-s1-{deployment}.{scope}"), "WrongOriginalName"
    )
    base = f"/api/v1/namespaces/{system}/configmaps/"
    name = "gp-observer-bind-" + ticket

    def current(name, pin):
        obj = get(base + name)
        meta = obj["metadata"]
        require(
            obj["kind"] == "ConfigMap"
            and meta["name"] == name
            and meta["namespace"] == system
            and meta["uid"] == uid(pin)
            and not meta.get("deletionTimestamp")
            and not obj.get("binaryData"),
            "ObserverBindingIdentityChanged",
        )
        return obj

    source = current(source_name, ticket)
    result = json.loads(source["data"]["result.json"])
    request = json.loads(source["data"]["request.json"])
    require(
        source.get("immutable") is True
        and digest(result) == slot["result_sha256"]
        and result["profile"] == "gpu-platform-original-s1-pair/v1"
        and result == {**request, "profile": result["profile"], "receipts": result["receipts"]}
        and request["deployment_id"] == deployment
        and request["scope_id"] == scope
        and request["cluster_uid"] == approval["cluster_uid"]
        and request["namespace_uid"] == approval["workspace"]["uid"]
        and result["receipts"].keys() == approval["nodes"].keys()
        and len(result["receipts"]) == 2,
        "ObserverOriginalPairChanged",
    )
    obj = current(name, slot["uid"])
    anchor = dict(
        deployment_id=deployment, scope_id=scope, s1_uid=ticket, result_sha256=slot["result_sha256"]
    )
    require(json.loads(obj["data"]["request.json"]) == anchor, "ObserverBindingRequestChanged")
    fields = set(obj["data"])
    if fields == {"request.json"}:
        require(not obj.get("immutable"), "ObserverBindingClosedWithoutGroup")
        return obj, None
    require(
        fields == {"request.json", "group.json"} and obj.get("immutable") is True,
        "UnsealedObserverGroup",
    )
    bound = json.loads(obj["data"]["group.json"])
    require(set(bound) == {"group_id", "attempt_id", "lws_uid"}, "InvalidObserverGroup")
    return obj, {k: uid(v) for k, v in bound.items()}


def seal_patch(get, approval, serving_client):
    """Generate the one-shot JSON patch from the authenticated serving group's live identity."""
    obj, prior = read_slot(get, approval)
    require(
        datetime.now(UTC) < datetime.fromisoformat(approval["expires_at"]),
        "CompactInstallWindowExpired",
    )
    deployment = approval["binding_slot"]["deployment_id"]
    group = serving_client.serving_group(deployment)
    graph = group["binding"]
    workspace = approval["workspace"]
    require(
        group["deployment_id"] == deployment
        and group["state"] == "Submitted"
        and graph["cluster_uid"] == approval["cluster_uid"]
        and (graph["namespace"], graph["namespace_uid"]) == (workspace["name"], workspace["uid"]),
        "ObserverGroupOutsideApproval",
    )
    bound = {
        k: uid(group[field])
        for k, field in (("attempt_id", "attempt_id"), ("group_id", "id"), ("lws_uid", "lws_uid"))
    }
    name = "gp-group-" + UUID(bound["group_id"]).hex
    lws = get(
        f"/apis/leaderworkerset.x-k8s.io/v1/namespaces/{workspace['name']}/leaderworkersets/{name}"
    )
    meta = lws["metadata"]
    require(
        lws["kind"] == "LeaderWorkerSet"
        and meta["namespace"] == workspace["name"]
        and meta["name"] == name
        and meta["uid"] == bound["lws_uid"]
        and not meta.get("deletionTimestamp")
        and meta["annotations"]["gpu-platform.dev/group-attempt"] == bound["group_id"],
        "ObserverGroupLWSChanged",
    )
    if prior is not None:
        require(prior == bound, "ObserverBindingAlreadyUsed")
        return []
    return [
        {"op": "test", "path": "/metadata/uid", "value": obj["metadata"]["uid"]},
        {
            "op": "test",
            "path": "/metadata/resourceVersion",
            "value": obj["metadata"]["resourceVersion"],
        },
        {"op": "add", "path": "/data/group.json", "value": canonical(bound).decode()},
        {"op": "add", "path": "/immutable", "value": True},
    ]


def main():
    import argparse
    import ssl
    import subprocess
    from pathlib import Path
    from urllib.parse import urlsplit

    from gpu_platform_client.client import Client

    from scripts.exact_artifact_files import read_private

    parser = argparse.ArgumentParser(
        description="Seal one reviewed observer binding after the serving group is submitted."
    )
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--api-ca", type=Path, required=True)
    parser.add_argument("--operator-token-file", type=Path, required=True)
    args = parser.parse_args()
    url = urlsplit(args.api_url)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
    ):
        parser.error("--api-url requires a verified HTTPS endpoint")
    k = ["kubectl", "--kubeconfig", str(args.kubeconfig), "--request-timeout=10s"]
    approval = json.loads(read_private(args.approval, maximum=65536))

    def get(path):
        return json.loads(subprocess.check_output([*k, "get", "--raw", path], timeout=15))

    creds = read_private(args.operator_token_file, maximum=16384).decode().strip()
    trust = ssl.create_default_context(cafile=str(args.api_ca))
    with Client(args.api_url, creds, verify=trust) as central:
        operations = seal_patch(get, approval, central)
        slot = approval["binding_slot"]
        if operations:
            cmd = [
                *k,
                "-n",
                slot["namespace"],
                "patch",
                "configmap",
                "gp-observer-bind-" + uid(slot["s1_uid"]),
                "--type=json",
                "--patch-file=/dev/stdin",
                "-o",
                "name",
            ]
            subprocess.run(cmd, input=canonical(operations), check=True, timeout=15)
        require(not seal_patch(get, approval, central), "ObserverBindingNotConfirmed")
    print(json.dumps({"state": "SubmittedGroupBound", "slot_uid": slot["uid"]}))


if __name__ == "__main__":
    main()
