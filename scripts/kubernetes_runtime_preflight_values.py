"""Read GPU pool inventory with kubeconfig and emit Helm preflight values."""

import argparse
import json
import re
import subprocess
from pathlib import Path
from uuid import UUID

NVIDIA_GPU = "nvidia.com/gpu"
ARCHITECTURES = {"amd64", "arm64"}


def build_values(nodes, runtime_class, image, selected):
    if runtime_class.get("kind") != "RuntimeClass" or not runtime_class.get("handler"):
        raise ValueError("Unexpected RuntimeClass response")
    if nodes.get("kind") != "NodeList" or nodes.get("metadata", {}).get("continue"):
        raise ValueError("Expected a complete Kubernetes NodeList")

    pool = {}
    for node in nodes["items"]:
        name = node["metadata"]["name"]
        if selected and name not in selected:
            continue
        status = node.get("status", {})
        arch = status.get("nodeInfo", {}).get("architecture")
        gpu = status.get("allocatable", {}).get(NVIDIA_GPU, "0")
        if arch not in ARCHITECTURES or not re.fullmatch(r"[0-9]+", gpu) or int(gpu) == 0:
            continue
        handlers = status.get("runtimeHandlers")
        if runtime_class["handler"] == "nvidia" and handlers is not None:
            if not any(entry.get("name") == "nvidia" for entry in handlers):
                continue
        if name in pool:
            raise ValueError("Duplicate Kubernetes node name")
        pool[name] = {"uid": str(UUID(node["metadata"]["uid"])), "architecture": arch}

    if not pool or selected - pool.keys():
        raise ValueError("No supported NVIDIA GPU inventory for the requested node selection")
    return {
        "image": image,
        "runtimeClass": {
            "name": runtime_class["metadata"]["name"],
            "handler": runtime_class["handler"],
        },
        "nodes": pool,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True, type=Path)
    parser.add_argument("--context")
    parser.add_argument("--runtime-class", default="gpu-platform-scoped")
    parser.add_argument("--handler", default="gpu-platform-scoped")
    parser.add_argument("--image", required=True, help="Immutable preflight tools image")
    parser.add_argument("--node", action="append", default=[], help="Select a node by exact name")
    args = parser.parse_args()
    if not re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", args.image):
        parser.error("--image must use a SHA-256 manifest digest")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", args.runtime_class):
        parser.error("Invalid RuntimeClass name")
    base = ["kubectl", "--kubeconfig", str(args.kubeconfig), "--request-timeout=10s"]
    if args.context:
        base.extend(("--context", args.context))

    def get(*resource):
        result = subprocess.run(
            [*base, "get", *resource],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=15,
        )
        return json.loads(result.stdout)

    try:
        runtime_class = get("runtimeclass", args.runtime_class, "-o", "json")
        if (
            runtime_class.get("metadata", {}).get("name") != args.runtime_class
            or runtime_class.get("handler") != args.handler
        ):
            raise ValueError("RuntimeClass name or handler differs from the expected value")
        nodes = get("--raw", "/api/v1/nodes")
        values = build_values(nodes, runtime_class, args.image, set(args.node))
    except (subprocess.SubprocessError, OSError, ValueError, TypeError, KeyError) as error:
        # Do not expose kubeconfig paths, kubectl credentials, or response bodies.
        raise SystemExit(f"Runtime preflight inventory failed ({type(error).__name__})") from None
    print(json.dumps(values, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
