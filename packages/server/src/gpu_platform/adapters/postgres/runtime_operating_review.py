"""Original operating history retention on the current locked policy UoW only."""

import json

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_operating_review as contract

from gpu_platform.adapters.postgres.allocation_authority import AllocationAuthority
from gpu_platform.adapters.postgres.release_authority import ReleaseAuthority
from gpu_platform.domain.serving_metering import require


def _body(row):
    raw = bytes(row["body"])
    value = json.loads(raw)
    require(raw == canonical(value), "OperatingHistoryChanged")
    return value


def _sources(connection, group, policy):
    # Same ordering on every pin/return/review; locks exclude epoch/key/revoke
    # changes until commit. Registering a source is not return authorization.
    for kind in ("allocation", "release"):
        expected = policy[kind + "_source"]
        r = expected["registration"]
        row = connection.execute(
            f"SELECT * FROM control.{kind}_authority_sources WHERE id=%s FOR SHARE",
            (r["source_id"],),
        ).fetchone()
        require(
            row is not None
            and not row["revoked"]
            and row["body"] == expected
            and row["revision"] == r["revision"]
            and str(row["epoch"]) == r["epoch"]
            and row["tenant_id"] == group["tenant_id"]
            and row["project_id"] == group["project_id"],
            "OperatingSourceNotCurrent",
        )


def _current(connection, group, query, state):
    """Exact accepted current source/head/raw, not merely matching SHA strings."""
    rank = query["reference"]["rank"]
    closed = state["gpu_allocation_close"]
    allocation = closed["snapshot"]["allocation"]
    allocations = [
        r for r in AllocationAuthority(connection).current(group, lock=True) if r["rank"] == rank
    ]
    require(len(allocations) == 1, "OperatingAllocationNotCurrent")
    actual = allocations[0]
    require(
        {k: v for k, v in actual.items() if k not in {"source", "raw"}} == allocation,
        "OperatingAllocationNotCurrent",
    )
    policy = state["gpu_operating_policy"]
    require(
        actual["source"]["source_id"] == policy["allocation_source"]["registration"]["source_id"]
        and actual["raw"]["raw_hash"] == digest(closed["snapshot"])
        and actual["raw"]["session_id"] == closed["snapshot"]["session_id"]
        and actual["raw"]["sequence"] == closed["snapshot"]["sequence"]
        and actual["raw"]["registration_digest"] == digest(policy["allocation_source"]),
        "OperatingAllocationNotCurrent",
    )
    facts = [
        r
        for r in ReleaseAuthority(connection).current(group, lock=True)
        if r["allocation"]["rank"] == rank and r["capability"] == "operational_release"
    ]
    require(len(facts) == 1, "OperatingReturnNotCurrent")
    actual, original = facts[0], state["gpu_operational_facts"][-1]
    require(
        actual["allocation"] == allocation
        and actual["evidence"] == original["fact"]["evidence"]
        and actual["observed_at"] == original["fact"]["observed_at"]
        and actual["raw"]["raw_hash"] == digest(original["fact"])
        and actual["raw"]["session_id"] == policy["release_session_id"]
        and actual["raw"]["sequence"] == original["fact"]["sequence"]
        and actual["raw"]["registration_digest"] == digest(policy["release_source"]),
        "OperatingReturnNotCurrent",
    )


def retain(unit, actor, group, query):
    state = contract.replay(query)
    ref = query["reference"]
    require(
        ref["group_id"] == str(group["id"]) and ref["attempt_id"] == str(group["attempt_id"]),
        "OperatingScopeMismatch",
    )
    _sources(unit.conn, group, state["gpu_operating_policy"])
    c = unit.conn
    pin = c.execute(
        "SELECT * FROM control.runtime_operating_pins WHERE group_id=%s AND rank=%s",
        (group["id"], ref["rank"]),
    ).fetchone()
    # Nonce/phase are fresh request data, never part of immutable prefix identity.
    body = {k: query[k] for k in ("reference", "journal")}
    changed = False
    if query["mode"] == "pin":
        if pin is None:
            require(query["phase"] == "NewAdmission", "OperatingProspectivePinRequired")
            # Current policy checks already ran under the original group locks.
            # No conversion of reported/allocated/Unknown subjects to a new basis.
            require(
                not c.execute(
                    "SELECT 1 FROM control.allocation_authority_snapshots WHERE group_id=%s AND rank=%s LIMIT 1",
                    (group["id"], ref["rank"]),
                ).fetchone(),
                "OperatingProspectivePinRequired",
            )
            require(
                not unit.serving_metering.latest(group["id"]), "OperatingProspectivePinRequired"
            )
            c.execute(
                """INSERT INTO control.runtime_operating_pins
                (group_id,rank,target_sha256,body_hash,body,actor_id,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (
                    group["id"],
                    ref["rank"],
                    ref["target_sha256"],
                    digest(body),
                    canonical(body),
                    actor.id,
                    unit.credit_management.now(),
                ),
            )
            changed = True
        else:
            require(
                pin["target_sha256"] == ref["target_sha256"]
                and _body(pin) == body
                and pin["body_hash"] == digest(body),
                "OperatingPinConflict",
            )
    else:
        require(pin is not None, "OperatingProspectivePinRequired")
        pinned = _body(pin)
        require(pin["body_hash"] == digest(pinned), "OperatingHistoryChanged")
        contract.extends(pinned, query)
        from gpu_platform.domain.serving_metering import timestamp

        require(
            pin["created_at"]
            <= timestamp(state["gpu_allocation_open"]["snapshot"]["allocation"]["started_at"]),
            "OperatingProspectivePinRequired",
        )
        _current(c, group, query, state)
        old = c.execute(
            "SELECT * FROM control.runtime_operating_returns WHERE group_id=%s AND rank=%s AND journal_sha256=%s",
            (group["id"], ref["rank"], digest(query["journal"])),
        ).fetchone()
        if old:
            require(
                _body(old) == body
                and old["journal_sha256"] == digest(query["journal"])
                and old["fact_hash"] == digest(state["gpu_operational_facts"][-1]["fact"]),
                "OperatingReturnConflict",
            )
        else:
            latest = c.execute(
                "SELECT * FROM control.runtime_operating_returns WHERE group_id=%s AND rank=%s "
                "ORDER BY journal_sequence DESC LIMIT 1",
                (group["id"], ref["rank"]),
            ).fetchone()
            if latest:
                previous = _body(latest)
                require(
                    digest(previous["journal"]) == latest["journal_sha256"],
                    "OperatingHistoryChanged",
                )
                contract.extends(previous, query)
                require(
                    state["sequence"] > latest["journal_sequence"]
                    and digest(state["gpu_operational_facts"][-1]["fact"]) != latest["fact_hash"],
                    "OperatingReturnConflict",
                )
            retained = c.execute(
                "SELECT coalesce(sum(octet_length(body)),0) n FROM control.runtime_operating_returns "
                "WHERE group_id=%s AND rank=%s",
                (group["id"], ref["rank"]),
            ).fetchone()["n"]
            require(
                retained + len(pin["body"]) + len(canonical(body)) <= contract.MAX_BYTES,
                "OperatingHistoryCapacity",
            )
            c.execute(
                """INSERT INTO control.runtime_operating_returns
                (group_id,rank,journal_sha256,journal_sequence,fact_hash,body,actor_id) VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (
                    group["id"],
                    ref["rank"],
                    digest(query["journal"]),
                    state["sequence"],
                    digest(state["gpu_operational_facts"][-1]["fact"]),
                    canonical(body),
                    actor.id,
                ),
            )
            changed = True
    if changed:
        unit.operations.audit(
            actor,
            group["project_id"],
            "runtime-operating." + query["mode"],
            group["deployment_id"],
            {
                "group_id": str(group["id"]),
                "rank": ref["rank"],
                "journal_sha256": digest(query["journal"]),
            },
        )
    return state


def current(connection, group):
    """Recheck ORIGINAL retained bytes and current raw heads in the caller's UoW.

    Group/policy locks are owned by the existing settlement service. Immutable
    rows cannot be rewritten and source/head SHARE locks survive through commit.
    This projection is not, by itself, settlement or native claim authority.
    """
    from gpu_platform.domain.serving_metering import timestamp

    result = []
    for rank in (0, 1):
        pin = connection.execute(
            "SELECT * FROM control.runtime_operating_pins WHERE group_id=%s AND rank=%s",
            (group["id"], rank),
        ).fetchone()
        returned = connection.execute(
            "SELECT * FROM control.runtime_operating_returns WHERE group_id=%s AND rank=%s "
            "ORDER BY journal_sequence DESC LIMIT 1",
            (group["id"], rank),
        ).fetchone()
        require(pin is not None and returned is not None, "OperatingOriginalHistoryRequired")
        before, after = _body(pin), _body(returned)
        # Nonce is internal replay framing, not a newly authenticated request.
        framing = dict(profile=contract.PROFILE, nonce=str(group["id"]))
        contract.replay(dict(**framing, **before, mode="pin", phase="NewAdmission"))
        query = dict(**framing, **after, mode="return", phase="Owned")
        state = contract.replay(query)
        contract.extends(before, query)
        require(
            pin["body_hash"] == digest(before)
            and pin["target_sha256"] == after["reference"]["target_sha256"]
            and returned["journal_sha256"] == digest(after["journal"])
            and returned["journal_sequence"] == state["sequence"]
            and returned["fact_hash"] == digest(state["gpu_operational_facts"][-1]["fact"]),
            "OperatingHistoryChanged",
        )
        allocation = state["gpu_allocation_close"]["snapshot"]["allocation"]
        ref = after["reference"]
        require(
            ref["group_id"] == str(group["id"])
            and ref["attempt_id"] == str(group["attempt_id"])
            and ref["rank"] == rank
            and pin["created_at"] <= timestamp(allocation["started_at"]),
            "OperatingProspectivePinRequired",
        )
        _sources(connection, group, state["gpu_operating_policy"])
        _current(connection, group, query, state)
        original = state["gpu_operational_facts"][-1]
        result.append(
            {
                "rank": rank,
                "reference": ref,
                "allocation": allocation,
                "fact": original["fact"],
                "journal_key": after["journal"]["journal_key"],
                "target_sha256": ref["target_sha256"],
                "pin_sha256": pin["body_hash"],
                "operating_policy_sha256": digest(state["gpu_operating_policy"]),
                "operating_journal_sha256": returned["journal_sha256"],
            }
        )
    require(result[0]["target_sha256"] != result[1]["target_sha256"], "OperatingTargetDuplicate")
    return result
