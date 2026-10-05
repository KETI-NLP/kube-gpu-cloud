"""Actual central auth/API/fresh /tmp PG; native GPU/current/shim are fixtures."""

import os

import pytest
import test_runtime_cri_peer as p
import test_runtime_gpu_node as nodes
import test_runtime_permission_api as api
import test_runtime_permission_reader as central
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_evidence import canonical
from test_administration import membership
from test_runtime_allocation_head_api import APITransport

elf = central.elf
native_setup = central.native_setup
native_os = central.native_os
gpu_setup = central.gpu_setup
prepared = central.prepared
target = central.target
metered_user = central.metered_user
head = central.head
handler_setup = central.handler_setup


@pytest.mark.parametrize("revoked", [False, True])
def test_central_current_permission_is_checked_before_resolution_without_accounting_write(
    prepared, h, metered_user, monkeypatch, revoked
):
    with nodes.reopened(prepared) as n:
        t = n.handler.native.target
        monkeypatch.setattr(peer, "local_boot", lambda: t.boot_id)
        argv = ["create", t.container_id]
        with p.shim(argv=argv) as (parent, child, prefix):
            original = peer.ShimIdentity.inspect(parent.pid)
            transport = APITransport(h.client)
            permissions = CentralRuntimePermissions(
                n.handler.authority,
                t,
                RuntimePermissionRemote(
                    AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport),
                    clock=lambda: metered_user["now"],
                ),
                original.sha256,
            )
            a = peer.CRIShimAuthorizer(
                original, original.executable_sha256, prefix, permissions=permissions
            )
            if revoked:
                assert membership(h).status_code == 200
            accounting = api.counts(h)
            history = canonical(n.handler.authority.journal.state())
            resolved = []
            try:
                with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle:
                    with (
                        pytest.raises(peer.CRIPeerError),
                        a.resolve_scope(
                            (child, os.getuid(), os.getgid()),
                            CRIInvocation.parse(argv),
                            resolved.append,
                            peer_fd=handle.fd,
                        ),
                    ):
                        pytest.fail("no installed handler must not enter native execution")
                # A revoked request NEVER calls the resolver. An authorized
                # resolver's missing handler also fails closed, without effects.
                assert resolved == ([] if revoked else [t.container_id])
                assert transport.calls == [("POST", "http://127.0.0.1" + api.PATH)]
                assert api.counts(h) == accounting
                assert canonical(n.handler.authority.journal.state()) == history
            finally:
                a.close()
