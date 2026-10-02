"""Install an archive on a reviewed, already Bound pilot PVC with exact CAS.

PVC creation/custody approval is separate. This operator never creates, deletes,
adopts or repairs storage and never edits a database. Durable intents permit
inspection and same-plan resume, not authorization or archive/GPU acceptance.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import prepare_release_pilot_archive as archive  # noqa: E402
from scripts import run_release_pilot_credential_operator as shared  # noqa: E402
from scripts import update_release_pilot_runtime as runtime  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402
from scripts.update_release_pilot_secret import check, command  # noqa: E402

CONTRACT = "gpu-platform-pilot-archive-operator-plan/v1"
TARGET_KEYS = {
    "cluster_uid",
    "namespace",
    "namespace_uid",
    "node",
    "node_uid",
    "node_boot_id",
    "context",
    "expected_subject",
    "runtime_image_id",
}
STEPS = {"inspect", "dry-run", "install", "verify-runtime"}


def _identity(value, kind, name, namespace=None):
    m = value.get("metadata", {})
    check(
        value.get("kind") == kind
        and m.get("name") == name
        and (namespace is None or m.get("namespace") == namespace)
        and str(UUID(m["uid"])) == m["uid"]
        and isinstance(m.get("resourceVersion"), str)
        and bool(m["resourceVersion"])
        and not m.get("deletionTimestamp"),
        "ArchiveOperatorIdentityInvalid",
    )
    return m


def _storage(pvc, storage_class, pv, namespace, store_id):
    pm = _identity(pvc, "PersistentVolumeClaim", archive.ARCHIVE_PVC_NAME, namespace)
    _identity(storage_class, "StorageClass", "longhorn")
    _identity(pv, "PersistentVolume", pvc["spec"]["volumeName"])
    claim = pv.get("spec", {}).get("claimRef", {})
    check(
        pvc.get("apiVersion") == "v1"
        and pvc.get("status", {}).get("phase") == "Bound"
        and pvc.get("status", {}).get("capacity", {}).get("storage") == "1Gi"
        and storage_class.get("apiVersion") == "storage.k8s.io/v1"
        and storage_class.get("provisioner") == "driver.longhorn.io"
        and storage_class.get("reclaimPolicy") == "Delete"
        and pv.get("apiVersion") == "v1"
        and pv.get("status", {}).get("phase") == "Bound"
        and pv["spec"].get("storageClassName") == "longhorn"
        and pv["spec"].get("volumeMode") == "Filesystem"
        and pv["spec"].get("capacity", {}).get("storage") == "1Gi"
        and pv["spec"].get("accessModes") == ["ReadWriteOnce"]
        and pv["spec"].get("persistentVolumeReclaimPolicy") == "Delete"
        and pv["spec"].get("csi", {}).get("driver") == "driver.longhorn.io"
        and isinstance(pv["spec"].get("csi", {}).get("volumeHandle"), str)
        and bool(pv["spec"]["csi"]["volumeHandle"])
        and claim.get("apiVersion") == "v1"
        and claim.get("kind") == "PersistentVolumeClaim"
        and claim.get("uid") == pm["uid"]
        and claim.get("namespace") == namespace
        and claim.get("name") == archive.ARCHIVE_PVC_NAME
        and pm.get("annotations", {}).get("gpu-platform.dev/archive-store-id") == store_id,
        "ArchiveOperatorStorageBindingChanged",
    )


def _class_body(value):
    return {k: v for k, v in value.items() if k not in {"metadata", "status"}}


def prepare_plan(target, secret, deployments, pvc, storage_class, pv, store_id):
    check(isinstance(target, dict) and set(target) == TARGET_KEYS, "ArchiveOperatorTargetInvalid")
    for key in ("cluster_uid", "namespace_uid", "node_uid", "node_boot_id"):
        check(str(UUID(target[key])) == target[key], "ArchiveOperatorTargetInvalid")
    check(
        shared._name(target["namespace"])
        and target["node"] == "workstation1"
        and all(
            isinstance(target[k], str)
            and 0 < len(target[k]) <= 256
            and all(32 < ord(c) < 127 for c in target[k])
            for k in ("context", "expected_subject")
        )
        and re.fullmatch(r"sha256:[0-9a-f]{64}", target["runtime_image_id"]) is not None
        and isinstance(deployments, list)
        and len(deployments) == 4,
        "ArchiveOperatorTargetInvalid",
    )
    ns = target["namespace"]
    rows = {}
    for deployment in deployments:
        name = deployment.get("metadata", {}).get("name")
        shared._deployment(deployment, name, ns)
        check(name not in rows, "ArchiveOperatorDeploymentsInvalid")
        check(deployment["spec"].get("replicas") == 1, "ArchiveOperatorRuntimeScopeChanged")
        rows[name] = copy.deepcopy(deployment)
    check(set(rows) == set(runtime.DEPLOYMENTS), "ArchiveOperatorDeploymentsInvalid")
    api = rows[archive.API_NAME]
    images = {row[2] for row in runtime._image_rows(api["spec"])}
    check(len(images) == 1, "ArchiveOperatorRuntimeScopeChanged")
    image = next(iter(images))
    for name, row in rows.items():
        template_metadata = row["spec"]["template"].get("metadata", {})
        check(
            isinstance(template_metadata.get("labels", {}).get("gpu-platform.example/release"), str)
            and re.fullmatch(
                r"[0-9a-f]{64}",
                template_metadata.get("annotations", {}).get(
                    "gpu-platform.dev/release-manifest-sha256", ""
                ),
            )
            is not None,
            "ArchiveOperatorRuntimeReleaseMarkerMissing",
        )
        check(
            {x[2] for x in runtime._image_rows(row["spec"])} == {image},
            "ArchiveOperatorRuntimeScopeChanged",
        )
        if name != archive.API_NAME:
            pod = row["spec"]["template"]["spec"]
            check(
                not any(
                    v.get("persistentVolumeClaim", {}).get("claimName") == archive.ARCHIVE_PVC_NAME
                    for v in pod.get("volumes", [])
                ),
                "ArchiveOperatorWorkerArchiveConsumer",
            )
    check(secret.get("immutable", False) is False, "ArchiveOperatorSecretImmutable")
    descriptor, secret_patch, api_patch = archive.prepare(
        secret,
        api,
        pvc,
        namespace=ns,
        secret_uid=secret["metadata"]["uid"],
        api_uid=api["metadata"]["uid"],
        pvc_uid=pvc["metadata"]["uid"],
        store_id=store_id,
        expected_image=image,
    )
    check(
        descriptor["secret_state"] == descriptor["api_state"] == "original",
        "ArchiveOperatorPrepareRequiresOriginal",
    )
    _storage(pvc, storage_class, pv, ns, store_id)
    value = {
        "contract": CONTRACT,
        "target": copy.deepcopy(target),
        "archive": descriptor,
        "secret": copy.deepcopy(secret),
        "deployments": rows,
        "pvc": copy.deepcopy(pvc),
        "storage_class": copy.deepcopy(storage_class),
        "pv": copy.deepcopy(pv),
        "desired_secret_data": secret_patch[-1]["value"],
        "desired_api_spec": api_patch[-1]["value"],
    }
    value["plan_sha256"] = digest(value)
    return value


def validate_plan(value, expected_sha256):
    check(
        isinstance(value, dict)
        and value.get("contract") == CONTRACT
        and value.get("plan_sha256")
        == expected_sha256
        == digest({k: v for k, v in value.items() if k != "plan_sha256"}),
        "ArchiveOperatorPlanChanged",
    )
    check(
        prepare_plan(
            value["target"],
            value["secret"],
            list(value["deployments"].values()),
            value["pvc"],
            value["storage_class"],
            value["pv"],
            value["archive"]["store_id"],
        )
        == value,
        "ArchiveOperatorPlanChanged",
    )
    return value


def write_plan(directory, value):
    path = Path(directory)
    check(
        path.is_absolute() and path.resolve() == path and path.is_relative_to(Path("/tmp")),
        "ArchiveOperatorDirectoryInvalid",
    )
    directory = _private_output_directory(path)
    _write_new(directory / "operator.private.json", canonical(value), 0o600)
    shared._fsync_directory(directory)
    return {
        "contract": CONTRACT,
        "operator_plan_sha256": value["plan_sha256"],
        "cluster_mutation_performed": False,
    }


def _intent(directory, value, step, *, required=False):
    path = directory / f"intent-{step}.json"
    field = "data" if step == "secret" else "spec"
    original = value["secret"] if step == "secret" else value["deployments"][archive.API_NAME]
    desired = value["desired_secret_data"] if step == "secret" else value["desired_api_spec"]
    record = {
        "contract": CONTRACT,
        "operator_plan_sha256": value["plan_sha256"],
        "step": step,
        "uid": original["metadata"]["uid"],
        "field": field,
        "before_sha256": digest(original[field]),
        "after_sha256": digest(desired),
    }
    if path.exists() or path.is_symlink():
        check(
            _unique_json(
                read_private(path, maximum=shared.MAX_PRIVATE), "ArchiveOperatorIntentInvalid"
            )
            == record,
            "ArchiveOperatorIntentDrift",
        )
    else:
        check(not required, "ArchiveOperatorDesiredWithoutIntent")
        _write_new(path, canonical(record), 0o600)
    shared._fsync_directory(directory)


class KubectlGuard(shared.KubectlGuard):
    def current(self):
        runtime._current_target(self.base, SimpleNamespace(**self.target), runner=self._run)
        ns = self.target["namespace"]
        permissions = [
            ("get", "persistentvolumeclaim/" + archive.ARCHIVE_PVC_NAME),
            ("get", "secret/" + archive.SECRET_NAME),
            ("patch", "secret/" + archive.SECRET_NAME),
            ("get", "pods"),
            ("list", "pods"),
            ("get", "replicasets.apps"),
        ]
        permissions.extend(("get", "deployment.apps/" + name) for name in runtime.DEPLOYMENTS)
        permissions.append(("patch", "deployment.apps/" + archive.API_NAME))
        for verb, resource in permissions:
            check(
                command(
                    [*self.base, "auth", "can-i", verb, resource, "--namespace", ns],
                    runner=self._run,
                )
                == b"yes\n",
                "ArchiveOperatorAccessDenied",
            )
        for resource in (
            "storageclass/longhorn",
            "persistentvolume/" + self.value["pv"]["metadata"]["name"],
        ):
            check(
                command([*self.base, "auth", "can-i", "get", resource], runner=self._run)
                == b"yes\n",
                "ArchiveOperatorAccessDenied",
            )
        storage = [
            self.get(f"/api/v1/namespaces/{ns}/persistentvolumeclaims/{archive.ARCHIVE_PVC_NAME}"),
            self.get("/apis/storage.k8s.io/v1/storageclasses/longhorn"),
            self.get("/api/v1/persistentvolumes/" + self.value["pv"]["metadata"]["name"]),
        ]
        _storage(storage[0], storage[1], storage[2], ns, self.value["archive"]["store_id"])
        for current, key in zip(storage, ("pvc", "storage_class", "pv"), strict=True):
            original = self.value[key]
            check(
                current["metadata"]["uid"] == original["metadata"]["uid"],
                "ArchiveOperatorStorageIdentityChanged",
            )
            check(
                (_class_body(current) == _class_body(original))
                if key == "storage_class"
                else current["spec"] == original["spec"],
                "ArchiveOperatorStorageSpecDrift",
            )
        result = {}
        for step in ("secret", "api"):
            field, path, original, desired = self._row(step)
            current = self.get(path)
            archive.metadata(
                current,
                kind=original["kind"],
                name=original["metadata"]["name"],
                namespace=ns,
                uid=original["metadata"]["uid"],
            )
            check(
                current.get("apiVersion") == original["apiVersion"]
                and (
                    step != "secret"
                    or current.get("type") == "Opaque"
                    and current.get("immutable", False) is False
                ),
                "ArchiveOperatorTargetChanged",
            )
            state = (
                "original"
                if current.get(field) == original[field]
                else (
                    "desired"
                    if (
                        current.get(field) == desired
                        if step == "secret"
                        else archive.native_api_spec(current.get(field, {}))
                        == archive.native_api_spec(desired)
                    )
                    else None
                )
            )
            check(state is not None, "ArchiveOperatorBodyDrift")
            result[step] = (current, state)
        for name, original in self.value["deployments"].items():
            if name == archive.API_NAME:
                continue
            current = self.get(f"/apis/apps/v1/namespaces/{ns}/deployments/{name}")
            shared._deployment(current, name, ns, original["metadata"]["uid"])
            check(current["spec"] == original["spec"], "ArchiveOperatorWorkerSpecDrift")
        return result

    def _row(self, step):
        ns = self.target["namespace"]
        if step == "secret":
            return (
                "data",
                f"/api/v1/namespaces/{ns}/secrets/{archive.SECRET_NAME}",
                self.value["secret"],
                self.value["desired_secret_data"],
            )
        return (
            "spec",
            f"/apis/apps/v1/namespaces/{ns}/deployments/{archive.API_NAME}",
            self.value["deployments"][archive.API_NAME],
            self.value["desired_api_spec"],
        )

    def patch(self, step, current, *, dry_run=False):
        field, _, _, desired = self._row(step)
        patch = [
            {"op": "test", "path": "/metadata/uid", "value": current["metadata"]["uid"]},
            {
                "op": "test",
                "path": "/metadata/resourceVersion",
                "value": current["metadata"]["resourceVersion"],
            },
            {"op": "test", "path": "/" + field, "value": current[field]},
            {"op": "replace", "path": "/" + field, "value": desired},
        ]
        resource = (
            "secret/" + archive.SECRET_NAME
            if step == "secret"
            else "deployment.apps/" + archive.API_NAME
        )
        args = [
            *self.base,
            "patch",
            resource,
            "--namespace",
            self.target["namespace"],
            "--type=json",
            "--patch-file=/dev/stdin",
            "-o",
            "name",
        ]
        if dry_run:
            args.append("--dry-run=server")
        try:
            output = command(args, runner=self._run, body=canonical(patch))
        except Exception:
            raise ValueError(
                "ArchiveOperatorDryRunFailed" if dry_run else "ArchiveOperatorPatchOutcomeUnknown"
            ) from None
        expected = (
            "secret/" + archive.SECRET_NAME
            if step == "secret"
            else "deployment.apps/" + archive.API_NAME
        )
        check(output == (expected + "\n").encode(), "ArchiveOperatorPatchResponseInvalid")


def execute(directory, expected_sha256, kubeconfig, step, *, runner=subprocess.run):
    check(step in STEPS, "ArchiveOperatorStepInvalid")
    directory = shared._directory(directory)
    with shared._lock(directory):
        raw = read_private(directory / "operator.private.json", maximum=shared.MAX_PRIVATE)
        value = validate_plan(_unique_json(raw, "ArchiveOperatorPlanInvalid"), expected_sha256)
        with KubectlGuard(kubeconfig, value, runner=runner) as guard:
            states = guard.current()
            patched = []
            if step in {"dry-run", "install"}:
                for effect in ("secret", "api"):
                    states = guard.current()
                    current, state = states[effect]
                    if state == "desired":
                        if step == "install":
                            _intent(directory, value, effect, required=True)
                        continue
                    guard.patch(effect, current, dry_run=True)
                    if step == "install":
                        _intent(directory, value, effect)
                        states = guard.current()
                        current, state = states[effect]
                        check(state == "original", "ArchiveOperatorConcurrentDesired")
                        guard.patch(effect, current)
                        patched.append(effect)
                        states = guard.current()
                        check(states[effect][1] == "desired", "ArchiveOperatorPatchNotObserved")
            states = guard.current()
            ready = {}
            if step == "verify-runtime":
                check(
                    all(state == "desired" for _, state in states.values()),
                    "ArchiveOperatorRuntimeNotInstalled",
                )
                for effect in ("secret", "api"):
                    _intent(directory, value, effect, required=True)
                for name, original in value["deployments"].items():
                    guard.current()
                    spec = (
                        states["api"][0]["spec"] if name == archive.API_NAME else original["spec"]
                    )
                    metadata = spec["template"]["metadata"]
                    proof = runtime._ready_evidence(
                        guard.base,
                        value["target"]["namespace"],
                        name,
                        original["metadata"]["uid"],
                        value["archive"]["runtime_image"],
                        value["target"]["runtime_image_id"],
                        metadata["labels"]["gpu-platform.example/release"],
                        metadata["annotations"]["gpu-platform.dev/release-manifest-sha256"],
                        value["target"]["node"],
                        runner=guard._run,
                        expected_spec_sha256=digest(spec),
                    )
                    check(proof is not None, "ArchiveOperatorRuntimeNotReady")
                    # Same image/owner is insufficient: an old API Pod can lack
                    # the archive mount. Match the current RS template and every
                    # prepared PodSpec field, rather than certify labels alone.
                    selector = runtime.urllib.parse.quote(
                        f"app.kubernetes.io/component={runtime.DEPLOYMENTS[name]}", safe=""
                    )
                    pods = guard.get(
                        f"/api/v1/namespaces/{value['target']['namespace']}/pods?labelSelector={selector}"
                    )
                    check(
                        pods.get("kind") == "PodList"
                        and pods.get("apiVersion") == "v1"
                        and pods.get("metadata", {}).get("resourceVersion")
                        and not pods["metadata"].get("continue"),
                        "ArchiveOperatorPodListIncomplete",
                    )
                    matching = [
                        p
                        for p in pods.get("items", [])
                        if p.get("metadata", {}).get("uid") == proof["pod_uid"]
                    ]
                    check(len(matching) == 1, "ArchiveOperatorPodChanged")
                    pod = matching[0]
                    owner = runtime._controller(pod, "ReplicaSet")
                    rs = guard.get(
                        f"/apis/apps/v1/namespaces/{value['target']['namespace']}/replicasets/{owner['name']}"
                    )
                    check(
                        rs.get("metadata", {}).get("uid") == proof["replicaset_uid"]
                        and owner.get("uid") == proof["replicaset_uid"]
                        and not rs.get("metadata", {}).get("deletionTimestamp")
                        and runtime._controller(rs, "Deployment").get("uid")
                        == original["metadata"]["uid"]
                        and not pod.get("metadata", {}).get("deletionTimestamp")
                        and rs.get("spec", {}).get("template", {}).get("spec")
                        == spec["template"]["spec"]
                        and all(
                            pod.get("spec", {}).get(k) == v
                            for k, v in spec["template"]["spec"].items()
                        )
                        and not pod.get("spec", {}).get("ephemeralContainers")
                        and all(
                            pod.get("metadata", {}).get("annotations", {}).get(k) == v
                            for k, v in spec["template"]
                            .get("metadata", {})
                            .get("annotations", {})
                            .items()
                        ),
                        "ArchiveOperatorPodTemplateDrift",
                    )
                    ready[name] = proof
                guard.current()
            return {
                "contract": CONTRACT,
                "operator_plan_sha256": value["plan_sha256"],
                "step": step,
                "states": {key: state for key, (_, state) in states.items()},
                "patched": patched,
                "ready": ready,
                "archive_store_id": value["archive"]["store_id"],
                "archive_pvc_uid": value["pvc"]["metadata"]["uid"],
                "archive_pv_uid": value["pv"]["metadata"]["uid"],
                "storage_ownership_verified": False,
                "archive_restart_readback_accepted": False,
                "backup_custody_accepted": False,
                "gpu_release_authority": False,
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", *sorted(STEPS)])
    parser.add_argument("--directory", required=True)
    parser.add_argument("--expected-plan-sha256")
    parser.add_argument("--kubeconfig")
    parser.add_argument("--store-id")
    for flag in ("target", "secret", "deployments", "pvc", "storage-class", "pv"):
        parser.add_argument("--" + flag + "-file")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            inputs = []
            for name in ("target", "secret", "deployments", "pvc", "storage_class", "pv"):
                path = getattr(args, name + "_file")
                check(bool(path), "ArchiveOperatorPrepareInputsRequired")
                inputs.append(
                    _unique_json(
                        read_private(Path(path), maximum=shared.MAX_PRIVATE),
                        "ArchiveOperatorInputInvalid",
                    )
                )
            check(bool(args.store_id), "ArchiveOperatorPrepareInputsRequired")
            check(set(inputs[2]) == {"deployments"}, "ArchiveOperatorDeploymentsInvalid")
            result = write_plan(
                args.directory,
                prepare_plan(
                    inputs[0],
                    inputs[1],
                    inputs[2]["deployments"],
                    inputs[3],
                    inputs[4],
                    inputs[5],
                    args.store_id,
                ),
            )
        else:
            check(
                bool(args.expected_plan_sha256) and bool(args.kubeconfig),
                "ArchiveOperatorExecuteInputsRequired",
            )
            result = execute(
                args.directory, args.expected_plan_sha256, args.kubeconfig, args.action
            )
        print(json.dumps(result, sort_keys=True))
    except Exception:
        # Native exception text can contain credentials, private API bodies or paths.
        print("ArchiveOperatorFailedInspectPrivatePlan", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
