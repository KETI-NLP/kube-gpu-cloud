"""Independent synthetic facts only; never current host, S1 or GPU proof."""

import base64
import copy
import json
from uuid import uuid4

import pytest
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_evidence import canonical
from test_prepare_original_native_inputs import now
from test_prepare_original_native_inputs import preparation as preparation
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_kubelet_inputs import facts
from test_runtime_member_program_fields import case
from test_runtime_member_resources import node as resource_facts
from test_runtime_native_mount_inputs import policy
from test_runtime_operating_member_path import planned as planned
from test_runtime_operator_native_pair_owner import rows as rows

from scripts import author_original_native_template as module
from scripts import prepare_original_native_inputs as preparation_module


def root_pins(value):
    """Construct TEST remote metadata independently of the operator UID."""
    if isinstance(value, dict):
        if value.keys() == {"device", "inode", "owner", "mode"}:
            value["owner"] = 0
        for item in value.values():
            root_pins(item)
    elif isinstance(value, list):
        for item in value:
            root_pins(item)


@pytest.mark.parametrize("fault", [None, "source", "release", "native", "pods", "gpu-layout"])
def test_remote_root_preparation_preserves_owner_and_rejects_mixed_pins(authoring, fault):
    import os

    from gpu_platform_agent.runtime_member_compile import prepare_template

    root_pins(authoring)
    value = list(authoring["nodes"].values())[1]
    facts = value["template_inputs"]
    if fault == "source":
        facts["source_inputs"]["allocation"]["source"]["directory_pin"]["owner"] = 1000
    elif fault == "release":
        facts["source_inputs"]["operational_release"]["source"]["directory_pin"]["owner"] = 1000
    elif fault == "native":
        value["first"]["native_root"]["pin"]["owner"] = 1000
    elif fault == "pods":
        value["authoring"]["pods_directory_pin"]["owner"] = 1000
    elif fault == "gpu-layout":
        prefix = value["first"]["prefix"]
        facts["existing_runtime_layout"][prefix + "/state/gpu/ports"]["owner"] = 1000
    before = canonical(authoring)
    if fault:
        with pytest.raises(ValueError):
            module.author_pair(authoring, observed_at=now(authoring), remote_root=True)
    else:
        result = module.author_pair(authoring, observed_at=now(authoring), remote_root=True)
        template = list(result["nodes"].values())[1]["template"]
        assert template["execution"]["native"]["root_pin"]["owner"] == 0
        if os.getuid() != 0:
            with pytest.raises(ValueError):
                prepare_template(template)
    assert canonical(authoring) == before


@pytest.fixture
def authoring(preparation):
    result = copy.deepcopy(preparation)
    result["profile"] = module.PROFILE
    for value in result["nodes"].values():
        original = value.pop("template")["execution"]
        first, inputs, runtime = (
            value["first"],
            value["template_inputs"],
            value["placement"]["runtime"],
        )
        prefix = first["prefix"]
        first["native_root"]["path"] = original["native"]["root"]
        first["native_root"]["pin"] = copy.deepcopy(original["native"]["root_pin"])
        first["files"]["anchor"] = dict(sha256=original["native"]["anchor_sha256"])
        first["caller"] = {k: v for k, v in original["caller"].items() if k != "shim_namespaces"}
        first["original_manager"]["namespaces"] = original["caller"]["shim_namespaces"]
        pin = original["native"]["root_pin"]
        paths = [prefix + "/state", prefix + "/state/netns"]
        paths += [
            prefix + "/state/" + kind + "/" + leaf
            for kind in ("sandbox", "gpu")
            for leaf in ("ports", "sources", "launches", "bundles")
        ]
        inputs["existing_runtime_layout"] = {p: copy.deepcopy(pin) for p in paths}
        inputs["resources"] = dict(independent_facts=resource_facts())
        inputs["kubelet_facts"] = {
            k: v
            for k, v in facts().items()
            if k not in ("run_as_user", "run_as_group", "namespace")
        }
        supplied = copy.deepcopy(original["operating_release"])
        supplied.pop("profile")
        inputs["source_inputs"] = dict(
            allocation=dict(source=original["source"]), operational_release=supplied
        )
        inputs["pause"].update(
            run_as_user=runtime["run_as_user"],
            run_as_group=runtime["run_as_group"],
            supplemental_groups=[runtime["run_as_group"]],
        )
        draft = case()["draft"]
        draft["spec"]["project_id"] = value["placement"]["project_id"]
        draft["spec"]["resources"]["pool_id"] = value["placement"]["pool_id"]
        inputs["application_image"]["reference"] = "registry.test/test/image@sha256:" + "b" * 64
        draft["spec"]["images"] = [
            dict(architecture="amd64", reference=inputs["application_image"]["reference"])
        ]
        runtime["revision_sha256"] = plan_workload(draft["spec"])["revision_sha256"]
        value["authoring"] = dict(
            draft=draft,
            allocation_id=original["allocation_plan"]["allocation_id"],
            compute_policy=policy(dict(value=original)),
            plugin_flags=dict(gdrcopy_enabled=False, gds_enabled=False, mofed_enabled=False),
            infrastructure=original["infrastructure"],
            native_binary=dict(
                path=original["native"]["binary"], sha256=original["native"]["binary_sha256"]
            ),
            pods_directory="/var/lib/kubelet/pods",
            pods_directory_pin=pin,
            sandbox_limits={k: original["sandbox"][k] for k in ("cpu_milli", "memory_bytes")},
        )
    # Both nodes use the same independently pinned program and placement.
    values = list(result["nodes"].values())
    values[1]["authoring"]["draft"] = copy.deepcopy(values[0]["authoring"]["draft"])
    values[1]["placement"] = copy.deepcopy(values[0]["placement"])
    return result


def test_independent_author_to_existing_pair_without_template_or_future_identity(authoring):
    before = canonical(authoring)
    prepared = module.author_pair(authoring, observed_at=now(authoring))
    bound = preparation_module.assemble_pair(prepared, observed_at=now(authoring))
    assert canonical(authoring) == before
    assert len(bound["inputs"]) == 2
    for value in prepared["nodes"].values():
        doc = value["template"]
        execution = doc["execution"]
        assert "member_selector" not in execution and "pod_name" not in execution["rpc"]
        assert execution["sandbox_member_fields"]["controller_metadata"] == (
            "gpu-platform-lws-volcano-sandbox-metadata/v1"
        )
        assert execution["gpu"]["runtime_environment"] == {}
        assert len(execution["gpu"]["mounts"]) == 28
        assert (
            execution["operating_release"]["session_id"]
            == value["template_inputs"]["source_inputs"]["operational_release"]["session_id"]
        )
        assert doc["sandbox_config"]["linux"]["resources"]["cpu_quota"] == 100000
        assert doc["sandbox_config"]["dns_config"]["searches"][0].startswith(
            value["placement"]["runtime"]["namespace"]["name"] + ".svc."
        )
        assert execution["native"]["cri"]["shim_root"] != execution["native"]["root"]
        assert "authoring" not in value


@pytest.mark.parametrize(
    "fault",
    [
        "template",
        "private",
        "extra",
        "allocation",
        "project",
        "pool",
        "program",
        "image",
        "architecture",
        "pause-user",
        "stage",
        "layout",
        "flags",
        "scope",
        "infrastructure",
        "resource",
        "kubelet",
        "kubelet-identity",
        "config",
        "native",
        "shm",
        "expired",
    ],
)
def test_bad_second_author_input_has_no_publication(authoring, tmp_path, fault):
    value = list(authoring["nodes"].values())[1]
    a, inputs = value["authoring"], value["template_inputs"]
    if fault == "template":
        value["template"] = {}
    elif fault == "private":
        a["draft"]["native_token"] = "TEST-secret"
    elif fault == "extra":
        a["approval"] = True
    elif fault == "allocation":
        a["allocation_id"] = "future-member"
    elif fault == "project":
        a["draft"]["spec"]["project_id"] = str(uuid4())
    elif fault == "pool":
        a["draft"]["spec"]["resources"]["pool_id"] = str(uuid4())
    elif fault == "program":
        a["draft"]["spec"]["argv"].append("other")
    elif fault == "image":
        inputs["application_image"]["reference"] += "0"
    elif fault == "architecture":
        a["compute_policy"]["architecture"] = "arm64"
    elif fault == "pause-user":
        inputs["pause"]["run_as_user"] = 0
    elif fault == "stage":
        inputs["template_stage"] += "-retargeted"
    elif fault == "layout":
        inputs["existing_runtime_layout"].clear()
    elif fault == "flags":
        a["plugin_flags"]["gds_enabled"] = "false"
    elif fault == "scope":
        a["compute_policy"]["mapping"]["scope"]["boot_id"] = str(uuid4())
    elif fault == "infrastructure":
        a["infrastructure"]["scope"]["boot_id"] = str(uuid4())
    elif fault == "resource":
        inputs["resources"]["independent_facts"]["memory_qos"] = True
    elif fault == "kubelet":
        inputs["kubelet_facts"]["version"] = "v1.99.0"
    elif fault == "kubelet-identity":
        inputs["kubelet_facts"]["run_as_user"] = 0
    elif fault == "config":
        inputs["static_runtime_config_base64"] = "%%%"
    elif fault == "native":
        a["native_binary"]["sha256"] = "bad"
    elif fault == "shm":
        a["compute_policy"]["shm_size_bytes"] = 1024**3
    else:
        value["placement"]["runtime"]["expires_at"] = "2000-01-01T00:00:00Z"
    with pytest.raises((ValueError, KeyError, TypeError)):
        result = module.author_pair(authoring, observed_at=now(authoring))
        preparation_module.publish(result, tmp_path / "rejected", observed_at=now(authoring))
    assert not (tmp_path / "rejected").exists()


def test_preparation_CLI_author_and_replay_preserve_original_output(authoring, tmp_path, capsys):
    import hashlib
    from datetime import UTC, datetime, timedelta

    current = datetime.now(UTC)
    for value in authoring["nodes"].values():
        value["placement"]["runtime"].update(
            issued_at=(current - timedelta(minutes=1)).isoformat(),
            expires_at=(current + timedelta(hours=1)).isoformat(),
        )
    raw = canonical(authoring)
    source = tmp_path / "facts.json"
    source.write_bytes(raw)
    source.chmod(0o600)
    output = tmp_path / "prepared"
    args = [
        "--author",
        "--input",
        str(source),
        "--input-sha256",
        hashlib.sha256(raw).hexdigest(),
        "--directory",
        str(output),
    ]
    assert preparation_module.main(args) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert not receipt["S1_or_GPU_or_accounting_authority"]
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    assert preparation_module.main(args) == 2
    assert {p.name: p.read_bytes() for p in output.iterdir()} == before


def test_explicit_independent_author_does_not_read_host_or_register_source(authoring, monkeypatch):
    import os
    import subprocess

    # Node authoring is pure; pair later legitimately reads local SSH/key pins.
    value = next(iter(authoring["nodes"].values()))
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("cluster/native IO"))
    first = module.author_node(value, observed_at=now(authoring))
    second = module.author_node(value, observed_at=now(authoring))
    assert first == second and "authoring" in value
    assert base64.b64decode(first["template"]["runtime_config_base64"])


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("rank", [0, 1])
def test_explicit_architecture_CDI_and_only_leader_TLS_slot(authoring, architecture, rank):
    from gpu_platform_contracts.serving_gateway import TLS_ROOT

    value = list(authoring["nodes"].values())[rank]
    runtime = value["placement"]["runtime"]
    runtime["nodes"][rank]["architecture"] = architecture
    value["target"]["architecture"] = architecture
    inputs = value["template_inputs"]
    inputs["application_image"]["architecture"] = architecture
    inputs["pause"]["architecture"] = architecture
    authored = value["authoring"]
    policy_value = authored["compute_policy"]
    policy_value["architecture"] = architecture
    parent = module.compute.directory(architecture, policy_value["driver_version"])
    for row in policy_value["libraries"]:
        row["source"] = parent + "/" + row["name"] + ".so." + policy_value["driver_version"]
    authored["draft"]["spec"]["images"][0]["architecture"] = architecture
    runtime["revision_sha256"] = plan_workload(authored["draft"]["spec"])["revision_sha256"]
    value["placement"]["gateway"] = dict(
        contract="user-serving-gateway-binding-v1",
        gateway_id=str(uuid4()),
        namespace=dict(name="test-gateway", uid=str(uuid4())),
        service_account=dict(name="caller", uid=str(uuid4())),
        pod=dict(name="gateway", uid=str(uuid4())),
        pod_spec_sha256="a" * 64,
        tls_secret=dict(name="tls", uid=str(uuid4())),
        tls_resource_version="1",
        tls_server_name="engine.test.internal",
        ca_sha256="b" * 64,
        port=8080,
    )
    result = module.author_node(value, observed_at=now(authoring))["template"]
    slots = [m for m in result["create_config"]["mounts"] if m["container_path"] == TLS_ROOT]
    assert slots == ([dict(container_path=TLS_ROOT, readonly=True)] if rank == 0 else [])
    assert result["execution"]["create_member_fields"]["program_fields"]["tls_server_name"] == (
        "engine.test.internal" if rank == 0 else None
    )
    names = [d["name"] for d in result["create_config"]["CDI_devices"]]
    assert len(names) == (2 if architecture == "arm64" else 1)
    assert ("k8s.device-plugin.nvidia.com/mofed=all" in names) == (architecture == "arm64")
    assert all("/infiniband" not in m["destination"] for m in result["execution"]["gpu"]["mounts"])


@pytest.mark.parametrize(
    "fault", [None, "scope", "boot", "attempt", "retained", "socket-attempt", "socket-mode"]
)
def test_scope_input_binds_only_new_attempts(authoring, fault):
    source = copy.deepcopy(authoring)
    source["profile"] = module.SCOPED_INPUT
    first = next(iter(source["nodes"].values()))
    runtime = first["placement"]["runtime"]
    request = dict(
        deployment_id=first["placement"]["deployment_id"],
        scope_id=runtime["scope_id"],
        cluster_uid=runtime["cluster_uid"],
        namespace_uid=runtime["namespace"]["uid"],
        nodes={},
        attempts={},
    )
    allocations = {}
    source["cri_socket_observations"] = {}
    for row in source["rows"]:
        node = source["nodes"][row["name"]]
        target = node["target"]
        uid = target["node_uid"]
        request["nodes"][uid] = target["boot_id"]
        target.update(server=node["native"]["server"], ca_sha256=node["native"]["ca_sha256"])
        request["attempts"][uid] = node.pop("attempt_id")
        node["first"]["primary_endpoint"] = "/run/k3s/containerd/containerd.sock"
        source["cri_socket_observations"][row["name"]] = dict(
            node_uid=uid,
            boot_id=target["boot_id"],
            attempt_id=request["attempts"][uid],
            job_uid=str(uuid4()),
            pod_uid=str(uuid4()),
            pin=dict(device=1, inode=42, owner=0, group=0, mode=0o140660),
        )
        allocations[uid] = node["authoring"].pop("allocation_id")
        row["expected"].pop("attempt_id")
        row["plan"].pop("attempt_id")
    if fault == "scope":
        request["scope_id"] = str(uuid4())
    elif fault == "boot":
        request["nodes"][uid] = str(uuid4())
    elif fault == "attempt":
        request["attempts"][uid] = next(v for k, v in request["attempts"].items() if k != uid)
    elif fault == "retained":
        node["attempt_id"] = request["attempts"][uid]
    elif fault == "socket-attempt":
        source["cri_socket_observations"][row["name"]]["attempt_id"] = str(uuid4())
    elif fault == "socket-mode":
        source["cri_socket_observations"][row["name"]]["pin"]["mode"] = 0o100660
    before = canonical(source)
    if fault:
        with pytest.raises(ValueError):
            module.bind_reviewed_attempts(source, request, allocations)
    else:
        first = module.bind_reviewed_attempts(source, request, allocations)
        assert first == module.bind_reviewed_attempts(source, request, allocations)
        for row in first["rows"]:
            uid = row["expected"]["node_uid"]
            assert first["nodes"][row["name"]]["first"]["primary_path_pin"]["inode"] == 42
            assert (
                row["plan"]["attempt_id"]
                == first["nodes"][row["name"]]["attempt_id"]
                == request["attempts"][uid]
            )
    assert canonical(source) == before
