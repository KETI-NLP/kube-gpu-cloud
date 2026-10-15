"""Pure maintenance patch/readback checks, not scheduling or GPU authority.

The caller owns current target/permission checks and an exclusive durable intent
before a SINGLE API effect. Never retry a lost reply, adopt a different boot, or
interpret uncordon as allocation, physical return or permission to release credit.
"""

import copy
import re
from uuid import UUID


def check(value):
    if not value:
        raise ValueError("PilotSchedulingRestoreRejected")


def _uuid(value):
    check(type(value) is str)
    try:
        check(str(UUID(value)) == value)
    except (ValueError, AttributeError):
        raise ValueError("PilotSchedulingRestoreRejected") from None


def _node(value, node_uid, boot_id=None):
    check(type(value) is dict)
    meta, spec = value.get("metadata"), value.get("spec")
    check(type(meta) is dict and type(spec) is dict)
    check(meta.get("uid") == node_uid)
    name, rv = meta.get("name"), meta.get("resourceVersion")
    check(type(name) is str and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", name))
    check(type(rv) is str and 0 < len(rv) <= 256 and not any(c.isspace() for c in rv))
    check(type(spec.get("unschedulable", False)) is bool)
    if boot_id is not None:
        status = value.get("status")
        check(type(status) is dict and type(status.get("nodeInfo")) is dict)
        check(status["nodeInfo"].get("bootID") == boot_id)
        conditions = status.get("conditions")
        check(type(conditions) is list and all(type(c) is dict for c in conditions))
        ready = [c for c in conditions if c.get("type") == "Ready"]
        check(len(ready) == 1 and ready[0].get("status") == "True")
    return meta, spec


def _shape(spec, cordon_time, *, original=False):
    """Only remove the controller-owned cordon taint; preserve every other key."""
    result = copy.deepcopy(spec)
    result.pop("unschedulable", None)
    taints = result.get("taints", [])
    check(type(taints) is list and all(type(t) is dict for t in taints))
    derived = [t for t in taints if t.get("key") == "node.kubernetes.io/unschedulable"]
    check(len(derived) <= 1 and not (original and derived))
    for taint in derived:
        expected = dict(key="node.kubernetes.io/unschedulable", effect="NoSchedule")
        if "timeAdded" in taint:
            check(cordon_time is not None)
            expected["timeAdded"] = cordon_time
        check(taint == expected)
    remaining = [t for t in taints if t not in derived]
    if remaining:
        result["taints"] = remaining
    else:
        result.pop("taints", None)
    return result


def _inputs(original, current, node_uid, boot_id, cordon_time):
    _uuid(node_uid)
    _uuid(boot_id)
    check(
        cordon_time is None
        or type(cordon_time) is str
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", cordon_time)
    )
    om, ospec = _node(original, node_uid)
    cm, cspec = _node(current, node_uid, boot_id)
    check(om["name"] == cm["name"])
    check(ospec.get("unschedulable", False) is False and cspec.get("unschedulable") is True)
    check(_shape(ospec, None, original=True) == _shape(cspec, cordon_time))
    return cm


def restore_patch(original, current, *, node_uid, boot_id, cordon_time=None):
    """Build an exact CAS patch only; perform no I/O and grant no authority.

    Original means the retained PRE-maintenance node, not a freshly invented
    desired spec. expected boot/time must come from the caller's current review.
    Kubernetes omits unschedulable=false in responses; it is a bool, not a key
    existence requirement. No taints or other spec fields are explicitly edited.
    """
    meta = _inputs(original, current, node_uid, boot_id, cordon_time)
    return [
        dict(op="test", path="/metadata/uid", value=node_uid),
        dict(op="test", path="/metadata/resourceVersion", value=meta["resourceVersion"]),
        dict(op="test", path="/status/nodeInfo/bootID", value=boot_id),
        dict(op="test", path="/spec/unschedulable", value=True),
        dict(op="replace", path="/spec/unschedulable", value=False),
    ]


def verify_restore(original, current, observed, *, node_uid, boot_id, cordon_time=None):
    """Verify same node/boot and retained spec after the original effect.

    Also usable for GET-only inspection after a lost response. Success does not
    prove who applied the patch, and never authorizes another PATCH or refund.
    """
    meta = _inputs(original, current, node_uid, boot_id, cordon_time)
    om, spec = _node(observed, node_uid, boot_id)
    check(om["name"] == meta["name"] and spec.get("unschedulable", False) is False)
    check(_shape(spec, cordon_time) == _shape(original["spec"], None, original=True))
