"""Receipt-bound pilot install runner creates at most one object per call."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_dryrun import PILOT_ORDER, verify_pilot_admission
from gpu_platform_agent.nri_s1_manifest import render_candidate
from gpu_platform_agent.nri_s1_pilot_admission_receipt import (
    prepare_install_journal,
    write_admission_receipt,
)
from gpu_platform_agent.nri_s1_pilot_install import (
    CONTRACT,
    STATUS_CONTRACT,
    main,
    read_pilot_install_status,
    run_pilot_install_step,
)
from gpu_platform_agent.nri_s1_pilot_transport import PilotTLSConfig
from gpu_platform_agent.nri_s1_preflight import _object_path
from gpu_platform_evidence import canonical, digest
from test_nri_s1_dryrun import AuthorizedPilotDryRunAPI
from test_nri_s1_pilot_admission import SUBJECT
from test_nri_s1_pilot_admission_receipt import admitted
from test_nri_s1_pilot_create import PilotCreateAPI
from test_nri_s1_pilot_transport import transport_fixture
from test_nri_s1_review import CPU_IMAGE, IMAGE

ZERO = "0" * 64


class InstallAPI(PilotCreateAPI):
    def __init__(self, registered, target):
        super().__init__(registered, target)
        self.scope_reports = 0

    def verify_scope(self, registered):
        assert registered["registration"]["scope"]["cluster_uid"] == self.cluster["metadata"]["uid"]
        self.scope_reports += 1
        self.scope_verified = True
        return {
            "transport_scope_verified": True,
            "exact_identity_snapshot": True,
            "install_authorized": False,
        }


class Factory:
    def __init__(self, registered, target):
        self.api = InstallAPI(registered, target)
        self.calls = []
        self.lock = Lock()

    def __call__(self, config):
        assert isinstance(config, PilotTLSConfig)
        with self.lock:
            self.calls.append(config)
        return self.api


def setup(tmp_path):
    registered, target, items, options, _, _ = admitted(tmp_path)
    options = {
        **options,
        "registration_file": str(tmp_path / "registration.json"),
        "target_file": str(tmp_path / "target.json"),
    }
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    factory = Factory(registered, target)
    kwargs = {
        "ca_file": options["ca_file"],
        "token_file": options["token_file"],
        "observer_image": options["observer_image"],
        "cpu_image": options["cpu_image"],
        "expected_subject": SUBJECT,
        "receipt_file": options["receipt_file"],
        "journal_directory": str(directory),
        "expected_event_head": ZERO,
        "execute": True,
        "transport_factory": factory,
    }
    return registered, target, items, options, directory, factory, kwargs


def run(options, kwargs):
    return run_pilot_install_step(options["registration_file"], options["target_file"], **kwargs)


def status(options, kwargs):
    return read_pilot_install_status(
        options["registration_file"],
        options["target_file"],
        observer_image=kwargs["observer_image"],
        cpu_image=kwargs["cpu_image"],
        expected_subject=kwargs["expected_subject"],
        receipt_file=kwargs["receipt_file"],
        journal_directory=kwargs["journal_directory"],
    )


def test_each_restart_creates_exactly_the_next_object(tmp_path):
    _, _, _, options, _, factory, kwargs = setup(tmp_path)
    first = run(options, kwargs)
    kwargs["expected_event_head"] = first["journal_event_head"]
    second = run(options, kwargs)
    assert first["contract"] == CONTRACT
    assert first["status"] == second["status"] == "CreatedOne"
    assert first["step"] == 1 and second["step"] == 2
    assert first["created_responses"] == 1 and second["created_responses"] == 2
    assert first["object"]["uid"] != second["object"]["uid"]
    assert first["actual_create_issued"] is True
    assert first["install_accepted"] is False
    assert second["create_sequence_complete"] is False
    assert len(factory.api.create_posts) == 2
    assert len(factory.calls) == 2


def test_eight_calls_complete_and_ninth_never_contacts_transport(tmp_path):
    _, _, _, options, _, factory, kwargs = setup(tmp_path)
    reports = []
    for _ in range(8):
        report = run(options, kwargs)
        reports.append(report)
        kwargs["expected_event_head"] = report["journal_event_head"]
    assert [row["step"] for row in reports] == list(range(1, 9))
    assert reports[-1]["create_sequence_complete"] is True
    assert reports[-1]["install_accepted"] is False
    assert len(factory.api.create_posts) == 8
    calls = len(factory.calls)
    kwargs["token_file"] = str(tmp_path / "missing-after-complete-token")
    complete = run(options, kwargs)
    assert complete["status"] == "AlreadyComplete"
    assert complete["actual_create_issued"] is False
    assert complete["status_is_durable_journal_only"] is True
    assert complete["created_responses"] == 8
    assert complete["install_accepted"] is False
    assert len(factory.calls) == calls
    assert len(factory.api.create_posts) == 8


def test_lost_response_retains_unknown_and_restart_never_reposts(tmp_path):
    _, _, _, options, _, factory, kwargs = setup(tmp_path)
    factory.api.lost_response = True
    with pytest.raises(TimeoutError, match="outcome unknown"):
        run(options, kwargs)
    assert len(factory.api.create_posts) == 1
    calls = len(factory.calls)
    factory.api.lost_response = False
    kwargs["token_file"] = str(tmp_path / "missing-after-unknown-token")
    retained = status(options, kwargs)
    assert retained["contract"] == STATUS_CONTRACT
    assert retained["status"] == "UnknownRequestOutcome"
    assert retained["unknown_request_outcome"] is True
    assert retained["actual_create_issued"] is False
    assert retained["current_transport_scope_verified"] is False
    with pytest.raises(ValueError, match="S1PilotInstallUnknownOutcome"):
        run(options, kwargs)
    assert len(factory.calls) == calls
    assert len(factory.api.create_posts) == 1


@pytest.mark.parametrize("fault", ["receipt", "subject", "registration", "head", "execute"])
def test_local_binding_failures_stop_before_transport_or_create(tmp_path, fault):
    registered, target, items, options, directory, factory, kwargs = setup(tmp_path)
    if fault == "receipt":
        receipt = tmp_path / "admission-receipt.json"
        receipt.chmod(0o700)
    elif fault == "subject":
        kwargs["expected_subject"] = SUBJECT + "-changed"
    elif fault == "registration":
        body = copy.deepcopy(registered)
        body["pod_uids"] = []
        path = tmp_path / "changed-registration.json"
        path.write_text(json.dumps(body))
        path.chmod(0o600)
        options["registration_file"] = str(path)
    elif fault == "head":
        kwargs["expected_event_head"] = "f" * 64
    else:
        kwargs["execute"] = False
    with pytest.raises(ValueError):
        run(options, kwargs)
    assert factory.calls == []
    assert factory.api.create_posts == []
    if fault == "head":
        journal = prepare_install_journal(
            directory,
            options["receipt_file"],
            registered,
            target,
            items,
            expected_subject=SUBJECT,
        )
        assert journal.c.execute("SELECT count(*) FROM events").fetchone() == (0,)
        journal.close()
    else:
        assert list(directory.iterdir()) == []


@pytest.mark.parametrize("fault", ["scope", "subject", "access", "collision"])
def test_current_remote_failures_leave_empty_journal_without_create(tmp_path, fault):
    registered, target, items, options, directory, factory, kwargs = setup(tmp_path)
    if fault == "scope":

        def fail_scope(_registered):
            raise ValueError("scope changed")

        factory.api.verify_scope = fail_scope
    elif fault == "subject":
        factory.api.subject = "different"
    elif fault == "access":
        factory.api.allow = False
    else:
        row = sorted(items, key=lambda item: PILOT_ORDER[item["kind"]])[0]
        conflict = copy.deepcopy(row)
        conflict["metadata"]["uid"] = str(uuid4())
        factory.api.conflicts[_object_path(row)] = conflict
    with pytest.raises(ValueError):
        run(options, kwargs)
    assert factory.api.create_posts == []
    journal = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=kwargs["expected_subject"],
    )
    assert journal.snapshot()["created_responses"] == 0
    assert journal.c.execute("SELECT count(*) FROM events").fetchone() == (0,)
    journal.close()


@pytest.mark.parametrize("_iteration", range(3))
def test_two_process_like_runners_commit_only_one_create(tmp_path, _iteration):
    registered, target, items, options, directory, factory, kwargs = setup(tmp_path)
    seed = prepare_install_journal(
        directory,
        options["receipt_file"],
        registered,
        target,
        items,
        expected_subject=SUBJECT,
    )
    seed.close()
    barrier = Barrier(2)

    def writer(_):
        barrier.wait()
        try:
            return run(options, kwargs)["status"]
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(writer, range(2)))
    assert results.count("CreatedOne") == 1
    assert len(factory.api.create_posts) == 1


def test_cli_requires_explicit_action_before_opening_inputs(capsys):
    arguments = []
    for name in (
        "registration-file",
        "target-file",
        "observer-image",
        "cpu-image",
        "expected-subject",
        "receipt-file",
        "journal-directory",
    ):
        arguments.extend(("--" + name, "must-not-be-opened"))
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2
    assert "one of the arguments --execute --status is required" in capsys.readouterr().err


def test_cli_status_does_not_require_or_open_cluster_credentials(tmp_path, capsys):
    _, _, _, options, _, factory, kwargs = setup(tmp_path)
    main(
        [
            "--registration-file",
            options["registration_file"],
            "--target-file",
            options["target_file"],
            "--observer-image",
            kwargs["observer_image"],
            "--cpu-image",
            kwargs["cpu_image"],
            "--expected-subject",
            kwargs["expected_subject"],
            "--receipt-file",
            kwargs["receipt_file"],
            "--journal-directory",
            kwargs["journal_directory"],
            "--status",
        ]
    )
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "NotStarted"
    assert report["journal_event_head"] == ZERO
    assert report["next_step_locally_ready"] is True
    assert factory.calls == []
    assert list((tmp_path / "install").iterdir()) == []


def test_cli_execute_requires_all_explicit_cluster_inputs(capsys):
    arguments = []
    for name in (
        "registration-file",
        "target-file",
        "observer-image",
        "cpu-image",
        "expected-subject",
        "receipt-file",
        "journal-directory",
    ):
        arguments.extend(("--" + name, "must-not-be-opened"))
    arguments.append("--execute")
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2
    assert "--execute requires" in capsys.readouterr().err


def test_receipt_runner_uses_pinned_https_transport_for_one_real_create(tmp_path):
    registered, target, items, ca, token, transport, opener = transport_fixture(
        tmp_path, PilotCreateAPI
    )
    items = render_candidate(
        registered,
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        ca_sha256=target["ca_sha256"],
        pilot_target=target,
    )
    admission_api = AuthorizedPilotDryRunAPI(registered, target)
    admission = verify_pilot_admission(
        admission_api,
        registered,
        items,
        target,
        expected_subject=SUBJECT,
    )
    report = {
        "contract": "gpu-platform-nri-s1-pilot-admission/v1",
        "registration_digest": digest(registered),
        "target_digest": digest(target),
        "manifest_digest": admission["manifest_digest"],
        "expected_subject": SUBJECT,
        "transport": {"transport_scope_verified": True, "install_authorized": False},
        "admission": admission,
        "dry_run_request_count": 8,
        "actual_create_issued": False,
        "generated_uids_recorded": False,
        "host_or_gpu_state_verified": False,
        "central_accounting_touched": False,
        "install_authorized": False,
    }
    source = tmp_path / "live-registration.json"
    target_file = tmp_path / "live-target.json"
    source.write_bytes(canonical(registered))
    target_file.write_bytes(canonical(target))
    source.chmod(0o600)
    target_file.chmod(0o600)
    receipt = tmp_path / "live-admission-receipt.json"
    write_admission_receipt(
        receipt,
        report,
        registered,
        target,
        items,
        str(uuid4()),
        SUBJECT,
    )
    directory = tmp_path / "live-install"
    directory.mkdir(mode=0o700)
    result = run_pilot_install_step(
        str(source),
        str(target_file),
        ca_file=str(ca),
        token_file=str(token),
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        expected_subject=SUBJECT,
        receipt_file=str(receipt),
        journal_directory=str(directory),
        expected_event_head=ZERO,
        execute=True,
        transport_factory=lambda config: transport,
    )
    assert result["status"] == "CreatedOne"
    assert result["current_transport_scope_verified"] is True
    assert result["object"]["uid"]
    assert len([path for method, path in opener.calls if method == "POST" and "?" not in path]) == 3
