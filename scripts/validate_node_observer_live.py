"""Read existing device-plugin runtime through its existing read-only host mount.

Diagnostic transport only, not production node observer deployment or serving admission.
No install, GPU request, runtime mutation, image pull, or original workload settlement.
"""

import argparse
import json
import shutil
from pathlib import Path
from uuid import uuid4

from gateway_live_scope import CLUSTER_UID, Scope
from gpu_platform_agent.node_journal import NodeJournal, write_new
from gpu_platform_agent.node_runtime import CrictlReader, NodeIdentity, bounded_command, collect
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence.node_observation import verify_bundle
from validate_lws_live import RANKS

CRICTL = "/host/var/lib/rancher/rke2/data/v1.35.5-rke2r2-6aa6f8678626/bin/crictl"
ENDPOINT = "unix:///host/run/k3s/containerd/containerd.sock"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    api = Scope(args.kubeconfig, args.directory)

    class ReadAPI:
        def request(self, method, path, body=None):
            if method != "GET" and path != "/apis/authentication.k8s.io/v1/selfsubjectreviews":
                raise ValueError("Diagnostic API is read only")
            return api.call(method, path, body)

    try:
        assert api.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"] == CLUSTER_UID
        username = api.call(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )["status"]["userInfo"]["username"]
        namespace = api.call("GET", "/api/v1/namespaces/gpu-operator")
        items = api.call(
            "GET",
            "/api/v1/namespaces/gpu-operator/pods?labelSelector=app%3Dnvidia-device-plugin-daemonset",
        )["items"]
        results = []
        for rank in RANKS:
            node = api.call("GET", "/api/v1/nodes/" + rank["node_name"])
            assert node["metadata"]["uid"] == rank["node_uid"]
            pods = [p for p in items if p["spec"].get("nodeName") == rank["node_name"]]
            assert len(pods) == 1
            pod = pods[0]
            assert pod["status"]["phase"] == "Running"
            container = next(
                c for c in pod["status"]["containerStatuses"] if c["name"] == "nvidia-device-plugin"
            )
            binding = {
                "source_id": str(uuid4()),
                "group_id": str(uuid4()),
                "context_hash": digest(
                    {
                        "purpose": "existing-device-plugin-read-only-diagnostic",
                        "pod_uid": pod["metadata"]["uid"],
                    }
                ),
                "cluster_uid": CLUSTER_UID,
                "namespace": "gpu-operator",
                "namespace_uid": namespace["metadata"]["uid"],
                "node_name": rank["node_name"],
                "node_uid": rank["node_uid"],
                "boot_id": node["status"]["nodeInfo"]["bootID"],
                "pod_name": pod["metadata"]["name"],
                "pod_uid": pod["metadata"]["uid"],
                "container_name": container["name"],
                "container_id": container["containerID"],
            }
            private, public = generate()
            prefix = [
                shutil.which("kubectl") or "/usr/local/bin/kubectl",
                "--cache-dir",
                str((args.directory / "kubectl-cache").resolve()),
                "--kubeconfig",
                str(args.kubeconfig),
                "--context",
                "local",
                "--request-timeout=10s",
                "-n",
                "gpu-operator",
                "exec",
                binding["pod_name"],
                "-c",
                "nvidia-device-plugin",
                "--",
            ]

            def execute(command, binding=binding, prefix=prefix):
                current = api.call(
                    "GET", "/api/v1/namespaces/gpu-operator/pods/" + binding["pod_name"]
                )
                assert current["metadata"]["uid"] == binding["pod_uid"]
                return bounded_command([*prefix, *command], timeout=12)

            def boot(execute=execute):
                return execute(["cat", "/host/proc/sys/kernel/random/boot_id"]).decode().strip()

            directory = args.directory / rank["node_name"]
            with NodeJournal(directory, binding, private, create=True) as journal:
                for _ in range(2):
                    result = journal.append(
                        collect(
                            binding,
                            NodeIdentity(ReadAPI(), username),
                            CrictlReader(CRICTL, ENDPOINT, run=execute),
                            boot=boot,
                        )
                    )
                journal.export(directory / "observations.json")
                verified = verify_bundle(
                    journal.bundle(), binding, public, expected_head=result["head"]
                )
            # The diagnostic key is ephemeral and is never installed on either node.
            with NodeJournal(directory, binding, private) as reopened:
                assert (
                    verify_bundle(reopened.bundle(), binding, public, expected_head=result["head"])
                    == verified
                )
            results.append(
                {
                    "node": rank["node_name"],
                    "binding": binding,
                    "public_key": public,
                    "verification": verified,
                    "issues": result["issues"],
                }
            )
        evidence = {
            "purpose": "existing-device-plugin-read-only-diagnostic",
            "synthetic_group_scope": True,
            "production_observer_identity": False,
            "cluster_mutations": 0,
            "gpu_jobs": 0,
            "accounting_eligible": False,
            "release_verified": False,
            "results": results,
        }
        write_new(args.directory / "result.json", canonical(evidence) + b"\n")
        print(json.dumps(evidence, indent=2))
        if any(r["verification"]["last_state"] != "Observed" for r in results):
            parser.exit(2, "Node observations remain Unknown; inspect retained evidence.\n")
    finally:
        api.admin.close()


if __name__ == "__main__":
    main()
