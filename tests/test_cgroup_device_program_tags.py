"""Compiler tag compatibility only; synthetic kernel positives are NOT authority."""

import hashlib
import os
from dataclasses import replace

import pytest
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import (
    ALLOW_MULTI,
    BpfDeviceKernel,
    DevicePolicy,
    DevicePolicyError,
    ProgramPin,
    matches_policy_tag,
)
from gpu_platform_evidence import canonical
from test_runtime_gpu_infrastructure import declared


def policies():
    return [
        DevicePolicy(()),
        DeviceBoundaryPolicy((195, 235), 2, 222),
        InfrastructureDeviceBoundaryPolicy((195, 235, 238), 2, 222, canonical(declared())),
    ]


@pytest.mark.parametrize("policy", policies())
@pytest.mark.parametrize("algorithm", [hashlib.sha1, hashlib.sha256])
def test_both_kernel_digest_algorithms_match_exact_fixed_compiler(policy, algorithm):
    tag = algorithm(policy.instructions).hexdigest()[:16]
    pin = ProgramPin(101, tag, 123, 0, len(policy.instructions))
    before = pin, policy.instructions
    assert matches_policy_tag(pin, policy)
    assert before == (pin, policy.instructions)
    assert not matches_policy_tag(replace(pin, tag="f" * 16), policy)
    altered = bytearray(policy.instructions)
    altered[-8] ^= 1
    assert not matches_policy_tag(replace(pin, tag=algorithm(altered).hexdigest()[:16]), policy)


@pytest.mark.parametrize("policy", policies())
@pytest.mark.parametrize("other", [None, {}, b"instructions", object()])
def test_tag_matching_has_no_arbitrary_compiler_or_raw_instruction_provider(policy, other):
    pin = ProgramPin(101, "a" * 16, 123, 0, 80)
    with pytest.raises(DevicePolicyError):
        matches_policy_tag(pin, other)
    with pytest.raises(DevicePolicyError):
        matches_policy_tag(other, policy)


def test_subclass_cannot_supply_instructions_or_forge_original_pin():
    class Foreign(DevicePolicy):
        @property
        def instructions(self):
            pytest.fail("foreign policy code must not run")

    class ForeignPin(ProgramPin):
        pass

    pin = ProgramPin(101, "a" * 16, 123, 0, 80)
    with pytest.raises(DevicePolicyError):
        matches_policy_tag(pin, Foreign(()))
    with pytest.raises(DevicePolicyError):
        matches_policy_tag(ForeignPin(**pin.__dict__), DevicePolicy(()))


@pytest.mark.parametrize("algorithm", [hashlib.sha1, hashlib.sha256])
@pytest.mark.parametrize(
    "field,value",
    [("program_id", 102), ("load_time_ns", 124), ("owner", 1), ("translated_bytes", 88)],
)
def test_matching_tag_does_not_adopt_reused_id_time_owner_or_translation(
    monkeypatch, algorithm, field, value
):
    policy = DevicePolicy(())
    pin = ProgramPin(101, algorithm(policy.instructions).hexdigest()[:16], 123, 0, 80)
    assert matches_policy_tag(pin, policy)
    kernel = BpfDeviceKernel()
    fd = os.open("/dev/null", os.O_RDONLY)
    monkeypatch.setattr(kernel, "query", lambda _: (ALLOW_MULTI, (pin.program_id,)))
    monkeypatch.setattr(kernel, "_call", lambda *_: (fd, b""))
    monkeypatch.setattr(kernel, "info", lambda _: replace(pin, **{field: value}))
    with pytest.raises(DevicePolicyError):
        kernel.current(9, pin)
    with pytest.raises(OSError):
        os.fstat(fd)
