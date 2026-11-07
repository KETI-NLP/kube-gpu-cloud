"""Current pre-Create Pod ownership against central preparation, NOT GPU rights."""

import os
import re
from copy import deepcopy
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_pod_quantity import quantity, quantity_field
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget


class RuntimeMemberError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalMemberUnavailable")


def check(value):
    if not value:
        raise RuntimeMemberError()


def name(value):
    check(type(value) is str and re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", value))
    return value


def projected(expected, actual, path=()):
    if type(expected) is dict:
        return type(actual) is dict and all(
            k in actual and projected(v, actual[k], (*path, k)) for k, v in expected.items()
        )
    if type(expected) is list:
        return (
            type(actual) is list
            and len(expected) == len(actual)
            and all(
                projected(a, b, (*path, i))
                for i, (a, b) in enumerate(zip(expected, actual, strict=True))
            )
        )
    if quantity_field(path):
        try:
            return quantity(expected) == quantity(actual)
        except ValueError:
            return False
    return type(expected) is type(actual) and expected == actual


def _pod_namespace_defaults(expected, actual):
    """Compare ONLY PodSpec's three non-pointer false/omitempty fields.

    Kubernetes omits these bools when false. Do not default arbitrary fields,
    pointer bools, explicit null/zero, or expected True. Keep both original
    objects/hashes and the later exact before/after spec comparison unchanged.
    """
    check(type(expected) is dict and type(actual) is dict)
    value = deepcopy(actual)
    for field in ("hostNetwork", "hostPID", "hostIPC"):
        if expected.get(field) is False and field not in actual:
            value[field] = False
    return value


def metadata(obj, api, kind, namespace=None):
    check(type(obj) is dict and obj.get("apiVersion") == api and obj.get("kind") == kind)
    m = obj["metadata"]
    check(str(UUID(m["uid"])) == m["uid"] and not m.get("deletionTimestamp"))
    name(m["name"])
    check(type(m.get("resourceVersion")) is str and bool(m["resourceVersion"]))
    if namespace is not None:
        check(m.get("namespace") == namespace)
    return m


def validate_store_receipt(target, receipt):
    """Closed original store identity only; no current Pod/native authority."""
    check(type(target) in {RuntimeTarget, SandboxMemberTarget})
    check(
        type(receipt) is dict
        and set(receipt)
        == {
            "namespace",
            "container_id",
            "kind",
            "runtime",
            "pod_namespace",
            "pod_name",
            "pod_uid",
            "container_record_sha256",
            "sandbox_record_sha256",
        }
        | ({"sandbox_id", "container_name"} if type(target) is RuntimeTarget else set())
    )
    check(receipt["namespace"] == "k8s.io")
    sha(receipt["container_id"])
    check(receipt["pod_uid"] == target.pod_uid)
    check(receipt["pod_namespace"] == target.binding.namespace.name)
    check(receipt["runtime"] == "io.containerd.gpu-platform.v1")
    if type(target) is SandboxMemberTarget:
        check(receipt["kind"] == "sandbox")
    else:
        check(receipt["container_id"] == target.container_id)
        check(receipt["kind"] == "container" and receipt["container_name"] == "engine")
        sha(receipt["sandbox_id"])
    name(receipt["pod_name"])
    sha(receipt["container_record_sha256"])
    sha(receipt["sandbox_record_sha256"])


class OriginalMemberGraph:
    """Installer-owned target/central data/TLS client; no Ready or CID discovery.

    Actual ORIGINAL daemon supplies the store receipt on authenticated Begin.
    Caller owns the SAME creator lease; central/native current stay mandatory.
    This verifies identity only. It never creates a member, listener or authority.
    """

    def __init__(self, target, prepared, upstream):
        try:
            check(type(target) in {RuntimeTarget, SandboxMemberTarget})
            check(type(prepared) is PreparedRuntimeMember)
            check(type(upstream) is KubernetesHTTPS and prepared.target_sha256 == target.sha256)
            member = prepared.record()
            check(member["group_id"] == target.group_id)
            check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
            check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
            runtime = target.binding.runtime_class
            check(
                runtime is not None and member["runtime_class"] == runtime.model_dump(mode="json")
            )
            check(digest(member["template"]) == member["template_sha256"])
            check(str(UUID(member["lws_uid"])) == member["lws_uid"])
            self.target, self.prepared, self.upstream = target, prepared, upstream
            self.transport_policy = self._transport_policy()
            check(upstream.config["cluster_uid"] == target.scope.cluster_uid)
            check(upstream.config["namespace"] == target.binding.namespace.name)
            check(upstream.config["namespace_uid"] == str(target.binding.namespace.uid))
            self.pid = os.getpid()
            self.policy = target.sha256, prepared, upstream, self.pid
            self.receipt = None
            self.receipt_pin = None
            self.attempted = False
        except Exception:
            raise RuntimeMemberError() from None

    def _get(self, path):
        value = self.upstream.request("GET", path)
        check(type(value) is dict and len(canonical(value)) <= 1048576)
        return value

    def _transport_policy(self):
        return tuple(
            self.upstream.config[k]
            for k in (
                "server",
                "ca_sha256",
                "token_file",
                "cluster_uid",
                "namespace",
                "namespace_uid",
            )
        )

    def accept(self, receipt):
        try:
            check(not self.attempted)
            self.attempted = True  # Loss/change never permits a fresh identity.
            check(self.transport_policy == self._transport_policy())
            validate_store_receipt(self.target, receipt)
            self.receipt = canonical(receipt)
            self.receipt_pin = self.receipt
            self.current()
        except Exception:
            raise RuntimeMemberError() from None

    def current(self):
        try:
            check(
                self.pid == os.getpid()
                and self.policy == (self.target.sha256, self.prepared, self.upstream, self.pid)
            )
            check(self.transport_policy == self._transport_policy())
            if self.receipt is None:
                check(not self.attempted)
                return  # No daemon receipt BEFORE Begin; never a grant.
            from gpu_platform_agent.strict_json import decode_json

            check(self.attempted and self.receipt == self.receipt_pin)
            r = decode_json(self.receipt, "original member")
            self._member_graph(r["pod_name"])
        except Exception:
            raise RuntimeMemberError() from None

    def before_store(self, pod_name):
        """Same actual graph BEFORE receipt/CID acceptance; no synthetic receipt.

        Only original sandbox preparation may use this under its existing lease
        and current central checks. Does not mark attempted or bind a CID.
        """
        try:
            check(type(self.target) is SandboxMemberTarget)
            check(not self.attempted and self.receipt is self.receipt_pin is None)
            self.current()  # Original identity/policy/transport, no receipt yet.
            pod = self._member_graph(name(pod_name))
            self.current()
            check(not self.attempted and self.receipt is self.receipt_pin is None)
            return canonical(pod)  # Detached metadata only, never a native grant.
        except Exception:
            raise RuntimeMemberError() from None

    def before_enrollment(self, receipt):
        """Check original GPU store metadata before member construction only.

        Caller retains SAME authenticated enrollment receipt/lease. This does
        not accept or discover a CID, change graph state, or grant native rights.
        """
        try:
            check(type(self.target) is RuntimeTarget)
            check(not self.attempted and self.receipt is self.receipt_pin is None)
            validate_store_receipt(self.target, receipt)
            raw = canonical(receipt)
            self.current()
            self._member_graph(receipt["pod_name"])
            self.current()
            check(raw == canonical(receipt))
            check(not self.attempted and self.receipt is self.receipt_pin is None)
        except Exception:
            raise RuntimeMemberError() from None

    def _member_graph(self, pod_name):
        """One verifier for pre-store and accepted original member metadata."""
        try:
            member, target = self.prepared.record(), self.target
            ns = name(member["namespace"]["name"])
            for namespace, uid in (
                ("kube-system", target.scope.cluster_uid),
                (ns, member["namespace"]["uid"]),
            ):
                obj = self._get("/api/v1/namespaces/" + namespace)
                check(metadata(obj, "v1", "Namespace")["uid"] == uid)
                if namespace == ns:
                    check(
                        obj["metadata"].get("annotations", {}).get("gpu-platform.dev/serving-scope")
                        == str(target.binding.scope_id)
                    )
            node = member["node"]
            obj = self._get("/api/v1/nodes/" + name(node["name"]))
            check(metadata(obj, "v1", "Node")["uid"] == node["uid"])
            check(
                obj["metadata"].get("labels", {}).get("kubernetes.io/arch") == node["architecture"]
            )
            runtime = member["runtime_class"]
            rc = self._get("/apis/node.k8s.io/v1/runtimeclasses/" + name(runtime["object"]["name"]))
            check(metadata(rc, "node.k8s.io/v1", "RuntimeClass")["uid"] == runtime["object"]["uid"])
            check(rc.get("handler") == runtime["handler"])
            lws_name = "gp-group-" + UUID(member["group_id"]).hex
            lws = self._get(
                "/apis/leaderworkerset.x-k8s.io/v1/namespaces/"
                + ns
                + "/leaderworkersets/"
                + lws_name
            )
            lm = metadata(lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", ns)
            check(lm["uid"] == member["lws_uid"] and lm["name"] == lws_name)
            check(
                lm.get("annotations", {}).get("gpu-platform.dev/group-attempt") == target.group_id
            )
            check(
                lws["spec"].get("replicas") == 1
                and lws["spec"]["leaderWorkerTemplate"]["size"] == 2
            )
            template_name = "leaderTemplate" if target.rank == 0 else "workerTemplate"
            template = deepcopy(lws["spec"]["leaderWorkerTemplate"][template_name])
            template["spec"] = _pod_namespace_defaults(member["template"]["spec"], template["spec"])
            check(projected(member["template"], template))
            pod = self._get("/api/v1/namespaces/" + ns + "/pods/" + pod_name)
            pm = metadata(pod, "v1", "Pod", ns)
            check(pm["uid"] == target.pod_uid and pm["name"] == pod_name)
            labels = pm.get("labels", {})
            check(labels.get("leaderworkerset.sigs.k8s.io/name") == lws_name)
            check(labels.get("leaderworkerset.sigs.k8s.io/group-index") == "0")
            check(labels.get("leaderworkerset.sigs.k8s.io/worker-index") == str(target.rank))
            check(projected(member["template"]["metadata"].get("labels", {}), labels))
            spec, expected = pod["spec"], member["template"]["spec"]
            checked_spec = _pod_namespace_defaults(expected, spec)
            for container in checked_spec["containers"]:
                declared_names = {item["name"] for item in expected["containers"][0].get("env", [])}
                env = container.get("env", [])
                check(len({item["name"] for item in env}) == len(env))
                for item in env:
                    if item["name"] not in declared_names:
                        check(
                            item["name"]
                            in {"LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"}
                        )
                        check(set(item) == {"name", "value"} and type(item["value"]) is str)
                        if item["name"] == "LWS_WORKER_INDEX":
                            check(item["value"] == str(target.rank))
                        if item["name"] == "LWS_GROUP_SIZE":
                            check(item["value"] == "2")
                container["env"] = [item for item in env if item["name"] in declared_names]
            check(spec.get("nodeName") == node["name"] and projected(expected, checked_spec))
            check(len(spec["containers"]) == 1 and spec["containers"][0]["name"] == "engine")
            check(not spec.get("initContainers") and not spec.get("ephemeralContainers"))
            for key in ("hostNetwork", "hostPID", "hostIPC", "shareProcessNamespace"):
                check(spec.get(key, False) is False)
            current = pod
            visited: set[str] = set()
            while current["metadata"]["uid"] != member["lws_uid"]:
                uid = current["metadata"]["uid"]
                check(uid not in visited and len(visited) < 4)
                visited.add(uid)
                owners = [
                    o
                    for o in current["metadata"].get("ownerReferences", [])
                    if o.get("controller") is True
                ]
                check(len(owners) == 1)
                owner = owners[0]
                if owner.get("uid") == member["lws_uid"]:
                    parent, api, kind = lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet"
                else:
                    pair = owner.get("apiVersion"), owner.get("kind")
                    check(pair in {("apps/v1", "StatefulSet"), ("v1", "Pod")})
                    prefix = (
                        "/apis/apps/v1/namespaces/" + ns + "/statefulsets/"
                        if pair[1] == "StatefulSet"
                        else "/api/v1/namespaces/" + ns + "/pods/"
                    )
                    parent = self._get(prefix + name(owner["name"]))
                    api, kind = pair
                parent_meta = metadata(parent, api, kind, ns)
                check(
                    (
                        owner.get("uid"),
                        owner.get("name"),
                        owner.get("apiVersion"),
                        owner.get("kind"),
                    )
                    == (parent_meta["uid"], parent_meta["name"], api, kind)
                )
                current = parent
            # Read actual SAME Pod/LWS again: no mixed owner/spec across I/O.
            after = self._get("/api/v1/namespaces/" + ns + "/pods/" + pod_name)

            def identity(value):
                m = value["metadata"]
                result = {
                    k: m.get(k)
                    for k in ("uid", "name", "namespace", "ownerReferences", "deletionTimestamp")
                }
                for key, prefixes in (
                    ("labels", ("gpu-platform.dev/", "leaderworkerset.sigs.k8s.io/")),
                    ("annotations", ("gpu-platform.dev/",)),
                ):
                    result[key] = {
                        k: v for k, v in m.get(key, {}).items() if k.startswith(prefixes)
                    }
                return result

            metadata(after, "v1", "Pod", ns)
            check(identity(after) == identity(pod) and after["spec"] == pod["spec"])
            after_lws = self._get(
                "/apis/leaderworkerset.x-k8s.io/v1/namespaces/"
                + ns
                + "/leaderworkersets/"
                + lws_name
            )
            metadata(after_lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", ns)
            check(identity(after_lws) == identity(lws) and after_lws["spec"] == lws["spec"])
            # Return the LAST verified read: non-platform labels/annotations
            # are not graph authority, but the original CRI packet check needs
            # current full maps, not the earlier request metadata.
            return deepcopy(after)
        except Exception:
            raise RuntimeMemberError() from None
