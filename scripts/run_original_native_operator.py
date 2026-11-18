"""Run the approved two-node native pilot from an operator terminal."""

import argparse
import json
import re
import subprocess
import sys
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_client.client import Client
from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import shape, uuid

from scripts.author_original_native_template import PROFILE as AUTHOR_PROFILE
from scripts.author_original_native_template import author_pair
from scripts.check_original_ssh_control import Current
from scripts.exact_artifact_files import read_private
from scripts.live_observation_publisher_lifecycle import PublisherKubernetes
from scripts.prepare_original_native_inputs import PROFILE, public_only
from scripts.render_nri_s1_live_session import _api_endpoint
from scripts.render_nri_s1_secure_import import load_target
from scripts.runtime_evidence_directory import create_directory
from scripts.runtime_observer_ready_files import current_helper
from scripts.runtime_operator_credentials import BootstrapIssuer, check_ca, request_token
from scripts.runtime_operator_execution_current import ExecutionCurrent
from scripts.runtime_operator_native_session import OriginalNativeOperatorSession, check
from scripts.runtime_paired_observation_prepare import PairedObservationPreparation
from scripts.runtime_scheduled_observer_factory import (
    ObserverServiceAccountConflict,
    ScheduledObserverFactory,
)

COMMANDS = (
    "start authenticate bootstrap observe-s1 admit progress observe-originals stop observe-stop "
    "operating observe-operating rollback retire-route close observe-closed status exit"
)
COMMAND_BYTES = 4096
S1_READ_LIMIT = 12
PROGRESS_READ_LIMIT = 4
FRESH_KUBELET = """import json, os, sys
from dataclasses import asdict
from pathlib import Path
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
v = json.load(sys.stdin)
paths = []
for name in os.listdir('/proc'):
    if not name.isdecimal():
        continue
    try:
        path = os.readlink('/proc/' + name + '/exe')
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        continue
    if Path(path).name == 'kubelet':
        paths.append((int(name), path))
if len(paths) != 1 or paths[0][1] != v['path']:
    raise ValueError('FreshKubeletIdentityRejected')
process = ShimIdentity.inspect_kernel(paths[0][0])
manager = ShimIdentity.inspect_kernel(1)
if (process.boot_id != manager.boot_id or process.boot_id != v['boot_id']
    or process.uid != 0 or process.gid != 0 or process.namespaces[1:] != manager.namespaces[1:]
    or process.executable_sha256 != v['sha256']):
    raise ValueError('FreshKubeletIdentityRejected')
with KernelProcessHandle(process) as handle:
    if handle.inspect() != process:
        raise ValueError('FreshKubeletIdentityRejected')
print(json.dumps(asdict(process)))
"""


def private(path, maximum=1048576):
    return read_private(Path(path), maximum=maximum)


def token(path):
    value = private(path, 65536).decode("ascii").removesuffix("\n")
    check(value and all(33 <= ord(char) <= 126 for char in value))
    return value


def read_namespaced_pods(read, namespace):
    """Inherit omitted TypeMeta from the authenticated core-v1 PodList envelope."""
    response = read(f"/api/v1/namespaces/{namespace}/pods")
    check(type(response) is dict)
    check(response.get("apiVersion") == "v1" and response.get("kind") == "PodList")
    metadata = response.get("metadata")
    check(type(metadata) is dict and metadata.get("continue", "") == "")
    items = response.get("items")
    check(type(items) is list)
    pods = []
    for item in items:
        check(type(item) is dict)
        check(item.get("apiVersion", "v1") == "v1" and item.get("kind", "Pod") == "Pod")
        pods.append({"apiVersion": "v1", "kind": "Pod", **item})
    return pods


def client(config, bearer):
    shape(config, "origin ca_file ca_sha256")
    transport = LoopbackTLSTransport(
        config["origin"], "127.0.0.1", pinned_context(config["ca_file"], config["ca_sha256"])
    )
    return Client(config["origin"], bearer, transport=transport, strict_response_limit=1048576)


def observer_endpoint(read, server):
    address, port, _ = _api_endpoint(server)
    service = read("/api/v1/namespaces/default/services/kubernetes")
    check(service["kind"] == "Service" and service["metadata"]["name"] == "kubernetes")
    check(not service["metadata"].get("deletionTimestamp"))
    if address == service["spec"]["clusterIP"]:
        check(
            any(
                p["port"] == port and p.get("protocol", "TCP") == "TCP"
                for p in service["spec"]["ports"]
            )
        )
        return
    slices = read(
        "/apis/discovery.k8s.io/v1/namespaces/default/endpointslices"
        "?labelSelector=kubernetes.io%2Fservice-name%3Dkubernetes"
    )
    check(
        any(
            entry["metadata"]["labels"].get("kubernetes.io/service-name") == "kubernetes"
            and not entry["metadata"].get("deletionTimestamp")
            and entry["addressType"] == "IPv4"
            and any(p["port"] == port and p.get("protocol", "TCP") == "TCP" for p in entry["ports"])
            and any(
                address in ep["addresses"]
                and ep.get("conditions", {}).get("ready") is True
                and not ep["conditions"].get("terminating")
                for ep in entry["endpoints"]
            )
            for entry in slices["items"]
        )
    )


def fresh_identity(kube, management, row, node, helper):
    check(management.native_current(row) is True)
    before = current_helper(helper, kube.get)
    original = node["first"]["files"]["original_kubelet_binary"]
    body = dict(
        path=original["path"], sha256=original["sha256"], boot_id=row["expected"]["boot_id"]
    )
    raw = kube._run(
        [
            "exec",
            "-i",
            "-n",
            helper["metadata"]["namespace"],
            helper["metadata"]["name"],
            "-c",
            helper["container"],
            "--",
            "env",
            "-u",
            "LD_PRELOAD",
            "-u",
            "LD_LIBRARY_PATH",
            "-u",
            "LD_AUDIT",
            "chroot",
            "/host",
            row["plan"]["prefix"] + "/python/bin/python",
            "-I",
            "-B",
            "-c",
            FRESH_KUBELET,
        ],
        body=canonical(body),
    )
    check(len(raw) <= 65536)
    result = decode_json(raw, "current kubelet identity")
    process = identity(result)
    check(process.boot_id == body["boot_id"] and process.executable_sha256 == body["sha256"])
    check(process.pid > 1 and process.uid == process.gid == 0)
    check(current_helper(helper, kube.get) == before and management.native_current(row) is True)
    return result


class AdmissionNetwork:
    """Use the existing pinned HTTPS port for admission reads and policy CAS."""

    def __init__(self, api, namespaces):
        self.api = api
        self.prefixes = tuple(
            f"/apis/networking.k8s.io/v1/namespaces/{name}/networkpolicies/" for name in namespaces
        )

    def request(self, method, path, *, json=None, headers=None):
        if method == "GET":
            check(json is None and headers is None)
            return self.api.request(method, path)
        check(method == "PATCH" and type(json) is list)
        check(headers == {"Content-Type": "application/json-patch+json"})
        check(
            any(
                path.startswith(prefix)
                and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", path[len(prefix) :])
                for prefix in self.prefixes
            )
        )
        return self.api.request(method, path, json, patch=True)


class Terminal:
    """Dispatch the existing operations without restarting the caller."""

    def __init__(self, session, owner, gateway, read_pods, view, admission, network):
        self.session, self.owner, self.gateway, self.read_pods = session, owner, gateway, read_pods
        self.view, self.admission = view, admission
        self.network = network
        self.driver = None
        self.confirmed_closed = False
        self.start_attempted = False

    def start(self, report):
        """Run the initial actions once, polling only confirmed pending results."""
        check(not self.start_attempted and self.driver is None)
        self.start_attempted = True
        for action in ("authenticate", "authenticate", "bootstrap"):
            report(action, self.step(action))
        for _ in range(S1_READ_LIMIT):
            result = self.step("observe-s1")
            report("observe-s1", result)
            if result["unsent"] or result["uncertain"]:
                return
            if not result["pending"]:
                break
        if result["pending"] or len(result["ready"]) != 2:
            return
        report("admit", self.step("admit"))
        for _ in range(PROGRESS_READ_LIMIT):
            result = self.step("progress")
            report("progress", result)
            if not result["observation_pending"]:
                return

    def step(self, action, payload=None):
        if action == "exit":
            check(not self.session.bootstrap_may_have_sent or self.confirmed_closed)
            return None
        if action == "status":
            group = self.owner.serving_deployment(self.view["deployment_id"])
            return {k: group[k] for k in ("id", "state", "revision", "reservation_created")}
        if action in {"authenticate", "bootstrap", "observe-s1", "close", "observe-closed"}:
            result = self.session.terminal_step(action)
            if action == "observe-closed":
                self.confirmed_closed = len(result) == 2 and all(
                    value["terminal_exit_code"] == 0 for value in result.values()
                )
            return result
        if action == "admit":
            check(self.driver is None)
            driver = self.driver = self.session.driver_for_admission()
            args = self.admission
            deployment = self.view["deployment_id"]
            revision = self.view["revision"] - 1
            draft = self.owner.user_serving_spec(deployment)["draft"]
            return driver.request_admission(
                self.owner,
                self.gateway,
                deployment,
                self.view["profile_id"],
                revision,
                args["keys"],
                draft,
                args["policy"],
                args["route_pins"],
                network=self.network,
                policy_hashes=args["policy_hashes"],
            )
        driver = self.driver
        check(driver is not None)
        assert driver is not None
        if action == "progress":
            return driver.progress_prepared(self.owner, self.read_pods, max_rounds=12)
        if action == "observe-originals":
            return driver.observe_originals_once()
        if action == "operating":
            shape(payload, "node_uid request")
            uuid(payload["node_uid"])
            return driver.operate(payload["node_uid"], payload["request"])
        if action == "observe-operating":
            shape(payload, "node_uid")
            uuid(payload["node_uid"])
            return driver.observe_operating(payload["node_uid"])
        if action == "stop":
            deployment = self.owner.serving_deployment(self.view["deployment_id"])
            return driver.stop_group_once(
                self.owner, deployment["revision"], self.admission["stop_key"]
            )
        if action == "observe-stop":
            return driver.observe_stop_once(self.owner)
        if action == "rollback":
            return driver.rollback()
        if action == "retire-route":
            shape(payload, "node_uid")
            uuid(payload["node_uid"])
            return driver.retire_unstarted_route(payload["node_uid"])
        raise ValueError("OriginalNativeOperatorActionRejected")


def configured(config, directory, stack):
    host_relays = config.get("host_relays")
    shape(
        config,
        "declaration management_plan management_sha256 central gateway generation credentials observer admission"
        + (" host_relays" if host_relays is not None else ""),
    )
    shape(config["admission"], "keys policy route_pins policy_hashes stop_key")
    uuid(config["admission"]["stop_key"])
    declaration = config["declaration"]
    if declaration["profile"] == AUTHOR_PROFILE:
        declaration = author_pair(
            declaration,
            observed_at=datetime.now(UTC),
            remote_root=True,
            host_relay=host_relays is not None,
        )
    check(declaration["profile"] == PROFILE)
    public_only(declaration)
    credentials = config["credentials"]
    shape(
        credentials,
        "owner_token_file operator_token_file operator_expires_at bootstrap_ca_file bootstrap_token_file bootstrap_expires_at native_ca_file",
    )
    observer = config["observer"]
    shape(observer, "product product_ca_file product_ca_sha256 nodes")
    shape(observer["product"], "namespace namespace_uid api_selector")
    first = next(iter(declaration["nodes"].values()))
    placement = first["placement"]
    runtime = placement["runtime"]
    management = Current(config["management_plan"], config["management_sha256"])
    for row in management.value["nodes"]:
        check(management(row) is True and row["expected"]["cluster_uid"] == runtime["cluster_uid"])

    def pinned_kubectl(argv, **options):
        check(argv[0] == "kubectl")
        return subprocess.run(
            [management.value["kubectl"], "--cache-dir=" + str(management.cache), *argv[1:]],
            **options,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
        )

    kube = PublisherKubernetes(
        management.value["kubeconfig"],
        first["expected_subject"],
        runtime["cluster_uid"],
        runner=pinned_kubectl,
    )
    stack.callback(kube.close)
    product_ns = observer["product"]["namespace"]
    check(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", product_ns))
    product_meta = kube.get("/api/v1/namespaces/" + product_ns)
    check(
        product_meta["kind"] == "Namespace"
        and product_meta["metadata"]["name"] == product_ns
        and product_meta["metadata"]["uid"] == observer["product"]["namespace_uid"]
        and not product_meta["metadata"].get("deletionTimestamp")
    )
    check(
        config["central"]["ca_sha256"] == observer["product_ca_sha256"]
        and urlsplit(config["central"]["origin"]).hostname
        == f"gpu-platform-api.{product_ns}.svc.cluster.local"
    )
    control = placement["gateway"]["control_plane"]
    check(control["ca_sha256"] == config["gateway"]["ca_sha256"])
    check(urlsplit(config["gateway"]["origin"]).hostname == control["server_name"])
    operator_token = token(credentials["operator_token_file"])
    owner = stack.enter_context(client(config["central"], token(credentials["owner_token_file"])))
    operator = stack.enter_context(client(config["central"], operator_token))
    gateway = stack.enter_context(client(config["gateway"], operator_token))
    current = ExecutionCurrent(owner, operator, gateway, kube.get, generation=config["generation"])

    bootstrap_ca = check_ca(private(credentials["bootstrap_ca_file"]), first["target"]["ca_sha256"])
    native_ca = check_ca(private(credentials["native_ca_file"]), first["native"]["ca_sha256"])
    issuer = BootstrapIssuer(
        kube.get,
        lambda path, body: request_token(kube, path, body),
        current,
        lambda: (
            bootstrap_ca,
            token(credentials["bootstrap_token_file"]),
            datetime.fromisoformat(credentials["bootstrap_expires_at"]),
        ),
        lambda: (
            operator_token,
            datetime.fromisoformat(credentials["operator_expires_at"]),
        ),
        lambda: native_ca,
    )

    namespace = runtime["namespace"]["name"]

    def read_pods(ns):
        check(ns == namespace)
        return read_namespaced_pods(kube.get, ns)

    def read_lws(ns, name):
        check(ns == namespace)
        check(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", name))
        return kube.get(
            f"/apis/leaderworkerset.x-k8s.io/v1/namespaces/{ns}/leaderworkersets/{name}"
        )

    nodes, boots = {}, {}
    check(observer["nodes"].keys() == declaration["nodes"].keys())
    for name, value in declaration["nodes"].items():
        cfg = dict(observer["nodes"][name])
        shape(
            cfg,
            "target_file host_impact_file runtime helper image_ref image_id api_server api_ca_sha256",
        )
        target = value["target"]
        check(load_target(cfg["target_file"]) == target)
        observer_endpoint(kube.get, cfg["api_server"])
        check(cfg["api_ca_sha256"] == value["native"]["ca_sha256"])
        current_helper(cfg["helper"], kube.get)
        uid = target["node_uid"]
        cfg.update(
            api=PilotKubernetesHTTPS(
                PilotTLSConfig(
                    target,
                    ca_file=credentials["bootstrap_ca_file"],
                    token_file=credentials["bootstrap_token_file"],
                    connect_address=value["bootstrap_connect_address"],
                )
            ),
            publisher_api=kube,
            prefix=value["first"]["prefix"],
            manifest_sha256=value["first"]["manifest_sha256"],
        )
        nodes[uid], boots[uid] = cfg, target["boot_id"]

    root = create_directory(Path(directory))
    evidence = root / "pair"
    factory = ScheduledObserverFactory(
        root / "observer",
        owner,
        read_pods,
        read_lws,
        operator,
        kube,
        nodes,
        evidence / "driver/sequence/admission",
        observer["product"],
        private(observer["product_ca_file"]),
        observer["product_ca_sha256"],
    )
    paired = PairedObservationPreparation(owner, read_pods, read_lws, factory, boots)
    paired.preflight()
    session = OriginalNativeOperatorSession(
        declaration,
        evidence,
        management=management,
        check_execution=current,
        issue_credentials=issuer,
        observer=paired,
        host_relays=host_relays,
        fresh_identity=lambda row: fresh_identity(
            kube,
            management,
            row,
            declaration["nodes"][row["name"]],
            nodes[row["expected"]["node_uid"]]["helper"],
        ),
    )
    network = AdmissionNetwork(
        next(iter(nodes.values()))["api"], (namespace, placement["gateway"]["namespace"]["name"])
    )
    return Terminal(session, owner, gateway, read_pods, placement, config["admission"], network)


def report_action(action, result):
    print(json.dumps({"action": action, "result_sha256": digest(result)}), flush=True)
    if action in {"authenticate", "bootstrap", "observe-s1", "progress", "observe-stop", "status"}:
        print(json.dumps(result), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="Read current bindings without SSH")
    parser.add_argument(
        "--stdin", action="store_true", help="Read installed relay commands on stdin"
    )
    args = parser.parse_args(argv)
    try:
        with ExitStack() as stack:
            raw = check_ca(private(args.config, 8 * 1048576), args.config_sha256)
            config = decode_json(raw, "original operator configuration")
            tty = None
            if args.stdin:
                check(not args.check and config.get("host_relays") is not None)
                tty = sys.stdin
            elif not args.check:
                tty = stack.enter_context(open("/dev/tty", encoding="utf-8"))
                check(tty.isatty())
            terminal = configured(config, args.directory, stack)
            if tty is None:
                print(json.dumps({"state": "OperatorInputsChecked"}), flush=True)
                return 0
            print(COMMANDS, flush=True)
            while True:
                line = tty.readline(COMMAND_BYTES + 1)
                if not line:
                    return 2
                if len(line.encode()) > COMMAND_BYTES:
                    # Do not interpret an oversized command's suffix as a new action.
                    while line and not line.endswith("\n"):
                        line = tty.readline(COMMAND_BYTES + 1)
                    print(json.dumps({"state": "ActionRejected"}), flush=True)
                    continue
                action, _, argument = line.strip().partition(" ")
                if action not in COMMANDS.split():
                    print(json.dumps({"state": "ActionRejected"}), flush=True)
                    continue
                try:
                    if action == "start":
                        check(not argument)
                        terminal.start(report_action)
                        continue
                    if action in {"operating", "observe-operating", "retire-route"}:
                        result = terminal.step(
                            action, decode_json(argument.encode(), "original operator request")
                        )
                    else:
                        check(not argument)
                        result = terminal.step(action)
                    if action == "exit":
                        return 0
                    report_action(action, result)
                except ObserverServiceAccountConflict as error:
                    print(
                        json.dumps(
                            {
                                "action": action,
                                "state": "ObserverServiceAccountConflict",
                                "node_uid": error.node_uid,
                            }
                        ),
                        flush=True,
                    )
                except (Exception, KeyboardInterrupt):
                    print(
                        json.dumps({"action": action, "state": "RejectedOrUncertain"}), flush=True
                    )
    except ObserverServiceAccountConflict as error:
        print(
            json.dumps({"state": "ObserverServiceAccountConflict", "node_uid": error.node_uid}),
            flush=True,
        )
        return 2
    except (Exception, KeyboardInterrupt):
        print(json.dumps({"state": "OperatorSetupRejectedOrTerminated"}), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
