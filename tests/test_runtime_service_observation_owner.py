"""Local original TLS/Node/S1/API; positive host/service graph remains TEST."""

# ruff: noqa: F401,F811
import socket

import pytest
from gpu_platform_agent.runtime_control_transport import RuntimeControlClient
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_control_transport import contexts
from test_runtime_cri_owner import running
from test_runtime_service_observation_control import (
    certificates,
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    remote,
    request,
    service,
    setup,
    target,
    terminal,
    window,
)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_original_service_owner_runs_same_mTLS_delivery_then_drains_without_new_listener(
    service, remote, certificates
):
    obj, s, _ = service
    server, context = contexts(certificates)
    calls = []

    def authorize(identity, target, custody, operation):
        assert identity == certificates["controller"][2]
        assert operation == "observation-flush"
        calls.append(operation)

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))  # TEST installer owns bind/listen.
        listener.listen(8)
        listener.setblocking(False)
        address = listener.getsockname()
        owner = obj.observation_owner(listener, server, authorize=authorize, workers=1)
        try:
            client = RuntimeControlClient(
                address, "node.invalid", certificates["server"][2], context
            )
            with running(owner):
                assert not calls  # Idle accept is not authority/source polling.
                result = client.dispatch(request(s["node"], "observation-flush"))
                assert result["delivered"] > 0 and result["native_invoked"] is False
            assert owner.completed == 1 and owner.active == owner.rejected == 0
            assert len(calls) == 2 and listener.getsockname() == address
            assert s["box"].status()["retained"] == s["box"].status()["acknowledged"] > 0
        finally:
            owner.close()  # Owned duplicate only, before original graph cleanup.
        assert listener.fileno() >= 0 and listener.getsockname() == address
