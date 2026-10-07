"""Original startup pin wiring; local paths/S1, root/PID1/unit positives TEST.

No actual host unit, mount, BPF, GPU allocation/fence/return or settlement.
"""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

import pytest
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.scoped_runc import DirectoryPin
from test_nri_s1_install_journal import fixture
from test_runtime_gpu_host_runtime import case as case
from test_runtime_gpu_host_runtime import codec as codec
from test_runtime_gpu_host_runtime import daemon_elf as daemon_elf
from test_runtime_gpu_host_runtime import host as host
from test_runtime_gpu_host_runtime import installed as installed
from test_runtime_gpu_host_runtime import startup as startup
from test_runtime_gpu_host_runtime import target as target
from test_runtime_gpu_pinned_builder import config as config


def declaration(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    return {
        "journal": dict(
            directory=str(directory),
            registered=registered,
            items=items,
            attempt_id=attempt,
            pilot_target=None,
            admission_receipt_sha256=None,
            admission_expected_subject=None,
        ),
        "manager": dict(
            manager_sha256="a" * 64, library="/TEST/libsystemd.so", library_sha256="b" * 64
        ),
        "daemon": dict(
            binary="/TEST/runtime/bin/containerd",
            binary_sha256="c" * 64,
            config="/TEST/runtime/runtime.toml",
            config_sha256="d" * 64,
            prefix="/TEST/runtime",
            prefix_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
            timeout=5,
            execution_profile="metadata-only-v1",
        ),
    }


def with_pin(value, config):
    _, directory, pin = config
    return value | {
        "profile": runtime.STARTUP_PROFILE,
        "link_pin": dict(directory=directory, directory_pin=asdict(pin)),
    }


def test_legacy_wire_preserved_and_input_detached(tmp_path):
    value = declaration(tmp_path)
    detached, options = runtime._startup_inputs(value)
    assert detached == value and options == {}
    value["daemon"]["prefix_pin"]["inode"] = 99
    assert detached["daemon"]["prefix_pin"]["inode"] == 2


def test_v2_original_pin_not_recaptured_or_rebased(tmp_path, config, monkeypatch):
    value = with_pin(declaration(tmp_path), config)
    monkeypatch.setattr(DirectoryPin, "capture", lambda *_: pytest.fail("recapture"))
    detached, options = runtime._startup_inputs(value)
    assert detached == value
    assert options == dict(link_pin_directory=config[1], link_pin_directory_pin=config[2])
    value["link_pin"]["directory_pin"]["inode"] += 1
    assert options["link_pin_directory_pin"] == config[2]


@pytest.mark.parametrize(
    "change",
    [
        "profile",
        "missing-profile",
        "extra",
        "missing-link",
        "null-link",
        "extra-link",
        "missing-directory",
        "null-directory",
        "relative",
        "dotdot",
        "extra-pin",
        "owner",
        "bool-owner",
        "mode",
        "zero-inode",
        "bool-inode",
        "negative-device",
        "bool-device",
        "daemon-extra",
        "daemon-binary",
    ],
)
def test_invalid_v2_rejected_before_journal_manager_or_host_effects(
    tmp_path, config, monkeypatch, change
):
    import gpu_platform_agent.nri_s1_install_journal as journal_module

    value = with_pin(declaration(tmp_path), config)
    pin, link = value["link_pin"]["directory_pin"], value["link_pin"]
    if change == "profile":
        value["profile"] = "unknown"
    elif change == "missing-profile":
        del value["profile"]
    elif change == "extra":
        value["authority"] = True
    elif change == "missing-link":
        del value["link_pin"]
    elif change == "null-link":
        value["link_pin"] = None
    elif change == "extra-link":
        link["current"] = True
    elif change == "missing-directory":
        del link["directory"]
    elif change == "null-directory":
        link["directory"] = None
    elif change == "relative":
        link["directory"] = "relative"
    elif change == "dotdot":
        link["directory"] += "/../original"
    elif change == "extra-pin":
        pin["filesystem"] = "bpf"
    elif change == "owner":
        pin["owner"] = 1000
    elif change == "bool-owner":
        pin["owner"] = False
    elif change == "mode":
        pin["mode"] = 0o40755
    elif change == "zero-inode":
        pin["inode"] = 0
    elif change == "bool-inode":
        pin["inode"] = True
    elif change == "negative-device":
        pin["device"] = -1
    elif change == "bool-device":
        pin["device"] = True
    elif change == "daemon-extra":
        value["daemon"]["source_authority"] = True
    else:
        value["daemon"]["binary"] += "-replacement"
    monkeypatch.setattr(journal_module, "S1InstallJournal", lambda **_: pytest.fail("journal"))
    with pytest.raises((ValueError, TypeError)):
        runtime._configured(value, readonly=False)
    assert not (tmp_path / "install/s1-install.sqlite").exists()


@pytest.mark.parametrize("change", ["missing", "replaced", "symlink", "ancestor-symlink"])
def test_current_path_mismatch_before_writable_S1(tmp_path, config, monkeypatch, change):
    from pathlib import Path

    import gpu_platform_agent.nri_s1_install_journal as journal_module

    value = with_pin(declaration(tmp_path), config)
    path = Path(config[1])
    if change == "missing":
        path.rmdir()
    elif change == "replaced":
        path.rename(path.with_name("retained-original"))
        path.mkdir(mode=0o700)
    elif change == "symlink":
        path.rename(path.with_name("retained-original"))
        path.symlink_to(path.with_name("retained-original"), target_is_directory=True)
    else:
        alias = tmp_path / "alias"
        alias.symlink_to(tmp_path, target_is_directory=True)
        value["link_pin"]["directory"] = str(alias / path.name)
    monkeypatch.setattr(journal_module, "S1InstallJournal", lambda **_: pytest.fail("journal"))
    with pytest.raises((ValueError, OSError)):
        runtime._configured(value, readonly=False)
    assert not (tmp_path / "install/s1-install.sqlite").exists()


def test_32_restarted_invalid_requests_never_create_journal_or_recapture(tmp_path, config):
    value = with_pin(declaration(tmp_path), config)
    value["link_pin"]["directory_pin"]["inode"] += 1

    def restart(_):
        try:
            runtime._configured(copy.deepcopy(value), readonly=False)
        except ValueError:
            return "rejected"
        pytest.fail("new writer/adoption")

    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(restart, range(32))) == ["rejected"] * 32
    assert not (tmp_path / "install/s1-install.sqlite").exists()


def test_readonly_inspection_after_mount_loss_preserves_original_unknown(tmp_path, config):
    from pathlib import Path

    value = with_pin(declaration(tmp_path), config)
    original = S1InstallJournal(**value["journal"])
    original.begin_create(original.items[0])  # TEST intent, never a fake KubeKnown.
    before = original.host_status()
    durable = original.durable_status()
    original.close()
    Path(config[1]).rmdir()
    for _ in range(2):
        journal, manager, host, inputs = runtime._configured(value, readonly=True)
        try:
            assert journal.host_status() == before and journal.durable_status() == durable
            assert journal.durable_status()["unknown_request_outcome"]
            assert manager is host is inputs is None
        finally:
            journal.close()


@pytest.mark.parametrize("v2", [False, True])
def test_official_serve_forwards_declared_pin_to_same_original_session_only(
    startup, monkeypatch, tmp_path, capsys, v2
):
    import gpu_platform_agent.nri_s1_pilot_admission as admission

    s = startup
    extra = tmp_path / "declaration"
    extra.mkdir(mode=0o700)
    value = declaration(extra)
    directory = s.prefix / "pins"
    directory.mkdir(mode=0o700)
    # Existing startup fixture explicitly projects its private prefix to root;
    # it is not an actual host/bpffs positive.
    pin = DirectoryPin.capture(str(directory))
    config = (s.host.owner, str(directory), pin)
    if v2:
        value = with_pin(value, config)
    monkeypatch.setattr(admission, "_private_json", lambda *_: value)
    monkeypatch.setattr(
        runtime,
        "_configured",
        lambda *_, **__: (s.host.journal, s.host.manager, s.host.owner, s.inputs),
    )
    original_init = runtime.OriginalGPUHostRuntime.__init__
    calls = []

    def init(self, host, **kwargs):
        calls.append(kwargs)
        original_init(self, host, **kwargs)
        s.session = self  # Fixture retains only its own actual local child.

    monkeypatch.setattr(runtime.OriginalGPUHostRuntime, "__init__", init)
    event = runtime.threading.Event()
    event.set()
    monkeypatch.setattr(runtime.threading, "Event", lambda: event)
    assert runtime.main(["--serve", "/TEST/private.json"]) == 0
    assert calls == (
        [dict(link_pin_directory=config[1], link_pin_directory_pin=config[2])] if v2 else [{}]
    )
    status = json.loads(capsys.readouterr().out)
    assert status["allocation_authority_verified"] is False
    assert status["physical_release_verified"] is False
    assert status["settlement_authorized"] is False
    assert s.session.closed and s.session.process.child.poll() == 0
