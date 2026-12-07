"""Accept signed device observations through the operator relay, independently of billing."""

from cryptography.exceptions import InvalidSignature
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_device_epoch as evidence

from gpu_platform.adapters.incident_current import current
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.domain.models import Problem


def require(value):
    if not value:
        raise Problem(
            "IncidentDeviceEpochEvidenceRequired",
            409,
            "현재 사고와 일치하는 노드 서명 및 GPU 세대 전환 증거가 필요합니다.",
        )


def scopes(u, d, g, w, *, recorded_decision=None):
    repo = u.serving_incidents
    plan = ServingIncidentService.plan(u, d, g, w)
    incident = repo.latest(g["id"])
    retired = repo.execution_retirement(g)
    require(incident and retired["retired"] and incident["body"]["id"] == retired["incident_id"])
    require(repo.maintenance(g["id"]) is None and repo.resolution(g["id"]) is None)
    previous = repo.readmission(g["id"])
    if recorded_decision is None:
        require(previous is None)
    else:
        require(previous and previous["body"] == recorded_decision)
        require(recorded_decision["incident_id"] == retired["incident_id"])
    target = plan["target"]
    require(target["invocation_exposure"]["slot"] is None)
    devices = target["registered_device_scope"]
    candidates = devices["candidates"]
    require(
        incident["body"]["plan_sha256"] == plan["plan_sha256"]
        and devices["ready_for_host_verification"]
    )
    require(len(candidates) == 2 and candidates == incident["body"]["registered_device_baseline"])
    require(len({c["node_uid"] for c in candidates}) == 2)
    require(set(candidates[0]["device_uuids"]).isdisjoint(candidates[1]["device_uuids"]))
    identities = repo.original_source_identities(candidates)
    require(
        len(identities) == 4
        and all(len({r[k] for r in identities if r[k]}) == 4 for k in ("id", "principal", "key"))
    )
    pods = sorted(u.serving_observations.graph(g["id"]))
    require(len(pods) == 2)
    if recorded_decision is None:
        require(repo.launch_quarantine(g["binding"]["user_runtime"])["blocked"])
    return [
        dict(
            incident_id=retired["incident_id"],
            retirement_sha256=retired["incident_request_sha256"],
            deployment_id=str(d["id"]),
            attempt_id=str(g["attempt_id"]),
            group_id=str(g["id"]),
            lws_uid=str(g["lws_uid"]),
            cluster_uid=target["cluster_uid"],
            plan_sha256=plan["plan_sha256"],
            pod_uids=pods,
            node_uid=c["node_uid"],
            boot_id=c["boot_id"],
            device_uuids=c["device_uuids"],
            source=c["release_source"],
            public_key=repo.release_key(c["release_source"]["source_id"]),
        )
        for c in candidates
    ], target


def verified(envelope, scope):
    try:
        return evidence.verify(envelope, scope)
    except (ValueError, KeyError, TypeError, InvalidSignature):
        require(False)


def review(u, catalog, d, g, w):
    inputs, target = scopes(u, d, g, w)
    nodes = []
    for scope in inputs:
        row = u.serving_incidents.device_epoch(g["id"], digest(scope))
        require(row is not None)
        if not row["body"]["transition_verified"]:
            raise Problem(
                "IncidentDeviceEpochUnconfirmed",
                409,
                "접수한 노드 서명으로는 이전 GPU 접근 회수가 확인되지 않았습니다.",
            )
        receipt = row["body"]
        require(
            evidence.transitioned(
                verified(receipt["baseline"], scope), verified(receipt["observation"], scope)
            )
        )
        nodes.append(
            dict(
                node_uid=scope["node_uid"],
                source_id=scope["source"]["source_id"],
                baseline_sha256=digest(receipt["baseline"]),
                observation_sha256=digest(receipt["observation"]),
            )
        )
    bound = [{"scope": s} for s in inputs]
    return dict(
        profile="incident-future-allocations/v1",
        incident_id=inputs[0]["incident_id"],
        attempt_id=str(g["attempt_id"]),
        original_request_sha256=inputs[0]["retirement_sha256"],
        plan_sha256=inputs[0]["plan_sha256"],
        driver_evidence=dict(profile=evidence.PROFILE, nodes=nodes),
        current_identity=current(catalog, g, bound),
        credit_hold=target["credit_hold"],
    ), bound


class DeviceEpochService:
    def __init__(self, uow, catalog):
        self.uow, self.catalog = uow, catalog

    def read(self, credential, deployment_id):
        with self.uow() as u:
            _, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            inputs, _ = scopes(u, d, g, w)
            return dict(
                scopes=inputs,
                receipts=[
                    row["body"] if row else None
                    for s in inputs
                    for row in [u.serving_incidents.device_epoch(g["id"], digest(s))]
                ],
            )

    def retain(self, credential, deployment_id, envelope):
        require(len(canonical(envelope)) <= 16384)
        with self.uow() as u:
            actor, d, g, w = UserServingRecoveryService.locked(u, credential, deployment_id)
            inputs, _ = scopes(u, d, g, w)
            candidate = envelope.get("body")
            require(isinstance(candidate, dict))
            scope = next((s for s in inputs if candidate.get("scope") == s), None)
            require(scope is not None)
            reading = verified(envelope, scope)
            current(self.catalog, g, [{"scope": s} for s in inputs])
            scope_hash = digest(scope)
            row = u.serving_incidents.device_epoch(g["id"], scope_hash)
            old = row["body"] if row else None
            if old and (old["observation"] == envelope or old["baseline"] == envelope):
                return old
            baseline = old["baseline"] if old else envelope
            before = verified(baseline, scope)
            if old:
                require(
                    not old["transition_verified"]
                    and reading["monotonic_ns"]
                    > verified(old["observation"], scope)["monotonic_ns"]
                )
            transition = evidence.transitioned(before, reading)
            # Keep a usable high-water observation against which a later device restart can be tested.
            clean = all(v == "absent" for v in reading["pod_cgroups"].values())
            baseline_clean = all(v == "absent" for v in before["pod_cgroups"].values())
            measured = all(v["status"] == "measured" for v in reading["devices"].values())
            if not transition and clean and (not baseline_clean or measured):
                baseline = envelope
            receipt = dict(
                scope_sha256=scope_hash,
                observer_id=str(actor.id),
                baseline=baseline,
                observation=envelope,
                transition_verified=transition,
            )
            u.serving_groups.event(g["id"], evidence.EVENT, receipt)
            u.operations.audit(
                actor,
                d["project_id"],
                "user-serving.incident-device-epoch",
                g["id"],
                dict(scope_sha256=scope_hash, receipt_sha256=digest(receipt)),
            )
            u.commit()
            return receipt
