"""Render a reviewable test stack from SHA-pinned upstream manifests; never contacts Kubernetes.

YAML decoding uses an explicit Python interpreter with PyYAML (Ubuntu /usr/bin/python3).
The product runtime has no new YAML dependency. Download manifests separately, then verify here.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPE_LABEL = {"gpu-platform.dev/serving-test": "true"}


def customize(rows, node):
    rows = json.loads(json.dumps(rows))
    for obj in rows:
        meta = obj["metadata"]
        meta.setdefault("labels", {})["gpu-platform.dev/stack"] = "serving-v037"
        if obj["kind"] in {"Deployment", "Job"}:
            if obj["kind"] == "Deployment":
                obj["spec"]["replicas"] = 1
            spec = obj["spec"]["template"]["spec"]
            spec.pop("priorityClassName", None)
            spec["nodeSelector"] = {"kubernetes.io/hostname": node, "kubernetes.io/arch": "amd64"}
            for c in spec["containers"]:
                c["resources"] = {
                    "requests": {"cpu": "100m", "memory": "256Mi"},
                    "limits": {"cpu": "1", "memory": "1Gi"},
                }
                if meta["name"] == "lws-controller-manager":
                    c["resources"]["requests"] = {"cpu": "1", "memory": "1Gi"}
                c["imagePullPolicy"] = "IfNotPresent"
                c["args"] = [
                    "--kube-api-qps=50"
                    if x.startswith("--kube-api-qps=")
                    else "--kube-api-burst=100"
                    if x.startswith("--kube-api-burst=")
                    else x
                    for x in c.get("args", [])
                ]
            if obj["kind"] == "Job":
                obj["spec"]["activeDeadlineSeconds"] = 300
        if "webhooks" in obj:
            for webhook in obj["webhooks"]:
                webhook["namespaceSelector"] = {"matchLabels": SCOPE_LABEL.copy()}
        if meta["name"] == "lws-manager-config":
            obj["data"]["controller_manager_config.yaml"] += (
                "\ngangSchedulingManagement:\n  schedulerProvider: volcano\n"
            )
        if obj["kind"] == "ClusterRole" and meta["name"] == "lws-manager-role":
            obj["rules"].append(
                {
                    "apiGroups": ["scheduling.volcano.sh"],
                    "resources": ["podgroups"],
                    "verbs": ["create", "get", "list", "watch"],
                }
            )
        if meta["name"] == "volcano-scheduler-configmap":
            conf = obj["data"]["volcano-scheduler.conf"]
            obj["data"]["volcano-scheduler.conf"] = conf.replace("  - name: overcommit\n", "")
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--controller-node", default="workstation1")
    p.add_argument("--yaml-python", default="/usr/bin/python3")
    args = p.parse_args()
    lock = json.loads((ROOT / "deploy/serving-stack-lock.json").read_text())
    rows = []
    for key in ["volcano", "lws"]:
        raw = (args.upstream / (key + ".yaml")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != lock[key]["sha256"]:
            raise ValueError("upstream manifest hash mismatch")
        result = subprocess.run(
            [
                args.yaml_python,
                "-c",
                "import yaml,json,sys;print(json.dumps([x for x in yaml.safe_load_all(sys.stdin) if x]))",
            ],
            input=raw,
            capture_output=True,
            check=True,
            timeout=30,
        )
        rows.extend(json.loads(result.stdout))
    rows = customize(rows, args.controller_node)
    args.output.write_text(
        json.dumps({"apiVersion": "v1", "kind": "List", "items": rows}, indent=2) + "\n"
    )
    print(json.dumps({"objects": len(rows), "output": str(args.output), "applied": False}))


if __name__ == "__main__":
    main()
