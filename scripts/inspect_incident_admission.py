"""Read-only current admission observation for one original incident target.

Uses explicit previously known guard UIDs, never adopts a creator journal or
creates/deletes a guard. An observation is not a host fence or release grant.
"""

import argparse
import copy
import math
import os
import stat
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.node_journal import write_new
from gpu_platform_contracts.serving_incidents import PROFILE, pending_authority
from gpu_platform_contracts.workload_bindings import NodeBinding, ObjectRef
from gpu_platform_evidence import canonical, digest

from scripts import pilot_maintenance_admission as guard
from scripts.exact_artifact_files import read_private
from scripts.install_release_pilot_bundle import object_key, unique_json

OBSERVATION = "incident-current-admission/v1"


class ReadOnlyRemote(guard.Remote):
    def create(self, body, *, dry_run=False):
        raise ValueError("IncidentAdmissionMutationForbidden")

    def delete(self, key, uid, revision):
        raise ValueError("IncidentAdmissionMutationForbidden")

    def replace_secret(self, value, *, dry_run):
        raise ValueError("IncidentAdmissionMutationForbidden")

    def delete_pod(self, namespace, name, uid):
        raise ValueError("IncidentAdmissionMutationForbidden")


def target(value):
    guard.check(type(value) is dict and type(value.get("target")) is dict)
    t = value["target"]
    guard.check(t["profile"] == PROFILE and value["plan_sha256"] == digest(t))
    guard.check(all(value.get(k) is False for k in pending_authority()))
    ObjectRef.model_validate(t["namespace"])
    namespace_uid = t["namespace"]["uid"]
    guard.check(type(namespace_uid) is str and str(UUID(namespace_uid)) == namespace_uid)
    for field in ("deployment_id", "group_id", "attempt_id", "lws_uid", "cluster_uid"):
        guard.check(type(t[field]) is str and str(UUID(t[field])) == t[field])
    guard.check(type(t["nodes"]) is list and 0 < len(t["nodes"]) <= 16)
    names, uids, ranks = [], [], []
    for node in t["nodes"]:
        NodeBinding.model_validate(node)
        guard.check(type(node["name"]) is str and guard.NAME.fullmatch(node["name"]))
        guard.check(type(node["uid"]) is str and str(UUID(node["uid"])) == node["uid"])
        names.append(node["name"])
        uids.append(node["uid"])
        ranks.append(node["rank"])
    guard.check(len(names) == len(set(names)) and len(uids) == len(set(uids)))
    guard.check(len(ranks) == len(set(ranks)))
    return t


def collect(remote, plan, pins, incident, image, *, clock=time.monotonic):
    """Trusted operator I/O port; caller evidence never becomes authority."""
    guard.validate(plan, plan["plan_sha256"])
    t = target(incident)
    namespace = t["namespace"]["name"]
    guard.check(t["cluster_uid"] == plan["cluster_uid"])
    guard.check(namespace in plan["preserved_namespaces"])
    # The namespace UID comes from the original runtime binding, carried by
    # the incident's immutable target. No current-name-only namespace adoption.
    namespace_uid = t["namespace"]["uid"]
    guard.check(plan["preserved_namespaces"][namespace] == namespace_uid)
    guard.check(type(pins) is list and len(pins) == 2)
    for uid in pins:
        guard.check(type(uid) is str and str(UUID(uid)) == uid)
    guard.check(pins[0] != pins[1])
    guard.check(
        type(image) is str and 0 < len(image) <= 512 and not any(c.isspace() for c in image)
    )
    original = copy.deepcopy((plan, pins, incident))
    observed_start = datetime.now(UTC).isoformat()
    started = clock()
    previous = started

    def window():
        nonlocal previous
        now = clock()
        guard.check(math.isfinite(now) and now >= previous and 0 <= now - started <= 120)
        previous = now
        return now - started

    def current():
        window()
        guard.check((plan, pins, incident) == original)
        remote.guard([])
        objects = []
        for desired, uid in zip(plan["objects"], pins, strict=True):
            live = guard.owned(remote.get(object_key(desired)), desired, uid)
            if desired["kind"] == "ValidatingAdmissionPolicy":
                guard.check(guard.type_checked(live))
            meta = live["metadata"]
            guard.check(type(meta["generation"]) is int and meta["generation"] > 0)
            guard.check(0 < len(meta["resourceVersion"]) <= 128)
            objects.append(
                dict(
                    key=object_key(desired),
                    uid=uid,
                    resource_version=meta["resourceVersion"],
                    spec_sha256=digest(live["spec"]),
                    generation=meta["generation"],
                )
            )
        ns = remote.get("/api/v1/namespaces/" + namespace)
        guard.check(ns.get("apiVersion") == "v1" and ns.get("kind") == "Namespace")
        guard.check(ns["metadata"]["name"] == namespace and ns["metadata"]["uid"] == namespace_uid)
        guard.check(not ns["metadata"].get("deletionTimestamp"))
        nodes = []
        for expected in t["nodes"]:
            live = remote.get("/api/v1/nodes/" + expected["name"])
            guard.check(live.get("apiVersion") == "v1" and live.get("kind") == "Node")
            guard.check(
                live["metadata"]["name"] == expected["name"]
                and live["metadata"]["uid"] == expected["uid"]
            )
            guard.check(not live["metadata"].get("deletionTimestamp"))
            boot = live["status"]["nodeInfo"]["bootID"]
            guard.check(type(boot) is str and str(UUID(boot)) == boot)
            guard.check(live["status"]["nodeInfo"].get("architecture") == expected["architecture"])
            # Node heartbeat RV/cordon/taints are not guard-policy changes.
            # This observation does not schedule a workload or certify driver health.
            nodes.append(
                dict(
                    rank=expected["rank"],
                    name=expected["name"],
                    uid=expected["uid"],
                    boot_id=boot,
                    architecture=expected["architecture"],
                )
            )
        guard.check((plan, pins, incident) == original)
        window()
        return dict(objects=objects, nodes=nodes, namespace_uid=namespace_uid)

    before = current()
    probes = []
    for mode in ("gpu", "scoped"):
        window()
        result = remote.probe(namespace, image, mode)
        guard.check(
            type(result) is dict
            and set(result)
            == {"mode", "dry_run_accepted", "maintenance_denial", "actual_Pod_created"}
        )
        guard.check(result["mode"] == mode and result["dry_run_accepted"] is False)
        guard.check(result["maintenance_denial"] is True and result["actual_Pod_created"] is False)
        probes.append(result)
    after = current()
    guard.check(before == after)
    elapsed = window()
    return dict(
        profile=OBSERVATION,
        incident_plan_sha256=incident["plan_sha256"],
        guard_plan_sha256=plan["plan_sha256"],
        cluster_uid=t["cluster_uid"],
        deployment_id=t["deployment_id"],
        group_id=t["group_id"],
        attempt_id=t["attempt_id"],
        subject_sha256=digest(plan["expected_subject"]),
        namespace=namespace,
        observation=after,
        probes=probes,
        observation_seconds=elapsed,
        observed_start=observed_start,
        observed_end=datetime.now(UTC).isoformat(),
        admission_denial_observed=True,
        central_plan_current_verified=False,
        creation_history_verified=False,
        host_fence_verified=False,
        **pending_authority(),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incident-plan", type=Path, required=True)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--generation", required=True)
    parser.add_argument("--policy-uid", required=True)
    parser.add_argument("--binding-uid", required=True)
    parser.add_argument("--runtime-class", default="gpu-platform-scoped")
    parser.add_argument("--probe-image", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    remote = None
    try:
        guard.check(
            args.output.is_absolute()
            and ".." not in args.output.parts
            and not args.output.exists()
            and not args.output.is_symlink()
        )
        parent = args.output.parent.lstat()
        guard.check(
            stat.S_ISDIR(parent.st_mode)
            and parent.st_uid == os.geteuid()
            and stat.S_IMODE(parent.st_mode) == 0o700
        )
        incident = unique_json(read_private(args.incident_plan, maximum=guard.LIMIT))
        t = target(incident)
        plan = guard.build(
            t["cluster_uid"],
            args.subject,
            {t["namespace"]["name"]: t["namespace"]["uid"]},
            args.generation,
            args.runtime_class,
        )
        remote = ReadOnlyRemote(args.kubeconfig, plan)
        value = collect(
            remote, plan, [args.policy_uid, args.binding_uid], incident, args.probe_image
        )
        write_new(args.output, canonical(value))
        print(
            canonical(
                dict(profile=OBSERVATION, output_sha256=digest(value), **pending_authority())
            ).decode()
        )
        return 0
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, subprocess.SubprocessError):
        print("IncidentAdmissionObservationRejected", file=__import__("sys").stderr)
        return 1
    finally:
        if remote is not None:
            remote.close()


if __name__ == "__main__":
    raise SystemExit(main())
