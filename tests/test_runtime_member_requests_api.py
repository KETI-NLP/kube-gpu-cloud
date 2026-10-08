"""Fresh /tmp PG/API/UoW current member; Kubernetes/creator/native remain TEST."""

from contextlib import nullcontext

import pytest
import test_runtime_member_requests as packets
import test_runtime_sandbox_member as api
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxPreparationError,
)
from gpu_platform_agent.strict_json import decode_json
from test_runtime_permission_api import counts

registry_case = api.registry_case
placement_case = api.placement_case
sandbox = api.sandbox


@pytest.mark.parametrize("rank", [0, 1])
def test_actual_local_central_approved_template_to_original_pre_store_requests_no_accounting(
    h, sandbox, rank
):
    from dataclasses import replace

    target, now = sandbox
    target = replace(target, rank=rank)
    before = counts(h)
    remote = api.remote(h, now)
    prepared = remote.prepare_member(
        target, current=lambda: None
    )  # TEST original held-origin port.
    c = packets.build(target, prepared)
    p = OriginalSandboxMemberPreparation(
        target,
        remote,
        c["graph"].upstream,
        creation_lease=lambda _: nullcontext(),
        current=lambda: None,
    )
    raw = p.before_store("original-pod")
    packets.module.validate_requests(
        target,
        p.prepared,
        decode_json(raw, "TEST member"),
        *c["pair"],
        c["runtime"],
        api=p.graph.upstream,
    )
    assert counts(h) == before and not p.graph.attempted and p.graph.receipt is None


def test_central_revocation_after_current_packet_check_prevents_next_snapshot_no_hold_release(
    h, sandbox
):
    from test_administration import membership

    target, now = sandbox
    remote = api.remote(h, now)
    prepared = remote.prepare_member(target, current=lambda: None)
    c = packets.build(target, prepared)
    p = OriginalSandboxMemberPreparation(
        target,
        remote,
        c["graph"].upstream,
        creation_lease=lambda _: nullcontext(),
        current=lambda: None,
    )
    assert p.before_store("original-pod")
    assert membership(h).status_code == 200
    before = counts(h)
    with pytest.raises(SandboxPreparationError):
        p.before_store("original-pod")
    assert counts(h) == before and p.lost and not p.graph.attempted
