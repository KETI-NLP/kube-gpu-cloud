"""Actual original Go enrollment; host/central/network authority are TEST only."""

import pytest
import test_runtime_gpu_host_assembly as f
from test_runtime_gpu_host_network import network_inputs

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.f.fixture.inputs
incoming = f.incoming
genesis = f.genesis
planned = f.planned
oracle = f.oracle
original_go_manager = f.original_go_manager


def test_operational_assembly_supplies_only_its_same_pre_CID_graph(planned, monkeypatch, tmp_path):
    path = tmp_path / "pre-CID-network-TEST"
    path.write_bytes(b"TEST unbound namespace, not actual CNI")
    network, _, _, _ = network_inputs(planned[0][0], path, monkeypatch)

    def declared(values):
        values["handoff"]["network_namespace"] = network

    try:
        with f.setup(planned, mutate=declared) as ((plan, owner, records, *_), _, seen):
            assert f.f.enroll(planned, owner, records) == {"rejected": False}
            obj = seen["assembly"]
            assert plan.member.handoff["network_membership"] is obj.graph
            assert plan.member.handoff["network_namespace"] is network
            assert network.path is None  # Enrollment never discovers/creates a network.
            with plan.creation_lease.rpc():
                assert f.f.fixture.supply_f.command(planned[0], "supply-finish") == {
                    "rejected": False
                }
    finally:
        network.close()


def test_external_graph_cannot_be_supplied_as_an_installation_policy(planned):
    def declared(values):
        values["handoff"]["network_membership"] = lambda *_: True  # TEST invalid input.

    with pytest.raises(ValueError), f.setup(planned, mutate=declared):
        pytest.fail("foreign graph reached operational member")
