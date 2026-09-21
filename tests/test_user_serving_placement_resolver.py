"""Pure fake-transport resolver checks include logical refs and private catalog loading."""

import copy
import json
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
from gpu_platform.adapters.user_serving_placement import resolve_placement
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.user_serving import UserServingDraft
from test_serving_gateway_network import gateway_case
from test_user_lws_runtime import sample
from test_workload_compiler import NOW


def case(gateway=False):
    if gateway:
        g, api, route = gateway_case()
        gw = g["binding"]["user_gateway"]
    else:
        g, api, route = sample()
        gw = None
    from test_user_lws_compiler import example

    _, d, _, _ = example()
    b = g["binding"]["user_runtime"]
    # example fixtures create distinct IDs; retain the sample's approved intent hash.
    row = {
        "id": str(uuid4()),
        "revision": 2,
        "plan": {"revision_sha256": b["revision_sha256"]},
        **{k: g["binding"][k] for k in ("pool_id",)},
        **{k: g[k] for k in ("tenant_id", "project_id")},
    }
    profile = {
        "contract": "user-serving-placement-v1",
        "profile_id": str(uuid4()),
        "deployment_id": row["id"],
        "revision": 2,
        "runtime": b,
        **{k: str(row[k]) for k in ("tenant_id", "project_id", "pool_id")},
    }
    if gw:
        profile["gateway"] = gw
    return (
        row,
        profile,
        api,
        UserServingDraft.model_validate(d),
        {"policy_sha256": b["policy_sha256"]},
    )


def test_pinned_gateway_resolution_and_no_secret_payload_return():
    row, p, api, draft, policy = case(True)
    bound, runtime, gateway = resolve_placement(
        {p["runtime"]["cluster_uid"]: api}, p, row, draft, policy, clock=lambda: NOW
    )
    assert bound["namespace"] == runtime["namespace"]["name"]
    assert gateway == p["gateway"]
    assert "unit-ca" not in str((bound, runtime, gateway))
    assert all(c[0] == "GET" for c in api.calls)


@pytest.mark.parametrize(
    "fault",
    [
        "expiry-during-io",
        "gateway-uid",
        "tls-version",
        "unavailable",
        "io-error",
        "extra-storage",
        "extra-secret",
    ],
)
def test_resolver_rejects_drift_and_missing_logical_authorization(fault):
    row, p, api, draft, policy = case(True)
    calls = 0

    def clock():
        nonlocal calls
        calls += 1
        return NOW + timedelta(days=1) if calls > 1 and fault == "expiry-during-io" else NOW

    if fault == "gateway-uid":
        p["gateway"]["pod"]["uid"] = str(uuid4())
    elif fault == "tls-version":
        p["gateway"]["tls_resource_version"] = "changed"
    elif fault == "unavailable":
        api.objects.clear()
    elif fault == "io-error":

        def fail(*args):
            raise OSError("sensitive transport material")

        api.request = fail
    elif fault == "extra-storage":
        from test_workload_compiler import ref

        p["runtime"]["storage"] = [
            {
                "storage_id": str(uuid4()),
                "rank": 0,
                "claim": ref("claim"),
                "volume": ref("volume"),
                "access_mode": "ReadWriteMany",
            }
        ]
    elif fault == "extra-secret":
        from test_workload_compiler import ref

        p["runtime"]["secrets"] = [
            {"secret_id": str(uuid4()), "object": ref("secret"), "resource_version": "1"}
        ]
    with pytest.raises(Problem) as caught:
        resolve_placement({p["runtime"]["cluster_uid"]: api}, p, row, draft, policy, clock=clock)
    assert "sensitive" not in str(caught.value)


def test_private_catalog_load_and_duplicate_profile(tmp_path):
    _, p, _, _, _ = case()
    path = tmp_path / "catalog.json"
    path.write_text(
        json.dumps({"contract": "user-serving-transports-v1", "clusters": [], "placements": [p]})
    )
    path.chmod(0o600)
    catalog = UserServingCatalog.load(path)
    assert str(p["profile_id"]) in catalog._placements
    catalog.close()
    with pytest.raises(ValueError, match="ambiguous"):
        UserServingCatalog({}, placements=[p, copy.deepcopy(p)])
    path.chmod(0o644)
    with pytest.raises((ValueError, PermissionError)):
        UserServingCatalog.load(path)
