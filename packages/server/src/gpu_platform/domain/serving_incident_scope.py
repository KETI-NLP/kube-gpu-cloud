"""Current registered device candidates, never historical allocation or host proof."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.release_authority import registration as release_registration


def registered_scope(group, rows, gpu_count):
    runtime = group["binding"]["user_runtime"]
    nodes = sorted(runtime["nodes"], key=lambda node: node["rank"])
    heads = []
    active: dict[str, dict[str, list]] = {"allocation": {}, "release": {}}
    for kind in ("allocation", "release"):
        for row in rows[kind]:
            source_scope = row["body"].get("serving_scope")
            if source_scope and source_scope != {
                "deployment_id": str(group["deployment_id"]),
                "scope_id": runtime.get("scope_id"),
            }:
                continue
            registration = row["body"]["registration"]
            pin = dict(
                source_id=str(row["id"]),
                epoch=str(row["epoch"]),
                revision=row["revision"],
                revoked=row["revoked"],
                registration_sha256=digest(row["body"]),
            )
            heads.append(dict(kind=kind, **pin))
            if not row["revoked"]:
                active[kind].setdefault(registration["scope"]["node_uid"], []).append((row, pin))
    candidates, reasons = [], []
    for node in nodes:
        pairs = [active[kind].get(str(node["uid"]), []) for kind in ("allocation", "release")]
        # A deployment-specific DRA source is the allocation authority for its scoped
        # claim. Retain all heads for review; ambiguity among scoped sources fails closed.
        scoped = [pair for pair in pairs[0] if pair[0]["body"].get("serving_scope")]
        if scoped:
            pairs[0] = scoped
        reason = None
        if any(len(values) != 1 for values in pairs):
            reason = "ExactlyOneCurrentSourcePairRequired"
        else:
            (allocation, a_pin), (release, r_pin) = (values[0] for values in pairs)
            a, r = allocation["body"]["registration"], release["body"]["registration"]
            try:
                allocation_registration(allocation["body"])
                release_registration(release["body"])
                valid = all(
                    str(row["id"]) == body["source_id"]
                    and str(row["epoch"]) == body["epoch"]
                    and row["revision"] == body["revision"]
                    and row["tenant_id"] == group["tenant_id"]
                    and row["project_id"] == group["project_id"]
                    for row, body in ((allocation, a), (release, r))
                )
                valid = valid and (
                    a["scope"] == r["scope"]
                    and a["scope"]["cluster_uid"] == runtime["cluster_uid"]
                    and a["scope"]["node_uid"] == str(node["uid"])
                    and all(a[key] != r[key] for key in ("source_id", "principal", "public_key"))
                    and a["authority_binding"] == r["authority_binding"]
                    and a["devices"] == r["devices"]
                    and r["capabilities"] == ["operational_release"]
                    and bool(a["devices"])
                )
                if not valid:
                    reason = "SourcePairScopeOrIndependenceMismatch"
            except (KeyError, TypeError, ValueError):
                reason = "InvalidSourceRegistration"
            if reason is None:
                candidates.append(
                    dict(
                        rank=node["rank"],
                        node_uid=str(node["uid"]),
                        boot_id=a["scope"]["boot_id"],
                        device_uuids=list(a["devices"]),
                        authority_binding=a["authority_binding"],
                        allocation_source=a_pin,
                        release_source=r_pin,
                    )
                )
        if reason:
            reasons.append(dict(rank=node["rank"], reason=reason))
    coverage = (
        len(candidates) == len(nodes)
        and bool(nodes)
        and gpu_count % len(nodes) == 0
        and all(len(c["device_uuids"]) == gpu_count // len(nodes) for c in candidates)
    )
    if not reasons and not coverage:
        reasons.append(dict(reason="ReservedGPUCoverageMismatch"))
    return dict(
        profile="incident-registered-device-scope/v1",
        candidates=candidates,
        source_heads=heads,
        ready_for_host_verification=coverage and not reasons,
        reasons=reasons,
        host_verified=False,
        historical_allocation_verified=False,
    )
