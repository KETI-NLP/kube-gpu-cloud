"""Publish a scoped public workload specification and await the installer's create reply."""

import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_evidence import canonical

from scripts.runtime_meter_workloads import workloads
from scripts.runtime_observer_group_binding import require


class ReviewedManagementAPI(KubernetesHTTPS):
    """Resolve a downstream API through the manager's authenticated Kubernetes endpoint."""

    def __init__(self, config, context, target):
        server = urlsplit(config["server"])
        require(
            server.scheme == "https"
            and server.hostname
            and not (server.username or server.password or server.query or server.fragment),
            "InvalidManagementEndpoint",
        )
        super().__init__(config)
        self.target = target
        self.scope_verified = False
        require(
            context == target["context"]
            and target["server"] == "https://kubernetes.default.svc:443",
            "InstallerClusterChanged",
        )
        ca = self.request(
            "GET", f"/api/v1/namespaces/{target['system_namespace']}/configmaps/kube-root-ca.crt"
        )
        cluster = self.request("GET", "/api/v1/namespaces/kube-system")
        require(
            ca["metadata"]["namespace"] == target["system_namespace"]
            and hashlib.sha256(ca["data"]["ca.crt"].encode()).hexdigest() == target["ca_sha256"]
            and cluster["metadata"]["uid"] == target["cluster_uid"],
            "InstallerClusterChanged",
        )
        self.scope = {key: target[key] for key in ("context", "server", "ca_sha256")}

    def request(self, method, path, body=None, *, patch=False):
        require(
            method == "GET" or method == "POST" and self.scope_verified,
            "InvalidManagementOperation",
        )
        return super().request(method, path, body, patch=patch)

    def logs_scoped(self, namespace, pod, container):
        require(
            self.scope_verified
            and namespace == self.target["system_namespace"]
            and all(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,62}", s) for s in (pod, container)),
            "InvalidMeteringLogScope",
        )
        return self._request(
            "GET",
            f"/api/v1/namespaces/{namespace}/pods/{pod}/log?container={container}&limitBytes=65536",
            text=True,
        )

    def delete_with_status(self, path, body):
        raise ValueError("InvalidManagementOperation")


class MeterApproval:
    def __init__(self, config, helm, approval, installer_pod):
        self.kubectl = ["kubectl", "--kubeconfig", str(config), "--request-timeout=8s"]
        self.helm = [helm, "--kubeconfig", str(config)]
        self.approval = approval
        self.pod = installer_pod
        self.chart = Path(__file__).resolve().parents[1] / "deploy/runtime-observer-installer"

    def publish(self, obj, stage, current):
        slot = self.approval["binding_slot"]
        ns = slot["namespace"]
        meta = obj["metadata"]
        annotations = meta["annotations"]
        node_uid = annotations["gpu-platform.dev/node-uid"]
        require(
            node_uid in self.approval["nodes"] and meta["namespace"] == ns, "MeteringNodeChanged"
        )
        source, template, _, phase = next(
            item for item in workloads(slot["s1_uid"], node_uid) if item[2] == meta["name"]
        )
        require(source == annotations["gpu-platform.dev/source-id"], "MeteringSourceChanged")
        node_spec = obj["spec"] if phase == "session" else obj["spec"]["template"]["spec"]
        (term,) = node_spec["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"]
        (field,) = term["matchFields"]
        (node,) = field["values"]
        cli = [*self.kubectl, "-n", ns]
        current()
        # Obtain the API server's Pod defaults before pinning the entire spec. The
        # dispatcher's identifying label is added only to its actual create request.
        preview = json.loads(
            subprocess.check_output(
                [*cli, "create", "--dry-run=server", "-f", "-", "-o", "json"], input=canonical(obj)
            )
        )
        manifest = {
            "apiVersion": obj["apiVersion"],
            "kind": obj["kind"],
            "metadata": meta,
            "spec": preview["spec"]
            if phase == "session"
            else {"template": {"spec": preview["spec"]["template"]["spec"]}},
        }
        item = {"node": node, "workload": manifest}
        if phase == "session":
            item["stageUID"] = stage["uid"]
        values = {
            "reviewedWorkloads": dict(
                requestName=slot["s1_name"],
                requestUID=slot["s1_uid"],
                slotUID=slot["uid"],
                workspace=self.approval["workspace"]["name"],
                items=[item],
            )
        }
        current()
        subprocess.run(
            [
                *self.helm,
                "-n",
                ns,
                "install",
                template,
                str(self.chart),
                "--atomic",
                "--timeout",
                "30s",
                "-f",
                "-",
            ],
            input=canonical(values),
            check=True,
            stdout=subprocess.DEVNULL,
        )
        review_uid = subprocess.check_output(
            [*cli, "get", "podtemplate", template, "-o", "jsonpath={.metadata.uid}"], text=True
        )
        while datetime.now(UTC) < datetime.fromisoformat(self.approval["expires_at"]):
            current()
            pod = json.loads(
                subprocess.check_output([*cli, "get", "pod", self.pod["name"], "-o", "json"])
            )
            require(
                pod["metadata"]["uid"] == self.pod["uid"]
                and not pod["metadata"].get("deletionTimestamp")
                and self.approval["installer_subject"]
                == f"system:serviceaccount:{ns}:{pod['spec']['serviceAccountName']}",
                "MeteringInstallerChanged",
            )
            output = subprocess.check_output([*cli, "logs", self.pod["name"], "-c", "installer"])
            for line in output.splitlines():
                if not line.startswith(b"{"):
                    continue
                row = json.loads(line)
                if row.get("metering_create") == meta["name"]:
                    require(
                        row["approval_uid"] == review_uid
                        and row["response"]["metadata"]["annotations"][
                            "gpu-platform.dev/meter-approval"
                        ]
                        == review_uid,
                        "MeteringReplyChanged",
                    )
                    return row["response"]
            require(pod["status"]["phase"] not in ("Succeeded", "Failed"), "MeteringInstallerEnded")
            time.sleep(1)
        raise ValueError("CompactInstallWindowExpired")
