"""Real local mTLS/Node/S1/API; positive host/root/GPU/actor ports are TEST.

The binding is metadata from one already-retained Node, never a new owner,
an inventory/discovery API, source adoption or allocation/fence authority.
"""

# ruff: noqa: F401,F811
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack

import pytest
from gpu_platform_agent import runtime_control_transport as control
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_control_transport import endpoint
from test_runtime_exited_history_control import launch
from test_runtime_original_observation_frame import execution, material, writer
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

from scripts import runtime_original_native_frame as frame

REFERENCE = {"operation": control.OBSERVATION_REFERENCE}


@pytest.mark.parametrize(
    "selector", ["target_sha256", "custody_sha256", "node_uid", "source", "fd", "path", "provider"]
)
def test_reference_cannot_select_or_adopt_any_other_original(selector):
    value = REFERENCE | {selector: "a" * 64}
    with pytest.raises(ValueError):
        control.request_valid(value)
    with pytest.raises(ValueError):
        frame.observation_request(value)
    assert frame.observation_request(REFERENCE) == REFERENCE


def reference_result():
    return dict(
        operation=control.OBSERVATION_REFERENCE,
        target_sha256="a" * 64,
        custody_sha256="b" * 64,
        native_invoked=False,
        **{name: False for name in control.OBSERVATION_AUTHORITY_FLAGS},
    )


@pytest.mark.parametrize(
    "fault",
    [*control.OBSERVATION_AUTHORITY_FLAGS, "target", "custody", "native", "extra", "operation"],
)
def test_closed_binding_result_cannot_be_authority_or_unvalidated_bytes(fault):
    value = reference_result()
    control.result_valid(value, REFERENCE)
    if fault in control.OBSERVATION_AUTHORITY_FLAGS:
        value[fault] = True
    elif fault in {"target", "custody"}:
        value[fault + "_sha256"] = "invalid"
    elif fault == "native":
        value["native_invoked"] = True
    elif fault == "extra":
        value["node_path"] = "/TEST/not-a-selector"
    else:
        value["operation"] = "state"
    with pytest.raises(ValueError):
        control.result_valid(value, REFERENCE)


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("finish_history", [False, True])
def test_original_frame_reference_drives_flush_without_guessed_target_or_custody(
    service, remote, certificates, tmp_path, monkeypatch, finish_history
):
    obj, s, _ = service
    before = s["history"].recorder.journal.bundle()
    outbox = s["box"].status()
    with ExitStack() as stack:
        # TEST actor/tmpfs port only; product _main still checks actual root/custody.
        _, client, retained = frame.bind_original_observation(
            execution(),
            material(certificates),
            stage=tmp_path,
            write=writer(tmp_path),
            stack=stack,
            custody=_Custody(stack),
            current=lambda: None,
        )
        retained.start(obj, s["node"].handler.authority.current_reader.remote)
        try:
            with monkeypatch.context() as patch:
                patch.setattr(
                    s["node"],
                    "dispatch",
                    lambda *_: pytest.fail("reference dispatched a Node operation"),
                )
                response = frame.dispatch_original_observation(client, REFERENCE, lambda: None)
                again = frame.dispatch_original_observation(client, REFERENCE, lambda: None)
            assert response == again and response["request_sha256"] == digest(REFERENCE)
            binding = response["result"]
            assert binding["target_sha256"] == s["node"].target_sha256
            assert binding["custody_sha256"] == s["node"].custody_sha256
            assert s["history"].recorder.journal.bundle() == before
            assert s["box"].status() == outbox
            control.result_valid(binding, REFERENCE)
            # Neither reference was fabricated from fixture Node internals by the caller.
            flush = {name: binding[name] for name in ("target_sha256", "custody_sha256")}
            if finish_history:
                launch(s)  # Explicit TEST GPU/exit ports, not actual allocation/end authority.
                finished = threading.Event()
                real_write = control.write_frame

                def lost(channel, value, limit, end):
                    if value.get("result", {}).get("operation") == "rm-history-finish-exited":
                        finished.set()  # The SAME original dispatch/local S1 copy completed.
                        raise OSError("TEST terminal response lost")
                    return real_write(channel, value, limit, end)

                command = flush | dict(operation="rm-history-finish-exited")
                with monkeypatch.context() as patch, ThreadPoolExecutor(1) as pool:
                    patch.setattr(control, "write_frame", lost)
                    future = pool.submit(
                        frame.dispatch_original_observation, client, command, lambda: None
                    )
                    # The 10s transport bound is NOT a native/sensor deadline.
                    # Do not cancel, restart, resample or release on client loss.
                    assert finished.wait(240)
                    with pytest.raises(control.RuntimeControlError):
                        future.result(timeout=15)
                preserved, view = (
                    s["history"].recorder.journal.bundle(),
                    s["history"].last_user_task_view,
                )
                closed = frame.dispatch_original_observation(
                    client,
                    command,
                    lambda: None,  # Explicit cached Planned replay, not retry loop.
                )["result"]
                assert s["history"].recorder.journal.bundle() == preserved
                assert s["history"].last_user_task_view is view
                assert closed["history_closed"] and closed["observation_copied"]
                assert all(closed[k] is False for k in control.OBSERVATION_AUTHORITY_FLAGS)
                assert (
                    s["history"].recorder._entry(wire.CLIENT_STORAGE_MODE)["end"]["reason"]
                    == "Planned"
                )
            flush["operation"] = "observation-flush"
            result = frame.dispatch_original_observation(client, flush, lambda: None)
            assert result["result"]["delivered"] > 0
            assert s["box"].status()["retained"] == s["box"].status()["acknowledged"] > 0
        finally:
            retained.close()


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("deny_at", [1, 2])
def test_reference_requires_current_peer_scope_before_and_after_snapshot(
    service, certificates, deny_at
):
    obj, s, _ = service
    before = s["history"].recorder.journal.bundle()
    reads = []

    def authorize(identity, target, custody, operation):
        reads.append(operation)
        assert identity == certificates["controller"][2]
        assert (target, custody) == (s["node"].target_sha256, s["node"].custody_sha256)
        if len(reads) == deny_at:
            raise PermissionError("TEST current scope lost")

    with endpoint(
        s["node"], certificates, authorize=authorize, server_factory=obj.observation_control
    ) as (client, _, _, _):
        with pytest.raises(control.RuntimeControlError):
            client.dispatch(REFERENCE)
    assert reads == [control.OBSERVATION_REFERENCE] * deny_at
    assert s["history"].recorder.journal.bundle() == before
    assert s["box"].status()["retained"] == 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("fault", ["plan", "issuer", "target", "custody", "node", "bound"])
def test_changed_original_graph_cannot_publish_a_replacement_binding(
    service, certificates, monkeypatch, fault
):
    obj, s, _ = service
    before = s["history"].recorder.journal.bundle()
    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        _,
        calls,
        _,
    ):
        with monkeypatch.context() as patch:
            if fault == "plan":
                patch.setattr(obj, "plan", None)
            elif fault == "issuer":
                patch.setattr(s["node"].handler.authority, "gpu_allocation_issuer", None)
            elif fault in {"node", "bound"}:
                patch.setattr(obj.plan.member.control.first, fault, None)
            else:
                patch.setattr(s["node"], fault + "_sha256", "e" * 64)
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(REFERENCE)
            assert not calls
    assert s["history"].recorder.journal.bundle() == before


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_concurrent_binding_reads_keep_same_original_graph_without_journal_mutation(
    service, certificates
):
    obj, s, _ = service
    before = s["history"].recorder.journal.bundle()
    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        _,
        calls,
        _,
    ):
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: client.dispatch(REFERENCE), range(4)))
        assert all(result == results[0] for result in results) and len(calls) == 8
    assert s["history"].recorder.journal.bundle() == before
    assert s["box"].status()["retained"] == 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
@pytest.mark.parametrize("client_name", [None, "stranger", "expired"])
def test_reference_never_uses_CA_membership_or_missing_certificate_as_delegation(
    service, certificates, client_name
):
    obj, s, _ = service
    with endpoint(
        s["node"], certificates, client=client_name, server_factory=obj.observation_control
    ) as (client, _, _, _):
        with pytest.raises(control.RuntimeControlError):
            client.dispatch(REFERENCE)
    assert s["box"].status()["retained"] == 0


@pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True)
def test_lost_reference_response_repeats_only_metadata_on_same_bound_server(
    service, certificates, monkeypatch
):
    obj, s, _ = service
    before = s["history"].recorder.journal.bundle()
    real = control.write_frame

    def lost(channel, value, limit, end):
        if limit == control.RESPONSE_LIMIT:
            raise OSError("TEST response lost after metadata")
        return real(channel, value, limit, end)

    with endpoint(s["node"], certificates, server_factory=obj.observation_control) as (
        client,
        _,
        calls,
        _,
    ):
        with monkeypatch.context() as patch:
            patch.setattr(control, "write_frame", lost)
            with pytest.raises(control.RuntimeControlError):
                client.dispatch(REFERENCE)
        result = client.dispatch(REFERENCE)  # Explicit read, not an automatic operation retry.
        assert result["target_sha256"] == s["node"].target_sha256 and len(calls) == 4
    assert s["history"].recorder.journal.bundle() == before
    assert s["box"].status()["retained"] == 0
