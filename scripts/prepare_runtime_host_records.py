"""Publish the two verified management observations for one native start request."""

import argparse
import base64
import json
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from gpu_platform_evidence import canonical, digest

from scripts.exact_artifact_files import read_private
from scripts.runtime_host_input_records import MANAGED_NVIDIA, check_native_ca, verify
from scripts.runtime_s1_publication import check


def observer_inputs(plan, pairs):
    request = plan["request"]
    bundle = dict(
        profile="gpu-platform-runtime-host-inputs/v1",
        request=request,
        request_uid=plan["request_uid"],
        nodes={},
    )
    for native, management, receipt in pairs:
        uid = native["node_uid"]
        check(uid not in bundle["nodes"])
        bundle["nodes"][uid] = dict(native=native, management=management, receipt=receipt)

    check(len(bundle["nodes"]) == 2 and bundle["nodes"].keys() == request["nodes"].keys())
    return bundle


def publish(plan, pairs, query):
    return publish_bundle(plan, observer_inputs(plan, pairs), query)


def publish_bundle(plan, bundle, query):
    namespace, request = plan["system_namespace"], plan["request"]

    def get(path):
        return json.loads(query(["get", "--raw", path]))

    ca = get(f"/api/v1/namespaces/{namespace}/configmaps/kube-root-ca.crt")
    check_native_ca(bundle, ca["data"]["ca.crt"].encode())
    sha = verify(bundle, request, plan["request_uid"], namespace, get)
    name = f"gp-host-input-{sha[:32]}.{sha[32:]}"
    data = {"host-inputs.json": base64.b64encode(canonical(bundle)).decode("ascii")}
    secret = dict(
        apiVersion="v1",
        kind="Secret",
        type="Opaque",
        immutable=True,
        metadata=dict(name=name, namespace=namespace),
        data=data,
    )
    read = ["get", "secret", name, "-n", namespace, "--ignore-not-found", "-o", "json"]
    if not query(read):
        create = ["create", "-f", "-", "-o", "name"]
        query([*create, "--dry-run=server"], canonical(secret))
        try:
            query(create, canonical(secret))
        except subprocess.CalledProcessError:
            if not query(read):
                raise
    installed = json.loads(query(read))
    check(installed["immutable"] is True and installed["data"] == data)
    check(installed["metadata"]["name"] == name and installed["metadata"]["namespace"] == namespace)
    check(not installed["metadata"].get("deletionTimestamp"))
    check(verify(bundle, request, plan["request_uid"], namespace, get) == sha)
    return dict(
        name=name, uid=installed["metadata"]["uid"], sha256=sha, request_uid=plan["request_uid"]
    )


def publish_nvidia(
    plan,
    placement,
    delivery,
    release,
    dispatch_job,
    query,
    *,
    refresh_release=None,
    observations=None,
):
    from scripts.run_original_native_operator import read_dispatched_node_starts
    from scripts.runtime_node_identity import delivery_reports

    def get(path):
        return json.loads(query(["get", "--raw", path]))

    system = plan["system_namespace"]
    # Store only the public fields consumed by the review verifier.
    refresh = delivery.get("identityRefresh")
    inventory = delivery.get("draInventory")
    delivery = {
        k: delivery[k]
        for k in ("deploymentID", "s1Attempts", "image", "startDelivery", "originalStart")
    }
    if inventory is not None:
        delivery["draInventory"] = inventory
    if refresh_release is not None:
        check(refresh is None)
        selector = "gpu-platform.dev/start-input-refresh=" + plan["request"]["deployment_id"]
        pods = json.loads(query(["-n", system, "get", "pods", "-l", selector, "-o", "json"]))[
            "items"
        ]
        check(len(pods) == 2)
        pins = {}
        for pod in pods:
            meta = pod["metadata"]
            (owner,) = meta["ownerReferences"]
            check(
                owner["kind"] == "Job"
                and owner.get("controller") is True
                and not meta.get("deletionTimestamp")
            )
            node = pod["spec"]["nodeName"]
            check(node not in pins)
            pins[node] = {"pod_uid": meta["uid"], "job_uid": owner["uid"]}
        refresh = {"release": refresh_release, "pods": pins}
    if refresh is not None:
        delivery["identityRefresh"] = refresh
    reports = delivery_reports(get, placement, system, release, delivery)
    starts = read_dispatched_node_starts(
        get,
        system,
        reports,
        dispatch_job,
        delivery["startDelivery"]["plan"],
        lambda: datetime.now(UTC),
    )
    ca = get(f"/api/v1/namespaces/{system}/configmaps/kube-root-ca.crt")["data"]["ca.crt"]
    bundle = dict(
        profile=MANAGED_NVIDIA,
        request=plan["request"],
        request_uid=plan["request_uid"],
        placement=placement,
        delivery=delivery,
        release=release,
        dispatch_job=dispatch_job,
        start_hashes={uid: digest(value) for uid, value in starts.items()},
        ca_sha256=sha256(ca.encode()).hexdigest(),
    )
    if observations is not None:
        bundle["observer_inputs"] = observer_inputs(plan, observations)
    return publish_bundle(plan, bundle, query)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True, type=Path)
    parser.add_argument("--review-plan", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--node",
        action="append",
        nargs=3,
        type=Path,
        metavar=("NATIVE_TARGET", "MANAGEMENT_TARGET", "HOST_RECORD"),
    )
    mode.add_argument(
        "--nvidia-dispatch",
        type=Path,
        metavar="JOB_REF",
        help="Pinned name and UID of the completed controller dispatch Job",
    )
    parser.add_argument(
        "--observer-node",
        action="append",
        nargs=3,
        type=Path,
        metavar=("NATIVE_TARGET", "MANAGEMENT_TARGET", "HOST_RECORD"),
    )
    parser.add_argument("--placement", type=Path)
    parser.add_argument("--delivery-values", type=Path)
    parser.add_argument("--delivery-release")
    parser.add_argument(
        "--identity-refresh-release", help="Helm release of the two post-preparation identity Jobs"
    )
    args = parser.parse_args()
    if args.observer_node and (not args.nvidia_dispatch or len(args.observer_node) != 2):
        parser.error("--observer-node requires both records and --nvidia-dispatch")
    if args.identity_refresh_release and not args.nvidia_dispatch:
        parser.error("--identity-refresh-release requires --nvidia-dispatch")
    nvidia_inputs = (args.placement, args.delivery_values, args.delivery_release)
    if (args.nvidia_dispatch and not all(nvidia_inputs)) or (args.node and any(nvidia_inputs)):
        parser.error(
            "NVIDIA dispatch requires --placement, --delivery-values and --delivery-release together"
        )

    def doc(file):
        return json.loads(read_private(file.absolute(), maximum=1048576))

    def query(argv, body=None):
        return subprocess.check_output(
            ["kubectl", "--kubeconfig", str(args.kubeconfig), "--request-timeout=10s", *argv],
            input=body,
            timeout=15,
        )

    plan = doc(args.review_plan)
    if args.nvidia_dispatch:
        result = publish_nvidia(
            plan,
            doc(args.placement),
            doc(args.delivery_values),
            args.delivery_release,
            doc(args.nvidia_dispatch),
            query,
            refresh_release=args.identity_refresh_release,
            observations=[[doc(p) for p in row] for row in args.observer_node]
            if args.observer_node
            else None,
        )
    else:
        result = publish(plan, [[doc(f) for f in row] for row in args.node], query)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
