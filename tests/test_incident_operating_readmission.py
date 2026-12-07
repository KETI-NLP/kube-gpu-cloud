"""Decision after original history replay. The node projections here are synthetic."""

from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.application.serving_incident_resolution import original_operating_return
from gpu_platform.domain.models import Problem


@pytest.fixture
def returned():
    group = dict(id=uuid4(), attempt_id=uuid4())
    cluster = str(uuid4())
    candidates, histories = [], []
    for rank in (0, 1):
        node, boot, pod, device = [str(uuid4()) for _ in range(4)]
        candidate = dict(node_uid=node, boot_id=boot, device_uuids=[device], rank=rank)
        reference = dict(
            group_id=str(group["id"]),
            attempt_id=str(group["attempt_id"]),
            cluster_uid=cluster,
            node_uid=node,
            boot_id=boot,
            rank=rank,
        )
        allocation = dict(
            **candidate,
            pod_uid=pod,
            generation=1,
            gpu=1,
            started_at="2026-12-03T00:00:00+00:00",
            ended_at="2026-12-03T00:00:10+00:00",
        )
        histories.append(
            dict(
                rank=rank,
                reference=reference,
                allocation=allocation,
                fact={"rank": rank},
                journal_key=str(uuid4()),
                pin_sha256="a" * 64,
                operating_journal_sha256="b" * 64,
            )
        )
        candidates.append(candidate)
    target = dict(
        cluster_uid=cluster,
        evidence_counts=dict(runtime_operating_pins=2, runtime_operating_returns=2),
        invocation_exposure={"slot": None},
        registered_device_scope=dict(ready_for_host_verification=True, candidates=candidates),
    )
    unit = SimpleNamespace(
        serving_metering=SimpleNamespace(operating_histories_current=lambda _: histories),
        serving_incidents=SimpleNamespace(
            has_only_original_allocations=lambda _: True,
            original_source_identities=lambda _: [
                dict(id=str(i), principal=str(i), key=str(i)) for i in range(4)
            ],
        ),
        serving_invocations=SimpleNamespace(completed_on_members=lambda *args: True),
    )
    incident = dict(registered_device_baseline=deepcopy(candidates), plan_sha256="c" * 64)
    return unit, group, dict(target=target, plan_sha256="c" * 64), incident


def test_two_original_operating_returns_can_go_to_independent_review(returned):
    cut, inputs = original_operating_return(*returned)
    assert cut["device_ownership_return_verified"]
    assert [x["scope"]["boot_id"] for x in inputs] == [n["boot_id"] for n in cut["nodes"]]
    assert not any(
        cut[k]
        for k in (
            "device_reaccepted",
            "credit_hold_released",
            "physical_return_verified",
            "settlement_approved",
        )
    )


@pytest.mark.parametrize(
    "changed",
    [
        "boot",
        "devices",
        "baseline",
        "slot",
        "one_rank",
        "mixed_generation",
        "second_allocation",
        "calls",
        "pin",
        "same_signer",
        "same_device",
        "stale_plan",
        "source_identity",
    ],
)
def test_changed_or_incomplete_original_is_ineligible(returned, changed):
    u, group, plan, incident = returned
    target = plan["target"]
    histories = u.serving_metering.operating_histories_current(group)
    if changed == "boot":
        histories[0]["reference"]["boot_id"] = str(uuid4())
    elif changed == "devices":
        histories[1]["allocation"]["device_uuids"] = []
    elif changed == "baseline":
        incident["registered_device_baseline"][0]["boot_id"] = str(uuid4())
    elif changed == "slot":
        target["invocation_exposure"]["slot"] = {"id": str(uuid4())}
    elif changed == "one_rank":
        histories.pop()
    elif changed == "mixed_generation":
        histories[1]["allocation"]["generation"] += 1
    elif changed == "second_allocation":
        u.serving_incidents.has_only_original_allocations = lambda _: False
    elif changed == "calls":
        u.serving_invocations.completed_on_members = lambda *args: False
    elif changed == "pin":
        target["evidence_counts"]["runtime_operating_pins"] = 1
    elif changed == "same_device":
        devices = target["registered_device_scope"]["candidates"]
        devices[1]["device_uuids"] = devices[0]["device_uuids"]
        incident["registered_device_baseline"] = deepcopy(devices)
    elif changed == "stale_plan":
        incident["plan_sha256"] = "d" * 64
    elif changed == "source_identity":
        keys = u.serving_incidents.original_source_identities(None)
        keys[0]["key"] = keys[1]["key"]
        u.serving_incidents.original_source_identities = lambda _: keys
    else:
        histories[1]["journal_key"] = histories[0]["journal_key"]
    with pytest.raises(Problem):
        original_operating_return(*returned)
