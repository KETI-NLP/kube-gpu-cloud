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
