"""Pure/local TEST environment parsing, not actual host/GPU/custody evidence."""

import copy
import hashlib
import io
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_evidence.runtime_cri_policy import guaranteed_resources, user_kubelet_fields

from scripts import probe_runtime_first_environment as module


def declaration():
    boot = str(uuid4())
    manager = ShimIdentity(1, 0, 1, boot, 0, 0, "a" * 64, "/init.scope", ((4, 1),) * 3)
    kubelet = ShimIdentity(2, 1, 2, boot, 0, 0, "b" * 64, "/system.slice/kubelet", ((4, 1),) * 3)
    return dict(
        profile=module.PROFILE,
        prefix="/var/lib/gpu-platform/runtime-pilot-TEST",
        manifest_sha256="c" * 64,
        scope=dict(cluster_uid=str(uuid4()), node_uid=str(uuid4()), boot_id=boot),
        manager=asdict(manager),
        kubelet=asdict(kubelet),
        cgroup_namespace=[4, 1],
        resolver="/run/systemd/resolve/resolv.conf",
    )


def test_detached_closed_declaration_is_not_authority_or_io(monkeypatch):
    value = declaration()
    expected = copy.deepcopy(value)
    monkeypatch.setattr(module.os, "open", lambda *_a, **_k: pytest.fail("unexpected IO"))
    result = module.inputs(value)
    value["scope"]["node_uid"] = str(uuid4())
    assert result["scope"] == expected["scope"]
    assert set(result) == set(expected)


@pytest.mark.parametrize(
    "fault",
    [
        "extra",
        "scope",
        "boot",
        "manager",
        "kubelet",
        "uid",
        "namespace",
        "bool",
        "resolver",
        "prefix",
    ],
)
def test_bad_declarations_reject_before_host_read(fault, monkeypatch):
    value = declaration()
    if fault == "extra":
        value["credential"] = "TEST-private"
    elif fault == "scope":
        value["scope"]["node_uid"] = "invalid"
    elif fault == "boot":
        value["kubelet"]["boot_id"] = str(uuid4())
    elif fault == "manager":
        value["manager"]["pid"] = 3
    elif fault == "kubelet":
        value["kubelet"]["pid"] = 1
    elif fault == "uid":
        value["kubelet"]["uid"] = 1000
    elif fault == "namespace":
        value["kubelet"]["namespaces"] = [[4, 2]] * 3
    elif fault == "bool":
        value["cgroup_namespace"] = [True, 1]
    elif fault == "resolver":
        value["resolver"] = "/etc/secret"
    else:
        value["prefix"] = "/tmp/runtime-pilot-TEST"
    monkeypatch.setattr(module, "read_file", lambda *_a, **_k: pytest.fail("unexpected read"))
    with pytest.raises(ValueError):
        module.capture(value)


@pytest.mark.parametrize("raw", ["0-3,8,10-11\n", "0\n", "4095"])
def test_cpu_ranges_are_sorted_unique_bounded(raw):
    result = module.cpu_numbers(raw)
    assert result == sorted(set(result)) and all(0 <= n < 4096 for n in result)


@pytest.mark.parametrize("raw", ["", "0-4096", "2-1", "0,0", "2,1", "-1", "0,,1", "0\n\n", True])
def test_malformed_cpu_ranges_fail(raw):
    with pytest.raises(ValueError):
        module.cpu_numbers(raw)


def test_hugepages_preserve_original_readdir_order_not_numeric_or_lexical_order():
    assert module.page_names(["hugepages-2048kB", "hugepages-1048576kB", "hugepages-64kB"]) == [
        "2MB",
        "1GB",
        "64KB",
    ]
    assert module.page_names([]) == []


@pytest.mark.parametrize(
    "names", [["hugepages-63kB"], ["hugepages-96kB"], ["bad"], [1], ["hugepages-64kB"] * 2]
)
def test_invalid_hugepages_reject_without_guessing(names):
    with pytest.raises(ValueError):
        module.page_names(names)


def test_resolver_matches_pinned_kubelet_not_libc_domain_or_inline_comment_rules():
    assert module.resolver_searches("search old\ndomain new\nsearch . a. b\n") == ["a", "b"]
    assert module.resolver_searches("search old\ndomain new\n") == ["old"]
    assert module.resolver_searches("search .\n") == []
    assert module.resolver_searches("nameserver 10.43.0.10\n# comment\n") == []
    assert module.resolver_searches("search a # inline\n") == ["a", "#", "inline"]


@pytest.mark.parametrize("raw", ["nameserver", "search a\0", "x" * 65537, True])
def test_resolver_bounds_reject(raw):
    with pytest.raises(ValueError):
        module.resolver_searches(raw)


@pytest.mark.parametrize("arm", [False, True])
def test_current_shaped_kernel_facts_feed_original_policy_writers_without_authority(arm):
    pages = ["2048", "32768", "64", "1048576"] if arm else ["2048", "1048576"]
    kubelet = dict(
        version="v1.35.5+rke2r2",
        cgroup_version=2,
        cpu_manager_policy="none",
        cpu_cfs_quota=True,
        cpu_period_us=100000,
        memory_qos=False,
        single_process_oom_kill=None,
        swap_controller_available=True,
        hugepage_sizes=module.page_names(["hugepages-" + n + "kB" for n in pages]),
    )
    resources = guaranteed_resources(1000, 1024**3, kubelet)
    assert resources["sandbox"]["cpu_quota"] == 100000
    assert [r["page_size"] for r in resources["create"]["hugepage_limits"]] == kubelet[
        "hugepage_sizes"
    ]
    facts = dict(
        version=kubelet["version"],
        run_as_user=65532,
        run_as_group=65532,
        namespace="test-execution",
        thermal_throttle_cpus=[] if arm else module.cpu_numbers("0-15"),
        cluster_dns=["10.43.0.10"],
        cluster_domain="cluster.local",
        host_searches=module.resolver_searches("search .\n"),
        selinux_enabled=False,
    )
    policy = user_kubelet_fields(facts)
    assert policy["dns_config"]["searches"] == [
        "test-execution.svc.cluster.local",
        "svc.cluster.local",
        "cluster.local",
    ]
    assert all(not k.endswith("authority") for k in policy)
    facts["host_searches"] = module.resolver_searches("search a # invalid-inline-comment\n")
    with pytest.raises(ValueError):
        user_kubelet_fields(facts)


def root_stat(monkeypatch):
    """TEST root-owned FD projection only; production policy has no owner override."""
    original = module.os.fstat

    def inspect(fd):
        info = original(fd)
        return SimpleNamespace(
            **{name: getattr(info, name) for name in dir(info) if name.startswith("st_")}
            | {"st_uid": 0, "st_gid": 0}
        )

    monkeypatch.setattr(module.os, "fstat", inspect)


def test_bounded_original_file_repeat_and_parallel(tmp_path, monkeypatch):
    root_stat(monkeypatch)
    path = tmp_path / "public-runtime.toml"
    path.write_bytes(b"TEST public configuration")
    path.chmod(0o644)
    expected = module.read_file(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: module.read_file(path), range(12))) == [expected] * 12
    assert module.read_file(path) == expected
    assert expected[1]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "fault", ["empty", "large", "writable", "setuid", "symlink", "hardlink", "directory"]
)
def test_untrusted_or_unbounded_original_file_rejected(tmp_path, monkeypatch, fault):
    root_stat(monkeypatch)
    path = tmp_path / "file"
    path.write_bytes(b"TEST")
    path.chmod(0o644)
    if fault == "empty":
        path.write_bytes(b"")
    elif fault == "large":
        path.write_bytes(b"TEST exceeds limit")
    elif fault == "writable":
        path.chmod(0o666)
    elif fault == "setuid":
        path.chmod(0o4644)
    elif fault == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(path)
        path = alias
    elif fault == "hardlink":
        (tmp_path / "alias").hardlink_to(path)
    else:
        path = tmp_path
    with pytest.raises((ValueError, OSError)):
        module.read_file(path, 4)


@pytest.mark.parametrize("kind", ["content", "path", "mode"])
def test_original_fd_or_named_path_race_never_returns_stale_pin(tmp_path, monkeypatch, kind):
    root_stat(monkeypatch)
    path = tmp_path / "file"
    path.write_bytes(b"TEST")
    path.chmod(0o644)
    original = module.os.read
    changed = False

    def read(fd, size):
        nonlocal changed
        raw = original(fd, size)
        if not changed:
            changed = True
            if kind == "content":
                path.write_bytes(b"RACE")
            elif kind == "path":
                other = tmp_path / "replacement"
                other.write_bytes(b"TEST")
                other.replace(path)
            else:
                path.chmod(0o600)
        return raw

    monkeypatch.setattr(module.os, "read", read)
    with pytest.raises(ValueError):
        module.read_file(path)


def test_kernel_projection_is_bounded_and_invalid_utf8_rejected(tmp_path):
    path = tmp_path / "kernel-text"
    path.write_bytes(b"abc")
    assert module.kernel_text(path, 3) == "abc"
    with pytest.raises(ValueError):
        module.kernel_text(path, 2)
    path.write_bytes(b"\xff")
    with pytest.raises(UnicodeError):
        module.kernel_text(path)


@pytest.mark.parametrize("wire", [b'{"credential":"TEST-private"}', b"{", b"x" * 32769])
def test_main_returns_only_sanitized_error_and_failure_status(monkeypatch, capsys, wire):
    monkeypatch.setattr(module.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(wire)))
    assert module.main() == 1
    output = capsys.readouterr()
    assert json.loads(output.out) == {"error": "FirstIndependentEnvironmentRejected"}
    assert not output.err and "TEST-private" not in output.out


def test_fresh_process_restarts_do_not_adopt_authority_or_print_private_input():
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "scripts.probe_runtime_first_environment"],
            input=b'{"credential":"TEST-private"}',
            capture_output=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 1 and not result.stderr
        assert json.loads(result.stdout) == {"error": "FirstIndependentEnvironmentRejected"}
