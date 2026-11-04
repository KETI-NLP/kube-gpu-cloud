"""Derive retired source epochs from immutable registrations, not a boot edit.

This is a central credential-generation fact, not a native launch fence or GPU
return. Diagnostics remain available while a handover is incomplete.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.release_authority import registration as release_registration


def check(value):
    if not value:
        raise ValueError("IncidentSourceHandoverIncomplete")


def registration(body, pin, candidate, cluster_uid, kind):
    (allocation_registration if kind == "allocation" else release_registration)(body)
    r = body["registration"]
    check(digest(body) == pin["registration_sha256"])
    check(
        (r["source_id"], r["epoch"], r["revision"])
        == (pin["source_id"], pin["epoch"], pin["revision"])
    )
    check(
        r["scope"]
        == dict(
            cluster_uid=cluster_uid, node_uid=candidate["node_uid"], boot_id=candidate["boot_id"]
        )
    )
    check(sorted(r["devices"]) == sorted(candidate["device_uuids"]))
    return r


def derive(cluster_uid, before, current, records):
    result = dict(
        profile="incident-source-handover/v1",
        node_uid=current["node_uid"],
        rank=current["rank"],
        before_boot_id=before["boot_id"],
        current_boot_id=current["boot_id"],
        ready=False,
        sources=[],
        native_fence_verified=False,
        device_reaccepted=False,
    )
    try:
        check(before["rank"] == current["rank"] and before["node_uid"] == current["node_uid"])
        check(before["boot_id"] != current["boot_id"])
        check(sorted(before["device_uuids"]) == sorted(current["device_uuids"]))
        sources = []
        for kind in ("allocation", "release"):
            old_pin, pin = before[kind + "_source"], current[kind + "_source"]
            rows = records[kind]
            old = registration(rows["before_registration"], old_pin, before, cluster_uid, kind)
            new = registration(rows["current_registration"], pin, current, cluster_uid, kind)
            live, retired = rows["current_source"], rows["before_source"]
            check(live is not None and retired is not None)
            check(not live["revoked"] and not pin["revoked"])
            check(
                (str(live["id"]), str(live["epoch"]), live["revision"], digest(live["body"]))
                == (pin["source_id"], pin["epoch"], pin["revision"], pin["registration_sha256"])
            )
            if old_pin["source_id"] == pin["source_id"]:
                check(retired == live)
                check(str(retired["epoch"]) == pin["epoch"])
                check(pin["epoch"] != old_pin["epoch"] and pin["revision"] > old_pin["revision"])
                check(new["public_key"] != old["public_key"])
                disposition = "SupersededEpoch"
            else:
                check(retired["revoked"] is True)
                disposition = "RevokedSource"
            sources.append(
                dict(
                    kind=kind,
                    before=old_pin,
                    current=pin,
                    disposition=disposition,
                    old_credential_current=False,
                )
            )
        result.update(ready=True, sources=sources, reason=None)
    except (ValueError, TypeError, KeyError):
        result["reason"] = "OriginalRegistrationOrRetiredEpochRequired"
    return result
