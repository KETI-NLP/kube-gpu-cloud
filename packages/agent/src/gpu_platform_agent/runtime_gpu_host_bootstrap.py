"""Explicit node bootstrap, separate from observer CREATE and user execution.

The declaration binds the SAME existing S1 event engine to a new, honest
pre-CID host attempt. It creates no source/key, observer receipt or allocation
authority. Actual user execution still requires all original native/central
permissions and signed custody; the Kubernetes checks below are deny-only.
"""

import json
import os
import stat
import threading

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_agent.nri_s1_review import validate_pilot_target
from gpu_platform_agent.runtime_gpu_host_daemon import request
from gpu_platform_agent.runtime_gpu_host_plan import check
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts

PROFILE = "gpu-platform-original-gpu-node-bootstrap/v1"


def declaration(value):
    """Pure, closed, detached scope/artifact declaration; never a receipt."""
    value = json.loads(canonical(value))
    shape(value, "profile target expected_subject manager daemon link_pin")
    check(value["profile"] == PROFILE)
    validate_pilot_target(value["target"])
    subject = value["expected_subject"]
    check(type(subject) is str and 0 < len(subject) <= 256 and subject.strip() == subject)
    shape(value["manager"], "manager_sha256 library library_sha256")
    sha(value["manager"]["manager_sha256"])
    sha(value["manager"]["library_sha256"])
    path_parts(value["manager"]["library"])
    request(value["daemon"])
    shape(value["link_pin"], "directory directory_pin")
    path_parts(value["link_pin"]["directory"])
    pin = value["link_pin"]["directory_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(v) is int for v in pin.values()))
    check(pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o40700)
    DirectoryPin(**pin)
    return value


def transport_inputs(value, declared):
    value = json.loads(canonical(value))
    shape(value, "ca_file token_file" + (" connect_address" if "connect_address" in value else ""))
    for key in ("ca_file", "token_file"):
        path_parts(value[key])
    # Constructor is I/O-free; pinned CA is opened only by the real transport.
    PilotTLSConfig(declared["target"], **value)
    return value


class OriginalGPUNodeBootstrap:
    """SAME concrete HTTPS port; fresh subject/access/scope around each effect.

    POST is restricted here to non-persisted self reviews. No CREATE/DELETE of
    cluster objects, credential delegation, discovery or callback injection.
    Read-only journal inspection never constructs this port or needs its token.
    """

    def __init__(
        self, declared, credentials, *, transport_handoff=None, transport_entry_only=False
    ):
        self.declared = declaration(declared)
        check(type(transport_entry_only) is bool)
        check(not transport_entry_only or transport_handoff is not None)
        self.transport_handoff = transport_handoff
        self.transport_entry_only = transport_entry_only
        credentials = transport_inputs(credentials, self.declared)
        config = PilotTLSConfig(self.declared["target"], **credentials)
        self.transport = PilotKubernetesHTTPS(config)
        self.pid = os.getpid()
        self.lock = threading.RLock()
        self.credential_pin = None
        self.pin = (
            self.pid,
            self.lock,
            digest(self.declared),
            self.transport,
            config,
            digest(config.target),
            digest(config.values),
            self.transport.http,
            transport_handoff,
            transport_entry_only,
        )
        self.current()

    def _local(self):
        config = self.transport.config
        check(type(self.transport) is PilotKubernetesHTTPS and type(config) is PilotTLSConfig)
        assert isinstance(config, PilotTLSConfig)
        check(
            self.lock is self.pin[1]
            and self.transport is self.pin[3]
            and config is self.pin[4]
            and self.transport.http is self.pin[7]
            and self.transport_handoff is self.pin[8]
            and self.transport_entry_only is self.pin[9]
        )  # Opaque ports cannot satisfy an original pin through overloaded equality.
        check(
            self.pin
            == (
                os.getpid(),
                self.lock,
                digest(self.declared),
                self.transport,
                config,
                digest(config.target),
                digest(config.values),
                self.transport.http,
                self.transport_handoff,
                self.transport_entry_only,
            )
        )
        check(config.target == self.declared["target"] == self.transport.target)
        if self.transport_handoff is not None:
            from gpu_platform_agent.runtime_kubelet_transition import OriginalKubeletRouteHandoff

            check(type(self.transport_handoff) is OriginalKubeletRouteHandoff)
            self.transport_handoff.current(self.declared, entry_only=self.transport_entry_only)
        if self.credential_pin is not None:
            fd, pin = self.credential_pin
            check(file_identity(os.fstat(fd)) == pin)
            with opened(config["token_file"], directory=False) as current:
                check(file_identity(os.fstat(current)) == pin)

    def _review(self, path, body):
        # Deliberately bypass only Pilot's object-write guard for these TWO
        # non-persisted review endpoints, never for arbitrary object requests.
        self._local()
        check(
            path
            in {
                "/apis/authentication.k8s.io/v1/selfsubjectreviews",
                "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            }
        )
        result = KubernetesHTTPS.request(self.transport, "POST", path, body)
        self._local()
        check(type(result) is dict)
        check(result.get("apiVersion") == body["apiVersion"] and result.get("kind") == body["kind"])
        if path.endswith("/selfsubjectaccessreviews"):
            attributes = result.get("spec", {}).get("resourceAttributes")
            check(type(attributes) is dict)
            attributes = dict(attributes)
            attributes.setdefault("group", "")  # Kubernetes core-group omitempty.
            check(attributes == body["spec"]["resourceAttributes"])
        return result

    def _snapshot(self):
        self._local()
        target = self.declared["target"]
        subject = self._review(
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview", "spec": {}},
        )
        check(subject["status"]["userInfo"]["username"] == self.declared["expected_subject"])
        access = self._review(
            "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {
                    "resourceAttributes": {
                        "namespace": target["system_namespace"],
                        "verb": "create",
                        "group": "",
                        "resource": "pods",
                    }
                },
            },
        )
        check(access["status"].get("allowed") is True)
        check(not access["status"].get("denied") and not access["status"].get("evaluationError"))
        identities = []
        for name, uid in (
            ("kube-system", target["cluster_uid"]),
            (target["system_namespace"], target["system_namespace_uid"]),
            (target["trial_namespace"], target["trial_namespace_uid"]),
        ):
            row = self.transport.request("GET", "/api/v1/namespaces/" + name)
            check(row.get("apiVersion") == "v1" and row.get("kind") == "Namespace")
            check(row["metadata"]["name"] == name and row["metadata"]["uid"] == uid)
            check(not row["metadata"].get("deletionTimestamp"))
            identities.append((name, uid))
        node = self.transport.request("GET", "/api/v1/nodes/" + target["node"])
        check(node.get("apiVersion") == "v1" and node.get("kind") == "Node")
        check(
            node["metadata"]["name"] == target["node"]
            and node["metadata"]["uid"] == target["node_uid"]
        )
        check(not node["metadata"].get("deletionTimestamp"))
        check(node["status"]["nodeInfo"]["bootID"] == target["boot_id"])
        check(node["spec"].get("unschedulable", False) is False)
        ready = [c["status"] for c in node["status"]["conditions"] if c["type"] == "Ready"]
        # Health of the endpoint being bootstrapped cannot grant or deny its
        # own initial transport. Only the original route/held-FD guard enables
        # this branch; normal bootstrap and EVERY user/native gate are intact.
        check(
            ready == ["True"]
            or (self.transport_handoff is not None and ready in (["False"], ["Unknown"]))
        )
        self._local()
        return identities, target["node_uid"], target["boot_id"]

    def current(self):
        check(os.getpid() == self.pid)  # Before an inherited mutex.
        with self.lock:
            self._local()
            check(self.credential_pin is None)
            # Allow rotation BETWEEN polls, never splice one subject's review
            # with another token's rights during the SAME current check.
            with opened(self.transport.config["token_file"], directory=False) as fd:
                info = os.fstat(fd)
                check(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid())
                check(info.st_nlink == 1 and not info.st_mode & 0o077 and 0 < info.st_size <= 16384)
                self.credential_pin = fd, file_identity(info)
                try:
                    before = self._snapshot()
                    check(before == self._snapshot())
                    self._local()
                finally:
                    self.credential_pin = None
        return {
            "node_bootstrap_scope_current": True,
            "observer_create_verified": False,
            "user_execution_verified": False,
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }
