"""Opt-in CPU product API/worker/HTTPS journey; dedicated scopes and temporary TLS DB.

No GPU, PVC, host repair, controller changes, registry pull or historical DB start.
The frontend and gateway are actual Pods. kubectl exec bootstraps files and the
frontend client only; API/DB/engine requests traverse their real network paths.
"""

import argparse
import base64
import json
import secrets
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
from gateway_live_scope import CLUSTER_UID, Scope, private, save
from gpu_platform.adapters.lws_runtime import DIGEST, SCOPE, LwsHTTPS
from gpu_platform.adapters.postgres.bootstrap import ALICE, PROJECT, TENANT, seed
from gpu_platform.adapters.postgres.database import migrate
from gpu_platform.adapters.serving_gateway_network import policies
from gpu_platform.adapters.user_lws_runtime import digest, isolated_network_policy
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from local_postgres import LocalPostgres
from psycopg import sql
from psycopg.rows import dict_row
from serving_composition_db_tls import DatabaseTLS
from serving_composition_tools import SUPERVISOR, OwnedPod, certificate, wait
from user_gateway_live_probe import ENGINE
from validate_lws_live import RANKS
from validate_reader_provider_live import DIRECT_CA, DIRECT_SERVER

ROOT = Path(__file__).resolve().parents[1]
POOL = "33333333-3333-4333-8333-333333333333"
# A bounded user-program delay gives the real API time to record drain while a call is in flight.
ENGINE = ENGINE.replace(
    "values=json.loads(self.rfile.read(int(self.headers[\"Content-Length\"])))['values']",
    "payload=json.loads(self.rfile.read(int(self.headers[\"Content-Length\"])));values=payload['values']",
).replace(
    "raw=json.dumps(result).encode();self.send_response(200)",
    'print(json.dumps({"phase":"response-delay","at":time.time()}),flush=True);time.sleep(min(6,max(0,payload.get("delay_seconds",0))));print(json.dumps({"phase":"response-ready","at":time.time()}),flush=True);raw=json.dumps(result).encode();self.send_response(200)',
)

ENGINE = ENGINE.replace(
    "def calc(values):",
    "def controlled_exit():\n"
    '    while not os.path.exists("/tmp/stop-rank"): time.sleep(.1)\n'
    '    print(json.dumps({"phase":"controlled-rank-exit","rank":rank}),flush=True);os._exit(17)\n'
    "threading.Thread(target=controlled_exit,daemon=True).start()\n"
    "def calc(values):",
)


def ref(obj):
    return {k: obj["metadata"][k] for k in ("name", "uid")}


class Composition:
    def __init__(self, args):
        self.args = args
        self.here = args.directory
        self.here.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.scope = Scope(args.kubeconfig, self.here)
        tag = uuid4().hex[:10]
        self.ns = "gp-serving-composition-" + tag
        self.gw = self.ns + "-gw"
        self.front = self.ns + "-front"
        self.scope_id = str(uuid4())
        self.record = {
            "started_at": datetime.now(UTC).isoformat(),
            "variant": args.variant,
            "created": [],
            "cleanup": [],
            "remaining": [],
            "passed": False,
            "gpu_requests": 0,
            "api_process_restarts": 0,
        }
        self.record["runtime_bundle"] = json.loads(args.bundle.with_suffix(".json").read_text())
        self.api = None
        self.pg = None
        self.pg_started = False
        self.db_tls = None

    def save(self):
        save(self.here / "result.json", self.record)

    def stage(self, name, **values):
        self.record.setdefault("stages", []).append({"name": name, **values})
        self.save()
        print(name, flush=True)

    def create(self, path, body):
        target = path + "/" + body["metadata"]["name"]
        self.record["uncertain_create"] = {"path": target}
        self.save()
        obj = self.scope.call("POST", path, body)
        self.record["created"].append({"path": target, "uid": obj["metadata"]["uid"]})
        self.record["uncertain_create"] = None
        self.save()
        return obj

    def ns_create(self, name):
        return self.create(
            "/api/v1/namespaces",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": name,
                    "annotations": {SCOPE: self.scope_id},
                    "labels": {
                        "pod-security.kubernetes.io/enforce": "restricted",
                        "pod-security.kubernetes.io/enforce-version": "v1.34",
                        **({"gpu-platform.dev/serving-test": "true"} if name == self.ns else {}),
                    },
                },
            },
        )

    def account(self, ns, name):
        return self.create(
            "/api/v1/namespaces/" + ns + "/serviceaccounts",
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": {"name": name, "namespace": ns},
                "automountServiceAccountToken": False,
            },
        )

    def tls_secret(self, ns, label, name):
        cert, key = certificate(self.here, label, name)
        obj = self.create(
            "/api/v1/namespaces/" + ns + "/secrets",
            {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {"name": label, "namespace": ns},
                "immutable": True,
                "type": "kubernetes.io/tls",
                "data": {
                    k: base64.b64encode(v).decode()
                    for k, v in {
                        "tls.crt": cert.read_bytes(),
                        "tls.key": key.read_bytes(),
                        "ca.crt": cert.read_bytes(),
                    }.items()
                },
            },
        )
        return obj, cert, key

    def pod(self, ns, name, rank, program, labels=None):
        body = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"name": name, "namespace": ns, "labels": labels or {}},
            "spec": {
                "restartPolicy": "Never",
                "activeDeadlineSeconds": 900,
                "terminationGracePeriodSeconds": 5,
                "nodeSelector": {"kubernetes.io/hostname": rank["node_name"]},
                "serviceAccountName": "runner",
                "automountServiceAccountToken": False,
                "enableServiceLinks": False,
                "securityContext": {
                    "runAsUser": 65532,
                    "runAsGroup": 65532,
                    "fsGroup": 65532,
                    "runAsNonRoot": True,
                    "seccompProfile": {"type": "RuntimeDefault"},
                },
                "containers": [
                    {
                        "name": "runner",
                        "image": rank["probe_image"],
                        "imagePullPolicy": "Never",
                        "command": ["python3", "-u", "-c", program],
                        "resources": {
                            "requests": {
                                "cpu": "500m" if name == "gateway" else "50m",
                                "memory": "768Mi" if name == "gateway" else "128Mi",
                            },
                            "limits": {
                                "cpu": "500m" if name == "gateway" else "50m",
                                "memory": "768Mi" if name == "gateway" else "128Mi",
                            },
                        },
                        "securityContext": {
                            "allowPrivilegeEscalation": False,
                            "readOnlyRootFilesystem": True,
                            "capabilities": {"drop": ["ALL"]},
                        },
                        "volumeMounts": [{"name": "tmp", "mountPath": "/tmp"}],
                    }
                ],
                "volumes": [{"name": "tmp", "emptyDir": {"sizeLimit": "512Mi"}}],
            },
        }
        obj = self.create("/api/v1/namespaces/" + ns + "/pods", body)
        path = "/api/v1/namespaces/" + ns + "/pods/" + name
        live = wait(
            lambda: self.scope.call("GET", path),
            lambda p: (
                p.get("status", {}).get("phase") == "Running" and p.get("status", {}).get("podIP")
            ),
            60,
        )
        if live["metadata"]["uid"] != obj["metadata"]["uid"]:
            raise ValueError("Pod replaced during bootstrap")
        return live, OwnedPod(self.scope, self.args.kubeconfig, ns, live)

    def np(self, ns, body):
        return self.create("/apis/networking.k8s.io/v1/namespaces/" + ns + "/networkpolicies", body)

    def preflight(self):
        self.scope.inspect()
        self.nodes = []
        for i, r in enumerate(RANKS):
            n = self.scope.call("GET", "/api/v1/nodes/" + r["node_name"])
            conditions = {c["type"]: c["status"] for c in n["status"]["conditions"]}
            if (
                n["metadata"]["uid"] != r["node_uid"]
                or conditions.get("Ready") != "True"
                or any(
                    conditions.get(k) != "False"
                    for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
                )
                or n.get("spec", {}).get("unschedulable")
                or n.get("spec", {}).get("taints")
                or not any(r["probe_image"] in x["names"] for x in n["status"].get("images", []))
            ):
                raise ValueError("node health/cache/UID gate")
            self.nodes.append({**ref(n), "rank": i, "architecture": r["architecture"]})
        self.pins = []
        self.webhooks = []
        roles = {
            "lws-controller-manager": "lws",
            "volcano-scheduler": "volcano-scheduler",
            "volcano-controllers": "volcano-controller",
            "volcano-admission": "volcano-admission",
        }
        self.stack_before = []
        for item in json.loads(self.args.stack_record.read_text())["created"]:
            isdep = item["kind"] == "Deployment"
            isweb = item["kind"] in {
                "MutatingWebhookConfiguration",
                "ValidatingWebhookConfiguration",
            } and item["path"].split("/")[-1].startswith("lws-")
            if not isdep and not isweb:
                continue
            obj = self.scope.call("GET", item["path"])
            if obj["metadata"]["uid"] != item["uid"]:
                raise ValueError("stack UID changed")
            self.stack_before.append(
                {
                    "path": item["path"],
                    "uid": item["uid"],
                    "sha256": digest(obj["spec"] if isdep else obj["webhooks"]),
                    "field": "spec" if isdep else "webhooks",
                }
            )
            if isdep:
                ns = self.scope.call("GET", "/api/v1/namespaces/" + obj["metadata"]["namespace"])
                self.pins.append(
                    {
                        "role": roles[obj["metadata"]["name"]],
                        "namespace": ref(ns),
                        "deployment": ref(obj),
                        "spec_sha256": digest(obj["spec"]),
                    }
                )
            else:
                self.webhooks.append(
                    {
                        "kind": obj["kind"],
                        "object": ref(obj),
                        "webhooks_sha256": digest(obj["webhooks"]),
                    }
                )
        items = self.scope.call(
            "GET", "/api/v1/namespaces/kube-system/services?labelSelector=k8s-app%3Dkube-dns"
        )["items"]
        if len(items) != 1:
            raise ValueError("unique DNS required")
        self.dns = items[0]
        self.stage("preflight", nodes=self.nodes, stack=self.stack_before)

    def db_start(self, tmp):
        self.pg = LocalPostgres(tmp)
        self.dsn = self.pg.start()
        self.pg_started = True
        migrate(self.dsn)
        self.tokens = {k: secrets.token_urlsafe(32) for k in ("alice", "bob", "operator")}
        seed(self.dsn, self.tokens, "local")
        self.password = secrets.token_urlsafe(32)
        with psycopg.connect(self.dsn) as c:
            c.execute(
                sql.SQL("CREATE ROLE platform_api LOGIN PASSWORD {}").format(
                    sql.Literal(self.password)
                )
            )
            c.execute("GRANT USAGE ON SCHEMA control, fake_runtime TO platform_api")
            c.execute("GRANT SELECT ON fake_runtime.executions TO platform_api")
            c.execute("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA control TO platform_api")
            c.execute("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA control TO platform_api")
        admin_password = secrets.token_urlsafe(32)
        with psycopg.connect(self.dsn) as c:
            c.execute(
                sql.SQL("ALTER ROLE postgres PASSWORD {}").format(sql.Literal(admin_password))
            )
        self.pg.data.joinpath("pg_hba.conf").write_text("local all all scram-sha-256\n")
        subprocess.run(
            [str(self.pg.bin / "pg_ctl"), "-D", str(self.pg.data), "reload"],
            check=True,
            capture_output=True,
            timeout=10,
        )
        self.dsn = psycopg.conninfo.make_conninfo(self.dsn, password=admin_password)
        self.dbcert, self.dbkey = certificate(self.here, "db", "db." + self.ns + ".internal")
        self.db_tls = DatabaseTLS(
            self.args.database_address,
            self.pg.socket / ".s.PGSQL.5432",
            self.dbcert,
            self.dbkey,
            {self.gateway_pod["status"]["podIP"], "10.1.92.11"},
        )
        self.dbport = self.db_tls.port

    def rbac(self):
        rbac = "/apis/rbac.authorization.k8s.io/v1"
        subject = {"kind": "ServiceAccount", "name": "runner", "namespace": self.gw}
        for ns in (self.ns, self.gw):
            rules = [
                {
                    "apiGroups": [""],
                    "resources": ["serviceaccounts", "pods"],
                    "verbs": ["get", "list"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["secrets"],
                    "resourceNames": ["engine-tls" if ns == self.ns else "api-tls"],
                    "verbs": ["get"],
                },
                {
                    "apiGroups": ["networking.k8s.io"],
                    "resources": ["networkpolicies"],
                    "verbs": ["list"],
                },
            ]
            if ns == self.ns:
                rules += [
                    {
                        "apiGroups": ["leaderworkerset.x-k8s.io"],
                        "resources": ["leaderworkersets"],
                        "verbs": ["get", "create", "delete"],
                    },
                    {
                        "apiGroups": ["apps"],
                        "resources": ["statefulsets"],
                        "verbs": ["get", "list"],
                    },
                ]
            self.create(
                rbac + "/namespaces/" + ns + "/roles",
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "Role",
                    "metadata": {"name": "executor", "namespace": ns},
                    "rules": rules,
                },
            )
            self.create(
                rbac + "/namespaces/" + ns + "/rolebindings",
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "RoleBinding",
                    "metadata": {"name": "executor", "namespace": ns},
                    "subjects": [subject],
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": "Role",
                        "name": "executor",
                    },
                },
            )
        rules = [
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": sorted(
                    {self.ns, self.gw, "kube-system", *[p["namespace"]["name"] for p in self.pins]}
                ),
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": [n["name"] for n in self.nodes],
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["services"],
                "resourceNames": [self.dns["metadata"]["name"]],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["apps"],
                "resources": ["deployments"],
                "resourceNames": [p["deployment"]["name"] for p in self.pins],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["admissionregistration.k8s.io"],
                "resources": ["mutatingwebhookconfigurations", "validatingwebhookconfigurations"],
                "resourceNames": [w["object"]["name"] for w in self.webhooks],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["scheduling.volcano.sh"],
                "resources": ["queues"],
                "resourceNames": [self.ns],
                "verbs": ["get"],
            },
        ]
        self.create(
            rbac + "/clusterroles",
            {
                "apiVersion": "rbac.authorization.k8s.io/v1",
                "kind": "ClusterRole",
                "metadata": {"name": self.ns},
                "rules": rules,
            },
        )
        self.create(
            rbac + "/clusterrolebindings",
            {
                "apiVersion": "rbac.authorization.k8s.io/v1",
                "kind": "ClusterRoleBinding",
                "metadata": {"name": self.ns},
                "subjects": [subject],
                "roleRef": {
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "ClusterRole",
                    "name": self.ns,
                },
            },
        )
        token = self.scope.call(
            "POST",
            "/api/v1/namespaces/" + self.gw + "/serviceaccounts/runner/token",
            {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "TokenRequest",
                "spec": {"expirationSeconds": 900},
            },
        )["status"]["token"]
        private(self.here / "executor.token", token)
        self.api = LwsHTTPS(
            DIRECT_SERVER,
            None,
            DIRECT_CA,
            self.here / "executor.token",
            ca_pem=self.scope.ca.encode(),
        )
        return token

    def request(
        self, method, path, body=None, *, admin=False, revision=None, key=None, allow=(200, 201)
    ):
        headers = {"Authorization": "Bearer " + self.tokens["operator" if admin else "alice"]}
        if revision is not None:
            headers["If-Match"] = f'"{revision}"'
        if key is not None:
            headers["Idempotency-Key"] = key
        result = self.frontend.request(
            {
                **self.frontend_config,
                "method": method,
                "path": "/api/v1/" + path,
                "body": body,
                "headers": headers,
            }
        )
        self.record.setdefault("api_requests", []).append(
            {
                "method": method,
                "path": path,
                "status": result["status"],
                "error_code": result["body"].get("error", {}).get("code"),
            }
        )
        self.save()
        if result["status"] not in allow:
            raise ValueError(
                "API "
                + path
                + " "
                + str(result["status"])
                + " "
                + str(result["body"].get("error", {}).get("code"))
            )
        return result["body"]

    def restart(self):
        self.record["api_process_restarts"] += 1
        self.gateway.files({"/tmp/catalog.json": json.dumps(self.catalog).encode()})
        self.gateway.files({"/tmp/revision": str(self.record["api_process_restarts"]).encode()})
        expected = str(self.record["api_process_restarts"])
        wait(
            lambda: (
                self.gateway.run(
                    [
                        "python3",
                        "-c",
                        "from pathlib import Path;p=Path('/tmp/active-revision');print(p.read_text() if p.exists() else '')",
                    ]
                )
                .decode()
                .strip()
            ),
            lambda value: value == expected,
            15,
        )
        end = time.monotonic() + 60
        while time.monotonic() < end:
            try:
                self.request("GET", "capabilities")
                return
            except (RuntimeError, ValueError) as error:
                self.record.setdefault("readiness_failures", []).append(
                    {"revision": expected, "error": str(error)[-1200:]}
                )
                self.save()
                time.sleep(0.5)
        raise TimeoutError("API restart failed")

    def setup(self, tmp):
        self.preflight()
        ns = self.ns_create(self.ns)
        gns = self.ns_create(self.gw)
        self.ns_create(self.front)
        for space, cpu, memory, pods in (
            (self.ns, "500m", "512Mi", "2"),
            (self.gw, "500m", "768Mi", "1"),
            (self.front, "100m", "256Mi", "2"),
        ):
            self.create(
                "/api/v1/namespaces/" + space + "/resourcequotas",
                {
                    "apiVersion": "v1",
                    "kind": "ResourceQuota",
                    "metadata": {"name": "bound", "namespace": space},
                    "spec": {
                        "hard": {
                            "limits.cpu": cpu,
                            "limits.memory": memory,
                            "requests.nvidia.com/gpu": "0",
                            "pods": pods,
                        }
                    },
                },
            )
        engine_sa = self.account(self.ns, "engine")
        gateway_sa = self.account(self.gw, "runner")
        self.account(self.front, "runner")
        queue = self.create(
            "/apis/scheduling.volcano.sh/v1beta1/queues",
            {
                "apiVersion": "scheduling.volcano.sh/v1beta1",
                "kind": "Queue",
                "metadata": {"name": self.ns},
                "spec": {
                    "weight": 1,
                    "reclaimable": False,
                    "capability": {"cpu": "500m", "memory": "512Mi", "nvidia.com/gpu": "0"},
                },
            },
        )
        wait(
            lambda: self.scope.call("GET", "/apis/scheduling.volcano.sh/v1beta1/queues/" + self.ns),
            lambda o: o.get("status", {}).get("state") == "Open",
            20,
        )
        engine_secret, self.engine_cert, _ = self.tls_secret(
            self.ns, "engine-tls", "engine." + self.ns + ".internal"
        )
        api_secret, self.api_cert, self.api_key = self.tls_secret(
            self.gw, "api-tls", "api." + self.ns + ".internal"
        )
        gateway_id = str(uuid4())
        self.gateway_pod, self.gateway = self.pod(
            self.gw,
            "gateway",
            RANKS[0],
            SUPERVISOR,
            {"gpu-platform.dev/serving-gateway": gateway_id},
        )
        self.front_pod, self.frontend = self.pod(
            self.front, "frontend", RANKS[1], "import time;time.sleep(890)"
        )
        self.deny_pod, self.negative = self.pod(
            self.front, "negative", RANKS[1], "import time;time.sleep(890)"
        )
        self.gateway.install(
            self.args.bundle,
            json.loads(self.args.bundle.with_suffix(".json").read_text())["sha256"],
        )
        self.stage(
            "runtime-bundle",
            python=json.loads(
                self.gateway.run(
                    [
                        "python3",
                        "-c",
                        "import json,sys;print(json.dumps(list(sys.version_info[:3])))",
                    ]
                )
            ),
        )
        before = time.time()
        remote = float(self.gateway.run(["python3", "-c", "import time;print(time.time())"]))
        after = time.time()
        self.stage(
            "gateway-clock",
            local_before=before,
            remote=remote,
            local_after=after,
            offset_lower_seconds=remote - after,
            offset_upper_seconds=remote - before,
        )
        self.db_start(tmp)
        token = self.rbac()

        def sha(p):
            return __import__("hashlib").sha256(p.read_bytes()).hexdigest()

        self.gateway_binding = {
            "contract": "user-serving-control-gateway-binding-v1",
            "gateway_id": gateway_id,
            "namespace": ref(gns),
            "service_account": ref(gateway_sa),
            "pod": ref(self.gateway_pod),
            "pod_spec_sha256": digest(self.gateway_pod["spec"]),
            "tls_secret": ref(engine_secret),
            "tls_resource_version": engine_secret["metadata"]["resourceVersion"],
            "tls_server_name": "engine." + self.ns + ".internal",
            "ca_sha256": sha(self.engine_cert),
            "port": 8080,
            "control_plane": {
                "contract": "user-serving-control-plane-v1",
                "frontend_address": self.front_pod["status"]["podIP"],
                "listen_port": 8443,
                "server_name": "api." + self.ns + ".internal",
                "ca_sha256": sha(self.api_cert),
                "tls_secret": ref(api_secret),
                "tls_resource_version": api_secret["metadata"]["resourceVersion"],
                "database": {
                    "address": self.args.database_address,
                    "port": self.dbport,
                    "server_name": "db." + self.ns + ".internal",
                    "ca_sha256": sha(self.dbcert),
                },
                "kubernetes": {
                    "address": "10.1.92.12",
                    "port": 6443,
                    "server_name": "10.1.92.12",
                    "ca_sha256": DIRECT_CA,
                },
            },
        }
        self.bound = {
            "tenant_id": str(TENANT),
            "project_id": str(PROJECT),
            "pool_id": POOL,
            "cluster_uid": CLUSTER_UID,
            "namespace": self.ns,
            "namespace_uid": ns["metadata"]["uid"],
            "scope_id": self.scope_id,
            "queue": self.ns,
            "queue_uid": queue["metadata"]["uid"],
            "ranks": [{k: r[k] for k in ("node_name", "node_uid", "architecture")} for r in RANKS],
        }
        now = datetime.now(UTC)
        self.policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
        self.policy.update(
            project_id=str(PROJECT),
            pool_id=POOL,
            allowed_registries=["nvcr.io"],
            storage_grants=[],
            secret_grants=[],
        )
        self.draft = json.loads((ROOT / "examples/user-workloads/serving-draft.json").read_text())
        s = self.draft["spec"]
        s.update(
            project_id=str(PROJECT),
            working_directory="/tmp",
            max_allocated_seconds=240,
            images=[
                {"architecture": r["architecture"], "reference": r["probe_image"]} for r in RANKS
            ],
            argv=["python3", "-u", "-c", ENGINE, self.args.variant],
        )
        self.draft["options"]["worker_argv"] = s["argv"]
        s["resources"].update(
            pool_id=POOL,
            gpu_per_node=0,
            gpu_class=None,
            cpu_millicores_per_node=250,
            memory_bytes_per_node=268435456,
        )
        self.runtime = {
            "contract": "user-workload-binding-v1",
            "revision_sha256": plan_workload(s, self.policy, now=now)["revision_sha256"],
            "policy_sha256": digest(self.policy),
            "attempt_id": str(uuid4()),
            "cluster_uid": CLUSTER_UID,
            "namespace": ref(ns),
            "scope_id": self.scope_id,
            "service_account": ref(engine_sa),
            "nodes": self.nodes,
            "queue": ref(queue),
            "storage": [],
            "secrets": [],
            "network": {
                "profile": s["network_profile"],
                "contract": "attempt-peers-dns-v1",
                "dns_addresses": self.dns["spec"]["clusterIPs"],
            },
            "gpu_class": None,
            "gpu_resource": None,
            "issued_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=250)).isoformat(),
            "deadline": (now + timedelta(seconds=800)).isoformat(),
        }
        provisional = {"id": str(uuid4()), "binding": {**self.bound, "user_runtime": self.runtime}}
        engine, client = policies(
            provisional,
            self.gateway_binding,
            gateway_name="gateway",
            client_name="client",
            dns_pod_labels=self.dns["spec"]["selector"],
        )
        self.client_policy = self.np(self.gw, client)
        # Engine egress is updated to the actual group only before route approval.
        self.catalog = {
            "contract": "user-serving-transports-v1",
            "clusters": [
                {
                    "cluster_uid": CLUSTER_UID,
                    "server": DIRECT_SERVER,
                    "ca_file": "/tmp/cluster.pem",
                    "ca_sha256": DIRECT_CA,
                    "token_file": "/tmp/executor.token",
                }
            ],
            "placements": [],
            "engines": [],
        }
        config = {
            "profile": "local",
            "cursor_secret": secrets.token_urlsafe(48),
            "user_serving_catalog": "/tmp/catalog.json",
            "serving_control_tls": {
                "binding": self.gateway_binding,
                "ca_file": "/tmp/api.pem",
                "cert_file": "/tmp/api.pem",
                "key_file": "/tmp/api.key",
                "database_ca_file": "/tmp/db.pem",
                "database_user": "platform_api",
                "database_name": "postgres",
                "database_password_file": "/tmp/db.password",
            },
        }
        self.gateway.files(
            {
                "/tmp/config.json": json.dumps(config).encode(),
                "/tmp/api.pem": self.api_cert.read_bytes(),
                "/tmp/api.key": self.api_key.read_bytes(),
                "/tmp/db.pem": self.dbcert.read_bytes(),
                "/tmp/db.password": self.password.encode(),
                "/tmp/cluster.pem": self.scope.ca.encode(),
                "/tmp/executor.token": token.encode(),
                "/tmp/engine.pem": self.engine_cert.read_bytes(),
            }
        )
        self.frontend_config = {
            "ip": self.gateway_pod["status"]["podIP"],
            "port": 8443,
            "name": "api." + self.ns + ".internal",
            "ca": self.api_cert.read_text(),
        }
        self.restart()
        self.stage(
            "api-tls-ready",
            gateway=ref(self.gateway_pod),
            frontend=ref(self.front_pod),
            database_port=self.dbport,
        )

    def credit_policy(self):
        published = self.request(
            "PUT",
            "user-workload-policies",
            {"policy": self.policy, "enabled": True, "reason": "CPU product composition"},
            admin=True,
            revision=0,
            key="policy",
        )
        self.runtime["policy_sha256"] = published["policy_sha256"]
        version = str(uuid4())
        self.request(
            "POST",
            f"credit/rates/{version}:publish",
            {
                "effective_at": "2020-01-01T00:00:00Z",
                "reason": "internal CPU budget",
                "rates": [
                    {
                        "tier": "test",
                        "resource_class": m,
                        "meter": m,
                        "basis_quantity": "1",
                        "basis_ms": "3600000",
                        "price_microcredits": "3600" if m == "cpu" else "0",
                    }
                    for m in ("gpu", "cpu", "memory")
                ],
            },
            admin=True,
            revision=0,
            key="rate",
        )
        self.request(
            "PUT",
            f"credit/rate-bindings/{PROJECT}/user-lws",
            {
                "version_id": version,
                "tier": "test",
                "classes": {m: m for m in ("gpu", "cpu", "memory")},
                "cleanup_margin_ms": 30000,
                "reason": "CPU admission",
            },
            admin=True,
            revision=0,
            key="rate-bind",
        )
        self.request(
            "POST",
            "credit/grants",
            {
                "project_id": str(PROJECT),
                "amount_microcredits": "10000000",
                "source": "test",
                "reason": "internal budget",
            },
            admin=True,
            revision=0,
            key="grant",
        )
        for kind, identity in [
            ("tenant", TENANT),
            ("principal", ALICE),
            ("team", PROJECT),
            ("project", PROJECT),
        ]:
            self.request(
                "PUT",
                f"credit/budgets/{kind}/{identity}",
                {"limit_microcredits": "10000000", "reason": "CPU bound"},
                admin=True,
                revision=0,
                key="budget-" + kind,
            )
        self.request(
            "POST",
            "credit/enforcement:enable",
            {"reason": "CPU admission"},
            admin=True,
            key="enable",
            revision=0,
        )

    def group(self, deployment):
        with psycopg.connect(self.dsn, row_factory=dict_row) as c:
            return c.execute(
                "SELECT g.*,w.submitter_id FROM control.serving_groups g JOIN control.workloads w ON w.id=g.workload_id WHERE deployment_id=%s",
                (deployment,),
            ).fetchone()

    def journey(self):
        assert self.db_tls is not None
        self.credit_policy()
        row = self.request("POST", "user-serving-deployments", self.draft, key="draft")
        path = "user-serving-deployments/" + row["id"]
        self.record["deployment_id"] = row["id"]
        self.runtime["revision_sha256"] = row["plan"]["revision_sha256"]
        profile = {
            "contract": "user-serving-placement-v1",
            "profile_id": str(uuid4()),
            "tenant_id": str(TENANT),
            "project_id": str(PROJECT),
            "pool_id": POOL,
            "deployment_id": row["id"],
            "revision": 2,
            "runtime": self.runtime,
            "gateway": self.gateway_binding,
        }
        if self.args.registry:
            approval = self.request(
                "PUT",
                path + "/placements/" + profile["profile_id"],
                {"profile": profile, "reason": "CPU durable placement approval"},
                admin=True,
                revision=0,
                key="placement-publish",
            )
            self.stage(
                "placement-published",
                generation=approval["generation"],
                profile_id=profile["profile_id"],
                api_process_starts=self.record["api_process_restarts"],
            )
        else:
            self.catalog["placements"] = [profile]
            self.restart()
        self.request("POST", path + ":reserve", revision=1, key="reserve")
        prepared = self.request(
            "POST",
            path + ":prepare",
            {"profile_id": profile["profile_id"]},
            admin=True,
            revision=2,
            key="prepare",
        )
        g = self.group(row["id"])
        self.record["group_id"] = str(g["id"])
        self.stage(
            "prepared", group_id=str(g["id"]), deployment_state=prepared["deployment"]["state"]
        )
        engine, client = policies(
            g,
            self.gateway_binding,
            gateway_name="gateway",
            client_name="client",
            dns_pod_labels=self.dns["spec"]["selector"],
        )
        cp = "/apis/networking.k8s.io/v1/namespaces/" + self.gw + "/networkpolicies/client"
        current = self.scope.call("GET", cp)
        if current["metadata"]["uid"] != self.client_policy["metadata"]["uid"]:
            raise ValueError("client policy replaced")
        client["metadata"].update(
            uid=current["metadata"]["uid"], resourceVersion=current["metadata"]["resourceVersion"]
        )
        self.scope.call("PUT", cp, client)
        engine_policy = self.np(self.ns, engine)
        isolate = self.np(
            self.ns,
            isolated_network_policy(g, "isolate", dns_pod_labels=self.dns["spec"]["selector"]),
        )
        self.np(
            self.front,
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "frontend", "namespace": self.front},
                "spec": {
                    "podSelector": {},
                    "policyTypes": ["Ingress", "Egress"],
                    "egress": [
                        {
                            "to": [
                                {"ipBlock": {"cidr": self.gateway_pod["status"]["podIP"] + "/32"}}
                            ],
                            "ports": [{"protocol": "TCP", "port": 8443}],
                        }
                    ],
                },
            },
        )
        route = {
            "contract": "user-serving-control-route-v1",
            **{k: str(g[k]) for k in ("tenant_id", "project_id", "attempt_id")},
            "pool_id": POOL,
            "group_id": str(g["id"]),
            "runtime_sha256": digest(
                WorkloadBinding.model_validate(g["binding"]["user_runtime"]).model_dump(mode="json")
            ),
            "manifest_sha256": g["compiled_manifest"]["metadata"]["annotations"][DIGEST],
            "network_policy": ref(isolate),
            "gateway_policy": ref(engine_policy),
            "client_policy": ref(self.client_policy),
            "dns_service": ref(self.dns),
            "dns_spec_sha256": digest(self.dns["spec"]),
            "dns_pod_labels": self.dns["spec"]["selector"],
            "controllers": self.pins,
            "lws_webhooks": self.webhooks,
            "issued_at": datetime.now(UTC).isoformat(),
            "expires_at": g["deadline"].isoformat(),
        }
        self.request("POST", path + "/route", route, admin=True, revision=0, key="route")
        self.request("POST", path + ":start", revision=3, key="start")
        g = wait(lambda: self.group(row["id"]), lambda x: x["state"] == "Submitted", 40)
        self.last_group = g
        self.stage("submitted", lws_uid=str(g["lws_uid"]))
        pods = wait(
            lambda: self.scope.call("GET", "/api/v1/namespaces/" + self.ns + "/pods")["items"],
            lambda items: (
                len(items) == 2
                and all(
                    any(
                        c["type"] == "Ready" and c["status"] == "True"
                        for c in p.get("status", {}).get("conditions", [])
                    )
                    for p in items
                )
            ),
            100,
        )
        leader = next(
            p for p in pods if p["metadata"]["labels"].get("gpu-platform.dev/role") == "leader"
        )
        profile_id = str(uuid4())
        self.catalog["engines"] = [
            {
                "profile_id": profile_id,
                "group_id": str(g["id"]),
                "lws_uid": str(g["lws_uid"]),
                "server": "https://" + leader["status"]["podIP"] + ":8080",
                "path": "/custom/infer",
                "ca_file": "/tmp/engine.pem",
                "ca_sha256": self.gateway_binding["ca_sha256"],
                "tls_server_name": self.gateway_binding["tls_server_name"],
            }
        ]
        self.restart()
        self.request(
            "POST",
            path + "/backend",
            {"profile_id": profile_id, "revision": 0, "reason": "owned CPU engine"},
            admin=True,
            key="backend",
        )
        payload: dict = {"values": [1, 2, 3, 4]}
        if self.args.lifecycle == "drain":
            payload["delay_seconds"] = 6
            dep = self.request("GET", "serving-deployments/" + row["id"])
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    self.request, "POST", path + "/invoke", {"payload": payload}, key="invoke"
                )

                def issued():
                    with psycopg.connect(self.dsn) as c:
                        found = c.execute(
                            "SELECT count(*) FROM control.serving_invocations WHERE state='Issued'"
                        ).fetchone()
                        assert found is not None
                        return found[0]

                wait(issued, lambda count: count == 1, 15)
                draining = self.request(
                    "POST",
                    path + ":drain",
                    {"grace_seconds": 30, "reason": "CPU in-flight drain"},
                    revision=dep["revision"],
                    key="drain",
                )
                if draining["state"] != "Draining":
                    raise ValueError("in-flight request was not draining")
                denied = self.request(
                    "POST", path + "/invoke", {"payload": {}}, key="during-drain", allow=(409,)
                )
                self.stage("inflight-drain", drain=draining, new_call=denied)
                result = future.result(timeout=50)
        else:
            result = self.request("POST", path + "/invoke", {"payload": payload}, key="invoke")
        self.stage("invocation-outcome", result=result)
        if result["state"] != "Succeeded" or result["response"]["result"] != (
            20 if self.args.variant == "sum" else 60
        ):
            raise ValueError("engine result mismatch")
        replay = self.request("POST", path + "/invoke", {"payload": payload}, key="invoke")
        if result != replay:
            raise ValueError("invocation replay changed")
        self.stage(
            "product-invocation",
            result=result,
            pods=[
                {
                    "name": p["metadata"]["name"],
                    "uid": p["metadata"]["uid"],
                    "node": p["spec"]["nodeName"],
                }
                for p in pods
            ],
        )
        deny = r"""import json,socket,sys
count=0
for _ in range(4):
 try:
  with socket.create_connection((sys.argv[1],8443),timeout=2): raise ValueError('unauthorized connection succeeded')
 except TimeoutError: count+=1
print(json.dumps({'connect_timeouts':count,'connected':False}))
"""
        denied = json.loads(
            self.negative.run(
                ["python3", "-c", deny, self.gateway_pod["status"]["podIP"]], timeout=20
            )
        )
        if denied["connect_timeouts"] != 4:
            raise ValueError("negative ingress not proven")
        self.stage("frontend-denied", **denied)
        dep = self.request("GET", "serving-deployments/" + row["id"])
        if self.args.lifecycle in {"rank0", "rank1"}:

            def healthy():
                with psycopg.connect(self.dsn, row_factory=dict_row) as c:
                    return c.execute(
                        "SELECT body FROM control.serving_group_events WHERE group_id=%s AND kind='UserHealthObserved' ORDER BY position DESC LIMIT 1",
                        (g["id"],),
                    ).fetchone()

            wait(healthy, lambda record: record and record["body"].get("was_ready"), 20)
            self.restart()  # New worker must use the persisted graph, not an in-memory baseline.
            rank = self.args.lifecycle[-1]
            victim = next(
                p
                for p in pods
                if p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] == rank
            )
            owned = OwnedPod(self.scope, self.args.kubeconfig, self.ns, victim)
            owned.files({"/tmp/stop-rank": b"controlled-exit-17"})
            self.stage(
                "rank-fault-injected",
                rank=int(rank),
                pod_uid=victim["metadata"]["uid"],
                api_process_starts=self.record["api_process_restarts"],
            )
        elif self.args.lifecycle == "drain":
            self.stage("drain-result", drain=self.request("GET", path + "/drain"))
        elif self.args.registry:
            revoked = self.request(
                "POST",
                path + "/placements/" + profile["profile_id"] + ":revoke",
                {"reason": "CPU placement withdrawal"},
                admin=True,
                revision=1,
                key="placement-revoke",
            )
            replay = self.request(
                "PUT",
                path + "/placements/" + profile["profile_id"],
                {"profile": profile, "reason": "CPU durable placement approval"},
                admin=True,
                revision=0,
                key="placement-publish",
            )
            if (
                revoked["state"] != "Revoked"
                or replay != revoked
                or self.record["api_process_restarts"] != 2
            ):
                raise ValueError("registry revoke/replay/process-start assertion")
            self.stage(
                "placement-revoked",
                generation=revoked["generation"],
                api_process_starts=self.record["api_process_restarts"],
            )
        else:
            self.request(
                "POST",
                "serving-deployments/" + row["id"] + ":stop",
                {"reason": "CPU composition completed"},
                revision=dep["revision"],
                key="stop",
            )
        wait(lambda: self.group(row["id"]), lambda x: x["state"] == "ApiAbsent", 40)
        if self.args.lifecycle in {"rank0", "rank1"}:
            final_health = healthy()
            if not final_health or final_health["body"].get("healthy") is not False:
                raise ValueError("rank fault health stop not proven")
            self.stage("rank-fault-detected", observation=final_health["body"])
        rejected = self.request(
            "POST", path + "/invoke", {"payload": {"values": [1]}}, key="after-stop", allow=(409,)
        )
        with psycopg.connect(self.dsn, row_factory=dict_row) as c:
            holds = c.execute(
                "SELECT state,initial_microcredits,unconsumed_microcredits FROM control.credit_holds"
            ).fetchall()
            invocations = c.execute(
                "SELECT state,group_id FROM control.serving_invocations"
            ).fetchall()
            tls = c.execute(
                "SELECT s.ssl,s.version,s.cipher,a.client_addr::text FROM pg_stat_ssl s JOIN pg_stat_activity a USING(pid) WHERE a.usename=%s",
                ("platform_api",),
            ).fetchall()
            charge_row = c.execute(
                "SELECT count(*) AS n FROM control.credit_postings WHERE kind='Charge'"
            ).fetchone()
            assert charge_row is not None
            charges = charge_row["n"]
        if (
            not any(h["state"] == "Unknown" for h in holds)
            or len(invocations) != 1
            or charges
            or not tls
            or any(r["ssl"] for r in tls)
            or not self.db_tls.events
        ):
            raise ValueError("journal/hold/TLS assertion")
        self.stage(
            "stopped-unknown-retained",
            holds=holds,
            invocations=invocations,
            database_unix_sessions=tls,
            network_tls=list(self.db_tls.events),
            charge_postings=charges,
            after_stop=rejected,
        )
        self.record["passed"] = True

    def cleanup(self):
        # Never use API404 as physical release or Credit settlement evidence.
        if hasattr(self, "gateway"):
            try:
                self.gateway.files({"/tmp/revision": b"stop"})
            except Exception:
                self.record["gateway_stop_unconfirmed"] = True
        if hasattr(self, "stack_before"):
            checks = []
            for pin in self.stack_before:
                try:
                    obj = self.scope.call("GET", pin["path"])
                    checks.append(
                        obj["metadata"]["uid"] == pin["uid"]
                        and digest(obj[pin["field"]]) == pin["sha256"]
                    )
                except Exception:
                    checks.append(False)
            self.record["stack_unchanged"] = all(checks) and len(checks) == 6
        if self.db_tls is not None:
            self.db_tls.close()
        if self.pg_started:
            assert self.pg is not None
            self.pg.stop()
            self.pg_started = False
        cleanup_items = sorted(
            reversed(self.record["created"]), key=lambda x: "/queues/" in x["path"]
        )
        for item in cleanup_items:
            try:
                response = self.scope.admin.get(item["path"].lstrip("/"))
                if response.status_code == 404:
                    self.record["cleanup"].append(item)
                    continue
                if response.status_code != 200 or response.json()["metadata"]["uid"] != item["uid"]:
                    raise ValueError("cleanup UID changed")
                r = self.scope.admin.request(
                    "DELETE",
                    item["path"].lstrip("/"),
                    json={
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "propagationPolicy": "Foreground",
                        "preconditions": {"uid": item["uid"]},
                    },
                )
                if r.status_code not in (200, 202, 404):
                    raise ValueError("delete failed")
                wait(
                    lambda item=item: self.scope.admin.get(item["path"].lstrip("/")).status_code,
                    lambda status: status == 404,
                    35,
                )
                self.record["cleanup"].append(item)
            except Exception:
                self.record["remaining"].append(item)
        if self.api:
            self.record["executor_after_cleanup_status"] = self.api.request(
                "GET", "/api/v1/namespaces/kube-system"
            )[0]
            self.api.close()
        self.record["journey_passed"] = self.record["passed"]
        self.record["passed"] = bool(
            self.record["passed"]
            and not self.record["remaining"]
            and not self.record.get("uncertain_create")
            and self.record.get("stack_unchanged")
            and self.record.get("executor_after_cleanup_status") == 401
        )
        self.record["finished_at"] = datetime.now(UTC).isoformat()
        self.save()
        self.scope.admin.close()

    def run(self):
        with tempfile.TemporaryDirectory(prefix="gp-serving-composition-") as tmp:
            try:
                self.setup(Path(tmp))
                self.journey()
            except Exception as error:
                if self.pg and (self.pg.root / "postgres.log").exists():
                    (self.here / "postgres.log").write_bytes(
                        (self.pg.root / "postgres.log").read_bytes()
                    )
                if self.pg_started:
                    try:
                        with psycopg.connect(self.dsn, row_factory=dict_row) as c:
                            self.record["failure_journal"] = {
                                "invocations": c.execute(
                                    "SELECT id,state,reason,created_at,completed_at,deadline FROM control.serving_invocations"
                                ).fetchall(),
                                "health": c.execute(
                                    "SELECT body,created_at FROM control.serving_group_events WHERE kind='UserHealthObserved' ORDER BY position DESC LIMIT 5"
                                ).fetchall(),
                                "groups": c.execute(
                                    "SELECT id,state,lws_uid,deadline FROM control.serving_groups"
                                ).fetchall(),
                            }
                    except Exception:
                        self.record["failure_journal_unavailable"] = True
                self.record["failure_type"] = type(error).__name__
                self.record["failure_message"] = str(error)[:1000]
                if hasattr(self, "last_group"):
                    try:
                        from gpu_platform.adapters.user_gateway import UserLeaderWitness

                        observed = UserLeaderWitness(self.api)(self.last_group)
                        self.record["diagnostic_graph"] = "matched"
                        with psycopg.connect(self.dsn) as connection:
                            row = connection.execute("SELECT clock_timestamp()").fetchone()
                            assert row is not None
                            dbnow = row[0]
                        self.record["diagnostic_witness_age"] = (
                            dbnow - datetime.fromisoformat(observed["observed_at"])
                        ).total_seconds()
                    except Exception as diagnostic:
                        self.record["diagnostic_graph"] = str(diagnostic)[:500]
                self.save()
                for ns in (self.ns, self.gw, self.front):
                    try:
                        pods = self.scope.call("GET", "/api/v1/namespaces/" + ns + "/pods")["items"]
                        save(self.here / (ns + "-pods.json"), pods)
                        for pod in pods:
                            r = self.scope.admin.get(
                                f"api/v1/namespaces/{ns}/pods/{pod['metadata']['name']}/log",
                                params={"limitBytes": 16000},
                            )
                            if r.status_code == 200:
                                (self.here / (pod["metadata"]["name"] + ".log")).write_text(r.text)
                    except Exception:
                        pass
                raise
            finally:
                self.cleanup()
        if (
            self.record["remaining"]
            or self.record.get("uncertain_create")
            or not self.record.get("stack_unchanged")
            or self.record.get("executor_after_cleanup_status") != 401
        ):
            raise RuntimeError("postflight incomplete")
        print("product journey passed and owned scope cleaned", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kubeconfig", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--stack-record", type=Path, required=True)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--database-address", choices=["10.1.92.1"], required=True)
    p.add_argument("--variant", choices=["sum", "squares"], required=True)
    p.add_argument(
        "--registry", action="store_true", help="Publish placement through API; revoke it to stop"
    )
    p.add_argument("--lifecycle", choices=["revoke", "drain", "rank0", "rank1"], default="revoke")
    p.add_argument("--execute", action="store_true", required=True)
    Composition(p.parse_args()).run()


if __name__ == "__main__":
    main()
