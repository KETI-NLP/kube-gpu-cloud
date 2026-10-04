"""Real central API/mTLS/ELF reference transport; OS/provider are fixtures.

The GPU descriptor in this transport fixture is v1, not a deployed approved
user-program OCI or actual allocation. Semantic execution is tested separately.
"""

from dataclasses import replace

import pytest
import test_runtime_permission_reader as readers
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from test_administration import membership
from test_runtime_allocation_head_api import APITransport
from test_runtime_program_api import approved

elf = readers.elf
native_setup = readers.native_setup
native_os = readers.native_os
gpu_setup = readers.gpu_setup
prepared = readers.prepared
certificates = readers.certificates
target = readers.target
metered_user = readers.metered_user
head = readers.head
handler_setup = readers.handler_setup


@pytest.mark.parametrize("wrong_worker", [False, True])
def test_program_reference_crosses_real_mTLS_central_port_without_authority_upgrade(
    prepared, certificates, h, metered_user, wrong_worker
):
    with readers.nodes.reopened(prepared) as n:
        t = n.handler.native.target
        p = approved(h, t)
        if wrong_worker:
            d = p.draft.model_dump(mode="json")
            d["options"]["worker_argv"] = ["other-worker"]
            from gpu_platform_agent.runtime_program import ServingProgram
            from gpu_platform_evidence import canonical, digest

            p = replace(p, draft_json=canonical(d).decode(), options_sha256=digest(d["options"]))
            assert type(p) is ServingProgram
        transport = APITransport(h.client)
        remote = RuntimePermissionRemote(
            AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport),
            clock=lambda: metered_user["now"],
        )
        permissions = CentralRuntimePermissions(
            n.handler.authority, t, remote, certificates["controller"][2], program=p
        )
        assert "program_intent_sha256" in permissions.ref
        before = n.handler.authority.journal.state()["sequence"]
        with readers.tls.endpoint(n, certificates, authorize=permissions.authorize) as (caller, *_):
            if wrong_worker:
                with pytest.raises(readers.tls.control.RuntimeControlError):
                    caller.dispatch(readers.nodes.request(n, "create"))
                assert n.handler.authority.journal.state()["sequence"] == before
                return
            result = caller.dispatch(readers.nodes.request(n, "create"))
            assert result["native_invoked"] and not result["settlement_authorized"]
            assert membership(h).status_code == 200
            with pytest.raises(readers.tls.control.RuntimeControlError):
                caller.dispatch(readers.nodes.request(n, "start"))
            assert not caller.dispatch(readers.nodes.request(n, "create"))["native_invoked"]
            assert caller.dispatch(readers.nodes.request(n, "kill"))["native_invoked"]
