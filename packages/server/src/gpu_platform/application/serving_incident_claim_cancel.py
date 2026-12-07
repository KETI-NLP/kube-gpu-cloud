"""Prospective readmission of a retired, uninvoked group after two fenced cancellations."""

import json
from pathlib import Path
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.dra_allocator_transition import (
    WRITER_DOMAIN,
    WRITER_PROFILE,
    check_claim_change,
)
from gpu_platform_evidence.dra_cancellation import verify_cancellation
from gpu_platform_evidence.node_observation import utc_ns

from gpu_platform.adapters.incident_current import current
from gpu_platform.application import serving_incident_device_epoch as epoch
from gpu_platform.domain.models import Problem

DIRECTORY = Path("/etc/gpu-platform/incident-review")


def evidence_path(incident_id):
    return DIRECTORY / (str(UUID(str(incident_id))) + ".cancel.json")


def require(ok):
    if not ok:
        raise Problem(
            "IncidentClaimCancellationUnverified",
            409,
            "원래 배정과 서명된 취소 기록을 대조할 수 없습니다.",
        )


def verify_unallocated_cancel(record, pins, name, identity, lws_uid, incident_id):
    env = record["receipt"]
    body = env["body"]
    public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pins["writer_public_key"]))
    public.verify(bytes.fromhex(env["signature"]), WRITER_DOMAIN + canonical(body))
    ns = pins["namespace"]
    require(body["profile"] == WRITER_PROFILE)
    require(body["claim_name"] == name and body["claim_uid"] == identity["claimUID"])
    require(body["lws_uid"] == lws_uid and body["incident_id"] == incident_id)
    require(
        all(body[k] == pins[k] for k in ("deployment_id", "namespace", "scope_id", "writer_uid"))
    )
    require(body["path"] == f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaims/{name}")
    require(utc_ns(body["sent_at"]) <= utc_ns(body["acknowledged_at"]))
    if body["action"] == "cancel-unallocated":
        before = record["before"]
        require(
            body["http_status"] == 200
            and body["method"] == "PATCH"
            and body["finalizer_removed"] is True
            and isinstance(before, dict)
            and body["before_sha256"] == digest(before)
            and before["metadata"]["uid"] == identity["claimUID"]
            and bool(before["metadata"].get("deletionTimestamp"))
            and not before.get("status")
        )
    elif body["action"] == "cancel-unallocated-absent":
        require(
            body["http_status"] == 404
            and body["method"] == "GET"
            and body["finalizer_removed"] is False
            and record["before"] is None
            and body["before_sha256"] is None
        )
    else:
        require(False)
    return body


def verify_writer(record, action, pins, name, identity, lws_uid):
    env = record["receipt"]
    body = env["body"]
    public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pins["writer_public_key"]))
    public.verify(bytes.fromhex(env["signature"]), WRITER_DOMAIN + canonical(body))
    ns = pins["namespace"]
    require(body["action"] == action and body["profile"] == WRITER_PROFILE)
    require(body["http_status"] == 200 and body["method"] == "PUT")
    require(
        body["path"] == f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaims/{name}/status"
    )
    require(body["claim_name"] == name and body["lws_uid"] == lws_uid)
    require(
        all(body[k] == pins[k] for k in ("deployment_id", "namespace", "scope_id", "writer_uid"))
    )
    require(body["before_sha256"] == digest(record["before"]))
    require(utc_ns(body["sent_at"]) <= utc_ns(body["acknowledged_at"]))
    check_claim_change(
        record["before"],
        body["request"],
        body["response"],
        ns,
        name,
        identity,
        closed=action == "cancel",
    )
    return body


def review(u, catalog, d, g, w, path, *, recorded_decision=None):
    inputs, target = epoch.scopes(u, d, g, w, recorded_decision=recorded_decision)
    iid = inputs[0]["incident_id"]
    require(not u.serving_invocations.ever_issued(g["id"]))
    require(all(v == 0 for v in target["evidence_counts"].values()))
    require(target["credit_hold"]["state"] == target["reservation"]["state"] == "Unknown")
    require(g["state"] == "ApiAbsent")
    try:
        with path.open("rb") as stream:
            raw = stream.read(262145)
        require(len(raw) <= 262144)
        bundle = json.loads(raw)
        pins = bundle["writer"]
        require(
            bundle["incident_id"] == iid and pins["namespace_uid"] == target["namespace"]["uid"]
        )
        require(
            pins["namespace"] == target["namespace"]["name"]
            and pins["deployment_id"] == target["deployment_id"]
        )
        require(pins["scope_id"] == g["binding"]["user_runtime"]["scope_id"])
        graph = set(inputs[0]["pod_uids"])
        seen = set()
        names = {n["uid"]: n["name"] for n in target["nodes"]}
        require(set(bundle["members"]) == set(names.values()) == set(pins["nodes"]))
        results = []
        for scope, candidate in zip(
            inputs, target["registered_device_scope"]["candidates"], strict=True
        ):
            uid = scope["node_uid"]
            name = names[uid]
            row = bundle["members"][name]
            identity, claim = row["identity"], row["claim_name"]
            require(identity["pool"] == name and identity["bootID"] == scope["boot_id"])
            require(
                scope["device_uuids"] == [identity["deviceUUID"]] and identity["device"] == "gpu-0"
            )
            require(identity["podUID"] in graph and identity["podUID"] not in seen)
            seen.add(identity["podUID"])
            enrollment = row["enrollment"]
            require(digest(enrollment) == candidate["allocation_source"]["registration_sha256"])
            require(
                enrollment["serving_scope"]
                == dict(scope_id=pins["scope_id"], deployment_id=pins["deployment_id"])
            )
            driver_key = enrollment["dra_public_key"]
            require(
                driver_key == pins["nodes"][name]["driver_public_key"]
                and driver_key != pins["writer_public_key"]
            )
            stored = u.serving_incidents.device_epoch(g["id"], digest(scope))
            require(stored is not None)
            reading = epoch.verified(stored["body"]["observation"], scope)
            require(
                set(reading["pod_cgroups"]) == graph
                and all(v == "absent" for v in reading["pod_cgroups"].values())
            )
            if row.get("unallocated") is True:
                require(not u.allocation_authority.has_group_snapshots(g["id"]))
                require(row.get("grant") is None)
                verify_unallocated_cancel(
                    row["cancel"], pins, claim, identity, target["lws_uid"], iid
                )
                results.append(
                    dict(
                        node_uid=uid,
                        claim_uid=identity["claimUID"],
                        pod_uid=identity["podUID"],
                        unallocated=True,
                        withdrawal_sha256=digest(row["cancel"]["receipt"]),
                    )
                )
            elif row.get("returned") is True:
                from gpu_platform_evidence.dra_allocator_transition import writer_transition
                from gpu_platform_evidence.dra_claim import verified_proof

                opened = verify_writer(
                    row["grant"], "grant", pins, claim, identity, target["lws_uid"]
                )
                unprep_proof = row["unprepared"]
                prepared_ns, unprepared_ns, _ = verified_proof(
                    unprep_proof, identity, driver_key, closed=True
                )
                require(prepared_ns <= unprepared_ns)
                ret_rec = row["return"]
                authority = dict(pins, claim_name=claim, lws_uid=target["lws_uid"])
                ret_fact = writer_transition(
                    ret_rec["receipt"],
                    ret_rec["before"],
                    authority,
                    unprep_proof,
                    identity,
                    driver_key,
                    closed=True,
                )
                require(utc_ns(opened["acknowledged_at"]) <= utc_ns(ret_fact["acknowledged_at"]))
                results.append(
                    dict(
                        node_uid=uid,
                        claim_uid=identity["claimUID"],
                        pod_uid=identity["podUID"],
                        returned=True,
                        unprepared_sha256=digest(unprep_proof),
                        return_sha256=digest(ret_rec["receipt"]),
                    )
                )
            else:
                opened = verify_writer(
                    row["grant"], "grant", pins, claim, identity, target["lws_uid"]
                )
                closed = verify_writer(
                    row["cancel"], "cancel", pins, claim, identity, target["lws_uid"]
                )
                require(utc_ns(opened["acknowledged_at"]) <= utc_ns(closed["sent_at"]))
                require(row["cancel"]["before"]["metadata"]["deletionTimestamp"])
                require(
                    opened["response"]["status"]["allocation"]
                    == row["cancel"]["before"]["status"]["allocation"]
                )
                packet_sha = verify_cancellation(
                    row["packet"],
                    identity,
                    pins | dict(lws_uid=target["lws_uid"], claim_name=claim),
                    row["grant"]["receipt"],
                    iid,
                    uid,
                )
                require(closed["cancellation_sha256"] == packet_sha)
                results.append(
                    dict(
                        node_uid=uid,
                        claim_uid=identity["claimUID"],
                        pod_uid=identity["podUID"],
                        cancellation_sha256=packet_sha,
                        withdrawal_sha256=digest(row["cancel"]["receipt"]),
                    )
                )
        require(seen == graph and len({r["claim_uid"] for r in results}) == 2)
    except (ValueError, TypeError, KeyError, OSError, InvalidSignature) as err:
        raise Problem(
            "IncidentClaimCancellationUnverified", 409, "취소 증거 또는 서명을 확인할 수 없습니다."
        ) from err
    bound = [{"scope": s} for s in inputs]
    return dict(
        profile="incident-future-allocations/v1",
        incident_id=iid,
        attempt_id=str(g["attempt_id"]),
        original_request_sha256=inputs[0]["retirement_sha256"],
        plan_sha256=inputs[0]["plan_sha256"],
        driver_evidence=dict(profile="incident-fenced-claim-cancellation/v1", nodes=results),
        current_identity=current(catalog, g, bound),
        credit_hold=target["credit_hold"],
    ), bound
