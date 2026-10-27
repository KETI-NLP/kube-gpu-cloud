"""Real private config/kernel custody; native/central/Pod positives stay TEST."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path

import pytest
import test_runtime_pilot_inputs as capsules
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent.runtime_daemon_process import DaemonProcessError, runtime_handler_config
from test_runtime_kubelet_preflight import snapshot
from test_runtime_kubelet_whole_resources import (
    bound as bound,
)
from test_runtime_kubelet_whole_resources import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_whole_resources import (
    coordinator as coordinator,
)
from test_runtime_kubelet_whole_resources import custody
from test_runtime_kubelet_whole_resources import (
    declaration as declaration,
)
from test_runtime_kubelet_whole_resources import (
    envelope as envelope,
)
from test_runtime_kubelet_whole_resources import (
    prepared as prepared,
)
from test_runtime_kubelet_whole_resources import (
    target as target,
)
from test_runtime_kubelet_whole_resources import (
    whole as whole,
)

from scripts import install_runtime_pilot_inputs as installer


def alias(raw, old="gpu-platform", new="gpu-platform-scoped"):
    """Independent TEST config declaration, never received CRI or an authority."""
    text = raw.decode()
    start = text.index('[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.' + old + "]")
    end = text.find('[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.runc]', start + 1)
    section = text[start:] if end == -1 else text[start:end]
    section = section.replace("runtimes." + old, "runtimes." + new)
    return (text + "\n" + section).encode()


@pytest.fixture
def source(tmp_path):
    return capsules.inputs.__wrapped__(tmp_path)


def test_legacy_capsule_decode_does_not_certify_missing_current_handler(source):
    raw = source["config"].read_bytes()
    reference = source["kwargs"]["image_reference"]
    installer.runtime_config_policy(raw, reference, installer.PREFIX)
    with pytest.raises(DaemonProcessError):
        runtime_handler_config(raw, str(installer.PREFIX), "gpu-platform-scoped")
    capsules.build(source)
    result = json.loads((source["kwargs"]["output_dir"] / "manifest.json").read_bytes())
    assert not result["daemon_started"]


def test_fixed_same_backend_alias_is_accepted_without_native_admission(source):
    raw = alias(source["config"].read_bytes())
    source["config"].write_bytes(raw)
    installer.runtime_config_policy(raw, source["kwargs"]["image_reference"], installer.PREFIX)
    assert runtime_handler_config(raw, str(installer.PREFIX), "gpu-platform-scoped") is None
    capsules.build(source)
    result = json.loads((source["kwargs"]["output_dir"] / "manifest.json").read_bytes())
    assert not result["daemon_started"] and not result["pilot_installed"]


@pytest.mark.parametrize(
    "old,new",
    [
        (
            'runtime_type = "io.containerd.gpu-platform.v1"',
            'runtime_type = "io.containerd.runc.v2"',
        ),
        ('sandboxer = "podsandbox"', 'sandboxer = "foreign"'),
        ('snapshotter = "native"', 'snapshotter = "overlayfs"'),
        ("SystemdCgroup = false", "SystemdCgroup = true"),
        ("SystemdCgroup = false", "SystemdCgroup = 0"),
        ("NoNewKeyring = true", "NoNewKeyring = 1"),
        ("NoPivotRoot = true", "NoPivotRoot = false"),
        ("IoUid = 0", "IoUid = false"),
        ("IoGid = 0", "IoGid = 65532"),
        ("/python/bin/gpu-platform-runtime-cri", "/python/bin/foreign"),
        ("/bin/containerd-shim-gpu-platform-v1", "/bin/foreign"),
        ("Root = ", "Foreign = "),
        ("IoUid = 0", "IoUid = 0\nExtra = true"),
    ],
)
def test_alias_cannot_redirect_backend_privilege_options_or_paths(source, old, new):
    raw = alias(source["config"].read_bytes())
    pos = raw.index(b"runtimes.gpu-platform-scoped]")
    raw = raw[:pos] + raw[pos:].replace(old.encode(), new.encode())
    source["config"].write_bytes(raw)
    with pytest.raises(capsules.module.InputCapsuleError):
        capsules.build(source)
    assert not source["kwargs"]["output_dir"].exists()
    with pytest.raises(DaemonProcessError):
        runtime_handler_config(raw, str(installer.PREFIX), "gpu-platform-scoped")


@pytest.mark.parametrize("handler", ["foreign", "runc-extra", "gpu-platform-scoped-extra"])
def test_arbitrary_install_alias_is_not_added_to_fixed_allowlist(source, handler):
    raw = alias(source["config"].read_bytes(), new=handler)
    with pytest.raises(installer.InstallationError):
        installer.runtime_config_policy(raw, source["kwargs"]["image_reference"], installer.PREFIX)


@pytest.mark.parametrize(
    "raw", [None, True, "TOML", b"", b"\xff", pytest.param(b"x" * (1048576 + 1), id="oversized")]
)
def test_bad_raw_never_becomes_startup_configuration(raw):
    with pytest.raises(DaemonProcessError):
        runtime_handler_config(raw, "/var/lib/gpu-platform/TEST", "gpu-platform-scoped")


@pytest.mark.parametrize("handler", [None, True, 3, "", "missing", "../gpu-platform-scoped"])
def test_bad_or_missing_handler_rejected(source, handler):
    raw = alias(source["config"].read_bytes())
    with pytest.raises(DaemonProcessError):
        runtime_handler_config(raw, str(installer.PREFIX), handler)


@pytest.mark.parametrize("change", ["missing", "different-backend", "wrong-digest", "symlink"])
def test_whole_first_guard_denies_before_listener_S1_or_native_and_keeps_FDs(whole, change):
    value, write, primary, calls = whole
    value = deepcopy(value)
    daemon = value["startup"]["daemon"]
    config = Path(daemon["config"])
    before = snapshot(value, primary)
    if change == "missing":
        config.unlink()
    elif change == "different-backend":
        config.write_bytes(
            config.read_bytes().replace(b"io.containerd.gpu-platform.v1", b"foreign")
        )
        daemon["config_sha256"] = hashlib.sha256(config.read_bytes()).hexdigest()
    elif change == "wrong-digest":
        daemon["config_sha256"] = "0" * 64
    else:
        original = config.with_name("original.toml")
        config.rename(original)
        config.symlink_to(original)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        with pytest.raises((ValueError, OSError)):
            command.check_first_inputs(value, guard, primary=primary)
    assert snapshot(value, primary)[1:] == before[1:]
    assert not Path(value["listener"]["path"]).exists() and not calls


def test_original_private_config_replacement_after_snapshot_denies_provision_without_cleanup(whole):
    value, write, primary, calls = whole
    config = Path(value["startup"]["daemon"]["config"])
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        command.check_first_inputs(value, guard, primary=primary)
        original = config.with_name("original.toml")
        config.rename(original)
        config.write_bytes(original.read_bytes())
        config.chmod(0o600)
        foreign = config.stat()
        with pytest.raises(ValueError):
            command.OriginalKubeletResources(value, guard, primary=primary)
        assert config.stat() == foreign
    assert original.exists() and not calls and not Path(value["listener"]["path"]).exists()


def test_32_readonly_proposals_and_new_custody_keep_originals_and_create_no_listener(whole):
    value, write, primary, calls = whole

    def review(_):
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            command.check_first_inputs(value, guard, primary=primary)
            return True

    # One input file is written before parallel readers; no input-write race.
    path = write(value)
    before = snapshot(value, primary)
    with ThreadPoolExecutor(max_workers=32) as pool:

        def read_only(_):
            with ExitStack() as stack:
                guard = command._Custody(stack)
                guard.retain(path, 2 * 1024**2)
                guard.approve(command.identity(value["actor"]))
                command.check_first_inputs(value, guard, primary=primary)
                return True

        assert all(pool.map(read_only, range(32)))
    assert review(0)
    assert snapshot(value, primary) == before and not calls
