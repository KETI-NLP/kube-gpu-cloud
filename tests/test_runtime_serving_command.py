"""Shared literal OCI/LWS watchdog command; only local CPU process proofs."""

import hashlib
import signal
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_program as f
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform_agent.runtime_program import RuntimeProgramError, ServingProgram
from gpu_platform_contracts.serving_command import WATCHDOG_SHA256, watchdog_source
from gpu_platform_evidence import digest
from test_runtime_cri import class_target
from test_user_lws_compiler import example, templates
from test_workload_compiler import NOW

target = f.target
mapped_native = f.mapped_native


def test_shared_source_is_byte_identical_to_preserved_original_watchdog():
    import gpu_platform.domain.serving_guard as original

    raw = Path(original.__file__).read_bytes()
    assert raw == watchdog_source().encode()
    assert hashlib.sha256(raw).hexdigest() == WATCHDOG_SHA256


@pytest.mark.parametrize("rank", [0, 1])
def test_OCI_and_LWS_have_same_literal_command_without_second_wrapper(target, rank):
    t = replace(class_target(target), rank=rank)
    approval = f.program(t)
    group, draft = f.intent()
    _, _, policy, _ = example()
    # Use original approved bindings, not independently generated random IDs.
    body = compile_user_group(group, draft, policy, group["binding"]["user_runtime"], now=NOW)
    c = templates(body)[rank]["containers"][0]
    assert [v.replace("$$", "$") for v in c["command"] + c["args"]] == approval.command(t)
    assert approval.watchdog_sha256 == WATCHDOG_SHA256
    assert ServingProgram.from_record(approval.record()).sha256 == approval.sha256


def test_legacy_absent_record_remains_direct_and_exact_without_auto_upgrade(target):
    old = f.program(target)
    value = old.record()
    assert "watchdog_sha256" not in value
    assert ServingProgram.from_record(value).record() == value
    assert old.sha256 == digest(value)
    assert old.command(target) == list(old.draft.spec.argv)
    t = class_target(target)
    direct = replace(f.program(t), watchdog_sha256=None)
    assert "watchdog_sha256" not in direct.record()
    assert ServingProgram.from_record(direct.record()).command(t) == list(direct.draft.spec.argv)


@pytest.mark.parametrize("bad", [None, "f" * 64, True, 1, ""])
def test_present_invalid_watchdog_pin_is_not_legacy_or_new_authority(target, bad):
    value = f.program(class_target(target)).record() | {"watchdog_sha256": bad}
    with pytest.raises(RuntimeProgramError):
        ServingProgram.from_record(value)


@pytest.mark.parametrize("change", ["drop", "body", "deadline", "argv", "double"])
def test_rehashed_OCI_cannot_change_fixed_watchdog_or_user_command(target, change):
    t = class_target(target)
    approval = f.program(t)
    mapped = f.fixtures.mapping(t.scope)
    body = f.spec(t, mapped, approval)
    body["process"]["args"] = approval.command(t)
    f.validate(t, body, mapped, approval)
    argv = body["process"]["args"]
    if change == "drop":
        body["process"]["args"] = argv[5:]
    elif change == "body":
        argv[3] += "\nprint('changed')"
    elif change == "deadline":
        argv[4] = str(float(argv[4]) + 1)
    elif change == "argv":
        argv[5] = "another-user-command"
    else:
        body["process"]["args"] = argv[:5] + argv
    with pytest.raises(f.GPUSpecError):
        f.validate(t, body, mapped, approval)


def test_actual_local_CPU_literal_output_and_normal_exit():
    result = subprocess.run(
        [
            sys.executable,
            "-u",
            "-c",
            watchdog_source(),
            str(time.time() + 20),
            sys.executable,
            "-c",
            "import sys; print(repr(sys.argv[1:]))",
            "$(TOKEN)",
            "",
        ],
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert result.stdout == b"['$(TOKEN)', '']\n"


def test_actual_local_CPU_TERM_watchdog_forces_ignoring_child_with_bounded_cleanup():
    # Own Popen child only: no cluster or arbitrary host PID signaling.
    child = "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); print('ready',flush=True); time.sleep(60)"
    with subprocess.Popen(
        [
            sys.executable,
            "-u",
            "-c",
            watchdog_source(),
            str(time.time() + 30),
            sys.executable,
            "-u",
            "-c",
            child,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as process:
        assert process.stdout.readline() == b"ready\n"
        start = time.monotonic()
        process.send_signal(signal.SIGTERM)
        stdout, stderr = process.communicate(timeout=10)
        assert process.returncode == 143 and stdout == stderr == b""
        assert 2.5 <= time.monotonic() - start < 10
