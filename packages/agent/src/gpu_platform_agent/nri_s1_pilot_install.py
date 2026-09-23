"""Receipt-bound, one-object-at-a-time S1 pilot install CLI."""

import argparse
import json
import os
from pathlib import Path

from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_install_journal import CREATE_ORDER, _private_directory
from gpu_platform_agent.nri_s1_manifest import render_candidate
from gpu_platform_agent.nri_s1_pilot_admission import _private_json
from gpu_platform_agent.nri_s1_pilot_admission_receipt import (
    prepare_install_journal,
    read_admission_receipt,
)
from gpu_platform_agent.nri_s1_pilot_create import create_next_pilot_object
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig

CONTRACT = "gpu-platform-nri-s1-pilot-install-step/v1"
STATUS_CONTRACT = "gpu-platform-nri-s1-pilot-install-status/v1"


def _inputs(
    registration_file,
    target_file,
    *,
    observer_image,
    cpu_image,
):
    registered = _private_json(registration_file, 32768, "pilot registration")
    target = _private_json(target_file, 16384, "pilot target")
    registration(registered)
    items = render_candidate(
        registered,
        observer_image=observer_image,
        cpu_image=cpu_image,
        ca_sha256=target["ca_sha256"],
        pilot_target=target,
    )
    return registered, target, items


def _prepare(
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
    journal = prepare_install_journal(
        journal_directory,
        receipt_file,
        registered,
        target,
        items,
        expected_subject=expected_subject,
    )
    return registered, target, items, journal


def read_pilot_install_status(
    registration_file,
    target_file,
    *,
    observer_image,
    cpu_image,
    expected_subject,
    receipt_file,
    journal_directory,
):
    """Return only receipt-bound durable local state; never contact Kubernetes."""
    registered, target, items = _inputs(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
    )
    receipt, receipt_sha256 = read_admission_receipt(
        receipt_file,
        registered,
        target,
        items,
        expected_subject=expected_subject,
    )
    directory = Path(journal_directory)
    _private_directory(directory)
    try:
        os.lstat(directory / "s1-install.sqlite")
    except FileNotFoundError:
        row = sorted(
            items, key=lambda item: (CREATE_ORDER[item["kind"]], item["metadata"]["name"])
        )[0]
        return {
            "contract": STATUS_CONTRACT,
            "attempt_id": receipt["attempt_id"],
            "admission_receipt_sha256": receipt_sha256,
            "manifest_digest": receipt["report"]["manifest_digest"],
            "status": "NotStarted",
            "journal_event_head": "0" * 64,
            "created": [],
            "created_responses": 0,
            "next_object": {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
            },
            "unknown_request_outcome": False,
            "next_step_locally_ready": True,
            "actual_create_issued": False,
            "current_transport_scope_verified": False,
            "host_or_gpu_state_verified": False,
            "central_accounting_touched": False,
            "install_accepted": False,
            "rollback_authorized": False,
        }
    journal = prepare_install_journal(
        directory,
        receipt_file,
        registered,
        target,
        items,
        expected_subject=expected_subject,
        read_only=True,
    )
    try:
        durable = journal.durable_status()
        created = durable["created"]
        if durable["unknown_request_outcome"]:
            status = "UnknownRequestOutcome"
            next_object = None
        elif len(created) == len(journal.items):
            status = "AlreadyComplete"
            next_object = None
        else:
            status = "Ready"
            row = journal.items[len(created)]
            next_object = {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
            }
        return {
            "contract": STATUS_CONTRACT,
            "attempt_id": journal.header["attempt_id"],
            "admission_receipt_sha256": journal.header["admission_receipt_sha256"],
            "manifest_digest": journal.header["manifest_digest"],
            "status": status,
            "journal_event_head": durable["event_head"],
            "created": created,
            "created_responses": durable["created_responses"],
            "next_object": next_object,
            "unknown_request_outcome": durable["unknown_request_outcome"],
            "next_step_locally_ready": status == "Ready",
            "actual_create_issued": False,
            "current_transport_scope_verified": False,
            "host_or_gpu_state_verified": False,
            "central_accounting_touched": False,
            "install_accepted": False,
            "rollback_authorized": False,
        }
    finally:
        journal.close()


def run_pilot_install_step(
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
    expected_event_head,
    execute,
    transport_factory=PilotKubernetesHTTPS,
):
    """Create at most the next object after durable receipt and journal checks."""
    check(execute is True, "S1PilotInstallExplicitExecuteRequired")
    registered, target, _, journal = _prepare(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
        expected_subject=expected_subject,
        receipt_file=receipt_file,
        journal_directory=journal_directory,
    )
    try:
        before = journal.durable_status()
        check(not before["unknown_request_outcome"], "S1PilotInstallUnknownOutcome")
        check(
            type(expected_event_head) is str
            and len(expected_event_head) == 64
            and all(value in "0123456789abcdef" for value in expected_event_head),
            "S1PilotInstallExpectedHeadInvalid",
        )
        check(before["event_head"] == expected_event_head, "S1PilotInstallHeadChanged")
        created = before["created"]
        receipt_sha256 = journal.header["admission_receipt_sha256"]
        if len(created) == len(journal.items):
            return {
                "contract": CONTRACT,
                "attempt_id": journal.header["attempt_id"],
                "admission_receipt_sha256": receipt_sha256,
                "manifest_digest": journal.header["manifest_digest"],
                "status": "AlreadyComplete",
                "created_responses": len(created),
                "journal_event_head": before["event_head"],
                "actual_create_issued": False,
                "create_sequence_complete": True,
                "status_is_durable_journal_only": True,
                "host_or_gpu_state_verified": False,
                "central_accounting_touched": False,
                "install_accepted": False,
                "rollback_authorized": False,
            }
        row = journal.items[len(created)]
        config = PilotTLSConfig(target, ca_file=ca_file, token_file=token_file)
        transport = transport_factory(config)
        scope = transport.verify_scope(registered)
        check(
            type(scope) is dict
            and scope.get("transport_scope_verified") is True
            and scope.get("install_authorized") is False,
            "S1PilotInstallTransportReportInvalid",
        )
        result = create_next_pilot_object(
            transport,
            journal,
            row,
            expected_subject=expected_subject,
        )
        after = journal.durable_status()
        complete = after["created_responses"] == len(journal.items)
        return {
            "contract": CONTRACT,
            "attempt_id": journal.header["attempt_id"],
            "admission_receipt_sha256": receipt_sha256,
            "manifest_digest": journal.header["manifest_digest"],
            "status": "CreatedOne",
            "step": after["created_responses"],
            "object": {
                key: result[key]
                for key in (
                    "kind",
                    "namespace",
                    "name",
                    "uid",
                    "current_get_matched",
                    "identity_postchecked",
                )
            },
            "created_responses": after["created_responses"],
            "journal_event_head": after["event_head"],
            "current_transport_scope_verified": True,
            "current_subject_and_access_verified": True,
            "actual_create_issued": True,
            "generated_uid_recorded": True,
            "create_sequence_complete": complete,
            "host_or_gpu_state_verified": False,
            "central_accounting_touched": False,
            "install_accepted": False,
            "rollback_authorized": False,
        }
    finally:
        journal.close()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create at most one next S1 pilot object from a durable admission receipt"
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
    parser.add_argument("--expected-event-head")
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
        report = read_pilot_install_status(
            args.registration_file,
            args.target_file,
            **common,
        )
    else:
        if not args.ca_file or not args.token_file or not args.expected_event_head:
            parser.error("--execute requires --ca-file, --token-file and --expected-event-head")
        report = run_pilot_install_step(
            args.registration_file,
            args.target_file,
            ca_file=args.ca_file,
            token_file=args.token_file,
            expected_event_head=args.expected_event_head,
            execute=args.execute,
            **common,
        )
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
