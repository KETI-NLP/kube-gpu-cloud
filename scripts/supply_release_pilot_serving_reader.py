"""Render, server-dry-run or create-only supply of the dedicated central LWS reader.

No token issuance, workload/DB writes, adoption, patch, delete or physical authority.
The existing installer owns durable CREATE intent/restart/response-loss handling.
"""

import argparse
import copy
import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.adapters.serving_access_provider import (  # noqa: E402
    ServingBinding,
    permissions,
    rbac,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.install_release_pilot_bundle import (  # noqa: E402
    Installer,
    Kubernetes,
    object_key,
    unique_json,
)
from scripts.probe_nri_s1_pilot_target import _private_regular, _target  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import _write_new  # noqa: E402
from scripts.run_release_pilot_scope_operator import (  # noqa: E402
    _existing_directory,
    _new_directory,
)
from scripts.verify_nri_s1_node_import import _access  # noqa: E402

CONTRACT = "gpu-platform-serving-reader-supply/v1"
LIMIT = 1024 * 1024
RESOURCES = {
    "ServiceAccount": "serviceaccounts",
    "Role": "roles.rbac.authorization.k8s.io",
    "RoleBinding": "rolebindings.rbac.authorization.k8s.io",
    "ClusterRole": "clusterroles.rbac.authorization.k8s.io",
    "ClusterRoleBinding": "clusterrolebindings.rbac.authorization.k8s.io",
}


def require(condition, code):
    if not condition:
        raise ValueError("ServingReaderSupply" + code)


def _sync(directory):
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def render(binding, directory):
    binding = ServingBinding.load(binding)
    document = rbac(binding)
    receipt = {
        "contract": CONTRACT,
        "binding": asdict(binding),
        "manifest_sha256": digest(document),
        "objects": 5,
        "configured_permission_checks": len(permissions(binding)),
        "actual_reader_identity_or_permissions_validated": False,
        "actual_grants_created": False,
        "credential_issuance": False,
        "GPU_or_accounting_authority": False,
    }
    directory = _new_directory(directory)
    _write_new(directory / "reader-rbac.json", canonical(document), 0o600)
    _write_new(directory / "receipt.json", canonical(receipt), 0o600)
    _sync(directory)
    return {"receipt_sha256": digest(receipt), **receipt}


def load(directory, receipt_sha256):
    directory = _existing_directory(directory)
    receipt = unique_json(read_private(directory / "receipt.json", maximum=LIMIT))
    require(
        digest(receipt) == receipt_sha256 and receipt.get("contract") == CONTRACT, "ReceiptChanged"
    )
    binding = ServingBinding.load(receipt["binding"])
    document = unique_json(read_private(directory / "reader-rbac.json", maximum=LIMIT))
    require(
        document == rbac(binding) and digest(document) == receipt["manifest_sha256"],
        "ManifestChanged",
    )
    expected = {
        "contract": CONTRACT,
        "binding": asdict(binding),
        "manifest_sha256": digest(document),
        "objects": 5,
        "configured_permission_checks": len(permissions(binding)),
        "actual_reader_identity_or_permissions_validated": False,
        "actual_grants_created": False,
        "credential_issuance": False,
        "GPU_or_accounting_authority": False,
    }
    require(receipt == expected, "ReceiptChanged")
    return receipt, document["items"]


def strict_object(actual, expected):
    """RBAC must match exactly, not merely contain the requested privilege subset."""
    require(isinstance(actual, dict), "ObjectInvalid")
    require(
        actual.get("kind") == expected["kind"]
        and actual.get("apiVersion") == expected["apiVersion"],
        "ObjectChanged",
    )
    meta = actual.get("metadata", {})
    require(
        meta.get("name") == expected["metadata"]["name"]
        and meta.get("namespace", "") == expected["metadata"].get("namespace", "")
        and not meta.get("deletionTimestamp"),
        "ObjectChanged",
    )
    for field in ("rules", "roleRef", "subjects", "aggregationRule"):
        observed = copy.deepcopy(actual.get(field))
        if field == "subjects" and isinstance(observed, list):
            for subject in observed:
                if subject.get("kind") == "ServiceAccount" and subject.get("apiGroup") == "":
                    subject.pop("apiGroup")
        require(observed == expected.get(field), "PrivilegesChanged")
    if expected["kind"] == "ServiceAccount":
        require(
            actual.get("automountServiceAccountToken") is False
            and not actual.get("secrets")
            and not actual.get("imagePullSecrets"),
            "AccountChanged",
        )
    return actual


class ReaderKubernetes(Kubernetes):
    def __init__(self, fd, target, subject, receipt, kubeconfig):
        self.kubeconfig = Path(kubeconfig)
        self.receipt = receipt
        self.bodies = {
            tuple(object_key(o)): o for o in rbac(ServingBinding.load(receipt["binding"]))["items"]
        }
        binding = receipt["binding"]
        require(target["cluster_uid"] == binding["cluster_uid"], "ClusterChanged")
        super().__init__(
            fd,
            target,
            subject,
            binding["namespace"],
            {binding["namespace"]: binding["namespace_uid"]},
        )

    def current_file(self):
        fresh = _private_regular(self.kubeconfig)
        try:
            old, current = os.fstat(self.fd), os.fstat(fresh)
            fields = (
                "st_dev",
                "st_ino",
                "st_uid",
                "st_mode",
                "st_nlink",
                "st_size",
                "st_mtime_ns",
                "st_ctime_ns",
            )
            require(
                all(getattr(old, key) == getattr(current, key) for key in fields),
                "CredentialChanged",
            )
        finally:
            os.close(fresh)

    def call(self, args, body=None):
        self.current_file()
        value = super().call(args, body)
        self.current_file()
        return value

    def guard(self, events):
        self.current_file()
        super().guard(events)
        self.current_file()

    def get(self, key):
        if key[0] == "Namespace":
            require(key == ["Namespace", "", self.namespace], "OutsideScope")
            return super().get(key)
        require(tuple(key) in self.bodies, "OutsideScope")
        kind, ns, name = key
        value = self.call(
            [
                "get",
                RESOURCES[kind],
                name,
                *(["-n", ns] if ns else []),
                "--ignore-not-found",
                "-o",
                "json",
            ]
        )
        return strict_object(value, self.bodies[tuple(key)]) if value is not None else None

    def authorize(self, key):
        require(tuple(key) in self.bodies, "OutsideScope")
        self.current_file()
        _access(
            self.fd,
            self.target,
            subprocess.run,
            verb="create",
            resource=RESOURCES[key[0]],
            namespace=key[1],
            expected_subject=self.subject,
        )
        self.current_file()

    def dry_run(self, desired):
        expected = self.bodies.get(tuple(object_key(desired)))
        require(expected is not None, "OutsideScope")
        strict_object(desired, expected)
        return strict_object(super().dry_run(desired), expected)

    def create(self, desired):
        expected = self.bodies.get(tuple(object_key(desired)))
        require(expected is not None, "OutsideScope")
        strict_object(desired, expected)
        return strict_object(super().create(desired), expected)


def plan(receipt, bodies, remote):
    require(bodies == rbac(ServingBinding.load(receipt["binding"]))["items"], "ManifestChanged")
    for body in bodies:
        remote.guard([])
        remote.authorize(object_key(body))
        require(remote.get(object_key(body)) is None, "ForeignObject")
        strict_object(remote.dry_run(body), body)
        remote.guard([])
    return {
        "contract": CONTRACT,
        "binding": receipt["binding"],
        "server_dry_runs": len(bodies),
        "actual_grants_created": False,
        "credential_issuance": False,
        "actual_reader_identity_or_permissions_validated": False,
        "GPU_or_accounting_authority": False,
    }


def apply(receipt, bodies, remote, history, target, subject):
    require(bodies == rbac(ServingBinding.load(receipt["binding"]))["items"], "ManifestChanged")
    header = {
        "contract": CONTRACT,
        "receipt_sha256": digest(receipt),
        "target_sha256": digest(target),
        "expected_subject": subject,
    }
    installer = Installer(history, header)
    try:
        previous_intents = sum(e["type"] == "CreateIntent" for e in installer.events)
        objects = []
        for body in bodies:
            # Validate privilege equality on readback even for non-Kubernetes TEST adapters.
            value = installer.create(body, remote)
            strict_object(value, body)
            objects.append({"key": object_key(body), "uid": value["metadata"]["uid"]})
        remote.guard(installer.events)
        return {
            "contract": CONTRACT,
            "objects": objects,
            "event_head": installer.head,
            "actual_grants_created": sum(e["type"] == "CreateIntent" for e in installer.events)
            > previous_intents,
            "grants_present_verified": True,
            "credential_issuance": False,
            "actual_reader_identity_or_permissions_validated": False,
            "GPU_or_accounting_authority": False,
        }
    finally:
        installer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("render", "plan", "apply"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--binding", type=Path)
    parser.add_argument("--receipt-sha256")
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--expected-subject")
    parser.add_argument("--history", type=Path)
    args = parser.parse_args()
    fd = None
    try:
        if args.action == "render":
            require(args.binding is not None, "BindingRequired")
            result = render(unique_json(read_private(args.binding, maximum=LIMIT)), args.directory)
        else:
            require(
                all((args.receipt_sha256, args.kubeconfig, args.target, args.expected_subject)),
                "TargetRequired",
            )
            receipt, bodies = load(args.directory, args.receipt_sha256)
            target = _target(args.target)
            fd = _private_regular(args.kubeconfig)
            remote = ReaderKubernetes(fd, target, args.expected_subject, receipt, args.kubeconfig)
            if args.action == "plan":
                result = plan(receipt, bodies, remote)
            else:
                require(args.history is not None, "HistoryRequired")
                result = apply(receipt, bodies, remote, args.history, target, args.expected_subject)
        print(json.dumps(result, sort_keys=True))
    except Exception as error:
        code = str(error)
        if not (
            isinstance(error, ValueError) and code.isascii() and code.isalnum() and len(code) <= 90
        ):
            code = "ServingReaderSupplyRejected"
        print(
            json.dumps({"error": code, "action": args.action, "automatic_retry_or_cleanup": False})
        )
        raise SystemExit(1) from None
    finally:
        if fd is not None:
            os.close(fd)


if __name__ == "__main__":
    main()
