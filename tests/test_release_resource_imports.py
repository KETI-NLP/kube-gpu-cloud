"""Fresh install/wheel proof for the explicit V4 lazy import closure."""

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


def test_v4_import_closure_adds_only_closed_five_to_original_28():
    assert len(V4_MODULES) == 5 and set(V4_MODULES) <= set(p.RUNTIME_MODULES)
    assert len(p.RUNTIME_MODULES) == len(set(p.RUNTIME_MODULES)) == 33
    assert set(prior.V3_MODULES) <= set(p.RUNTIME_MODULES)


@pytest.mark.parametrize("name", V4_MODULES)
@pytest.mark.parametrize("fault", ["missing", "dependency", "shadowed"])
def test_every_v4_provider_imports_from_original_fresh_environment(
    installed, tmp_path, name, fault
):
    prior.test_every_v3_provider_is_really_imported_from_fresh_install(
        installed, tmp_path, name, fault
    )


@pytest.mark.parametrize("name", V4_MODULES)
def test_restarted_probe_never_adopts_changed_v4_dependency(installed, name):
    prior.test_success_then_changed_v3_dependency_is_not_adopted_on_restart(installed, name)


@pytest.mark.parametrize("name", V4_MODULES)
@pytest.mark.parametrize("fault", ["imported-hash", "duplicate", "symlink"])
def test_v4_imports_require_exact_unique_regular_wheel_member(inputs, name, fault):
    prior.test_v3_import_bytes_require_exact_unique_regular_wheel_members(inputs, name, fault)
