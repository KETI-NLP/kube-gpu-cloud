"""Explicit development GPU admission maintenance, NOT physical return evidence.

Reuse the original create-only Installer journal, credential FD, current SSR/
SSAR and UID/RV cleanup. No accounting, host, GPU, workload-stop or DB effects.
The guard is one prerequisite of same-node maintenance, never its certificate.
"""

import argparse
import copy
import re
import subprocess
import time
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical, digest

from scripts.exact_artifact_files import read_private
from scripts.install_release_pilot_bundle import Installer, object_key, unique_json
from scripts.release_pilot_kubernetes_bundle import _private_output_directory, _write_new
from scripts.rotate_release_pilot_oidc import Kubernetes
from scripts.run_release_pilot_credential_operator import _intent

CONTRACT = "gpu-platform-development-maintenance-admission/v1"
GROUP = "admissionregistration.k8s.io"
API = "/apis/" + GROUP + "/v1/"
RESOURCES = {
    "ValidatingAdmissionPolicy": "validatingadmissionpolicies",
    "ValidatingAdmissionPolicyBinding": "validatingadmissionpolicybindings",
}
PLAN = "maintenance.json"
LIMIT = 4 * 1024 * 1024
NAME = re.compile(r"[a-z0-9](?:[-a-z0-9.]{0,251}[a-z0-9])?\Z")
PREFIX = "gpu-platform-maintenance-"
GENERATION = "gpu-platform.dev/maintenance-generation"


def check(value):
    if not value:
        raise ValueError("PilotMaintenanceRejected")


def check_admission_open(api, save):
    """GET-only maintenance inventory, not a launch lease or return evidence.

    Reject even an unbound/terminating original policy: installation or removal
    may be in progress. Read both complete inventories; a missing item from a
    paginated, denied or malformed response cannot mean maintenance has ended.
    Other admission policies still apply at the actual server CREATE.
    """
    for kind, resource in RESOURCES.items():
        value = api.request("GET", API + resource)
        check(type(value) is dict)
        check(value.get("apiVersion") == GROUP + "/v1" and value.get("kind") == kind + "List")
        check(type(value.get("items")) is list and type(value.get("metadata")) is dict)
        check(not value["metadata"].get("continue"))
        check(value["metadata"].get("remainingItemCount", 0) == 0)
        save(resource, value)
        names = set()
        for row in value["items"]:
            check(type(row) is dict and type(row.get("metadata")) is dict)
            # Typed Kubernetes lists can omit TypeMeta on every member.
            check(row.get("apiVersion", value["apiVersion"]) == value["apiVersion"])
            check(row.get("kind", kind) == kind)
            meta = row["metadata"]
            check(
                all(
                    type(meta.get(k)) is str and meta[k] for k in ("name", "uid", "resourceVersion")
                )
            )
            check(meta["name"] not in names)
            names.add(meta["name"])
            annotations = meta.get("annotations", {})
            check(type(annotations) is dict)
            check(type(row.get("spec", {})) is dict)
            policy = row.get("spec", {}).get("policyName", "")
            check(type(policy) is str)
            check(
                not meta["name"].startswith(PREFIX)
                and GENERATION not in annotations
                and not policy.startswith(PREFIX)
            )


def build(cluster_uid, subject, namespaces, generation, runtime_class):
    check(type(namespaces) is dict and namespaces)
    for value in (cluster_uid, generation, *namespaces.values()):
        check(type(value) is str)
        check(str(UUID(value)) == value)
    check(all(type(n) is str and NAME.fullmatch(n) and len(n) <= 63 for n in namespaces))
    check(type(subject) is str and 0 < len(subject) <= 256 and subject.isprintable())
    check(type(runtime_class) is str and NAME.fullmatch(runtime_class))
    name = "gpu-platform-maintenance-" + UUID(generation).hex
    resources = (
        "has(c.resources) && ((has(dyn(c.resources).limits) && "
        "dyn(c.resources).limits.exists(k, k.startsWith('nvidia.com/'))) || "
        "(has(dyn(c.resources).requests) && "
        "dyn(c.resources).requests.exists(k, k.startsWith('nvidia.com/'))))"
    )
    expression = " && ".join(
        [
            "(!has(object.spec.runtimeClassName) || "
            f"object.spec.runtimeClassName != '{runtime_class}')",
            f"!object.spec.containers.exists(c, {resources})",
            *[
                f"(!has(object.spec.{field}) || !object.spec.{field}.exists(c, {resources}))"
                for field in ("initContainers", "ephemeralContainers")
            ],
        ]
    )
    selectors = dict(matchPolicy="Exact", namespaceSelector={}, objectSelector={})
    metadata = dict(
        name=name,
        annotations={"gpu-platform.dev/maintenance-generation": generation},
    )
    objects = [
        dict(
            apiVersion=GROUP + "/v1",
            kind="ValidatingAdmissionPolicy",
            metadata=metadata,
            spec=dict(
                failurePolicy="Fail",
                matchConstraints=dict(
                    **selectors,
                    resourceRules=[
                        dict(
                            apiGroups=[""],
                            apiVersions=["v1"],
                            operations=["CREATE", "UPDATE"],
                            resources=["pods", "pods/ephemeralcontainers"],
                            scope="Namespaced",
                        )
                    ],
                ),
                validations=[
                    dict(expression=expression, message=message(generation), reason="Forbidden")
                ],
            ),
        ),
        dict(
            apiVersion=GROUP + "/v1",
            kind="ValidatingAdmissionPolicyBinding",
            metadata=dict(metadata, name=name + "-bind"),
            spec=dict(policyName=name, validationActions=["Deny"], matchResources=selectors),
        ),
    ]
    result = dict(
        contract=CONTRACT,
        cluster_uid=cluster_uid,
        expected_subject=subject,
        preserved_namespaces=copy.deepcopy(namespaces),
        generation=generation,
        runtime_class=runtime_class,
        scope="development-cluster-declared-NVIDIA-and-scoped-runtime-admission-only",
        objects=objects,
    )
    result["plan_sha256"] = digest(result)
    return result


def message(generation):
    return "gpu-platform maintenance:GPUAdmissionBlocked:" + generation


def validate(value, expected):
    check(type(value) is dict and value.get("plan_sha256") == expected)
    rebuilt = build(
        value["cluster_uid"],
        value["expected_subject"],
        value["preserved_namespaces"],
        value["generation"],
        value["runtime_class"],
    )
    check(rebuilt == value)
    return value


def owned(value, desired, uid, *, allow_expression_warnings=False):
    check(
        value is not None
        and value.get("apiVersion") == desired["apiVersion"]
        and value.get("kind") == desired["kind"]
        and object_key(value) == object_key(desired)
        and value.get("spec") == desired["spec"]
        and value["metadata"].get("annotations", {}).get("gpu-platform.dev/maintenance-generation")
        == desired["metadata"]["annotations"]["gpu-platform.dev/maintenance-generation"]
        and value["metadata"].get("uid") == uid
        and not value["metadata"].get("deletionTimestamp")
        and type(value["metadata"].get("resourceVersion")) is str
    )
    if not allow_expression_warnings and value.get("status", {}).get("typeChecking", {}).get(
        "expressionWarnings"
    ):
        raise ValueError("PilotMaintenanceTypeCheckingRejected")
    return value


def verify(journal, remote, plan):
    journal_current(journal)
    remote.guard(journal.events)
    result = []
    for obj in plan["objects"]:
        rows = journal.rows("Created", object_key(obj))
        check(len(rows) == 1)
        live = owned(remote.get(object_key(obj)), obj, rows[0]["uid"])
        annotations = live["metadata"].get("annotations", {})
        check(annotations.get("gpu-platform.dev/fresh-install-session") == journal.session)
        check(annotations.get("gpu-platform.dev/fresh-install-body") == digest(obj))
        result.append(dict(key=object_key(obj), uid=live["metadata"]["uid"]))
    remote.guard(journal.events)
    return dict(
        objects=result,
        physical_return_verified=False,
        settlement_authorized=False,
        old_Unknown_released=False,
        host_fence_verified=False,
    )


def journal_current(journal):
    info = (journal.directory / "install.lock").lstat()
    check((info.st_dev, info.st_ino) == journal.lock_identity)


def type_checked(live):
    status = live.get("status", {})
    return (
        "typeChecking" in status
        and status.get("observedGeneration") == live["metadata"].get("generation")
        and type(status.get("observedGeneration")) is int
    )


def install(journal, remote, plan):
    for obj in plan["objects"]:
        live = journal.create(obj, remote)
        if obj["kind"] == "ValidatingAdmissionPolicy":
            # A server dry-run does not wait for asynchronous type checking.
            # Never attach the binding before the original policy is checked.
            for _ in range(8):
                owned(live, obj, live["metadata"]["uid"])
                if type_checked(live):
                    break
                time.sleep(0.25)
                live = remote.get(object_key(obj))
            else:
                raise ValueError("PilotMaintenanceTypeCheckingPending")
        owned(live, obj, live["metadata"]["uid"])
    return verify(journal, remote, plan)


def remove(journal, remote, plan):
    """Explicit known-UID cleanup. Unknown DELETE is GET-only on re-entry."""
    absent = []
    for obj in reversed(plan["objects"]):
        journal_current(journal)
        key = object_key(obj)
        rows = journal.rows("Created", key)
        if not rows and not journal.rows("CreateIntent", key):
            continue  # No external CREATE was ever issued for this object.
        check(len(rows) == 1)
        uid = rows[0]["uid"]
        marker = "maintenance-delete-" + digest(key)
        remote.guard([], preserve=False)
        remote.authorize(key, verb="delete")
        live = remote.get(key)
        intent = journal.directory / ("intent-" + marker + ".json")
        body = dict(key=key, uid=uid, plan_sha256=plan["plan_sha256"])
        if intent.exists() or intent.is_symlink():
            prior = unique_json(read_private(intent, maximum=LIMIT))
            check(prior["body"] == body)
            _intent(journal.directory, plan, marker, body, contract=CONTRACT)
            if live is not None:
                owned(live, obj, uid, allow_expression_warnings=True)
                raise ValueError("PilotMaintenanceDeletePendingNoRetry")
        else:
            check(live is not None)
            owned(live, obj, uid, allow_expression_warnings=True)
            _intent(
                journal.directory,
                plan,
                marker,
                body,
                contract=CONTRACT,
            )
            remote.guard([], preserve=False)
            remote.authorize(key, verb="delete")
            # Repeat the UID/spec/RV read immediately before the one DELETE.
            live = owned(remote.get(key), obj, uid, allow_expression_warnings=True)
            journal_current(journal)
            remote.delete(key, uid, live["metadata"]["resourceVersion"])
            check(remote.get(key) is None)
        _intent(
            journal.directory, plan, marker + "-absent", dict(key=key, uid=uid), contract=CONTRACT
        )
        absent.append(dict(key=key, uid=uid))
    return dict(objects_API_absent=absent, physical_return_verified=False)


def verify_removed(journal, remote, plan):
    """Original removal receipts plus current GETs, never resource release.

    Missing DELETE responses must first be reconciled by remove's existing
    GET-only path. This inspection cannot manufacture a completed intent.
    """
    remote.guard([])
    absent = []
    for obj in reversed(plan["objects"]):
        journal_current(journal)
        key = object_key(obj)
        rows = journal.rows("Created", key)
        check(len(rows) == 1)
        uid = rows[0]["uid"]
        marker = "maintenance-delete-" + digest(key)
        for step, body in (
            (marker, dict(key=key, uid=uid, plan_sha256=plan["plan_sha256"])),
            (marker + "-absent", dict(key=key, uid=uid)),
        ):
            record = unique_json(
                read_private(journal.directory / ("intent-" + step + ".json"), maximum=LIMIT)
            )
            check(
                record
                == dict(
                    contract=CONTRACT,
                    operator_plan_sha256=plan["plan_sha256"],
                    step=step,
                    body=body,
                )
            )
        check(remote.get(key) is None)
        absent.append(dict(key=key, uid=uid))
    remote.guard([])
    journal_current(journal)
    return dict(
        objects_API_absent=absent,
        original_removal_verified=True,
        physical_return_verified=False,
        settlement_authorized=False,
        old_Unknown_released=False,
    )


class Remote(Kubernetes):
    def __init__(self, kubeconfig, plan, *, runner=subprocess.run):
        self.plan = plan
        super().__init__(kubeconfig, plan["expected_subject"], plan["cluster_uid"], runner=runner)

    def guard(self, events, *, preserve=True):
        who = unique_json(self._run(["auth", "whoami", "-o", "json"]))
        check(who.get("apiVersion") == "authentication.k8s.io/v1")
        check(who.get("kind") == "SelfSubjectReview")
        check(who.get("status", {}).get("userInfo", {}).get("username") == self.subject)
        ns = super().get("/api/v1/namespaces/kube-system")
        check(ns["metadata"]["uid"] == self.plan["cluster_uid"])
        check(not ns["metadata"].get("deletionTimestamp"))
        if preserve:
            for name, uid in self.plan["preserved_namespaces"].items():
                ns = super().get("/api/v1/namespaces/" + name)
                check(ns["metadata"]["uid"] == uid)
                check(not ns["metadata"].get("deletionTimestamp"))
            for obj in self.plan["objects"]:
                pins = [
                    row
                    for row in events
                    if row.get("type") == "Created" and row.get("key") == object_key(obj)
                ]
                if pins:
                    check(len(pins) == 1)
                    live = owned(self.get(object_key(obj)), obj, pins[0]["uid"])
                    if obj["kind"] == "ValidatingAdmissionPolicy":
                        check(type_checked(live))

    def authorize(self, key, *, verb="create"):
        if key[0] == "Pod":
            group, resource = "", "pods"
        else:
            group, resource = GROUP, RESOURCES[key[0]]
        attributes = dict(group=group, resource=resource, verb=verb)
        if key[1]:
            attributes["namespace"] = key[1]
        value = unique_json(
            self._run(
                [
                    "create",
                    "--raw",
                    "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
                    "-f",
                    "-",
                ],
                body=canonical(
                    dict(
                        apiVersion="authorization.k8s.io/v1",
                        kind="SelfSubjectAccessReview",
                        spec=dict(resourceAttributes=attributes),
                    )
                ),
            )
        )
        check(value.get("apiVersion") == "authorization.k8s.io/v1")
        check(value.get("kind") == "SelfSubjectAccessReview")
        check(value.get("status", {}).get("allowed") is True)

    def get(self, key):
        if type(key) is str:
            return super().get(key)
        raw = self._run(
            [
                "get",
                RESOURCES[key[0]] + "." + GROUP,
                key[2],
                "--ignore-not-found=true",
                "-o",
                "json",
            ]
        )
        return unique_json(raw) if raw.strip() else None

    def request(self, method, path):
        check(method == "GET" and path in {API + r for r in RESOURCES.values()})
        return super().get(path)

    def dry_run(self, body):
        return self.create(body, dry_run=True)

    def create(self, body, *, dry_run=False):
        path = API + RESOURCES[body["kind"]] + "?fieldValidation=Strict"
        if dry_run:
            path += "&dryRun=All"
        return unique_json(self._run(["create", "--raw", path, "-f", "-"], body=canonical(body)))

    def delete(self, key, uid, revision):
        body = dict(
            apiVersion="v1",
            kind="DeleteOptions",
            preconditions=dict(uid=uid, resourceVersion=revision),
        )
        self._run(
            ["delete", "--raw", API + RESOURCES[key[0]] + "/" + key[2], "-f", "-", "--wait=false"],
            body=canonical(body),
        )

    def probe(self, namespace, image, mode):
        check(namespace in self.plan["preserved_namespaces"])
        check(mode in {"cpu", "gpu", "scoped", "init-gpu"})
        check(type(image) is str and 0 < len(image) <= 512 and not any(c.isspace() for c in image))
        self.guard([])
        self.authorize(["Pod", namespace, "probe"])
        container = dict(
            name="main",
            image=image,
            securityContext=dict(allowPrivilegeEscalation=False, capabilities=dict(drop=["ALL"])),
            resources=dict(
                requests=dict(cpu="10m", memory="16Mi"), limits=dict(cpu="10m", memory="16Mi")
            ),
        )
        spec = dict(
            containers=[container],
            restartPolicy="Never",
            automountServiceAccountToken=False,
            securityContext=dict(
                runAsNonRoot=True, runAsUser=65532, seccompProfile=dict(type="RuntimeDefault")
            ),
        )
        if mode in {"gpu", "init-gpu"}:
            target = container if mode == "gpu" else copy.deepcopy(container)
            for key in ("requests", "limits"):
                target["resources"][key]["nvidia.com/gpu"] = "1"
            if mode == "init-gpu":
                target["name"] = "init"
                spec["initContainers"] = [target]
        if mode == "scoped":
            spec["runtimeClassName"] = self.plan["runtime_class"]
        name = "gpu-platform-maintenance-probe-" + mode
        body = dict(
            apiVersion="v1", kind="Pod", metadata=dict(name=name, namespace=namespace), spec=spec
        )
        self._current()
        result = self.runner(
            [
                "kubectl",
                "--kubeconfig",
                f"/proc/self/fd/{self.fd}",
                "--request-timeout=10s",
                "create",
                "--raw",
                f"/api/v1/namespaces/{namespace}/pods?dryRun=All&fieldValidation=Strict",
                "-f",
                "-",
            ],
            input=canonical(body),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
            check=False,
            pass_fds=(self.fd,),
        )
        self._current()
        check(len(result.stdout) <= LIMIT and len(result.stderr) <= LIMIT)
        if result.returncode == 0:
            response = unique_json(result.stdout)
            check(
                response.get("apiVersion") == "v1"
                and response.get("kind") == "Pod"
                and response["metadata"]["name"] == name
                and response["metadata"]["namespace"] == namespace
            )
            return dict(
                mode=mode, dry_run_accepted=True, maintenance_denial=False, actual_Pod_created=False
            )
        check(
            b"Error from server (Forbidden)" in result.stderr
            and message(self.plan["generation"]).encode() in result.stderr
        )
        return dict(
            mode=mode, dry_run_accepted=False, maintenance_denial=True, actual_Pod_created=False
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=["prepare", "install", "verify", "remove", "verify-removed", "probe", "probe-open"],
    )
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--cluster-uid")
    parser.add_argument("--subject")
    parser.add_argument("--generation")
    parser.add_argument("--runtime-class", default="gpu-platform-scoped")
    parser.add_argument("--preserve-namespace", action="append", default=[])
    parser.add_argument("--development-exclusive", action="store_true")
    parser.add_argument("--probe-namespace")
    parser.add_argument("--probe-image")
    args = parser.parse_args(argv)
    remote = None
    journal = None
    try:
        directory = args.directory
        check(directory.is_absolute() and ".." not in directory.parts)
        if args.command == "prepare":
            check(args.development_exclusive)
            check(directory.parent == Path("/tmp"))
            namespaces = dict(p.split("=", 1) for p in args.preserve_namespace)
            check(len(namespaces) == len(args.preserve_namespace))
            plan = build(
                args.cluster_uid, args.subject, namespaces, args.generation, args.runtime_class
            )
            remote = Remote(args.kubeconfig, plan)
            remote.guard([])
            _private_output_directory(directory)
            _write_new(directory / PLAN, canonical(plan), 0o600)
            result = dict(plan_sha256=plan["plan_sha256"], prepared_only=True)
        else:
            plan = validate(
                unique_json(read_private(directory / PLAN, maximum=LIMIT)), args.plan_sha256
            )
            remote = Remote(args.kubeconfig, plan)
            journal = Installer(directory, dict(contract=CONTRACT, plan_sha256=plan["plan_sha256"]))
            if args.command == "install":
                result = install(journal, remote, plan)
            elif args.command == "verify":
                result = verify(journal, remote, plan)
            elif args.command == "remove":
                result = remove(journal, remote, plan)
            elif args.command == "verify-removed":
                result = verify_removed(journal, remote, plan)
            else:
                opening = args.command == "probe-open"
                if opening:
                    verify_removed(journal, remote, plan)
                    check_admission_open(remote, lambda *_: None)
                else:
                    verify(journal, remote, plan)
                result = dict(
                    probes=[
                        remote.probe(args.probe_namespace, args.probe_image, mode)
                        for mode in ("cpu", "gpu", "scoped", "init-gpu")
                    ]
                )
                check(result["probes"][0]["dry_run_accepted"])
                if opening:
                    check(all(p["dry_run_accepted"] for p in result["probes"]))
                    check_admission_open(remote, lambda *_: None)
                    result["original_removal"] = verify_removed(journal, remote, plan)
                else:
                    check(all(p["maintenance_denial"] for p in result["probes"][1:]))
        print(canonical(result).decode())
        return 0
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as error:
        safe = {
            "PilotMaintenanceTypeCheckingPending",
            "PilotMaintenanceTypeCheckingRejected",
            "PilotMaintenanceDeletePendingNoRetry",
        }
        print(
            str(error) if str(error) in safe else "PilotMaintenanceRejected",
            file=__import__("sys").stderr,
        )
        return 1
    finally:
        if journal is not None:
            journal.close()
        if remote is not None:
            remote.close()


if __name__ == "__main__":
    raise SystemExit(main())
