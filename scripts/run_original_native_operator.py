"""Run the approved two-node native pilot from an operator terminal."""

import argparse
import json
import re
import subprocess
import sys
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import UUID

from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_client.client import ApiError, Client
from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import shape, uuid

from scripts.admit_user_serving import (
    check_placement,
    check_policy_slots,
    check_webhook_namespace,
    serving_budget_fits,
)
from scripts.author_original_native_template import PROFILE as AUTHOR_PROFILE
from scripts.author_original_native_template import (
    SCOPED_INPUT,
    author_pair,
    bind_reviewed_attempts,
)
from scripts.check_original_ssh_control import Current
from scripts.exact_artifact_files import read_private
from scripts.live_observation_publisher_lifecycle import PublisherKubernetes
from scripts.pilot_maintenance_admission import check_admission_open
from scripts.prepare_original_native_inputs import PROFILE, public_only
from scripts.render_nri_s1_live_session import _api_endpoint
from scripts.render_nri_s1_secure_import import load_target
from scripts.runtime_evidence_directory import create_directory
from scripts.runtime_host_relay_transport import HostPreparationEnded
from scripts.runtime_node_identity import read_reports
from scripts.runtime_observer_ready_files import current_helper
from scripts.runtime_operator_credentials import (
    BootstrapIssuer,
    ExecutorBootstrapAccessDenied,
    NodeOwnedBootstrapRequired,
    check_ca,
    preflight_executor,
    request_token,
    starter_access,
)
from scripts.runtime_operator_execution_current import ExecutionCurrent
from scripts.runtime_operator_native_session import (
    NodeSessionExecutionUnavailable,
    OriginalNativeOperatorSession,
    check,
)
from scripts.runtime_paired_observation_prepare import PairedObservationPreparation
from scripts.runtime_s1_publication import publish as publish_s1_pair
from scripts.runtime_s1_publication import status as published_s1_status
from scripts.runtime_scheduled_observer_factory import (
    ObserverServiceAccountConflict,
    ScheduledObserverFactory,
)

COMMANDS = (
    "start prepare-hosts close-hosts prepare-nodes preflight authenticate bootstrap observe-s1 handoff admit progress observe-originals stop observe-stop "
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


def client(config, bearer, *, cluster_network=False):
    shape(config, "origin ca_file ca_sha256")
    context = pinned_context(config["ca_file"], config["ca_sha256"])
    if cluster_network:
        origin = urlsplit(config["origin"])
        check(
            origin.scheme == "https"
            and origin.hostname is not None
            and origin.username is None
            and origin.password is None
            and origin.path in {"", "/"}
            and not origin.query
            and not origin.fragment
            and origin.port != 0
        )
        return Client(config["origin"], bearer, verify=context, strict_response_limit=1048576)
    transport = LoopbackTLSTransport(config["origin"], "127.0.0.1", context)
    return Client(config["origin"], bearer, transport=transport, strict_response_limit=1048576)


class ControlServiceUnavailableForTransition(ValueError):
    """The pilot control path depends on a node whose kubelet is about to change."""


class KubeletRuntimeEndpointNotReady(TimeoutError):
    """The replacement kubelet did not complete startup on its assigned socket."""


def wait_kubelet_runtime(read, target, listener_path):
    """Observe the live CRI route before beginning the other node's handoff."""
    check(re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", target["node"]))
    check(
        re.fullmatch(
            r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}/state/k-[a-f0-9]{16}\.sock",
            listener_path,
        )
    )
    node_path = "/api/v1/nodes/" + target["node"]
    # The kubelet's initial CRI request remains pending during native setup.
    # Allow that setup to finish while leaving time within its observed two-minute deadline.
    deadline = monotonic() + 60
    while monotonic() < deadline:
        try:
            config = read(node_path + "/proxy/configz")
            node = (
                read(node_path)
                if config["kubeletconfig"]["containerRuntimeEndpoint"] == "unix://" + listener_path
                else None
            )
        except ValueError as error:
            if str(error) != "PilotOidcKubernetesUnavailable":
                raise
        else:
            if node is not None:
                check(
                    node["metadata"]["uid"] == target["node_uid"]
                    and not node["metadata"].get("deletionTimestamp")
                    and node["status"]["nodeInfo"]["bootID"] == target["boot_id"]
                )
                if ["True"] == [
                    c["status"] for c in node["status"]["conditions"] if c["type"] == "Ready"
                ]:
                    return True
        sleep(0.5)
    raise KubeletRuntimeEndpointNotReady()


def check_control_services(read, product_namespace, gateway_namespace, transition_nodes):
    services = (
        (product_namespace, "gpu-platform-api"),
        (product_namespace, "pilot-oidc"),
        (product_namespace, "postgres"),
        (gateway_namespace, "gpu-platform-api"),
    )
    for namespace, name in services:
        service = read(f"/api/v1/namespaces/{namespace}/services/{name}")
        metadata = service["metadata"]
        check(
            service["kind"] == "Service"
            and metadata["namespace"] == namespace
            and metadata["name"] == name
            and not metadata.get("deletionTimestamp")
            and not service["spec"].get("publishNotReadyAddresses")
        )
        response = read(
            f"/apis/discovery.k8s.io/v1/namespaces/{namespace}/endpointslices"
            f"?labelSelector=kubernetes.io%2Fservice-name%3D{name}"
        )
        check(response["kind"] == "EndpointSliceList" and not response["metadata"].get("continue"))
        ready = []
        for entry in response["items"]:
            meta = entry["metadata"]
            if (
                meta.get("deletionTimestamp")
                or meta["namespace"] != namespace
                or meta["labels"].get("kubernetes.io/service-name") != name
                or not any(
                    ref.get("kind") == "Service"
                    and ref.get("name") == name
                    and ref.get("uid") == metadata["uid"]
                    for ref in meta.get("ownerReferences", ())
                )
            ):
                continue
            ready.extend(
                endpoint.get("nodeName")
                for endpoint in entry["endpoints"]
                if endpoint["conditions"].get("ready") is True
                and endpoint["conditions"].get("serving") is not False
                and not endpoint["conditions"].get("terminating")
            )
        if not ready or any(not node or node in transition_nodes for node in ready):
            raise ControlServiceUnavailableForTransition(f"{namespace}/{name}")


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


def managed_observer_endpoint(read, requested, control):
    from scripts.prepare_runtime_controller_input import observer_service_url

    service = observer_service_url(read)
    _api_endpoint(service)
    if requested != service:
        address, port, _ = _api_endpoint(requested)
        check(address == control["address"] and port == control["port"])
    return service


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


class ManagedAdmissionNetwork:
    """Use the controller management identity, restricted to the reviewed policy objects."""

    def __init__(self, kube, workload, gateway, pins):
        self.kube = kube
        self.policies = {}
        for role in ("network_policy", "gateway_policy", "client_policy"):
            if role not in pins:
                continue
            namespace = gateway if role == "client_policy" else workload
            ref = pins[role]
            name = ref["name"]
            check(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", name))
            uuid(ref["uid"])
            path = f"/apis/networking.k8s.io/v1/namespaces/{namespace}/networkpolicies/{name}"
            check(path not in self.policies)
            self.policies[path] = (namespace, name, ref["uid"])

    def verify_patch_access(self):
        """Check each named policy with the same credentials that will apply the route."""
        version = "authorization.k8s.io/v1"
        for namespace, name, _ in self.policies.values():
            attributes = {
                "group": "networking.k8s.io",
                "resource": "networkpolicies",
                "verb": "patch",
                "namespace": namespace,
                "name": name,
            }
            request = {
                "apiVersion": version,
                "kind": "SelfSubjectAccessReview",
                "spec": {"resourceAttributes": attributes},
            }
            raw = self.kube._run(
                ["create", "--raw", "/apis/" + version + "/selfsubjectaccessreviews", "-f", "-"],
                body=canonical(request),
            )
            review = decode_json(raw, "controller network policy access")
            check(review.get("apiVersion") == version and review.get("kind") == request["kind"])
            check(review.get("spec") == request["spec"])
            status = review["status"]
            check(status.get("allowed") is True and not status.get("denied"))
            check(not status.get("evaluationError"))

    def request(self, method, path, *, json=None, headers=None):
        if method == "GET":
            check(json is None and headers is None)
            return self.kube.get(path)
        check(method == "PATCH" and path in self.policies)
        namespace, name, uid = self.policies[path]
        check(headers == {"Content-Type": "application/json-patch+json"})
        check(type(json) is list and len(json) == 3)
        identity, version, replacement = json
        check(identity == {"op": "test", "path": "/metadata/uid", "value": uid})
        check(version.get("op") == "test" and version.get("path") == "/metadata/resourceVersion")
        check(isinstance(version.get("value"), str) and version["value"])
        check(replacement.get("op") == "replace" and replacement.get("path") == "/spec")
        return decode_json(
            self.kube._run(
                [
                    "patch",
                    "networkpolicy",
                    name,
                    "-n",
                    namespace,
                    "--type=json",
                    "--patch-file=/dev/stdin",
                    "-o",
                    "json",
                ],
                body=canonical(json),
            ),
            "controller admission policy",
        )


class Terminal:
    """Dispatch the existing operations without restarting the caller."""

    def __init__(
        self,
        session,
        owner,
        gateway,
        read_pods,
        view,
        admission,
        network,
        *,
        placement_operator=None,
        observation_operator=None,
        control_ready=None,
        check_frontend=None,
        publish_s1=None,
        verify_published=None,
        node_reports=None,
        executor_access=None,
        preparation=None,
        require_preparation=False,
        read_lws=None,
        dra_kube=None,
        installer_ready=None,
    ):
        self.session, self.owner, self.gateway, self.read_pods = session, owner, gateway, read_pods
        self.view, self.admission = view, admission
        self.dra_kube = dra_kube
        self.installer_ready = installer_ready
        self.read_lws = read_lws
        self.network = network
        self.placement_operator = gateway if placement_operator is None else placement_operator
        self.observation_operator = observation_operator
        self.control_ready = control_ready
        self.require_preparation = require_preparation
        self.preparation = preparation
        self.executor_access = executor_access
        self.publish_s1 = publish_s1
        self.s1_publication = None
        self.verify_published = verify_published
        self.node_reports = node_reports
        self.check_frontend = check_frontend
        self.driver = None
        self.confirmed_closed = False
        self.start_attempted = False

    def start(self, report):
        """Run the initial actions once, polling only confirmed pending results."""
        check(not self.start_attempted and self.driver is None)
        if self.session is not None and self.session.node_owned_start:
            opened_here = False
            if self.require_preparation:
                preflight = self.step("preflight")
                report("preflight", preflight)
                publication = preflight["node_preparation"]["publication_state"]
                check(publication in {"PendingOriginal", "OriginalPairPublished"})
                if publication == "PendingOriginal":
                    self.start_attempted = True
                    prepared = self.step("prepare-hosts")
                    report("prepare-hosts", prepared)
                    if prepared.get("state") == "ServingBudgetDenied":
                        return
                    opened_here = prepared.get("state") == "ReviewedHostsPrepared"
            try:
                result = self.step("observe-s1")
                self.start_attempted = True
                report("observe-s1", result)
                if (
                    self.verify_published
                    and len(result["ready"]) == 2
                    and self.session.bootstrap_may_have_sent
                ):
                    report("handoff", self.step("handoff"))
            except (Exception, KeyboardInterrupt):
                if opened_here:
                    try:
                        terminals = self.step("close-hosts")
                    except Exception as error:
                        report(
                            "close-hosts",
                            {"state": "TerminalEvidenceIncomplete", **failure_location(error)},
                        )
                    else:
                        report("close-hosts", terminals)
                raise
            return
        report("preflight", self.step("preflight"))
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
        if action == "close-hosts":
            return self.session.close_prepared_hosts()
        if action == "prepare-hosts":
            check(self.executor_access is not None)
            deployment = self.view["deployment_id"]
            revision = self.view["revision"] - 1
            row = self.owner.serving_deployment(deployment)
            check(
                row["id"] == deployment and row["state"] == "Draft" and row["revision"] == revision
            )
            preview = self.owner.preflight_serving(deployment)
            if not serving_budget_fits(preview, deployment, revision, row["owner_id"]):
                return {
                    "state": "ServingBudgetDenied",
                    "credit_reason": preview["credit"].get("reason"),
                    "quota_reason": preview["quota"].get("reason"),
                    "reservation_created": False,
                }
            if self.view.get("runtime", {}).get("runtime_class", {}).get("handler") == "nvidia":
                runtime = self.view["runtime"]
                pins = self.admission["route_pins"]
                if isinstance(self.network, ManagedAdmissionNetwork):
                    self.network.verify_patch_access()

                def observed(_name, _value):
                    pass

                check_webhook_namespace(self.network, runtime, pins, observed)
                check_policy_slots(
                    self.network,
                    runtime,
                    self.view["gateway"],
                    pins,
                    self.admission["policy_hashes"],
                    observed,
                )
                check_admission_open(self.network, observed)
            return self.session.prepare_reviewed_hosts(self.executor_access)
        if action == "status":
            group = self.owner.serving_deployment(self.view["deployment_id"])
            return {k: group[k] for k in ("id", "state", "revision", "reservation_created")}
        if action in {"prepare-nodes", "preflight"}:
            deployment = self.view["deployment_id"]
            profile = self.view["profile_id"]
            placement = self.placement_operator.user_serving_placement(deployment, profile)
            check(
                placement["deployment_id"] == deployment
                and placement["profile_id"] == profile
                and placement["active"] is True
            )
            check_placement(
                self.placement_operator,
                deployment,
                profile,
                self.view["revision"] - 1,
                placement,
                lambda *_: None,
            )
            if action == "prepare-nodes":
                check(self.preparation is not None)
                return self.preparation(placement["profile"])
            result = {"state": "PlacementPreflightPassed", "reservation_created": False}
            if self.require_preparation:
                check(self.preparation is not None)
                result["node_preparation"] = self.preparation(placement["profile"])
            elif self.node_reports is not None:
                result["node_identities"] = self.node_reports(placement["profile"])
            if self.executor_access is not None:
                self.executor_access()
            return result
        if action in {"authenticate", "bootstrap", "observe-s1", "close", "observe-closed"}:
            if action == "authenticate" and not self.start_attempted:
                self.step("preflight")
            if action == "observe-s1" and self.session.node_owned_start:
                self.step("preflight")
            result = self.session.terminal_step(action)
            if action == "observe-s1" and self.publish_s1 and len(result["ready"]) == 2:
                self.s1_publication = self.publish_s1(self.session.original_s1_reports())
                result["publication"] = self.s1_publication
            if action == "observe-closed":
                self.confirmed_closed = len(result) == 2 and all(
                    value["terminal_exit_code"] == 0 for value in result.values()
                )
            return result
        if action == "handoff":
            check(self.verify_published is not None and self.s1_publication is not None)
            return self.session.handoff_prepared_pair(self.s1_publication, self.verify_published)
        if action == "admit":
            standby = None
            if self.installer_ready is not None:
                standby = self.installer_ready()

            def recheck_standby():
                observed = self.installer_ready()
                check(observed == standby)
                return observed

            if self.verify_published is not None:
                self.step("handoff")
            check(self.publish_s1 is None or self.s1_publication is not None)
            check(self.driver is None)
            runtime = (self.view or {}).get("runtime", {}).get("runtime_class") or {}
            managed = runtime.get("handler") == "nvidia" and self.session.node_owned_start
            if managed:
                if isinstance(self.network, ManagedAdmissionNetwork):
                    self.network.verify_patch_access()
                check(self.read_lws is not None and self.verify_published is not None)
                budget = self.view["runtime"].get("scope_resource_budget") or {}
                kwargs = {"dra_kube": self.dra_kube} if budget.get("claim_template") else {}
                driver = self.session.nvidia_driver(
                    self.view, self.verify_published, self.read_lws, **kwargs
                )
            else:
                if self.control_ready is not None:
                    self.control_ready()
                driver = self.session.driver_for_admission()
            self.driver = driver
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
                **({"installer_ready": recheck_standby} if standby is not None else {}),
                **({"observation_operator": self.observation_operator} if managed else {}),
                **(
                    {"meter_publishers": args["meter_publishers"]}
                    if managed and "meter_publishers" in args
                    else {}
                ),
                **(
                    {"check_frontend": self.check_frontend}
                    if self.check_frontend and not managed
                    else {}
                ),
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


def configured(config, directory, stack, *, cluster_network=False, host_inputs=None):
    host_relays = config.get("host_relays")
    reports = config.get("node_identity_release")
    s1_uid = config.get("s1_request_uid")
    access_uid = config.get("access_secret_uid")
    starter = config.get("session_starter")
    if starter is not None:
        shape(starter, "subject uid")
        uuid(starter["uid"])
        check(cluster_network and host_relays and s1_uid and reports and reports.get("preparation"))
    if s1_uid is not None:
        uuid(s1_uid)
    shape(
        config,
        "declaration management_plan management_sha256 central gateway generation credentials observer admission"
        + (" host_relays" if host_relays is not None else "")
        + (" node_identity_release" if reports is not None else "")
        + (" s1_request_uid" if s1_uid is not None else "")
        + (" session_starter" if starter is not None else "")
        + (" access_secret_uid" if access_uid is not None else ""),
    )
    shape(
        config["admission"],
        "keys policy route_pins policy_hashes stop_key"
        + (" meter_publishers" if "meter_publishers" in config["admission"] else "")
        + (" installer_review_uid" if "installer_review_uid" in config["admission"] else ""),
    )
    uuid(config["admission"]["stop_key"])
    declaration = config["declaration"]
    if declaration["profile"] == AUTHOR_PROFILE:
        declaration = author_pair(
            declaration,
            observed_at=datetime.now(UTC),
            remote_root=True,
            host_relay=host_relays is not None,
            starter_subject=starter["subject"] if starter else None,
        )
    check(declaration["profile"] == PROFILE)
    public_only(declaration)
    node_owned_start = bool(
        reports and {"service_pods", "dispatch_job"}.intersection(reports.get("start_delivery", {}))
    )
    credentials = config["credentials"]
    shape(
        credentials,
        "owner_token_file operator_token_file bootstrap_ca_file native_ca_file "
        + (
            "operator_expires_at "
            if not node_owned_start or "operator_expires_at" in credentials
            else ""
        )
        + (
            "observer_token_file"
            if host_relays is not None
            else "bootstrap_token_file bootstrap_expires_at"
        ),
    )
    if reports is not None:
        shape(
            reports,
            "release image"
            + (" preparation" if "preparation" in reports else "")
            + (" executor_review" if "executor_review" in reports else "")
            + (" start_accounts" if "start_accounts" in reports else "")
            + (" start_delivery" if "start_delivery" in reports else ""),
        )
        check(type(reports.get("preparation", False)) is bool)
        if "executor_review" in reports:
            shape(reports["executor_review"], "name uid job_uid")
            check(
                reports.get("preparation") and starter and s1_uid and cluster_network and access_uid
            )
        if "start_accounts" in reports:
            check(reports.get("preparation") is True and type(reports["start_accounts"]) is dict)
        if "start_delivery" in reports:
            check(starter is not None and "start_accounts" in reports)
            delivery = reports["start_delivery"]
            if "dispatch_job" in delivery:
                shape(delivery, "release plan dispatch_job")
                shape(delivery["dispatch_job"], "name uid")
                uuid(delivery["dispatch_job"]["uid"])
            else:
                shape(
                    delivery,
                    "release plan" + (" service_pods" if "service_pods" in delivery else ""),
                )
            shape(delivery["plan"], "name uid")
            uuid(delivery["plan"]["uid"])
    if reports and reports.get("preparation"):
        check(host_relays is not None and s1_uid is not None)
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

    management_subjects = {row["expected"]["executor_subject"] for row in management.value["nodes"]}
    check(len(management_subjects) == 1)
    management_subject = next(iter(management_subjects))
    if access_uid is not None:
        from scripts.runtime_controller_access import verify
        from scripts.runtime_s1_publication import request

        uuid(access_uid)
        check(cluster_network and starter and s1_uid and host_relays)
        directory_path = Path(management.value["kubeconfig"]).parent
        check(Path(management.value["kubeconfig"]) == directory_path / "management.kubeconfig")
        check(Path(credentials["observer_token_file"]) == directory_path / "observer.token")
        expected = request(
            placement,
            {
                n["target"]["node_uid"]: n["target"]["boot_id"]
                for n in declaration["nodes"].values()
            },
            {n["target"]["node_uid"]: n["attempt_id"] for n in declaration["nodes"].values()},
        )
        access = verify(
            directory_path,
            access_uid,
            expected,
            first["native"]["ca_sha256"],
            kubectl=management.value["kubectl"],
        )
        metadata = decode_json(private(directory_path / "access.json"), "access binding")
        check(metadata["request_uid"] == s1_uid)
        check(
            management_subject
            == "system:serviceaccount:" + metadata["namespace"] + ":" + access["management"]["name"]
        )
        check(starter["uid"] not in {v["uid"] for v in access.values()})
        check(first["executor_service_account"]["uid"] not in {v["uid"] for v in access.values()})
    if host_relays is not None:
        for node in declaration["nodes"].values():
            subject = (
                "system:serviceaccount:"
                + runtime["namespace"]["name"]
                + ":"
                + node["executor_service_account"]["name"]
            )
            check(subject != management_subject)
            if starter:
                check(
                    node["expected_subject"] == starter["subject"]
                    and starter["subject"] not in {subject, management_subject}
                )
                check(starter["uid"] != node["executor_service_account"]["uid"])
            else:
                check(node["expected_subject"] == subject)
    kube = PublisherKubernetes(
        management.value["kubeconfig"],
        management_subject,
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
    owner = stack.enter_context(
        client(
            config["central"],
            token(credentials["owner_token_file"]),
            cluster_network=cluster_network,
        )
    )
    operator = stack.enter_context(
        client(config["central"], operator_token, cluster_network=cluster_network)
    )
    gateway = stack.enter_context(
        client(config["gateway"], operator_token, cluster_network=cluster_network)
    )
    current = ExecutionCurrent(owner, operator, gateway, kube.get, generation=config["generation"])

    bootstrap_ca = check_ca(private(credentials["bootstrap_ca_file"]), first["target"]["ca_sha256"])
    native_ca = check_ca(private(credentials["native_ca_file"]), first["native"]["ca_sha256"])
    if host_relays is not None:
        check(bootstrap_ca == native_ca)
        for node in declaration["nodes"].values():
            check(
                node["native"] == first["native"]
                and node["target"]["server"] == first["native"]["server"]
            )

    def executor_access(*, s1_name=None):
        starting = s1_name is None
        if starter and s1_name is None:
            from scripts.runtime_original_start_review import projected_api
            from scripts.runtime_s1_publication import read_request, request

            account = first["executor_service_account"]
            system = first["target"]["system_namespace"]
            executor = {
                "subject": "system:serviceaccount:"
                + runtime["namespace"]["name"]
                + ":"
                + account["name"],
                "uid": account["uid"],
            }
            check(starter_access(projected_api(), starter, executor, system))
            s1_name = read_request(
                read_preparation, system, s1_uid, request(placement, boots, attempts)
            )["metadata"]["name"]
        if reports and "executor_review" in reports:
            from scripts.runtime_executor_evidence import verified_access
            from scripts.runtime_s1_publication import read_request, request

            check(node_owned_start)
            check(
                s1_name
                == read_request(
                    read_preparation,
                    identity_namespace,
                    s1_uid,
                    request(placement, boots, attempts),
                )["metadata"]["name"]
            )
            verify_access = verified_access
            options = {}
            if managed_inputs:
                from scripts.runtime_host_input_records import verified_prepared_access

                verify_access = verified_prepared_access
                options["prepared_sha"] = host_inputs[1]
            return verify_access(
                read_preparation,
                lambda path, body: request_token(kube, path, body),
                reports["executor_review"],
                request(placement, boots, attempts),
                s1_uid,
                identity_namespace,
                first["executor_service_account"],
                runtime["namespace"]["name"],
                clock=lambda: datetime.now(UTC),
                **options,
            )
        reviewed = preflight_executor(
            kube,
            first["executor_service_account"],
            runtime["namespace"]["name"],
            first["native"],
            native_ca,
            {node["target"]["system_namespace"] for node in declaration["nodes"].values()},
            s1_name=s1_name,
        )

        if starting and not node_owned_start:
            issuer.require_source()
        return reviewed

    def node_owned_credentials(*_):
        raise NodeOwnedBootstrapRequired("NodeOwnedBootstrapRequired")

    if node_owned_start:
        issuer = node_owned_credentials
    else:
        issuer = BootstrapIssuer(
            kube.get,
            lambda path, body: request_token(kube, path, body),
            current,
            None
            if host_relays is not None
            else lambda: (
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
        if host_inputs is not None:
            check(cluster_network and s1_uid and access_uid and node_owned_start)
            cfg["host_impact_file"] = str(host_inputs[0])
        shape(
            cfg,
            "target_file host_impact_file runtime helper image_ref image_id api_server api_ca_sha256",
        )
        if host_inputs is not None:
            cfg["host_inputs_sha"] = host_inputs[1]
        target = value["target"]
        check(load_target(cfg["target_file"]) == target)
        if node_owned_start and host_inputs and runtime["runtime_class"]["handler"] == "nvidia":
            cfg["api_server"] = managed_observer_endpoint(
                kube.get, cfg["api_server"], control["kubernetes"]
            )
        else:
            observer_endpoint(kube.get, cfg["api_server"])
        check(cfg["api_ca_sha256"] == value["native"]["ca_sha256"])
        current_helper(cfg["helper"], kube.get)
        uid = target["node_uid"]
        cfg.update(
            api=PilotKubernetesHTTPS(
                PilotTLSConfig(
                    target,
                    ca_file=credentials["bootstrap_ca_file"],
                    token_file=credentials[
                        "observer_token_file" if host_relays is not None else "bootstrap_token_file"
                    ],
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

    def read_host_observer(uid, request):
        return session.read_observer(uid, request)

    factory = ScheduledObserverFactory(
        root / "observer",
        owner,
        read_pods,
        read_lws,
        operator,
        kube,
        nodes,
        evidence
        / (
            "nvidia-admission"
            if node_owned_start and runtime["runtime_class"]["handler"] == "nvidia"
            else "driver/sequence/admission"
        ),
        observer["product"],
        private(observer["product_ca_file"]),
        observer["product_ca_sha256"],
        observer_relay=read_host_observer if host_relays is not None else None,
        s1_request_uid=s1_uid,
    )
    paired = PairedObservationPreparation(owner, read_pods, read_lws, factory, boots)
    managed_inputs = False
    read_preparation = kube.get
    if host_inputs is not None:
        from scripts.runtime_host_input_records import MANAGED_NVIDIA, managed_node_starts

        bundle = json.loads(private(host_inputs[0], 1048576))
        if bundle.get("profile") == MANAGED_NVIDIA:
            from scripts.runtime_host_input_records import check_managed_placement, management_reads
            from scripts.runtime_s1_publication import request

            attempts_by_node = {
                value["target"]["node_uid"]: value["attempt_id"]
                for value in declaration["nodes"].values()
            }
            check(
                node_owned_start
                and starter
                and access_uid
                and s1_uid
                and reports.get("executor_review")
            )
            check(
                runtime["runtime_class"]["handler"]
                == runtime["runtime_class"]["object"]["name"]
                == "nvidia"
            )
            check_managed_placement(bundle["placement"]["runtime"], runtime)
            read_preparation = stack.enter_context(
                management_reads(Path(management.value["kubeconfig"]), bundle["ca_sha256"])
            )
            check(
                managed_node_starts(
                    bundle,
                    request(placement, boots, attempts_by_node),
                    s1_uid,
                    first["target"]["system_namespace"],
                    read_preparation,
                )
                == host_inputs[1]
            )
            managed_inputs = True
    if not managed_inputs:
        paired.preflight()
    gateway_namespace = placement["gateway"]["namespace"]["name"]
    if managed_inputs:
        network = ManagedAdmissionNetwork(
            kube, namespace, gateway_namespace, config["admission"]["route_pins"]
        )
    else:
        network = AdmissionNetwork(
            next(iter(nodes.values()))["api"], (namespace, gateway_namespace)
        )

    def control_ready():
        check_control_services(
            kube.get,
            product_ns,
            placement["gateway"]["namespace"]["name"],
            set(declaration["nodes"]),
        )

    attempts = (
        {row["target"]["node_uid"]: row["attempt_id"] for row in declaration["nodes"].values()}
        if reports and reports.get("preparation")
        else None
    )
    identity_namespace = product_ns
    if attempts is not None:
        target = first["target"]
        identity_namespace = target["system_namespace"]
        uid = target["system_namespace_uid"]
        check(
            all(
                node["target"]["system_namespace"] == identity_namespace
                and node["target"]["system_namespace_uid"] == uid
                for node in declaration["nodes"].values()
            )
        )
        meta = kube.get("/api/v1/namespaces/" + identity_namespace)["metadata"]
        check(
            meta["name"] == identity_namespace
            and meta["uid"] == uid
            and not meta.get("deletionTimestamp")
        )

    def approved_input_receipts(profile, *, witnesses_only=False):
        from scripts.runtime_node_identity import delivery_reports

        delivery = reports["start_delivery"]
        return delivery_reports(
            read_preparation,
            profile,
            identity_namespace,
            delivery["release"],
            {
                "deploymentID": profile["deployment_id"],
                "startDelivery": {"plan": delivery["plan"]},
                "originalStart": {"requestUID": s1_uid, "accounts": reports["start_accounts"]},
                "s1Attempts": attempts,
                "image": reports["image"],
                **(
                    {"identityRefresh": bundle["delivery"]["identityRefresh"]}
                    if managed_inputs and "identityRefresh" in bundle["delivery"]
                    else {}
                ),
            },
            **({"witnesses_only": True} if witnesses_only else {}),
        )

    def current_node_starts(receipts):
        from scripts.runtime_node_identity import read_node_start_requests

        delivery = reports["start_delivery"]
        if "dispatch_job" in delivery:
            return read_dispatched_node_starts(
                read_preparation,
                identity_namespace,
                receipts,
                delivery["dispatch_job"],
                delivery["plan"],
                lambda: datetime.now(UTC),
            )
        return read_node_start_requests(
            kube.get,
            identity_namespace,
            receipts,
            delivery["service_pods"],
            lambda: datetime.now(UTC),
        )

    def prepare_nodes(profile):
        from scripts.runtime_node_identity import verify_node_preparation

        check(reports is not None and s1_uid is not None)
        result = verify_node_preparation(
            read_preparation,
            profile,
            identity_namespace,
            reports["release"],
            reports["image"],
            s1_uid,
            first["executor_service_account"]["uid"],
            executor_access,
            attempts=attempts,
            start_accounts=reports.get("start_accounts"),
            allow_s1_replay=node_owned_start,
            **(
                {"witnesses": approved_input_receipts(profile, witnesses_only=True)}
                if managed_inputs and "identityRefresh" in bundle["delivery"]
                else {}
            ),
        )
        if "start_delivery" in reports:
            result["approved_input_receipts"] = approved_input_receipts(profile)
            if node_owned_start:
                from scripts.runtime_s1_publication import status

                result["publication_state"] = status(
                    read_preparation, identity_namespace, s1_uid, profile, boots, attempts
                )["state"]
                result["node_start_requests"] = current_node_starts(
                    result["approved_input_receipts"]
                )
        return result

    session = OriginalNativeOperatorSession(
        declaration,
        evidence,
        management=management,
        check_execution=current,
        issue_credentials=issuer,
        read_node_starts=(
            (lambda: current_node_starts(approved_input_receipts(placement)))
            if node_owned_start
            else None
        ),
        starter_subject=starter["subject"] if starter else None,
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
    targets = {
        value["target"]["node_uid"]: value["target"] for value in declaration["nodes"].values()
    }

    def check_frontend(uid, listener_path):
        return wait_kubelet_runtime(kube.get, targets[uid], listener_path)

    stack.callback(session.disconnect_prepared_hosts)

    def standby():
        from scripts.runtime_nvidia_serving import installer_standby

        if not config["admission"].get("installer_review_uid"):
            raise ValueError("MeterInstallerReviewUIDRequired")
        publication = published_s1_status(
            read_preparation, identity_namespace, s1_uid, placement, boots, attempts=attempts
        )
        return installer_standby(
            read_preparation,
            identity_namespace,
            publication,
            config["admission"]["installer_review_uid"],
        )

    return Terminal(
        session,
        owner,
        gateway,
        read_pods,
        placement,
        config["admission"],
        network,
        # Placement publication and checks use the gateway's transport catalog.
        placement_operator=gateway,
        observation_operator=operator,
        read_lws=read_lws,
        dra_kube=kube,
        installer_ready=standby
        if node_owned_start and (runtime.get("scope_resource_budget") or {}).get("claim_template")
        else None,
        publish_s1=(
            lambda rows: publish_s1_pair(
                kube, identity_namespace, s1_uid, placement, rows, attempts=attempts
            )
        )
        if s1_uid
        else None,
        verify_published=(
            lambda: published_s1_status(
                read_preparation, identity_namespace, s1_uid, placement, boots, attempts=attempts
            )
        )
        if node_owned_start
        else None,
        require_preparation=bool(reports and reports.get("preparation")),
        preparation=prepare_nodes if host_relays is not None and reports and s1_uid else None,
        executor_access=executor_access if host_relays is not None else None,
        node_reports=(
            lambda profile: read_reports(
                kube.get, profile, identity_namespace, reports["release"], reports["image"]
            )
        )
        if reports is not None
        else None,
        control_ready=control_ready if host_relays is not None else None,
        check_frontend=check_frontend if host_relays is not None else None,
    )


def read_dispatched_node_starts(get, namespace, reports, job_ref, review_ref, clock):
    """Resolve the original two service Pods from the pinned controller Job's decision."""
    from scripts.runtime_node_identity import read_node_start_requests, require

    name = job_ref["name"]
    require(re.fullmatch(r"gp-start-dispatch-[0-9a-f]{16}", name), "invalid dispatch Job name")
    job_uid = str(UUID(job_ref["uid"]))
    job = get(f"/apis/batch/v1/namespaces/{namespace}/jobs/{name}")
    meta = job["metadata"]
    require(
        meta["name"] == name
        and meta["namespace"] == namespace
        and meta["uid"] == job_uid
        and not meta.get("deletionTimestamp")
        and meta["annotations"].get("meta.helm.sh/release-name") == "gp-runtime-controller"
        and meta["annotations"].get("meta.helm.sh/release-namespace") == namespace
        and job["status"].get("succeeded") == 1
        and job["spec"]["backoffLimit"] == 0,
        "controller dispatch Job changed or incomplete",
    )
    base = f"/api/v1/namespaces/{namespace}"
    configuration = get(base + "/configmaps/" + name)
    require(
        configuration.get("immutable") and not configuration["metadata"].get("deletionTimestamp"),
        "controller dispatch configuration changed",
    )
    delivery = json.loads(configuration["data"]["dispatch.json"])
    plan = json.loads(configuration["data"]["plan.json"])
    require(
        delivery["review"] == review_ref and delivery["bootstrapRuntime"] == "node-preparation",
        "controller dispatch review changed",
    )
    reviewed = get(base + "/configmaps/" + review_ref["name"])
    require(
        reviewed.get("immutable") is True
        and not reviewed["metadata"].get("deletionTimestamp")
        and reviewed["metadata"]["uid"] == review_ref["uid"]
        and reviewed["data"]["plan.json"] == configuration["data"]["plan.json"]
        and {uid: ref["uid"] for uid, ref in delivery["pods"].items()}
        == {r["node_uid"]: r["reporter_pod_uid"] for r in reports.values()},
        "dispatch input differs from reviewed node pair",
    )
    pods = get(base + "/pods?labelSelector=batch.kubernetes.io%2Fcontroller-uid%3D" + job_uid)[
        "items"
    ]
    require(len(pods) == 1, "expected one original dispatch Pod")
    pod = pods[0]
    owners = pod["metadata"].get("ownerReferences", [])
    require(
        len(owners) == 1
        and owners[0].get("controller") is True
        and owners[0]["kind"] == "Job"
        and owners[0]["name"] == name
        and owners[0]["uid"] == job_uid
        and not pod["metadata"].get("deletionTimestamp")
        and pod["status"]["phase"] == "Succeeded"
        and plan["starter"]["subject"]
        == "system:serviceaccount:" + namespace + ":" + pod["spec"]["serviceAccountName"]
        and any(
            v["name"] == "plan" and v.get("configMap", {}).get("name") == name
            for v in pod["spec"]["volumes"]
        ),
        "controller dispatch Pod changed",
    )
    (container,) = pod["status"]["containerStatuses"]
    end = container["state"]["terminated"]
    require(
        container["name"] == "review" and container["restartCount"] == 0 and end["exitCode"] == 0,
        "controller dispatch failed",
    )
    decision = json.loads(end["message"])
    require(decision["state"] == "NodeStartRequestsReceived", "controller has no completed pair")
    requests = read_node_start_requests(get, namespace, reports, decision["service_pods"], clock)
    require(requests == decision["requests"], "controller and node requests differ")
    return requests


def failure_location(error):
    result = {}
    # Report the failing code location without logging credentials or API payloads.
    trace = error.__traceback__
    while trace is not None:
        code = trace.tb_frame.f_code
        if code.co_filename == __file__:
            result["operation"] = code.co_name
            result["line"] = trace.tb_lineno
        elif Path(code.co_filename).parent == Path(__file__).parent and code.co_name not in {
            "check",
            "require",
            "_check",
        }:
            result["source"] = Path(code.co_filename).name
            result["source_line"] = trace.tb_lineno
        trace = trace.tb_next
    result["error_type"] = type(error).__name__
    return result


def report_action(action, result):
    print(json.dumps({"action": action, "result_sha256": digest(result)}), flush=True)
    if action in {
        "preflight",
        "prepare-nodes",
        "prepare-hosts",
        "handoff",
        "close-hosts",
        "authenticate",
        "bootstrap",
        "observe-s1",
        "progress",
        "observe-stop",
        "status",
    }:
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
    parser.add_argument(
        "--cluster-network", action="store_true", help="Use service HTTPS from the controller Pod"
    )
    parser.add_argument("--host-inputs-sha")
    parser.add_argument("--prepare-s1", action="store_true")
    args = parser.parse_args(argv)
    try:
        with ExitStack() as stack:
            raw = check_ca(private(args.config, 8 * 1048576), args.config_sha256)
            config = decode_json(raw, "original operator configuration")
            reference = config.get("declaration", {})
            if isinstance(reference, dict) and reference.get("profile") == SCOPED_INPUT:
                check(
                    args.cluster_network
                    and config.get("session_starter")
                    and config.get("s1_request_uid")
                )
                shape(reference, "profile sha256 request allocations")
                source = private(args.config.with_name("native-scope.json"), 1048576)
                check_ca(source, reference["sha256"])
                config["declaration"] = bind_reviewed_attempts(
                    decode_json(source, "native scope input"),
                    reference["request"],
                    reference["allocations"],
                )
            if args.cluster_network:
                check((args.stdin or args.check) and config.get("host_relays") is not None)
            tty = None
            if args.stdin:
                check(not args.check and config.get("host_relays") is not None)
                tty = sys.stdin
            elif not args.check:
                tty = stack.enter_context(open("/dev/tty", encoding="utf-8"))
                check(tty.isatty())
            options = {"cluster_network": True} if args.cluster_network else {}
            if args.host_inputs_sha is not None:
                from scripts.runtime_host_input_records import verify_projected

                check(args.cluster_network and args.stdin and config.get("s1_request_uid"))
                private_dir = args.config.parent
                access = decode_json(
                    private(private_dir / "access.json", 1048576), "controller access"
                )
                check(
                    access["request_uid"] == config["s1_request_uid"]
                    and access["secret_uid"] == config["access_secret_uid"]
                )
                verify_projected(private_dir, args.host_inputs_sha)
                options["host_inputs"] = (private_dir / "host-inputs.json", args.host_inputs_sha)
            terminal = configured(config, args.directory, stack, **options)
            if args.prepare_s1:
                from scripts.runtime_host_input_records import MANAGED_NVIDIA

                check(args.stdin and args.cluster_network and args.host_inputs_sha)
                check(
                    json.loads(private(options["host_inputs"][0], 1048576))["profile"]
                    == MANAGED_NVIDIA
                )
                check(terminal.require_preparation and terminal.session.node_owned_start)
                terminal.start(report_action)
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
                except HostPreparationEnded as error:
                    print(
                        json.dumps(
                            {"action": action, "state": "HostPreparationEnded", **error.record}
                        ),
                        flush=True,
                    )
                except NodeSessionExecutionUnavailable:
                    print(
                        json.dumps(
                            {"action": action, "state": "PreparedSessionHasNoExecutionControl"}
                        ),
                        flush=True,
                    )
                except NodeOwnedBootstrapRequired:
                    print(
                        json.dumps({"action": action, "state": "NodeOwnedBootstrapRequired"}),
                        flush=True,
                    )
                except ExecutorBootstrapAccessDenied as error:
                    print(
                        json.dumps({"action": action, **error.diagnostic()}),
                        flush=True,
                    )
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
                except ControlServiceUnavailableForTransition as error:
                    print(
                        json.dumps(
                            {
                                "action": action,
                                "state": "ControlServiceUnavailableForTransition",
                                "service": str(error),
                            }
                        ),
                        flush=True,
                    )
                except KubeletRuntimeEndpointNotReady:
                    print(
                        json.dumps({"action": action, "state": "KubeletRuntimeEndpointNotReady"}),
                        flush=True,
                    )
                except ApiError as error:
                    state = "RejectedOrUncertain"
                    if error.status == 409 and error.code in (
                        "ServingIncidentQuarantined",
                        "CreditExposureUncertain",
                    ):
                        state = error.code
                    record = {"action": action, "state": state}
                    if args.cluster_network:
                        record.update(failure_location(error))
                        if type(error.status) is int and 100 <= error.status <= 599:
                            record["http_status"] = error.status
                    print(json.dumps(record), flush=True)
                except (Exception, KeyboardInterrupt) as error:
                    record = {"action": action, "state": "RejectedOrUncertain"}
                    if args.cluster_network:
                        record.update(failure_location(error))
                    print(json.dumps(record), flush=True)
    except HostPreparationEnded as error:
        print(json.dumps({"state": "HostPreparationEnded", **error.record}), flush=True)
        return 2
    except ObserverServiceAccountConflict as error:
        print(
            json.dumps({"state": "ObserverServiceAccountConflict", "node_uid": error.node_uid}),
            flush=True,
        )
        return 2
    except (Exception, KeyboardInterrupt) as error:
        result = {"state": "OperatorSetupRejectedOrTerminated"}
        if args.cluster_network:
            result.update(failure_location(error))
        print(json.dumps(result), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
