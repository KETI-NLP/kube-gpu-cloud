"""CPU subprocesses only; argv classification is a negative transport guard."""

import select
import subprocess
import sys
from dataclasses import asdict
from types import SimpleNamespace

import pytest
import test_runtime_first_pilot_driver as pilots
import test_runtime_original_installer_port as ports
from gpu_platform_agent.runtime_cri_peer import ShimIdentity

from scripts.runtime_original_installer_port import (
    KubeletDependentRouteControlRejected,
    OriginalInstallerPort,
)


@pytest.fixture
def channel():
    children = []

    def make(binary, before, remote=()):
        # A real TEST Python CPU peer, with argv[0] shaped like a known CLI.
        # executable= selects Python; it never invokes a real cluster command.
        argv = [binary, "-I", "-B", "-u", "-c", ports.PEER, "normal", *before, "--", *remote]
        child = subprocess.Popen(
            argv,
            executable=sys.executable,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        children.append(child)
        assert select.select([child.stdout], [], [], 5)[0]
        assert child.stdout.readline() == b"TEST-PipeReady\n"

        def fresh():
            return asdict(
                ShimIdentity(
                    100,
                    1,
                    100,
                    "00000000-0000-0000-0000-000000000001",
                    0,
                    0,
                    "a" * 64,
                    "/",
                    ((1, 2), (3, 4), (5, 6)),
                )
            )

        return OriginalInstallerPort(child, fresh, timeout=2)

    yield make
    for child in children:
        child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()


@pytest.mark.parametrize("binary", ["kubectl", "/usr/local/bin/kubectl", "/TEST/oc"])
def test_known_kubelet_exec_cannot_activate_and_negative_guard_does_not_block_cleanup(
    channel, binary
):
    port = channel(binary, ("--kubeconfig", "/TEST/not-a-credential", "exec", "pod"))
    port.bind({"TEST": "member"})
    with pytest.raises(KubeletDependentRouteControlRejected):
        port.activate()
    assert port.effects == {"bind"} and port.pending is None and not port.transport_rejected
    # The peer's TEST restore cannot prove actual node/GPU restoration.
    assert port.restore()["transition"] == {}
    port.close()


@pytest.mark.parametrize(
    "binary,before,remote",
    [
        (sys.executable, (), ("exec",)),
        ("/TEST/kubectl", ("get", "pods"), ("exec",)),
    ],
)
def test_negative_check_is_not_an_independence_or_authority_attestation(
    channel, binary, before, remote
):
    port = channel(binary, before, remote)
    assert port.reject_kubelet_dependent_route_control() is None
    assert not port.effects and port.pending is None
    port.close()


def test_changed_argv_is_not_a_way_to_clear_the_known_dependency(channel):
    port = channel("/TEST/kubectl", ("exec", "pod"))
    port.child.args[0] = "/TEST/pretend-independent"
    with pytest.raises(ValueError):
        port.activate()
    assert not port.effects and port.pending is None


@pytest.mark.parametrize("step", ["preflight", "request_admission"])
def test_pair_rejects_before_observer_private_bootstrap_or_central_reservation(
    channel, tmp_path, step
):
    from scripts.runtime_first_pilot_driver import FirstPilotDriver

    port = channel("/TEST/kubectl", ("exec", "pod"))
    # Exercise the real driver guard on the real original port. The rest of
    # the driver is a TEST object: no current graph, API or central accountant.
    driver = object.__new__(FirstPilotDriver)
    driver.closed = driver.admission_attempted = False
    driver.sequence = None
    driver.startups = {"TEST": SimpleNamespace(port=port)}
    driver._owner = lambda: None
    driver.observer = SimpleNamespace(preflight=lambda: pytest.fail("observer effect"))
    driver._current = lambda: pytest.fail("bootstrap/current network IO")
    with pytest.raises(KubeletDependentRouteControlRejected):
        getattr(driver, step)()
    assert not driver.admission_attempted and driver.sequence is None and not port.effects


@pytest.mark.parametrize("step", ["preflight", "request_admission"])
def test_existing_real_paired_driver_runs_negative_guard_before_any_other_step(
    pilot, monkeypatch, step
):
    driver = pilot.driver

    def deny():
        raise KubeletDependentRouteControlRejected("TEST known dependency")

    monkeypatch.setattr(pilot.nodes[1].start.port, "reject_kubelet_dependent_route_control", deny)
    with pytest.raises(KubeletDependentRouteControlRejected):
        getattr(driver, step)()
    assert not driver.admission_attempted and driver.sequence is None and not pilot.events
    assert not any(n.start.write_attempted for n in pilot.nodes)


# Reuse the real paired CPU startup fixture; no real admission API.
factory = pilots.factory
pilot = pilots.pilot
