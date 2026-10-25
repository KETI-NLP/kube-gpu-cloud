"""Trusted startup integration; original local raw, privileged positives TEST."""

from copy import deepcopy
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_gpu_physical_fact as fixtures
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gpu_release_sources as module
from gpu_platform_agent.runtime_gpu_release_fact import GPUReleaseFactError
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gpu_driver as driver_contract
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_infrastructure import declared as infrastructure

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.fence_installed
physical_installed = fixtures.installed


def v3(value):
    value = deepcopy(value)
    value["profile"] = execution.RELEASE_PROFILE
    value["infrastructure"] = infrastructure()
    value["infrastructure"]["scope"] = value["gpu"]["mapping"]["scope"]
    for p in value["infrastructure"]["participants"]:
        p["process"]["boot_id"] = value["infrastructure"]["scope"]["boot_id"]
    value["driver"] = dict(
        profile=driver_contract.PROFILE,
        scope=value["infrastructure"]["scope"],
        library="/usr/lib/TEST-nvml.so",
        library_sha256="a" * 64,
        driver_version="610.43.02",
    )
    source = deepcopy(value["source"])
    source["profile"] = "gpu-platform-runtime-release-source/v1"
    del source["session_id"], source["max_age_us"]
    declared = dict(profile=module.PROFILE)
    for capability, _, _ in module.CLASSES:
        item = deepcopy(source)
        for field in ("directory", "key_file", "registration_file"):
            item[field] = "/TEST/" + capability + "/" + field
        declared[capability] = dict(session_id=str(uuid4()), source=item)
    value["release_sources"] = declared
    return value


def test_closed_official_v3_includes_driver_and_three_original_sources(declaration):
    value = v3(declaration)
    result = execution.inputs(value)
    assert canonical(result) == canonical(value)
    assert execution.inputs(declaration)["profile"] == execution.PROFILE


def test_RM_diagnostic_declaration_cannot_enable_official_release_execution(declaration):
    from gpu_platform_evidence import runtime_rm_driver as rm

    value = v3(declaration)
    value["driver"] = dict(
        profile=rm.PROFILE,
        scope=value["driver"]["scope"],
        driver_version=rm.DRIVER,
        probe_sha256="a" * 64,
        gpu_uuid=value["gpu"]["mapping"]["gpus"][0][0],
    )
    driver_contract.declaration(value["driver"])
    with pytest.raises(ValueError):
        execution.inputs(value)


@pytest.mark.parametrize(
    "change",
    [
        "missing_driver",
        "missing_sources",
        "scope",
        "same_directory",
        "same_key",
        "same_registration",
        "same_session",
        "extra_driver",
        "extra_source",
        "v2_extra",
    ],
)
def test_closed_official_startup_rejects_weakening_before_IO(declaration, change):
    value = v3(declaration)
    bundle = value["release_sources"]
    if change == "missing_driver":
        del value["driver"]
    elif change == "missing_sources":
        del value["release_sources"]
    elif change == "scope":
        value["driver"]["scope"]["node_uid"] = str(uuid4())
    elif change.startswith("same_"):
        name = change[5:]
        if name == "session":
            bundle["physical_release"]["session_id"] = bundle["launch_fence"]["session_id"]
        else:
            field = {
                "directory": "directory",
                "key": "key_file",
                "registration": "registration_file",
            }[name]
            bundle["physical_release"]["source"][field] = bundle["launch_fence"]["source"][field]
    elif change == "extra_driver":
        value["driver"]["trusted"] = True
    elif change == "extra_source":
        bundle["physical_release"]["source"]["callback"] = True
    else:
        value["profile"] = execution.INFRASTRUCTURE_PROFILE
    with pytest.raises(ValueError):
        execution.inputs(value)


def test_three_original_sources_bind_after_Open_and_do_not_mint_on_install(
    physical_installed, fence_installed
):
    setup, physical_source, physical, _, samples, *_ = physical_installed
    fence = fence_installed[2]
    deadline = fence_installed[-1]
    originals = (deadline, fence, physical)
    value = dict(profile=module.PROFILE)
    for i, (capability, _, slot) in enumerate(module.CLASSES):
        original = originals[i]
        declared = deepcopy(original.source._value)
        original.source.close()
        Path(declared["transport"]["token_file"]).write_bytes(
            ("TEST-independent-token-" + str(i)).encode()
        )
        value[capability] = dict(session_id=original.policy["session_id"], source=declared)
        setattr(original.authority, slot, None)  # Explicit TEST same-creator metadata restore.
    owner = physical.creation_lease.owner
    physical.issuer.reader.remote.token = "TEST-original-allocation-token"
    registry = module.OriginalGPUReleaseSources(owner, physical.driver, value)
    try:
        assert all(s.box.status()["retained"] == 0 for s in registry.sources.values())
        registry.bind(physical.node, physical.policy["bootstrap_sha256"])
        registry.bind(physical.node, physical.policy["bootstrap_sha256"])
        # One fresh capability inventory precedes release credential IO. It is
        # not a physical sample/fact, and bind/rebind never repeats that query.
        assert len(registry.nodes) == 1 and samples == ["TEST ALL driver query"]
        for capability, cls, slot in module.CLASSES:
            issuer = getattr(physical.authority, slot)
            assert type(issuer) is cls and issuer.source is registry.sources[capability]
            assert issuer._rows() == []
        assert owner.gpu_claims
    finally:
        registry.close()


def test_partial_source_install_retains_original_owner_slot_without_regeneration(
    physical_installed,
    fence_installed,
):
    _, source, issuer, *_ = physical_installed
    # Exact closed input; the second read is deliberately unavailable. The
    # first existing raw/source is retained, no replacement attempt is allowed.
    declared = deepcopy(source._value)
    value = dict(profile=module.PROFILE)
    for capability, _, _ in module.CLASSES:
        item = deepcopy(
            fence_installed[-1].source._value if capability == "independent_deadline" else declared
        )
        if capability != "independent_deadline":
            for name in ("directory", "key_file", "registration_file"):
                item[name] = "/TEST/unavailable/" + capability + "/" + name
        value[capability] = dict(session_id=str(uuid4()), source=item)
    owner = issuer.creation_lease.owner
    with pytest.raises(ValueError):
        module.OriginalGPUReleaseSources(owner, issuer.driver, value)
    original = owner.gpu_release_sources
    assert type(original) is module.OriginalGPUReleaseSources
    assert list(original.sources) == ["independent_deadline"]
    with pytest.raises(GPUReleaseFactError):
        module.OriginalGPUReleaseSources(owner, issuer.driver, value)
    assert owner.gpu_release_sources is original and owner.gpu_claims
    original.close()
