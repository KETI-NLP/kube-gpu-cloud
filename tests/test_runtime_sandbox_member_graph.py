"""Reuse actual Pod graph checks for pause; Kubernetes/TLS/prepared data are TEST."""

from dataclasses import replace
from datetime import datetime

import pytest
import test_runtime_cri as cri
import test_runtime_member_graph as checks
import test_scoped_runtime_guard as f
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget, SandboxPreparationError
from runtime_member_fixture import member_fixture

target = f.target

# Same complete failure/owner/race table, now with allocation-free pause target
# and the closed nine-field ORIGINAL sandbox receipt. Counts are disjoint files.
test_current_graph_rejects_foreign_ownership_or_changed_compiled_template = (
    checks.test_current_graph_rejects_foreign_ownership_or_changed_compiled_template
)
test_current_IO_change_and_404_never_rebase_original_member = (
    checks.test_current_IO_change_and_404_never_rebase_original_member
)
test_LWS_runtime_env_is_separate_from_user_template_and_cannot_add_user_env = (
    checks.test_LWS_runtime_env_is_separate_from_user_template_and_cannot_add_user_env
)
test_status_and_resourceVersion_change_do_not_claim_identity_loss_or_return = (
    checks.test_status_and_resourceVersion_change_do_not_claim_identity_loss_or_return
)
test_worker_statefulset_leader_Pod_owner_chain_reaches_same_original_LWS = (
    checks.test_worker_statefulset_leader_Pod_owner_chain_reaches_same_original_LWS
)


@pytest.fixture
def setup(target):
    app = cri.class_target(target)
    sandbox = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        app.boot_id,
        app.pod_uid,
        app.start_before,
    )
    return member_fixture(sandbox)


@pytest.mark.parametrize(
    "bad",
    [
        "binding",
        "runtime",
        "nodes",
        "queue",
        "generation-bool",
        "generation-zero",
        "rank-bool",
        "rank",
        "boot",
        "pod",
        "start-future",
        "start-naive",
    ],
)
def test_independent_pause_target_is_typed_bounded_and_never_default_positive(setup, bad):
    target = setup[0].target
    if bad in {"binding", "runtime", "nodes", "queue"}:
        value = {
            "runtime": {"runtime_class": None},
            "nodes": {"nodes": target.binding.nodes[:1]},
            "queue": {"queue": None},
        }
        fields = {
            "binding": {} if bad == "binding" else target.binding.model_copy(update=value[bad])
        }
    else:
        key, value = {
            "generation-bool": ("generation", True),
            "generation-zero": ("generation", 0),
            "rank-bool": ("rank", False),
            "rank": ("rank", 2),
            "boot": ("boot_id", "bad"),
            "pod": ("pod_uid", "bad"),
            "start-future": ("start_before", target.binding.deadline),
            "start-naive": ("start_before", datetime(2026, 10, 5)),
        }[bad]
        fields = {key: value}
    with pytest.raises(SandboxPreparationError):
        replace(target, **fields)
