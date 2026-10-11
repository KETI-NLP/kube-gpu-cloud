"""Independent TEST resources only; no allocation/fence/native/GPU grant."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import (
    create_policy,
    guaranteed_resources,
    sandbox_policy,
)
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_prepare import pending, private


def node():
    return dict(
        version="v1.35.5+rke2r2",
        cgroup_version=2,
        cpu_manager_policy="none",
        cpu_cfs_quota=True,
        cpu_period_us=100000,
        memory_qos=False,
        single_process_oom_kill=None,
        swap_controller_available=True,
        hugepage_sizes=["1GB", "2MB"],
    )


@pytest.mark.parametrize("single", [None, True, False])
@pytest.mark.parametrize("swap", [False, True])
def test_exact_upstream_guaranteed_resources_and_residue(single, swap, monkeypatch):
    facts = node() | dict(single_process_oom_kill=single, swap_controller_available=swap)
    before = canonical(facts)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    result = guaranteed_resources(1000, 1024**3, facts)
    assert canonical(facts) == before
    expected = {"memory.oom.group": "1"} if single is False else {}
    assert result["sandbox"] == dict(
        cpu_period=100000,
        cpu_quota=100000,
        cpu_shares=1024,
        memory_limit_in_bytes=1024**3,
        **({"unified": expected} if expected else {}),
    )
    create_unified = expected | ({"memory.swap.max": "0"} if swap else {})
    assert result["create"] == dict(
        cpu_shares=1024,
        oom_score_adj=-997,
        hugepage_limits=[dict(page_size="1GB", limit=0), dict(page_size="2MB", limit=0)],
        **({"unified": create_unified} if create_unified else {}),
    )
    for key, kind, encode in [
        ("sandbox", "RunPodSandboxRequest", sandbox_policy),
        ("create", "CreateContainerRequest", create_policy),
    ]:
        raw = encode({"linux": {"resources": result[key]}})
        resources = message(kind).FromString(raw).config.linux.resources
        assert resources.cpu_shares == 1024
        if key == "create":
            assert resources.oom_score_adj == -997
            assert (
                resources.cpu_period == resources.cpu_quota == resources.memory_limit_in_bytes == 0
            )
            assert [(v.page_size, v.limit) for v in resources.hugepage_limits] == [
                ("1GB", 0),
                ("2MB", 0),
            ]


@pytest.mark.parametrize(
    "cpu,shares", [(10, 10), (999, 1022), (1000, 1024), (2500, 2560), (999999, 262144)]
)
def test_integral_quota_and_share_clamp(cpu, shares):
    result = guaranteed_resources(cpu, 1, node())
    assert result["sandbox"]["cpu_quota"] == cpu * 100
    assert result["create"]["cpu_shares"] == shares


@pytest.mark.parametrize(
    "field,bad",
    [
        ("version", "v1.35.0"),
        ("version", "v1.35.6+rke2r2"),
        ("cgroup_version", True),
        ("cgroup_version", 1),
        ("cpu_manager_policy", "static"),
        ("cpu_cfs_quota", 1),
        ("cpu_cfs_quota", False),
        ("cpu_period_us", 100000.0),
        ("cpu_period_us", 100001),
        ("memory_qos", 0),
        ("memory_qos", True),
        ("single_process_oom_kill", 0),
        ("single_process_oom_kill", "false"),
        ("swap_controller_available", None),
        ("swap_controller_available", 1),
        ("hugepage_sizes", None),
        ("hugepage_sizes", ("2MB",)),
        ("hugepage_sizes", ["2MB"] * 33),
        ("hugepage_sizes", ["2MB", "2048KB"]),
        ("hugepage_sizes", ["3MB"]),
        ("hugepage_sizes", ["2MiB"]),
        ("hugepage_sizes", ["0KB"]),
        ("hugepage_sizes", ["1KB"]),
        ("hugepage_sizes", ["2TB"]),
        ("hugepage_sizes", ["1TB"]),
        ("hugepage_sizes", ["1024KB"]),
        ("hugepage_sizes", ["1024MB"]),
        ("hugepage_sizes", [False]),
        ("hugepage_sizes", ["2MB\n"]),
        ("hugepage_sizes", ["02MB"]),
    ],
)
def test_unsupported_ambiguous_or_coercible_inputs_fail_closed(field, bad):
    facts = node() | {field: bad}
    with pytest.raises(ValueError, match="RuntimeIndependentGuaranteedResourcesRejected"):
        guaranteed_resources(1000, 1024**3, facts)


@pytest.mark.parametrize("field", list(node()))
def test_every_effective_fact_required(field):
    facts = node()
    del facts[field]
    with pytest.raises(ValueError):
        guaranteed_resources(1000, 1024**3, facts)


@pytest.mark.parametrize(
    "cpu,memory",
    [
        (True, 1),
        (0, 1),
        (9, 1),
        (1000.0, 1),
        ("1000", 1),
        (2**63, 1),
        ((2**63 - 1) // 1024 + 1, 1),
        (1000, False),
        (1000, 0),
        (1000, 1.0),
        (1000, 2**63),
    ],
)
def test_resource_type_range_and_existing_quota_contract(cpu, memory):
    with pytest.raises(ValueError):
        guaranteed_resources(cpu, memory, node())


def test_order_detachment_empty_pages_and_no_incoming_policy():
    facts = node()
    first = guaranteed_resources(1000, 1, facts)
    first["create"]["hugepage_limits"][0]["page_size"] = "foreign"
    assert (
        guaranteed_resources(1000, 1, facts)["create"]["hugepage_limits"][0]["page_size"] == "1GB"
    )
    assert (
        guaranteed_resources(1000, 1, facts | {"hugepage_sizes": []})["create"]["hugepage_limits"]
        == []
    )
    for key in ["metadata", "resources", "pod_uid", "binding", "source", "received"]:
        with pytest.raises(ValueError):
            guaranteed_resources(1000, 1, facts | {key: {}})


def test_compiler_uses_original_six_key_pending_template_and_rechecks(declaration):
    document, member, _ = pending(declaration)
    for name in ("sandbox_config", "create_config"):
        document[name]["linux"]["resources"] = {}
    original = canonical(document)
    result = compiler.prepare_resource_template(document, node())
    assert set(result) == set(document) and canonical(document) == original
    assert "member_selector" not in result["execution"]
    assert "pod_name" not in result["execution"]["rpc"]
    assert compiler.prepare_template(result) == result
    assert (
        compiler.complete_template(result, member)["member_selector"] == member["member_selector"]
    )
    result["execution"]["caller"]["argv_prefix"] = ["relative"]
    with pytest.raises(ValueError):
        compiler.complete_template(result, member)


@pytest.mark.parametrize("name", ["sandbox_config", "create_config"])
@pytest.mark.parametrize("existing", [None, [], {"cpu_shares": 1024}])
def test_never_overwrite_independent_resource_policy(declaration, name, existing):
    document, _, _ = pending(declaration)
    for config in ("sandbox_config", "create_config"):
        document[config]["linux"]["resources"] = {}
    document[name]["linux"]["resources"] = existing
    before = canonical(document)
    with pytest.raises(ValueError):
        compiler.prepare_resource_template(document, node())
    assert canonical(document) == before


def test_exact_replay_concurrent_and_fresh_process_not_lifetime():
    facts = node()
    expected = canonical(guaranteed_resources(1000, 1024**3, facts))
    with ThreadPoolExecutor(max_workers=4) as executor:
        assert all(
            v == expected
            for v in executor.map(
                lambda _: canonical(guaranteed_resources(1000, 1024**3, facts)), range(16)
            )
        )
    code = """import json,sys
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import guaranteed_resources
sys.stdout.buffer.write(canonical(guaranteed_resources(1000,1024**3,json.load(sys.stdin))))
"""
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-B", "-c", code], input=canonical(facts), capture_output=True
        )
        assert result.returncode == 0 and result.stdout == expected


def private_resources(declaration, tmp_path):
    document, member, _ = pending(declaration)
    for config in ("sandbox_config", "create_config"):
        document[config]["linux"]["resources"] = {}
    template, _ = private(tmp_path, document, member)
    facts = tmp_path / "kubelet.json"
    facts.write_bytes(canonical(node()))
    facts.chmod(0o600)
    return document, template, facts, tmp_path / "resource-prepared.json"


def test_official_resource_CLI_and_restart_no_overwrite(declaration, tmp_path):
    document, template, facts, output = private_resources(declaration, tmp_path)
    expected = canonical(compiler.prepare_resource_template(document, node()))
    command = [
        sys.executable,
        "-I",
        "-B",
        "-m",
        "gpu_platform_agent.runtime_member_compile",
        "--prepare",
        "--kubelet-resources",
        str(facts),
        "--template",
        str(template),
        "--output",
        str(output),
    ]
    result = subprocess.run(command, capture_output=True)
    assert result.returncode == 0 and not result.stderr and json.loads(result.stdout)["published"]
    assert output.read_bytes() == expected and output.stat().st_mode & 0o777 == 0o600
    pin = output.stat().st_ino
    retry = subprocess.run(command, capture_output=True)
    assert retry.returncode == 2 and not retry.stderr
    assert json.loads(retry.stdout) == {"error": "RuntimeIndependentMemberCompilationFailed"}
    assert output.stat().st_ino == pin and output.read_bytes() == expected


@pytest.mark.parametrize("bad", ["mode", "hardlink", "symlink", "duplicate-key", "current"])
def test_resource_original_FD_custody_fails_before_publication(
    declaration, tmp_path, monkeypatch, bad
):
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    _, template, facts, output = private_resources(declaration, tmp_path)
    if bad == "mode":
        facts.chmod(0o644)
    elif bad == "hardlink":
        os.link(facts, tmp_path / "alias.json")
    elif bad == "symlink":
        alias = tmp_path / "alias.json"
        alias.symlink_to(facts)
        facts = alias
    elif bad == "duplicate-key":
        facts.write_bytes(b'{"version":"v1.35.5+rke2r2","version":"v1.35.5+rke2r2"}')
    else:
        original = _Custody.current

        def changed(self):
            facts.chmod(0o644)
            return original(self)

        monkeypatch.setattr(_Custody, "current", changed)
    expected_error = {"symlink": OSError, "duplicate-key": ProtocolError}.get(bad, ValueError)
    with pytest.raises(expected_error):
        compiler.publish(str(template), str(output), prepare=True, kubelet_resources=str(facts))
    assert not output.exists()


@pytest.mark.parametrize("prepare,member", [(False, None), (False, "unused"), (True, "unused")])
def test_resource_option_never_accepted_by_complete_or_legacy(prepare, member, tmp_path):
    output = tmp_path / "never.json"
    with pytest.raises(ValueError):
        compiler.publish(
            "unused", str(output), prepare=prepare, member=member, kubelet_resources="unused"
        )
    assert not output.exists()


@pytest.mark.parametrize("boundary", ["file", "parent"])
def test_resource_export_durability_original_retained(declaration, tmp_path, monkeypatch, boundary):
    document, template, facts, output = private_resources(declaration, tmp_path)
    expected = canonical(compiler.prepare_resource_template(document, node()))
    original = os.fsync
    count = 0

    def fail(fd):
        nonlocal count
        count += 1
        if count == (1 if boundary == "file" else 2):
            raise OSError("TEST disk failure")
        return original(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail)
        with pytest.raises(OSError):
            compiler.publish(str(template), str(output), prepare=True, kubelet_resources=str(facts))
    if boundary == "file":
        assert not output.exists()
    else:
        assert output.read_bytes() == expected
        with pytest.raises(FileExistsError):
            compiler.publish(str(template), str(output), prepare=True, kubelet_resources=str(facts))
    assert template.read_bytes() == canonical(document) and facts.read_bytes() == canonical(node())
    assert not list(tmp_path.glob(".node-export-*"))


def test_competing_resource_CLI_exports_one_original(declaration, tmp_path):
    document, template, facts, output = private_resources(declaration, tmp_path)
    expected = canonical(compiler.prepare_resource_template(document, node()))

    def publish(_):
        try:
            return compiler.publish(
                str(template), str(output), prepare=True, kubelet_resources=str(facts)
            )
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(publish, range(16)))
    assert sum(r is not None for r in results) == 1 and output.read_bytes() == expected
    assert not list(tmp_path.glob(".node-export-*"))
