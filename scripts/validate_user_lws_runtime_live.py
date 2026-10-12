"""Bounded CPU acceptance of the isolated user LWS adapter, not public serving admission.

New dedicated namespace/Queue/RBAC; no GPU, PVC, host or controller changes.
Operator token bootstraps only. Product adapter uses its own short-lived SA over pinned TLS.
"""

import argparse
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from gateway_live_scope import CLUSTER_UID, Scope, private, save
from gpu_platform.adapters.lws_runtime import DIGEST, SCOPE, LwsHTTPS
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest, isolated_network_policy
from gpu_platform.domain.serving_execution import group_name
from gpu_platform_agent.nri_live_registration import current_lws_snapshot, prepare_live_registration
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from validate_lws_live import RANKS
from validate_reader_provider_live import DIRECT_CA, DIRECT_SERVER

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = """import json,os,socket,time,sys
rank=int(os.environ["LWS_WORKER_INDEX"])
variant=sys.argv[1]
keepalive=int(sys.argv[2])
value=sum(range(5)) if variant=="sum" else sum(i*i for i in range(5))
if rank==0:
    server=socket.socket();server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    server.bind(("0.0.0.0",8080));server.listen(8)
    while True:
        peer,_=server.accept();peer.settimeout(3)
        try:
            body=peer.recv(1024)
            if body:
                remote=json.loads(body)
                result={"user_lws_probe":variant,"rank":0,"result":value+remote["value"]}
                peer.sendall(json.dumps(result).encode());print(json.dumps(result),flush=True)
        finally: peer.close()
else:
    end=time.monotonic()+70
    while True:
        try:
            with socket.create_connection((os.environ["LWS_LEADER_ADDRESS"],8080),timeout=3) as peer:
                peer.sendall(json.dumps({"value":value}).encode())
                result=json.loads(peer.recv(1024));result["rank"]=1
                print(json.dumps(result),flush=True)
            break
        except OSError as error:
            print(json.dumps({"user_lws_event":"peer-retry","error":type(error).__name__}),flush=True)
            if time.monotonic()>end: raise
            time.sleep(1)
    time.sleep(keepalive)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--stack-record", type=Path, required=True)
    parser.add_argument("--variant", choices=("sum", "squares"), required=True)
    parser.add_argument(
        "--gateway",
        action="store_true",
        help="Bounded CPU gateway ingress/TLS positive and negative probes",
    )
    parser.add_argument("--nri-handoff-directory", type=Path)
    parser.add_argument("--nri-build-digest")
    parser.add_argument("--nri-principal")
    parser.add_argument(
        "--nri-node", choices=[r["node_name"] for r in RANKS], default=RANKS[0]["node_name"]
    )
    parser.add_argument("--hold-seconds", type=int, default=0)
    args = parser.parse_args()
    if not 0 <= args.hold_seconds <= 300:
        parser.error("--hold-seconds must be between 0 and 300")
    handoff = args.nri_handoff_directory is not None
    if handoff != bool(args.nri_build_digest) or handoff != bool(args.nri_principal):
        parser.error("NRI handoff directory, build digest, and principal are required together")
    if handoff and args.hold_seconds < 30:
        parser.error("NRI handoff requires at least 30 hold seconds")
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    scope = Scope(args.kubeconfig, args.directory)
    tag = uuid4().hex[:10]
    namespace = "gp-serving-user-" + tag
    base = "/api/v1/namespaces/" + namespace
    record = {
        "started_at": datetime.now(UTC).isoformat(),
        "namespace": namespace,
        "variant": args.variant,
        "gpu_requests": 0,
        "created": [],
        "cleanup": [],
        "remaining": [],
        "passed": False,
        "public_admission": False,
        "credit_settled": False,
        "gateway_probe": args.gateway,
    }
    output = args.directory / "result.json"
    api, runtime, group = None, None, None

    def stage(name, **values):
        record.setdefault("stages", []).append({"name": name, **values})
        save(output, record)
        print(name, flush=True)

    def create(path, body):
        record["uncertain_create"] = {"path": path + "/" + body["metadata"]["name"]}
        save(output, record)
        obj = scope.call("POST", path, body)
        if body.get("kind") == "NetworkPolicy":
            record.setdefault("network_policies", []).append(
                {"requested": body, "observed_spec": obj["spec"]}
            )
        record["created"].append(
            {"path": path + "/" + obj["metadata"]["name"], "uid": obj["metadata"]["uid"]}
        )
        record["uncertain_create"] = None
        save(output, record)
        return obj

    def ref(obj):
        return {k: obj["metadata"][k] for k in ("name", "uid")}

    def wait(fn, predicate, seconds=80):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            value = fn()
            if predicate(value):
                return value
            time.sleep(1)
        raise TimeoutError("bounded user LWS acceptance")

    def meta(name):
        return {"name": name, "namespace": namespace}

    try:
        scope.inspect()
        stack = json.loads(args.stack_record.read_text())
        pins = []
        roles = {
            "lws-controller-manager": "lws",
            "volcano-scheduler": "volcano-scheduler",
            "volcano-controllers": "volcano-controller",
            "volcano-admission": "volcano-admission",
        }
        for item in stack["created"]:
            if item["kind"] != "Deployment":
                continue
            obj = scope.call("GET", item["path"])
            if obj["metadata"]["uid"] != item["uid"]:
                raise ValueError("controller UID changed")
            ns = scope.call("GET", "/api/v1/namespaces/" + obj["metadata"]["namespace"])
            pins.append(
                {
                    "role": roles[obj["metadata"]["name"]],
                    "namespace": ref(ns),
                    "deployment": ref(obj),
                    "spec_sha256": digest(obj["spec"]),
                }
            )
        webhooks = []
        for item in stack["created"]:
            if item["kind"] not in {
                "MutatingWebhookConfiguration",
                "ValidatingWebhookConfiguration",
            } or not item["path"].split("/")[-1].startswith("lws-"):
                continue
            obj = scope.call("GET", item["path"])
            if obj["metadata"]["uid"] != item["uid"]:
                raise ValueError("webhook UID changed")
            webhooks.append(
                {
                    "kind": obj["kind"],
                    "object": ref(obj),
                    "webhooks_sha256": digest(obj["webhooks"]),
                }
            )
        nodes = []
        nri_node_pins = {}
        for i, rank in enumerate(RANKS):
            node = scope.call("GET", "/api/v1/nodes/" + rank["node_name"])
            conditions = {c["type"]: c["status"] for c in node["status"]["conditions"]}
            if (
                node["metadata"]["uid"] != rank["node_uid"]
                or conditions.get("Ready") != "True"
                or any(
                    conditions.get(k) != "False"
                    for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
                )
                or node.get("spec", {}).get("unschedulable")
                or node.get("spec", {}).get("taints")
                or not any(
                    rank["probe_image"] in x["names"] for x in node["status"].get("images", [])
                )
            ):
                raise ValueError("node health/UID/cache changed")
            nodes.append({**ref(node), "rank": i, "architecture": rank["architecture"]})
            nri_node_pins[node["metadata"]["name"]] = {
                **ref(node),
                "boot_id": node["status"]["nodeInfo"]["bootID"],
                "runtime": node["status"]["nodeInfo"]["containerRuntimeVersion"],
            }
        dns_items = scope.call(
            "GET", "/api/v1/namespaces/kube-system/services?labelSelector=k8s-app%3Dkube-dns"
        )["items"]
        if len(dns_items) != 1:
            raise ValueError("one explicit DNS service required")
        dns_service = dns_items[0]
        dns = dns_service["spec"].get("clusterIPs", [dns_service["spec"]["clusterIP"]])
        stage("preflight", nodes=nodes, controllers=pins, nri_node_pins=nri_node_pins)
        scope_id = str(uuid4())
        ns = create(
            "/api/v1/namespaces",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": namespace,
                    "annotations": {SCOPE: scope_id},
                    "labels": {
                        "pod-security.kubernetes.io/enforce": "restricted",
                        "gpu-platform.dev/serving-test": "true",
                        "pod-security.kubernetes.io/enforce-version": "v1.34",
                    },
                },
            },
        )
        queue = create(
            "/apis/scheduling.volcano.sh/v1beta1/queues",
            {
                "apiVersion": "scheduling.volcano.sh/v1beta1",
                "kind": "Queue",
                "metadata": {"name": namespace},
                "spec": {
                    "weight": 1,
                    "reclaimable": False,
                    "capability": {"cpu": "500m", "memory": "512Mi", "nvidia.com/gpu": "0"},
                },
            },
        )
        wait(
            lambda: scope.call("GET", "/apis/scheduling.volcano.sh/v1beta1/queues/" + namespace),
            lambda q: q.get("status", {}).get("state") == "Open",
            20,
        )
        sa = create(
            base + "/serviceaccounts",
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": meta("engine"),
                "automountServiceAccountToken": False,
            },
        )
        create(
            base + "/serviceaccounts",
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": meta("executor"),
                "automountServiceAccountToken": False,
            },
        )
        create(
            base + "/resourcequotas",
            {
                "apiVersion": "v1",
                "kind": "ResourceQuota",
                "metadata": meta("bounded"),
                "spec": {
                    "hard": {
                        "requests.cpu": "1",
                        "requests.memory": "1Gi",
                        "requests.nvidia.com/gpu": "0",
                        "pods": "4",
                    }
                },
            },
        )
        policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
        policy["allowed_registries"] = ["nvcr.io"]
        policy["storage_grants"] = []
        policy["secret_grants"] = []
        draft = json.loads((ROOT / "examples/user-workloads/serving-draft.json").read_text())
        s = draft["spec"]
        s["working_directory"] = "/tmp"
        s["max_allocated_seconds"] = 120 + args.hold_seconds
        s["images"] = [
            {"architecture": r["architecture"], "reference": r["probe_image"]} for r in RANKS
        ]
        program = PROGRAM
        program_args = [args.variant, str(180 + args.hold_seconds)]
        if args.gateway:
            from user_gateway_live_probe import ENGINE

            program = ENGINE
            program_args = [args.variant]
        s["argv"] = ["python3", "-u", "-c", program, *program_args]
        draft["options"]["worker_argv"] = s["argv"]
        s["resources"].update(
            gpu_per_node=0,
            gpu_class=None,
            cpu_millicores_per_node=250,
            memory_bytes_per_node=268435456,
        )
        now = datetime.now(UTC)
        deadline = now + timedelta(seconds=150 + args.hold_seconds)
        bound = {
            "tenant_id": str(uuid4()),
            "project_id": s["project_id"],
            "pool_id": s["resources"]["pool_id"],
            "cluster_uid": CLUSTER_UID,
            "namespace": namespace,
            "namespace_uid": ns["metadata"]["uid"],
            "scope_id": scope_id,
            "queue": namespace,
            "queue_uid": queue["metadata"]["uid"],
            "ranks": [{k: r[k] for k in ("node_name", "node_uid", "architecture")} for r in RANKS],
        }
        binding = {
            "contract": "user-workload-binding-v1",
            "revision_sha256": plan_workload(s, policy, now=now)["revision_sha256"],
            "policy_sha256": digest(policy),
            "attempt_id": str(uuid4()),
            "cluster_uid": CLUSTER_UID,
            "namespace": ref(ns),
            "scope_id": scope_id,
            "service_account": ref(sa),
            "queue": ref(queue),
            "nodes": nodes,
            "network": {
                "profile": s["network_profile"],
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": dns,
            },
            "issued_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=120 + args.hold_seconds)).isoformat(),
            "deadline": deadline.isoformat(),
        }
        group = {
            "id": uuid4(),
            "attempt_id": binding["attempt_id"],
            "tenant_id": bound["tenant_id"],
            "project_id": bound["project_id"],
            "binding": bound,
            "start_before": now + timedelta(seconds=30),
            "deadline": deadline,
            "lws_uid": None,
        }
        gateway, gateway_pins, gateway_pods = None, {}, []
        if args.gateway:
            from user_gateway_live_probe import prepare as prepare_gateway

            gateway, gateway_pins, gateway_pods = prepare_gateway(
                create,
                lambda p: scope.call("GET", p),
                args.directory,
                group,
                binding,
                dns_service,
                args.variant,
            )
        group["compiled_manifest"] = compile_user_group(
            group, draft, policy, binding, now=datetime.now(UTC), gateway=gateway
        )
        bound["user_runtime"] = binding
        net = create(
            "/apis/networking.k8s.io/v1/namespaces/" + namespace + "/networkpolicies",
            isolated_network_policy(
                group, "isolate", dns_pod_labels=dns_service["spec"]["selector"]
            ),
        )
        role = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "Role",
            "metadata": meta("executor"),
            "rules": [
                {
                    "apiGroups": ["leaderworkerset.x-k8s.io"],
                    "resources": ["leaderworkersets"],
                    "verbs": ["get", "create", "delete"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["serviceaccounts", "pods"],
                    "verbs": ["get", "list"],
                },
                {"apiGroups": ["apps"], "resources": ["statefulsets"], "verbs": ["get", "list"]},
                {
                    "apiGroups": ["networking.k8s.io"],
                    "resources": ["networkpolicies"],
                    "verbs": ["list"],
                },
            ],
        }
        if args.gateway:
            role["rules"].append(
                {
                    "apiGroups": [""],
                    "resources": ["secrets"],
                    "resourceNames": ["engine-tls"],
                    "verbs": ["get"],
                }
            )
        rbac = "/apis/rbac.authorization.k8s.io/v1"
        create(rbac + "/namespaces/" + namespace + "/roles", role)
        subject = {"kind": "ServiceAccount", "name": "executor", "namespace": namespace}
        create(
            rbac + "/namespaces/" + namespace + "/rolebindings",
            {
                "apiVersion": "rbac.authorization.k8s.io/v1",
                "kind": "RoleBinding",
                "metadata": meta("executor"),
                "subjects": [subject],
                "roleRef": {
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "Role",
                    "name": "executor",
                },
            },
        )
        if gateway:
            gateway_ns = gateway["namespace"]["name"]
            create(
                rbac + "/namespaces/" + gateway_ns + "/roles",
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "Role",
                    "metadata": {"name": "gateway-reader", "namespace": gateway_ns},
                    "rules": [
                        {
                            "apiGroups": [""],
                            "resources": ["serviceaccounts"],
                            "resourceNames": ["caller"],
                            "verbs": ["get"],
                        },
                        {"apiGroups": [""], "resources": ["pods"], "verbs": ["list"]},
                        {
                            "apiGroups": ["networking.k8s.io"],
                            "resources": ["networkpolicies"],
                            "verbs": ["list"],
                        },
                    ],
                },
            )
            create(
                rbac + "/namespaces/" + gateway_ns + "/rolebindings",
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "RoleBinding",
                    "metadata": {"name": "gateway-reader", "namespace": gateway_ns},
                    "subjects": [subject],
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": "Role",
                        "name": "gateway-reader",
                    },
                },
            )
        cr = create(
            rbac + "/clusterroles",
            {
                "apiVersion": "rbac.authorization.k8s.io/v1",
                "kind": "ClusterRole",
                "metadata": {"name": namespace},
                "rules": [
                    {
                        "apiGroups": [""],
                        "resources": ["namespaces"],
                        "resourceNames": sorted(
                            {
                                namespace,
                                "kube-system",
                                *[p["namespace"]["name"] for p in pins],
                                *([gateway["namespace"]["name"]] if gateway else []),
                            }
                        ),
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": [""],
                        "resources": ["nodes"],
                        "resourceNames": [n["name"] for n in nodes],
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": ["admissionregistration.k8s.io"],
                        "resources": [
                            "mutatingwebhookconfigurations",
                            "validatingwebhookconfigurations",
                        ],
                        "resourceNames": [p["object"]["name"] for p in webhooks],
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": [""],
                        "resources": ["services"],
                        "resourceNames": [dns_service["metadata"]["name"]],
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": ["scheduling.volcano.sh"],
                        "resources": ["queues"],
                        "resourceNames": [namespace],
                        "verbs": ["get"],
                    },
                    {
                        "apiGroups": ["apps"],
                        "resources": ["deployments"],
                        "resourceNames": [p["deployment"]["name"] for p in pins],
                        "verbs": ["get"],
                    },
                ],
            },
        )
        create(
            rbac + "/clusterrolebindings",
            {
                "apiVersion": "rbac.authorization.k8s.io/v1",
                "kind": "ClusterRoleBinding",
                "metadata": {"name": namespace},
                "subjects": [subject],
                "roleRef": {
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "ClusterRole",
                    "name": cr["metadata"]["name"],
                },
            },
        )
        token = scope.call(
            "POST",
            base + "/serviceaccounts/executor/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"expirationSeconds": 600},
            },
        )["status"]["token"]
        private(args.directory / "executor.token", token)
        api = LwsHTTPS(
            DIRECT_SERVER,
            None,
            DIRECT_CA,
            args.directory / "executor.token",
            ca_pem=scope.ca.encode(),
        )
        route = {
            "contract": "user-serving-isolated-route-v1",
            **{k: bound[k] for k in ("tenant_id", "project_id", "pool_id")},
            "group_id": str(group["id"]),
            "attempt_id": binding["attempt_id"],
            "runtime_sha256": digest(
                WorkloadBinding.model_validate(binding).model_dump(mode="json")
            ),
            "manifest_sha256": group["compiled_manifest"]["metadata"]["annotations"][DIGEST],
            "network_policy": ref(net),
            "dns_service": ref(dns_service),
            "dns_spec_sha256": digest(dns_service["spec"]),
            "dns_pod_labels": dns_service["spec"]["selector"],
            "controllers": pins,
            "lws_webhooks": webhooks,
            "issued_at": now.isoformat(),
            "expires_at": deadline.isoformat(),
        }
        if gateway:
            route.update(contract="user-serving-gateway-route-v1", **gateway_pins)
        save(args.directory / "route.json", route)
        save(args.directory / "group.json", group)
        runtime = UserLwsRuntime(api, route)
        stage("dependencies", **runtime.check(group))
        receipt = runtime.create(group)
        group["lws_uid"] = receipt["lws_uid"]
        save(args.directory / "group.json", group)
        stage("created", **receipt)
        observation = wait(lambda: runtime.observe(group), lambda o: o["state"] == "GroupReady")
        stage("structural-ready", observation=observation)
        pods = scope.call("GET", base + "/pods")["items"]
        results = []
        for pod in pods:
            path = (
                base + "/pods/" + pod["metadata"]["name"] + "/log?container=engine&limitBytes=8192"
            )

            def logs(path=path):
                response = scope.admin.get(path.lstrip("/"))
                response.raise_for_status()
                return [
                    json.loads(x)
                    for x in response.text.splitlines()
                    if x.startswith('{"user_lws_probe"')
                ]

            records = wait(logs, bool, 75)
            results.extend(records)
        assert {r["rank"] for r in results} == {0, 1}
        assert all(
            r["result"] == (20 if args.variant == "sum" else 60)
            and r["user_lws_probe"] == args.variant
            for r in results
        )
        stage(
            "two-rank-result",
            results=results,
            pods=[
                {
                    "name": p["metadata"]["name"],
                    "uid": p["metadata"]["uid"],
                    "node": p["spec"]["nodeName"],
                }
                for p in pods
            ],
        )
        if handoff:
            current_namespace = scope.call("GET", base)
            current_lws = scope.call("GET", runtime.path(group) + "/" + group_name(group["id"]))
            current_node = scope.call("GET", "/api/v1/nodes/" + args.nri_node)
            pinned_node = nri_node_pins[args.nri_node]
            current_pods = [
                scope.call("GET", base + "/pods/" + pod["metadata"]["name"]) for pod in pods
            ]
            expected_group = {
                "group_id": str(group["id"]),
                "attempt_id": str(group["attempt_id"]),
                "lws_name": group_name(group["id"]),
                "lws_uid": str(group["lws_uid"]),
            }
            snapshot = current_lws_snapshot(
                expected_namespace=ref(ns),
                expected_group=expected_group,
                expected_pods=pods,
                expected_manifest_sha256=route["manifest_sha256"],
                expected_node={k: pinned_node[k] for k in ("name", "uid", "boot_id", "runtime")},
                namespace=current_namespace,
                lws=current_lws,
                pods=current_pods,
                node=current_node,
            )
            handoff_result = prepare_live_registration(
                args.nri_handoff_directory,
                cluster_uid=CLUSTER_UID,
                node=snapshot["node"],
                namespace=ref(ns),
                group=expected_group,
                pods=snapshot["pods"],
                manifest_sha256=route["manifest_sha256"],
                build_digest=args.nri_build_digest,
                principal=args.nri_principal,
            )
            stage("nri-handoff-ready", handoff=handoff_result, hold_seconds=args.hold_seconds)
            time.sleep(args.hold_seconds)
        if gateway:
            from user_gateway_live_probe import collect

            stage("gateway-network-tls", reports=collect(scope, gateway_pods))
        record["passed"] = True
    except Exception as error:
        record["failure_type"] = type(error).__name__
        try:
            pods = scope.call("GET", base + "/pods")["items"]
            save(args.directory / "failed-pods.json", pods)
            for pod in pods:
                response = scope.admin.get(
                    (
                        base
                        + "/pods/"
                        + pod["metadata"]["name"]
                        + "/log?container=engine&limitBytes=8192"
                    ).lstrip("/")
                )
                if response.status_code == 200:
                    (args.directory / (pod["metadata"]["name"] + ".log")).write_text(response.text)
        except Exception:
            record["diagnostic_unavailable"] = True
        raise
    finally:
        # Resolve only this owned random group for cleanup after a lost create response.
        try:
            if runtime and group and api:
                target = runtime.path(group) + "/" + group_name(group["id"])
                status, obj = api.request("GET", target)
                if status == 200:
                    runtime.owned(group, obj)
                    group["lws_uid"] = obj["metadata"]["uid"]
                    for _ in range(25):
                        try:
                            runtime.delete(group)
                            break
                        except Exception:
                            time.sleep(1)
        except Exception as error:
            record["runtime_cleanup_error"] = type(error).__name__
        for item in reversed(record["created"]):
            response = scope.admin.get(item["path"].lstrip("/"))
            if response.status_code == 404:
                record["cleanup"].append(item)
                continue
            if response.status_code != 200 or response.json()["metadata"]["uid"] != item["uid"]:
                record["remaining"].append(item)
                continue
            response = scope.admin.request(
                "DELETE",
                item["path"].lstrip("/"),
                json={
                    "apiVersion": "v1",
                    "kind": "DeleteOptions",
                    "propagationPolicy": "Foreground",
                    "preconditions": {"uid": item["uid"]},
                },
            )
            if response.status_code not in (200, 202, 404):
                record["remaining"].append(item)
                continue
            for _ in range(30):
                if scope.admin.get(item["path"].lstrip("/")).status_code == 404:
                    record["cleanup"].append(item)
                    break
                time.sleep(1)
            else:
                record["remaining"].append(item)
        if api:
            record["executor_after_cleanup_status"] = api.request(
                "GET", "/api/v1/namespaces/kube-system"
            )[0]
            api.close()
        record["finished_at"] = datetime.now(UTC).isoformat()
        save(output, record)
        scope.admin.close()
    if record["remaining"] or record.get("uncertain_create"):
        raise RuntimeError("cleanup incomplete")
    print("passed and cleaned", flush=True)


if __name__ == "__main__":
    main()
