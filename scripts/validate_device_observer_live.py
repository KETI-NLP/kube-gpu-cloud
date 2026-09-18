"""Read PodResources/CRI/NVIDIA on both existing nodes. No install, GPU job or settlement."""

import argparse
import json
import shutil
from pathlib import Path
from uuid import uuid4

from gateway_live_scope import CLUSTER_UID, Scope
from gpu_platform_agent.device_collector import collect
from gpu_platform_agent.gpu_inventory import NvidiaInventory
from gpu_platform_agent.node_journal import NodeJournal, write_new
from gpu_platform_agent.node_runtime import CrictlReader, NodeIdentity, bounded_command
from gpu_platform_agent.podresources import PodResources
from gpu_platform_evidence import canonical, device_observation, digest, generate
from gpu_platform_evidence.podresources import assignments, inventory
from podresources_bridge import Bridge
from validate_lws_live import RANKS
from validate_node_observer_live import CRICTL, ENDPOINT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--profile", choices=["device", "checkpoint"], default="device")
    args = parser.parse_args()
    contract = device_observation
    collector = collect
    if args.profile == "checkpoint":
        from gpu_platform_agent.device_checkpoint_collector import collect as collect_checkpoint
        from gpu_platform_evidence import checkpoint_observation
        from gpu_platform_evidence.device_checkpoint import FORMAT, encode, project

        contract, collector = checkpoint_observation, collect_checkpoint
    args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    api = Scope(args.kubeconfig, args.directory)

    class ReadAPI:
        def request(self, method, path, body=None):
            if method != "GET" and not (
                method == "POST" and path == "/apis/authentication.k8s.io/v1/selfsubjectreviews"
            ):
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
        pods = api.call(
            "GET",
            "/api/v1/namespaces/gpu-operator/pods?labelSelector=app%3Dnvidia-device-plugin-daemonset",
        )["items"]
        results = []
        for rank in RANKS:
            node = api.call("GET", "/api/v1/nodes/" + rank["node_name"])
            assert node["metadata"]["uid"] == rank["node_uid"]
            selected = [p for p in pods if p["spec"].get("nodeName") == rank["node_name"]]
            assert len(selected) == 1
            pod = selected[0]
            container = next(
                c for c in pod["status"]["containerStatuses"] if c["name"] == "nvidia-device-plugin"
            )
            target = {
                "source_id": str(uuid4()),
                "group_id": str(uuid4()),
                "context_hash": digest(
                    {"purpose": "device-observation-diagnostic", "pod_uid": pod["metadata"]["uid"]}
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
                "-i",
                target["pod_name"],
                "-c",
                "nvidia-device-plugin",
                "--",
            ]

            def check(target=target):
                current = api.call(
                    "GET", "/api/v1/namespaces/gpu-operator/pods/" + target["pod_name"]
                )
                assert current["metadata"]["uid"] == target["pod_uid"]

            def execute(command, prefix=prefix, check=check):
                check()
                return bounded_command([*prefix, *command], timeout=12)

            def read_proc(path, execute=execute):
                return execute(["cat", "/host/proc/" + path]).decode()

            def boot(execute=execute):
                return execute(["cat", "/host/proc/sys/kernel/random/boot_id"]).decode().strip()

            gpu = NvidiaInventory("/usr/bin/nvidia-smi", run=execute, read=read_proc)
            physical = gpu.snapshot()
            assert len(physical["gpu_uuids"]) == 1
            binding = {
                "runtime": target,
                "resource_name": "nvidia.com/gpu",
                "device_ids": physical["gpu_uuids"],
            }
            if args.profile == "checkpoint":
                binding = {
                    "device": binding,
                    "checkpoint_format": FORMAT,
                    "kubelet_version": node["status"]["nodeInfo"]["kubeletVersion"],
                }

            class RemoteCheckpoint:
                def snapshot(self):
                    return encode(
                        execute(
                            [
                                "cat",
                                "/host/var/lib/kubelet/device-plugins/kubelet_internal_checkpoint",
                            ]
                        )
                    )

            key, public = generate()
            directory = args.directory / rank["node_name"]
            with NodeJournal(directory, binding, key, create=True, contract=contract) as journal:
                for _ in range(2):
                    # A pre-existing nc executable connects only to kubelet's read-only service.
                    command = [
                        *prefix,
                        "/busybox/busybox",
                        "timeout",
                        "20",
                        "/busybox/chroot",
                        "/host",
                        "/usr/bin/nc.openbsd",
                        "-N",
                        "-w",
                        "5",
                        "-U",
                        "/var/lib/kubelet/pod-resources/kubelet.sock",
                    ]
                    with (
                        Bridge(command, check) as bridge,
                        PodResources(bridge.path, timeout=5) as resources,
                    ):
                        result = journal.append(
                            collector(
                                binding,
                                NodeIdentity(ReadAPI(), username),
                                CrictlReader(CRICTL, ENDPOINT, run=execute),
                                resources,
                                gpu,
                                **(
                                    {"checkpoint": RemoteCheckpoint()}
                                    if args.profile == "checkpoint"
                                    else {}
                                ),
                                boot=boot,
                            )
                        )
                journal.export(directory / "observations.json")
                bundle = journal.bundle()
                verified = contract.verify_bundle(
                    bundle, binding, public, expected_head=result["head"]
                )
            last = bundle["records"][-1]["raw"]
            device_raw = last["device"] if args.profile == "checkpoint" else last
            success = all(r["raw"]["error"] is None for r in bundle["records"])
            results.append(
                {
                    "node": rank["node_name"],
                    "binding": binding,
                    "public_key": public,
                    "verification": verified,
                    "source_reads_succeeded": success,
                    "issues": result["issues"],
                    "advertised": inventory(device_raw["podresources_after"]["allocatable"])
                    if success
                    else None,
                    "checkpoint": {
                        "checksum_verified": True,
                        "entries": len(project(last["checkpoint_after"])["entries"]),
                        "recorded_pods_present_on_node": sum(
                            entry["pod_uid"]
                            in {
                                p["metadata"]["uid"]
                                for p in api.call(
                                    "GET",
                                    "/api/v1/pods?fieldSelector=spec.nodeName%3D"
                                    + rank["node_name"],
                                )["items"]
                            }
                            for entry in project(last["checkpoint_after"])["entries"]
                        ),
                    }
                    if success and args.profile == "checkpoint"
                    else None,
                    "listed_containers": len(assignments(device_raw["podresources_after"]["list"]))
                    if success
                    else None,
                }
            )
        evidence = {
            "purpose": "read-only-device-diagnostic",
            "profile": args.profile,
            "production_observer_identity": False,
            "synthetic_group_scope": True,
            "cluster_resource_mutations": 0,
            "gpu_jobs_started": 0,
            "accounting_eligible": False,
            "release_verified": False,
            "results": results,
        }
        write_new(args.directory / "result.json", canonical(evidence) + b"\n")
        print(json.dumps(evidence, indent=2))
        if not all(r["source_reads_succeeded"] for r in results):
            parser.exit(2, "One or more sources could not be read; Unknown retained.\n")
    finally:
        api.admin.close()


if __name__ == "__main__":
    main()
