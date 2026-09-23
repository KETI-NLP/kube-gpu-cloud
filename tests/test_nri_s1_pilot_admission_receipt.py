"""Durable admission receipt binds restart and install-journal preparation."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import gpu_platform_agent.nri_s1_pilot_admission_receipt as receipt_module
import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.nri_s1_manifest import render_candidate
from gpu_platform_agent.nri_s1_pilot_admission import run_pilot_admission
from gpu_platform_agent.nri_s1_pilot_admission_receipt import (
    prepare_install_journal,
    read_admission_receipt,
)
from gpu_platform_agent.nri_s1_pilot_create import (
    _create_next_pilot_object,
    create_next_pilot_object,
)
from test_nri_s1_pilot_admission import SUBJECT, fixture
from test_nri_s1_pilot_create import PilotCreateAPI
from test_nri_s1_review import CPU_IMAGE, IMAGE


def admitted(tmp_path):
    registered, target, source, target_file, options, factory = fixture(tmp_path)
    report = run_pilot_admission(source, target_file, **options)
    items = render_candidate(
        registered,
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        ca_sha256=target["ca_sha256"],
        pilot_target=target,
    )
    return registered, target, items, options, factory, report


def test_receipt_restart_prepares_empty_exactly_bound_install_journal(tmp_path):
    registered, target, items, options, _, report = admitted(tmp_path)
    receipt, sha256 = read_admission_receipt(
        options["receipt_file"], registered, target, items, SUBJECT
    )
    assert receipt["attempt_id"] == options["attempt_id"]
    assert (
        receipt["admission_report_digest"]
        == hashlib.sha256(
            json.dumps(
                receipt["report"],
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
            ).encode()
        ).hexdigest()
    )
    assert sha256 == report["admission_receipt"]["sha256"]
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    journal = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=SUBJECT,
    )
    try:
        assert journal.header["attempt_id"] == options["attempt_id"]
        assert journal.header["admission_receipt_sha256"] == sha256
        assert journal.header["admission_expected_subject"] == SUBJECT
        assert journal.snapshot()["created_responses"] == 0
        assert journal.c.execute("SELECT count(*) FROM events").fetchone() == (0,)
    finally:
        journal.close()
    with pytest.raises(ValueError, match="S1InstallScopeChanged"):
        S1InstallJournal(
            directory,
            registered,
            items,
            options["attempt_id"],
            pilot_target=target,
            admission_receipt_sha256="f" * 64,
            admission_expected_subject=SUBJECT,
        )
    reopened = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=SUBJECT,
    )
    assert reopened.snapshot()["event_head"] == "0" * 64
    reopened.close()


@pytest.mark.parametrize("fault", ["registration", "target", "manifest", "subject"])
def test_current_input_drift_rejects_receipt_before_journal_creation(tmp_path, fault):
    registered, target, items, options, _, _ = admitted(tmp_path)
    current_registration = copy.deepcopy(registered)
    current_target = copy.deepcopy(target)
    current_items = copy.deepcopy(items)
    subject = SUBJECT
    if fault == "registration":
        current_registration["pod_uids"] = [str(uuid4())]
    elif fault == "target":
        current_target["trial_namespace_uid"] = str(uuid4())
    elif fault == "manifest":
        current_items[0]["metadata"]["name"] += "-drift"
    else:
        subject += "-changed"
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    with pytest.raises(ValueError):
        prepare_install_journal(
            directory,
            options["receipt_file"],
            current_registration,
            current_target,
            current_items,
            expected_subject=subject,
        )
    assert list(directory.iterdir()) == []


@pytest.mark.parametrize("fault", ["rewrite", "mode", "hardlink", "duplicate", "parent_symlink"])
def test_receipt_rewrite_permission_link_and_ambiguous_json_fail_closed(tmp_path, fault):
    registered, target, items, options, _, _ = admitted(tmp_path)
    path = tmp_path / "admission-receipt.json"
    if fault == "rewrite":
        body = json.loads(path.read_text())
        body["install_authorized"] = True
        path.write_text(json.dumps(body))
        path.chmod(0o600)
    elif fault == "mode":
        path.chmod(0o700)
    elif fault == "hardlink":
        (tmp_path / "receipt-alias").hardlink_to(path)
    elif fault == "parent_symlink":
        alias = tmp_path / "parent-alias"
        alias.symlink_to(tmp_path, target_is_directory=True)
        path = alias / path.name
    else:
        raw = path.read_text().rstrip()
        path.write_text(raw[:-1] + ',"install_authorized":false}\n')
        path.chmod(0o600)
    with pytest.raises((ProtocolError, ValueError, OSError)):
        read_admission_receipt(path, registered, target, items, SUBJECT)


def test_existing_receipt_blocks_repeat_before_transport_contact(tmp_path):
    _, _, source, target_file, options, factory = fixture(tmp_path)
    run_pilot_admission(source, target_file, **options)
    calls = len(factory.calls)
    with pytest.raises(ValueError, match="S1PilotAdmissionReceiptExists"):
        run_pilot_admission(source, target_file, **options)
    assert len(factory.calls) == calls


def test_two_receipt_writers_never_overwrite_the_winner(tmp_path):
    _, _, source, target_file, options, factory = fixture(tmp_path)
    barrier = Barrier(2)

    def writer(_):
        local = dict(options)
        local_factory = type(factory)(factory.registered)
        local["transport_factory"] = local_factory
        barrier.wait()
        try:
            return run_pilot_admission(source, target_file, **local)["admission_receipt"]["sha256"]
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(writer, range(2)))
    assert sum(len(value) == 64 for value in results) == 1
    assert any("S1PilotAdmissionReceiptExists" in value for value in results)
    assert hashlib.sha256((tmp_path / "admission-receipt.json").read_bytes()).hexdigest() in results


def test_partial_receipt_write_is_retained_unknown_and_never_retried(tmp_path, monkeypatch):
    _, _, source, target_file, options, factory = fixture(tmp_path)
    real_write = receipt_module.os.write
    calls = 0

    def fail_after_prefix(fd, data):
        nonlocal calls
        calls += 1
        if calls == 1:
            return real_write(fd, data[:17])
        raise OSError("simulated receipt disk failure")

    monkeypatch.setattr(receipt_module.os, "write", fail_after_prefix)
    with pytest.raises(OSError, match="simulated receipt disk failure"):
        run_pilot_admission(source, target_file, **options)
    path = tmp_path / "admission-receipt.json"
    assert path.exists() and path.stat().st_size == 17
    transport_calls = len(factory.calls)
    with pytest.raises(ValueError, match="S1PilotAdmissionReceiptExists"):
        run_pilot_admission(source, target_file, **options)
    assert len(factory.calls) == transport_calls


def test_only_prepared_journal_enters_admitted_create_wrapper(tmp_path):
    registered, target, items, options, _, _ = admitted(tmp_path)
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    journal = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=SUBJECT,
    )
    api = PilotCreateAPI(registered, target)
    first = journal.items[0]
    try:
        result = create_next_pilot_object(api, journal, first, expected_subject=SUBJECT)
        assert result["uid"]
    finally:
        journal.close()

    raw_directory = tmp_path / "raw-install"
    raw_directory.mkdir(mode=0o700)
    raw = S1InstallJournal(raw_directory, registered, items, str(uuid4()), pilot_target=target)
    raw_api = PilotCreateAPI(registered, target)
    try:
        with pytest.raises(ValueError, match="S1PilotAdmissionReceiptRequired"):
            create_next_pilot_object(raw_api, raw, raw.items[0], expected_subject=SUBJECT)
        assert raw_api.create_posts == []
        assert raw.c.execute("SELECT count(*) FROM events").fetchone() == (0,)
        # The legacy injected port remains explicitly non-live test plumbing.
        assert _create_next_pilot_object is not create_next_pilot_object
    finally:
        raw.close()


def test_admitted_create_rejects_subject_drift_before_api_contact(tmp_path):
    registered, target, items, options, _, _ = admitted(tmp_path)
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    journal = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=SUBJECT,
    )
    api = PilotCreateAPI(registered, target)
    try:
        with pytest.raises(ValueError, match="S1PilotAdmissionReceiptRequired"):
            create_next_pilot_object(
                api, journal, journal.items[0], expected_subject=SUBJECT + "-changed"
            )
        assert api.calls == []
        assert journal.c.execute("SELECT count(*) FROM events").fetchone() == (0,)
    finally:
        journal.close()
