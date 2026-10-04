"""Retained bootstrap with real ELF/old journal; positive rights are TEST ONLY."""

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_handler as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import canonical, generate
from gpu_platform_evidence.boundary_events import signed
from test_workload_compiler import NOW

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
setup = fixtures.setup


@pytest.fixture
def prepared(setup, tmp_path):
    h, a, *_ = setup
    key = tmp_path / "original-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    original = a.journal.state()
    digest = bootstrap.retain(h, key_file=str(key))
    directory = str(a.journal.directory)
    assert a.journal.state() == original
    yield setup, key, directory, digest


def reopened(prepared, **kwargs):
    setup, _, directory, digest = prepared
    setup[1].close()
    return bootstrap.restore(
        directory,
        digest,
        current_reader=lambda *_: setup[5][0],
        head_reader=setup[4],
        os_reader=setup[3].reader,
        clock=lambda: setup[6][0],
        **kwargs,
    )


def test_retained_pins_reopen_existing_journal_and_compose_launch(prepared):
    setup, key, directory, digest = prepared
    fixtures.installed(setup)
    assert setup[0].invoke("create")["native_invoked"]
    with reopened(prepared) as h:
        assert h.native.custody_sha256 == setup[2].custody_sha256
        assert h.invoke("create")["native_invoked"] is False
        assert h.invoke("start")["native_invoked"]
        assert h.authority.journal.state()["sequence"] == 10
    output = bootstrap.inspect(directory, digest)
    assert output["sequence"] == 10
    assert output["operations"]["create"] == "Known"
    assert not output["execution_enabled"] and not output["settlement_authorized"]
    assert key.read_bytes().hex() not in json.dumps(output)


def test_unresolved_launch_survives_reopen_without_reexecution(prepared):
    setup = prepared[0]
    fixtures.installed(setup)
    original = setup[1].journal.append

    def lost(kind, *args):
        if kind == "Receipt":
            raise OSError("private native credentials")
        return original(kind, *args)

    setup[1].journal.append = lost
    with pytest.raises(RuntimeHandlerError):
        setup[0].invoke("create")
    setup[1].journal.append = original
    before = fixtures.native_fixture.calls(setup[-1])
    with reopened(prepared) as h:
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None
    assert fixtures.native_fixture.calls(setup[-1]) == before == ["create"]


def test_explicit_recovery_without_source_does_not_allow_new_launch(prepared):
    setup, _, directory, digest = prepared
    fixtures.installed(setup)
    setup[0].invoke("create")
    setup[1].close()
    with bootstrap.restore(
        directory,
        digest,
        current_reader=lambda *_: setup[5][0],
        recovery_only=True,
        clock=lambda: NOW,
    ) as h:
        assert not h.invoke("create")["native_invoked"]
        with pytest.raises(RuntimeHandlerError):
            h.invoke("start")
        assert h.invoke("kill")["native_invoked"]
        assert h.invoke("delete")["native_invoked"]
        setup[-1].joinpath("state-output").write_text(
            json.dumps(
                {
                    "id": h.native.target.container_id,
                    "status": "stopped",
                    "pid": 0,
                    "bundle": h.native.bundle,
                }
            )
        )
        assert h.observe_state()["native_invoked"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_restored_bootstrap_never_supplies_positive_authority(prepared, field):
    setup = prepared[0]
    fixtures.installed(setup)
    setup[5][0] = replace(setup[5][0], **{field: field == "launch_fenced"})
    with reopened(prepared) as h:
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.state()["sequence"] == 6
    assert not fixtures.native_fixture.calls(setup[-1])


@pytest.mark.parametrize("field", ["registration_sha256", "session_id", "max_age"])
def test_reopen_requires_original_source_policy(prepared, field):
    reader = prepared[0][4]
    setattr(
        reader,
        field,
        {
            "registration_sha256": "f" * 64,
            "session_id": "00000000-0000-0000-0000-000000000001",
            "max_age": reader.max_age * 2,
        }[field],
    )
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        reopened(prepared)


@pytest.mark.parametrize("mutation", ["missing", "replaced", "public", "hardlink", "symlink"])
def test_missing_or_untrusted_original_key_cannot_be_regenerated(prepared, mutation):
    setup, key, directory, digest = prepared
    setup[1].close()
    raw = key.read_bytes()
    if mutation == "missing":
        key.unlink()
    elif mutation == "replaced":
        key.write_bytes(bytes.fromhex(generate()[0]))
    elif mutation == "public":
        key.chmod(0o644)
    elif mutation == "hardlink":
        os.link(key, key.with_suffix(".link"))
    else:
        key.unlink()
        alternate = key.with_suffix(".elsewhere")
        alternate.write_bytes(raw)
        alternate.chmod(0o600)
        key.symlink_to(alternate)
    with pytest.raises(bootstrap.RuntimeBootstrapError, match="^RuntimeBootstrapRejected$"):
        bootstrap.inspect(directory, digest)
    if mutation == "missing":
        assert not key.exists()


def test_changed_directory_is_not_recaptured_even_with_same_retained_files(prepared, tmp_path):
    setup, _, directory, digest = prepared
    setup[1].close()
    original = tmp_path / "original-dir"
    os.rename(directory, original)
    os.mkdir(directory, 0o700)
    for name in (bootstrap.NAME, "boundary.sqlite3", "writer.lock"):
        destination = os.path.join(directory, name)
        with open(destination, "wb") as stream:
            stream.write(original.joinpath(name).read_bytes())
        os.chmod(destination, 0o600)
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.inspect(directory, digest)


@pytest.mark.parametrize("mutation", ["bad-sha", "duplicate", "partial", "extra", "signature"])
def test_descriptor_rejection_is_closed_and_preserves_journal(prepared, mutation):
    setup, _, directory, digest = prepared
    path = setup[1].journal.directory / bootstrap.NAME
    before = setup[1].journal.state()
    raw = path.read_bytes()
    if mutation == "bad-sha":
        digest = "0" * 64
    else:
        value = json.loads(raw)
        if mutation == "duplicate":
            raw = raw[:-1] + b',"signature":"' + value["signature"].encode() + b'"}'
        elif mutation == "partial":
            raw = raw[:30]
        elif mutation == "extra":
            value["body"]["allocation_current"] = True
            raw = canonical(signed(setup[1].journal.key, bootstrap.DOMAIN, value["body"]))
        else:
            value["signature"] = "0" * 128
            raw = canonical(value)
        path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.inspect(directory, digest)
    assert setup[1].journal.state() == before


def test_retain_idempotency_competitors_and_different_credential_path_rejected(prepared, tmp_path):
    setup, key, _, digest = prepared
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: bootstrap.retain(setup[0], key_file=str(key)), range(32)))
    assert results == [digest] * 32
    alternate = tmp_path / "alternate-key"
    alternate.write_bytes(key.read_bytes())
    alternate.chmod(0o600)
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.retain(setup[0], key_file=str(alternate))
    assert not list(setup[1].journal.directory.glob(".runtime-bootstrap-*"))


def test_publish_failure_retains_receipt_and_retry_cannot_overwrite(prepared, monkeypatch):
    setup, key, _, digest = prepared
    fsync = bootstrap.os.fsync
    calls = []

    def fail(fd):
        calls.append(fd)
        if len(calls) == 2:
            raise OSError("private directory diagnostic")
        fsync(fd)

    monkeypatch.setattr(bootstrap.os, "fsync", fail)
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.retain(setup[0], key_file=str(key))
    monkeypatch.setattr(bootstrap.os, "fsync", fsync)
    assert bootstrap.retain(setup[0], key_file=str(key)) == digest


def test_live_owner_is_not_restarted_by_check(prepared):
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.inspect(prepared[2], prepared[3])
    assert not prepared[0][1].closed


def test_check_cli_uses_only_original_custody_no_native_effect_or_secret_output(prepared, capsys):
    setup, key, directory, digest = prepared
    setup[1].close()
    assert bootstrap.main(["check", "--directory", directory, "--bootstrap-sha256", digest]) == 0
    output, err = capsys.readouterr()
    assert json.loads(output)["sequence"] == 0 and not err
    assert key.read_bytes().hex() not in output
    assert not fixtures.native_fixture.calls(setup[-1])
    assert bootstrap.main(["check", "--directory", directory, "--bootstrap-sha256", "bad"]) == 1
    assert capsys.readouterr() == ("", "RuntimeBootstrapRejected\n")


def test_cli_help_is_installable_without_provisioning_or_cluster_access():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from gpu_platform_agent.runtime_bootstrap import main; main(['--help'])",
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    assert "--bootstrap-sha256" in result.stdout and not result.stderr


@pytest.mark.parametrize("name", ["boundary.sqlite3", bootstrap.NAME])
def test_missing_original_files_are_not_created_by_restore(prepared, name):
    setup, _, directory, digest = prepared
    setup[1].close()
    path = setup[1].journal.directory / name
    path.unlink()
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.restore(
            directory, digest, current_reader=lambda *_: setup[5][0], recovery_only=True
        )
    assert not path.exists()


@pytest.mark.parametrize("path", ["root", "bundle"])
def test_native_directory_replacement_never_recaptures_original_pin(prepared, tmp_path, path):
    setup = prepared[0]
    fixtures.installed(setup)
    with reopened(prepared) as h:
        original = getattr(h.native, path)
        os.rename(original, tmp_path / (path + "-original"))
        os.mkdir(original, 0o700)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.state()["sequence"] == 7
        assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None


def test_wrong_OS_plan_failure_releases_custody_for_original_recovery(prepared):
    setup, _, directory, digest = prepared
    setup[3].reader.plan = replace(setup[3].plan, anchor_sha256="0" * 64)
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        reopened(prepared)
    assert bootstrap.inspect(directory, digest)["sequence"] == 0


def test_missing_source_is_not_defaulted_to_a_positive_provider(prepared):
    setup, _, directory, digest = prepared
    setup[1].close()
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.restore(directory, digest, current_reader=lambda *_: setup[5][0])
    assert bootstrap.inspect(directory, digest)["sequence"] == 0


def test_first_publish_failure_leaves_no_partial_final_file_or_new_history(
    setup, tmp_path, monkeypatch
):
    key = tmp_path / "original-key"
    key.write_bytes(bytes.fromhex(setup[1].journal.key))
    key.chmod(0o600)
    original = bootstrap.os.fsync
    monkeypatch.setattr(bootstrap.os, "fsync", lambda _: (_ for _ in ()).throw(OSError("private")))
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.retain(setup[0], key_file=str(key))
    assert not setup[1].journal.directory.joinpath(bootstrap.NAME).exists()
    assert setup[1].journal.state()["sequence"] == 0
    assert not list(setup[1].journal.directory.glob(".runtime-bootstrap-*"))
    monkeypatch.setattr(bootstrap.os, "fsync", original)
    assert len(bootstrap.retain(setup[0], key_file=str(key))) == 64


def test_cross_process_check_never_steals_lock_or_prints_private_input(prepared):
    setup, key, directory, digest = prepared
    args = [
        sys.executable,
        "-c",
        "from gpu_platform_agent.runtime_bootstrap import main; raise SystemExit(main())",
        "check",
        "--directory",
        directory,
        "--bootstrap-sha256",
        digest,
    ]
    denied = subprocess.run(args, capture_output=True, text=True, timeout=5)
    assert (
        denied.returncode == 1
        and denied.stdout == ""
        and denied.stderr == "RuntimeBootstrapRejected\n"
    )
    assert not setup[1].closed
    setup[1].close()
    allowed = subprocess.run(args, capture_output=True, text=True, timeout=5)
    assert allowed.returncode == 0 and not allowed.stderr
    assert json.loads(allowed.stdout)["sequence"] == 0
    assert key.read_bytes().hex() not in denied.stderr + allowed.stdout


def test_retaining_after_journal_path_replacement_does_not_rebase_owner(prepared, tmp_path):
    setup, key, directory, _ = prepared
    os.rename(directory, tmp_path / "retained-original")
    os.mkdir(directory, 0o700)
    with pytest.raises(bootstrap.RuntimeBootstrapError):
        bootstrap.retain(setup[0], key_file=str(key))
    assert not setup[1].journal.directory.joinpath(bootstrap.NAME).exists()
