"""Real central API/UoW + real mTLS/ELF; source/OS/BPF/provider remain fixtures."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_allocation_head as head_fixtures
import test_runtime_control_transport as tls
import test_runtime_gpu_node as nodes
import test_runtime_handler as handler_fixtures
import test_runtime_permission_api as central_fixtures
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionError,
    RuntimePermissionRemote,
)
from test_administration import membership
from test_runtime_allocation_head_api import APITransport

elf = nodes.elf
native_setup = nodes.native_setup
native_os = nodes.native_os
gpu_setup = nodes.gpu_setup
prepared = nodes.prepared
certificates = tls.certificates
target = central_fixtures.target
metered_user = central_fixtures.metered_user


@pytest.fixture
def head(target, tmp_path, metered_user, monkeypatch):
    monkeypatch.setattr(head_fixtures, "NOW", metered_user["now"])
    yield from head_fixtures.setup.__wrapped__(target, tmp_path)


@pytest.fixture
def handler_setup(head, native_setup, native_os, tmp_path, metered_user, monkeypatch):
    monkeypatch.setattr(handler_fixtures, "NOW", metered_user["now"])
    yield from handler_fixtures.setup.__wrapped__(head, native_setup, native_os, tmp_path)


def permissions(n, h, f, certificates, *, transport=None):
    transport = transport or APITransport(h.client)
    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", h.operator, opener=transport),
        clock=lambda: f["now"],
    )
    p = CentralRuntimePermissions(
        n.handler.authority, n.handler.native.target, remote, certificates["controller"][2]
    )
    return p, transport


def test_actual_central_current_policy_in_same_custody_and_authenticated_GPU_controller(
    prepared, certificates, h, metered_user
):
    with nodes.reopened(prepared) as n:
        p, transport = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            result = caller.dispatch(nodes.request(n, "create"))
            assert result["native_invoked"] and not result["settlement_authorized"]
            assert len(transport.calls) >= 5  # peer + repeated before/after native policy
            assert not caller.dispatch(nodes.request(n, "create"))["native_invoked"]


def test_revocation_between_Create_and_Start_keeps_Known_and_owned_Kill_Delete(
    prepared, certificates, h, metered_user
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            assert caller.dispatch(nodes.request(n, "create"))["native_invoked"]
            assert membership(h).status_code == 200
            with pytest.raises(tls.control.RuntimeControlError):
                caller.dispatch(nodes.request(n, "start"))
            assert not caller.dispatch(nodes.request(n, "create"))["native_invoked"]
            assert caller.dispatch(nodes.request(n, "terminate"))["native_invoked"]
            assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]
            assert caller.dispatch(nodes.request(n, "delete"))["native_invoked"]


@pytest.mark.parametrize(
    "bit",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_central_positive_snapshot_never_overwrites_native_enforcement_bits(
    prepared, certificates, h, metered_user, bit
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        s = prepared[0][4]
        s[0] = replace(s[0], **{bit: bit == "launch_fenced"})
        current = p(n.handler.native.target, "create")
        assert getattr(current, bit) == (bit == "launch_fenced")
        assert current.allocation_current == s[0].allocation_current


def test_pending_Dispatch_does_not_downgrade_before_effect_policy_to_owned(
    prepared, certificates, h, metered_user, monkeypatch
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        old = n.handler.authority.journal.append

        def revoked(kind, *args):
            value = old(kind, *args)
            if kind == "Dispatch" and args[-1].get("operation") == "create":
                assert membership(h).status_code == 200
            return value

        monkeypatch.setattr(n.handler.authority.journal, "append", revoked)
        with pytest.raises(nodes.node.GPUNodeError):
            n.dispatch(nodes.request(n, "create"))
        assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] is None
        with pytest.raises(RuntimePermissionError):
            p(n.handler.native.target, "create")
        assert n.dispatch(nodes.request(n, "kill"))["native_invoked"]


@pytest.mark.parametrize("loss", ["nonce", "ceiling", "future", "past", "network"])
def test_stale_substituted_or_unavailable_central_reply_is_closed(
    prepared, certificates, h, metered_user, loss
):
    class Changed(APITransport):
        def open(self, request, timeout):
            import io
            import json

            if loss == "network":
                raise OSError("sensitive operator credential")
            value = json.loads(super().open(request, timeout).read())
            if loss == "nonce":
                value["request_sha256"] = "a" * 64
            elif loss == "ceiling":
                value["allocation_authority_verified"] = True
            else:
                value["observed_at"] = (
                    "2030-01-01T00:00:00+00:00" if loss == "future" else "2020-01-01T00:00:00+00:00"
                )
            return io.BytesIO(json.dumps(value).encode())

    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates, transport=Changed(h.client))
        with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
            p(n.handler.native.target, "create")
        assert "create" not in n.handler.authority.journal.state()["operations"]


def test_controller_cannot_replace_provider_or_choose_peer_target_or_custody(
    prepared, certificates, h, metered_user
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with pytest.raises(RuntimePermissionError):
            CentralRuntimePermissions(
                n.handler.authority,
                n.handler.native.target,
                p.remote,
                certificates["controller"][2],
            )
        for peer, target_sha, custody in [
            ("a" * 64, n.target_sha256, n.custody_sha256),
            (p.peer_sha256, "a" * 64, n.custody_sha256),
            (p.peer_sha256, n.target_sha256, "a" * 64),
        ]:
            with pytest.raises(RuntimePermissionError):
                p.authorize(peer, target_sha, custody, "create")


def test_32_central_API_and_mTLS_competitors_preserve_single_original_effect(
    prepared, certificates, h, metered_user
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            with ThreadPoolExecutor(max_workers=8) as pool:
                values = list(
                    pool.map(lambda _: caller.dispatch(nodes.request(n, "create")), range(32))
                )
            assert sum(v["native_invoked"] for v in values) == 1


@pytest.mark.parametrize("loss", ["response", "native-Receipt"])
def test_central_permissions_rechecked_on_Known_Unresolved_and_owned_restart(
    prepared, certificates, h, metered_user, monkeypatch, loss
):
    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            with monkeypatch.context() as patch:
                if loss == "response":
                    old = tls.control.write_frame

                    def lost(channel, value, limit, end):
                        if limit == tls.control.RESPONSE_LIMIT:
                            raise OSError("lost response")
                        return old(channel, value, limit, end)

                    patch.setattr(tls.control, "write_frame", lost)
                else:
                    old = n.handler.authority.journal.append

                    def lost(kind, *args):
                        if kind == "Receipt" and args[-1].get("operation") == "create":
                            raise OSError("lost receipt")
                        return old(kind, *args)

                    patch.setattr(n.handler.authority.journal, "append", lost)
                with pytest.raises(tls.control.RuntimeControlError):
                    caller.dispatch(nodes.request(n, "create"))
    assert membership(h).status_code == 200
    with nodes.reopened(prepared, recovery_only=True) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            if loss == "response":
                assert not caller.dispatch(nodes.request(n, "create"))["native_invoked"]
            else:
                with pytest.raises(tls.control.RuntimeControlError):
                    caller.dispatch(nodes.request(n, "create"))
                assert (
                    n.handler.authority.journal.state()["operations"]["create"]["exit_code"] is None
                )
            assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]
            assert caller.dispatch(nodes.request(n, "delete"))["native_invoked"]


def test_native_current_state_is_read_after_central_network_delay(
    prepared, certificates, h, metered_user
):
    state = prepared[0][4]

    class Changed(APITransport):
        def open(self, request, timeout):
            result = super().open(request, timeout)
            state[0] = replace(state[0], ownership_current=False, allocation_current=False)
            return result

    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates, transport=Changed(h.client))
        current = p(n.handler.native.target, "create")
        assert not current.ownership_current and not current.allocation_current
        assert "create" not in n.handler.authority.journal.state()["operations"]


def test_revocation_after_actual_ELF_effect_preserves_Unresolved_without_relaunch(
    prepared, certificates, h, metered_user, monkeypatch
):
    from gpu_platform_agent import scoped_runc

    old = scoped_runc._Native.invoke_checked

    def revoked(adapter, target, operation, *, before_effect):
        code = old(adapter, target, operation, before_effect=before_effect)
        if operation == "create":
            assert membership(h).status_code == 200
        return code

    with nodes.reopened(prepared) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            with monkeypatch.context() as patch:
                patch.setattr(scoped_runc._Native, "invoke_checked", revoked)
                with pytest.raises(tls.control.RuntimeControlError):
                    caller.dispatch(nodes.request(n, "create"))
            assert n.handler.authority.journal.state()["operations"]["create"]["exit_code"] is None
    with nodes.reopened(prepared, recovery_only=True) as n:
        p, _ = permissions(n, h, metered_user, certificates)
        with tls.endpoint(n, certificates, authorize=p.authorize) as (caller, _, _, _):
            with pytest.raises(tls.control.RuntimeControlError):
                caller.dispatch(nodes.request(n, "create"))
            assert caller.dispatch(nodes.request(n, "kill"))["native_invoked"]
