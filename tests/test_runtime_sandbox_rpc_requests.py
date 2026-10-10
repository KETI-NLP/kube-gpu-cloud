"""Local original Go/source/Unix RPC; central/Pod/native/permissions are TEST.

New packet check is real; no actual pause/GPU/allocation/settlement acceptance.
"""

from copy import deepcopy

import pytest
import test_runtime_member_requests as packets
import test_runtime_sandbox_rpc as rpc
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_evidence import canonical, digest

target = rpc.target
elf = rpc.elf
base = rpc.base
oracle = rpc.oracle
original_go_manager = rpc.original_go_manager
setup = rpc.setup


def enrich(s, *, application_image=None):
    """Explicit TEST central/template/API ports; never production policy rebasing."""
    old = s["original"]
    record = old.prepared.record()
    model = packets.case()["prepared"].record()["template"]["spec"]
    template = deepcopy(record["template"])
    template["spec"].update(model)
    security = template["spec"]["securityContext"]
    security["runAsUser"] = old.target.binding.run_as_user
    security["runAsGroup"] = old.target.binding.run_as_group
    container = template["spec"]["containers"][0]
    if application_image is not None:
        container["image"] = application_image.reference  # Explicit TEST central image selection.
    # These tests exercise CPU request transport only. Keep explicit TEST
    # no-Secret template; real bound Secret semantics have separate API tests.
    container["env"] = [v for v in container["env"] if "valueFrom" not in v]
    record.update(template=template, template_sha256=digest(template))
    prepared = PreparedRuntimeMember(old.target.sha256, canonical(record).decode())
    c = packets.build(old.target, prepared)
    if application_image is not None:
        from gpu_platform_evidence.runtime_cri_wire import message

        value = message("CreateContainerRequest").FromString(c["pair"][1])
        value.config.image.user_specified_image = application_image.reference
        value.config.image.image = "sha256:" + application_image.config_sha256
        c["pair"] = c["pair"][0], value.SerializeToString(deterministic=True)
    old.remote.prepare_member = lambda *_a, **_k: prepared
    old.graph.upstream.request = c["graph"].upstream.request
    return c


def values_for(values, c):
    import hashlib

    values.update(
        request=c["pair"][0],
        request_sha256=hashlib.sha256(c["pair"][0]).hexdigest(),
        container_template=c["pair"][1],
        runtime_environment=c["runtime"],
    )


def test_actual_original_RPC_checks_full_packet_then_source_and_one_effect(setup):
    c = enrich(setup)
    effects = []
    with rpc.original(setup) as (obj, root, owner):

        def handler(_raw, _ctx):
            effects.append("original-CPU-TEST")
            return rpc.source(setup, obj)

        with rpc.server(obj, root, handler, change=lambda v: values_for(v, c)) as (values, _):
            call = rpc.caller(values)
            result = call.run()
            assert result is obj.plan.target and effects == ["original-CPU-TEST"]
            assert call.container_template == c["pair"][1]
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            assert len(effects) == 1 and not owner._lost


@pytest.mark.parametrize("change", ["image", "environment", "uid", "resource"])
def test_bad_approved_pair_denied_before_native_RPC_no_fresh_retry(setup, change):
    c = enrich(setup)
    from gpu_platform_evidence.runtime_cri_wire import message

    value = message("CreateContainerRequest").FromString(c["pair"][1])
    if change == "image":
        value.config.image.image = "foreign@sha256:" + "b" * 64
    elif change == "environment":
        value.config.envs[0].value = "foreign"
    elif change == "uid":
        value.config.linux.security_context.run_as_user.value += 1
    else:
        value.config.linux.resources.cpu_quota += 1
    c["pair"] = (c["pair"][0], value.SerializeToString(deterministic=True))
    effects = []
    with rpc.original(setup) as (obj, root, _):
        with rpc.server(
            obj, root, lambda *_: effects.append("forbidden"), change=lambda v: values_for(v, c)
        ) as (values, _):
            # Existing strict user policy rejects UID at construction, others
            # require central/current Pod semantics during the first frame.
            with pytest.raises(rpc.module.SandboxRPCError):
                call = rpc.caller(values)
                call.run()
            assert not effects and not obj.plan.attempted and obj.plan.target is None


@pytest.mark.parametrize("change", ["label", "annotation", "spec"])
def test_Pod_change_across_resolution_never_rebases_original_packet(setup, monkeypatch, change):
    from gpu_platform_agent import runtime_member_requests as contract

    c = enrich(setup)
    validate = contract.validate_requests

    def raced(*a, **kw):
        validate(*a, **kw)
        if change == "spec":
            c["pod"]["spec"]["containers"][0]["image"] = "foreign"
        else:
            c["pod"]["metadata"].setdefault("labels" if change == "label" else "annotations", {})[
                "nonplatform-change"
            ] = "changed"

    monkeypatch.setattr(contract, "validate_requests", raced)  # TEST race after REAL check only.
    effects = []
    with rpc.original(setup) as (obj, root, _):
        with rpc.server(
            obj, root, lambda *_: effects.append("forbidden"), change=lambda v: values_for(v, c)
        ) as (values, _):
            call = rpc.caller(values)
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            assert not effects and not obj.plan.attempted and obj.plan.target is None


def test_deferred_Run_without_future_Create_uses_real_original_lease_and_receipt(setup, tmp_path):
    from test_runtime_sandbox_image import approved

    image = approved(tmp_path)
    c = enrich(setup, application_image=image)
    effects = []

    def change(values):
        values_for(values, c)
        values.update(container_template=None, application_image=image, deferred_create=True)

    with rpc.original(setup) as (obj, root, owner):

        def handler(_raw, _ctx):
            effects.append("TEST-native-Run")
            return rpc.source(setup, obj)

        with rpc.server(obj, root, handler, change=change) as (values, _):
            call = rpc.caller(values)
            assert call.container_template is None and call.deferred_create is True
            assert call.run() is obj.plan.target
            prep = obj.factory["preparation"]
            receipt = prep.graph.receipt
            assert prep.observed_pod("original-pod")
            assert prep.graph.receipt == receipt and effects == ["TEST-native-Run"]
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            assert effects == ["TEST-native-Run"] and not owner._lost


@pytest.mark.parametrize("change", ["label", "annotation", "spec"])
def test_deferred_Run_current_Pod_race_denied_before_original_effect(
    setup, tmp_path, monkeypatch, change
):
    from gpu_platform_agent import runtime_member_requests as contract
    from test_runtime_sandbox_image import approved

    image = approved(tmp_path)
    c = enrich(setup, application_image=image)
    original = contract.validate_sandbox_request

    def validate(*args, **kw):
        result = original(*args, **kw)
        if change == "spec":
            c["pod"]["spec"]["containers"][0]["image"] = "foreign"
        else:
            c["pod"]["metadata"].setdefault("labels" if change == "label" else "annotations", {})[
                "raced"
            ] = "changed"
        return result

    monkeypatch.setattr(contract, "validate_sandbox_request", validate)
    effects = []

    def values(values):
        values_for(values, c)
        values.update(container_template=None, application_image=image, deferred_create=True)

    with rpc.original(setup) as (obj, root, _):
        with rpc.server(obj, root, lambda *_: effects.append("forbidden"), change=values) as (
            config,
            _,
        ):
            call = rpc.caller(config)
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            assert not effects and not obj.plan.attempted and obj.plan.target is None


@pytest.mark.parametrize("failure", [None, "intent", "reply", "late-source", "post-intent-revoke"])
def test_original_RPC_first_wire_durable_before_effect_and_lost_response(
    setup, tmp_path, monkeypatch, failure
):
    import os

    import grpc
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity
    from gpu_platform_evidence.runtime_cri_wire import message
    from runtime_gpu_reference_fixture import retained
    from test_runtime_cri_request_order import reordered
    from test_runtime_host_cri_custody import capture_for

    c = enrich(setup)
    target = setup["original"].target
    j, plan = retained(tmp_path, target.scope, ShimIdentity.inspect_kernel(os.getpid()))
    effects = []
    try:
        with rpc.original(setup) as (obj, root, _):
            cap = capture_for(j, plan, target, sandbox=obj)
            if failure == "post-intent-revoke":
                original_begin = cap.begin

                def revoke(*a, **kw):
                    original_begin(*a, **kw)
                    obj.closed = True  # Explicit TEST revocation after commit, before channel.

                monkeypatch.setattr(cap, "begin", revoke)
            first = reordered(c["pair"][0], message("RunPodSandboxRequest").DESCRIPTOR)

            def handler(_raw, ctx):
                assert j.host_cri_wire(cap.execution, "RunPodSandbox", "HostCRIIntent") == first
                assert j.host_read()["unknown_request_outcome"]
                effects.append("TEST-native-Run")
                if failure == "reply":
                    ctx.abort(grpc.StatusCode.UNAVAILABLE, "TEST reply lost")
                answer = rpc.source(setup, obj)
                if failure == "late-source":
                    # A well-formed response is not independent source proof.
                    obj.plan.target = None
                return answer

            def config(v):
                values_for(v, c)
                v.update(cri_capture=cap, received_request=first)

            if failure == "intent":

                def reject(*_a, **_k):
                    raise OSError("TEST durable store unavailable")

                monkeypatch.setattr(j, "host_cri_event", reject)
            with rpc.server(obj, root, handler, change=config) as (values, _):
                call = rpc.caller(values)
                if failure is None:
                    assert call.run() is obj.plan.target
                else:
                    with pytest.raises(rpc.module.SandboxRPCError):
                        call.run()
                with pytest.raises(rpc.module.SandboxRPCError):
                    call.run()
                assert len(effects) == (failure not in {"intent", "post-intent-revoke"})
                assert j.host_read()["unknown_request_outcome"] == (
                    failure in {"reply", "post-intent-revoke"}
                )
                if failure != "intent":
                    assert j.host_cri_wire(cap.execution, "RunPodSandbox", "HostCRIIntent") == first
                call.close()
    finally:
        j.close()
