"""Rotate only a dedicated reader token/epoch through a new immutable Secret.

Keep the previous Secret, issuer key, API identity, workers and shared inputs.
Reuse the original CREATE/CAS journal; central verification/activation stays an
explicit product API operation. This is not physical or accounting authority.
"""

from __future__ import annotations

import argparse
import base64
import copy
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts import run_pilot_access_supply as supply  # noqa: E402
from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402
from scripts.install_release_pilot_bundle import Installer, accepted, object_key  # noqa: E402
from scripts.pilot_api_access_inputs import prepare  # noqa: E402
from scripts.run_release_pilot_credential_operator import (  # noqa: E402
    KubectlGuard,
    _deployment,
    _directory,
    _fsync_directory,
    _lock,
)
from scripts.update_release_pilot_secret import check  # noqa: E402

CONTRACT = "gpu-platform-pilot-reader-generation/v1"
RUNTIME_CONTRACT = "gpu-platform-pilot-access-runtime-transition/v1"


def checked_plan(path, expected):
    value = supply.load(path)
    check(
        value.get("contract") in {supply.CONTRACT, CONTRACT, RUNTIME_CONTRACT}
        and value.get("plan_sha256")
        == expected
        == digest({k: v for k, v in value.items() if k != "plan_sha256"}),
        "ReaderGenerationPlanChanged",
    )
    supply.validate_target(value["target"])
    return value


def previous(path, expected, *, _ancestors=()):
    """Require the original completed journal; never manufacture a parent session."""
    path = Path(path)
    check(path.name == "plan.private.json", "ReaderGenerationPreviousInvalid")
    directory = _directory(path.parent)
    value = checked_plan(path, expected)
    check(
        len(_ancestors) < 16 and expected not in _ancestors,
        "ReaderGenerationPreviousDepth",
    )
    if value["contract"] == RUNTIME_CONTRACT:
        from scripts.pilot_access_runtime_transition import completed

        return completed(path, value, _ancestors=(*_ancestors, expected))
    read_private(directory / "install-history.sqlite", maximum=16 * supply.MAX_PRIVATE)
    lock_fd, _ = private_fd(directory / "install.lock", maximum=0, nonempty=False)
    os.close(lock_fd)
    history = Installer(
        directory, dict(contract=value["contract"], plan_sha256=value["plan_sha256"])
    )
    try:
        check(
            Counter(e["type"] for e in history.events)
            == dict(Session=1, CreateIntent=1, Created=1, ReplaceIntent=1, PhaseComplete=1),
            "ReaderGenerationPreviousIncomplete",
        )
        key = object_key(value["secret"])
        created = history.rows("Created", key)
        intent = history.rows("CreateIntent", key)
        api_key = ["Deployment", value["target"]["namespace"], supply.API]
        done = history.rows("PhaseComplete", api_key)
        cas = supply.load(directory / "intent-api-access.json")
        check(
            created
            and intent
            and created[0]["body_sha256"] == intent[0]["body_sha256"] == digest(value["secret"])
            and done
            and done[0]["phase"] == "api-access-cas"
            and done[0]["desired_spec_sha256"]
            == digest(value["deployments"][supply.API]["desired"])
            and cas.get("contract") == value["contract"]
            and cas.get("operator_plan_sha256") == value["plan_sha256"]
            and cas.get("step") == "api-access"
            and cas["body"]["uid"] == value["deployments"][supply.API]["uid"]
            and cas["body"]["desired_spec_sha256"] == done[0]["desired_spec_sha256"]
            and history.rows("ReplaceIntent", api_key)
            == [dict(type="ReplaceIntent", key=api_key, intent_sha256=digest(cas))],
            "ReaderGenerationPreviousIncomplete",
        )
        desired = copy.deepcopy(value["secret"])
        desired["metadata"].setdefault("annotations", {}).update(
            {
                "gpu-platform.dev/fresh-install-session": history.session,
                "gpu-platform.dev/fresh-install-body": digest(value["secret"]),
            }
        )
        pin = dict(
            plan_file=str(path),
            plan_sha256=expected,
            event_head=history.head,
            secret_uid=created[0]["uid"],
        )
        return value, desired, pin
    finally:
        history.close()


def build(old, old_secret, old_pin, source, deployments, access_inputs):
    target = old["target"]
    meta = source.get("metadata", {})
    check(
        source.get("apiVersion") == "v1"
        and source.get("kind") == "Secret"
        and source.get("type") == "Opaque"
        and meta.get("name") == supply.runtime.SECRET
        and meta.get("namespace") == target["namespace"]
        and meta.get("uid") == target["secret_uid"]
        and not meta.get("deletionTimestamp")
        and digest(source["data"]) == old["source_data_sha256"],
        "ReaderGenerationSourceChanged",
    )
    check(
        old_secret.get("metadata", {}).get("uid") == old_pin["secret_uid"]
        and old_secret.get("immutable") is True
        and accepted(old_secret, old["secret"]),
        "ReaderGenerationPreviousSecretChanged",
    )
    additions, files, summary = prepare(
        access_inputs,
        f"https://gpu-platform-api.{target['namespace']}.svc.cluster.local:8443",
        cluster_uid=target["cluster_uid"],
    )
    data = {name: base64.b64encode(raw).decode() for name, raw in files.items()}
    data["adapter-config.json"] = base64.b64encode(canonical(additions)).decode()
    before = old["secret"]["data"]
    check(
        set(data) == set(before)
        and all(
            data[k] == v
            for k, v in before.items()
            if k not in {"access-reader.json", "access-reader.token"}
        )
        and data["access-reader.token"] != before["access-reader.token"],
        "ReaderGenerationOnlyTokenEpochMayChange",
    )
    prior = supply._unique_json(
        base64.b64decode(before["access-reader.json"]), "ReaderGenerationInvalid"
    )
    current = supply._unique_json(files["access-reader.json"], "ReaderGenerationInvalid")
    check(
        current.get("contract") == prior.get("contract") == "restricted-serving-reader-v1"
        and current["epoch"] != prior["epoch"]
        and {k: v for k, v in current.items() if k != "epoch"}
        == {k: v for k, v in prior.items() if k != "epoch"},
        "ReaderGenerationOnlyTokenEpochMayChange",
    )
    name = "gpu-platform-api-access-" + digest(dict(previous=old["plan_sha256"], data=data))[:24]
    check(name != old["secret"]["metadata"]["name"], "ReaderGenerationNameConflict")
    rows = {}
    check(
        isinstance(deployments, list) and len(deployments) == 4,
        "ReaderGenerationDeploymentsInvalid",
    )
    for dep in deployments:
        key = dep.get("metadata", {}).get("name")
        check(key in old["deployments"] and key not in rows, "ReaderGenerationDeploymentsInvalid")
        prior_row = old["deployments"][key]
        _deployment(dep, key, target["namespace"], prior_row["uid"])
        expected = prior_row["desired" if key == supply.API else "original"]
        check(dep["spec"] == expected, "ReaderGenerationDeploymentDrift")
        row = dict(uid=prior_row["uid"], original=copy.deepcopy(expected))
        if key == supply.API:
            desired = copy.deepcopy(expected)
            volumes = [
                v
                for v in desired["template"]["spec"]["volumes"]
                if v["name"] == "api-access-inputs"
            ]
            check(
                len(volumes) == 1
                and volumes[0]["secret"]["secretName"] == old["secret"]["metadata"]["name"],
                "ReaderGenerationVolumeChanged",
            )
            volumes[0]["secret"]["secretName"] = name
            row["desired"] = desired
        rows[key] = row
    value = dict(
        contract=CONTRACT,
        target=copy.deepcopy(target),
        source_data_sha256=old["source_data_sha256"],
        deployments=rows,
        input_summary=summary,
        previous=copy.deepcopy(old_pin),
        secret=dict(
            apiVersion="v1",
            kind="Secret",
            type="Opaque",
            immutable=True,
            metadata=dict(name=name, namespace=target["namespace"]),
            data=data,
        ),
    )
    value["plan_sha256"] = digest(value)
    return value


class GenerationGuard(supply.AccessGuard):
    @property
    def secret_name(self):
        return self.value["secret"]["metadata"]["name"]

    def expected_plan(self, source):
        pin = self.value["previous"]
        old, expected, current_pin = previous(pin["plan_file"], pin["plan_sha256"])
        check(current_pin == pin, "ReaderGenerationPreviousChanged")
        actual = KubectlGuard.get(
            self,
            f"/api/v1/namespaces/{self.target['namespace']}/secrets/{old['secret']['metadata']['name']}",
        )
        check(accepted(actual, expected), "ReaderGenerationPreviousSecretChanged")
        return build(old, actual, pin, source, supply.snapshots(self.value), self.access_inputs)


def prepare_live(args, *, runner=subprocess.run):
    old, expected, pin = previous(args.previous_plan, args.previous_sha256)
    with supply.AccessGuard(args.kubeconfig, dict(target=old["target"]), runner=runner) as api:
        api.action = "inspect"

        def read():
            api.current()
            ns = old["target"]["namespace"]
            source = KubectlGuard.get(
                api, f"/api/v1/namespaces/{ns}/secrets/{supply.runtime.SECRET}"
            )
            actual = KubectlGuard.get(
                api, f"/api/v1/namespaces/{ns}/secrets/{old['secret']['metadata']['name']}"
            )
            check(accepted(actual, expected), "ReaderGenerationPreviousSecretChanged")
            rows = [
                KubectlGuard.get(api, f"/apis/apps/v1/namespaces/{ns}/deployments/{n}")
                for n in supply.runtime.DEPLOYMENTS
            ]
            result = build(old, actual, pin, source, rows, args.access_inputs)
            api.current()
            return result

        value = read()
        check(
            read() == value and previous(args.previous_plan, args.previous_sha256)[2] == pin,
            "ReaderGenerationInputChanged",
        )
    return value


def run(args, *, runner=subprocess.run):
    if args.action == "prepare-live":
        value = prepare_live(args, runner=runner)
        output = Path(args.directory)
        check(
            output.is_absolute()
            and output.is_relative_to("/tmp")
            and ".." not in output.parts
            and output.parent.resolve(strict=True) == output.parent,
            "ReaderGenerationDirectoryInvalid",
        )
        directory = supply._private_output_directory(output)
        supply._write_new(directory / "plan.private.json", canonical(value), 0o600)
        _fsync_directory(directory)
        return dict(
            contract=CONTRACT, plan_sha256=value["plan_sha256"], cluster_mutation_performed=False
        )
    value = checked_plan(args.plan, args.expected_sha256)
    check(
        value["contract"] == CONTRACT and args.action in {"inspect", "apply", "verify"},
        "ReaderGenerationPlanInvalid",
    )
    directory = _directory(Path(args.plan).parent)
    check(
        Path(value["previous"]["plan_file"]).parent != directory, "ReaderGenerationPreviousInvalid"
    )
    with _lock(_directory(Path(value["previous"]["plan_file"]).parent)):
        history = Installer(directory, dict(contract=CONTRACT, plan_sha256=value["plan_sha256"]))
        try:
            with GenerationGuard(args.kubeconfig, value, runner=runner) as api:
                api.access_inputs, api.action = args.access_inputs, args.action
                return supply.execute(api, history, value, action=args.action)
        finally:
            history.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare-live", "inspect", "apply", "verify"))
    parser.add_argument("--access-inputs", required=True)
    parser.add_argument("--kubeconfig", required=True)
    for name in ("previous-plan", "previous-sha256", "directory", "plan", "expected-sha256"):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    required = (
        ("previous_plan", "previous_sha256", "directory")
        if args.action == "prepare-live"
        else ("plan", "expected_sha256")
    )
    if any(not getattr(args, key) for key in required):
        parser.error("explicit previous accepted history or current generation plan required")
    try:
        result = run(args)
    except Exception as error:
        parser.error(type(error).__name__ + ": reader generation supply failed")
    print(__import__("json").dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
