"""Original two-node support capacity, never tenant/GPU/Credit accounting.

Closed CPU/memory profile for explicit holder + existing NRI/publisher Pods.
No CREATE, quota mutation, owner adoption, refund or reservation. Kubernetes
still owns atomic Pod admission; a passing read can race subsequent consumers.
"""

import itertools
import json
import os
import threading
from decimal import Decimal

from gpu_platform.domain.serving_resource_budget import quantity
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

PROFILE = "gpu-platform-original-support-capacity/v1"
KEYS = frozenset({"pods", "requests.cpu", "requests.memory", "limits.cpu", "limits.memory"})


def check(value):
    if not value:
        raise ValueError("OriginalSupportCapacityRejected")


def projection(spec):
    """Resource-only declaration; excludes identities, credentials and authority."""
    check(type(spec) is dict)
    check(
        not any(
            spec.get(k) for k in ("resources", "overhead", "resourceClaims", "ephemeralContainers")
        )
    )
    result: dict[str, list[dict]] = {}
    names = set()
    for field in ("containers", "initContainers"):
        rows = spec.get(field, [])
        check(type(rows) is list and len(rows) <= 32)
        check(bool(rows) if field == "containers" else True)
        result[field] = []
        for row in rows:
            name = row["name"]
            check(type(name) is str and bool(name) and name not in names)
            names.add(name)
            check(row.get("restartPolicy") in (None, "Always"))
            check(field == "initContainers" or row.get("restartPolicy") is None)
            raw = row["resources"]
            check(type(raw) is dict and set(raw) == {"requests", "limits"})
            for kind in ("requests", "limits"):
                check(type(raw[kind]) is dict and set(raw[kind]) == {"cpu", "memory"})
                for resource in ("cpu", "memory"):
                    check(
                        0 < quantity(raw["requests"][resource]) <= quantity(raw["limits"][resource])
                    )
            result[field].append(
                dict(name=name, resources=json.loads(canonical(raw)))
                | ({"restartPolicy": "Always"} if row.get("restartPolicy") == "Always" else {})
            )
    return result


def pod_usage(spec):
    """v1.35 container aggregation including cumulative restartable init cost.

    No Pod-level/in-place resize/overhead/default inference in this profile.
    Explicit resources are required and actual renderer projections are bound.
    """
    spec = projection(spec)
    result = {"pods": Decimal(1)}
    for kind in ("requests", "limits"):
        for resource in ("cpu", "memory"):
            running = sum(
                (quantity(c["resources"][kind][resource]) for c in spec["containers"]), Decimal(0)
            )
            sidecars, peak = Decimal(0), Decimal(0)
            for container in spec["initContainers"]:
                amount = quantity(container["resources"][kind][resource])
                if container.get("restartPolicy") == "Always":
                    sidecars += amount
                    running += amount
                    amount = sidecars
                else:
                    amount += sidecars
                peak = max(peak, amount)
            result[kind + "." + resource] = max(running, peak)
    return result


def _sum(rows):
    return {k: sum((r[k] for r in rows), Decimal(0)) for k in KEYS}


def _text(value):
    return format(value.normalize(), "f")


def portfolio(holders, *, collector_spec=None):
    """All permitted source-stage/session/publisher phases; no fake Group IDs."""
    from scripts.render_live_observation_publisher import capacity_spec as publisher_spec
    from scripts.render_nri_s1_live_session import capacity_specs as nri_specs

    check(type(holders) is dict and len(holders) == 2)
    for node in holders:
        uuid(node)
    usage = {node: pod_usage(pod["spec"]) for node, pod in holders.items()}
    namespaces = {p["metadata"]["namespace"] for p in holders.values()}
    check(len(namespaces) == 1 and len({p["metadata"]["name"] for p in holders.values()}) == 2)
    check(all(p.get("apiVersion") == "v1" and p.get("kind") == "Pod" for p in holders.values()))
    templates = nri_specs()
    stage, session, publisher = (
        pod_usage(p) for p in (templates["stage"], templates["session"], publisher_spec())
    )
    # The DRA export Jobs run one at a time, but may overlap either node's
    # observer/publisher. Use the rendered Job's Pod resources, including init.
    collector = projection(collector_spec) if collector_spec is not None else None
    fixed = list(usage.values())
    if collector is not None:
        fixed.append(pod_usage(collector))
    phases = {
        "absent": [],
        "stage": [stage],
        "session": [session],
        "publishing": [session, publisher],
    }
    rows = []
    nodes = sorted(holders)
    for values in itertools.product(phases, repeat=2):
        total = _sum([*fixed, *(u for p in values for u in phases[p])])
        rows.append(
            dict(
                phases=dict(zip(nodes, values, strict=True)),
                usage={k: _text(v) for k, v in total.items()},
            )
        )
    maximum = {k: _text(max(Decimal(r["usage"][k]) for r in rows)) for k in KEYS}
    plan = dict(
        profile=PROFILE,
        namespace=next(iter(namespaces)),
        holders=json.loads(canonical(holders)),
        maximum=maximum,
        phases=rows,
        snapshot_is_not_reservation=True,
        admission_or_GPU_or_accounting_authority=False,
    )
    if collector is not None:
        plan["collector_spec"] = collector
    return plan


def assess(plan, quota, *, held=None):
    """Current aggregate plus remaining plan. Never subtract an unknown Pod."""
    check(plan == portfolio(plan["holders"], collector_spec=plan.get("collector_spec")))
    check(quota.get("apiVersion") == "v1" and quota.get("kind") == "ResourceQuota")
    check(
        quota["metadata"]["namespace"] == plan["namespace"]
        and not quota["metadata"].get("deletionTimestamp")
    )
    check(not quota["spec"].get("scopes") and not quota["spec"].get("scopeSelector"))
    hard = quota["spec"]["hard"]
    check(
        set(hard) == KEYS
        and quota["status"]["hard"] == hard
        and set(quota["status"]["used"]) == KEYS
    )
    used = {k: quantity(v) for k, v in quota["status"]["used"].items()}
    held = {} if held is None else held
    check(type(held) is dict and set(held) <= set(plan["holders"]))
    known = []
    uids = set()
    for node, pod in held.items():
        expected = plan["holders"][node]
        check(
            pod["spec"] == expected["spec"]
            and pod["metadata"]["name"] == expected["metadata"]["name"]
        )
        check(
            pod["metadata"]["namespace"] == plan["namespace"]
            and not pod["metadata"].get("deletionTimestamp")
        )
        uid = pod["metadata"]["uid"]
        uuid(uid)
        check(uid not in uids and pod["status"]["phase"] == "Running")
        uids.add(uid)
        known.append(pod_usage(pod["spec"]))
    deducted = _sum(known)
    check(all(used[k] >= deducted[k] for k in KEYS))
    remaining = {k: Decimal(plan["maximum"][k]) - deducted[k] for k in KEYS}
    required = {k: used[k] + remaining[k] for k in KEYS}
    reasons = sorted(k for k in KEYS if required[k] > quantity(hard[k]))
    return dict(
        profile=PROFILE,
        plan_sha256=digest(plan),
        fits=not reasons,
        exceeded=reasons,
        required={k: _text(v) for k, v in required.items()},
        remaining={k: _text(v) for k, v in remaining.items()},
        original_held_UIDs=sorted(uids),
        snapshot_is_not_reservation=True,
        admission_or_GPU_or_accounting_authority=False,
    )


def increase_patch(plan, quota):
    """Pure minimum increase for an idle support namespace, UID/RV/full-spec CAS.

    Caller performs current scope/access review, server dry-run, intent and ONE
    PATCH. No retries, unbounded quota, tenant quota or usage/status edit here.
    """
    result = assess(plan, quota)
    check(all(quantity(v) == 0 for v in quota["status"]["used"].values()))
    meta = quota["metadata"]
    uuid(meta["uid"])
    check(type(meta["resourceVersion"]) is str and bool(meta["resourceVersion"]))
    changes = [
        dict(op="replace", path="/spec/hard/" + k, value=result["required"][k])
        for k in result["exceeded"]
    ]
    if not changes:
        return []
    return [
        dict(op="test", path="/metadata/uid", value=meta["uid"]),
        dict(op="test", path="/metadata/resourceVersion", value=meta["resourceVersion"]),
        dict(op="test", path="/spec", value=json.loads(canonical(quota["spec"]))),
        *changes,
    ]


class OriginalSupportCapacity:
    """Deny-only read through SAME original installer transports before reserve."""

    def __init__(self, plan, originals, read_state, namespace_uid, quota_uid):
        from scripts.runtime_installer_transport import OriginalInstallerTransport

        check(plan == portfolio(plan["holders"], collector_spec=plan.get("collector_spec")))
        check(set(originals) == set(plan["holders"]))
        check(
            all(type(p) is OriginalInstallerTransport for p in originals.values())
            and callable(read_state)
        )
        uuid(namespace_uid)
        uuid(quota_uid)
        self.plan = json.loads(canonical(plan))
        self.originals, self.read_state = dict(originals), read_state
        self.namespace_uid, self.quota_uid = namespace_uid, quota_uid
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.pin = self._policy()

    def _policy(self):
        return (
            digest(self.plan),
            tuple((n, id(p)) for n, p in self.originals.items()),
            id(self.read_state),
            self.namespace_uid,
            self.quota_uid,
        )

    def _owner(self):
        check(
            (self.pid, self.tid) == (os.getpid(), threading.get_native_id())
            and self.pin == self._policy()
        )

    def preflight(self):
        self._owner()
        held = json.loads(canonical({n: p.current() for n, p in self.originals.items()}))
        before = json.loads(canonical(self.read_state()))
        self._owner()
        check(
            set(before) == {"namespace", "quota", "limit_ranges"} and before["limit_ranges"] == []
        )
        namespace, quota = before["namespace"], before["quota"]
        check(
            namespace["metadata"]["uid"] == self.namespace_uid
            and namespace["metadata"]["name"] == self.plan["namespace"]
            and not namespace["metadata"].get("deletionTimestamp")
        )
        check(quota["metadata"]["uid"] == self.quota_uid)
        for node, transport in self.originals.items():
            check(held[node]["metadata"]["uid"] == transport.holder["uid"])
        result = assess(self.plan, quota, held=held)
        check(result["fits"])
        check(canonical(self.read_state()) == canonical(before))
        check(canonical({n: p.current() for n, p in self.originals.items()}) == canonical(held))
        self._owner()
        return result
