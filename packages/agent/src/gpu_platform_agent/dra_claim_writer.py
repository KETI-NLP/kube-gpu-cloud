"""Single-attempt Kubernetes DRA status writer with durable original responses."""

import copy
import json
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.dra_allocator_transition import (
    WRITER_DOMAIN,
    WRITER_PROFILE,
    check_claim_change,
)
from gpu_platform_evidence.dra_cancellation import verify_cancellation
from gpu_platform_evidence.dra_claim import verified_proof
from gpu_platform_evidence.node_observation import public_key, utc_ns, uuid

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.node_journal import private_read, write_new

FINALIZER = "gpu-platform.dev/claim-writer"
API = "/apis/resource.k8s.io/v1"


def check(value):
    if not value:
        raise ValueError("DRAClaimWriterIdentityOrStateChanged")


def now():
    return datetime.now(UTC).isoformat()


def replay(path):
    return json.loads(private_read(path, 2 * 1024 * 1024))


def initialize(directory, plan, writer_uid):
    uuid(writer_uid)
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    check(
        directory.is_dir()
        and not directory.is_symlink()
        and info.st_uid == os.getuid()
        and not info.st_mode & 0o077
    )
    keypath = directory / "writer.key"
    if not keypath.exists():
        check(plan["action"] == "initialize")
        try:
            write_new(keypath, os.urandom(32))
        except FileExistsError:
            pass
    key = private_read(keypath, 32)
    check(len(key) == 32)
    pins = {
        k: plan[k]
        for k in ("scope_id", "deployment_id", "namespace", "namespace_uid", "actor", "nodes")
    }
    pins.update(writer_uid=writer_uid, writer_public_key=public_key(key.hex()))
    try:
        write_new(directory / "identity.json", canonical(pins))
    except FileExistsError:
        check(replay(directory / "identity.json") == pins)
    return key, pins


def target(plan, claim):
    meta = claim["metadata"]
    identity = plan["identity"]
    for field in ("claimUID", "podUID", "bootID"):
        uuid(identity[field])
    check(
        meta["uid"] == identity["claimUID"]
        and meta["name"] == plan["claim_name"]
        and meta["namespace"] == plan["namespace"]
        and claim["kind"] == "ResourceClaim"
        and claim["apiVersion"] == "resource.k8s.io/v1"
        and meta["annotations"].get("gpu-platform.io/claim-lifecycle") == "v1"
    )
    (owner,) = [r for r in meta["ownerReferences"] if r.get("controller") is True]
    check(
        (owner["apiVersion"], owner["kind"], owner["name"], owner["uid"])
        == ("v1", "Pod", plan["pod_name"], identity["podUID"])
    )
    return dict(resource="pods", name=owner["name"], uid=owner["uid"])


def allocation(plan):
    pool = plan["identity"]["pool"]
    device = plan["identity"].get("device", "gpu-0")
    check(isinstance(device, str) and bool(device))
    return {
        "devices": {
            "results": [dict(request="gpu", driver="gpu.nvidia.com", pool=pool, device=device)]
        },
        "nodeSelector": {
            "nodeSelectorTerms": [
                {"matchFields": [dict(key="metadata.name", operator="In", values=[pool])]}
            ]
        },
    }


def live_grant(kube, plan, claim):
    ns = plan["namespace"]
    pod = kube.request("GET", f"/api/v1/namespaces/{ns}/pods/{plan['pod_name']}")
    check(
        not pod["metadata"].get("deletionTimestamp")
        and pod["metadata"]["uid"] == plan["identity"]["podUID"]
    )
    spec = pod["spec"]
    template_name = "user-serving-full-gpu"
    pool = plan["identity"]["pool"]
    host = spec.get("nodeSelector", {}).get("kubernetes.io/hostname")
    required = (
        spec.get("affinity", {})
        .get("nodeAffinity", {})
        .get("requiredDuringSchedulingIgnoredDuringExecution", {})
    )
    terms = required.get("nodeSelectorTerms", [])
    exact_node = {"key": "metadata.name", "operator": "In", "values": [pool]}
    # LWS uses the node name field. Selector terms are alternatives, so every
    # term must pin this node when there is no exact hostname selector.
    check(
        host == pool
        or (
            host is None
            and terms
            and all(exact_node in term.get("matchFields", []) for term in terms)
        )
    )
    check(
        spec.get("resourceClaims") == [{"name": "gpu", "resourceClaimTemplateName": template_name}]
    )
    check(
        any(
            s == {"name": "gpu", "resourceClaimName": plan["claim_name"]}
            for s in pod["status"].get("resourceClaimStatuses", [])
        )
    )
    meta = pod["metadata"]
    for _ in range(4):
        (ref,) = [r for r in meta["ownerReferences"] if r.get("controller") is True]
        prefix = {
            "apps/v1": "/apis/apps/v1",
            "v1": "/api/v1",
            "leaderworkerset.x-k8s.io/v1": "/apis/leaderworkerset.x-k8s.io/v1",
        }[ref["apiVersion"]]
        resource = {
            ("apps/v1", "StatefulSet"): "statefulsets",
            ("v1", "Pod"): "pods",
            ("leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet"): "leaderworkersets",
        }[(ref["apiVersion"], ref["kind"])]
        meta = kube.request("GET", f"{prefix}/namespaces/{ns}/{resource}/{ref['name']}")["metadata"]
        check(meta["uid"] == ref["uid"] and not meta.get("deletionTimestamp"))
        if ref["kind"] == "LeaderWorkerSet":
            check(meta["uid"] == plan["lws_uid"])
            break
    else:
        raise ValueError("DRAOwnerChainTooDeep")
    template = kube.request("GET", f"{API}/namespaces/{ns}/resourceclaimtemplates/{template_name}")
    check(
        template["metadata"]["uid"] == plan["template_uid"]
        and template["spec"]["spec"] == claim["spec"]
    )
    check(not claim["metadata"].get("deletionTimestamp"))
    check(not any(claim.get("status", {}).get(k) for k in ("allocation", "reservedFor", "devices")))


def run(kube, plan, directory):
    who = kube.request(
        "POST",
        "/apis/authentication.k8s.io/v1/selfsubjectreviews",
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )["status"]["userInfo"]
    check(who["username"] == plan["actor"])
    for field in ("scope_id", "deployment_id", "namespace_uid"):
        uuid(plan[field])
    ns = plan["namespace"]
    check(
        kube.request("GET", "/api/v1/namespaces/" + ns)["metadata"]["uid"] == plan["namespace_uid"]
    )
    key, pins = initialize(directory, plan, who["uid"])
    action = plan["action"]
    if action == "initialize":
        return pins
    check(
        action in ("grant", "return", "cancel")
        and plan["writer_public_key"] == pins["writer_public_key"]
    )
    uuid(plan["lws_uid"])
    identity = plan["identity"]
    uuid(identity["claimUID"])
    check(
        identity["device"] == "gpu-0" and re.fullmatch(r"[a-z0-9][-a-z0-9.]*", plan["claim_name"])
    )
    path = f"{API}/namespaces/{ns}/resourceclaims/{plan['claim_name']}"
    phase = directory / f"{identity['claimUID']}.{action}"

    hw = pins["nodes"][identity["pool"]]
    check(hw["boot_id"] == identity["bootID"] and hw["gpu_uuid"] == identity["deviceUUID"])
    check(plan["driver_public_key"] == hw["driver_public_key"])

    def publish(record):
        slot_name = f"gp-dra-{action}-{identity['claimUID']}"
        slot_path = f"/api/v1/namespaces/{plan['system_namespace']}/configmaps/{slot_name}"
        slot = kube.request("GET", slot_path)
        check(slot["metadata"]["uid"] == plan["output_uid"])
        data = {"record.json": canonical(record).decode()}
        if slot.get("immutable") is not True:
            check(not slot.get("data"))
            slot = kube.request(
                "PATCH",
                slot_path,
                [
                    {"op": "test", "path": "/metadata/uid", "value": plan["output_uid"]},
                    {
                        "op": "test",
                        "path": "/metadata/resourceVersion",
                        "value": slot["metadata"]["resourceVersion"],
                    },
                    {"op": "add", "path": "/data", "value": data},
                    {"op": "add", "path": "/immutable", "value": True},
                ],
                patch=True,
            )
        check(
            slot["metadata"]["uid"] == plan["output_uid"]
            and slot.get("immutable") is True
            and slot["data"] == data
        )
        return dict(receipt_sha256=digest(record), action=action, claim_uid=identity["claimUID"])

    def remove_own_finalizer():
        from gpu_platform_agent.kubernetes_http import KubernetesError

        for attempt in range(3):
            current = kube.request("GET", path)
            metadata = current["metadata"]
            check(
                metadata["uid"] == identity["claimUID"]
                and not current.get("status", {}).get("allocation")
            )
            finalizers = metadata.get("finalizers", [])
            if FINALIZER not in finalizers:
                return
            try:
                kube.request(
                    "PATCH",
                    path,
                    [
                        {
                            "op": "test",
                            "path": "/metadata/resourceVersion",
                            "value": metadata["resourceVersion"],
                        },
                        {"op": "test", "path": "/metadata/uid", "value": identity["claimUID"]},
                        {
                            "op": "replace",
                            "path": "/metadata/finalizers",
                            "value": [f for f in finalizers if f != FINALIZER],
                        },
                    ],
                    patch=True,
                )
                return
            except KubernetesError as exc:
                if exc.status not in (409, 422) or attempt == 2:
                    raise
                # Kubernetes may remove its own deletion-protection finalizer after deallocation.
                if (
                    kube.request("GET", path)["metadata"]["resourceVersion"]
                    == metadata["resourceVersion"]
                ):
                    raise

    closed = action in ("return", "cancel")
    receipt_file = phase.with_suffix("." + action + ".json")
    if receipt_file.exists():
        result = replay(receipt_file)
        check(result["plan_sha256"] == digest(plan))
        if closed:
            from gpu_platform_agent.kubernetes_http import KubernetesError

            try:
                remove_own_finalizer()
            except KubernetesError as exc:
                if exc.status != 404:
                    raise
        return publish(result)
    policy_path = "/apis/admissionregistration.k8s.io/v1/"
    policy = kube.request("GET", policy_path + "validatingadmissionpolicies/" + plan["policy_name"])
    binding = kube.request(
        "GET", policy_path + "validatingadmissionpolicybindings/" + plan["policy_name"]
    )
    check(
        policy["metadata"]["uid"] == plan["policy_uid"]
        and digest(policy["spec"]) == plan["policy_sha256"]
    )
    check(
        binding["metadata"]["uid"] == plan["binding_uid"]
        and binding["spec"] == {"policyName": plan["policy_name"], "validationActions": ["Deny"]}
    )
    check(
        policy["status"]["observedGeneration"] == policy["metadata"]["generation"]
        and not policy["status"]["typeChecking"].get("expressionWarnings")
    )
    if action == "cancel" and plan.get("unallocated") is True:
        from gpu_platform_agent.kubernetes_http import KubernetesError

        check(not (directory / f"{identity['claimUID']}.grant.json").exists())
        check(isinstance(plan.get("incident_id"), str) and bool(plan["incident_id"]))
        sent = now()
        before = None
        after = None
        try:
            before = kube.request("GET", path)
        except KubernetesError as exc:
            if exc.status != 404:
                raise
            check(not (directory / f"{identity['claimUID']}.grant.intent").exists())
            ack = now()
            check(utc_ns(sent) <= utc_ns(ack))
            body = {
                k: plan[k]
                for k in (
                    "scope_id",
                    "deployment_id",
                    "namespace",
                    "claim_name",
                    "lws_uid",
                    "incident_id",
                )
            }
            body.update(
                profile=WRITER_PROFILE,
                writer_uid=who["uid"],
                claim_uid=identity["claimUID"],
                action="cancel-unallocated-absent",
                method="GET",
                path=path,
                http_status=404,
                before_sha256=None,
                finalizer_removed=False,
                sent_at=sent,
                acknowledged_at=ack,
            )
        else:
            meta = before["metadata"]
            check(
                meta["uid"] == identity["claimUID"]
                and bool(meta.get("deletionTimestamp"))
                and not before.get("status")
                and FINALIZER in meta.get("finalizers", [])
            )
            remove_own_finalizer()
            try:
                after = kube.request("GET", path)
                check(
                    after["metadata"]["uid"] == identity["claimUID"]
                    and not after.get("status")
                    and FINALIZER not in after["metadata"].get("finalizers", [])
                )
            except KubernetesError as exc:
                if exc.status != 404:
                    raise
                after = None
            ack = now()
            check(utc_ns(sent) <= utc_ns(ack))
            body = {
                k: plan[k]
                for k in (
                    "scope_id",
                    "deployment_id",
                    "namespace",
                    "claim_name",
                    "lws_uid",
                    "incident_id",
                )
            }
            body.update(
                profile=WRITER_PROFILE,
                writer_uid=who["uid"],
                claim_uid=identity["claimUID"],
                action="cancel-unallocated",
                method="PATCH",
                path=path,
                http_status=200,
                before_sha256=digest(before),
                finalizer_removed=True,
                sent_at=sent,
                acknowledged_at=ack,
            )
        signature = (
            Ed25519PrivateKey.from_private_bytes(key).sign(WRITER_DOMAIN + canonical(body)).hex()
        )
        result = dict(
            before=before,
            after=after,
            receipt=dict(body=body, signature=signature),
            plan_sha256=digest(plan),
        )
        write_new(receipt_file, canonical(result))
        return publish(result)
    if action == "grant":
        sliced = kube.request("GET", API + "/resourceslices/" + plan["sliceName"])
        check(
            sliced["metadata"]["uid"] == hw["slice_uid"]
            and sliced["spec"]["pool"]["name"] == sliced["spec"]["nodeName"] == identity["pool"]
            and sliced["spec"]["driver"] == "gpu.nvidia.com"
        )
        target_device = identity.get("device", "gpu-0")
        matching = [
            dev
            for dev in sliced["spec"]["devices"]
            if dev["name"] == target_device
            and dev["attributes"]["uuid"]["string"] == hw["gpu_uuid"]
            and dev["attributes"]["type"]["string"] == "gpu"
        ]
        check(len(matching) == 1)
    before = kube.request("GET", path)
    pod = target(plan, before)
    status = before.get("status", {})
    if closed:
        opening = replay(directory / f"{identity['claimUID']}.grant.json")
        check(opening["receipt"]["body"]["lws_uid"] == plan["lws_uid"])
        check(
            opening["receipt"]["body"]["response"]["status"]["allocation"]
            == status["allocation"]
            == allocation(plan)
        )
        check(status["reservedFor"] == [pod] and FINALIZER in before["metadata"]["finalizers"])
        if action == "cancel":
            check(before["metadata"].get("deletionTimestamp"))
            verify_cancellation(
                plan["driver_cancellation"],
                identity,
                plan,
                opening["receipt"],
                plan["incident_id"],
                plan["node_uid"],
            )
        else:
            _, driver_end, _ = verified_proof(
                plan["driver_return"], identity, plan["driver_public_key"], closed=True
            )
            check(driver_end <= utc_ns(now()))
    else:
        live_grant(kube, plan, before)
        slot = directory / ("pool-" + digest(identity["pool"]))
        choice = {
            "claim_uid": identity["claimUID"],
            "pod_uid": identity["podUID"],
            "lws_uid": plan["lws_uid"],
        }
        try:
            write_new(slot, canonical(choice))
        except FileExistsError:
            check(replay(slot) == choice)
        finalizers = before["metadata"].get("finalizers", [])
        if FINALIZER not in finalizers:
            before = kube.request(
                "PATCH",
                path,
                [
                    {
                        "op": "test",
                        "path": "/metadata/resourceVersion",
                        "value": before["metadata"]["resourceVersion"],
                    },
                    {"op": "test", "path": "/metadata/uid", "value": identity["claimUID"]},
                    {
                        "op": "add",
                        "path": "/metadata/finalizers",
                        "value": [*finalizers, FINALIZER],
                    },
                ],
                patch=True,
            )
            target(plan, before)
    req = copy.deepcopy(before)
    if closed:
        for k in ("allocation", "reservedFor", "devices"):
            req["status"].pop(k, None)
    else:
        req.setdefault("status", {}).update(allocation=allocation(plan), reservedFor=[pod])
    # A commit with a lost response cannot be timed retrospectively. Preserve the intent
    # and let incident recovery inspect it before this device can be reassigned.
    # Only a definitive pre-commit rejection (empty ResourceClaim status, identical plan)
    # may replay the same grant intent.
    intent_path = phase.with_suffix("." + action + ".intent")
    intent_body = {"before": before, "request": req, "plan_sha256": digest(plan)}
    try:
        write_new(intent_path, canonical(intent_body))
    except FileExistsError:
        prior = replay(intent_path)
        check(
            action == "grant"
            and not before.get("status")
            and prior.get("plan_sha256") == digest(plan)
            and prior.get("before", {}).get("metadata", {}).get("uid") == identity["claimUID"]
        )
    sent = now()
    code, after = kube.put_status(path + "/status", req)
    ack = now()
    check(code == 200 and utc_ns(sent) <= utc_ns(ack))
    check_claim_change(before, req, after, ns, plan["claim_name"], identity, closed=closed)
    body = {k: plan[k] for k in ("scope_id", "deployment_id", "namespace", "claim_name", "lws_uid")}
    body.update(
        profile=WRITER_PROFILE,
        writer_uid=who["uid"],
        action=action,
        method="PUT",
        path=path + "/status",
        http_status=code,
        before_sha256=digest(before),
        request=req,
        response=after,
        sent_at=sent,
        acknowledged_at=ack,
    )
    if action == "cancel":
        body["cancellation_sha256"] = digest(plan["driver_cancellation"])
    signature = (
        Ed25519PrivateKey.from_private_bytes(key).sign(WRITER_DOMAIN + canonical(body)).hex()
    )
    result = dict(
        before=before, receipt=dict(body=body, signature=signature), plan_sha256=digest(plan)
    )
    write_new(receipt_file, canonical(result))
    if closed:
        remove_own_finalizer()
    return publish(result)


def main():
    plan = json.loads(Path("/input/plan.json").read_bytes())
    auth = Path("/var/run/secrets/kubernetes.io/serviceaccount")
    with tempfile.NamedTemporaryFile(dir="/tmp") as token:
        token.write((auth / "token").read_bytes())
        token.flush()
        kube = KubernetesHTTPS(
            dict(
                server="https://"
                + os.environ["KUBERNETES_SERVICE_HOST"]
                + ":"
                + os.environ["KUBERNETES_SERVICE_PORT_HTTPS"],
                ca_file=str(auth / "ca.crt"),
                ca_sha256=plan["ca_sha256"],
                token_file=token.name,
            )
        )
        result = run(kube, plan, Path("/state/writer"))
    Path("/dev/termination-log").write_bytes(canonical(result))


if __name__ == "__main__":
    main()
