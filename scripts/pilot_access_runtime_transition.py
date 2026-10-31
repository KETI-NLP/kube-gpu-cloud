"""Image-only CAS transition descended from accepted API reader supply history.

No key/token/Secret creation, DB migration, activation or accounting. Parent
history remains unchanged. Reuse Installer, exact intents, current permissions,
the shared role projection and Ready checks; never rebase an uncertain CAS.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import rotate_pilot_access_supply as generation  # noqa: E402
from scripts import run_pilot_access_supply as supply  # noqa: E402
from scripts import update_release_pilot_runtime as runtime  # noqa: E402
from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402
from scripts.install_release_pilot_bundle import Installer, accepted  # noqa: E402
from scripts.run_release_pilot_credential_operator import (  # noqa: E402
    KubectlGuard,
    _directory,
    _fsync_directory,
    _intent,
    _lock,
)
from scripts.update_release_pilot_secret import check, command, decoded  # noqa: E402

CONTRACT = generation.RUNTIME_CONTRACT
READY_KEY = "runtime-ready"


def _same(a, b):
    return canonical(a) == canonical(b)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _original(old, name):
    return old["deployments"][name]["desired" if name == supply.API else "original"]


def _views(old, image, image_id, release, manifest_sha):
    check(release == "v0.829", "RuntimeTransitionReleaseInvalid")
    check(
        isinstance(image, str)
        and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9./:_-]{0,255}", image)
        and isinstance(image_id, str)
        and re.fullmatch(r"sha256:[a-f0-9]{64}", image_id),
        "RuntimeTransitionImageInvalid",
    )
    originals, rows = {}, {}
    for name in runtime.DEPLOYMENTS:
        original = copy.deepcopy(_original(old, name))
        images = {row[2] for row in runtime._image_rows(original)}
        check(len(images) == 1 and image not in images, "RuntimeTransitionImageInvalid")
        uid = old["deployments"][name]["uid"]
        request, _ = runtime.prepare_deployment(
            dict(
                apiVersion="apps/v1",
                kind="Deployment",
                metadata=dict(
                    name=name,
                    namespace=old["target"]["namespace"],
                    uid=uid,
                    resourceVersion="prepared",
                ),
                spec=original,
            ),
            namespace=old["target"]["namespace"],
            name=name,
            deployment_uid=uid,
            expected_current_image=next(iter(images)),
            desired_image=image,
            desired_image_id=image_id,
            release=release,
            manifest_sha256=manifest_sha,
            isolate_runtime_database_role=True,
        )
        originals[name] = dict(uid=uid, spec=original)
        rows[name] = dict(
            uid=uid,
            **{"original": original, "desired": request["spec"]}
            if name == supply.API
            else {"original": request["spec"]},
        )
    return originals, rows


def build(old, expected_secret, pin, source, deployments, manifest_raw, image, image_id, release):
    check(
        source.get("metadata", {}).get("uid") == old["target"]["secret_uid"]
        and digest(source["data"]) == old["source_data_sha256"]
        and supply._unique_json(
            decoded(source["data"], "config.json"), "RuntimeTransitionConfigInvalid"
        ).get("schema_version")
        == SCHEMA_VERSION,
        "RuntimeTransitionSourceChanged",
    )
    manifest = runtime._manifest(manifest_raw)
    del manifest
    manifest_sha = _sha(manifest_raw)
    request, _ = runtime.prepare_secret(
        source,
        manifest_raw,
        namespace=old["target"]["namespace"],
        secret_uid=old["target"]["secret_uid"],
        expected_current_release_sha256=_sha(decoded(source["data"], "release.json")),
    )
    originals, rows = _views(old, image, image_id, release, manifest_sha)
    check(len(deployments) == 4, "RuntimeTransitionDeploymentsInvalid")
    found = {}
    for dep in deployments:
        name = dep.get("metadata", {}).get("name")
        check(name in originals and name not in found, "RuntimeTransitionDeploymentsInvalid")
        check(
            dep["metadata"].get("uid") == originals[name]["uid"]
            and _same(dep.get("spec"), originals[name]["spec"])
            and not dep["metadata"].get("deletionTimestamp"),
            "RuntimeTransitionDeploymentChanged",
        )
        found[name] = True
    check(expected_secret.get("immutable") is True, "RuntimeTransitionReaderInvalid")
    value = dict(
        contract=CONTRACT,
        target=old["target"] | dict(runtime_image_id=image_id),
        previous=copy.deepcopy(pin),
        manifest_raw=manifest_raw.decode(),
        image=image,
        release=release,
        original_source_data_sha256=old["source_data_sha256"],
        original_release_sha256=_sha(decoded(source["data"], "release.json")),
        source_data_sha256=digest(request["data"]),
        source_nonrelease_sha256=runtime.non_release_material_sha256(source),
        original_deployments=originals,
        deployments=rows,
        input_summary=copy.deepcopy(old["input_summary"]),
    )
    check(
        value["source_data_sha256"] != value["original_source_data_sha256"],
        "RuntimeTransitionSameRelease",
    )
    value["plan_sha256"] = digest(value)
    return value


def _parent(value, *, ancestors=()):
    pin = value["previous"]
    old, secret, actual = generation.previous(
        pin["plan_file"], pin["plan_sha256"], _ancestors=ancestors
    )
    check(_same(actual, pin), "RuntimeTransitionParentChanged")
    originals, rows = _views(
        old,
        value["image"],
        value["target"]["runtime_image_id"],
        value["release"],
        _sha(value["manifest_raw"].encode()),
    )
    runtime._manifest(value["manifest_raw"].encode())
    check(
        set(value)
        == {
            "contract",
            "target",
            "previous",
            "manifest_raw",
            "image",
            "release",
            "original_source_data_sha256",
            "original_release_sha256",
            "source_data_sha256",
            "source_nonrelease_sha256",
            "original_deployments",
            "deployments",
            "input_summary",
            "plan_sha256",
        }
        and _same(
            value["target"],
            old["target"] | dict(runtime_image_id=value["target"]["runtime_image_id"]),
        )
        and _same(value["original_deployments"], originals)
        and _same(value["deployments"], rows)
        and _same(value["input_summary"], old["input_summary"])
        and value["original_source_data_sha256"] == old["source_data_sha256"],
        "RuntimeTransitionPlanChanged",
    )
    for key in ("original_release_sha256", "source_data_sha256", "source_nonrelease_sha256"):
        check(
            isinstance(value[key], str) and re.fullmatch(r"[a-f0-9]{64}", value[key]),
            "RuntimeTransitionPlanChanged",
        )
    return old, secret


def _entries(value):
    ns = value["target"]["namespace"]
    return [
        ("secret", ["Secret", ns, runtime.SECRET], value["source_data_sha256"]),
        *[
            (name, ["Deployment", ns, name], digest(_original(value, name)))
            for name in runtime.DEPLOYMENTS
        ],
    ]


def _done(history, key, sha):
    rows = history.rows("PhaseComplete", key)
    if rows:
        check(
            rows == [dict(type="PhaseComplete", phase="runtime-cas", key=key, desired_sha256=sha)],
            "RuntimeTransitionHistoryChanged",
        )
    return rows


def _intent_checked(history, value, step, key, sha):
    path = history.directory / ("intent-runtime-" + step + ".json")
    events = history.rows("ReplaceIntent", key)
    if not path.exists():
        check(not events, "RuntimeTransitionIntentMissing")
        return None
    intent = supply.load(path)
    body = intent.get("body", {})
    check(
        set(body) == {"uid", "resource_version", "request_sha256", "desired_sha256"}
        and body["uid"]
        == (
            value["target"]["secret_uid"] if step == "secret" else value["deployments"][step]["uid"]
        )
        and body["desired_sha256"] == sha
        and isinstance(body["resource_version"], str)
        and body["resource_version"]
        and isinstance(body["request_sha256"], str)
        and re.fullmatch(r"[a-f0-9]{64}", body["request_sha256"]),
        "RuntimeTransitionIntentChanged",
    )
    expected = dict(
        contract=CONTRACT,
        operator_plan_sha256=value["plan_sha256"],
        step="runtime-" + step,
        body=body,
    )
    check(
        _same(intent, expected)
        and events in ([], [dict(type="ReplaceIntent", key=key, intent_sha256=digest(intent))]),
        "RuntimeTransitionIntentChanged",
    )
    return intent


class Guard(KubectlGuard):
    action: str

    def current(self):
        runtime._current_target(self.base, SimpleNamespace(**self.target), runner=self._run)
        ns = self.target["namespace"]
        old, secret = _parent(self.value)
        pin = self.value["previous"]
        actual = self.get(f"/api/v1/namespaces/{ns}/secrets/{old['secret']['metadata']['name']}")
        check(
            actual.get("metadata", {}).get("uid") == pin["secret_uid"] and accepted(actual, secret),
            "RuntimeTransitionReaderChanged",
        )
        permissions = [
            ("get", f"secret/{runtime.SECRET}"),
            ("get", f"secret/{old['secret']['metadata']['name']}"),
        ]
        permissions += [("get", "deployment.apps/" + n) for n in runtime.DEPLOYMENTS]
        if self.action in {"apply", "dry-run"}:
            permissions += [
                ("update", f"secret/{runtime.SECRET}"),
                *[("update", "deployment.apps/" + n) for n in runtime.DEPLOYMENTS],
            ]
        if self.action in {"apply", "verify"}:
            permissions += [("list", "pods"), ("get", "replicasets.apps")]
        for verb, resource in permissions:
            check(
                command([*self.base, "auth", "can-i", verb, resource, "-n", ns], runner=self._run)
                == b"yes\n",
                "RuntimeTransitionAccessDenied",
            )

    def state(self, history):
        self.current()
        value = self.value
        ns = self.target["namespace"]
        source = self.get(f"/api/v1/namespaces/{ns}/secrets/{runtime.SECRET}")
        request, _ = runtime.prepare_secret(
            source,
            value["manifest_raw"].encode(),
            namespace=ns,
            secret_uid=self.target["secret_uid"],
            expected_current_release_sha256=value["original_release_sha256"],
        )
        check(
            runtime.non_release_material_sha256(source) == value["source_nonrelease_sha256"]
            and digest(request["data"]) == value["source_data_sha256"],
            "RuntimeTransitionSourceChanged",
        )
        values = {
            "secret": (source, request, digest(source["data"]) == value["source_data_sha256"])
        }
        if not values["secret"][2]:
            check(
                digest(source["data"]) == value["original_source_data_sha256"],
                "RuntimeTransitionSourceChanged",
            )
        for name in runtime.DEPLOYMENTS:
            current = self.get(f"/apis/apps/v1/namespaces/{ns}/deployments/{name}")
            row = value["original_deployments"][name]
            desired = _original(value, name)
            check(
                current.get("metadata", {}).get("uid") == row["uid"]
                and not current["metadata"].get("deletionTimestamp"),
                "RuntimeTransitionDeploymentChanged",
            )
            state = _same(current.get("spec"), desired)
            check(
                state or _same(current.get("spec"), row["spec"]),
                "RuntimeTransitionDeploymentChanged",
            )
            request, _ = runtime.prepare_deployment(
                current,
                namespace=ns,
                name=name,
                deployment_uid=row["uid"],
                expected_current_image=runtime._image_rows(row["spec"])[0][2],
                desired_image=value["image"],
                desired_image_id=self.target["runtime_image_id"],
                release=value["release"],
                manifest_sha256=_sha(value["manifest_raw"].encode()),
                isolate_runtime_database_role=True,
            )
            values[name] = current, request, state
        original_seen = False
        for step, key, sha in _entries(value):
            intent = _intent_checked(history, value, step, key, sha)
            done = _done(history, key, sha)
            desired = values[step][2]
            check(not done or desired, "RuntimeTransitionCompletedDrift")
            if desired:
                check(
                    not original_seen and intent and history.rows("ReplaceIntent", key),
                    "RuntimeTransitionForeignDesired",
                )
            else:
                original_seen = True
        return values


def _receipt(value, receipt):
    check(
        set(receipt)
        == {
            "contract",
            "plan_sha256",
            "deployments",
            "reader_secret_uid",
            "source_data_sha256",
            "image_id",
            "physical_GPU_or_accounting_authority",
        }
        and receipt.get("contract") == CONTRACT
        and receipt.get("plan_sha256") == value["plan_sha256"]
        and receipt.get("image_id") == value["target"]["runtime_image_id"]
        and receipt.get("reader_secret_uid") == value["previous"]["secret_uid"]
        and receipt.get("source_data_sha256") == value["source_data_sha256"]
        and receipt.get("physical_GPU_or_accounting_authority") is False
        and set(receipt.get("deployments", {})) == set(runtime.DEPLOYMENTS),
        "RuntimeTransitionReceiptChanged",
    )
    for name, row in receipt["deployments"].items():
        spec = _original(value, name)["template"]["spec"]
        check(
            set(row)
            == {
                "deployment_uid",
                "replicaset_uid",
                "pod_uid",
                "container_count",
                "init_container_count",
                "restart_count",
                "image_id",
            }
            and row["deployment_uid"] == value["deployments"][name]["uid"]
            and row["image_id"] == value["target"]["runtime_image_id"]
            and type(row["restart_count"]) is int
            and row["restart_count"] == 0
            and all(
                type(row[k]) is int and row[k] == len(spec.get(f, []))
                for k, f in (
                    ("container_count", "containers"),
                    ("init_container_count", "initContainers"),
                )
            ),
            "RuntimeTransitionReceiptChanged",
        )
        UUID(row["pod_uid"])
        UUID(row["replicaset_uid"])


def _ready(api, history, value):
    check(all(v[2] for v in api.state(history).values()), "RuntimeTransitionNotApplied")
    rows = {}
    for name, row in value["deployments"].items():
        evidence = runtime._ready_evidence(
            api.base,
            value["target"]["namespace"],
            name,
            row["uid"],
            value["image"],
            value["target"]["runtime_image_id"],
            value["release"],
            _sha(value["manifest_raw"].encode()),
            value["target"]["node"],
            runner=api._run,
            expected_spec_sha256=digest(_original(value, name)),
        )
        if evidence is None:
            return False
        rows[name] = evidence
    api.state(history)
    key = ["Release", value["target"]["namespace"], READY_KEY]
    prior = history.rows("PhaseComplete", key)
    path = history.directory / "runtime-ready.private.json"
    if path.exists():
        receipt = supply.load(path)
        _receipt(value, receipt)
    else:
        check(not prior, "RuntimeTransitionReceiptChanged")
        receipt = dict(
            contract=CONTRACT,
            plan_sha256=value["plan_sha256"],
            deployments=rows,
            reader_secret_uid=value["previous"]["secret_uid"],
            source_data_sha256=value["source_data_sha256"],
            image_id=value["target"]["runtime_image_id"],
            physical_GPU_or_accounting_authority=False,
        )
        _receipt(value, receipt)
        supply._write_new(path, canonical(receipt), 0o600)
    _fsync_directory(history.directory)
    event = dict(
        type="PhaseComplete", key=key, phase="runtime-ready", receipt_sha256=digest(receipt)
    )
    check(not prior or prior == [event], "RuntimeTransitionReceiptChanged")
    if not prior:
        history.record(event)
    return True


def execute(api, history, value, action):
    values = api.state(history)
    writes = 0
    if action == "dry-run":
        check(not any(row[2] for row in values.values()), "RuntimeTransitionAlreadyApplied")
    if action in {"dry-run", "apply"}:
        for step, key, sha in _entries(value):
            current, request, desired = api.state(history)[step]
            if action == "dry-run":
                runtime._replace(
                    api.base,
                    request,
                    ("secret/" if step == "secret" else "deployment.apps/") + key[-1],
                    dry_run=True,
                    runner=api._run,
                )
                continue
            intent = _intent_checked(history, value, step, key, sha)
            if not desired:
                body = dict(
                    uid=current["metadata"]["uid"],
                    resource_version=current["metadata"]["resourceVersion"],
                    request_sha256=digest(request),
                    desired_sha256=sha,
                )
                if intent:
                    check(_same(intent["body"], body), "RuntimeTransitionCASVersionChanged")
                intent = _intent(
                    history.directory, value, "runtime-" + step, body, contract=CONTRACT
                )
                event = dict(type="ReplaceIntent", key=key, intent_sha256=digest(intent))
                if not history.rows("ReplaceIntent", key):
                    history.record(event)
                # All four Deployment and source states plus current permission
                # are checked again after the durable boundary, before effect.
                check(
                    _same(api.state(history)[step][1], request),
                    "RuntimeTransitionCASVersionChanged",
                )
                runtime._replace(
                    api.base,
                    request,
                    ("secret/" if step == "secret" else "deployment.apps/") + key[-1],
                    dry_run=False,
                    runner=api._run,
                )
                writes += 1
            check(api.state(history)[step][2], "RuntimeTransitionOutcomeUnknown")
            if not _done(history, key, sha):
                history.record(
                    dict(type="PhaseComplete", phase="runtime-cas", key=key, desired_sha256=sha)
                )
    if action == "verify" and all(row[2] for row in values.values()):
        for _, key, sha in _entries(value):
            if not _done(history, key, sha):
                history.record(
                    dict(type="PhaseComplete", phase="runtime-cas", key=key, desired_sha256=sha)
                )
    ready = _ready(api, history, value) if action in {"apply", "verify"} else False
    return dict(
        contract=CONTRACT,
        plan_sha256=value["plan_sha256"],
        event_head=history.head,
        runtime_ready=ready,
        accepted=ready,
        parent_and_reader_secret_preserved=True,
        cluster_mutation_performed=writes > 0,
        CAS_replaces=writes,
        physical_GPU_or_accounting_authority=False,
    )


def completed(path, value, *, _ancestors):
    old, secret = _parent(value, ancestors=_ancestors)
    directory = _directory(Path(path).parent)
    read_private(directory / "install-history.sqlite", maximum=16 * supply.MAX_PRIVATE)
    fd, _ = private_fd(directory / "install.lock", maximum=0, nonempty=False)
    os.close(fd)
    history = Installer(directory, dict(contract=CONTRACT, plan_sha256=value["plan_sha256"]))
    try:
        entries = _entries(value)
        check(
            Counter(e["type"] for e in history.events)
            == dict(Session=1, ReplaceIntent=5, PhaseComplete=6),
            "RuntimeTransitionPreviousIncomplete",
        )
        check(
            [e["type"] for e in history.events]
            == [
                "Session",
                *[kind for _ in entries for kind in ("ReplaceIntent", "PhaseComplete")],
                "PhaseComplete",
            ],
            "RuntimeTransitionHistoryChanged",
        )
        for index, (step, key, sha) in enumerate(entries):
            check(
                _intent_checked(history, value, step, key, sha)
                and _done(history, key, sha)
                and history.events[1 + 2 * index]["key"]
                == history.events[2 + 2 * index]["key"]
                == key,
                "RuntimeTransitionPreviousIncomplete",
            )
        receipt = supply.load(directory / "runtime-ready.private.json")
        _receipt(value, receipt)
        key = ["Release", value["target"]["namespace"], READY_KEY]
        check(
            history.rows("PhaseComplete", key)
            == [
                dict(
                    type="PhaseComplete",
                    key=key,
                    phase="runtime-ready",
                    receipt_sha256=digest(receipt),
                )
            ],
            "RuntimeTransitionReceiptChanged",
        )
        # Inherit private access bytes only in memory, never a Created event.
        return (
            value | dict(secret=copy.deepcopy(old["secret"])),
            secret,
            dict(
                plan_file=str(path),
                plan_sha256=value["plan_sha256"],
                event_head=history.head,
                secret_uid=value["previous"]["secret_uid"],
            ),
        )
    finally:
        history.close()


def run(args, *, runner=subprocess.run):
    check(
        args.action in {"prepare-live", "inspect", "dry-run", "apply", "verify"},
        "RuntimeTransitionActionInvalid",
    )
    if args.action == "prepare-live":
        old, secret, pin = generation.previous(args.previous_plan, args.previous_sha256)
        with _lock(_directory(Path(args.previous_plan).parent)):
            check(
                generation.previous(args.previous_plan, args.previous_sha256)[2] == pin,
                "RuntimeTransitionParentChanged",
            )

            # Reuse the existing identity/descriptor guard; no output of Secret bytes.
            class PrepareGuard(supply.AccessGuard):
                @property
                def secret_name(self):
                    return old["secret"]["metadata"]["name"]

            with PrepareGuard(args.kubeconfig, dict(target=old["target"]), runner=runner) as api:
                api.action = "inspect"

                def read():
                    api.current()
                    ns = old["target"]["namespace"]
                    source = KubectlGuard.get(
                        api, f"/api/v1/namespaces/{ns}/secrets/{runtime.SECRET}"
                    )
                    actual = KubectlGuard.get(
                        api, f"/api/v1/namespaces/{ns}/secrets/{old['secret']['metadata']['name']}"
                    )
                    check(
                        actual.get("metadata", {}).get("uid") == pin["secret_uid"]
                        and accepted(actual, secret),
                        "RuntimeTransitionReaderChanged",
                    )
                    deps = [
                        KubectlGuard.get(api, f"/apis/apps/v1/namespaces/{ns}/deployments/{n}")
                        for n in runtime.DEPLOYMENTS
                    ]
                    raw = runtime._regular(Path(args.release_manifest))
                    result = build(
                        old, secret, pin, source, deps, raw, args.image, args.image_id, args.release
                    )
                    api.current()
                    return result

                value = read()
                check(_same(read(), value), "RuntimeTransitionInputChanged")
        output = Path(args.directory)
        check(
            output.is_absolute()
            and output.is_relative_to("/tmp")
            and ".." not in output.parts
            and output.parent.resolve(strict=True) == output.parent,
            "RuntimeTransitionDirectoryInvalid",
        )
        directory = supply._private_output_directory(output)
        supply._write_new(directory / "plan.private.json", canonical(value), 0o600)
        _fsync_directory(directory)
        return dict(
            contract=CONTRACT, plan_sha256=value["plan_sha256"], cluster_mutation_performed=False
        )
    value = generation.checked_plan(args.plan, args.expected_sha256)
    check(value["contract"] == CONTRACT, "RuntimeTransitionPlanChanged")
    directory = _directory(Path(args.plan).parent)
    check(
        Path(value["previous"]["plan_file"]).parent != directory, "RuntimeTransitionParentChanged"
    )
    with _lock(_directory(Path(value["previous"]["plan_file"]).parent)):
        _parent(value)
        history = Installer(directory, dict(contract=CONTRACT, plan_sha256=value["plan_sha256"]))
        try:
            with Guard(args.kubeconfig, value, runner=runner) as api:
                api.action = args.action
                return execute(api, history, value, args.action)
        finally:
            history.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare-live", "inspect", "dry-run", "apply", "verify"))
    parser.add_argument("--kubeconfig", required=True)
    for name in (
        "previous-plan",
        "previous-sha256",
        "directory",
        "release-manifest",
        "image",
        "image-id",
        "release",
        "plan",
        "expected-sha256",
    ):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    fields = (
        (
            "previous_plan",
            "previous_sha256",
            "directory",
            "release_manifest",
            "image",
            "image_id",
            "release",
        )
        if args.action == "prepare-live"
        else ("plan", "expected_sha256")
    )
    if any(not getattr(args, field) for field in fields):
        parser.error("explicit parent history and release inputs, or exact current plan required")
    try:
        result = run(args)
    except Exception as error:
        parser.error(type(error).__name__ + ": runtime transition failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
