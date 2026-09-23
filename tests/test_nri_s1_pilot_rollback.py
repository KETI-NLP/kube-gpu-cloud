"""Receipt-bound rollback runner advances one durable transition per call."""

import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock

import pytest
from gpu_platform_agent.nri_s1_pilot_delete_journal import DELETE_KINDS
from gpu_platform_agent.nri_s1_pilot_install import run_pilot_install_step
from gpu_platform_agent.nri_s1_pilot_rollback import (
    STATUS_CONTRACT,
    main,
    read_pilot_rollback_status,
    run_pilot_rollback_step,
)
from test_nri_s1_pilot_daemonset_cleanup import (
    DaemonSetCleanupAPI,
    host_fixture,
)
from test_nri_s1_pilot_install import setup as install_setup

ZERO = "0" * 64


class RollbackAPI(DaemonSetCleanupAPI):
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
    def __init__(self, api):
        self.api = api
        self.calls = []
        self.lock = Lock()

    def __call__(self, config):
        with self.lock:
            self.calls.append(config)
        return self.api


def setup(tmp_path):
    registered, target, _, options, directory, create_factory, create_kwargs = install_setup(
        tmp_path
    )
    for _ in range(8):
        report = run_pilot_install_step(
            options["registration_file"], options["target_file"], **create_kwargs
        )
        create_kwargs["expected_event_head"] = report["journal_event_head"]
    api = RollbackAPI(registered, target)
    api.conflicts = copy.deepcopy(create_factory.api.conflicts)
    api.create_posts = copy.deepcopy(create_factory.api.create_posts)
    factory = Factory(api)
    bound, reader, runtime, source_journal = host_fixture(tmp_path, registered, target)
    kwargs = {
        "ca_file": options["ca_file"],
        "token_file": options["token_file"],
        "observer_image": create_kwargs["observer_image"],
        "cpu_image": create_kwargs["cpu_image"],
        "expected_subject": create_kwargs["expected_subject"],
        "receipt_file": create_kwargs["receipt_file"],
        "journal_directory": str(directory),
        "expected_operation_index": -1,
        "expected_event_head": ZERO,
        "execute": True,
        "host_reader": reader,
        "transport_factory": factory,
    }
    return options, directory, api, factory, bound, runtime, source_journal, kwargs


def run(options, kwargs):
    return run_pilot_rollback_step(options["registration_file"], options["target_file"], **kwargs)


def status(options, kwargs):
    return read_pilot_rollback_status(
        options["registration_file"],
        options["target_file"],
        observer_image=kwargs["observer_image"],
        cpu_image=kwargs["cpu_image"],
        expected_subject=kwargs["expected_subject"],
        receipt_file=kwargs["receipt_file"],
        journal_directory=kwargs["journal_directory"],
    )


def advance(options, kwargs):
    before = status(options, kwargs)
    kwargs["expected_operation_index"] = before["expected_operation_index"]
    kwargs["expected_event_head"] = before["rollback_event_head"]
    return run(options, kwargs)


def test_sixteen_explicit_transitions_complete_uid_chain_only(tmp_path):
    options, _, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        reports = [advance(options, kwargs) for _ in range(16)]
        final = status(options, kwargs)
        assert [report["action"] for report in reports[:4]] == [
            "Delete",
            "VerifyJobChildren",
            "Delete",
            "VerifyDaemonSetHost",
        ]
        assert sum(report["actual_delete_issued"] for report in reports) == 8
        assert sum(report["durable_cleanup_evidence"] for report in reports) == 8
        assert reports[-1]["rollback_chain_complete"] is True
        assert reports[-1]["cleanup_complete"] is False
        assert reports[-1]["host_or_gpu_release_verified"] is False
        assert reports[-1]["unknown_reservation_or_credit_released"] is False
        assert final["contract"] == STATUS_CONTRACT
        assert final["status"] == "AlreadyComplete"
        assert final["rollback_chain_complete"] is True
        assert final["cleanup_complete"] is False
        assert len(api.delete_calls) == 8
        assert [report["kind"] for report in reports if report["actual_delete_issued"]] == list(
            DELETE_KINDS
        )
        calls = len(factory.calls)
        kwargs["expected_operation_index"] = final["expected_operation_index"]
        kwargs["expected_event_head"] = final["rollback_event_head"]
        kwargs["token_file"] = str(tmp_path / "missing-after-complete")
        complete = run(options, kwargs)
        assert complete["status"] == "AlreadyComplete"
        assert complete["kubernetes_contact"] is False
        assert len(factory.calls) == calls
    finally:
        bound.close()


def test_status_is_credential_free_read_only_and_reports_first_delete(tmp_path):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        before = {path.name: path.read_bytes() for path in directory.iterdir()}
        kwargs["ca_file"] = str(tmp_path / "missing-ca")
        kwargs["token_file"] = str(tmp_path / "missing-token")
        report = status(options, kwargs)
        after = {path.name: path.read_bytes() for path in directory.iterdir()}
        assert report["status"] == "Delete"
        assert report["expected_operation_index"] == -1
        assert report["rollback_event_head"] == ZERO
        assert report["next_operation"]["kind"] == "Job"
        assert report["actual_delete_issued"] is False
        assert report["kubernetes_contact"] is False
        assert before == after
        assert api.delete_calls == []
        assert factory.calls == []
    finally:
        bound.close()


@pytest.mark.parametrize("fault", ["operation", "head", "execute"])
def test_local_cas_and_action_failures_stop_before_transport(tmp_path, fault):
    options, directory, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        if fault == "operation":
            kwargs["expected_operation_index"] = 0
        elif fault == "head":
            kwargs["expected_event_head"] = "f" * 64
        else:
            kwargs["execute"] = False
        with pytest.raises(ValueError):
            run(options, kwargs)
        assert api.delete_calls == []
        assert factory.calls == []
        assert not any(path.name.startswith("s1-pilot-delete") for path in directory.iterdir())
    finally:
        bound.close()


def test_lost_delete_response_is_unknown_and_never_retried(tmp_path):
    options, _, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        api.delete_lost_response = True
        with pytest.raises(TimeoutError, match="outcome unknown"):
            run(options, kwargs)
        assert len(api.delete_calls) == 1
        calls = len(factory.calls)
        report = status(options, kwargs)
        assert report["status"] == "UnknownDeleteOutcome"
        assert report["unknown_delete_outcome"] is True
        kwargs["token_file"] = str(tmp_path / "missing-after-unknown")
        with pytest.raises(ValueError, match="S1PilotRollbackUnknownOutcome"):
            run(options, kwargs)
        assert len(api.delete_calls) == 1
        assert len(factory.calls) == calls
    finally:
        bound.close()


@pytest.mark.parametrize("_iteration", range(3))
def test_same_head_competitors_issue_only_one_delete(tmp_path, _iteration):
    options, _, api, _, bound, _, _, kwargs = setup(tmp_path)
    barrier = Barrier(2)

    def writer(_):
        barrier.wait()
        try:
            return run(options, kwargs)["status"]
        except (ValueError, KeyError) as error:
            return str(error)

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(writer, range(2)))
        assert results.count("DeletedOne") == 1
        assert len(api.delete_calls) == 1
    finally:
        bound.close()


def test_host_reader_is_required_before_transport_at_daemon_boundary(tmp_path):
    options, _, api, factory, bound, _, _, kwargs = setup(tmp_path)
    try:
        advance(options, kwargs)
        advance(options, kwargs)
        advance(options, kwargs)
        before = status(options, kwargs)
        assert before["status"] == "VerifyDaemonSetHost"
        kwargs["expected_operation_index"] = before["expected_operation_index"]
        kwargs["expected_event_head"] = before["rollback_event_head"]
        kwargs["host_reader"] = None
        calls = len(factory.calls)
        with pytest.raises(ValueError, match="S1PilotRollbackHostReaderRequired"):
            run(options, kwargs)
        assert len(factory.calls) == calls
        assert len(api.delete_calls) == 2
    finally:
        bound.close()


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


def test_cli_execute_requires_explicit_cluster_and_cas_inputs(capsys):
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
