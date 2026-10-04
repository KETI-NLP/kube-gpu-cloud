"""Actual central API/auth/fresh /tmp PG, not physical allocation or GPU proof."""

from copy import deepcopy
from dataclasses import replace

import pytest
import test_runtime_permission_api as fixtures
from gpu_platform_agent.runtime_permission_reader import reference
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import digest
from test_administration import membership
from test_user_serving import draft

metered_user = fixtures.metered_user
target = fixtures.target


def approved(h, target):
    d = UserServingDraft.model_validate(draft(h))
    return ServingProgram.prepare(
        target,
        d,
        options_sha256=digest(d.options.model_dump(mode="json")),
        runtime_environment={"LWS_WORKER_INDEX": str(target.rank), "LWS_GROUP_SIZE": "2"},
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_central_original_program_ref_read_has_no_accounting_or_Secret_values(h, target, rank):
    t = replace(target, rank=rank)
    p = approved(h, t)
    value = fixtures.request(t)
    value["reference"] = reference(t, "c" * 64, p)
    before = fixtures.counts(h)
    response = fixtures.post(h, value)
    assert response.status_code == 200, response.text
    assert all(response.json()[n] is False for n in fixtures.contract.CEILING)
    assert fixtures.counts(h) == before
    assert set(value["reference"]) - set(reference(t, "c" * 64)) == {
        "program_intent_sha256",
        "program_options_sha256",
    }


@pytest.mark.parametrize(
    "change", ["intent", "options", "half", "extra", "worker", "image", "rank"]
)
def test_central_rejects_other_program_even_with_valid_original_runtime_target(h, target, change):
    p = approved(h, target)
    value = fixtures.request(target)
    value["reference"] = reference(target, "c" * 64, p)
    if change in {"intent", "options"}:
        value["reference"]["program_" + change + "_sha256"] = "f" * 64
    elif change == "half":
        value["reference"].pop("program_options_sha256")
    elif change == "extra":
        value["reference"]["program"] = {"args": ["attacker"]}
    elif change == "rank":
        value["reference"]["program_intent_sha256"] = approved(
            h, replace(target, rank=1)
        ).intent_sha256(replace(target, rank=1))
    else:
        d = deepcopy(p.draft.model_dump(mode="json"))
        if change == "worker":
            d["options"]["worker_argv"] = ["attacker"]
        else:
            d["spec"]["images"][0]["reference"] = "registry.example/program@sha256:" + "e" * 64
        from gpu_platform_contracts.runtime_program import program_intent_sha256

        value["reference"]["program_intent_sha256"] = program_intent_sha256(
            d, target.binding, target.rank
        )
    before = fixtures.counts(h)
    assert fixtures.post(h, value).status_code in {409, 422}
    assert fixtures.counts(h) == before


def test_revoked_launch_retains_original_program_Owned_cleanup_without_new_authority(h, target):
    p = approved(h, target)
    value = fixtures.request(target)
    value["reference"] = reference(target, "c" * 64, p)
    assert fixtures.post(h, value).status_code == 200
    assert membership(h).status_code == 200
    before = fixtures.counts(h)
    assert fixtures.post(h, value).status_code in {403, 404, 409}
    value.update(phase="Owned", operation="kill")
    assert fixtures.post(h, value).status_code == 200
    assert fixtures.counts(h) == before
