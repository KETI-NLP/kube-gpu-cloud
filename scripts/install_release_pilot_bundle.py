"""Create-only phased pilot install; retained history is not GPU/accounting authority.

Uses the existing renderer, Kubernetes identity checks and immutable private
history. Never patches/deletes/adopts foreign objects or reissues an uncertain
CREATE whose original object cannot currently be found.
"""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path
from uuid import UUID, uuid4

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.private_lifecycle_history import append_event, open_history  # noqa: E402
from scripts.probe_nri_s1_pilot_target import _config_match, _private_regular, _target  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    CONTRACT,
    SCHEMA_VERSION,
    _write_new,
)
from scripts.verify_nri_s1_node_import import (  # noqa: E402
    _access,
    _base,
    _contains_expected,
    _get,
    _subject,
)

PHASES = (
    "00-namespace",
    "10-database",
    "15-identity",
    "20-migrate",
    "30-bootstrap",
    "40-check",
    "45-observation-archive",
    "50-runtime",
)
RESOURCES = {
    "Namespace": "namespaces",
    "Secret": "secrets",
    "ConfigMap": "configmaps",
    "Service": "services",
    "PersistentVolumeClaim": "persistentvolumeclaims",
    "StatefulSet": "statefulsets.apps",
    "Deployment": "deployments.apps",
    "Job": "jobs.batch",
    "ServiceAccount": "serviceaccounts",
    "NetworkPolicy": "networkpolicies.networking.k8s.io",
}
MAX_PRIVATE = 16 * 1024 * 1024


def require(condition, code):
    if not condition:
        raise ValueError("FreshInstall" + code)


def unique_json(raw):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "DuplicateJsonKey")
            result[k] = v
        return result

    return json.loads(raw, object_pairs_hook=unique)


def load_bundle(directory, expected_sha256):
    """Current install input only; never relax a fresh install/migrate gate."""
    return _load_bundle(directory, expected_sha256, retained_history=False)


def load_retained_bundle(directory, expected_sha256):
    """Read-only original CREATE roots across the supported 066..current upgrades.

    This validates retained bytes and scope, not the current DB schema or a
    runnable installation. Current install commands still use load_bundle.
    """
    return _load_bundle(directory, expected_sha256, retained_history=True)


def _load_bundle(directory, expected_sha256, *, retained_history):
    root = Path(directory)
    raw = read_private(root / "receipt.json", maximum=MAX_PRIVATE)
    require(hashlib.sha256(raw).hexdigest() == expected_sha256, "BundleChanged")
    receipt = unique_json(raw)
    require(
        receipt.get("contract") == CONTRACT
        and type(receipt.get("schema_version")) is int
        and (
            receipt["schema_version"] == SCHEMA_VERSION
            or (retained_history and 66 <= receipt["schema_version"] < SCHEMA_VERSION)
        ),
        "BundleInvalid",
    )
    namespace = receipt.get("namespace")
    require(
        type(namespace) is str
        and namespace.startswith("gpu-platform-pilot-release-")
        and len(namespace) <= 63,
        "NamespaceInvalid",
    )
    require(set(namespace) <= set("abcdefghijklmnopqrstuvwxyz0123456789-"), "NamespaceInvalid")
    require(str(UUID(receipt["cluster_uid"])) == receipt["cluster_uid"], "ClusterInvalid")
    expected = {p + ".json" for p in PHASES}
    phases = receipt.get("phases")
    require(
        type(phases) is dict
        and set(phases) in (expected, expected - {"45-observation-archive.json"}),
        "PhaseCoverageInvalid",
    )
    documents = {}
    for phase in PHASES:
        name = phase + ".json"
        if name not in phases:
            continue
        raw = read_private(root / name, maximum=MAX_PRIVATE)
        require(hashlib.sha256(raw).hexdigest() == phases[name], "PhaseChanged")
        value = unique_json(raw)
        require(
            type(value) is dict
            and set(value) == {"apiVersion", "kind", "items"}
            and value["apiVersion"] == "v1"
            and value["kind"] == "List"
            and type(value["items"]) is list
            and value["items"],
            "PhaseInvalid",
        )
        for obj in value["items"]:
            key = object_key(obj)
            require(
                key[0] in RESOURCES
                and (
                    key[1] == namespace
                    if key[0] != "Namespace"
                    else key[1] == "" and key[2] == namespace
                ),
                "ObjectOutsideScope",
            )
        documents[phase] = value["items"]
    keys = [tuple(object_key(o)) for objects in documents.values() for o in objects]
    require(len(set(keys)) == len(keys), "DuplicateObject")
    return receipt, documents


def object_key(obj):
    metadata = obj["metadata"]
    name = metadata["name"]
    require(
        type(name) is str
        and name
        and len(name) <= 253
        and set(name) <= set("abcdefghijklmnopqrstuvwxyz0123456789-."),
        "ObjectNameInvalid",
    )
    return [obj["kind"], metadata.get("namespace", ""), name]


def accepted(actual, desired):
    """Only Kubernetes' explicit VolumeMount.readOnly=false default omission."""
    expected = copy.deepcopy(desired)
    pod = expected.get("spec", {}).get("template", {}).get("spec", {})
    live = actual.get("spec", {}).get("template", {}).get("spec", {})
    for container in pod.get("containers", []) + pod.get("initContainers", []):
        for mount in container.get("volumeMounts", []):
            if mount.get("readOnly") is False:
                matches = [
                    m
                    for c in live.get("containers", []) + live.get("initContainers", [])
                    if c.get("name") == container["name"]
                    for m in c.get("volumeMounts", [])
                    if m.get("name") == mount["name"] and m.get("mountPath") == mount["mountPath"]
                ]
                if len(matches) != 1 or matches[0].get("readOnly", False) is not False:
                    return False
                mount.pop("readOnly")
    if desired["kind"] in {"Secret", "ConfigMap"} and actual.get("data") != desired.get("data"):
        return False
    return _contains_expected(actual, expected)


class Installer:
    def __init__(self, directory, header):
        self.directory = Path(directory)
        self.connection: sqlite3.Connection | None = None
        directory_info = self.directory.lstat()
        require(
            self.directory.is_absolute()
            and ".." not in self.directory.parts
            and stat.S_ISDIR(directory_info.st_mode)
            and directory_info.st_uid == os.geteuid()
            and stat.S_IMODE(directory_info.st_mode) == 0o700,
            "PrivateDirectoryRequired",
        )
        lock = self.directory / "install.lock"
        try:
            _write_new(lock, b"", 0o600)
        except FileExistsError:
            pass
        self.fd = os.open(lock, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            info = os.fstat(self.fd)
            require(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600,
                "PrivateLockRequired",
            )
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.lock_identity = (info.st_dev, info.st_ino)
            self.connection = open_history(
                self.directory,
                "install-history.sqlite",
                header,
                read_only=False,
                prefix="FreshInstall",
                verify_schema=True,
            )
            self.events: list[dict] = []
            self.head = "0" * 64
            for sequence, body, previous, hashed in self.connection.execute(
                "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
            ):
                event = unique_json(body)
                require(
                    sequence == len(self.events) + 1
                    and previous == self.head
                    and hashed == digest({"previous_hash": previous, "body": event}),
                    "HistoryCorrupt",
                )
                require(
                    event.get("type")
                    in {
                        "Session",
                        "CreateIntent",
                        "Created",
                        "ReplaceIntent",
                        "PhaseComplete",
                        "JobTerminal",
                    },
                    "HistoryCorrupt",
                )
                self.events.append(event)
                self.head = hashed
            if not self.events:
                self.record({"type": "Session", "id": str(uuid4())})
            require(
                self.events[0]["type"] == "Session"
                and sum(e["type"] == "Session" for e in self.events) == 1,
                "HistoryCorrupt",
            )
            self.session = self.events[0]["id"]
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.connection is not None:
            self.connection.close()
        os.close(self.fd)

    def record(self, event):
        assert self.connection is not None
        info = (self.directory / "install.lock").lstat()
        require((info.st_dev, info.st_ino) == self.lock_identity, "LockChanged")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            head = append_event(self.connection, event, self.head, prefix="FreshInstall")
            self.connection.commit()
        except BaseException:
            self.connection.rollback()
            raise
        self.head = head
        self.events.append(event)

    def rows(self, kind, key):
        rows = [e for e in self.events if e["type"] == kind and e.get("key") == key]
        require(len(rows) <= 1, "HistoryCorrupt")
        return rows

    def create(self, obj, remote):
        key = object_key(obj)
        sha = digest(obj)
        desired = copy.deepcopy(obj)
        desired["metadata"].setdefault("annotations", {}).update(
            {
                "gpu-platform.dev/fresh-install-session": self.session,
                "gpu-platform.dev/fresh-install-body": sha,
            }
        )
        remote.guard(self.events)
        remote.authorize(key)
        current = remote.get(key)
        done, intended = self.rows("Created", key), self.rows("CreateIntent", key)
        if done:
            require(
                intended
                and done[0]["body_sha256"] == intended[0]["body_sha256"] == sha
                and current
                and current["metadata"]["uid"] == done[0]["uid"]
                and accepted(current, desired),
                "CreatedObjectChanged",
            )
            return current
        if intended:
            require(intended[0]["body_sha256"] == sha, "IntentChanged")
            require(current is not None, "CreateOutcomeUnknown")
            require(accepted(current, desired), "ForeignReadback")
            lost = True
        else:
            require(current is None, "ForeignObject")
            remote.authorize(key)
            require(accepted(remote.dry_run(desired), desired), "DryRunChanged")
            self.record({"type": "CreateIntent", "key": key, "body_sha256": sha})
            remote.guard(self.events)
            remote.authorize(key)
            response = remote.create(desired)
            require(accepted(response, desired), "CreateResponseChanged")
            current = remote.get(key)
            require(
                current
                and current["metadata"]["uid"] == response["metadata"]["uid"]
                and accepted(current, desired),
                "CreateReadbackChanged",
            )
            lost = False
        remote.guard(self.events)
        remote.authorize(key)
        self.record(
            {
                "type": "Created",
                "key": key,
                "uid": current["metadata"]["uid"],
                "body_sha256": sha,
                "response_loss_readback": lost,
            }
        )
        return current

    def phase(self, phase, documents, remote):
        order = list(documents)
        require(phase in order, "PhaseInvalid")
        completed = {e["phase"] for e in self.events if e["type"] == "PhaseComplete"}
        require(all(p in completed for p in order[: order.index(phase)]), "PreviousPhaseIncomplete")
        for prior in ("20-migrate", "30-bootstrap", "40-check"):
            if order.index(phase) > order.index(prior):
                require(
                    any(e["type"] == "JobTerminal" and e["phase"] == prior for e in self.events),
                    "PreviousJobNotSucceeded",
                )
        rows = [self.create(obj, remote) for obj in documents[phase]]
        if phase not in completed:
            self.record({"type": "PhaseComplete", "phase": phase})
        return {
            "phase": phase,
            "resources": [{"key": object_key(o), "uid": o["metadata"]["uid"]} for o in rows],
            "event_head": self.head,
            "GPU_or_accounting_authority": False,
        }

    def job_terminal(self, phase, documents, remote, image_id):
        require(phase in {"20-migrate", "30-bootstrap", "40-check"}, "JobPhaseInvalid")
        jobs = [o for o in documents[phase] if o["kind"] == "Job"]
        require(len(jobs) == 1, "JobCoverageInvalid")
        key = object_key(jobs[0])
        pin = self.rows("Created", key)
        require(pin, "JobNotIssued")
        remote.guard(self.events)
        job, pods = self.create(jobs[0], remote), remote.job_pods(key)
        require(
            job
            and job["metadata"]["uid"] == pin[0]["uid"]
            and job.get("status", {}).get("succeeded") == 1
            and len(pods) == 1,
            "JobNotSucceeded",
        )
        pod = pods[0]
        require(
            accepted(
                {"kind": "Job", "spec": {"template": {"spec": pod.get("spec", {})}}},
                {
                    "kind": "Job",
                    "spec": {"template": {"spec": jobs[0]["spec"]["template"]["spec"]}},
                },
            ),
            "JobPodSpecChanged",
        )
        statuses = pod.get("status", {}).get("containerStatuses", [])
        require(
            pod["status"]["phase"] == "Succeeded"
            and any(
                o.get("controller") is True and o.get("uid") == pin[0]["uid"]
                for o in pod["metadata"].get("ownerReferences", [])
            )
            and len(statuses) == 1
            and all(
                s.get("state", {}).get("terminated", {}).get("exitCode") == 0
                and s.get("imageID") == image_id
                for s in statuses
            ),
            "JobPodNotSucceeded",
        )
        remote.guard(self.events)
        event = {
            "type": "JobTerminal",
            "phase": phase,
            "key": key,
            "uid": pin[0]["uid"],
            "pod_uid": pod["metadata"]["uid"],
            "image_id": image_id,
            "exit_code": 0,
        }
        done = self.rows("JobTerminal", key)
        require(not done or done[0] == event, "JobTerminalChanged")
        if not done:
            self.record(event)
        return {**event, "GPU_or_accounting_authority": False}


class Kubernetes:
    def __init__(self, fd, target, subject, namespace, preserved, diagnostics=None):
        self.fd, self.target, self.subject = fd, target, subject
        self.namespace, self.preserved = namespace, preserved
        self.diagnostics = Path(diagnostics) if diagnostics is not None else None
        self.identity = self.credential_identity()
        config = self.call(["config", "view", "--raw", "-o", "json"])
        _config_match(config, target)

    def call(self, args, body=None):
        require(self.credential_identity() == self.identity, "CredentialChanged")
        result = subprocess.run(
            [*_base(self.fd, self.target), *args],
            input=body,
            capture_output=True,
            pass_fds=(self.fd,),
            timeout=35,
        )
        if result.returncode and self.diagnostics is not None:
            _write_new(
                self.diagnostics / ("command-error-" + uuid4().hex + ".private.log"),
                (result.stdout + result.stderr)[:MAX_PRIVATE],
                0o600,
            )
        require(result.returncode == 0 and len(result.stdout) <= MAX_PRIVATE, "KubectlRejected")
        require(self.credential_identity() == self.identity, "CredentialChanged")
        return unique_json(result.stdout) if result.stdout.strip() else None

    def credential_identity(self):
        info = os.fstat(self.fd)
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    def get(self, key):
        kind, ns, name = key
        return self.call(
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

    def guard(self, events):
        require(_subject(self.fd, self.target, subprocess.run) == self.subject, "SubjectChanged")
        require(
            _get(self.fd, self.target, subprocess.run, "/api/v1/namespaces/kube-system")[
                "metadata"
            ]["uid"]
            == self.target["cluster_uid"],
            "ClusterChanged",
        )
        for name, uid in self.preserved.items():
            require(
                self.get(["Namespace", "", name])["metadata"]["uid"] == uid,
                "PreservedNamespaceChanged",
            )
        pins = [
            e
            for e in events
            if e["type"] == "Created" and e["key"] == ["Namespace", "", self.namespace]
        ]
        if pins:
            live = self.get(["Namespace", "", self.namespace])
            require(live and live["metadata"]["uid"] == pins[0]["uid"], "NamespaceChanged")

    def authorize(self, key):
        _access(
            self.fd,
            self.target,
            subprocess.run,
            verb="create",
            resource=RESOURCES[key[0]],
            namespace=key[1] or self.namespace,
            expected_subject=self.subject,
        )

    def dry_run(self, desired):
        return self.call(
            ["create", "--dry-run=server", "-f", "-", "-o", "json"], canonical(desired)
        )

    def create(self, desired):
        return self.call(["create", "-f", "-", "-o", "json"], canonical(desired))

    def job_pods(self, key):
        return self.call(["get", "pods", "-n", key[1], "-l", "job-name=" + key[2], "-o", "json"])[
            "items"
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "bundle",
        "bundle-sha256",
        "history",
        "target",
        "kubeconfig",
        "expected-subject",
        "phase",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument(
        "--preserve-namespace", action="append", required=True, help="existing NAME=UID, GET-only"
    )
    parser.add_argument(
        "--job-terminal-image-id", help="verify original terminal Job/Pod, do not create"
    )
    args = parser.parse_args()
    fd = None
    installer = None
    try:
        receipt, documents = load_bundle(args.bundle, args.bundle_sha256)
        target = _target(args.target)
        preserved = dict(s.split("=", 1) for s in args.preserve_namespace)
        require(
            len(preserved) == len(args.preserve_namespace)
            and receipt["namespace"] not in preserved
            and all(str(UUID(u)) == u for u in preserved.values()),
            "PreservedNamespaceInvalid",
        )
        require(receipt["cluster_uid"] == target["cluster_uid"], "ClusterChanged")
        header = {
            "contract": "gpu-platform-create-only-pilot-install/v1",
            "bundle_sha256": args.bundle_sha256,
            "target_sha256": digest(target),
            "expected_subject": args.expected_subject,
            "namespace": receipt["namespace"],
            "preserved_namespaces": preserved,
        }
        fd = _private_regular(args.kubeconfig)
        installer = Installer(args.history, header)
        remote = Kubernetes(
            fd, target, args.expected_subject, receipt["namespace"], preserved, args.history
        )
        value = (
            installer.job_terminal(args.phase, documents, remote, args.job_terminal_image_id)
            if args.job_terminal_image_id
            else installer.phase(args.phase, documents, remote)
        )
        print(json.dumps(value, sort_keys=True))
    except Exception as error:
        message = str(error)
        code = (
            message
            if isinstance(error, ValueError)
            and message.startswith("FreshInstall")
            and message.isascii()
            and message.isalnum()
            and len(message) <= 80
            else "FreshInstallRejected"
        )
        print(
            json.dumps(
                {
                    "error": code,
                    "phase": args.phase,
                    "automatic_create_retry_or_cleanup": False,
                }
            )
        )
        raise SystemExit(1) from None
    finally:
        if installer is not None:
            installer.close()
        if fd is not None:
            os.close(fd)


if __name__ == "__main__":
    main()
