"""One first-admission sequence using existing APIs, not runtime/return authority.

Prepare independent route pins, draft/policy and original host actors BEFORE
calling this tool. No retries, polling, dispatch, host effects or automatic
release. A fresh private transcript refuses restart; reconcile any uncertain
mutation through existing API/history, never by rerunning with new keys.
"""

import argparse
import hashlib
import json
import os
import re
import ssl
import sys
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.adapters.serving_gateway_network import policies as gateway_policies  # noqa: E402
from gpu_platform.adapters.serving_webhooks import selects  # noqa: E402
from gpu_platform.adapters.user_lws import DIGEST, compile_user_group  # noqa: E402
from gpu_platform.adapters.user_lws_runtime import isolated_network_policy  # noqa: E402
from gpu_platform_agent.scoped_runc import file_bytes, opened  # noqa: E402
from gpu_platform_agent.strict_json import decode_json  # noqa: E402
from gpu_platform_client.client import ApiError, Client  # noqa: E402
from gpu_platform_contracts.planning import canonical  # noqa: E402
from gpu_platform_contracts.serving_gateway import (  # noqa: E402
    UserServingControlRoute,
    UserServingGatewayRoute,
    serving_route,
)
from gpu_platform_contracts.serving_routes import UserServingRoute  # noqa: E402
from gpu_platform_contracts.user_serving import UserServingDraft, serving_plan  # noqa: E402
from gpu_platform_contracts.workloads import Contract, PolicySnapshot  # noqa: E402
from pydantic import create_model  # noqa: E402

from scripts.pilot_maintenance_admission import check_admission_open  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _write_new,
)
from scripts.runtime_evidence_directory import (  # noqa: E402
    create_directory,
    current_directory,
    directory_pin,
)

LATE = {"group_id", "attempt_id", "runtime_sha256", "manifest_sha256", "issued_at", "expires_at"}
MODELS: dict[str, type[Contract]] = {
    "user-serving-isolated-route-v1": UserServingRoute,
    "user-serving-gateway-route-v1": UserServingGatewayRoute,
    "user-serving-control-route-v1": UserServingControlRoute,
}
STEPS = ("reserve", "prepare", "route", "start")
INPUT_CONTRACT = "gpu-platform-user-serving-admission-input/v1"


def check(value):
    if not value:
        raise ValueError("UserServingAdmissionRejected")


def pins(values):
    """Reuse existing field definitions; no future UUID/digest placeholders."""
    check(type(values) is dict and values.get("contract") in MODELS)
    fields = MODELS[values["contract"]].model_fields
    check(set(values) == set(fields) - LATE)
    definitions: dict[str, Any] = {
        name: (field.annotation, deepcopy(field))
        for name, field in fields.items()
        if name not in LATE
    }
    model = create_model("IndependentRoutePins", __base__=Contract, **definitions)
    result = model.model_validate(values).model_dump(mode="json")
    check(len({p["role"] for p in result["controllers"]}) == 4)
    check(
        len({(p["namespace"]["name"], p["deployment"]["name"]) for p in result["controllers"]}) == 4
    )
    check(len({p["kind"] for p in result["lws_webhooks"]}) == 2)
    return result


def bind_route(group, draft, policy, route_pins, *, now):
    """Pure compilation from the actual central group; registration rechecks it."""
    check(group["state"] == "Pending" and group["lws_uid"] is None)
    check(datetime.fromisoformat(group["start_before"]) > now)
    binding = group["binding"]
    check(all(str(group[k]) == route_pins[k] for k in ("tenant_id", "project_id")))
    check(str(binding["pool_id"]) == route_pins["pool_id"])
    compiled = compile_user_group(
        {**group, "deadline": datetime.fromisoformat(group["deadline"])},
        draft,
        policy,
        binding["user_runtime"],
        now=now,
        gateway=binding.get("user_gateway"),
    )
    return serving_route(
        {
            **route_pins,
            "group_id": group["id"],
            "attempt_id": group["attempt_id"],
            "runtime_sha256": hashlib.sha256(canonical(binding["user_runtime"])).hexdigest(),
            "manifest_sha256": compiled["metadata"]["annotations"][DIGEST],
            "issued_at": now.isoformat(),
            "expires_at": min(
                datetime.fromisoformat(group["deadline"]),
                datetime.fromisoformat(binding["user_runtime"]["expires_at"]),
            ).isoformat(),
        }
    ).model_dump(mode="json")


def serving_budget_fits(preview, deployment_id, revision, owner_id):
    """Accept a non-binding preview only for the exact draft and owner."""
    check(
        preview["deployment_id"] == deployment_id
        and type(preview["revision"]) is int
        and preview["revision"] == revision
        and preview["owner_id"] == owner_id
        and preview["credit"]["binding"] is False
        and preview["admission_ready"] is False
        and preview["reservation_created"] is False
        and preview["execution_enabled"] is False
    )
    return (
        preview["known_policy_checks_pass"] is True
        and preview["quota"]["fits"] is True
        and preview["credit"]["fits"] is True
    )


def check_placement(operator, deployment_id, profile_id, revision, placement, save):
    """Use the existing non-binding catalog GET before the first reservation."""
    generation = placement["generation"]
    check(type(generation) is int and 1 <= generation <= 2**63 - 1)
    save(
        "placement-preflight-intent",
        {
            "deployment_id": deployment_id,
            "profile_id": profile_id,
            "deployment_revision": revision,
            "placement_generation": generation,
        },
    )
    observed = operator.check_user_serving_placement(
        deployment_id, profile_id, revision, generation
    )
    save("placement-preflight", observed)
    check(
        observed["deployment_id"] == deployment_id
        and observed["profile_id"] == profile_id
        and type(observed["deployment_revision"]) is int
        and observed["deployment_revision"] == revision
        and type(observed["placement_generation"]) is int
        and observed["placement_generation"] == generation
        and type(observed["expected_reserved_revision"]) is int
        and observed["expected_reserved_revision"] == revision + 1
        and observed["placement_dependencies_observed"] is True
        and observed["reservation_created"] is False
        and observed["execution_enabled"] is False
        and observed["admission_authorized"] is False
    )


def check_webhook_namespace(api, runtime, route_pins, save):
    """Read-only known namespace/rules gate BEFORE reserving anything.

    No future group, manifest or Pod label is invented. Object selection and
    full live coverage remain the existing server's post-prepare checks.
    """
    ref = runtime["namespace"]
    namespace = api.request("GET", "/api/v1/namespaces/" + ref["name"])
    meta = namespace["metadata"]
    check(meta["uid"] == ref["uid"] and not meta.get("deletionTimestamp"))
    check(namespace["status"]["phase"] == "Active")
    save("webhook-namespace", namespace)
    for pin in route_pins["lws_webhooks"]:
        plural = (
            "mutatingwebhookconfigurations"
            if pin["kind"] == "MutatingWebhookConfiguration"
            else "validatingwebhookconfigurations"
        )
        row = api.request(
            "GET", "/apis/admissionregistration.k8s.io/v1/" + plural + "/" + pin["object"]["name"]
        )
        metadata = row["metadata"]
        check(row["apiVersion"] == "admissionregistration.k8s.io/v1" and row["kind"] == pin["kind"])
        check(metadata["uid"] == pin["object"]["uid"] and metadata["name"] == pin["object"]["name"])
        check(not metadata.get("deletionTimestamp"))
        check(hashlib.sha256(canonical(row["webhooks"])).hexdigest() == pin["webhooks_sha256"])
        save("webhook-" + pin["kind"], row)
        for group, resource in (("leaderworkerset.x-k8s.io", "leaderworkersets"), ("", "pods")):
            check(
                any(
                    w.get("failurePolicy", "Fail") == "Fail"
                    and not w.get("matchConditions")
                    and selects(w.get("namespaceSelector", {}), meta.get("labels", {}))
                    and any(
                        any(op in rule.get("operations", []) for op in ("CREATE", "*"))
                        and any(g in rule.get("apiGroups", []) for g in (group, "*"))
                        and any(v in rule.get("apiVersions", []) for v in ("v1", "*"))
                        and any(r in rule.get("resources", []) for r in (resource, "*", "*/*"))
                        and rule.get("scope", "*") in {"Namespaced", "*"}
                        for rule in w.get("rules", [])
                    )
                    for w in row["webhooks"]
                )
            )


def check_policy_slots(api, runtime, gateway, route_pins, policy_hashes, save):
    """GET-only exact existing inventory BEFORE reserve, not an admission grant.

    A gateway's bootstrap client policy must be the original CAS target, not an
    additional allow policy beside a new slot. The server still rechecks the
    complete actual-group policies; races cannot turn this preview into a lease.
    """
    namespace = runtime["namespace"]
    roles = {"network_policy": namespace}
    if route_pins["contract"] != "user-serving-isolated-route-v1":
        check(type(gateway) is dict)
        check(gateway["namespace"]["name"] != namespace["name"])
        roles.update(gateway_policy=namespace, client_policy=gateway["namespace"])
    check(set(policy_hashes) == set(roles))
    expected: dict[str, dict[str, tuple[str, str | None]]] = {}
    for role, ref in roles.items():
        pin = route_pins[role]
        check(all(type(pin[k]) is str and pin[k] for k in ("name", "uid")))
        values = expected.setdefault(ref["name"], {})
        check(pin["name"] not in values)
        values[pin["name"]] = (pin["uid"], policy_hashes[role])
    baseline = runtime.get("scope_baseline_policy")
    if baseline is not None:
        values = expected[namespace["name"]]
        check(baseline["name"] not in values)
        values[baseline["name"]] = (baseline["uid"], None)
    for ref in {r["name"]: r for r in roles.values()}.values():
        ns = api.request("GET", "/api/v1/namespaces/" + ref["name"])
        check(ns["metadata"]["uid"] == ref["uid"] and not ns["metadata"].get("deletionTimestamp"))
        check(ns["status"]["phase"] == "Active")
        path = "/apis/networking.k8s.io/v1/namespaces/" + ref["name"] + "/networkpolicies"
        row = api.request("GET", path)
        check(
            row.get("apiVersion") == "networking.k8s.io/v1"
            and row.get("kind") == "NetworkPolicyList"
        )
        check(not row.get("metadata", {}).get("continue"))
        check(row.get("metadata", {}).get("remainingItemCount", 0) == 0)
        check(type(row.get("items")) is list)
        wanted = expected[ref["name"]]
        check(len(row["items"]) == len(wanted))
        names = set()
        for obj in row["items"]:
            meta = obj["metadata"]
            check(meta["name"] in wanted and meta["name"] not in names)
            names.add(meta["name"])
            uid, spec_hash = wanted[meta["name"]]
            check(meta["uid"] == uid and not meta.get("deletionTimestamp"))
            check(meta.get("namespace", ref["name"]) == ref["name"])
            if spec_hash is not None:
                check(hashlib.sha256(canonical(obj["spec"])).hexdigest() == spec_hash)
        save("policy-slots-" + ref["name"], row)


def prepare_network(api, group, route_pins, policy_hashes, save, clock, *, before_effect=None):
    """Exact pre-reviewed policy UID/spec, current namespace, one CAS each.

    Policies must already exist. No create/delete/retry/RBAC or baseline policy
    replacement. A lost PATCH response is uncertain, not a rollback grant.
    """
    check(before_effect is None or callable(before_effect))
    binding = group["binding"]
    items = [
        (
            "network_policy",
            isolated_network_policy(
                group,
                route_pins["network_policy"]["name"],
                dns_pod_labels=route_pins["dns_pod_labels"],
            ),
        )
    ]
    namespaces = {binding["namespace"]: binding["namespace_uid"]}
    if route_pins["contract"] != "user-serving-isolated-route-v1":
        gateway = binding["user_gateway"]
        ingress, egress = gateway_policies(
            group,
            gateway,
            gateway_name=route_pins["gateway_policy"]["name"],
            client_name=route_pins["client_policy"]["name"],
            dns_pod_labels=route_pins["dns_pod_labels"],
        )
        items.extend((("gateway_policy", ingress), ("client_policy", egress)))
        namespaces[gateway["namespace"]["name"]] = gateway["namespace"]["uid"]
    check(type(policy_hashes) is dict and set(policy_hashes) == {role for role, _ in items})
    check(all(type(h) is str and re.fullmatch(r"[0-9a-f]{64}", h) for h in policy_hashes.values()))
    check(
        len({(body["metadata"]["namespace"], body["metadata"]["name"]) for _, body in items})
        == len(items)
    )
    cluster = api.request("GET", "/api/v1/namespaces/kube-system")
    check(cluster["metadata"]["uid"] == binding["cluster_uid"])
    for name, uid in namespaces.items():
        namespace = api.request("GET", "/api/v1/namespaces/" + name)
        check(
            namespace["metadata"]["uid"] == uid
            and not namespace["metadata"].get("deletionTimestamp")
        )
        check(namespace["status"]["phase"] == "Active")
    targets = []
    baseline = binding["user_runtime"].get("scope_baseline_policy")
    # Read/check all pre-reviewed inputs before the first PATCH.
    for role, body in items:
        ref = route_pins[role]
        check(
            baseline is None
            or (
                ref["uid"] != baseline["uid"]
                and (
                    body["metadata"]["namespace"] != binding["namespace"]
                    or ref["name"] != baseline["name"]
                )
            )
        )
        path = (
            "/apis/networking.k8s.io/v1/namespaces/"
            + body["metadata"]["namespace"]
            + "/networkpolicies/"
            + ref["name"]
        )
        old = api.request("GET", path)
        meta = old["metadata"]
        check(old["apiVersion"] == "networking.k8s.io/v1" and old["kind"] == "NetworkPolicy")
        check(all(meta[k] == body["metadata"][k] for k in ("name", "namespace")))
        check(meta["uid"] == ref["uid"] and not meta.get("deletionTimestamp"))
        check(type(meta["resourceVersion"]) is str and meta["resourceVersion"])
        check(hashlib.sha256(canonical(old["spec"])).hexdigest() == policy_hashes[role])
        save(role + "-before", old)
        targets.append((role, path, body, old))
    for role, path, body, old in targets:
        if before_effect is not None:
            check(before_effect() is None)
        check(datetime.fromisoformat(group["start_before"]) > clock())
        patch = [
            {"op": "test", "path": "/metadata/uid", "value": old["metadata"]["uid"]},
            {
                "op": "test",
                "path": "/metadata/resourceVersion",
                "value": old["metadata"]["resourceVersion"],
            },
            {"op": "replace", "path": "/spec", "value": body["spec"]},
        ]
        save(role + "-intent", {"path": path, "patch": patch})
        made = api.request(
            "PATCH", path, json=patch, headers={"Content-Type": "application/json-patch+json"}
        )
        save(role + "-response", made)
        check(made["metadata"]["uid"] == old["metadata"]["uid"] and made["spec"] == body["spec"])
        check(not made["metadata"].get("deletionTimestamp"))


def admit(
    owner,
    operator,
    deployment_id,
    profile_id,
    revision,
    keys,
    draft,
    policy,
    route_pins,
    output,
    *,
    network,
    policy_hashes,
    clock=None,
    before_effect=None,
    on_group_prepared=None,
    before_reserve=None,
):
    """Four central mutations plus exact policy CAS; existing authority unchanged.

    The integrated original-owner driver supplies a read-only live-custody
    check before each effect, not a cached admission/physical authority grant.
    It cannot make a remote check and mutation atomic or repair prior Unknown.
    on_group_prepared retains an actual central group receipt for explicit
    cancellation even if a later admission response is lost; never launch authority.
    """
    check(before_effect is None or callable(before_effect))
    check(on_group_prepared is None or callable(on_group_prepared))
    check(before_reserve is None or callable(before_reserve))
    clock = clock or (lambda: datetime.now(UTC))
    deployment_id, profile_id = str(UUID(str(deployment_id))), str(UUID(str(profile_id)))
    check(type(revision) is int and revision > 0)
    check(type(keys) is dict and set(keys) == set(STEPS))
    check(all(type(k) is str and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", k) for k in keys.values()))
    check(len(set(keys.values())) == 4)
    route_pins = pins(route_pins)
    roles = (
        {"network_policy"}
        if route_pins["contract"] == "user-serving-isolated-route-v1"
        else {"network_policy", "gateway_policy", "client_policy"}
    )
    check(type(policy_hashes) is dict and set(policy_hashes) == roles)
    check(all(type(h) is str and re.fullmatch(r"[0-9a-f]{64}", h) for h in policy_hashes.values()))
    draft = UserServingDraft.model_validate(draft).model_dump(mode="json")
    policy = PolicySnapshot.model_validate(policy).model_dump(mode="json")
    plan = serving_plan(draft, policy, now=clock())
    # Claim the output before any HTTP: restart cannot implicitly resend.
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

    stage = "preflight"
    try:
        # A restart can identify the original request even if its first GET or
        # budget preview failed. This is diagnostic context, never FD custody.
        save(
            "admission-input",
            {
                "contract": INPUT_CONTRACT,
                "deployment_id": deployment_id,
                "profile_id": profile_id,
                "revision": revision,
                "key_sha256": {
                    name: hashlib.sha256(key.encode("ascii")).hexdigest()
                    for name, key in keys.items()
                },
            },
        )
        row = owner.serving_deployment(deployment_id)
        check(row["id"] == deployment_id and row["profile"] == "user-lws-v1")
        check(row["state"] == "Draft" and row["revision"] == revision and row["plan"] == plan)
        check(all(str(row[k]) == route_pins[k] for k in ("tenant_id", "project_id", "pool_id")))
        check(owner.user_serving_spec(deployment_id)["draft"] == draft)
        # Existing non-mutating, non-binding central preview. This only avoids
        # wasting route/native preparation on known denied tenant exposure;
        # reserve MUST still recheck current rights/quota/Credit atomically.
        stage = "budget-preflight"
        preview = owner.preflight_serving(deployment_id)
        save("budget-preflight", preview)
        check(serving_budget_fits(preview, deployment_id, revision, row["owner_id"]))
        placement = operator.user_serving_placement(deployment_id, profile_id)
        check(placement["profile_id"] == profile_id and placement["deployment_id"] == deployment_id)
        check(placement["active"] is True)
        # Read the registered catalog's OWN current dependencies before the
        # first reservation. Operator Kubernetes access is not catalog access.
        # This observation is neither a lease nor a cached admission receipt;
        # reserve/prepare/worker/native still recheck their current conditions.
        stage = "placement-preflight"
        check_placement(operator, deployment_id, profile_id, revision, placement, save)
        stage = "webhook-preflight"
        check_webhook_namespace(network, placement["profile"]["runtime"], route_pins, save)
        stage = "policy-slot-preflight"
        check_policy_slots(
            network,
            placement["profile"]["runtime"],
            placement["profile"].get("gateway"),
            route_pins,
            policy_hashes,
            save,
        )
        save(
            "preflight",
            {
                "deployment_id": deployment_id,
                "profile_id": profile_id,
                "revision": revision,
                "keys": keys,
            },
        )

        def mutate(name, revision, call):
            nonlocal stage
            if before_effect is not None:
                stage = "originals-before-" + name
                check(before_effect() is None)
            stage = "maintenance-before-" + name
            check_admission_open(network, lambda part, value: save(stage + "-" + part, value))
            stage = name
            if name == "reserve" and before_reserve is not None:
                stage = "installer-before-reserve"
                save(stage, before_reserve())
                stage = name
            if name == "start":
                check(datetime.fromisoformat(group["start_before"]) > clock())
            save(name + "-intent", {"revision": revision, "idempotency_key": keys[name]})
            value = call()
            save(name + "-response", value)
            return value

        row = mutate(
            "reserve",
            revision,
            lambda: owner.reserve_user_serving(deployment_id, revision, keys["reserve"]),
        )
        check(row["id"] == deployment_id and row["state"] == "Reserved")
        check(type(row["revision"]) is int and row["revision"] > revision)
        reserved_revision = row["revision"]
        prepared = mutate(
            "prepare",
            reserved_revision,
            lambda: operator.prepare_user_serving(
                deployment_id, profile_id, reserved_revision, keys["prepare"]
            ),
        )
        row = prepared["deployment"]
        check(row["id"] == deployment_id and row["state"] == "ExecutionPending")
        check(type(row["revision"]) is int and row["revision"] > reserved_revision)
        prepared_revision = row["revision"]
        stage = "group"
        group = owner.serving_group(deployment_id)
        check(group["deployment_id"] == deployment_id and group["id"] == prepared["group_id"])
        save("actual-group", group)
        if on_group_prepared is not None:
            stage = "group-prepared"
            check(
                on_group_prepared({"deployment_id": deployment_id, "group_id": group["id"]}) is None
            )
        route = bind_route(group, draft, policy, route_pins, now=clock())
        save("bound-route", route)
        stage = "network"
        network_checkpoint = 0

        def before_network_effect():
            nonlocal network_checkpoint
            if before_effect is not None:
                check(before_effect() is None)
            network_checkpoint += 1
            check_admission_open(
                network,
                lambda part, value: save(
                    f"maintenance-before-network-{network_checkpoint}-" + part, value
                ),
            )

        prepare_network(
            network,
            group,
            route_pins,
            policy_hashes,
            save,
            clock,
            before_effect=before_network_effect,
        )
        registered = mutate(
            "route",
            0,
            lambda: operator.register_user_serving_route(deployment_id, route, 0, keys["route"]),
        )
        check(
            registered["deployment_id"] == deployment_id and registered["group_id"] == group["id"]
        )
        check(registered["generation"] == 1 and registered["start_requested"] is False)
        check(registered["route_sha256"] == hashlib.sha256(canonical(route)).hexdigest())
        # No inferred grace period. The server independently checks its clock.
        check(datetime.fromisoformat(group["start_before"]) > clock())
        started = mutate(
            "start",
            prepared_revision,
            lambda: owner.start_user_serving(deployment_id, prepared_revision, keys["start"]),
        )
        check(started["id"] == registered["id"] and started["group_id"] == group["id"])
        check(started["deployment_id"] == deployment_id and started["start_requested"] is True)
        check(started["dispatch_confirmed"] is False)
        result = {
            "deployment_id": deployment_id,
            "group_id": group["id"],
            "start_requested": True,
            "dispatch_confirmed": False,
        }
        save("complete", result)
        return result
    except BaseException as error:
        # No remote messages/tokens in diagnostics; the intent may have committed.
        stopped = {"stage": stage, "automatic_retry": False, "automatic_release": False}
        if isinstance(error, ApiError) and type(error.status) is int and 100 <= error.status <= 599:
            stopped["http_status"] = error.status
            # Only known local constants; arbitrary remote error strings are secrets-untrusted.
            if error.code in {
                "QuotaUnavailable",
                "UserServingWebhookChanged",
                "UserServingDependenciesInvalid",
                "UserServingRouteExpired",
                "UserServingAlreadyStarted",
                "UserServingCatalogUnavailable",
                "ServingScopeUnavailable",
                "UserServingPlacementUnavailable",
                "RevisionMismatch",
                "PermissionRevoked",
            }:
                stopped["problem_code"] = error.code
        save("stopped", stopped)
        raise


def private_bytes(path):
    with opened(str(path), directory=False) as fd:
        info = os.fstat(fd)
        check(info.st_uid == os.getuid() and not info.st_mode & 0o077)
        return file_bytes(fd, 1_048_576)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("url", "kubernetes-url", "deployment-id", "profile-id"):
        parser.add_argument("--" + name, required=True)
    for name in (
        "ca",
        "owner-token",
        "operator-token",
        "draft",
        "policy",
        "route-pins",
        "keys",
        "output",
        "kubernetes-ca",
        "kubernetes-token",
        "policy-hashes",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--revision", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        url = urlsplit(args.url)
        check(url.scheme == "https" and url.hostname and not url.username and not url.password)
        check(url.path in ("", "/") and not url.query and not url.fragment)
        context = ssl.create_default_context(cadata=private_bytes(args.ca).decode("ascii"))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        kube_url = urlsplit(args.kubernetes_url)
        check(
            kube_url.scheme == "https"
            and kube_url.hostname
            and not kube_url.username
            and not kube_url.password
        )
        # An explicit Rancher Kubernetes proxy prefix is valid too. Client
        # preserves the base path; no redirects or credential forwarding.
        check(not kube_url.query and not kube_url.fragment)
        check(not any(part in {".", ".."} for part in kube_url.path.split("/")))
        kube_context = ssl.create_default_context(
            cadata=private_bytes(args.kubernetes_ca).decode("ascii")
        )
        kube_context.minimum_version = ssl.TLSVersion.TLSv1_2
        kube_token = private_bytes(args.kubernetes_token).decode("ascii").strip()
        owner_token = private_bytes(args.owner_token).decode("ascii").strip()
        operator_token = private_bytes(args.operator_token).decode("ascii").strip()
        check(owner_token and operator_token and owner_token != operator_token)
        check(
            kube_token
            and all(
                not any(c.isspace() for c in token)
                for token in (owner_token, operator_token, kube_token)
            )
        )
        docs = {
            name: decode_json(private_bytes(getattr(args, name)), "UserServingAdmissionRejected")
            for name in ("draft", "policy", "route_pins", "keys", "policy_hashes")
        }
        with (
            Client(args.url, owner_token, verify=context, strict_response_limit=1_048_576) as owner,
            Client(
                args.url, operator_token, verify=context, strict_response_limit=1_048_576
            ) as operator,
            Client(
                args.kubernetes_url,
                kube_token,
                verify=kube_context,
                strict_response_limit=1_048_576,
            ) as network,
        ):
            result = admit(
                owner,
                operator,
                args.deployment_id,
                args.profile_id,
                args.revision,
                docs["keys"],
                docs["draft"],
                docs["policy"],
                docs["route_pins"],
                args.output,
                network=network,
                policy_hashes=docs["policy_hashes"],
            )
        print(json.dumps(result))
        return 0
    except Exception:
        print(
            "UserServingAdmissionRejected; use scripts.inspect_user_serving_admission for read-only reconciliation; do not automatically retry or release",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
