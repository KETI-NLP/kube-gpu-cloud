"""Real central/compiler/CRI/OCI checks; TEST graph is not native authority."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import product

import pytest
import test_runtime_member_requests as member
import test_runtime_program as program_fixture
from gpu_platform_agent.runtime_device_plugin_environment import (
    CONTROLS,
    FLAGS,
    controls,
    independent_environment,
)
from gpu_platform_agent.runtime_member_requests import RuntimeMemberRequestError
from gpu_platform_agent.runtime_program import RuntimeProgramError, ServingProgram
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import message

target = program_fixture.target


def flags(values=(True, True, True)):
    return dict(zip(FLAGS, values, strict=True))


@pytest.mark.parametrize("values", list(product((False, True), repeat=3)))
def test_all_explicit_boolean_flag_combinations_are_pure_and_closed(values):
    source = flags(values)
    before = canonical(source)
    env = independent_environment(source)
    assert canonical(source) == before
    assert env == {name: "enabled" for key, name in FLAGS.items() if source[key]}
    assert controls(env) == env
    env.clear()
    assert canonical(source) == before


@pytest.mark.parametrize("bad", [None, False, 0, 1, "true", [], {}, {"new": True}])
def test_closed_flags_reject_coercion_and_incomplete_declaration(bad):
    with pytest.raises(ValueError):
        independent_environment(bad)


@pytest.mark.parametrize("key", list(FLAGS))
@pytest.mark.parametrize("bad", [None, 0, 1, "true"])
def test_each_flag_must_be_a_real_bool(key, bad):
    with pytest.raises(ValueError):
        independent_environment(flags() | {key: bad})


@pytest.mark.parametrize("rank", [0, 1])
@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
def test_exact_independent_controls_reach_original_central_member_CRI_only(rank, architecture):
    c = member.case(rank, architecture=architecture)
    declared = independent_environment(flags())
    c["runtime"] |= declared
    sandbox, create = c["pair"]
    wire = message("CreateContainerRequest").FromString(create)
    for key, value in declared.items():
        wire.config.envs.add(key=key, value=value)
    c["pair"] = sandbox, wire.SerializeToString(deterministic=True)
    before = deepcopy(c["pod"])
    for _ in range(2):
        member.verify(c)
    assert c["pod"] == before
    assert not c["graph"].attempted and c["graph"].receipt is None
    assert not any(v["name"] in CONTROLS for v in c["pod"]["spec"]["containers"][0]["env"])


@pytest.mark.parametrize(
    "bad", ["unapproved", "missing", "disabled", "duplicate", "other", "runtime"]
)
def test_incoming_controls_are_never_learned_or_corrected(bad):
    c = member.case()
    declared = independent_environment(flags())
    c["runtime"] |= declared
    sandbox, create = c["pair"]
    wire = message("CreateContainerRequest").FromString(create)
    for key, value in declared.items():
        wire.config.envs.add(key=key, value=value)
    if bad == "unapproved":
        del c["runtime"]["NVIDIA_MOFED"]
    elif bad == "missing":
        del wire.config.envs[-1]
    elif bad == "disabled":
        wire.config.envs[-1].value = "disabled"
    elif bad == "duplicate":
        wire.config.envs.add(key="NVIDIA_MOFED", value="enabled")
    elif bad == "other":
        wire.config.envs.add(key="NVIDIA_VISIBLE_DEVICES", value="all")
    else:
        c["runtime"]["NVIDIA_MOFED"] = True
    c["pair"] = sandbox, wire.SerializeToString(deterministic=True)
    before = c["pair"]
    with pytest.raises(RuntimeMemberRequestError):
        member.verify(c)
    assert c["pair"] == before and not c["graph"].attempted


@pytest.mark.parametrize("bad", [None, False, 1, "", "true", "disabled", "all"])
def test_program_declaration_rejects_non_enabled_control_literals(target, bad):
    original = program_fixture.program(target)
    env = json.loads(original.runtime_environment_json) | {"NVIDIA_GDS": bad}
    with pytest.raises(RuntimeProgramError):
        ServingProgram.prepare(
            target, original.draft, options_sha256=original.options_sha256, runtime_environment=env
        )


def approved_program(target):
    original = program_fixture.program(target)
    return ServingProgram.prepare(
        target,
        original.draft,
        options_sha256=original.options_sha256,
        runtime_environment=json.loads(original.runtime_environment_json)
        | independent_environment(flags()),
    )


def program_body(approval):
    draft = approval.draft.spec
    env = {e.name: e.value for e in draft.environment} | json.loads(
        approval.runtime_environment_json
    )
    env |= {r.environment_name: "TEST secret" for r in draft.secret_refs}
    return {
        "process": {
            "args": list(draft.argv),
            "cwd": draft.working_directory,
            "env": [f"{k}={v}" for k, v in env.items()],
        },
        "linux": {
            "resources": {
                "cpu": {"period": 100000, "quota": draft.resources.cpu_millicores_per_node * 100},
                "memory": {"limit": draft.resources.memory_bytes_per_node},
            }
        },
        "mounts": [
            {
                "destination": r.mount_path,
                "type": "bind",
                "options": ["bind", "nodev", "nosuid", "ro" if r.read_only else "rw"],
            }
            for r in draft.storage_refs
        ],
    }


@pytest.mark.parametrize("bad", ["missing", "changed", "duplicate", "extra", "draft", "options"])
def test_original_final_program_never_accepts_control_or_central_drift(target, bad):
    approval = approved_program(target)
    assert ServingProgram.from_record(approval.record()).sha256 == approval.sha256
    body = program_body(approval)
    approval.spec(body, target)
    if bad == "missing":
        body["process"]["env"] = [
            v for v in body["process"]["env"] if not v.startswith("NVIDIA_GDS=")
        ]
    elif bad == "changed":
        body["process"]["env"] = [
            "NVIDIA_GDS=disabled" if v == "NVIDIA_GDS=enabled" else v
            for v in body["process"]["env"]
        ]
    elif bad == "duplicate":
        body["process"]["env"].append("NVIDIA_GDS=enabled")
    elif bad == "extra":
        body["process"]["env"].append("NVIDIA_VISIBLE_DEVICES=all")
    else:
        draft = approval.draft.model_dump(mode="json")
        options = approval.options_sha256
        if bad == "draft":
            draft["spec"]["environment"].append({"name": "NVIDIA_GDS", "value": "enabled"})
        else:
            options = "0" * 64
        with pytest.raises(RuntimeProgramError):
            ServingProgram.prepare(
                target,
                draft,
                options_sha256=options,
                runtime_environment=json.loads(approval.runtime_environment_json),
            )
        return
    with pytest.raises(RuntimeProgramError):
        approval.spec(body, target)


def test_parallel_and_fresh_process_replay_is_not_an_execution_or_flag_discovery():
    value = flags()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            env == independent_environment(value)
            for env in pool.map(independent_environment, [value] * 16)
        )
    code = "import json,sys;from gpu_platform_agent.runtime_device_plugin_environment import independent_environment;print(json.dumps(independent_environment(json.load(sys.stdin))))"
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-B", "-c", code],
            input=canonical(value),
            capture_output=True,
            env=dict(os.environ),
        )
        assert result.returncode == 0 and not result.stderr
        assert json.loads(result.stdout) == independent_environment(value)
