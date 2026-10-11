"""Independent TEST policy literals; no future RPC transmission or authority."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import create_policy, sandbox_policy
from gpu_platform_evidence.runtime_cri_wire import (
    create_opaque_policy,
    create_template,
    message,
    sandbox_opaque_policy,
    sandbox_request,
)

SANDBOX = {
    "hostname": "TEST-operator-hostname",
    "dns_config": {"servers": ["10.43.0.10"], "options": ["ndots:5"]},
    "linux": {"security_context": {"namespace_options": {"pid": "CONTAINER"}}},
    "annotations": {"TEST-independent": "literal"},
}
CREATE = {
    "linux": {
        "security_context": {
            "readonly_rootfs": True,
            "no_new_privs": True,
            "run_as_user": {"value": 65532},
            "run_as_group": {"value": 65532},
            "capabilities": {"drop_capabilities": ["ALL"]},
        },
        "resources": {"cpu_shares": 1024},
    },
    "mounts": [{"container_path": "/dev/termination-log", "host_path": "", "readonly": False}],
    "annotations": {"TEST-independent": "literal"},
}


@pytest.mark.parametrize("create", [False, True])
def test_author_only_residue_and_preserve_literals_presence_and_original(create):
    config = deepcopy(CREATE if create else SANDBOX)
    before = canonical(config)
    raw = (create_policy if create else sandbox_policy)(config)
    assert (create_opaque_policy if create else sandbox_opaque_policy)(raw) == raw
    request = message("CreateContainerRequest" if create else "RunPodSandboxRequest").FromString(
        raw
    )
    assert not request.config.HasField("metadata")
    assert dict(request.config.annotations) == config["annotations"]
    if create:
        assert not request.pod_sandbox_id and not request.HasField("sandbox_config")
        assert request.config.linux.security_context.run_as_user.value == 65532
        assert request.config.mounts[0].host_path == ""
    else:
        assert not request.runtime_handler and request.config.hostname == config["hostname"]
        assert request.config.linux.security_context.HasField("namespace_options")
    assert canonical(config) == before


@pytest.mark.parametrize("field", ["metadata", "command", "args", "working_dir", "envs", "labels"])
@pytest.mark.parametrize("value", [{}, [], "", None])
def test_create_forbidden_program_or_member_keys_even_when_default(field, value):
    with pytest.raises(ValueError, match="RuntimeIndependentCRIPolicyRejected"):
        create_policy({field: value})


@pytest.mark.parametrize("field", ["cpu_period", "cpu_quota", "memory_limit_in_bytes"])
def test_create_central_resources_not_policy_fields(field):
    with pytest.raises(ValueError):
        create_policy({"linux": {"resources": {field: 0}}})


@pytest.mark.parametrize("field", ["image", "user_specified_image"])
def test_create_member_image_reference_not_policy(field):
    with pytest.raises(ValueError):
        create_policy({"image": {field: ""}})


@pytest.mark.parametrize(
    "config",
    [
        {"metadata": {}},
        {"runtime_handler": ""},
        {"config": {}},
        {"unknown": "field"},
        {"dnsConfig": {}},
        {"hostname": None},
        {"hostname": 1},
        {"labels": {"key": 1}},
        {"linux": {"security_context": {"privileged": "false"}}},
        {"linux": {"security_context": {"run_as_user": {"value": True}}}},
        {"linux": {"security_context": {"run_as_user": {"value": "65532"}}}},
        {"linux": {"security_context": {"run_as_user": {"value": 2**63}}}},
        {"linux": {"security_context": {"namespace_options": {"pid": True}}}},
        {"linux": {"security_context": {"namespace_options": {"pid": "foreign"}}}},
        {"hostname": "x" * 131073},
        {"hostname": "x" * 32769},
        [],
    ],
)
def test_closed_field_types_size_and_aliases_before_protobuf_coercion(config):
    with pytest.raises(ValueError, match="RuntimeIndependentCRIPolicyRejected"):
        sandbox_policy(config)


def test_repeated_order_and_message_presence_remain_independent_policy():
    first = deepcopy(CREATE)
    first["mounts"].append(
        {"host_path": "/TEST/operator", "container_path": "/tmp", "readonly": True}
    )
    other = deepcopy(first)
    other["mounts"].reverse()
    assert create_policy(first) != create_policy(other)
    assert sandbox_policy({"linux": {}}) != sandbox_policy({})


@pytest.mark.parametrize("create", [False, True])
def test_residue_cannot_pass_existing_full_original_request_validation(create):
    policy = dict(
        pod_uid="3f5d7e43-567f-4012-9dcd-d2ed65a3dab3",
        namespace="TEST",
        runtime_handler="TEST",
    )
    with pytest.raises(ValueError):
        if create:
            create_template(create_policy(CREATE), sandbox_raw=b"", uid=65532, gid=65532, **policy)
        else:
            sandbox_request(sandbox_policy(SANDBOX), pod_name="TEST", **policy)


def test_race_and_new_process_use_no_shared_policy_cache_or_member_identity():
    before = canonical(CREATE)
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: create_policy(CREATE), range(32)))
    assert len(set(replies)) == 1 and canonical(CREATE) == before
    code = (
        "import json,sys;from gpu_platform_evidence.runtime_cri_policy import create_policy;"
        "sys.stdout.write(create_policy(json.load(sys.stdin)).hex())"
    )
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", code],
            input=json.dumps(CREATE).encode(),
            capture_output=True,
            timeout=10,
        )
        assert result.returncode == 0 and bytes.fromhex(result.stdout.decode()) == replies[0]
