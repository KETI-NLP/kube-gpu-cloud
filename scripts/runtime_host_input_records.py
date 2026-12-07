"""Check host metadata collected through the management API against the native request."""

import base64
import http.client
import json
import ssl
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256

from gpu_platform_evidence import digest

from scripts.probe_nri_s1_host_impact import verify_host_record
from scripts.runtime_gpu_inventory import inventory
from scripts.runtime_s1_publication import check, read_request
from scripts.verify_nri_s1_node_import import _helper_evidence

MANAGED_NVIDIA = "gpu-platform-nvidia-host-inputs/v1"


def check_managed_placement(prepared, approved):
    for field in ("cluster_uid", "scope_id", "namespace", "gpu_resource"):
        check(prepared[field] == approved[field])
    check(
        (prepared.get("scope_resource_budget") or {}).get("claim_template")
        == (approved.get("scope_resource_budget") or {}).get("claim_template")
    )
    for field in ("object", "handler"):
        check(prepared["runtime_class"][field] == approved["runtime_class"][field])
    for field in ("issued_at", "expires_at"):
        left = datetime.fromisoformat(prepared[field])
        right = datetime.fromisoformat(approved[field])
        check(left.utcoffset() is not None and right.utcoffset() is not None and left == right)


def verified_prepared_access(
    api, post, ref, request, request_uid, system, account, workload, *, clock, prepared_sha
):
    """Bind the normal executor review to the immutable Job template for this prepared pair."""
    from datetime import datetime

    from scripts.runtime_executor_evidence import verified_access

    job_path = f"/apis/batch/v1/namespaces/{workload}/jobs/{ref['name'].rsplit('-', 1)[0]}"
    deadline = None

    def read(path):
        nonlocal deadline
        obj = api(path)
        if path == job_path:
            annotations = obj["spec"]["template"]["metadata"].get("annotations", {})
            if (
                annotations.get("gpu-platform.dev/host-inputs-sha256") != prepared_sha
                or annotations.get("gpu-platform.dev/request-uid") != request_uid
            ):
                raise ValueError("ExecutorReviewBeforeHostPreparation")
            deadline = datetime.fromisoformat(annotations["gpu-platform.dev/approved-until"])
            if clock() >= deadline:
                raise ValueError("PreparedExecutorReviewExpired")
        return obj

    result = verified_access(
        read, post, ref, request, request_uid, system, account, workload, clock=clock
    )
    if deadline is None or clock() >= deadline:
        raise ValueError("PreparedExecutorReviewExpired")
    return result


def managed_node_starts(bundle, expected, request_uid, system, api):
    """Re-read the original Pod receipts and the registered NVIDIA runtime before reservation."""
    from datetime import UTC, datetime

    from scripts.run_original_native_operator import read_dispatched_node_starts
    from scripts.runtime_node_identity import delivery_reports
    from scripts.runtime_s1_publication import request

    fields = {
        "profile",
        "request",
        "request_uid",
        "placement",
        "delivery",
        "release",
        "dispatch_job",
        "ca_sha256",
        "start_hashes",
    }
    check(set(bundle) in (fields, fields | {"observer_inputs"}))
    if "observer_inputs" in bundle:
        observed = bundle["observer_inputs"]
        check(observed["profile"] == "gpu-platform-runtime-host-inputs/v1")
        check(
            all(n["native"]["ca_sha256"] == bundle["ca_sha256"] for n in observed["nodes"].values())
        )
        verify(observed, expected, request_uid, system, api)
    check(bundle["profile"] == MANAGED_NVIDIA and bundle["request_uid"] == request_uid)
    placement = bundle["placement"]
    runtime = placement["runtime"]
    check(
        request(placement, expected["nodes"], expected["attempts"]) == expected == bundle["request"]
    )
    read_request(api, system, request_uid, expected)
    rc = runtime["runtime_class"]
    check(
        rc["handler"] == rc["object"]["name"] == "nvidia"
        and runtime["gpu_resource"] == "nvidia.com/gpu"
    )
    registered = api("/apis/node.k8s.io/v1/runtimeclasses/nvidia")
    check(
        registered["handler"] == "nvidia" and registered["metadata"]["uid"] == rc["object"]["uid"]
    )
    check(not registered["metadata"].get("deletionTimestamp"))
    ns = runtime["namespace"]
    for name, uid in ((ns["name"], ns["uid"]), ("kube-system", expected["cluster_uid"])):
        obj = api("/api/v1/namespaces/" + name)
        check(obj["metadata"]["uid"] == uid and not obj["metadata"].get("deletionTimestamp"))
    for pin in runtime["nodes"]:
        node = api("/api/v1/nodes/" + pin["name"])
        meta, status = node["metadata"], node["status"]
        check(meta["uid"] == pin["uid"] and not meta.get("deletionTimestamp"))
        check(status["nodeInfo"]["bootID"] == expected["nodes"][pin["uid"]])
        check(status["nodeInfo"]["architecture"] == pin["architecture"])
        check(any(c["type"] == "Ready" and c["status"] == "True" for c in status["conditions"]))
        dra = bool((runtime.get("scope_resource_budget") or {}).get("claim_template"))
        inventory(api, node, dra, bundle["delivery"].get("draInventory", {}).get(pin["name"]))
        check(not node["spec"].get("unschedulable"))
        check(any(h.get("name") == "nvidia" for h in status.get("runtimeHandlers", [])))
    delivery = bundle["delivery"]
    check(delivery["originalStart"]["requestUID"] == request_uid)
    reports = delivery_reports(api, placement, system, bundle["release"], delivery)
    starts = read_dispatched_node_starts(
        api,
        system,
        reports,
        bundle["dispatch_job"],
        delivery["startDelivery"]["plan"],
        lambda: datetime.now(UTC),
    )
    check({uid: digest(row) for uid, row in starts.items()} == bundle["start_hashes"])
    read_request(api, system, request_uid, expected)
    return digest(bundle)


def verify(bundle, request, request_uid, system, api):
    if bundle.get("profile") == MANAGED_NVIDIA:
        return managed_node_starts(bundle, request, request_uid, system, api)
    check(set(bundle) == {"profile", "request", "request_uid", "nodes"})
    check(bundle["profile"] == "gpu-platform-runtime-host-inputs/v1")
    check(bundle["request"] == request and bundle["request_uid"] == request_uid)
    read_request(api, system, request_uid, request)
    nodes = bundle["nodes"]
    check(len(nodes) == 2 and nodes.keys() == request["nodes"].keys() == request["attempts"].keys())
    seen = set()
    for uid, row in nodes.items():
        check(set(row) == {"native", "management", "receipt"})
        native, management = row["native"], row["management"]
        check(native["server"] == "https://kubernetes.default.svc:443")
        check(management.keys() == native.keys())
        check(
            all(v == management[k] for k, v in native.items() if k not in {"server", "ca_sha256"})
        )
        receipt = verify_host_record(row["receipt"], management)
        ns = native["trial_namespace"]
        check(native["system_namespace"] == system and native["node_uid"] == uid)
        check(native["trial_namespace_uid"] == request["namespace_uid"])
        check(
            native["cluster_uid"] == request["cluster_uid"]
            and native["boot_id"] == request["nodes"][uid]
        )
        for namespace, pin in (
            (system, native["system_namespace_uid"]),
            (ns, request["namespace_uid"]),
            ("kube-system", request["cluster_uid"]),
        ):
            obj = api("/api/v1/namespaces/" + namespace)["metadata"]
            check(obj["uid"] == pin and not obj.get("deletionTimestamp"))
        name = native["node"]
        node = api("/api/v1/nodes/" + name)
        check(node["metadata"]["uid"] == uid and not node["metadata"].get("deletionTimestamp"))
        info = node["status"]["nodeInfo"]
        check(
            info["bootID"] == native["boot_id"] and info["architecture"] == native["architecture"]
        )
        helper = receipt["helper"]
        check(helper["uid"] not in seen)
        seen.add(helper["uid"])
        current = api(f"/api/v1/namespaces/{helper['namespace']}/pods/{helper['name']}")
        check(_helper_evidence(current, native, expected_uid=helper["uid"]) == helper)
    read_request(api, system, request_uid, request)
    return digest(bundle)


def check_native_ca(bundle, ca_bytes):
    expected = sha256(ca_bytes).hexdigest()
    if bundle.get("profile") == MANAGED_NVIDIA:
        check(bundle["ca_sha256"] == expected)
        return
    check(all(row["native"]["ca_sha256"] == expected for row in bundle["nodes"].values()))


@contextmanager
def management_reads(config_path, ca_sha256):
    """Read fresh Kubernetes objects over a reusable, CA-pinned management connection."""
    original = config_path.read_bytes()
    config = json.loads(original)
    (cluster,) = config["clusters"]
    (user,) = config["users"]
    (context,) = config["contexts"]
    check(context["name"] == config["current-context"])
    check(context["context"]["cluster"] == cluster["name"])
    check(context["context"]["user"] == user["name"] == "management")
    check(set(user["user"]) == {"token"})
    check(set(cluster["cluster"]) == {"server", "certificate-authority-data"})
    check(cluster["cluster"]["server"] == "https://kubernetes.default.svc:443")
    ca = base64.b64decode(cluster["cluster"]["certificate-authority-data"], validate=True)
    check(sha256(ca).hexdigest() == ca_sha256)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    tls.load_verify_locations(cadata=ca.decode("ascii"))
    connection = http.client.HTTPSConnection("kubernetes.default.svc", 443, context=tls, timeout=8)

    def get(path):
        check(path.startswith(("/api/", "/apis/")) and ".." not in path)
        for attempt in range(2):
            check(config_path.read_bytes() == original)
            try:
                connection.request(
                    "GET", path, headers={"Authorization": "Bearer " + user["user"]["token"]}
                )
                response = connection.getresponse()
                break
            except (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                connection.close()
                if attempt:
                    raise
        with response:
            check(response.status == 200)
            raw = response.read(4 * 1048576 + 1)
        check(len(raw) <= 4 * 1048576 and config_path.read_bytes() == original)
        from scripts.run_release_pilot_scope_operator import _unique_json

        return _unique_json(raw, "InvalidManagementRead")

    try:
        yield get
    finally:
        connection.close()


def verify_projected(directory, expected_sha, *, record_path=None):
    import subprocess

    file = record_path or directory / "host-inputs.json"
    bundle = json.loads(file.read_bytes())
    check(digest(bundle) == expected_sha)
    access = json.loads((directory / "access.json").read_bytes())
    config_path = directory / "management.kubeconfig"
    (cluster,) = json.loads(config_path.read_bytes())["clusters"]
    check(cluster["cluster"]["server"] == "https://kubernetes.default.svc:443")
    check_native_ca(
        bundle, base64.b64decode(cluster["cluster"]["certificate-authority-data"], validate=True)
    )
    if bundle.get("profile") == MANAGED_NVIDIA:
        with management_reads(config_path, bundle["ca_sha256"]) as read:
            return verify(
                bundle, access["request"], access["request_uid"], access["namespace"], read
            )

    def get(path):
        return json.loads(
            subprocess.check_output(
                [
                    "kubectl",
                    "--kubeconfig",
                    str(config_path),
                    "--request-timeout=8s",
                    "get",
                    "--raw",
                    path,
                ],
                timeout=12,
            )
        )

    return verify(bundle, access["request"], access["request_uid"], access["namespace"], get)
