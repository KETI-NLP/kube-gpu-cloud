"""Explicit S1 pilot scope, eight server dry-runs, and durable receipt CLI."""

import argparse
import json
from pathlib import Path

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_canary import _owner_file
from gpu_platform_agent.nri_s1_dryrun import verify_pilot_admission
from gpu_platform_agent.nri_s1_manifest import render_candidate
from gpu_platform_agent.nri_s1_pilot_admission_receipt import (
    preflight_admission_receipt_path,
    write_admission_receipt,
)
from gpu_platform_agent.nri_s1_pilot_transport import PilotKubernetesHTTPS, PilotTLSConfig
from gpu_platform_agent.strict_json import decode_json

CONTRACT = "gpu-platform-nri-s1-pilot-admission/v1"


def _private_json(path, limit, label):
    return decode_json(_owner_file(Path(path), limit), label)


def run_pilot_admission(
    registration_file,
    target_file,
    *,
    ca_file,
    token_file,
    observer_image,
    cpu_image,
    expected_subject,
    attempt_id,
    receipt_file,
    transport_factory=PilotKubernetesHTTPS,
):
    """Verify admission and persist only its receipt, never Kubernetes objects."""
    registered = _private_json(registration_file, 32768, "pilot registration")
    target = _private_json(target_file, 16384, "pilot target")
    registration(registered)
    check(
        type(expected_subject) is str
        and 0 < len(expected_subject) <= 256
        and expected_subject.strip() == expected_subject,
        "S1PilotDryRunSubjectInvalid",
    )
    config = PilotTLSConfig(target, ca_file=ca_file, token_file=token_file)
    items = render_candidate(
        registered,
        observer_image=observer_image,
        cpu_image=cpu_image,
        ca_sha256=target["ca_sha256"],
        pilot_target=target,
    )
    preflight_admission_receipt_path(receipt_file)
    transport = transport_factory(config)
    scope = transport.verify_scope(registered)
    check(
        type(scope) is dict
        and scope.get("transport_scope_verified") is True
        and scope.get("install_authorized") is False,
        "S1PilotTransportReportInvalid",
    )
    admission = verify_pilot_admission(
        transport,
        registered,
        items,
        target,
        expected_subject=expected_subject,
    )
    check(
        admission.get("all_eight_individual_dry_runs_passed") is True
        and admission.get("credential_subject_verified") is True
        and admission.get("current_create_access_verified") is True
        and admission.get("actual_create_issued") is False
        and admission.get("install_authorized") is False,
        "S1PilotAdmissionReportInvalid",
    )
    report = {
        "contract": CONTRACT,
        "registration_digest": digest(registered),
        "target_digest": digest(target),
        "manifest_digest": admission["manifest_digest"],
        "expected_subject": expected_subject,
        "transport": scope,
        "admission": admission,
        "dry_run_request_count": len(admission["individual_dry_runs_passed"]),
        "actual_create_issued": False,
        "generated_uids_recorded": False,
        "host_or_gpu_state_verified": False,
        "central_accounting_touched": False,
        "install_authorized": False,
    }
    _, receipt_sha256 = write_admission_receipt(
        receipt_file,
        report,
        registered,
        target,
        items,
        attempt_id,
        expected_subject,
    )
    return {
        **report,
        "admission_receipt": {
            "contract": "gpu-platform-nri-s1-pilot-admission-receipt/v1",
            "sha256": receipt_sha256,
            "durable": True,
            "install_authorized": False,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verify one pinned S1 pilot scope and eight server dry-runs"
    )
    for name in (
        "registration-file",
        "target-file",
        "ca-file",
        "token-file",
        "observer-image",
        "cpu-image",
        "expected-subject",
        "attempt-id",
        "receipt-file",
    ):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    report = run_pilot_admission(
        args.registration_file,
        args.target_file,
        ca_file=args.ca_file,
        token_file=args.token_file,
        observer_image=args.observer_image,
        cpu_image=args.cpu_image,
        expected_subject=args.expected_subject,
        attempt_id=args.attempt_id,
        receipt_file=args.receipt_file,
    )
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
