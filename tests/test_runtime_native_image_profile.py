"""New closed image envelope in own local user/net namespaces, NOT host/GPU."""

import copy
import json
import os
import subprocess
import sysconfig
from pathlib import Path

import gpu_platform_evidence
import pytest
from gpu_platform_agent import runtime_daemon_process as daemon
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_sandbox_current as sandbox
from test_runtime_daemon_cni_profile import CHILD
from test_runtime_daemon_process import elf as elf
from test_runtime_daemon_process import installed as installed


def test_old_profiles_and_exact_new_image_mask():
    assert daemon.execution_capabilities(daemon.METADATA_ONLY) == 0
    assert daemon.execution_capabilities(daemon.ROOTFUL_CNI) == 0x203000
    assert daemon.execution_capabilities(daemon.NATIVE_IMAGES) == 0x20301B
    assert daemon.NATIVE_IMAGE_CAPS & (1 << 31) == 0  # Not an implicit SETFCAP grant


@pytest.mark.parametrize("bit", [0, 1, 3, 4, 8, 12, 13, 21])
@pytest.mark.parametrize("field", [0, 1, 2])
def test_each_new_parent_capability_missing_before_first_effect(monkeypatch, bit, field):
    required = daemon.NATIVE_IMAGE_CAPS | daemon._SETPCAP
    values = [required] * 3
    values[field] &= ~(1 << bit)
    monkeypatch.setattr(daemon.os, "getuid", lambda: 0)
    monkeypatch.setattr(daemon.os, "getgid", lambda: 0)
    monkeypatch.setattr(sandbox, "capabilities", lambda: values)
    with pytest.raises(daemon.DaemonProcessError):
        daemon.validate_execution_envelope(daemon.NATIVE_IMAGES)


def test_full_native_parent_launch_projection_keeps_GPU_requirements(monkeypatch):
    from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS

    monkeypatch.setattr(daemon.os, "getuid", lambda: 0)
    monkeypatch.setattr(daemon.os, "getgid", lambda: 0)
    value = dict(daemon=dict(execution_profile=daemon.NATIVE_IMAGES), execution={})
    state = [GPU_ADMISSION_CAPS | daemon.NATIVE_IMAGE_CAPS] * 3
    monkeypatch.setattr(sandbox, "capabilities", lambda: state)
    runtime._validate_launch_envelope(value)  # TEST necessary check only
    before = copy.deepcopy(value)
    state[0] &= ~(1 << 19)
    with pytest.raises(ValueError):
        runtime._validate_launch_envelope(value)
    assert value == before


@pytest.mark.parametrize(
    "case",
    ["success", "profile-drift", "32-contenders"]
    + [
        f"missing-{bit}-{kind}"
        for bit in (0, 1, 3, 4, 8, 12, 13, 21)
        for kind in ("effective", "permitted", "bounding")
    ]
    + [
        "current-" + field
        for field in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb", "NoNewPrivs")
    ]
    + ["config-netns", "config-bins", "config-conf"],
)
def test_new_profile_real_exec_current_race_and_owned_stop(installed, case):
    prefix = Path(installed["prefix"])
    config = Path(installed["config"])
    text = "test_cni_probe = true\ntest_native_images_probe = true\n" + config.read_text()
    text += (
        '[plugins."io.containerd.cri.v1.runtime"]\nnetns_mounts_under_state_dir = true\n'
        '[plugins."io.containerd.cri.v1.runtime".cni]\n'
        f'bin_dirs = ["{prefix}/cni/bin"]\nconf_dir = "{prefix}/cni/conf"\n'
    )
    if case == "config-netns":
        text = text.replace(
            "netns_mounts_under_state_dir = true", "netns_mounts_under_state_dir = false"
        )
    if case == "config-bins":
        text = text.replace(str(prefix) + "/cni/bin", "/opt/cni/bin")
    if case == "config-conf":
        text = text.replace(str(prefix) + "/cni/conf", "/etc/cni/net.d")
    config.write_text(text)
    interpreter = prefix / "TEST-python"
    interpreter.write_bytes(Path("/proc/self/exe").read_bytes())
    interpreter.chmod(0o755)
    sites = list(
        dict.fromkeys(
            [
                str(Path(daemon.__file__).resolve().parents[1]),
                str(Path(gpu_platform_evidence.__file__).resolve().parents[1]),
                sysconfig.get_path("purelib"),
            ]
        )
    )
    child = CHILD.replace(
        "execution_profile=module.ROOTFUL_CNI", "execution_profile=module.NATIVE_IMAGES"
    )
    child = child.replace(
        "site.addsitedir(sys.argv[3])", "for p in json.loads(sys.argv[3]): site.addsitedir(p)"
    )
    before = os.stat("/proc/thread-self/ns/net")
    result = subprocess.run(
        [
            "unshare",
            "--user",
            "--map-root-user",
            str(interpreter),
            "-I",
            "-S",
            "-B",
            "-c",
            child,
            str(prefix),
            case,
            json.dumps(sites),
        ],
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
        capture_output=True,
        timeout=40,
    )
    if result.returncode and b"unshare failed: Operation not permitted" in result.stderr:
        pytest.skip("No disposable userns: NOT a positive proof")
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    proof = json.loads(result.stdout)
    after = os.stat("/proc/thread-self/ns/net")
    assert (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
    if case.startswith(("missing-", "config-")):
        assert proof == dict(rejected_before_log_and_spawn=True)
    else:
        assert proof["TEST_cni_envelope_and_exec"] and proof["not_restarted"]
