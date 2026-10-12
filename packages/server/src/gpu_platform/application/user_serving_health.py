"""Bounded current dependency/UID checks; observations never authorize accounting release."""

from datetime import timedelta
from uuid import UUID

from gpu_platform.application.serving_groups import stop_group
from gpu_platform.domain.models import Problem

SAFE_HEALTH_CODES = frozenset(
    {
        "UserServingScopeBudgetChanged",
        "UserServingScopeBudgetExceeded",
        "UserServingScopeResourcesChanged",
        "ServingScopeUnavailable",
        "ServingScopeChanged",
        "ServingUidChanged",
        "ServingOwnershipChanged",
        "UserServingRouteExpired",
        "UserServingDependenciesInvalid",
        "UserServingWebhookChanged",
        "UserServingRuntimeClassChanged",
        "UserServingRouteChanged",
        "UserServingPlacementInactive",
        "UserServingPlacementCatalogChanged",
        "UserServingWitnessChanged",
        "ServingObservationInvalid",
        "ServingResponseTimeout",
        "ServingResponseTooLarge",
        "ServingResponseType",
        "ServingResponseEncoding",
        "UserServingManifestChanged",
        "ServingGraphTooLarge",
    }
)


def safe_health_error(error):
    # Only closed INTERNAL codes, never arbitrary code/message, remote bodies,
    # tracebacks, URL, credentials or user-controlled exception attributes.
    return (
        error.code
        if isinstance(error, Problem) and error.code in SAFE_HEALTH_CODES
        else "UnclassifiedHealthFailure"
    )


def reconcile_health(worker):
    changed = 0
    for candidate in worker.candidates():
        with worker.uow() as u:
            actor, d, group, workload = worker.lock(u, candidate)
            previous = u.serving_drains.health(group["id"])
            now = u.credit_management.now()
            if (
                group["state"] != "Submitted"
                or workload["desired"] != "Run"
                or previous
                and now < previous["created_at"] + timedelta(seconds=5)
            ):
                continue
            backend = u.serving_backends.latest(actor.tenant_id, d["id"])
        # No database transaction or lock spans these external reads.
        reason = None
        observation = None
        valid_graph = None
        error_code = None
        try:
            observation = worker.runtime.health(group)
            if (
                set(observation) != {"state", "pod_uids", "endpoint_ready", "lws_uid"}
                or observation["state"] not in {"Pending", "GroupReady"}
                or observation["endpoint_ready"] is not False
                or observation["lws_uid"] != str(group["lws_uid"])
                or not isinstance(observation["pod_uids"], list)
                or len(observation["pod_uids"]) > 2
                or len(set(observation["pod_uids"])) != len(observation["pod_uids"])
            ):
                raise ValueError("invalid current graph")
            for uid in observation["pod_uids"]:
                UUID(uid)
            if observation["state"] == "GroupReady" and len(observation["pod_uids"]) != 2:
                raise ValueError("incomplete ready graph")
            valid_graph = observation
            pinned = previous["body"].get("pinned_pod_uids", []) if previous else []
            if backend and backend["descriptor"].get("contract") == "user-serving-json-backend-v1":
                pinned = backend["witness"]["pod_uids"]
            was_ready = previous and previous["body"].get("was_ready")
            if (
                pinned
                and set(pinned) != set(observation["pod_uids"])
                or was_ready
                and observation["state"] != "GroupReady"
            ):
                raise ValueError("rank lost, replaced or no longer ready")
        except Exception as error:
            reason = "CurrentDependenciesOrRanksUnverified"
            error_code = safe_health_error(error)
        with worker.uow() as u:
            actor, d, current, workload = worker.lock(u, candidate)
            latest = u.serving_drains.health(current["id"])
            if (
                current["id"] != group["id"]
                or current["lws_uid"] != group["lws_uid"]
                or current["state"] != "Submitted"
                or workload["desired"] != "Run"
                or (latest["position"] if latest else None)
                != (previous["position"] if previous else None)
            ):
                continue
            if u.credit_management.now() >= now + timedelta(seconds=5):
                reason = "HealthObservationExpired"
            # Preserve even a structurally valid replacement graph that triggers stop.
            # Metering must enumerate every observed Pod, including after worker restart.
            # This journal proves identity only, never allocation times or physical release.
            if valid_graph is not None:
                u.serving_groups.event(current["id"], "UidGraphObserved", valid_graph)
            if reason:
                stop_group(u, actor, d, "Cancelled")
                body = {"healthy": False, "reason": reason}
                if error_code is not None:
                    body["error_code"] = error_code
                changed += 1
            else:
                assert observation is not None
                body = {
                    **observation,
                    "healthy": True,
                    "pinned_pod_uids": pinned
                    or (observation["pod_uids"] if len(observation["pod_uids"]) == 2 else []),
                    "was_ready": bool(was_ready or observation["state"] == "GroupReady"),
                }
            u.serving_groups.event(current["id"], "UserHealthObserved", body)
            u.commit()
    return changed
