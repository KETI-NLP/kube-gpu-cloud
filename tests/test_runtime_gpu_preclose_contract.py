"""Local TEST ELF census; retained bytes are not physical GPU authority."""

from copy import deepcopy
from dataclasses import asdict

import pytest
import test_runtime_gpu_driver as fixtures
from gpu_platform_evidence import runtime_gpu_driver as contract

backend = fixtures.backend


def values(backend):
    driver, _, _, _, owner = backend
    inventory = driver.inventory()
    infrastructure = driver.infrastructure.declaration()
    witness = dict(profile=contract.PRECLOSE, inventory=inventory, infrastructure=infrastructure)
    binding = asdict(owner.scope)
    opened = dict(
        boundary=dict(creator_sha256=owner.creator_identity.sha256),
        snapshot=dict(allocation=dict(device_uuids=[g for g, _ in driver.mapping.gpus])),
    )
    return witness, binding, opened


def test_explicit_preclose_witness_is_closed_metadata_not_a_release_decision(backend):
    witness, binding, opened = values(backend)
    contract.preclose_witness(witness, binding, opened)
    contract.same_preclose_driver(
        witness, deepcopy(witness["inventory"]), witness["infrastructure"]
    )
    assert set(witness) == {"profile", "inventory", "infrastructure"}


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "profile",
        "extra",
        "creator",
        "scope",
        "device",
        "partial",
        "memory",
        "unknown",
        "RM",
    ],
)
def test_preclose_metadata_rejects_partial_or_foreign_or_late_substitute(backend, fault):
    witness, binding, opened = values(backend)
    if fault == "missing":
        witness = None
    elif fault == "profile":
        witness["profile"] = contract.INVENTORY
    elif fault == "extra":
        witness["released"] = True
    elif fault == "creator":
        opened["boundary"]["creator_sha256"] = "b" * 64
    elif fault == "scope":
        binding["boot_id"] = "00000000-0000-4000-8000-000000000002"
    elif fault == "device":
        opened["snapshot"]["allocation"]["device_uuids"] = [
            "GPU-00000000-0000-4000-8000-000000000002"
        ]
    elif fault == "partial":
        witness["inventory"]["mode"] = 1
    elif fault in {"memory", "unknown"}:
        row = witness["inventory"]["devices"][0]["processes"][0]
        row["used_memory" if fault == "memory" else "pid"] = 1 if fault == "memory" else 999
    else:
        witness["inventory"]["declaration"]["profile"] = "gpu-platform-original-rm-user-clients/v1"
    with pytest.raises(ValueError):
        contract.preclose_witness(witness, binding, opened)


@pytest.mark.parametrize(
    "fault", ["declaration", "mapping_sha256", "observer_pid", "observer_sha256", "infrastructure"]
)
def test_later_census_cannot_replace_original_provider_or_policy(backend, fault):
    witness, _, _ = values(backend)
    inventory, infrastructure = deepcopy(witness["inventory"]), deepcopy(witness["infrastructure"])
    if fault == "declaration":
        inventory[fault]["library_sha256"] = "b" * 64
    elif fault == "observer_pid":
        inventory[fault] += 1
    elif fault == "infrastructure":
        infrastructure["participants"].pop()
    else:
        inventory[fault] = "b" * 64
    with pytest.raises(ValueError):
        contract.same_preclose_driver(witness, inventory, infrastructure)
