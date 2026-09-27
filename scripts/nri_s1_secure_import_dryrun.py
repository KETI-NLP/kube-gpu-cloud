"""Journal four pinned secure-import server dry-runs without persisting response secrets."""

import argparse
import copy
import json
import os
import stat
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.nri_s1_dryrun import DRY_RUN_QUERY  # noqa: E402
from gpu_platform_agent.nri_s1_pilot_transport import (  # noqa: E402
    PilotKubernetesHTTPS,
    PilotTLSConfig,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.nri_s1_secure_import_lifecycle import (  # noqa: E402
    _authority,
    _get_optional,
    _path,
    _target_snapshot,
    verify_transport_target,
)
from scripts.render_nri_s1_secure_import import (  # noqa: E402
    load_target,
    validate_plan,
)
from scripts.render_nri_s1_secure_import import (
    verify_directory as verify_plan_directory,
)
from scripts.verify_nri_s1_node_import import _contains_expected  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-secure-import-dryrun/v1"
ZERO = "0" * 64
PLAN_FILES = ("01-ca.json", "02-secret.json", "03-network-policy.json", "04-pod.json")
KINDS = ("ConfigMap", "Secret", "NetworkPolicy", "Pod")
MAX_EVENT_BYTES = 64 * 1024


def _uuid(value, code):
    check(type(value) is str, code)
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError(code) from error
    check(str(parsed) == value, code)
    return value


def _subject(value):
    check(
        type(value) is str
        and 0 < len(value) <= 256
        and value.strip() == value
        and all(32 < ord(character) < 127 for character in value),
        "SecureImportDryRunSubjectInvalid",
    )
    return value


def _is_digest(value):
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _event_names():
    names = ["01-prepared.json", "02-target-verified.json"]
    sequence = 3
    for index in range(4):
        names.append(f"{sequence:02d}-intent-{index}.json")
        sequence += 1
        names.append(f"{sequence:02d}-accepted-{index}.json")
        sequence += 1
    names.append(f"{sequence:02d}-complete.json")
    return tuple(names)


EVENT_NAMES = _event_names()


def _new_directory(path):
    path = Path(path)
    check(
        path.is_absolute() and ".." not in path.parts,
        "SecureImportDryRunOutputInvalid",
    )
    try:
        os.lstat(path)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("SecureImportDryRunOutputExists")
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        raise ValueError("SecureImportDryRunOutputExists") from None
    except OSError as error:
        raise ValueError("SecureImportDryRunOutputInvalid") from error
    info = os.lstat(path)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "SecureImportDryRunOutputInvalid",
    )
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return path


def _private_directory(path):
    path = Path(path)
    try:
        info = os.lstat(path)
        names = sorted(row.name for row in path.iterdir())
    except OSError as error:
        raise ValueError("SecureImportDryRunDirectoryInvalid") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
        and names == list(EVENT_NAMES[: len(names)]),
        "SecureImportDryRunDirectoryInvalid",
    )
    return path, names


def _write_event(directory, name, event):
    raw = canonical(event) + b"\n"
    try:
        descriptor = os.open(
            directory / name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("SecureImportDryRunEventWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "SecureImportDryRunEventWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return digest(event)


def _load_plan(plan_directory, target_file, *, now=None, require_current=True):
    target = load_target(target_file)
    summary = verify_plan_directory(
        plan_directory,
        now=now,
        require_current=require_current,
    )
    plan_directory = Path(plan_directory)
    try:
        receipt = json.loads(read_private(plan_directory / "receipt.json", maximum=65536))
        items = [
            json.loads(read_private(plan_directory / name, maximum=1024 * 1024))
            for name in PLAN_FILES
        ]
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("SecureImportDryRunPlanInvalid") from error
    check(
        [item.get("kind") for item in items] == list(KINDS)
        and summary["plan_sha256"] == receipt.get("plan_sha256"),
        "SecureImportDryRunPlanInvalid",
    )
    try:
        validate_plan(items, target=target, now=now if require_current else None)
    except (IndexError, KeyError, TypeError, ValueError) as error:
        raise ValueError("SecureImportDryRunPlanInvalid") from error
    descriptors = []
    for index, (entry, item) in enumerate(zip(receipt["objects"], items, strict=True)):
        descriptors.append(
            {
                "index": index,
                "file": entry["file"],
                "kind": item["kind"],
                "namespace": item["metadata"]["namespace"],
                "name": item["metadata"]["name"],
                "plan_file_sha256": entry["sha256"],
                "request_sha256": digest(item),
            }
        )
    return target, items, descriptors, summary["plan_sha256"]


def _header(plan_directory, target_file, attempt_id, expected_subject):
    _uuid(attempt_id, "SecureImportDryRunAttemptInvalid")
    _subject(expected_subject)
    target, _items, descriptors, plan_sha256 = _load_plan(
        plan_directory,
        target_file,
        require_current=False,
    )
    return {
        "attempt_id": attempt_id,
        "expected_subject": expected_subject,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "plan_sha256": plan_sha256,
        "objects": descriptors,
    }


class SecureImportDryRunJournal:
    """Append-only evidence; an intent without acceptance is never retried."""

    def __init__(self, directory, header):
        self.directory = _new_directory(directory)
        self.header = copy.deepcopy(header)
        self.sequence = 1
        self.head = _write_event(
            self.directory,
            EVENT_NAMES[0],
            {
                "contract": CONTRACT,
                "sequence": 1,
                "phase": "Prepared",
                "previous_sha256": ZERO,
                "header": self.header,
                "secret_payload_delivery_requires_external_approval": True,
                "cluster_mutation_performed": False,
            },
        )

    def _append(self, phase, body):
        self.sequence += 1
        event = {
            "contract": CONTRACT,
            "sequence": self.sequence,
            "phase": phase,
            "previous_sha256": self.head,
            **body,
        }
        self.head = _write_event(self.directory, EVENT_NAMES[self.sequence - 1], event)

    def target_verified(self, value):
        self._append("TargetVerified", value)

    def intent(self, index):
        self._append("DryRunIntent", {"index": index, "object": self.header["objects"][index]})

    def accepted(self, index, response, target_snapshot_digest):
        self._append(
            "DryRunAccepted",
            {
                "index": index,
                "object": self.header["objects"][index],
                "response": response,
                "target_snapshot_digest": target_snapshot_digest,
                "current_subject_and_create_access_verified": True,
                "api_object_absent_after": True,
                "generated_uid_recorded": False,
            },
        )

    def complete(self, target_snapshot_digest):
        self._append(
            "Complete",
            {
                "accepted_count": 4,
                "target_snapshot_digest": target_snapshot_digest,
                "secret_payload_request_issued": True,
                "server_dry_run_only": True,
                "actual_create_issued": False,
                "node_image_mutation_performed": False,
                "accounting_or_credit_authority": False,
            },
        )


def _read_events(directory):
    directory, names = _private_directory(directory)
    check(bool(names), "SecureImportDryRunReceiptInvalid")
    events = []
    previous = ZERO
    for sequence, name in enumerate(names, start=1):
        try:
            raw = read_private(directory / name, maximum=MAX_EVENT_BYTES)
            event = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
            raise ValueError("SecureImportDryRunReceiptInvalid") from error
        check(
            raw == canonical(event) + b"\n"
            and type(event) is dict
            and event.get("contract") == CONTRACT
            and event.get("sequence") == sequence
            and event.get("previous_sha256") == previous,
            "SecureImportDryRunReceiptInvalid",
        )
        previous = digest(event)
        events.append(event)
    return events, previous


def verify_receipt(
    directory,
    plan_directory,
    target_file,
    attempt_id,
    expected_subject,
):
    expected_header = _header(plan_directory, target_file, attempt_id, expected_subject)
    events, head = _read_events(directory)
    prepared = events[0]
    check(
        set(prepared)
        == {
            "contract",
            "sequence",
            "phase",
            "previous_sha256",
            "header",
            "secret_payload_delivery_requires_external_approval",
            "cluster_mutation_performed",
        }
        and prepared["phase"] == "Prepared"
        and prepared["header"] == expected_header
        and prepared["secret_payload_delivery_requires_external_approval"] is True
        and prepared["cluster_mutation_performed"] is False,
        "SecureImportDryRunReceiptInvalid",
    )
    accepted = 0
    target_verified = False
    pending_intent = None
    complete = False
    for event in events[1:]:
        phase = event.get("phase")
        if phase == "TargetVerified":
            check(
                not target_verified
                and event.get("two_equal_target_snapshots") is True
                and _is_digest(event.get("target_snapshot_digest"))
                and set(event)
                == {
                    "contract",
                    "sequence",
                    "phase",
                    "previous_sha256",
                    "target_snapshot_digest",
                    "two_equal_target_snapshots",
                },
                "SecureImportDryRunReceiptInvalid",
            )
            target_verified = True
        elif phase == "DryRunIntent":
            index = event.get("index")
            check(
                target_verified
                and pending_intent is None
                and index == accepted
                and event.get("object") == expected_header["objects"][index]
                and set(event)
                == {
                    "contract",
                    "sequence",
                    "phase",
                    "previous_sha256",
                    "index",
                    "object",
                },
                "SecureImportDryRunReceiptInvalid",
            )
            pending_intent = index
        elif phase == "DryRunAccepted":
            index = event.get("index")
            response = event.get("response")
            check(
                type(index) is int and 0 <= index < len(expected_header["objects"]),
                "SecureImportDryRunReceiptInvalid",
            )
            descriptor = expected_header["objects"][index]
            check(
                pending_intent == index == accepted
                and event.get("object") == descriptor
                and response
                == {
                    "apiVersion": "networking.k8s.io/v1"
                    if descriptor["kind"] == "NetworkPolicy"
                    else "v1",
                    "kind": descriptor["kind"],
                    "namespace": descriptor["namespace"],
                    "name": descriptor["name"],
                }
                and _is_digest(event.get("target_snapshot_digest"))
                and event.get("current_subject_and_create_access_verified") is True
                and event.get("api_object_absent_after") is True
                and event.get("generated_uid_recorded") is False
                and set(event)
                == {
                    "contract",
                    "sequence",
                    "phase",
                    "previous_sha256",
                    "index",
                    "object",
                    "response",
                    "target_snapshot_digest",
                    "current_subject_and_create_access_verified",
                    "api_object_absent_after",
                    "generated_uid_recorded",
                },
                "SecureImportDryRunReceiptInvalid",
            )
            accepted += 1
            pending_intent = None
        elif phase == "Complete":
            check(
                target_verified
                and accepted == 4
                and pending_intent is None
                and not complete
                and event.get("accepted_count") == 4
                and _is_digest(event.get("target_snapshot_digest"))
                and event.get("secret_payload_request_issued") is True
                and event.get("server_dry_run_only") is True
                and event.get("actual_create_issued") is False
                and event.get("node_image_mutation_performed") is False
                and event.get("accounting_or_credit_authority") is False
                and set(event)
                == {
                    "contract",
                    "sequence",
                    "phase",
                    "previous_sha256",
                    "accepted_count",
                    "target_snapshot_digest",
                    "secret_payload_request_issued",
                    "server_dry_run_only",
                    "actual_create_issued",
                    "node_image_mutation_performed",
                    "accounting_or_credit_authority",
                },
                "SecureImportDryRunReceiptInvalid",
            )
            complete = True
        else:
            raise ValueError("SecureImportDryRunReceiptInvalid")
    check(not complete or events[-1]["phase"] == "Complete", "SecureImportDryRunReceiptInvalid")
    secret_index = next(
        row["index"] for row in expected_header["objects"] if row["kind"] == "Secret"
    )
    return {
        "contract": CONTRACT,
        "attempt_id": attempt_id,
        "event_head": head,
        "last_phase": events[-1]["phase"],
        "accepted_count": accepted,
        "unknown_dry_run_outcome": pending_intent is not None,
        "secret_payload_request_may_have_been_issued": accepted > secret_index
        or pending_intent == secret_index,
        "secret_payload_request_issued_verified": accepted > secret_index,
        "secret_payload_response_accepted": accepted > secret_index,
        "server_dry_run_complete": complete,
        "generated_uids_recorded": False,
        "actual_create_issued": False,
        "node_image_mutation_performed": False,
        "accounting_or_credit_authority": False,
    }


def _safe_response(item, answer):
    metadata = answer.get("metadata", {})
    check(
        type(answer) is dict
        and answer.get("apiVersion") == item["apiVersion"]
        and answer.get("kind") == item["kind"]
        and metadata.get("name") == item["metadata"]["name"]
        and metadata.get("namespace") == item["metadata"]["namespace"]
        and _contains_expected(answer, item),
        "SecureImportDryRunResponseMismatch",
    )
    return {
        "apiVersion": answer["apiVersion"],
        "kind": answer["kind"],
        "namespace": metadata["namespace"],
        "name": metadata["name"],
    }


def run_dryrun(
    receipt_directory,
    plan_directory,
    target_file,
    attempt_id,
    expected_subject,
    *,
    ca_file,
    token_file,
    now=None,
    transport_factory=PilotKubernetesHTTPS,
):
    """Issue four one-shot dry-runs after durable intents; never retry an unknown POST."""

    def current_time():
        return now or datetime.now(UTC)

    current = current_time()
    target, items, descriptors, plan_sha256 = _load_plan(
        plan_directory,
        target_file,
        now=current,
        require_current=True,
    )
    header = _header(plan_directory, target_file, attempt_id, expected_subject)
    check(
        header["objects"] == descriptors
        and header["plan_sha256"] == plan_sha256
        and header["target_digest"] == digest(target),
        "SecureImportDryRunPlanChanged",
    )
    journal = SecureImportDryRunJournal(receipt_directory, header)
    api = transport_factory(PilotTLSConfig(target, ca_file=ca_file, token_file=token_file))
    transport = verify_transport_target(api, target)
    journal.target_verified(
        {
            "target_snapshot_digest": transport["target_snapshot_digest"],
            "two_equal_target_snapshots": True,
        }
    )
    for index, item in enumerate(items):
        current_target, current_items, current_descriptors, current_plan_sha256 = _load_plan(
            plan_directory,
            target_file,
            now=current_time(),
            require_current=True,
        )
        check(
            current_target == target
            and current_items == items
            and current_descriptors == descriptors
            and current_plan_sha256 == plan_sha256,
            "SecureImportDryRunPlanChanged",
        )
        before, before_digest = _target_snapshot(api, target)
        check(_get_optional(api, item) is None, "SecureImportDryRunNameConflict")
        _authority(api, item, expected_subject, "create")
        journal.intent(index)
        path = _path(item)
        answer = api.request("POST", path.rsplit("/", 1)[0] + DRY_RUN_QUERY, item)
        safe = _safe_response(item, answer)
        check(_get_optional(api, item) is None, "SecureImportDryRunObjectPersisted")
        after, after_digest = _target_snapshot(api, target)
        check(
            before == after and before_digest == after_digest,
            "SecureImportDryRunTargetChanged",
        )
        journal.accepted(index, safe, after_digest)
    _current_target, current_items, current_descriptors, current_plan_sha256 = _load_plan(
        plan_directory,
        target_file,
        now=current_time(),
        require_current=True,
    )
    check(
        _current_target == target
        and current_items == items
        and current_descriptors == descriptors
        and current_plan_sha256 == plan_sha256,
        "SecureImportDryRunPlanChanged",
    )
    _final, final_digest = _target_snapshot(api, target)
    journal.complete(final_digest)
    return verify_receipt(
        receipt_directory,
        plan_directory,
        target_file,
        attempt_id,
        expected_subject,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("run", "verify"):
        selected = subparsers.add_parser(action)
        selected.add_argument("--receipt-directory", required=True)
        selected.add_argument("--plan-directory", required=True)
        selected.add_argument("--target", required=True)
        selected.add_argument("--attempt-id", required=True)
        selected.add_argument("--expected-subject", required=True)
        if action == "run":
            selected.add_argument("--ca-file", required=True)
            selected.add_argument("--token-file", required=True)
    args = parser.parse_args(argv)
    common = (
        args.receipt_directory,
        args.plan_directory,
        args.target,
        args.attempt_id,
        args.expected_subject,
    )
    if args.action == "run":
        result = run_dryrun(
            *common,
            ca_file=args.ca_file,
            token_file=args.token_file,
        )
    else:
        result = verify_receipt(*common)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
