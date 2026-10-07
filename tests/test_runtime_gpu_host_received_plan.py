"""Actual original Go/store/lease + OCI hash handoff; host/central/GPU TEST.

No actual rootful CNI, device allocation, physical return or settlement.
"""

import hashlib
import sys
from pathlib import Path

import pytest
import test_runtime_cri_mount_inputs as mounted
import test_runtime_gpu_host_service as f
from gpu_platform_agent import (
    gpu_device_spec,
    oci_deadline,
    runtime_creator_lease,
    runtime_image,
    runtime_program,
    runtime_provision,
)
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_image import ImageRootfs

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
incoming = f.incoming
genesis = f.genesis
planned = f.planned
oracle = f.oracle
original_go_manager = f.original_go_manager


def test_authenticated_preCID_plan_binds_received_hash_without_future_spec_pin(
    planned, monkeypatch
):
    failures = []
    for module in (
        handoff,
        gpu_device_spec,
        oci_deadline,
        runtime_creator_lease,
        runtime_image,
        runtime_program,
        runtime_provision,
    ):
        original = module.check

        def checked(value, *, _original=original, _name=module.__name__):
            if not value:
                frame = sys._getframe(1)
                failures.append((_name, frame.f_code.co_name, frame.f_lineno))
            return _original(value)

        monkeypatch.setattr(module, "check", checked)
    with f.setup(planned, metadata=True) as (service, (plan, _, records, *_), _, _):
        service.start()
        assert f.begin(service, planned, records) == {"rejected": False}
        assert type(service.lease) is OriginalGPUPlanCreationLease
        assert plan.target.spec_sha256 == "0" * 64 and service.lease._execution is None
        options = dict(planned[0][1])
        options.update(
            creation_lease=service.lease,
            allocation=plan.member.handoff["allocation"],
            gpu_managed=True,
        )
        mounted.mount(planned)  # Original TEST-owned tree; not an actual System rootfs mount.
        program = planned[1].program
        options.update(
            program=program,
            image=ImageRootfs.prepare(
                planned[6]["archive"],
                reference=program.binding(plan.target),
                architecture=plan.target.binding.nodes[plan.target.rank].architecture,
                root=str(planned[2]),
            ),
        )
        options.pop("expected_spec_sha256")
        raw = Path(options["directory"], "config.json").read_bytes()
        assert not service.lease.owner._closed and not service.lease.owner._lost
        assert not service.lease._lost
        try:
            with service.lease.rpc():  # Original callback requires the SAME active admission RPC.
                bundle = handoff.handoff_bundle(plan.target, **options)
        except ValueError:
            pytest.fail(str(failures))  # Bounded TEST check locations, never private values.
        assert bundle.target.spec_sha256 == hashlib.sha256(raw).hexdigest()
        assert service.lease._execution is bundle.target
        assert Path(options["directory"], "config.json").read_bytes() == raw
        assert not service.lease.owner.gpu_claims
        assert not Path(plan.member.factory["journal_directory"]).exists()
        service.stop_worker()
