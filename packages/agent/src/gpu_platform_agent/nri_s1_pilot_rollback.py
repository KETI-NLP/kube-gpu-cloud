"""Receipt-bound, one-durable-transition-at-a-time S1 pilot rollback CLI."""

import argparse
import json
import os
from pathlib import Path

from gpu_platform_evidence.observation import check

from gpu_platform_agent.node_runtime import CrictlReader
from gpu_platform_agent.nri_canary import current_boot_id
from gpu_platform_agent.nri_s1_install_journal import ZERO
from gpu_platform_agent.nri_s1_pilot_admission_receipt import prepare_install_journal
from gpu_platform_agent.nri_s1_pilot_daemonset_cleanup import (
    S1HostCleanupReader,
    verify_daemonset_cleanup,
)
from gpu_platform_agent.nri_s1_pilot_delete import delete_next_pilot_object
from gpu_platform_agent.nri_s1_pilot_delete_journal import (
    DELETE_KINDS,
    S1PilotDeleteJournal,
)
from gpu_platform_agent.nri_s1_pilot_install import _inputs
from gpu_platform_agent.nri_s1_pilot_job_cleanup import verify_job_child_cleanup
from gpu_platform_agent.nri_s1_pilot_object_cleanup import verify_object_absence
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig

CONTRACT = "gpu-platform-nri-s1-pilot-rollback-step/v1"
STATUS_CONTRACT = "gpu-platform-nri-s1-pilot-rollback-status/v1"


def _delete_path(directory, index):
    return Path(directory) / (
        "s1-pilot-delete.sqlite" if index == 0 else f"s1-pilot-delete-{index + 1}.sqlite"
    )


def _open_install(
    registration_file,
    target_file,
    *,
    observer_image,
    cpu_image,
    expected_subject,
    receipt_file,
    journal_directory,
):
    registered, target, items = _inputs(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
    )
    install = prepare_install_journal(
        journal_directory,
        receipt_file,
        registered,
        target,
        items,
        expected_subject=expected_subject,
        read_only=True,
    )
    progress = install.durable_status()
    check(
        progress["created_responses"] == 8 and not progress["unknown_request_outcome"],
        "S1PilotRollbackInstallIncomplete",
    )
    return registered, target, install


def _existing_count(directory):
    exists = []
    for index in range(len(DELETE_KINDS)):
        try:
            os.lstat(_delete_path(directory, index))
        except FileNotFoundError:
            exists.append(False)
        else:
            exists.append(True)
    count = 0
    while count < len(exists) and exists[count]:
        count += 1
    check(not any(exists[count:]), "S1PilotRollbackJournalGap")
    return count


def _open_existing_chain(install, count):
    journals = []
    predecessor = None
    try:
        for index in range(count):
            current = S1PilotDeleteJournal(
                install,
                operation_index=index,
                predecessor=predecessor,
                read_only=True,
            )
            journals.append(current)
            predecessor = current
        return journals
    except BaseException:
        for journal in reversed(journals):
            journal.close()
        raise


def _next_action(journals):
    if not journals:
        return "Delete", 0, ZERO
    current = journals[-1]
    state = current.snapshot()
    if state["unknown_delete_outcome"]:
        return "UnknownDeleteOutcome", current.operation_index, state["event_head"]
    if not state["intent_durable"]:
        return "Delete", current.operation_index, state["event_head"]
    if not state["reply_durable"]:
        return "UnknownDeleteOutcome", current.operation_index, state["event_head"]
    if not state["cleanup_evidence_verified"]:
        action = (
            "VerifyJobChildren"
            if current.operation_index == 0
            else "VerifyDaemonSetHost"
            if current.operation_index == 1
            else "VerifyObjectAbsence"
        )
        return action, current.operation_index, state["event_head"]
    if current.operation_index == len(DELETE_KINDS) - 1:
        return "AlreadyComplete", current.operation_index, state["event_head"]
    return "Delete", current.operation_index + 1, state["event_head"]


def _status_report(install, journals):
    action, operation_index, head = _next_action(journals)
    operation = None
    if action == "Delete" and operation_index == len(journals):
        operation = install.rollback_review()["proposed_uid_precondition_deletes"][operation_index]
    elif journals:
        operation = journals[-1].operation
    current_index = None if not journals else journals[-1].operation_index
    return {
        "contract": STATUS_CONTRACT,
        "attempt_id": install.header["attempt_id"],
        "admission_receipt_sha256": install.header["admission_receipt_sha256"],
        "manifest_digest": install.header["manifest_digest"],
        "status": action,
        "current_operation_index": current_index,
        "expected_operation_index": -1 if current_index is None else current_index,
        "rollback_event_head": head,
        "next_operation_index": operation_index if action != "AlreadyComplete" else None,
        "next_operation": (
            None
            if operation is None
            else {
                "action": action,
                "kind": operation["kind"],
                "namespace": operation["namespace"],
                "name": operation["name"],
                "uid_precondition": operation["body"]["preconditions"]["uid"],
            }
        ),
        "unknown_delete_outcome": action == "UnknownDeleteOutcome",
        "rollback_chain_complete": action == "AlreadyComplete",
        "actual_delete_issued": False,
        "kubernetes_contact": False,
        "host_or_gpu_release_verified": False,
        "cleanup_complete": False,
        "central_accounting_touched": False,
        "unknown_reservation_or_credit_released": False,
    }


def read_pilot_rollback_status(
    registration_file,
    target_file,
    *,
    observer_image,
    cpu_image,
    expected_subject,
    receipt_file,
    journal_directory,
):
    """Read only the complete install and existing rollback hash chains."""
    _, _, install = _open_install(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
        expected_subject=expected_subject,
        receipt_file=receipt_file,
        journal_directory=journal_directory,
    )
    journals = []
    try:
        journals = _open_existing_chain(install, _existing_count(journal_directory))
        return _status_report(install, journals)
    finally:
        for journal in reversed(journals):
            journal.close()
        install.close()


def _mutable_current(install, journals, operation_index):
    if journals and journals[-1].operation_index == operation_index:
        old = journals.pop()
        predecessor = journals[-1] if journals else None
        old.close()
    else:
        predecessor = journals[-1] if journals else None
    current = S1PilotDeleteJournal(
        install,
        operation_index=operation_index,
        predecessor=predecessor,
    )
    journals.append(current)
    return current


def run_pilot_rollback_step(
    registration_file,
    target_file,
    *,
    ca_file,
    token_file,
    observer_image,
    cpu_image,
    expected_subject,
    receipt_file,
    journal_directory,
    expected_operation_index,
    expected_event_head,
    execute,
    host_reader=None,
    transport_factory=PilotKubernetesHTTPS,
):
    """Perform exactly one DELETE or one cleanup-evidence transition."""
    check(execute is True, "S1PilotRollbackExplicitExecuteRequired")
    registered, target, install = _open_install(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
        expected_subject=expected_subject,
        receipt_file=receipt_file,
        journal_directory=journal_directory,
    )
    journals = []
    try:
        journals = _open_existing_chain(install, _existing_count(journal_directory))
        before = _status_report(install, journals)
        check(not before["unknown_delete_outcome"], "S1PilotRollbackUnknownOutcome")
        check(
            type(expected_operation_index) is int
            and expected_operation_index == before["expected_operation_index"],
            "S1PilotRollbackOperationChanged",
        )
        check(
            type(expected_event_head) is str
            and len(expected_event_head) == 64
            and all(value in "0123456789abcdef" for value in expected_event_head),
            "S1PilotRollbackExpectedHeadInvalid",
        )
        check(
            expected_event_head == before["rollback_event_head"],
            "S1PilotRollbackHeadChanged",
        )
        action = before["status"]
        if action == "AlreadyComplete":
            return {**before, "contract": CONTRACT, "status": "AlreadyComplete"}
        if action == "VerifyDaemonSetHost" or (
            action == "Delete" and before["next_operation_index"] == 2
        ):
            check(host_reader is not None, "S1PilotRollbackHostReaderRequired")
        operation_index = before["next_operation_index"]
        check(type(operation_index) is int, "S1PilotRollbackSequenceInvalid")
        current = _mutable_current(install, journals, operation_index)
        config = PilotTLSConfig(target, ca_file=ca_file, token_file=token_file)
        transport = transport_factory(config)
        scope = transport.verify_scope(registered)
        check(
            type(scope) is dict
            and scope.get("transport_scope_verified") is True
            and scope.get("install_authorized") is False,
            "S1PilotRollbackTransportReportInvalid",
        )
        if action == "Delete":
            result = delete_next_pilot_object(
                transport,
                current,
                expected_subject=expected_subject,
                host=host_reader,
            )
            result_action = "DeletedOne"
            actual_delete = True
        elif action == "VerifyJobChildren":
            result = verify_job_child_cleanup(transport, current)
            result_action = "EvidenceRecorded"
            actual_delete = False
        elif action == "VerifyDaemonSetHost":
            result = verify_daemonset_cleanup(transport, host_reader, current)
            result_action = "EvidenceRecorded"
            actual_delete = False
        else:
            check(action == "VerifyObjectAbsence", "S1PilotRollbackSequenceInvalid")
            result = verify_object_absence(transport, current)
            result_action = "EvidenceRecorded"
            actual_delete = False
        after = current.snapshot()
        return {
            "contract": CONTRACT,
            "attempt_id": install.header["attempt_id"],
            "admission_receipt_sha256": install.header["admission_receipt_sha256"],
            "manifest_digest": install.header["manifest_digest"],
            "status": result_action,
            "action": action,
            "operation_index": operation_index,
            "kind": current.operation["kind"],
            "namespace": current.operation["namespace"],
            "name": current.operation["name"],
            "uid_precondition": current.operation["body"]["preconditions"]["uid"],
            "rollback_event_head": after["event_head"],
            "actual_delete_issued": actual_delete,
            "durable_reply": after["reply_durable"],
            "durable_cleanup_evidence": after["cleanup_evidence_verified"],
            "rollback_chain_complete": after["rollback_chain_complete"],
            "result": result,
            "host_or_gpu_release_verified": False,
            "cleanup_complete": False,
            "central_accounting_touched": False,
            "unknown_reservation_or_credit_released": False,
        }
    finally:
        for journal in reversed(journals):
            journal.close()
        install.close()


def _host_reader(args):
    values = (
        args.crictl,
        args.cri_endpoint,
        args.runtime_socket,
        args.source_journal_root,
        args.expected_host_uid,
    )
    if all(value is None for value in values):
        return None
    if any(value is None for value in values):
        raise ValueError("all explicit host reader inputs are required together")
    return S1HostCleanupReader(
        CrictlReader(args.crictl, args.cri_endpoint),
        socket_path=args.runtime_socket,
        journal_root=args.source_journal_root,
        expected_uid=args.expected_host_uid,
        boot_reader=current_boot_id,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Perform at most one durable S1 pilot rollback transition"
    )
    for name in (
        "registration-file",
        "target-file",
        "observer-image",
        "cpu-image",
        "expected-subject",
        "receipt-file",
        "journal-directory",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--ca-file")
    parser.add_argument("--token-file")
    parser.add_argument("--expected-operation-index", type=int)
    parser.add_argument("--expected-event-head")
    parser.add_argument("--crictl")
    parser.add_argument("--cri-endpoint")
    parser.add_argument("--runtime-socket")
    parser.add_argument("--source-journal-root")
    parser.add_argument("--expected-host-uid", type=int)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--execute", action="store_true")
    action.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    common = {
        "observer_image": args.observer_image,
        "cpu_image": args.cpu_image,
        "expected_subject": args.expected_subject,
        "receipt_file": args.receipt_file,
        "journal_directory": args.journal_directory,
    }
    if args.status:
        report = read_pilot_rollback_status(
            args.registration_file,
            args.target_file,
            **common,
        )
    else:
        if (
            not args.ca_file
            or not args.token_file
            or args.expected_operation_index is None
            or not args.expected_event_head
        ):
            parser.error(
                "--execute requires --ca-file, --token-file, --expected-operation-index "
                "and --expected-event-head"
            )
        report = run_pilot_rollback_step(
            args.registration_file,
            args.target_file,
            ca_file=args.ca_file,
            token_file=args.token_file,
            expected_operation_index=args.expected_operation_index,
            expected_event_head=args.expected_event_head,
            execute=args.execute,
            host_reader=_host_reader(args),
            **common,
        )
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
