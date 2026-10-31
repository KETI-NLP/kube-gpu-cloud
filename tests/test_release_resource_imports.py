"""Fresh install/wheel proof for explicit V4/V5 lazy import closures."""

import pytest
import test_release_generation_imports as prior
from gpu_platform.entrypoints import release_install_probe as p

installed = prior.installed
inputs = prior.inputs
V4_MODULES = tuple(
    "gpu_platform_agent." + name
    for name in (
        "runtime_rm_resource_program",
        "runtime_rm_resource_graph",
        "runtime_rm_resource_history",
        "runtime_rm_resource_report",
    )
) + ("gpu_platform_evidence.runtime_rm_resource_graph",)
V5_MODULES = (
    "gpu_platform_agent.runtime_rm_imported_sgt",
    "gpu_platform_agent.runtime_rm_imported_resource_graph",
    "gpu_platform_evidence.runtime_rm_imported_sgt",
    "gpu_platform_evidence.runtime_rm_imported_resource_graph",
)
V6_MODULES = (
    "gpu_platform_agent.runtime_rm_export_private",
    "gpu_platform_evidence.runtime_rm_export_private",
)
CURRENT_REVIEW_MODULES = (
    "gpu_platform_evidence.runtime_operating_review",
    "gpu_platform.adapters.postgres.runtime_operating_review",
    "gpu_platform.domain.serving_operating_release",
)


def test_v5_closure_preserves_original_33_and_adds_only_closed_four():
    historical = p.SCHEMA062_RUNTIME_MODULES
    assert len(V4_MODULES) == 5 and set(V4_MODULES) <= set(historical)
    assert len(historical) == len(set(historical)) == 39
    assert len(p.RUNTIME_MODULES) == len(set(p.RUNTIME_MODULES)) == 54
    assert len(set(historical) - set(V5_MODULES) - set(V6_MODULES)) == 33
    assert set(V5_MODULES) <= set(historical)
    assert set(prior.V3_MODULES) <= set(historical)
    assert len(CURRENT_REVIEW_MODULES) == 3
    assert set(CURRENT_REVIEW_MODULES) <= set(p.RUNTIME_MODULES)
    assert set(CURRENT_REVIEW_MODULES).isdisjoint(historical)


@pytest.mark.parametrize("name", CURRENT_REVIEW_MODULES)
@pytest.mark.parametrize("fault", ["missing", "dependency", "shadowed"])
def test_current_review_provider_is_required_in_the_original_fresh_environment(
    installed, tmp_path, name, fault
):
    prior.test_every_v3_provider_is_really_imported_from_fresh_install(
        installed, tmp_path, name, fault
    )


@pytest.mark.parametrize("name", CURRENT_REVIEW_MODULES)
def test_current_review_dependency_change_requires_fresh_probe_readback(installed, name):
    prior.test_success_then_changed_v3_dependency_is_not_adopted_on_restart(installed, name)


@pytest.mark.parametrize("name", CURRENT_REVIEW_MODULES)
@pytest.mark.parametrize("fault", ["imported-hash", "duplicate", "symlink"])
def test_current_review_imports_require_exact_unique_regular_wheel_members(inputs, name, fault):
    prior.test_v3_import_bytes_require_exact_unique_regular_wheel_members(inputs, name, fault)


@pytest.mark.parametrize("name", V4_MODULES + V5_MODULES + V6_MODULES)
@pytest.mark.parametrize("fault", ["missing", "dependency", "shadowed"])
def test_every_v4_v5_provider_imports_from_original_fresh_environment(
    installed, tmp_path, name, fault
):
    prior.test_every_v3_provider_is_really_imported_from_fresh_install(
        installed, tmp_path, name, fault
    )


@pytest.mark.parametrize("name", V4_MODULES + V5_MODULES + V6_MODULES)
def test_restarted_probe_never_adopts_changed_v4_v5_dependency(installed, name):
    prior.test_success_then_changed_v3_dependency_is_not_adopted_on_restart(installed, name)


@pytest.mark.parametrize("name", V4_MODULES + V5_MODULES + V6_MODULES)
@pytest.mark.parametrize("fault", ["imported-hash", "duplicate", "symlink"])
def test_v4_v5_imports_require_exact_unique_regular_wheel_member(inputs, name, fault):
    prior.test_v3_import_bytes_require_exact_unique_regular_wheel_members(inputs, name, fault)
