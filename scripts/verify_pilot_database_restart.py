"""Single pilot PostgreSQL Pod restart after independently verified backup/restore.

Keep the same StatefulSet/spec/PVC and supply guard. This does not restore the
operating DB, force delete, grant authority or release any Unknown accounting.
"""

from __future__ import annotations

import copy
import os
import re
import time
from datetime import UTC, datetime

from gpu_platform_evidence import canonical, digest

from scripts import run_pilot_access_supply as supply
from scripts.exact_artifact_files import read_private
from scripts.run_release_pilot_credential_operator import _directory, _intent, _lock
from scripts.run_release_pilot_scope_operator import _unique_json
from scripts.update_release_pilot_secret import check, command, object_get

CONTRACT = "gpu-platform-pilot-database-restart/v1"


def recovery_sample(api, value, original_pods):
    """Current application sample, not clean first startup or stable-window proof."""
    namespace = value["target"]["namespace"]
    pods = object_get(api.base, f"/api/v1/namespaces/{namespace}/pods", runner=api._run)["items"]
    check(set(original_pods) == set(supply.runtime.DEPLOYMENTS), "DatabaseRecoveryRolesInvalid")
    result = {}
    for name, row in value["deployments"].items():
        found = [p for p in pods if p["metadata"]["uid"] == original_pods[name]]
        check(len(found) == 1, "DatabaseRecoveryPodChanged")
        pod = found[0]
        counts = {
            field: {
                c["name"]: c["restartCount"] for c in pod.get("status", {}).get(status_field, [])
            }
            for field, status_field in (
                ("containers", "containerStatuses"),
                ("initContainers", "initContainerStatuses"),
            )
        }
        spec = row["desired" if name == supply.API else "original"]
        meta = spec["template"]["metadata"]
        checked = supply.runtime._ready_evidence(
            api.base,
            namespace,
            name,
            row["uid"],
            supply.runtime._image_rows(spec)[0][2],
            value["target"]["runtime_image_id"],
            meta["labels"]["gpu-platform.example/release"],
            meta["annotations"]["gpu-platform.dev/release-manifest-sha256"],
            value["target"]["node"],
            runner=api._run,
            expected_spec_sha256=digest(spec),
            restart_counts=counts,
        )
        check(
            checked is not None and checked["pod_uid"] == original_pods[name],
            "DatabaseRecoveryNotReady",
        )
        result[name] = checked
    return result


def stable_recovery(read, record, *, seconds=870, clock=time.monotonic, pause=time.sleep):
    """New process means a new full observation, never reuse an interrupted clock.

    870 seconds covers the existing first-release serving runtime upper bound;
    samples at most 30s apart span a command lease. Idle stability is not actual
    in-flight/GPU acceptance, RPO/RTO, continuous telemetry or physical fencing.
    """
    check(type(seconds) is int and 870 <= seconds <= 3600, "DatabaseRecoveryWindowInvalid")
    pid = os.getpid()
    baseline = copy.deepcopy(read())
    started = previous = clock()
    samples = 1
    record(dict(sample=samples, elapsed=0, products=baseline))
    while previous - started < seconds:
        pause(10)
        check(os.getpid() == pid, "DatabaseRecoveryProcessChanged")
        current_time = clock()
        check(0 <= current_time - previous <= 30, "DatabaseRecoveryObservationGap")
        current = read()
        after = clock()
        check(
            current_time <= after and after - previous <= 30 and current == baseline,
            "DatabaseRecoveryChanged",
        )
        samples += 1
        record(dict(sample=samples, elapsed=after - started, products=current))
        previous = after
    return dict(
        observed_seconds=previous - started,
        samples=samples,
        unchanged_products=baseline,
        continuous_telemetry=False,
        in_flight_or_GPU_acceptance=False,
        actual_RPO_RTO=False,
    )


def matches_template(spec, template):
    """Exact template plus explicitly checked built-in default-SA admission.

    A generated projected-volume name is not a stable cross-Pod identity. Never
    ignore arbitrary volumes, mounts, token audiences, defaults or image drift.
    The caller must first verify the original StatefulSet UID and whole spec.
    """
    actual = copy.deepcopy(spec)
    defaults = dict(
        enableServiceLinks=True,
        hostname="postgres-0",
        subdomain="postgres",
        preemptionPolicy="PreemptLowerPriority",
        priority=0,
        serviceAccount="default",
        serviceAccountName="default",
        tolerations=[
            dict(
                effect="NoExecute",
                key="node.kubernetes.io/not-ready",
                operator="Exists",
                tolerationSeconds=300,
            ),
            dict(
                effect="NoExecute",
                key="node.kubernetes.io/unreachable",
                operator="Exists",
                tolerationSeconds=300,
            ),
        ],
    )
    for key, expected in defaults.items():
        if key not in template:
            if actual.pop(key, None) != expected:
                return False
    injected = [
        v
        for v in actual.get("volumes", [])
        if re.fullmatch(r"kube-api-access-[a-z0-9]{5}", v.get("name", ""))
    ]
    if len(injected) != 1:
        return False
    volume = injected[0]
    if volume != dict(
        name=volume["name"],
        projected=dict(
            defaultMode=420,
            sources=[
                dict(serviceAccountToken=dict(expirationSeconds=3607, path="token")),
                dict(
                    configMap=dict(
                        items=[dict(key="ca.crt", path="ca.crt")], name="kube-root-ca.crt"
                    )
                ),
                dict(
                    downwardAPI=dict(
                        items=[
                            dict(
                                fieldRef=dict(apiVersion="v1", fieldPath="metadata.namespace"),
                                path="namespace",
                            )
                        ]
                    )
                ),
            ],
        ),
    ):
        return False
    actual["volumes"].remove(volume)
    for field in ("containers", "initContainers"):
        for container in actual.get(field, []):
            mount = dict(
                name=volume["name"],
                mountPath="/var/run/secrets/kubernetes.io/serviceaccount",
                readOnly=True,
            )
            if container.get("volumeMounts", []).count(mount) != 1:
                return False
            container["volumeMounts"].remove(mount)
            declared = next(
                (c for c in template.get(field, []) if c["name"] == container["name"]), None
            )
            if declared is None:
                return False
            if not container["volumeMounts"] and "volumeMounts" not in declared:
                del container["volumeMounts"]
    return actual == template


def now():
    return datetime.now(UTC)


def pod(api, namespace):
    raw = command(
        [
            *api.base,
            "get",
            "pod",
            "postgres-0",
            "-n",
            namespace,
            "--ignore-not-found",
            "-o",
            "json",
        ],
        runner=api._run,
    )
    return _unique_json(raw, "DatabaseRestartPodInvalid") if raw.strip() else None


def status(value):
    if value is None or value["metadata"].get("deletionTimestamp"):
        return None
    observed = value.get("status", {}).get("containerStatuses", [])
    expected = value["spec"]["containers"]
    init = value.get("status", {}).get("initContainerStatuses", [])
    init_names = [row["name"] for row in value["spec"].get("initContainers", [])]
    if not (
        value.get("status", {}).get("phase") == "Running"
        and len(expected) == len(observed) == 1
        and expected[0]["name"] == observed[0]["name"] == "postgres"
        and observed[0].get("ready") is True
        and "running" in observed[0].get("state", {})
        and observed[0].get("restartCount") == 0
        and observed[0].get("containerID")
        and observed[0].get("imageID")
        and len(init) == len(init_names)
        and {row["name"] for row in init} == set(init_names)
        and all(
            row.get("restartCount") == 0
            and row.get("imageID")
            and row.get("state", {}).get("terminated", {}).get("exitCode") == 0
            for row in init
        )
    ):
        return None
    return dict(
        pod_uid=value["metadata"]["uid"],
        container_id=observed[0]["containerID"],
        image_id=observed[0]["imageID"],
        init_images={row["name"]: row["imageID"] for row in init},
    )


def pins(api, value):
    """Read exact currently Ready native identity. Never mutate or start a DB."""
    namespace = value["target"]["namespace"]
    sts = object_get(
        api.base, f"/apis/apps/v1/namespaces/{namespace}/statefulsets/postgres", runner=api._run
    )
    check(
        sts["metadata"]["name"] == "postgres"
        and not sts["metadata"].get("deletionTimestamp")
        and sts["spec"].get("replicas") == 1,
        "DatabaseRestartStatefulSetInvalid",
    )
    current = pod(api, namespace)
    before = status(current)
    check(before is not None, "DatabaseRestartNotReady")
    owners = current["metadata"].get("ownerReferences", [])
    check(
        len(owners) == 1
        and owners[0].get("controller") is True
        and owners[0]["kind"] == "StatefulSet"
        and owners[0]["name"] == "postgres"
        and owners[0]["uid"] == sts["metadata"]["uid"],
        "DatabaseRestartOwnerChanged",
    )
    claims = [
        v["persistentVolumeClaim"]["claimName"]
        for v in current["spec"]["volumes"]
        if "persistentVolumeClaim" in v
    ]
    check(len(claims) == 1, "DatabaseRestartPVCRequired")
    pvc = object_get(
        api.base,
        f"/api/v1/namespaces/{namespace}/persistentvolumeclaims/{claims[0]}",
        runner=api._run,
    )
    check(
        pvc["status"]["phase"] == "Bound" and not pvc["metadata"].get("deletionTimestamp"),
        "DatabaseRestartPVCChanged",
    )
    return dict(
        statefulset_uid=sts["metadata"]["uid"],
        statefulset_spec_sha256=digest(sts["spec"]),
        pod_spec_sha256=digest(current["spec"]),
        node=current["spec"]["nodeName"],
        pvc_name=claims[0],
        pvc_uid=pvc["metadata"]["uid"],
        volume=pvc["spec"]["volumeName"],
        before=before,
    )


def current(api, value, expected):
    namespace = value["target"]["namespace"]
    sts = object_get(
        api.base, f"/apis/apps/v1/namespaces/{namespace}/statefulsets/postgres", runner=api._run
    )
    pvc = object_get(
        api.base,
        f"/api/v1/namespaces/{namespace}/persistentvolumeclaims/{expected['pvc_name']}",
        runner=api._run,
    )
    check(
        sts["metadata"]["uid"] == expected["statefulset_uid"]
        and not sts["metadata"].get("deletionTimestamp")
        and digest(sts["spec"]) == expected["statefulset_spec_sha256"]
        and pvc["metadata"]["uid"] == expected["pvc_uid"]
        and not pvc["metadata"].get("deletionTimestamp")
        and pvc["spec"]["volumeName"] == expected["volume"]
        and pvc["status"]["phase"] == "Bound",
        "DatabaseRestartStorageChanged",
    )
    result = pod(api, namespace)
    if result is None:
        return None
    check(
        digest(result["spec"]) == expected["pod_spec_sha256"]
        or matches_template(result["spec"], sts["spec"]["template"]["spec"]),
        "DatabaseRestartPodSpecChanged",
    )
    owner = result["metadata"].get("ownerReferences", [])
    check(
        len(owner) == 1
        and owner[0].get("controller") is True
        and owner[0]["kind"] == "StatefulSet"
        and owner[0]["uid"] == expected["statefulset_uid"],
        "DatabaseRestartOwnerChanged",
    )
    checked = status(result)
    if checked is not None:
        check(
            checked["image_id"] == expected["before"]["image_id"]
            and checked["init_images"] == expected["before"]["init_images"],
            "DatabaseRestartImageChanged",
        )
    return checked


def recover(
    api,
    history,
    value,
    expected,
    directory,
    deadline,
    backup_check,
    *,
    observe=False,
    clock=now,
    pause=time.sleep,
):
    """One exact DELETE only after backup_check; same-intent observe never DELETEs.

    backup_check must verify the current immutable capture and isolated restore.
    Native Ready alone is not DB equality, service recovery, RPO/RTO or a fence.
    """
    check(type(observe) is bool and callable(backup_check), "DatabaseRestartInputInvalid")
    check(0 < (deadline - clock()).total_seconds() <= 180, "DatabaseRestartDeadlineInvalid")
    directory = _directory(directory)
    with _lock(directory):
        api.guard(history.events)
        backup = backup_check()
        check(
            isinstance(backup, str)
            and len(backup) == 64
            and set(backup) <= set("0123456789abcdef"),
            "DatabaseRestartBackupInvalid",
        )
        step = "postgres-pod-restart"
        path = f"/api/v1/namespaces/{value['target']['namespace']}/pods/postgres-0"
        intent_path = directory / ("intent-" + step + ".json")
        if observe:
            intent = _unique_json(
                read_private(intent_path, maximum=65536), "DatabaseRestartIntentInvalid"
            )
            body = intent["body"]
            check(
                set(intent) == {"contract", "operator_plan_sha256", "step", "body"}
                and intent["contract"] == CONTRACT
                and intent["operator_plan_sha256"] == value["plan_sha256"]
                and intent["step"] == step
                and set(body) == {"path", "options", "pins", "backup_sha256"}
                and body["path"] == path
                and body["pins"] == expected
                and body["backup_sha256"] == backup
                and body["options"]
                == dict(
                    apiVersion="v1",
                    kind="DeleteOptions",
                    preconditions=dict(
                        uid=expected["before"]["pod_uid"],
                        resourceVersion=body["options"]
                        .get("preconditions", {})
                        .get("resourceVersion"),
                    ),
                )
                and bool(body["options"]["preconditions"]["resourceVersion"]),
                "DatabaseRestartIntentChanged",
            )
        else:
            check(
                not intent_path.exists() and not intent_path.is_symlink(),
                "DatabaseRestartIntentExists",
            )
            check(
                current(api, value, expected) == expected["before"],
                "DatabaseRestartNotOriginalReady",
            )
            meta = pod(api, value["target"]["namespace"])["metadata"]
            check(meta["uid"] == expected["before"]["pod_uid"], "DatabaseRestartPodChanged")
            check(
                command(
                    [
                        *api.base,
                        "auth",
                        "can-i",
                        "delete",
                        "pod/postgres-0",
                        "-n",
                        value["target"]["namespace"],
                    ],
                    runner=api._run,
                )
                == b"yes\n",
                "DatabaseRestartAccessDenied",
            )
            options = dict(
                apiVersion="v1",
                kind="DeleteOptions",
                preconditions=dict(uid=meta["uid"], resourceVersion=meta["resourceVersion"]),
            )
            _intent(
                directory,
                value,
                step,
                dict(path=path, options=options, pins=expected, backup_sha256=backup),
                contract=CONTRACT,
            )
            api.guard(history.events)
            check(backup_check() == backup, "DatabaseRestartBackupChanged")
            fresh = pod(api, value["target"]["namespace"])["metadata"]
            check(
                all(fresh.get(k) == meta[k] for k in ("uid", "resourceVersion"))
                and not fresh.get("deletionTimestamp")
                and clock() < deadline,
                "DatabaseRestartPodChanged",
            )
            command(
                [*api.base, "delete", "--raw", path, "-f", "-"],
                body=canonical(options),
                runner=api._run,
            )
        while clock() < deadline:
            api.guard(history.events)
            after = current(api, value, expected)
            if after is not None and after["pod_uid"] != expected["before"]["pod_uid"]:
                check(
                    after["container_id"] != expected["before"]["container_id"],
                    "DatabaseRestartContainerChanged",
                )
                return dict(
                    contract=CONTRACT,
                    before=expected["before"],
                    after=after,
                    same_StatefulSet_spec_PVC=True,
                    read_only_reconciliation=observe,
                    DB_snapshot_or_service_recovery_verified=False,
                    physical_or_accounting_authority=False,
                )
            pause(0.25)
        raise ValueError("DatabaseRestartObservationExpiredNotTerminal")
