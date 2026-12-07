"""Operator-pinned user LWS execution with explicit isolated or gateway route."""

import copy
import hashlib
from datetime import UTC, datetime
from ipaddress import ip_address
from types import SimpleNamespace
from uuid import UUID

from gpu_platform_contracts.dependencies import check_binding_dependencies, check_runtime_class
from gpu_platform_contracts.planning import DraftError, canonical
from gpu_platform_contracts.serving_gateway import serving_route
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from pydantic import ValidationError

from gpu_platform.adapters.lws_runtime import DIGEST, OWNER, SCOPE, LwsRuntime, projected_lws
from gpu_platform.adapters.serving_scope_resources import observe as observe_resources
from gpu_platform.adapters.serving_webhooks import covers
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name
from gpu_platform.domain.serving_resource_budget import quantity


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def resource_policy_snapshot(objects):
    """Health pins policy/identity, not controller RV, managedFields or usage.

    Every object still passes observe_resources first. Launch keeps its stronger
    existing whole-snapshot/used-budget race check; this is not an allocation or
    release observation and must not count already-submitted pods a second time.
    """
    return copy.deepcopy(
        [
            {
                "apiVersion": obj["apiVersion"],
                "kind": obj["kind"],
                "metadata": {
                    key: obj["metadata"].get(key)
                    for key in ("name", "namespace", "uid", "labels", "annotations", "generation")
                },
                "spec": obj["spec"],
            }
            for obj in objects
        ]
    )


def require(condition, code="UserServingRouteChanged"):
    if not condition:
        raise Problem(code, 409, "사용자 추론 실행 범위의 현재 신원/설정이 다릅니다.")


def isolated_network_policy(group, name, *, dns_pod_labels):
    """Exact namespace-wide isolation: only same-group peers and pinned DNS egress."""
    b = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
    peer = {"podSelector": {"matchLabels": {OWNER: str(group["id"])}}}
    return {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {"name": name, "namespace": b.namespace.name},
        "spec": {
            "podSelector": {},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [{"from": [peer]}],
            "egress": [
                {"to": [peer]},
                {
                    "to": [
                        {"ipBlock": {"cidr": f"{ip}/{ip_address(str(ip)).max_prefixlen}"}}
                        for ip in b.network.dns_addresses
                    ]
                    + [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                            },
                            "podSelector": {"matchLabels": dict(dns_pod_labels)},
                        }
                    ],
                    "ports": [{"protocol": p, "port": 53} for p in ("UDP", "TCP")],
                },
            ],
        },
    }


def dependency_paths(b):
    ns = "/api/v1/namespaces/" + b.namespace.name
    paths = [
        "/api/v1/namespaces/kube-system",
        ns,
        ns + "/serviceaccounts/" + b.service_account.name,
        *["/api/v1/nodes/" + n.name for n in b.nodes],
    ]
    if b.queue:
        paths.append("/apis/scheduling.volcano.sh/v1beta1/queues/" + b.queue.name)
    if b.runtime_class is not None:
        paths.append("/apis/node.k8s.io/v1/runtimeclasses/" + b.runtime_class.object.name)
    for ref in b.storage:
        paths.extend(
            [
                ns + "/persistentvolumeclaims/" + ref.claim.name,
                "/api/v1/persistentvolumes/" + ref.volume.name,
            ]
        )
    paths.extend(ns + "/secrets/" + s.object.name for s in b.secrets)
    return list(dict.fromkeys(paths))


def scope_baseline_policy(b, namespace, policies):
    """A pinned, exact product-owned deny-all baseline is not an extra allow policy."""
    from gpu_platform.adapters.serving_gateway_network import check_policy_list
    from gpu_platform.domain.serving_scopes import DIGEST as BASELINE_DIGEST
    from gpu_platform.domain.serving_scopes import OWNER as BASELINE_OWNER
    from gpu_platform.domain.serving_scopes import default_deny, desired_digest

    if b.scope_baseline_policy is None:
        return []
    metadata = namespace["metadata"]
    annotations = metadata.get("annotations", {})
    require(
        metadata.get("name") == b.namespace.name
        and metadata.get("uid") == str(b.namespace.uid)
        and annotations.get(SCOPE) == str(b.scope_id),
        "UserServingScopeBaselineChanged",
    )
    owner = str(UUID(annotations[BASELINE_OWNER]))
    expected = default_deny(b.scope_id, owner, b.namespace.name)
    expected["metadata"]["annotations"][BASELINE_DIGEST] = desired_digest(expected)
    require(
        policies.get("apiVersion") == "networking.k8s.io/v1"
        and policies.get("kind") == "NetworkPolicyList"
        and not policies.get("metadata", {}).get("continue")
        and policies.get("metadata", {}).get("remainingItemCount", 0) == 0
        and isinstance(policies.get("items"), list),
        "UserServingNetworkChanged",
    )
    selected = {
        **policies,
        "items": [
            item
            for item in policies["items"]
            if item.get("metadata", {}).get("name") == b.scope_baseline_policy.name
        ],
    }
    wanted = [(b.scope_baseline_policy, expected)]
    check_policy_list(selected, wanted)
    return wanted


class UserLwsRuntime(LwsRuntime):
    """Use with ServingGroupWorker(..., runtime, authority=runtime).

    The worker journals Create before I/O and owns retry/recovery. This adapter never
    retries POST. Route expiry blocks new launches, not UID-conditional cleanup.
    """

    def __init__(self, api, route, *, clock=None):
        super().__init__(api)
        self.route = serving_route(route)
        self.clock = clock or (lambda: datetime.now(UTC))

    def bound(self, group, *, launch):
        r = self.route
        require(
            all(
                str(group[k]) == str(getattr(r, k))
                for k in ("tenant_id", "project_id", "attempt_id")
            )
            and str(group["id"]) == str(r.group_id)
            and group["binding"]["pool_id"] == str(r.pool_id)
        )
        b = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
        require(digest(b.model_dump(mode="json")) == r.runtime_sha256)
        body = copy.deepcopy(group["compiled_manifest"])
        sha = body["metadata"]["annotations"].pop(DIGEST)
        require(digest(body) == sha == r.manifest_sha256, "UserServingManifestChanged")
        for role in ("leaderTemplate", "workerTemplate"):
            pod = body["spec"]["leaderWorkerTemplate"][role]["spec"]
            expected = b.runtime_class.object.name if b.runtime_class is not None else None
            require(pod.get("runtimeClassName") == expected, "UserServingRuntimeClassChanged")
        scope = group["binding"]
        require(
            str(b.attempt_id) == str(group["attempt_id"])
            and b.deadline == group["deadline"]
            and str(b.cluster_uid) == scope["cluster_uid"]
            and b.namespace.name == scope["namespace"]
            and str(b.namespace.uid) == scope["namespace_uid"]
            and str(b.scope_id) == scope["scope_id"]
            and b.queue is not None
            and b.queue.name == scope["queue"]
            and str(b.queue.uid) == scope["queue_uid"]
            and len(b.nodes) == len(scope["ranks"]) == 2
            and all(
                (n.name, str(n.uid), n.architecture)
                == (v["node_name"], v["node_uid"], v["architecture"])
                for n, v in zip(b.nodes, scope["ranks"], strict=True)
            )
        )
        has_gateway = "user_gateway" in group["binding"]
        require(
            has_gateway
            == (r.contract in {"user-serving-gateway-route-v1", "user-serving-control-route-v1"}),
            "UserServingGatewayRouteRequired",
        )
        if has_gateway:
            expected_route = (
                "user-serving-control-route-v1"
                if group["binding"]["user_gateway"]["contract"]
                in {
                    "user-serving-control-gateway-binding-v1",
                    "user-serving-control-gateway-binding-v2",
                }
                else "user-serving-gateway-route-v1"
            )
            require(r.contract == expected_route, "UserServingGatewayRouteRequired")
        if launch:
            now = self.clock()
            require(
                r.issued_at <= now < r.expires_at <= b.deadline
                and b.issued_at <= now < b.expires_at
                and now < group["start_before"] < b.deadline
                and (b.deadline - now).total_seconds() <= 900,
                "UserServingRouteExpired",
            )
        return b

    def scope(self, group, *, launch=False):
        self.bound(group, launch=launch)
        super().scope(group, launch=launch)

    def check(self, group):
        """Live reads before journal issue and again immediately before the only POST."""
        try:
            return self._check(group)
        except (DraftError, ValidationError, KeyError, TypeError, ValueError, AttributeError):
            raise Problem(
                "UserServingDependenciesInvalid",
                409,
                "실행 의존 객체의 계약/신원을 확인하지 못했습니다.",
            ) from None

    def check_current(self, group):
        """Recheck current route dependencies for calls without reopening the start window."""
        try:
            require(
                self.route.issued_at <= self.clock() < self.route.expires_at <= group["deadline"],
                "UserServingRouteExpired",
            )
            value = self._check(group, launch=False)
            require(self.clock() < self.route.expires_at, "UserServingRouteExpired")
            return value
        except (DraftError, ValidationError, KeyError, TypeError, ValueError, AttributeError):
            raise Problem(
                "UserServingDependenciesInvalid",
                409,
                "현재 gateway 의존 객체를 확인하지 못했습니다.",
            ) from None

    def _check(self, group, *, launch=True):
        b = self.bound(group, launch=launch)
        objects = [self.get(path) for path in dependency_paths(b)]
        # Retain only key names, never Secret payload bytes in evidence or errors.
        for obj in objects:
            if obj.get("kind") == "Secret":
                obj["data"] = dict.fromkeys(obj.get("data", {}), "")
        keys: dict[UUID, set[str]] = {s.secret_id: set() for s in b.secrets}
        by_name = {s.object.name: s.secret_id for s in b.secrets}
        for role in ("leaderTemplate", "workerTemplate"):
            pod = group["compiled_manifest"]["spec"]["leaderWorkerTemplate"][role]["spec"]
            for env in pod["containers"][0].get("env", []):
                secret = env.get("valueFrom", {}).get("secretKeyRef")
                if secret:
                    keys[by_name[secret["name"]]].add(secret["key"])
        result = check_binding_dependencies(b, objects, keys, scope_annotation=SCOPE)
        namespace = next(
            o
            for o in objects
            if o.get("kind") == "Namespace" and o["metadata"]["name"] == b.namespace.name
        )
        pods = [
            group["compiled_manifest"]["spec"]["leaderWorkerTemplate"][role]["spec"]
            for role in ("leaderTemplate", "workerTemplate")
        ]
        # The route pins this immutable compilation; no new draft/ledger is introduced.
        intent = None
        if b.scope_resource_budget is not None:
            resources = pods[0]["containers"][0]["resources"]["requests"]
            intent = SimpleNamespace(
                cpu_millicores_per_node=quantity(resources["cpu"]) * 1000,
                memory_bytes_per_node=quantity(resources["memory"]),
                gpu_per_node=1
                if b.scope_resource_budget.claim_template
                else quantity(resources["nvidia.com/gpu"]),
            )
        before_budget = observe_resources(self.get, b, namespace, pods, intent, launch=launch)
        for pin in self.route.lws_webhooks:
            plural = (
                "mutatingwebhookconfigurations"
                if pin.kind == "MutatingWebhookConfiguration"
                else "validatingwebhookconfigurations"
            )
            webhook = self.get(
                "/apis/admissionregistration.k8s.io/v1/" + plural + "/" + pin.object.name
            )
            require(
                webhook.get("apiVersion") == "admissionregistration.k8s.io/v1"
                and webhook.get("kind") == pin.kind
                and webhook["metadata"].get("name") == pin.object.name
                and webhook["metadata"].get("uid") == str(pin.object.uid)
                and not webhook["metadata"].get("deletionTimestamp")
                and digest(webhook["webhooks"]) == pin.webhooks_sha256
                and covers(webhook["webhooks"], group, namespace["metadata"].get("labels", {})),
                "UserServingWebhookChanged",
            )
        dns = self.get("/api/v1/namespaces/kube-system/services/" + self.route.dns_service.name)
        require(
            dns.get("apiVersion") == "v1"
            and dns.get("kind") == "Service"
            and dns["metadata"].get("name") == self.route.dns_service.name
            and dns["metadata"].get("namespace") == "kube-system"
            and dns["metadata"].get("uid") == str(self.route.dns_service.uid)
            and not dns["metadata"].get("deletionTimestamp")
            and digest(dns["spec"]) == self.route.dns_spec_sha256
            and dns["spec"].get("selector") == self.route.dns_pod_labels
            and dns["spec"].get("type", "ClusterIP") == "ClusterIP"
            and set(dns["spec"].get("clusterIPs", [dns["spec"].get("clusterIP")]))
            == {str(ip) for ip in b.network.dns_addresses}
            and {(p.get("protocol", "TCP"), p.get("port")) for p in dns["spec"].get("ports", [])}
            >= {("UDP", 53), ("TCP", 53)},
            "UserServingDNSChanged",
        )
        for controller_pin in self.route.controllers:
            ns = self.get("/api/v1/namespaces/" + controller_pin.namespace.name)
            require(
                ns["metadata"]["uid"] == str(controller_pin.namespace.uid)
                and not ns["metadata"].get("deletionTimestamp")
            )
            obj = self.get(
                "/apis/apps/v1/namespaces/"
                + controller_pin.namespace.name
                + "/deployments/"
                + controller_pin.deployment.name
            )
            meta, status = obj["metadata"], obj.get("status", {})
            replicas = obj["spec"].get("replicas", 1)
            require(
                obj.get("apiVersion") == "apps/v1"
                and obj.get("kind") == "Deployment"
                and meta.get("namespace") == controller_pin.namespace.name
                and meta.get("name") == controller_pin.deployment.name
                and meta.get("uid") == str(controller_pin.deployment.uid)
                and not meta.get("deletionTimestamp")
                and digest(obj["spec"]) == controller_pin.spec_sha256
                and type(meta.get("generation")) is int
                and status.get("observedGeneration") == meta["generation"]
                and type(replicas) is int
                and replicas > 0
                and all(
                    status.get(k) == replicas
                    for k in ("replicas", "updatedReplicas", "readyReplicas", "availableReplicas")
                )
                and status.get("unavailableReplicas", 0) == 0,
                "UserServingControllerChanged",
            )
        path = "/apis/networking.k8s.io/v1/namespaces/" + b.namespace.name + "/networkpolicies"
        policies = self.get(path)
        from gpu_platform.adapters.serving_gateway_network import check_gateway, check_policy_list
        from gpu_platform.adapters.serving_gateway_network import policies as gateway_policies

        expected = isolated_network_policy(
            group, self.route.network_policy.name, dns_pod_labels=self.route.dns_pod_labels
        )
        wanted = [
            (self.route.network_policy, expected),
            *scope_baseline_policy(b, namespace, policies),
        ]
        if self.route.contract in {
            "user-serving-gateway-route-v1",
            "user-serving-control-route-v1",
        }:
            ingress = check_gateway(self.get, group)
            engine, client = gateway_policies(
                group,
                ingress,
                gateway_name=self.route.gateway_policy.name,
                client_name=self.route.client_policy.name,
                dns_pod_labels=self.route.dns_pod_labels,
            )
            wanted.append((self.route.gateway_policy, engine))
            check_policy_list(
                self.get(
                    "/apis/networking.k8s.io/v1/namespaces/"
                    + ingress.namespace.name
                    + "/networkpolicies"
                ),
                [(self.route.client_policy, client)],
            )
        check_policy_list(policies, wanted)
        if before_budget is not None:
            current_ns = self.get("/api/v1/namespaces/" + b.namespace.name)
            after_budget = observe_resources(self.get, b, current_ns, pods, intent, launch=launch)
            require(
                after_budget == before_budget
                if launch
                else resource_policy_snapshot(after_budget)
                == resource_policy_snapshot(before_budget),
                "UserServingScopeBudgetChanged",
            )
        self.bound(group, launch=launch)  # Network reads cannot extend the start window.
        return {
            **result,
            "state": "UserServingDependenciesMatched",
            "live_verified": True,
            "admitted": False,
        }

    def create(self, group):
        self.check(group)
        target = self.path(group) + "/" + group_name(group["id"])
        status, _ = self.api.request("GET", target)
        require(status == 404, "ServingNameOccupied")
        b = self.bound(group, launch=True)
        if b.runtime_class is not None:
            # This last read detects replacement during the preceding I/O.
            # It is NOT a cluster-wide atomic fence or proof of the handler.
            try:
                check_runtime_class(
                    b.runtime_class,
                    self.get("/apis/node.k8s.io/v1/runtimeclasses/" + b.runtime_class.object.name),
                )
            except DraftError:
                raise Problem(
                    "UserServingRuntimeClassChanged", 409, "실행기 신원을 확인하지 못했습니다."
                ) from None
            self.bound(group, launch=True)
        body = copy.deepcopy(group["compiled_manifest"])
        status, obj = self.api.request("POST", self.path(group), body)
        require(status == 201, "ServingCreateUnverified")
        self.owned(group, obj)
        require(projected_lws(body, obj), "ServingManifestChanged")
        return {"lws_uid": obj["metadata"]["uid"]}

    def recover_object(self, group):
        """Two current GETs of the original manifest; logical UID for cleanup only.

        No POST/DELETE, deadline extension, new admission, Ready or physical
        inference. The service separately requires cancelled Unknown history.
        """
        try:
            return self._recover_object(group)
        except (DraftError, ValidationError, KeyError, TypeError, ValueError, AttributeError):
            raise Problem(
                "UserServingRecoveryObjectInvalid",
                409,
                "정리할 현재 객체의 계약/신원을 확인하지 못했습니다.",
            ) from None

    def _recover_object(self, group):
        from gpu_platform.adapters.serving_graph import metadata

        self.scope(group, launch=False)
        path = self.path(group) + "/" + group_name(group["id"])
        previous = None
        for _ in range(2):
            obj = self.get(path)
            meta = metadata(
                obj, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", group["binding"]["namespace"]
            )
            require(
                type(meta.get("generation")) is int and meta["generation"] >= 1,
                "UserServingRecoveryObjectInvalid",
            )
            self.owned(group, obj)
            require(projected_lws(group["compiled_manifest"], obj), "ServingManifestChanged")
            current = {
                "uid": meta["uid"],
                "generation": meta["generation"],
                "spec": obj["spec"],
                "labels": meta.get("labels", {}),
                "annotations": meta.get("annotations", {}),
                "owners": meta.get("ownerReferences", []),
            }
            require(previous is None or current == previous, "UserServingRecoveryObjectChanged")
            previous = current
        # Repeat current namespace/cluster ownership after I/O. No launch gates.
        self.scope(group, launch=False)
        assert previous is not None
        return {"lws_uid": previous["uid"], "object_sha256": digest(previous)}
