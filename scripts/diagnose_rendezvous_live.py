"""Opt-in GPU-zero headless DNS publication/cache diagnostic; UID-scoped cleanup."""

import argparse
import copy
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(UTC).isoformat()


class Probe:
    def __init__(self, args):
        self.out = args.output.resolve()
        self.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.cfg = json.loads(args.reference.read_text())
        self.service_mode = args.service_mode
        self.base = [
            "kubectl",
            "--kubeconfig=" + str(args.kubeconfig),
            "--context=local",
            "--request-timeout=10s",
        ]
        self.ns = "gpu-platform-dns-" + uuid4().hex[:10]
        self.records = []
        self.result = {
            "started_at": now(),
            "namespace": self.ns,
            "gpu_requested": 0,
            "service_mode": self.service_mode,
            "timeline": [],
            "objects": self.records,
        }

    def call(self, args, body=None):
        result = subprocess.run(
            self.base + args,
            input=json.dumps(body) if body is not None else None,
            text=True,
            capture_output=True,
            timeout=15,
        )
        if result.returncode:
            raise RuntimeError(f"kubectl {args[:2]} failed: {result.stderr[:300]}")
        return json.loads(result.stdout) if result.stdout.strip() else None

    def save(self):
        (self.out / "evidence.json").write_text(json.dumps(self.result, indent=2) + "\n")

    def create(self, body):
        body["metadata"].setdefault("annotations", {})["gpu-platform.dev/test-run"] = self.ns
        obj = self.call(["create", "-f", "-", "-o", "json"], body)
        self.records.append(
            {
                "kind": obj["kind"],
                "name": obj["metadata"]["name"],
                "uid": obj["metadata"]["uid"],
                "at": now(),
            }
        )
        self.save()
        return obj

    def job(self, name, rank, program, arguments=None, target=False):
        spec = {
            "restartPolicy": "Never",
            "automountServiceAccountToken": False,
            "activeDeadlineSeconds": 150,
            "nodeSelector": {"kubernetes.io/hostname": self.cfg["ranks"][rank]["node_name"]},
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 65532,
                "runAsGroup": 65532,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": "probe",
                    "image": self.cfg["ranks"][rank]["image"],
                    "imagePullPolicy": "Never",
                    "command": ["python", "-c", program] + (arguments or []),
                    "resources": {
                        "requests": {"cpu": "250m", "memory": "128Mi"},
                        "limits": {"cpu": "250m", "memory": "128Mi"},
                    },
                    "securityContext": {
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "capabilities": {"drop": ["ALL"]},
                    },
                }
            ],
        }
        return self.create(
            {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "metadata": {"name": name, "namespace": self.ns},
                "spec": {
                    "backoffLimit": 0,
                    "activeDeadlineSeconds": 150,
                    "template": {
                        "metadata": {"labels": {"dns-target": "yes" if target else "no"}},
                        "spec": spec,
                    },
                },
            }
        )

    def observe(self):
        pods = self.call(["get", "pods", "-n", self.ns, "-o", "json"])["items"]
        slices = self.call(["get", "endpointslices", "-n", self.ns, "-o", "json"])["items"]
        self.result["timeline"].append(
            {
                "at": now(),
                "pods": [
                    {
                        "uid": p["metadata"]["uid"],
                        "name": p["metadata"]["name"],
                        "node": p["spec"].get("nodeName"),
                        "ip": p["status"].get("podIP"),
                        "phase": p["status"]["phase"],
                        "conditions": p["status"].get("conditions", []),
                        "containers": p["status"].get("containerStatuses", []),
                    }
                    for p in pods
                ],
                "slices": slices,
            }
        )
        self.save()
        return pods

    def logs(self, pod):
        result = subprocess.run(
            self.base + ["logs", "-n", self.ns, pod["metadata"]["name"], "--limit-bytes=131072"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return result.stdout if result.returncode == 0 else ""

    def run(self):
        cluster = self.call(["get", "ns", "kube-system", "-o", "json"])
        assert cluster["metadata"]["uid"] == self.cfg["cluster_uid"]
        for pin in self.cfg["ranks"]:
            node = self.call(["get", "node", pin["node_name"], "-o", "json"])
            assert node["metadata"]["uid"] == pin["node_uid"] and not node["spec"].get(
                "unschedulable"
            )
            assert any(
                c["type"] == "Ready" and c["status"] == "True" for c in node["status"]["conditions"]
            )
        dns = self.call(
            ["get", "pods", "-n", "kube-system", "-l", "k8s-app=kube-dns", "-o", "json"]
        )["items"]
        service = self.call(
            ["get", "svc", "-n", "kube-system", "-l", "k8s-app=kube-dns", "-o", "json"]
        )["items"]
        assert len(service) == 1
        self.result.update(
            cluster_uid=self.cfg["cluster_uid"],
            dns_config=self.call(
                ["get", "cm", "rke2-coredns-rke2-coredns", "-n", "kube-system", "-o", "json"]
            ),
            dns_pods=[
                {
                    "uid": p["metadata"]["uid"],
                    "ip": p["status"]["podIP"],
                    "node": p["spec"]["nodeName"],
                }
                for p in dns
            ],
        )
        self.create(
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": self.ns,
                    "labels": {
                        "pod-security.kubernetes.io/enforce": "restricted",
                        "pod-security.kubernetes.io/enforce-version": "v1.35",
                    },
                },
            }
        )
        self.create(
            {
                "apiVersion": "v1",
                "kind": "ResourceQuota",
                "metadata": {"name": "probe", "namespace": self.ns},
                "spec": {
                    "hard": {
                        "pods": "3",
                        "count/jobs.batch": "3",
                        "services": "1",
                        "requests.cpu": "750m",
                        "limits.cpu": "750m",
                        "requests.memory": "384Mi",
                        "limits.memory": "384Mi",
                        "requests.nvidia.com/gpu": "0",
                    }
                },
            }
        )
        policy = copy.deepcopy(
            next(
                o
                for o in json.loads((ROOT / "deploy/ddp-smoke-bootstrap.json").read_text())["items"]
                if o["kind"] == "NetworkPolicy"
            )
        )
        policy["metadata"]["namespace"] = self.ns
        self.create(policy)
        self.create(
            {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {"name": "rdzv", "namespace": self.ns},
                "spec": {
                    **(
                        {"clusterIP": "None"}
                        if self.service_mode == "headless"
                        else {"type": "ClusterIP"}
                    ),
                    "publishNotReadyAddresses": True,
                    "selector": {"dns-target": "yes"},
                    "ports": [{"port": 29500, "targetPort": 29500}],
                },
            }
        )
        config = {
            "short": f"rdzv.{self.ns}.svc",
            "fqdn": f"rdzv.{self.ns}.svc.cluster.local",
            "servers": [service[0]["spec"]["clusterIP"]] + [p["status"]["podIP"] for p in dns],
        }
        for rank in range(2):
            self.job(
                f"probe-{rank}",
                rank,
                (ROOT / "scripts/probes/dns_probe.py").read_text(),
                [json.dumps(config)],
            )
        deadline = time.monotonic() + 100
        while True:
            pods = self.observe()
            if len(pods) == 2 and all("DNS_SAMPLE " in self.logs(p) for p in pods):
                break
            assert time.monotonic() < deadline, "probe startup timeout"
            time.sleep(1)
        self.result["target_requested_at"] = now()
        self.job(
            "target",
            0,
            "import socket,time\ns=socket.socket();s.bind(('0.0.0.0',29500));s.listen();s.settimeout(1)\nend=time.monotonic()+75\nwhile time.monotonic()<end:\n try:\n  c,_=s.accept();c.sendall(b'ready');c.close()\n except TimeoutError:pass",
            target=True,
        )
        deadline = time.monotonic() + 135
        while True:
            pods = self.observe()
            probe_pods = [
                p for p in pods if p["metadata"]["labels"].get("job-name", "").startswith("probe-")
            ]
            if len(probe_pods) == 2 and all(
                p["status"]["phase"] in {"Succeeded", "Failed"} for p in probe_pods
            ):
                self.result["logs"] = [
                    {
                        "name": p["metadata"]["name"],
                        "uid": p["metadata"]["uid"],
                        "node": p["spec"]["nodeName"],
                        "text": self.logs(p),
                    }
                    for p in probe_pods
                ]
                assert all(p["status"]["phase"] == "Succeeded" for p in probe_pods)
                break
            assert time.monotonic() < deadline, "sampling timeout"
            time.sleep(1)
        self.result["finished_at"] = now()
        self.save()

    def cleanup(self):
        namespace = next((r for r in self.records if r["kind"] == "Namespace"), None)
        if not namespace:
            return
        obj = self.call(["get", "ns", self.ns, "-o", "json"])
        assert (
            obj["metadata"]["uid"] == namespace["uid"]
            and obj["metadata"]["annotations"]["gpu-platform.dev/test-run"] == self.ns
        )
        self.call(
            ["delete", "--raw", "/api/v1/namespaces/" + self.ns, "-f", "-"],
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": namespace["uid"]},
                "propagationPolicy": "Foreground",
            },
        )
        deadline = time.monotonic() + 90
        while self.call(["get", "ns", self.ns, "--ignore-not-found", "-o", "json"]) is not None:
            assert time.monotonic() < deadline, "cleanup timeout"
            time.sleep(1)
        self.result["cleanup"] = {"namespace_absent": True, "at": now()}
        self.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--service-mode", choices=["headless", "cluster-ip"], default="headless")
    probe = Probe(parser.parse_args())
    try:
        probe.run()
    except Exception as error:
        probe.result["error"] = type(error).__name__ + ": " + str(error)
        probe.save()
        raise
    finally:
        probe.cleanup()
    print("GPU-zero DNS evidence and cleanup:", probe.out)


if __name__ == "__main__":
    main()
