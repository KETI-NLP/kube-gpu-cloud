"""Initial API-only access supply; never rotate credentials or activate authority.

Keep the shared Secret and all workers unchanged. Reuse the install CREATE
journal and durable CAS intent, supplying one immutable API-only Secret and
switching only the original API Deployment. No DB, RBAC or host writes.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import update_release_pilot_runtime as runtime  # noqa: E402
from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.install_release_pilot_bundle import Installer, accepted, object_key  # noqa: E402
from scripts.pilot_api_access_inputs import prepare  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _runtime_secret_projection,
    _write_new,
)
from scripts.run_release_pilot_credential_operator import (  # noqa: E402
    KubectlGuard,
    _deployment,
    _deployment_snapshots,
    _directory,
    _fsync_directory,
    _intent,
    _name,
)
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402
from scripts.update_release_pilot_secret import check, command, decoded  # noqa: E402

CONTRACT = "gpu-platform-pilot-initial-access-supply/v1"
API = "gpu-platform-api"
SECRET = "gpu-platform-api-access-inputs"
MAX_PRIVATE = 4 * 1024 * 1024
TARGET_KEYS = {
    "cluster_uid",
    "namespace",
    "namespace_uid",
    "node",
    "node_uid",
    "node_boot_id",
    "secret_uid",
    "expected_subject",
    "context",
    "runtime_image_id",
}
ACCESS_CONFIG = {"cluster_issuer", "reader_provider", "access_issuer", "gateway_tls"}
MERGE = (
    "import json,pathlib,sys; p=pathlib.Path('/runtime/config.json'); "
    "c=json.loads(p.read_bytes()); a=json.loads(pathlib.Path('/access/adapter-config.json').read_bytes()); "
    "(set(a) in ({'cluster_issuer','reader_provider','gateway_tls'}, "
    "{'cluster_issuer','reader_provider','gateway_tls','access_issuer'}) and not set(a)&set(c)) "
    "or sys.exit('AccessConfigInvalid'); "
    "c.update(a); p.write_text(json.dumps(c,sort_keys=True))"
)


def access_materializer(command):
    import shlex

    result = command[:]
    result[2] += (
        "; /usr/local/bin/python3.12 -c "
        + shlex.quote(MERGE)
        + "; for access_input in /access/access-*; do "
        'cp --no-preserve=mode "$access_input" /runtime/; done; chmod 0600 /runtime/access-*'
    )
    return result


def validate_target(target):
    """Reject malformed scope before any live read or output creation."""
    check(isinstance(target, dict) and set(target) == TARGET_KEYS, "AccessSupplyTargetInvalid")
    for key in ("cluster_uid", "namespace_uid", "node_uid", "node_boot_id", "secret_uid"):
        check(str(UUID(target[key])) == target[key], "AccessSupplyTargetInvalid")
    check(
        _name(target["namespace"])
        and _name(target["node"])
        and all(
            isinstance(target[k], str)
            and 0 < len(target[k]) <= 256
            and all(32 < ord(c) < 127 for c in target[k])
            for k in ("context", "expected_subject")
        )
        and isinstance(target["runtime_image_id"], str)
        and len(target["runtime_image_id"]) == 71
        and target["runtime_image_id"].startswith("sha256:")
        and set(target["runtime_image_id"][7:]) <= set("0123456789abcdef"),
        "AccessSupplyTargetInvalid",
    )


def prepare_plan(source, deployments, target, access_inputs):
    """Offline declared pins only; API admission/central activation remain separate."""
    validate_target(target)
    meta = source.get("metadata", {})
    check(
        source.get("apiVersion") == "v1"
        and source.get("kind") == "Secret"
        and source.get("type") == "Opaque"
        and meta.get("name") == runtime.SECRET
        and meta.get("namespace") == target["namespace"]
        and meta.get("uid") == target["secret_uid"]
        and isinstance(meta.get("resourceVersion"), str)
        and meta["resourceVersion"]
        and not meta.get("deletionTimestamp")
        and isinstance(source.get("data"), dict),
        "AccessSupplySourceChanged",
    )
    config = _unique_json(decoded(source["data"], "config.json"), "AccessSupplyConfigInvalid")
    check(
        config.get("contract") == "gpu-platform-pilot-deployment/v1"
        and config.get("profile") == "pilot"
        and config.get("schema_version") == 64
        and not ACCESS_CONFIG.intersection(config)
        and not any(k.startswith("access-") for k in source["data"])
        and config.get("api_tls", {}).get("listen_port") == 8443
        and config["api_tls"]["certificate_sha256"]
        == hashlib.sha256(decoded(source["data"], "api.crt")).hexdigest(),
        "AccessSupplyInitialCurrent064Required",
    )
    additions, files, summary = prepare(
        access_inputs,
        f"https://gpu-platform-api.{target['namespace']}.svc.cluster.local:8443",
        cluster_uid=target["cluster_uid"],
    )
    check(summary is not None, "AccessSupplyInputsRequired")
    # Keep DB/TLS/release input live on the original shared source. The new
    # immutable Secret holds access files and an access-only config fragment.
    data = {name: base64.b64encode(raw).decode() for name, raw in files.items()}
    data["adapter-config.json"] = base64.b64encode(canonical(additions)).decode()
    rows = {}
    check(isinstance(deployments, list) and len(deployments) == 4, "AccessSupplyDeploymentsInvalid")
    for current in deployments:
        name = current.get("metadata", {}).get("name")
        metadata = _deployment(current, name, target["namespace"])
        check(
            name not in rows and current["spec"].get("replicas") == 1,
            "AccessSupplyDeploymentsInvalid",
        )
        original = copy.deepcopy(current["spec"])
        check(
            original.get("strategy", {}).get("type") == "Recreate", "AccessSupplyRecreateRequired"
        )
        row = dict(uid=metadata["uid"], original=original)
        if name == API:
            normalized = runtime._database_role_projection(original, name)
            check(len({r[2] for r in runtime._image_rows(original)}) == 1, "AccessSupplyImageDrift")
            manifest_sha = hashlib.sha256(decoded(source["data"], "release.json")).hexdigest()
            check(
                config.get("release", {}).get("manifest_sha256") == manifest_sha,
                "AccessSupplyReleaseChanged",
            )
            marker = "gpu-platform.dev/release-manifest-sha256"
            check(
                original["template"].get("metadata", {}).get("annotations", {}).get(marker)
                in (None, manifest_sha),
                "AccessSupplyReleaseChanged",
            )
            desired = copy.deepcopy(original)
            desired["template"].setdefault("metadata", {}).setdefault("annotations", {})[marker] = (
                manifest_sha
            )
            pod = desired["template"]["spec"]
            pod["initContainers"][0]["command"] = access_materializer(normalized["command"])
            next(v for v in pod["volumes"] if v["name"] == "private-inputs")["secret"] = (
                _runtime_secret_projection(runtime.SECRET, "api")
            )
            check(
                not any(v.get("name") == "api-access-inputs" for v in pod["volumes"]),
                "AccessSupplyVolumeChanged",
            )
            pod["volumes"].append(
                dict(
                    name="api-access-inputs",
                    secret=dict(
                        secretName=SECRET,
                        defaultMode=0o440,
                        items=[dict(key=k, path=k) for k in sorted(data)],
                    ),
                )
            )
            pod["initContainers"][0]["volumeMounts"].append(
                dict(
                    name="api-access-inputs",
                    mountPath="/access",
                    readOnly=True,
                )
            )
            row["desired"] = desired
        rows[name] = row
    check(set(rows) == set(runtime.DEPLOYMENTS), "AccessSupplyDeploymentsInvalid")
    value = dict(
        contract=CONTRACT,
        target=copy.deepcopy(target),
        source_data_sha256=digest(source["data"]),
        deployments=rows,
        input_summary=summary,
        secret=dict(
            apiVersion="v1",
            kind="Secret",
            type="Opaque",
            immutable=True,
            metadata=dict(name=SECRET, namespace=target["namespace"]),
            data=data,
        ),
    )
    value["plan_sha256"] = digest(value)
    return value


def snapshots(value):
    return [
        dict(
            apiVersion="apps/v1",
            kind="Deployment",
            metadata=dict(
                name=name,
                namespace=value["target"]["namespace"],
                uid=row["uid"],
                resourceVersion="prepared",
            ),
            spec=row["original"],
        )
        for name, row in value["deployments"].items()
    ]


class AccessGuard(KubectlGuard):
    """Existing pinned-descriptor kubectl guard, without DB or worker write access."""

    access_inputs: str
    action: str

    @property
    def secret_name(self):
        return SECRET

    def expected_plan(self, source):
        return prepare_plan(source, snapshots(self.value), self.target, self.access_inputs)

    def current(self):
        runtime._current_target(self.base, SimpleNamespace(**self.target), runner=self._run)
        permissions = [
            ("get", f"secret/{runtime.SECRET}"),
            ("get", f"secret/{self.secret_name}"),
            *(("get", f"deployment.apps/{name}") for name in runtime.DEPLOYMENTS),
        ]
        if self.action == "apply":
            permissions += [("create", "secrets"), ("update", f"deployment.apps/{API}")]
        if self.action == "verify":
            permissions += [("list", "pods"), ("get", "replicasets.apps")]
        for verb, resource in permissions:
            check(
                command(
                    [*self.base, "auth", "can-i", verb, resource, "-n", self.target["namespace"]],
                    runner=self._run,
                )
                == b"yes\n",
                "AccessSupplyCurrentAccessDenied",
            )

    def state(self):
        source = super().get(
            f"/api/v1/namespaces/{self.target['namespace']}/secrets/{runtime.SECRET}"
        )
        check(
            digest(source["data"]) == self.value["source_data_sha256"], "AccessSupplySourceChanged"
        )
        check(
            self.expected_plan(source) == self.value,
            "AccessSupplyInputChanged",
        )
        result = {}
        for name, row in self.value["deployments"].items():
            current = super().get(
                f"/apis/apps/v1/namespaces/{self.target['namespace']}/deployments/{name}"
            )
            _deployment(current, name, self.target["namespace"], row["uid"])
            choices = [s for s in ("original", "desired") if s in row and current["spec"] == row[s]]
            check(len(choices) == 1, "AccessSupplyDeploymentDrift")
            result[name] = current, choices[0]
        return result

    def guard(self, events):
        self.current()
        self.state()
        pins = [
            e
            for e in events
            if e["type"] == "Created" and e["key"] == object_key(self.value["secret"])
        ]
        if pins:
            current = self.get(object_key(self.value["secret"]))
            check(
                len(pins) == 1
                and current
                and current["metadata"]["uid"] == pins[0]["uid"]
                and accepted(current, self.value["secret"]),
                "AccessSupplySecretChanged",
            )

    def authorize(self, key):
        check(
            key == ["Secret", self.target["namespace"], self.secret_name],
            "AccessSupplyResourceInvalid",
        )
        self.current()

    def get(self, key):
        self.authorize(key)
        raw = command(
            [
                *self.base,
                "get",
                "secret",
                self.secret_name,
                "-n",
                self.target["namespace"],
                "--ignore-not-found",
                "-o",
                "json",
            ],
            runner=self._run,
        )
        return _unique_json(raw, "AccessSupplyResponseInvalid") if raw.strip() else None

    def dry_run(self, desired):
        self.guard([])
        raw = command(
            [
                *self.base,
                "create",
                "--dry-run=server",
                "--validate=strict",
                "-o",
                "json",
                "-f",
                "-",
            ],
            body=canonical(desired),
            runner=self._run,
        )
        return _unique_json(raw, "AccessSupplyResponseInvalid")

    def create(self, desired):
        self.guard([])
        raw = command(
            [*self.base, "create", "--validate=strict", "-o", "json", "-f", "-"],
            body=canonical(desired),
            runner=self._run,
        )
        return _unique_json(raw, "AccessSupplyResponseInvalid")


def execute(api, history, value, *, action):
    check(action in {"inspect", "apply", "verify"}, "AccessSupplyActionInvalid")
    api.guard(history.events)
    current, state = api.state()[API]
    intent_path = history.directory / "intent-api-access.json"
    intent_key = ["Deployment", value["target"]["namespace"], API]
    complete = history.rows("PhaseComplete", ["Deployment", value["target"]["namespace"], API])
    if state == "desired":
        check(intent_path.exists(), "AccessSupplyForeignDesiredDeployment")
        intent = _unique_json(
            read_private(intent_path, maximum=MAX_PRIVATE), "AccessSupplyIntentInvalid"
        )
        check(
            intent["body"]["uid"] == value["deployments"][API]["uid"]
            and intent["body"]["desired_spec_sha256"]
            == digest(value["deployments"][API]["desired"]),
            "AccessSupplyIntentChanged",
        )
        _intent(history.directory, value, "api-access", intent["body"], contract=value["contract"])
        check(
            history.rows("ReplaceIntent", intent_key)
            == [
                dict(
                    type="ReplaceIntent",
                    key=intent_key,
                    intent_sha256=digest(intent),
                )
            ],
            "AccessSupplyIntentChanged",
        )
    else:
        check(not complete, "AccessSupplyCompletedDeploymentChanged")
    if action == "inspect":
        return dict(
            contract=value["contract"],
            API_state=state,
            cluster_mutation_performed=False,
            source_and_workers_preserved=True,
            central_activation_performed=False,
        )
    if action == "apply":
        secret = history.create(value["secret"], api)
    else:
        key = object_key(value["secret"])
        done = history.rows("Created", key)
        secret = api.get(key)
        check(
            done
            and secret
            and done[0]["uid"] == secret["metadata"]["uid"]
            and accepted(secret, value["secret"]),
            "AccessSupplySecretNotAccepted",
        )
    if state == "original":
        check(action == "apply", "AccessSupplyAPINotSwitched")
        # CREATE may take time while the Deployment controller only updates
        # status. Refresh before the first durable CAS intent, not after one.
        current, refreshed_state = api.state()[API]
        check(refreshed_state == "original", "AccessSupplyForeignDesiredDeployment")
        # Keep the exact current UID/resourceVersion. A lost before-effect request
        # may only be explicitly retried at this same CAS version, never a new one.
        request = copy.deepcopy(current)
        request.pop("status", None)
        request["spec"] = copy.deepcopy(value["deployments"][API]["desired"])
        intent = _intent(
            history.directory,
            value,
            "api-access",
            dict(
                uid=current["metadata"]["uid"],
                resource_version=current["metadata"]["resourceVersion"],
                request_sha256=digest(request),
                desired_spec_sha256=digest(request["spec"]),
            ),
            contract=value["contract"],
        )
        event = dict(type="ReplaceIntent", key=intent_key, intent_sha256=digest(intent))
        previous = history.rows("ReplaceIntent", intent_key)
        check(not previous or previous == [event], "AccessSupplyIntentChanged")
        if not previous:
            history.record(event)
        api.guard(history.events)
        api.replace(request, f"deployment.apps/{API}")
    api.guard(history.events)
    check(api.state()[API][1] == "desired", "AccessSupplyReplaceOutcomeUnknown")
    if not complete and action == "apply":
        history.record(
            dict(
                type="PhaseComplete",
                phase="api-access-cas",
                key=["Deployment", value["target"]["namespace"], API],
                desired_spec_sha256=digest(value["deployments"][API]["desired"]),
            )
        )
    ready = None
    if action == "verify":
        original = value["deployments"][API]["original"]
        metadata = value["deployments"][API]["desired"]["template"]["metadata"]
        ready = runtime._ready_evidence(
            api.base,
            value["target"]["namespace"],
            API,
            value["deployments"][API]["uid"],
            runtime._image_rows(original)[0][2],
            value["target"]["runtime_image_id"],
            metadata["labels"]["gpu-platform.example/release"],
            metadata["annotations"]["gpu-platform.dev/release-manifest-sha256"],
            value["target"]["node"],
            runner=api._run,
            expected_spec_sha256=digest(value["deployments"][API]["desired"]),
        )
        check(ready is not None, "AccessSupplyRuntimeNotReady")
        api.guard(history.events)
    return dict(
        contract=value["contract"],
        API_state="desired",
        secret_uid=secret["metadata"]["uid"],
        event_head=history.head,
        source_and_workers_preserved=True,
        runtime_ready=ready is not None,
        central_activation_performed=False,
        physical_GPU_or_accounting_authority=False,
    )


def load(path):
    return _unique_json(read_private(path, maximum=MAX_PRIVATE), "AccessSupplyPrivateInputInvalid")


def prepare_live(kubeconfig, target, access_inputs, *, runner=subprocess.run):
    """Read originals in memory; never persist their DB/TLS/bootstrap bytes."""
    validate_target(target)
    with AccessGuard(kubeconfig, dict(target=target), runner=runner) as api:
        api.action = "inspect"

        def current_plan():
            api.current()
            ns = target["namespace"]
            source = KubectlGuard.get(api, f"/api/v1/namespaces/{ns}/secrets/{runtime.SECRET}")
            rows = [
                KubectlGuard.get(api, f"/apis/apps/v1/namespaces/{ns}/deployments/{name}")
                for name in runtime.DEPLOYMENTS
            ]
            value = prepare_plan(source, rows, target, access_inputs)
            api.current()
            return value

        value = current_plan()
        check(current_plan() == value, "AccessSupplyInputChanged")
        return value


def run(args, *, runner=subprocess.run):
    if args.action in {"prepare", "prepare-live"}:
        target = load(args.target)
        value = (
            prepare_live(args.kubeconfig, target, args.access_inputs, runner=runner)
            if args.action == "prepare-live"
            else prepare_plan(
                load(args.source_secret),
                _deployment_snapshots(load(args.deployments)),
                target,
                args.access_inputs,
            )
        )
        check(load(args.target) == target, "AccessSupplyTargetChanged")
        output = Path(args.directory)
        check(
            output.is_absolute()
            and output.is_relative_to(Path("/tmp"))
            and ".." not in output.parts
            and output.parent.resolve(strict=True) == output.parent,
            "AccessSupplyDirectoryInvalid",
        )
        directory = _private_output_directory(output)
        _write_new(directory / "plan.private.json", canonical(value), 0o600)
        _fsync_directory(directory)
        return dict(
            contract=CONTRACT, plan_sha256=value["plan_sha256"], cluster_mutation_performed=False
        )
    value = load(args.plan)
    check(
        value.get("contract") == CONTRACT
        and value.get("plan_sha256")
        == args.expected_sha256
        == digest({k: v for k, v in value.items() if k != "plan_sha256"}),
        "AccessSupplyPlanChanged",
    )
    directory = _directory(Path(args.plan).parent)
    history = Installer(directory, dict(contract=CONTRACT, plan_sha256=value["plan_sha256"]))
    try:
        with AccessGuard(args.kubeconfig, value, runner=runner) as api:
            api.access_inputs = args.access_inputs
            api.action = args.action
            return execute(api, history, value, action=args.action)
    finally:
        history.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "prepare-live", "inspect", "apply", "verify"))
    parser.add_argument("--access-inputs", required=True)
    for name in (
        "source-secret",
        "deployments",
        "target",
        "directory",
        "plan",
        "expected-sha256",
        "kubeconfig",
    ):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    required = (
        ("source_secret", "deployments", "target", "directory")
        if args.action == "prepare"
        else ("target", "directory", "kubeconfig")
        if args.action == "prepare-live"
        else ("plan", "expected_sha256", "kubeconfig")
    )
    if any(not getattr(args, name) for name in required):
        parser.error("explicit private inputs and pinned scope required")
    try:
        result = run(args)
    except Exception as error:
        parser.error(type(error).__name__ + ": initial API access supply failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
