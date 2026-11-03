"""Trusted builder inputs/nofollow paths; BPF/host callbacks TEST only."""

from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
from gpu_platform_agent.runtime_gpu_kernel_custody import GPUKernelCustodyError
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest


@pytest.fixture
def config(tmp_path, monkeypatch):
    directory = tmp_path / "original"
    directory.mkdir(mode=0o700)
    pin = DirectoryPin.capture(str(directory))
    root = replace(pin, owner=0)
    matches = DirectoryPin.matches
    monkeypatch.setattr(
        DirectoryPin, "matches", lambda self, fd: matches(pin if self == root else self, fd)
    )
    host = object.__new__(OriginalGPUHostInstaller)
    host.bootstrap = host.bootstrap_pin = None  # Explicit legacy TEST host.
    host.plan = SimpleNamespace(sha256="a" * 64, scope=object())
    host.journal = object()
    host._current = lambda: None  # TEST only; no original host admission proof.
    return host, str(directory), root


@pytest.mark.parametrize(
    "change", ["missing-path", "missing-pin", "owner", "inode", "mode", "bool", "symlink"]
)
def test_closed_directory_declared_before_builder_rejects_invalid_input(config, tmp_path, change):
    host, directory, pin = config
    if change == "missing-path":
        directory = None
    elif change == "missing-pin":
        pin = None
    elif change == "owner":
        pin = replace(pin, owner=1000)
    elif change == "inode":
        pin = replace(pin, inode=pin.inode + 1)
    elif change == "mode":
        pin = replace(pin, mode=0o40755)
    elif change == "bool":
        pin = replace(pin, owner=False)
    else:
        path = tmp_path / "alias"
        path.symlink_to(directory, target_is_directory=True)
        directory = str(path)
    with pytest.raises((ValueError, OSError)):
        runtime.OriginalGPUHostRuntime(
            host, link_pin_directory=directory, link_pin_directory_pin=pin
        )


def test_original_destination_policy_cannot_be_changed_after_composition(config):
    host, directory, pin = config
    session = runtime.OriginalGPUHostRuntime(
        host, link_pin_directory=directory, link_pin_directory_pin=pin
    )
    session._local()
    session.link_pin_directory = directory + "/other"
    with pytest.raises(ValueError):
        session._local()


def test_same_runtime_forwards_native_link_pin_to_original_installer_before_effect(
    config, monkeypatch
):
    _exercise_pinned_composition(config, monkeypatch, reject_preflight=False)


def test_rejected_preflight_never_constructs_pinned_boundary(config, monkeypatch):
    _exercise_pinned_composition(config, monkeypatch, reject_preflight=True)


def _exercise_pinned_composition(config, monkeypatch, *, reject_preflight):
    host, directory, pin = config
    host.root, host.manager = object(), SimpleNamespace(peer=object())
    host.groups = {"parent": object()}
    session = runtime.OriginalGPUHostRuntime(
        host, link_pin_directory=directory, link_pin_directory_pin=pin
    )
    owner = session.owner = object()
    session.current = lambda: session._local()  # Explicit TEST metadata-only projection.
    binding = dict(target_sha256="b" * 64)
    node = SimpleNamespace(
        handler=SimpleNamespace(
            native=SimpleNamespace(target=SimpleNamespace(scope=host.plan.scope)),
            authority=SimpleNamespace(journal=SimpleNamespace(binding=binding)),
        )
    )
    calls = []
    lease, policy = SimpleNamespace(owner=owner), object()
    preflight_inputs = (lease, host.manager.peer, host.root, host.groups["parent"], policy)
    rejected = GPUKernelCustodyError()

    def preflight(*args):
        # Explicit TEST port: synthetic host/lease inputs cannot pass the real
        # host census. Verify exact original inputs and ordering, not authority.
        assert len(args) == len(preflight_inputs)
        assert all(
            actual is expected for actual, expected in zip(args, preflight_inputs, strict=True)
        )
        calls.append("preflight")
        if reject_preflight:
            raise rejected

    def filesystem(self, fd):
        if reject_preflight:
            pytest.fail("pin filesystem reached after rejected preflight")

    class Installer:
        def __init__(self, *args, **kwargs):
            calls.append((args, kwargs))

        def install(self):
            calls.append("install")

    # Real closed constructors/path validation, TEST filesystem magic and
    # installer; no mount/OBJ_PIN/LINK_CREATE or actual authority.
    monkeypatch.setattr(runtime, "preflight_host_fds", preflight)
    monkeypatch.setattr(OriginalLinkPinPort, "_filesystem", filesystem)
    monkeypatch.setattr(runtime, "OriginalGPUKernelInstaller", Installer)
    kernel = BpfDeviceKernel()
    if reject_preflight:
        with pytest.raises(GPUKernelCustodyError) as error:
            session._install_boundary(node, lease, policy, kernel=kernel)
        assert error.value is rejected and calls == ["preflight"]
        assert session.boundary is None
        return
    session._install_boundary(node, lease, policy, kernel=kernel)
    assert len(calls) == 3 and calls[0] == "preflight" and calls[2] == "install"
    args, kwargs = calls[1]
    assert args[0] is node and kwargs["kernel"] is kernel
    assert type(kwargs["link_kernel"]) is BpfCgroupDeviceLink
    port = kwargs["link_pin_port"]
    assert type(port) is OriginalLinkPinPort and port.link_port is kwargs["link_kernel"]
    assert (port.directory, port.directory_pin, port.leaf) == (
        directory,
        pin,
        "gpu_root_" + digest(binding),
    )
