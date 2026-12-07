"""Safely reclaim retired serving node-archive/prep cache PVCs via Kubernetes API only.

Only PVCs matching ``gp-node-(archives|prep)-<deployment_uuid>-<hash>`` whose
deployment is confirmed terminal (``Settled`` / ``Stopped`` / ``Retired``) and
that are not referenced by any existing Pod or active LeaderWorkerSet are
eligible for deletion. Default mode is dry-run; pass ``--apply`` to delete.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any
from uuid import UUID

CACHE_PVC_RE = re.compile(
    r"^gp-node-(archives|prep)-"
    r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})-"
    r"([0-9a-f]{8})$"
)
TERMINAL_DEPLOYMENT_STATES = frozenset({"Settled", "Stopped", "Retired"})


def parse_cache_pvc(name: str) -> tuple[str, str, str] | None:
    """Return ``(kind, deployment_id, node_hash)`` for a serving cache PVC name."""
    match = CACHE_PVC_RE.fullmatch(name)
    if match is None:
        return None
    kind, deployment_id, node_hash = match.groups()
    if str(UUID(deployment_id)) != deployment_id:
        return None
    return kind, deployment_id, node_hash


def mounted_pvcs(pods: list[dict[str, Any]]) -> set[str]:
    """Return all PVC names referenced by any Pod in the namespace."""
    used: set[str] = set()
    for pod in pods:
        for volume in pod.get("spec", {}).get("volumes") or []:
            claim = (volume.get("persistentVolumeClaim") or {}).get("claimName")
            if isinstance(claim, str) and claim:
                used.add(claim)
    return used


def active_lws_deployments(lws_items: list[dict[str, Any]]) -> set[str]:
    """Return deployment UUIDs that still own any live LeaderWorkerSet."""
    active: set[str] = set()
    for item in lws_items:
        meta = item.get("metadata") or {}
        for bag in (meta.get("labels") or {}, meta.get("annotations") or {}):
            for key in ("gpu-platform.dev/deployment-id", "gpu-platform.io/deployment-id"):
                val = bag.get(key)
                if isinstance(val, str) and val:
                    active.add(val)
    return active


def select_reclaimable_pvcs(
    pvcs: list[dict[str, Any]],
    pods: list[dict[str, Any]],
    lws_items: list[dict[str, Any]],
    deployment_states: dict[str, str],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Partition cache PVCs into ``(reclaimable, skipped)`` with explicit reasons."""
    in_use = mounted_pvcs(pods)
    live_lws = active_lws_deployments(lws_items)
    reclaimable: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    for pvc in pvcs:
        meta = pvc.get("metadata") or {}
        name = str(meta.get("name") or "")
        uid = str(meta.get("uid") or "")
        parsed = parse_cache_pvc(name)
        if parsed is None:
            continue
        kind, dep_id, node_hash = parsed
        entry = {
            "pvc": name,
            "uid": uid,
            "kind": kind,
            "deployment_id": dep_id,
            "node_hash": node_hash,
        }
        if meta.get("deletionTimestamp"):
            skipped.append({**entry, "reason": "AlreadyDeleting"})
        elif name in in_use:
            skipped.append({**entry, "reason": "MountedByPod"})
        elif dep_id in live_lws:
            skipped.append({**entry, "reason": "ActiveLeaderWorkerSet"})
        elif deployment_states.get(dep_id) not in TERMINAL_DEPLOYMENT_STATES:
            state = deployment_states.get(dep_id, "UnknownOrUnverified")
            skipped.append({**entry, "reason": f"DeploymentNotTerminal:{state}"})
        else:
            reclaimable.append(entry)
    return reclaimable, skipped


def _kubectl_json(kubeconfig: Path, args: list[str]) -> dict[str, Any]:
    raw = subprocess.check_output(
        ["kubectl", "--kubeconfig", str(kubeconfig), *args, "-o", "json"],
        text=True,
    )
    return json.loads(raw)


def run(
    kubeconfig: Path,
    namespace: str,
    deployment_states: dict[str, str],
    *,
    apply: bool = False,
) -> dict[str, Any]:
    """Inspect live PVCs/Pods/LWS in ``namespace`` and optionally delete safe retired PVCs."""
    pvcs = _kubectl_json(kubeconfig, ["-n", namespace, "get", "pvc"]).get("items", [])
    pods = _kubectl_json(kubeconfig, ["-n", namespace, "get", "pods"]).get("items", [])
    lws_items = _kubectl_json(kubeconfig, ["get", "leaderworkersets", "-A"]).get("items", [])
    reclaimable, skipped = select_reclaimable_pvcs(pvcs, pods, lws_items, deployment_states)
    deleted: list[dict[str, str]] = []
    if apply:
        for item in reclaimable:
            subprocess.run(
                [
                    "kubectl",
                    "--kubeconfig",
                    str(kubeconfig),
                    "-n",
                    namespace,
                    "delete",
                    "pvc",
                    item["pvc"],
                    "--ignore-not-found",
                    "--wait=false",
                ],
                check=True,
            )
            deleted.append(item)
    return {
        "contract": "gpu-platform-retired-cache-pvc-cleanup/v1",
        "namespace": namespace,
        "apply": apply,
        "reclaimable": reclaimable,
        "deleted": deleted,
        "skipped": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--namespace", default="gpu-platform-pilot-system-v0201")
    parser.add_argument(
        "--settled-deployment",
        action="append",
        default=[],
        help="Deployment UUID verified as Settled/Retired (repeatable)",
    )
    parser.add_argument(
        "--states-file",
        type=Path,
        default=None,
        help="Optional JSON mapping of {deployment_id: state}",
    )
    parser.add_argument(
        "--apply", action="store_true", help="Delete eligible PVCs (default dry-run)"
    )
    args = parser.parse_args(argv)
    states: dict[str, str] = {}
    if args.states_file is not None:
        states.update(json.loads(args.states_file.read_text()))
    for dep_id in args.settled_deployment:
        states[str(UUID(dep_id))] = "Settled"
    result = run(args.kubeconfig, args.namespace, states, apply=args.apply)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
