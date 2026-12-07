"""Real LOCAL calculations/fork; Kubernetes/UIDs are TEST, never GPU authority."""

import copy
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical
from test_publish_live_observation import render_case
from test_render_nri_s1_live_session import fixture as nri_fixture
from test_runtime_observer_process_owner import reject_in_child

from scripts import render_live_observation_publisher as publisher
from scripts import render_nri_s1_live_session as nri
from scripts import runtime_support_capacity as capacity
from scripts.runtime_installer_transport import OriginalInstallerTransport


def resources(cpu="100m", memory="256Mi", limit_cpu="1", limit_memory="1Gi"):
    return dict(
        requests=dict(cpu=cpu, memory=memory), limits=dict(cpu=limit_cpu, memory=limit_memory)
    )


@pytest.fixture
def plan():
    holders = {}
    for i in range(2):
        node = str(uuid4())
        holders[node] = dict(
            apiVersion="v1",
            kind="Pod",
            metadata=dict(name="test-holder-" + str(i), namespace="test-system"),
            spec=dict(
                nodeName="test-node-" + str(i),
                containers=[dict(name="installer", resources=resources())],
            ),
        )
    return capacity.portfolio(holders)


def quota(plan, *, fits=True):
    hard = (
        dict(plan["maximum"])
        if fits
        else {
            "pods": "2",
            "requests.cpu": "1",
            "requests.memory": "1Gi",
            "limits.cpu": "2",
            "limits.memory": "2Gi",
        }
    )
    return dict(
        apiVersion="v1",
        kind="ResourceQuota",
        metadata=dict(
            name="bounded", namespace=plan["namespace"], uid=str(uuid4()), resourceVersion="42"
        ),
        spec=dict(hard=hard),
        status=dict(hard=copy.deepcopy(hard), used={k: "0" for k in hard}),
    )


def test_actual_renderer_resource_projections_include_persistent_init(tmp_path):
    _, _, options = nri_fixture(tmp_path)
    items = nri._build(nri._inputs(**options))
    assert (
        capacity.projection(items[-2]["spec"]["template"]["spec"]) == nri.capacity_specs()["stage"]
    )
    assert capacity.projection(items[-1]["spec"]) == nri.capacity_specs()["session"]
    values = render_case()
    pub = publisher.render(*values)["objects"][-1]
    assert capacity.projection(pub["spec"]) == publisher.capacity_spec()
    s = capacity.pod_usage(items[-1]["spec"])
    assert s["limits.cpu"] == 1 and s["limits.memory"] == 512 * 1024**2
    assert s["requests.cpu"] == Decimal(".1") and s["requests.memory"] == 128 * 1024**2
    assert capacity.pod_usage(pub["spec"])["requests.memory"] == 128 * 1024**2


def test_original_pair_phase_peak_and_minimal_increase_not_a_reservation(plan):
    assert len(plan["phases"]) == 16
    assert plan["maximum"] == {
        "pods": "6",
        "requests.cpu": "0.6",
        "requests.memory": str(1024**3),
        "limits.cpu": "5",
        "limits.memory": str(3584 * 1024**2),
    }
    q = quota(plan, fits=False)
    before = canonical((q, plan))
    report = capacity.assess(plan, q)
    assert report["exceeded"] == ["limits.cpu", "limits.memory", "pods"] and not report["fits"]
    patch = capacity.increase_patch(plan, q)
    assert patch[:3] == [
        dict(op="test", path="/metadata/uid", value=q["metadata"]["uid"]),
        dict(op="test", path="/metadata/resourceVersion", value="42"),
        dict(op="test", path="/spec", value=q["spec"]),
    ]
    assert {p["path"]: p["value"] for p in patch[3:]} == {
        "/spec/hard/pods": "6",
        "/spec/hard/limits.cpu": "5",
        "/spec/hard/limits.memory": str(3584 * 1024**2),
    }
    assert canonical((q, plan)) == before and not report["admission_or_GPU_or_accounting_authority"]


def test_shared_dra_collector_overlaps_both_observers_and_is_counted_once(plan):
    spec = dict(
        containers=[dict(name="export", resources=resources("10m", "32Mi", "250m", "128Mi"))]
    )
    measured = capacity.portfolio(plan["holders"], collector_spec=spec)
    hard = quota(plan, fits=True)
    report = capacity.assess(measured, hard)
    assert report["fits"] is False
    assert Decimal(report["required"]["limits.cpu"]) == Decimal(
        plan["maximum"]["limits.cpu"]
    ) + Decimal(".25")
    assert int(report["required"]["pods"]) == int(plan["maximum"]["pods"]) + 1
    assert all(
        int(row["usage"]["pods"]) == int(old["usage"]["pods"]) + 1
        for row, old in zip(measured["phases"], plan["phases"], strict=True)
    )
    measured["collector_spec"]["containers"][0]["resources"]["limits"]["cpu"] = "500m"
    with pytest.raises(ValueError):
        capacity.assess(measured, hard)


def test_restartable_initializers_accumulate_for_later_classic_and_app():
    def c(name, amount, sidecar=False):
        return dict(name=name, resources=resources(amount, "1Mi", amount, "1Mi")) | (
            {"restartPolicy": "Always"} if sidecar else {}
        )

    spec = dict(
        containers=[c("app", "2")],
        initContainers=[
            c("early", "8"),
            c("side1", "1", True),
            c("later", "9"),
            c("side2", "3", True),
        ],
    )
    # Later classic initializer uses 9+1, while app uses 2+1+3.
    assert capacity.pod_usage(spec)["requests.cpu"] == 10
    assert capacity.pod_usage(spec)["requests.memory"] == 3 * 1024**2


@pytest.mark.parametrize(
    "fault",
    [
        "empty",
        "zero",
        "missing",
        "GPU",
        "pod-level",
        "overhead",
        "claim",
        "ephemeral",
        "duplicate",
        "app-restart",
        "bad-restart",
        "request-limit",
        "negative",
        "bool",
    ],
)
def test_unsupported_or_unbounded_resource_inputs_never_assumed_zero(plan, fault):
    spec = copy.deepcopy(next(iter(plan["holders"].values()))["spec"])
    row = spec["containers"][0]
    if fault == "empty":
        spec["containers"] = []
    elif fault == "zero":
        row["resources"]["limits"]["memory"] = "0"
    elif fault == "missing":
        del row["resources"]["requests"]["cpu"]
    elif fault == "GPU":
        row["resources"]["limits"]["nvidia.com/gpu"] = "1"
    elif fault == "pod-level":
        spec["resources"] = resources()
    elif fault == "overhead":
        spec["overhead"] = {"memory": "1Mi"}
    elif fault == "claim":
        spec["resourceClaims"] = [dict(name="unknown")]
    elif fault == "ephemeral":
        spec["ephemeralContainers"] = [row]
    elif fault == "duplicate":
        spec["initContainers"] = [copy.deepcopy(row)]
    elif fault == "app-restart":
        row["restartPolicy"] = "Always"
    elif fault == "bad-restart":
        spec["initContainers"] = [row | dict(name="init", restartPolicy="Never")]
    elif fault == "request-limit":
        row["resources"]["requests"]["cpu"] = "2"
    elif fault == "negative":
        row["resources"]["requests"]["cpu"] = "-1"
    else:
        row["resources"]["requests"]["cpu"] = True
    with pytest.raises((ValueError, KeyError, TypeError)):
        capacity.pod_usage(spec)


@pytest.mark.parametrize(
    "fault",
    [
        "quota-namespace",
        "quota-scoped",
        "quota-extra",
        "missing-used",
        "old-hard",
        "unknown-UID",
        "held-spec",
        "held-terminal",
        "held-namespace",
        "held-usage",
        "forged-plan",
        "pair-count",
    ],
)
def test_unknown_scope_usage_or_owned_receipt_cannot_discount_future_cost(plan, fault):
    q = quota(plan)
    held = {}
    if fault.startswith("held") or fault == "unknown-UID":
        node, pod = next(iter(plan["holders"].items()))
        held[node] = copy.deepcopy(pod)
        held[node]["metadata"]["uid"] = str(uuid4())
        held[node]["status"] = dict(phase="Running")
        q["status"]["used"] = {k: str(v) for k, v in capacity.pod_usage(pod["spec"]).items()}
    if fault == "quota-namespace":
        q["metadata"]["namespace"] = "other"
    elif fault == "quota-scoped":
        q["spec"]["scopes"] = ["Terminating"]
    elif fault == "quota-extra":
        q["spec"]["hard"]["count/pods"] = "10"
    elif fault == "missing-used":
        del q["status"]["used"]["pods"]
    elif fault == "old-hard":
        q["status"]["hard"]["pods"] = "2"
    elif fault == "unknown-UID":
        held[node]["metadata"]["uid"] = "not-a-UID"
    elif fault == "held-spec":
        held[node]["spec"]["containers"][0]["resources"]["limits"]["cpu"] = "2"
    elif fault == "held-terminal":
        held[node]["status"]["phase"] = "Failed"
    elif fault == "held-namespace":
        held[node]["metadata"]["namespace"] = "other"
    elif fault == "held-usage":
        q["status"]["used"]["pods"] = "0"
    elif fault == "forged-plan":
        plan["maximum"]["limits.cpu"] = "0"
    else:
        plan["holders"].pop(next(iter(plan["holders"])))
    with pytest.raises((ValueError, KeyError, TypeError)):
        capacity.assess(plan, q, held=held)


def test_idle_only_patch_never_shrinks_limits_or_clears_usage(plan):
    q = quota(plan)
    assert capacity.increase_patch(plan, q) == []
    q["status"]["used"]["pods"] = "1"
    with pytest.raises(ValueError):
        capacity.increase_patch(plan, q)
    assert q["status"]["used"]["pods"] == "1"


def test_32_readers_no_mutation_and_reconstructed_plan_is_not_owner(plan):
    q = quota(plan)
    before = canonical((plan, q))
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(lambda _: capacity.assess(plan, q), range(32)))
    assert all(row == rows[0] for row in rows) and canonical((plan, q)) == before
    assert capacity.assess(copy.deepcopy(plan), copy.deepcopy(q)) == rows[0]
    with pytest.raises(ValueError):
        capacity.OriginalSupportCapacity(
            plan,
            {n: SimpleNamespace() for n in plan["holders"]},
            lambda: None,
            str(uuid4()),
            q["metadata"]["uid"],
        )


def make_original(plan, tmp_path, namespace_uid=None):
    """TEST live metadata; concrete local transports, no child/native effects."""
    plan = copy.deepcopy(plan)
    ports, live = {}, {}
    for node, pod in plan["holders"].items():
        pod["spec"]["volumes"] = [
            dict(name="stage", emptyDir=dict(medium="Memory", sizeLimit="256Mi"))
        ]
        pod["spec"]["containers"][0]["volumeMounts"] = [
            dict(name="stage", mountPath="/host/var/lib/gpu-platform/runtime-first-stage-test")
        ]
        uid = str(uuid4())
        row = copy.deepcopy(pod)
        row["metadata"]["uid"] = uid
        row["status"] = dict(
            phase="Running",
            containerStatuses=[
                dict(
                    name="installer",
                    ready=True,
                    restartCount=0,
                    imageID="sha256:" + "a" * 64,
                    state=dict(running=dict(startedAt="TEST")),
                )
            ],
        )
        live[node] = row
        ports[node] = OriginalInstallerTransport(
            (sys.executable,),
            (),
            dict(uid=uid, object=copy.deepcopy(pod), image_id="sha256:" + "a" * 64),
            lambda n=node: copy.deepcopy(live[n]),
            lambda: True,
            "/var/lib/gpu-platform/runtime-pilot-test",
            tmp_path / node,
        )
    plan = capacity.portfolio(plan["holders"])
    q = quota(plan)
    consumed = capacity._sum([capacity.pod_usage(p["spec"]) for p in live.values()])
    q["status"]["used"] = {k: str(v) for k, v in consumed.items()}
    state = dict(
        namespace=dict(metadata=dict(name=plan["namespace"], uid=namespace_uid or str(uuid4()))),
        quota=q,
        limit_ranges=[],
    )
    calls = []

    def read():
        calls.append("GET")
        return copy.deepcopy(state)

    port = capacity.OriginalSupportCapacity(
        plan, ports, read, state["namespace"]["metadata"]["uid"], q["metadata"]["uid"]
    )
    return SimpleNamespace(port=port, state=state, calls=calls, live=live, ports=ports)


@pytest.fixture
def original(plan, tmp_path):
    return make_original(plan, tmp_path)


def test_two_independent_patch_plans_preserve_UID_RV_and_full_spec_CAS(plan):
    # TEST server only: no cluster writes or quota reservation from a read.
    q = quota(plan, fits=False)
    first, second = (capacity.increase_patch(plan, copy.deepcopy(q)) for _ in range(2))

    def apply(patch):
        current = {
            "/metadata/uid": q["metadata"]["uid"],
            "/metadata/resourceVersion": q["metadata"]["resourceVersion"],
            "/spec": q["spec"],
        }
        if any(current[p["path"]] != p["value"] for p in patch if p["op"] == "test"):
            raise ValueError("TEST-CAS-conflict")
        for p in patch[3:]:
            q["spec"]["hard"][p["path"].removeprefix("/spec/hard/")] = p["value"]
        q["metadata"]["resourceVersion"] = "43"

    apply(first)
    accepted = canonical(q)
    with pytest.raises(ValueError, match="TEST-CAS-conflict"):
        apply(second)
    assert canonical(q) == accepted and all(v == "0" for v in q["status"]["used"].values())


def test_current_original_holders_discounted_only_once_before_existing_admission(original):
    p = original
    report = p.port.preflight()
    assert (
        report["fits"] and report["remaining"]["pods"] == "4" and report["required"]["pods"] == "6"
    )
    assert len(report["original_held_UIDs"]) == 2 and p.calls == ["GET", "GET"]
    assert all(t.child is None for t in p.ports.values())
    assert not report["admission_or_GPU_or_accounting_authority"]
    p.state["quota"]["status"]["used"]["pods"] = "3"
    with pytest.raises(ValueError):
        p.port.preflight()


@pytest.mark.parametrize(
    "fault",
    [
        "namespace",
        "quota",
        "limits",
        "revoked-holder",
        "late-read",
        "mutable-read",
        "plan",
        "fork",
        "thread",
    ],
)
def test_current_race_restart_or_changed_original_fails_without_any_child(
    original, fault, monkeypatch
):
    p = original
    if fault == "namespace":
        p.state["namespace"]["metadata"]["uid"] = str(uuid4())
    elif fault == "quota":
        p.state["quota"]["metadata"]["uid"] = str(uuid4())
    elif fault == "limits":
        p.state["limit_ranges"] = [dict(kind="LimitRange")]
    elif fault == "revoked-holder":
        next(iter(p.live.values()))["metadata"]["uid"] = str(uuid4())
    elif fault in ("late-read", "mutable-read"):
        original_read = p.port.read_state
        calls = []

        def changed():
            calls.append(1)
            if len(calls) == 2:
                p.state["quota"]["metadata"]["resourceVersion"] = "43"
            return p.state if fault == "mutable-read" else original_read()

        p.port.read_state = changed
        p.port.pin = p.port._policy()  # Explicit TEST provider setup, not real port mutation.
    elif fault == "plan":
        p.port.plan["maximum"]["pods"] = "0"
    elif fault == "fork":
        reject_in_child(p.port.preflight, "OriginalSupportCapacityRejected")
        assert not p.calls
        return
    else:
        with ThreadPoolExecutor(1) as pool:
            with pytest.raises(ValueError):
                pool.submit(p.port.preflight).result()
        assert not p.calls
        return
    with pytest.raises(ValueError):
        p.port.preflight()
    assert all(t.child is None for t in p.ports.values())
