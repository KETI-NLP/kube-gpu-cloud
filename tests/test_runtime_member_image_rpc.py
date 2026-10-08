"""Real OCI/Go/Unix/pidfd; original central/native/Kubernetes rights TEST."""

from pathlib import Path

import pytest
import test_runtime_sandbox_image as images
import test_runtime_sandbox_rpc as rpc
import test_runtime_sandbox_rpc_requests as fixtures
from gpu_platform_agent import runtime_member_requests as contract
from gpu_platform_evidence.runtime_cri_wire import message

target = fixtures.target
elf = fixtures.elf
base = fixtures.base
oracle = fixtures.oracle
original_go_manager = fixtures.original_go_manager
setup = fixtures.setup


@pytest.mark.parametrize("change", [None, "config-id", "no-approval", "after-resolution"])
def test_same_original_RPC_uses_verified_config_image_and_rejects_change_before_effect(
    setup, tmp_path, monkeypatch, change
):
    image = images.approved(tmp_path)
    c = fixtures.enrich(setup, application_image=image)
    if change == "config-id":
        value = message("CreateContainerRequest").FromString(c["pair"][1])
        value.config.image.image = "sha256:" + "b" * 64
        c["pair"] = c["pair"][0], value.SerializeToString(deterministic=True)
    if change == "after-resolution":
        validate = contract.validate_requests

        def raced(*a, **kw):
            validate(*a, **kw)
            path = Path(image.archive)
            path.write_bytes(path.read_bytes() + b"\0")  # TEST race after the real check.

        monkeypatch.setattr(contract, "validate_requests", raced)
    effects = []

    def inputs(values):
        fixtures.values_for(values, c)
        if change != "no-approval":
            values["application_image"] = image

    with rpc.original(setup) as (obj, root, _):

        def handler(_raw, _ctx):
            effects.append("original-CPU-TEST")
            return rpc.source(setup, obj)

        with rpc.server(obj, root, handler, change=inputs) as (values, _):
            call = rpc.caller(values)
            if change is None:
                assert call.run() is obj.plan.target and effects == ["original-CPU-TEST"]
                assert call.application_image is image
            else:
                with pytest.raises(rpc.module.SandboxRPCError):
                    call.run()
                assert not effects and not obj.plan.attempted and obj.plan.target is None
            with pytest.raises(rpc.module.SandboxRPCError):
                call.run()
            assert len(effects) == (1 if change is None else 0)
