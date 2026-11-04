"""Fixed-transport GET-only identity check, NOT a termination or allocation proof.

Positive signed kernel-transition and driver journals are checked by the caller.
This adapter only rejects a later node/boot/namespace replacement. No caller URL,
credential, fixture flag, Pod absence or heartbeat can supply those journals.
"""

from gpu_platform_evidence import digest

from gpu_platform.adapters.lws_runtime import LwsRuntime
from gpu_platform.domain.models import Problem


def current(catalog, group, inputs):
    if catalog is None:
        raise Problem("IncidentCurrentUnavailable", 503, "고정 cluster transport가 필요합니다.")
    runtime = group["binding"]["user_runtime"]
    cluster = str(runtime["cluster_uid"])
    api = catalog.transports.get(cluster)
    if api is None:
        raise Problem("IncidentCurrentUnavailable", 503, "고정 cluster transport가 필요합니다.")
    io = LwsRuntime(api)
    cluster_object = io.get("/api/v1/namespaces/kube-system")
    namespace = io.get("/api/v1/namespaces/" + runtime["namespace"]["name"])

    def identity(value, expected):
        meta = value.get("metadata", {})
        if str(meta.get("uid")) != str(expected) or meta.get("deletionTimestamp"):
            raise Problem("IncidentCurrentChanged", 409, "현재 cluster/node 신원이 다릅니다.")

    identity(cluster_object, cluster)
    identity(namespace, runtime["namespace"]["uid"])
    nodes = []
    for original, node in zip(
        sorted(runtime["nodes"], key=lambda n: n["rank"]), inputs, strict=True
    ):
        live = io.get("/api/v1/nodes/" + original["name"])
        identity(live, node["scope"]["node_uid"])
        info = live.get("status", {}).get("nodeInfo", {})
        if (
            info.get("bootID") != node["scope"]["boot_id"]
            or info.get("architecture") != original["architecture"]
        ):
            raise Problem("IncidentCurrentChanged", 409, "서명 After 이후 boot가 변경되었습니다.")
        nodes.append(dict(node_uid=node["scope"]["node_uid"], boot_id=info["bootID"]))
    # Identity rather than heartbeat/resourceVersion: ordinary heartbeats must
    # not require another reboot or mutate the prospective original journals.
    return dict(
        profile="incident-current-kernel-identity/v1",
        cluster_uid=cluster,
        namespace_uid=str(runtime["namespace"]["uid"]),
        nodes=nodes,
        transport_sha256=digest(dict(server=str(api.http.base_url), ca_sha256=api.ca_sha256)),
    )
