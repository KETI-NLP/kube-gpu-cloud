"""SSH policy and original CPU Popen; no real SSH login or GPU acceptance."""

import copy
import hashlib
import json
import os
import subprocess
import sys
import threading
from uuid import uuid4

import pytest

from scripts import runtime_ssh_installer_transport as module


@pytest.fixture
def plan(tmp_path):
    key = tmp_path / "explicit-test-key"
    key.write_text("TEST not a credential")
    key.chmod(0o600)
    hosts = tmp_path / "explicit-host-key"
    hosts.write_text("TEST pinned host key, not for login")
    return dict(
        host="192.0.2.10",
        port=22,
        user="root",
        sudo=False,
        identity_file=str(key),
        known_hosts_file=str(hosts),
        ssh_binary="/usr/bin/ssh",
        ssh_sha256=hashlib.sha256(module.Path("/usr/bin/ssh").read_bytes()).hexdigest(),
        prefix="/var/lib/gpu-platform/runtime-pilot-test",
        manifest_sha256="a" * 64,
        boot_id=str(uuid4()),
        attempt_id=str(uuid4()),
    )


def test_no_proxy_password_agent_tty_multiplex_or_config_inheritance(plan):
    argv, config, _ = module.command(plan)
    assert argv[:4] == ("/usr/bin/ssh", "-F", "/dev/null", "-T")
    for value in (
        "BatchMode=yes",
        "StrictHostKeyChecking=yes",
        "IdentitiesOnly=yes",
        "ControlMaster=no",
        "ControlPath=none",
        "ProxyCommand=none",
        "ProxyJump=none",
        "ForwardAgent=no",
        "ClearAllForwardings=yes",
        "RequestTTY=no",
        "PasswordAuthentication=no",
        "KbdInteractiveAuthentication=no",
    ):
        assert value in argv
    assert config["stage"].startswith("/run/gp-original-ssh-stage-")
    assert config["session"].startswith(plan["prefix"] + "/state/ssh-control-")
    assert "kubectl" not in argv


@pytest.mark.parametrize(
    "field,value",
    [
        ("host", "-oProxyCommand=TEST"),
        ("host", "host.invalid"),
        ("host", "0.0.0.0"),
        ("user", "root;echo TEST"),
        ("port", True),
        ("port", 0),
        ("sudo", "yes"),
        ("prefix", "/tmp/pretend"),
        ("manifest_sha256", "bad"),
        ("ssh_sha256", "0" * 64),
    ],
)
def test_unapproved_destination_shell_or_binary_change_rejected(plan, field, value):
    plan[field] = value
    with pytest.raises((ValueError, TypeError)):
        module.command(plan)


def test_nonroot_uses_noninteractive_existing_sudo_only(plan):
    plan.update(user="operator", sudo=True)
    argv, _, _ = module.command(plan)
    assert argv[-1].startswith("/usr/bin/sudo -n -- /usr/bin/env -i ")
    assert "sudo -S" not in argv[-1]


@pytest.mark.parametrize("field", ["identity_file", "known_hosts_file"])
def test_symlink_or_public_private_key_is_not_adopted(plan, tmp_path, field):
    original = module.Path(plan[field])
    link = tmp_path / "link"
    link.symlink_to(original)
    plan[field] = str(link)
    with pytest.raises(ValueError):
        module.command(plan)


def test_private_key_permissions_checked_without_reading_key(plan):
    module.Path(plan["identity_file"]).chmod(0o644)
    with pytest.raises(ValueError):
        module.command(plan)


@pytest.fixture
def transport(plan, tmp_path, monkeypatch):
    actual_popen = subprocess.Popen
    calls = []
    access = {"allowed": True}

    def launch(argv, **kwargs):
        calls.append((argv, kwargs))
        # Real CPU child, NOT a mock native/GPU/SSH receipt.
        return actual_popen(
            [sys.executable, "-I", "-B", "-c", "import sys;sys.stdin.buffer.read()"], **kwargs
        )

    monkeypatch.setattr(module, "_spawn", launch)
    value = module.OriginalSSHInstallerTransport(
        plan, lambda: access["allowed"], tmp_path / "evidence"
    )
    expected = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=plan["boot_id"],
        namespace="TEST-user",
        namespace_uid=str(uuid4()),
        executor_subject="TEST-only",
        attempt_id=plan["attempt_id"],
    )
    yield value, expected, calls, access
    if value.child:
        value.child.stdin.close()
        value.child.wait(timeout=5)
        value.child.stdout.close()


def test_original_startup_direct_child_and_no_restart_or_credential_journal(transport):
    value, expected, calls, _ = transport
    startup = value.launch_once(lambda: None, expected)
    assert startup.port.child is value.child and len(calls) == 1
    assert startup.credential_stage == value.remote["stage"]
    assert calls[0][1]["env"] == {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    intent = json.loads((value.directory / "launch-intent.json").read_bytes())
    assert not intent["automatic_retry"] and not intent["credentials_recorded"]
    assert not intent["kubelet_restart_acceptance_claimed"]
    assert b"explicit-test-key" not in (value.directory / "launch-intent.json").read_bytes()
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)
    assert len(calls) == 1 and value.child.poll() is None


def test_revoked_current_access_before_launch_has_no_effect(transport):
    value, expected, calls, access = transport
    access["allowed"] = False
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)
    assert not value.attempted and not calls


@pytest.mark.parametrize(
    "mutation", ["plan", "key", "callback", "expected", "argv", "remote", "host-key"]
)
def test_drift_rejected_without_replacing_credential_or_starting_child(transport, mutation):
    value, expected, calls, _ = transport
    if mutation == "plan":
        value.plan["host"] = "192.0.2.11"
    elif mutation == "key":
        module.Path(value.plan["identity_file"]).write_text("TEST changed")
    elif mutation == "callback":
        value.check_current = lambda: True
    elif mutation == "argv":
        value.argv = ("/TEST/fake-independent",)
    elif mutation == "remote":
        value.remote["stage"] = "/tmp/not-private-memory"
    elif mutation == "host-key":
        path = module.Path(value.plan["known_hosts_file"])
        before = path.stat()
        raw = path.read_bytes()
        path.write_bytes(b"x" * len(raw))
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    else:
        expected["attempt_id"] = str(uuid4())
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)
    assert not calls and not value.attempted


def test_spawn_failure_consumes_original_intent_and_cannot_retry(transport, monkeypatch):
    value, expected, _, _ = transport

    def fail(*args, **kwargs):
        raise OSError("TEST spawn failure")

    monkeypatch.setattr(module, "_spawn", fail)
    with pytest.raises(OSError):
        value.launch_once(lambda: None, expected)
    assert value.attempted and value.child is None
    assert (value.directory / "launch-intent.json").exists()
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)


def test_access_revoked_before_private_bootstrap_rejected_on_same_live_child(transport):
    value, expected, calls, access = transport
    startup = value.launch_once(lambda: None, expected)
    access["allowed"] = False
    with pytest.raises(ValueError):
        startup.before_send()
    assert not startup.write_attempted and len(calls) == 1
    assert value.child.poll() is None


def test_other_thread_cannot_launch_same_original_transport(transport):
    value, expected, calls, _ = transport
    errors = []

    def run():
        try:
            value.launch_once(lambda: None, copy.deepcopy(expected))
        except ValueError:
            errors.append("denied")

    thread = threading.Thread(target=run)
    thread.start()
    thread.join(timeout=5)
    assert errors == ["denied"] and not calls
