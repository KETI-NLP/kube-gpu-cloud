"""Explicit installer-only namespace selector labels, never universal pilot tags.

Use the registered current runtime/webhook pins and explicitly approved labels.
No webhook/PSA/owner/RBAC change, reservation, automatic retry or accounting.
Lost PATCH responses permit original-plan GET-only observation, never re-PATCH.
"""

import copy
import os
import re
from pathlib import Path
from types import SimpleNamespace

from gpu_platform_evidence import canonical

from scripts.admit_user_serving import check_webhook_namespace
from scripts.exact_artifact_files import read_private
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.run_release_pilot_scope_operator import _unique_json
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin


def check(value):
    if not value:
        raise ValueError("ServingWebhookNamespacePreparationRejected")


def namespace_current(api, runtime):
    ref = runtime["namespace"]
    check(ref["name"].startswith("gpu-platform-p-"))
    row = api.request("GET", "/api/v1/namespaces/" + ref["name"])
    check(row["kind"] == "Namespace" and row["apiVersion"] == "v1")
    meta = row["metadata"]
    check(meta["name"] == ref["name"] and meta["uid"] == ref["uid"])
    check(not meta.get("deletionTimestamp") and row["status"]["phase"] == "Active")
    check(meta.get("labels", {}).get("gpu-platform.dev/serving-scope") == runtime["scope_id"])
    return row


def selector_keys(api, route_pins):
    keys = set()
    for pin in route_pins["lws_webhooks"]:
        plural = (
            "mutatingwebhookconfigurations"
            if pin["kind"] == "MutatingWebhookConfiguration"
            else "validatingwebhookconfigurations"
        )
        row = api.request(
            "GET", "/apis/admissionregistration.k8s.io/v1/" + plural + "/" + pin["object"]["name"]
        )
        for webhook in row["webhooks"]:
            selector = webhook.get("namespaceSelector", {})
            keys.update(selector.get("matchLabels", {}))
            keys.update(e["key"] for e in selector.get("matchExpressions", []))
    return keys


def prepare(api, runtime, route_pins, extra_labels, output, authorize):
    runtime, route_pins, extra_labels = copy.deepcopy((runtime, route_pins, extra_labels))
    check(callable(authorize) and type(extra_labels) is dict and 0 < len(extra_labels) <= 8)
    for key, value in extra_labels.items():
        check(
            type(key) is str
            and type(value) is str
            and bool(value)
            and len(key) <= 253
            and len(value) <= 63
        )
        check(re.fullmatch(r"[a-z0-9.-]+/[A-Za-z0-9_.-]+", key))
        check(not key.startswith(("kubernetes.io/", "pod-security.kubernetes.io/")))
        check(key != "gpu-platform.dev/serving-scope")
    root = create_directory(Path(output))
    evidence_pin = directory_pin(root)

    def save(name, value):
        current_directory(root, evidence_pin)
        _write_new(root / (name + ".json"), canonical(value), 0o600)
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        current_directory(root, evidence_pin)

    before = namespace_current(api, runtime)
    check(set(extra_labels) <= selector_keys(api, route_pins))
    old = before["metadata"].get("labels", {})
    check(all(k not in old or old[k] == v for k, v in extra_labels.items()))
    desired = {**old, **extra_labels}
    projected = copy.deepcopy(before)
    projected["metadata"]["labels"] = desired

    def proposed_read(method, path):
        check(method == "GET")
        return (
            copy.deepcopy(projected)
            if path == "/api/v1/namespaces/" + runtime["namespace"]["name"]
            else api.request(method, path)
        )

    # Proposed labels are only a local plan, not actual namespace coverage.
    check_webhook_namespace(
        SimpleNamespace(request=proposed_read),
        runtime,
        route_pins,
        lambda name, value: save("proposed-" + name, value),
    )
    plan = dict(runtime=runtime, route_pins=route_pins, namespace=before, desired_labels=desired)
    save("plan", plan)
    check(authorize() is True)
    current_directory(root, evidence_pin)
    check(namespace_current(api, runtime)["metadata"] == before["metadata"])
    if old != desired:
        patch = [
            dict(op="test", path="/metadata/uid", value=before["metadata"]["uid"]),
            dict(
                op="test",
                path="/metadata/resourceVersion",
                value=before["metadata"]["resourceVersion"],
            ),
            dict(op="test", path="/metadata/labels", value=old),
            dict(op="add", path="/metadata/labels", value=desired),
        ]
        save("patch-intent", dict(patch=patch, automatic_retry=False))
        row = api.request(
            "PATCH",
            "/api/v1/namespaces/" + runtime["namespace"]["name"],
            json=patch,
            headers={"Content-Type": "application/json-patch+json"},
        )
        check(
            row["metadata"]["uid"] == before["metadata"]["uid"]
            and row["metadata"]["labels"] == desired
        )
        save(
            "patch-response",
            dict(uid=row["metadata"]["uid"], resource_version=row["metadata"]["resourceVersion"]),
        )
    return observe(api, root)


def observe(api, output):
    """Only the original plan and current GETs; never replay an uncertain PATCH."""
    root = Path(output)
    plan = _unique_json(
        read_private(root / "plan.json", maximum=1048576), "ServingWebhookNamespacePlanInvalid"
    )
    row = namespace_current(api, plan["runtime"])
    check(row["metadata"]["labels"] == plan["desired_labels"])
    check(
        row["metadata"].get("annotations", {})
        == plan["namespace"]["metadata"].get("annotations", {})
    )
    check_webhook_namespace(api, plan["runtime"], plan["route_pins"], lambda name, value: None)
    check(namespace_current(api, plan["runtime"])["metadata"] == row["metadata"])
    return dict(
        namespace_uid=row["metadata"]["uid"],
        current_namespace_webhook_coverage=True,
        admission_or_physical_or_accounting_authority=False,
    )
