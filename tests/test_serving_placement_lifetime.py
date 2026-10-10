"""Approval vs execution lifetime: fresh PG and TEST cluster, no GPU authority."""

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
from gpu_platform.application.user_serving_prepare import UserServingPrepareService
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import PlacementBinding, WorkloadBinding
from pydantic import ValidationError
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_placement_registry import prepare, publish
from test_serving_placement_registry import registry_case as registry_case
from test_user_serving_prepare import placement_case as placement_case


def approval(c, seconds=23 * 3600):
    c.profile["runtime"].pop("attempt_id")
    c.profile["runtime"].pop("deadline")
    c.profile["runtime"]["expires_at"] = (
        datetime.now(UTC) + timedelta(seconds=seconds)
    ).isoformat()
    return c.profile["runtime"]


def test_long_location_approval_gets_real_attempt_and_bounded_execution_atomically(
    h, registry_case
):
    c = registry_case
    original = copy.deepcopy(approval(c))
    published = publish(h, c)
    restarted = UserServingCatalog(c.catalog.transports, uow=h.db.uow)
    c.prepare = UserServingPrepareService(h.db.uow, restarted)
    prepared = prepare(h, c)
    group = query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (prepared["group_id"],))[0]
    work = query(h, "SELECT * FROM control.attempts WHERE workload_id=%s", (group["workload_id"],))[
        0
    ]
    runtime = WorkloadBinding.model_validate(group["binding"]["user_runtime"])
    assert runtime.attempt_id == group["attempt_id"] == work["id"]
    assert runtime.deadline == group["deadline"]
    assert runtime.expires_at == runtime.deadline < datetime.fromisoformat(original["expires_at"])
    assert (runtime.deadline - group["start_before"]).total_seconds() == 60
    assert published["profile"]["runtime"] == PlacementBinding.model_validate(original).model_dump(
        mode="json"
    )
    assert prepare(h, c) == prepared
    assert len(query(h, "SELECT * FROM control.serving_groups")) == 1
    assert stop(h, c.row, revision=3).status_code == 200
    assert all(x["state"] == "Released" for x in query(h, "SELECT state FROM control.credit_holds"))


def test_short_approval_is_not_extended_by_the_execution_deadline(h, registry_case):
    c = registry_case
    expires = approval(c, seconds=30)["expires_at"]
    publish(h, c)
    result = prepare(h, c)
    row = query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (result["group_id"],))[0]
    runtime = WorkloadBinding.model_validate(row["binding"]["user_runtime"])
    assert runtime.expires_at == datetime.fromisoformat(expires) < runtime.deadline


def test_legacy_attempt_and_deadline_are_preserved_as_history_not_admission_values(
    h, registry_case
):
    c = registry_case
    supplied = str(uuid4())
    c.profile["runtime"].update(
        attempt_id=supplied,
        expires_at=(datetime.now(UTC) + timedelta(hours=23)).isoformat(),
        deadline=(datetime.now(UTC) + timedelta(days=2)).isoformat(),
    )
    old = copy.deepcopy(c.profile)
    published = publish(h, c)
    result = prepare(h, c)
    row = query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (result["group_id"],))[0]
    runtime = WorkloadBinding.model_validate(row["binding"]["user_runtime"])
    assert str(runtime.attempt_id) != supplied and runtime.deadline == row["deadline"]
    assert runtime.expires_at == runtime.deadline
    assert published["profile"] == ServingPlacementProfile.model_validate(old).model_dump(
        mode="json"
    )


def test_competing_prepare_reuses_one_real_attempt_and_existing_atomic_accounting(h, registry_case):
    c = registry_case
    approval(c)
    publish(h, c)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: prepare(h, c), range(16)))
    assert len({r["group_id"] for r in results}) == 1
    groups = query(h, "SELECT * FROM control.serving_groups")
    assert len(groups) == 1
    runtime = WorkloadBinding.model_validate(groups[0]["binding"]["user_runtime"])
    assert runtime.attempt_id == groups[0]["attempt_id"] and runtime.expires_at <= runtime.deadline
    assert len(query(h, "SELECT * FROM control.user_serving_group_placements")) == 1
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.priced_usage")


def test_approval_model_cannot_pass_as_native_or_compiler_execution_binding(h, registry_case):
    c = registry_case
    full_legacy = PlacementBinding.model_validate(c.profile["runtime"])
    with pytest.raises(ValidationError):
        WorkloadBinding.model_validate(full_legacy)
    plain = approval(c)
    value = ServingPlacementProfile.model_validate(c.profile).runtime
    assert not isinstance(value, WorkloadBinding)
    assert "attempt_id" not in value.model_dump(mode="json")
    with pytest.raises(ValidationError):
        WorkloadBinding.model_validate(plain)


@pytest.mark.parametrize("fault", ["reversed", "legacy-deadline", "unknown", "negative-user"])
def test_approval_keeps_closed_structural_and_lifetime_validation(h, registry_case, fault):
    c = registry_case
    value = approval(c)
    if fault == "reversed":
        value["expires_at"] = value["issued_at"]
    elif fault == "legacy-deadline":
        value["deadline"] = value["issued_at"]
    elif fault == "unknown":
        value["native_authority"] = True
    else:
        value["run_as_user"] = 0
    with pytest.raises(ValidationError):
        ServingPlacementProfile.model_validate(c.profile)
