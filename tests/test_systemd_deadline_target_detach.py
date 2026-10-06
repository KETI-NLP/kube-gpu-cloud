"""Pure target/type parity; no PostgreSQL, systemd or execution authority."""

from dataclasses import replace

import pytest
import test_scoped_runtime_guard as runtime_fixture
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.systemd_deadline import DeadlineError, DeadlinePlan
from test_runtime_cri import class_target

target = runtime_fixture.target


@pytest.mark.parametrize("kind", ["runtime", "receipt-v1", "original-cid-v1"])
def test_deadline_target_detach_preserves_closed_types_bytes_hashes_and_no_alias(target, kind):
    original = class_target(target)
    if kind != "runtime":
        member = SandboxMemberTarget(
            original.binding,
            original.group_id,
            original.generation,
            original.rank,
            original.boot_id,
            original.pod_uid,
            original.start_before,
        )
        original = SandboxExecutionTarget(member, "1" * 64, "2" * 64, "3" * 64, "4" * 64, kind)
    plan = DeadlinePlan(original, "1" * 64)
    cloned = replace(plan)
    record, digest = plan.target.record(), plan.sha256
    assert type(plan.target) is type(original) and plan.target is not original
    assert plan.target.record() == original.record() == cloned.target.record()
    assert plan.target.sha256 == original.sha256 == cloned.target.sha256
    assert plan.target.binding is not original.binding
    assert plan.target.binding.namespace is not original.binding.namespace
    assert plan.target.binding.nodes[0] is not original.binding.nodes[0]
    assert cloned.target.binding is not plan.target.binding
    if kind != "runtime":
        assert plan.target.member is not original.member
        assert plan.target.deadline_naming == original.deadline_naming
        with pytest.raises(DeadlineError):
            DeadlinePlan(original, "1" * 64, diagnostic=True)
    derived = type("ExcludedDeadlineTarget", (type(original),), {})
    subclass = derived(**{name: getattr(original, name) for name in original.__dataclass_fields__})
    with pytest.raises(DeadlineError):
        DeadlinePlan(subclass, "1" * 64)
    with pytest.raises(DeadlineError):
        DeadlinePlan(original, "1" * 64, diagnostic=0)
    # Deliberate TEST-only frozen-object mutation proves complete detachment.
    object.__setattr__(original.binding.namespace, "name", "changed-fixture")
    assert plan.target.record() == cloned.target.record() == record
    assert plan.sha256 == cloned.sha256 == digest
