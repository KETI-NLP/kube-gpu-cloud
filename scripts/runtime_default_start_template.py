"""Prepare the exact default-runtime Pod spec for a reviewed node start."""

import hashlib
import json
import re
from copy import deepcopy
from uuid import UUID


def build(
    reporter,
    deployment,
    *,
    image_preparation=None,
    preparation_budget=None,
    attempt=None,
    retain_preparation=False,
):
    if str(UUID(deployment)) != deployment:
        raise ValueError("invalid deployment ID")
    spec = deepcopy(reporter)
    (container,) = spec["containers"]
    if (
        "runtimeClassName" in spec
        or spec["restartPolicy"] != "Never"
        or spec["automountServiceAccountToken"]
        or container["command"] != ["python3", "-I", "-B", "/app/report.py"]
        or any(
            v["name"] in {"approved-start", "node-preparation", "node-archives", "node-receipt"}
            for v in spec["volumes"]
        )
        or any(
            v["name"]
            in {
                "GP_NODE_ORIGINAL_START",
                "GP_PREPARATION_IMAGES",
                "GP_START_ATTEMPT",
                "GP_RETAIN_PREPARATION",
                "GP_READ_NODE_RECEIPT",
            }
            for v in container["env"]
        )
    ):
        raise ValueError("expected the original default-runtime reporter")
    spec["activeDeadlineSeconds"] = 90
    if preparation_budget is not None:
        if image_preparation is None or set(preparation_budget) != {
            "seconds",
            "millicpu",
            "memoryMi",
        }:
            raise ValueError("expected a CPU image preparation budget")
        seconds, cpu, memory = (preparation_budget[k] for k in ("seconds", "millicpu", "memoryMi"))
        if any(type(value) is not int or value <= 0 for value in (seconds, cpu, memory)):
            raise ValueError("invalid preparation resource quantity")
        spec["activeDeadlineSeconds"] = seconds
        limits = container.setdefault("resources", {}).setdefault("limits", {})
        limits["cpu"] = f"{cpu}m" if cpu % 1000 else str(cpu // 1000)
        limits["memory"] = f"{memory}Mi"
    spec["volumes"].append(
        {
            "name": "approved-start",
            "configMap": {
                "name": "gp-start-input-" + deployment,
                "defaultMode": 420,
                "items": [{"key": "approval.json", "path": "approval.json"}],
            },
        }
    )
    container["volumeMounts"].append(
        {
            "name": "approved-start",
            "mountPath": "/var/run/original-start",
            "readOnly": True,
        }
    )
    container["env"].append({"name": "GP_NODE_ORIGINAL_START", "value": "1"})
    if attempt is not None:
        if str(UUID(attempt)) != attempt:
            raise ValueError("invalid attempt ID")
        container["env"].append({"name": "GP_START_ATTEMPT", "value": attempt})
    if image_preparation is not None:
        if set(image_preparation) not in (
            {"stateClaim", "application", "sandbox"},
            {"image", "stateClaim", "application", "sandbox"},
            {"image", "archiveClaim", "stateClaim", "application", "sandbox"},
            {"image", "archiveClaim", "archiveSubPath", "stateClaim", "application", "sandbox"},
        ):
            raise ValueError("expected a private claim and two installed images")
        if "image" in image_preparation:
            image = image_preparation["image"]
            if not isinstance(image, str) or not re.fullmatch(
                r"[^\s@]+@sha256:[0-9a-f]{64}", image
            ):
                raise ValueError("expected a digest-pinned node preparation image")
            container["image"] = image
        claim = image_preparation["stateClaim"]
        suffix = hashlib.sha256(spec["nodeName"].encode()).hexdigest()[:8]
        if claim != f"gp-node-prep-{deployment}-{suffix}":
            raise ValueError("invalid node preparation claim")
        if "archiveClaim" in image_preparation:
            archive_claim = image_preparation["archiveClaim"]
            if archive_claim != f"gp-node-archives-{deployment}-{suffix}":
                raise ValueError("invalid node archive claim")
            if (
                "archiveSubPath" in image_preparation
                and image_preparation["archiveSubPath"] != "verified"
            ):
                raise ValueError("invalid node archive subdirectory")
            spec["volumes"].append(
                {
                    "name": "node-archives",
                    "persistentVolumeClaim": {"claimName": archive_claim, "readOnly": True},
                }
            )
            container["volumeMounts"].append(
                {
                    "name": "node-archives",
                    "mountPath": "/opt/gpu-platform/images",
                    "readOnly": True,
                    **({"subPath": "verified"} if "archiveSubPath" in image_preparation else {}),
                }
            )
        images = {r: image_preparation[r] for r in ("sandbox", "application")}
        if not all(re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", v) for v in images.values()):
            raise ValueError("expected digest-pinned OCI references")
        spec["volumes"].append(
            {"name": "node-preparation", "persistentVolumeClaim": {"claimName": claim}}
        )
        container["volumeMounts"].append(
            {"name": "node-preparation", "mountPath": "/var/lib/node-preparation"}
        )
        container["env"].append({"name": "GP_PREPARATION_IMAGES", "value": json.dumps(images)})
    if retain_preparation:
        if image_preparation is None or attempt is None or container["name"] != "report":
            raise ValueError("resident preparation requires an approved image and attempt")
        shared = {"name": "node-receipt", "mountPath": "/var/run/node-receipt"}
        (app,) = [m for m in container["volumeMounts"] if m["name"] == "app" and m.get("readOnly")]
        witness = {
            key: deepcopy(container[key])
            for key in (
                "image",
                "imagePullPolicy",
                "command",
                "securityContext",
                "terminationMessagePath",
                "terminationMessagePolicy",
            )
            if key in container
        }
        witness.update(
            name="receipt",
            env=[{"name": "GP_READ_NODE_RECEIPT", "value": "1"}],
            volumeMounts=[deepcopy(app), {**shared, "readOnly": True}],
            resources={
                "requests": {"cpu": "5m", "memory": "16Mi"},
                "limits": {"cpu": "100m", "memory": "64Mi"},
            },
        )
        container["env"].append({"name": "GP_RETAIN_PREPARATION", "value": "1"})
        container["volumeMounts"].append(shared)
        spec["volumes"].append(
            {"name": "node-receipt", "emptyDir": {"medium": "Memory", "sizeLimit": "1Mi"}}
        )
        spec["containers"].append(witness)
    return spec


def main():
    """Convert verified reporter Pod specs into values for the runtime-start-policy chart."""
    import argparse
    import json
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "reporter_values",
        type=Path,
        help="Helm values containing the two original reporter Pod specs",
    )
    args = parser.parse_args()
    values = json.loads(args.reporter_values.read_bytes())
    templates = values["templates"]
    if len(templates) != 2 or any(spec["nodeName"] != node for node, spec in templates.items()):
        parser.error("expected a separate reporter Pod for each node")
    images = values.pop("nodeImagePreparation", None)
    budgets = values.pop("nodePreparationBudgets", None)
    retain = values.pop("retainNodePreparation", False)
    if type(retain) is not bool:
        parser.error("retainNodePreparation must be boolean")
    attempts = values.pop("nodeStartAttempts", None)
    if attempts is not None and (
        attempts.keys() != templates.keys() or len(set(attempts.values())) != 2
    ):
        parser.error("expected one distinct approved attempt per node")
    if budgets is not None and (images is None or budgets.keys() != templates.keys()):
        parser.error("expected an image preparation budget for each selected node")
    if images is not None and (
        images.keys() != templates.keys() or len({p["stateClaim"] for p in images.values()}) != 2
    ):
        parser.error("expected a separate preparation claim for each selected node")
    values["templates"] = {
        node: build(
            spec,
            values["deploymentID"],
            image_preparation=images[node] if images else None,
            preparation_budget=budgets[node] if budgets else None,
            attempt=attempts[node] if attempts else None,
            retain_preparation=retain,
        )
        for node, spec in templates.items()
    }
    # New Pod specs need their own server-side dry runs and resource-version pins.
    values.pop("verifiedResources", None)
    json.dump(values, sys.stdout)
    print()


if __name__ == "__main__":
    main()
