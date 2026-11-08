"""Real local CPU/files/restarted reader; never execution or GPU authority."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import inspect_retained_installer_stream as reader
from scripts import runtime_retained_installer_stream as producer


@pytest.fixture
def bundle(tmp_path):
    store = producer.ReplyStore(tmp_path / "original")
    child = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-u",
            "-c",
            "import sys;sys.stdin.buffer.read();print('{\"private\":\"TEST-private-body\"}',flush=True);print('{}',flush=True)",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    try:
        assert (
            producer.relay(
                child, io.BytesIO(b'{"TEST-credential":"not-journaled"}\n'), io.BytesIO(), store
            )
            == 0
        )
        yield store.directory
    finally:
        if not child.stdin.closed:
            child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()
        store.close()


def rewrite(path, update):
    value = json.loads(path.read_bytes())
    update(value)
    path.write_bytes(producer.encoded(value))  # Deliberate TEST corruption, not recovery.


def assert_metadata_only(value):
    assert value["historical_metadata_only"] is True
    assert all(value[k] is False for k in reader.AUTHORITY)
    assert "TEST-private-body" not in json.dumps(value)
    assert "not-journaled" not in json.dumps(value)


def test_exact_read_only_complete_stream_and_external_hash_pins(bundle):
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    intent = hashlib.sha256(before["stream-intent.json"]).hexdigest()
    terminal = hashlib.sha256(before["terminal.json"]).hexdigest()
    value = reader.inspect(
        bundle,
        expected_pin=producer.pin(bundle),
        expected_intent_sha256=intent,
        expected_terminal_sha256=terminal,
    )
    assert value["state"] == "TerminalRecorded" and value["original_child_exit_code_recorded"] == 0
    assert value["reply_count"] == 2 and value["directory_matches_original_pin"]
    assert value["stream_intent_sha256"] == intent and value["terminal_sha256"] == terminal
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before
    assert_metadata_only(value)


def test_missing_terminal_is_unterminated_not_a_liveness_or_return_fact(bundle):
    (bundle / "terminal.json").unlink()  # TEST crash cut, not product cleanup.
    value = reader.inspect(bundle)
    assert value["state"] == "Unterminated" and value["original_child_exit_code_recorded"] is None
    assert_metadata_only(value)


def test_empty_original_directory_is_unbound_not_a_success(tmp_path):
    path = tmp_path / "before-claim"
    path.mkdir(mode=0o700)
    value = reader.inspect(path)
    assert value["state"] == "Unbound" and value["reply_count"] == 0
    assert value["terminal_sha256"] is None
    assert_metadata_only(value)


def test_copied_backup_is_explicit_historical_metadata_not_original_directory(bundle, tmp_path):
    copy = tmp_path / "backup"
    shutil.copytree(bundle, copy)
    value = reader.inspect(
        copy,
        expected_terminal_sha256=hashlib.sha256(
            (bundle / "terminal.json").read_bytes()
        ).hexdigest(),
    )
    assert value["state"] == "TerminalRecorded" and not value["directory_matches_original_pin"]
    assert_metadata_only(value)
    with pytest.raises(ValueError):
        reader.inspect(copy, expected_pin=producer.pin(bundle))


@pytest.mark.parametrize("option", ["expected_intent_sha256", "expected_terminal_sha256"])
def test_wrong_external_pin_is_rejected_before_accepting_metadata(bundle, option):
    with pytest.raises(ValueError):
        reader.inspect(bundle, **{option: "0" * 64})


@pytest.mark.parametrize("option", ["expected_intent_sha256", "expected_terminal_sha256"])
def test_hash_pin_cannot_be_a_bool_or_noncanonical_string(bundle, option):
    with pytest.raises(ValueError):
        reader.inspect(bundle, **{option: True})


@pytest.mark.parametrize(
    "field,value",
    [
        ("profile", "foreign"),
        ("replies", True),
        ("response_bytes", 0),
        ("original_child_exit_code", True),
        ("original_child_exit_code", 256),
        ("delivery_lost", 0),
        ("input_closed", "yes"),
        ("physical_return_or_settlement_authority", True),
        ("stream_intent_sha256", "0" * 64),
        ("reply_inventory_sha256", "0" * 64),
    ],
)
def test_terminal_wrong_shape_binding_count_flag_or_authority_is_rejected(bundle, field, value):
    rewrite(bundle / "terminal.json", lambda v: v.update({field: value}))
    with pytest.raises(ValueError):
        reader.inspect(bundle)


@pytest.mark.parametrize(
    "field,value",
    [
        ("profile", "foreign"),
        ("original_child_pid", True),
        ("original_wrapper_pid", 0),
        ("directory_pin", [0, 0, 0, 0]),
        ("automatic_retry", True),
        ("physical_return_or_settlement_authority", True),
    ],
)
def test_original_stream_claim_invalid_shape_or_authority_rejected(bundle, field, value):
    rewrite(bundle / "stream-intent.json", lambda v: v.update({field: value}))
    with pytest.raises(ValueError):
        reader.inspect(bundle)


@pytest.mark.parametrize("kind", ["omit-first", "omit-last", "rename-zero", "corrupt", "partial"])
def test_gap_truncation_and_corrupt_response_inventory_cannot_look_complete(bundle, kind):
    path = bundle / "reply-00001.json"
    if kind == "omit-first":
        path.unlink()
    elif kind == "omit-last":
        (bundle / "reply-00002.json").unlink()
    elif kind == "rename-zero":
        path.rename(bundle / "reply-00000.json")
    else:
        path.write_bytes(b"{}\n" if kind == "corrupt" else b'{"unfinished":')
    with pytest.raises(ValueError):
        reader.inspect(bundle)


def test_terminal_without_original_claim_is_not_accepted(bundle):
    (bundle / "stream-intent.json").unlink()
    with pytest.raises(ValueError):
        reader.inspect(bundle)


def test_missing_terminal_cannot_satisfy_an_external_terminal_hash(bundle):
    expected = hashlib.sha256((bundle / "terminal.json").read_bytes()).hexdigest()
    (bundle / "terminal.json").unlink()
    with pytest.raises(ValueError):
        reader.inspect(bundle, expected_terminal_sha256=expected)


@pytest.mark.parametrize("kind", ["symlink", "fifo", "hardlink", "mode", "unknown-file"])
def test_untrusted_name_inode_or_mode_does_not_get_read_or_repaired(bundle, tmp_path, kind):
    path = bundle / "reply-00001.json"
    if kind == "symlink":
        target = tmp_path / "not-a-journal"
        target.write_text("TEST-private-not-to-read")
        path.unlink()
        path.symlink_to(target)
    elif kind == "fifo":
        path.unlink()
        os.mkfifo(path, 0o600)
    elif kind == "hardlink":
        os.link(path, tmp_path / "alias")
    elif kind == "mode":
        path.chmod(0o644)
    else:
        (bundle / "unexpected.json").write_text("TEST-private")
    with pytest.raises(ValueError):
        reader.inspect(bundle)


def test_mutating_snapshot_is_rejected_instead_of_a_cached_complete_claim(bundle, monkeypatch):
    original = reader.entries
    calls = []

    def entries(fd):
        calls.append(True)
        if len(calls) == 2:
            (bundle / "reply-00002.json").write_bytes(b'{"changed":true}\n')
        return original(fd)

    monkeypatch.setattr(reader, "entries", entries)
    with pytest.raises(ValueError):
        reader.inspect(bundle)


def test_leaf_replacement_after_inventory_is_rejected(bundle, monkeypatch):
    read = reader.read_file
    changed = []

    def replace(fd, name, expected, maximum):
        if name.startswith("reply-") and not changed:
            changed.append(True)
            path = bundle / name
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)
            path.chmod(0o600)
        return read(fd, name, expected, maximum)

    monkeypatch.setattr(reader, "read_file", replace)
    with pytest.raises(ValueError):
        reader.inspect(bundle)


def test_restarted_official_CLI_only_outputs_metadata_and_never_original_bodies(bundle):
    path = Path(reader.__file__).resolve()
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(path), "--directory", str(bundle)],
        capture_output=True,
        timeout=5,
    )
    assert result.returncode == 0 and not result.stderr
    value = json.loads(result.stdout)
    assert value == reader.inspect(bundle)
    assert_metadata_only(value)


def test_rejected_official_CLI_redacts_values_and_does_not_repair_files(bundle):
    rewrite(bundle / "terminal.json", lambda v: v.update(private="TEST-should-not-be-output"))
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(Path(reader.__file__).resolve()),
            "--directory",
            str(bundle),
        ],
        capture_output=True,
        timeout=5,
    )
    assert result.returncode == 2 and not result.stderr
    assert (
        b"TEST-should-not-be-output" not in result.stdout
        and b"TEST-private-body" not in result.stdout
    )
    assert json.loads(result.stdout)["state"] == "Rejected"
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before


def test_stderr_is_not_read_or_echoed_by_inspector(bundle, monkeypatch):
    path = bundle / "stderr.private.log"
    path.write_text("TEST-private-stderr")
    path.chmod(0o600)
    original = reader.read_file

    def read(fd, name, expected, maximum):
        assert name != "stderr.private.log"
        return original(fd, name, expected, maximum)

    monkeypatch.setattr(reader, "read_file", read)
    value = reader.inspect(bundle)
    assert b"TEST-private-stderr" not in json.dumps(value).encode()
    assert_metadata_only(value)


@pytest.mark.parametrize("kind", ["duplicate", "noncanonical", "nonfinite", "too-deep"])
def test_malformed_document_is_a_redacted_rejection_even_after_reader_restart(bundle, kind):
    raw = {
        "duplicate": b'{"profile":"TEST-private","profile":"other"}\n',
        "noncanonical": b'{ "profile": "TEST-private" }\n',
        "nonfinite": b'{"profile":NaN}\n',
        "too-deep": b'{"TEST-private":' + b"[" * 1100 + b"0" + b"]" * 1100 + b"}\n",
    }[kind]
    (bundle / "terminal.json").write_bytes(raw)
    with pytest.raises(ValueError):
        reader.inspect(bundle)
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(Path(reader.__file__).resolve()),
            "--directory",
            str(bundle),
        ],
        capture_output=True,
        timeout=5,
    )
    assert result.returncode == 2 and not result.stderr and b"TEST-private" not in result.stdout
    assert json.loads(result.stdout)["state"] == "Rejected"
    assert (bundle / "terminal.json").read_bytes() == raw
