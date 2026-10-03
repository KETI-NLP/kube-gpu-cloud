"""Check retained capture lifecycle and current managed API scope, never a host fence."""

import argparse
import json
import sys
import urllib.parse
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import digest  # noqa: E402
from gpu_platform_evidence.node_observation import uuid  # noqa: E402

from scripts.check_observation_node_relay_source import inputs, load  # noqa: E402
from scripts.nri_s1_live_session_lifecycle import (  # noqa: E402
    DURATION_SECONDS,
    LiveSessionLifecycleJournal,
)
from scripts.prepare_observation_node_relay import NAME, RELAY_KEYS  # noqa: E402
from scripts.render_nri_s1_live_session import load_target  # noqa: E402
from scripts.run_observation_node_relay import RelayKubernetes  # noqa: E402
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402

CONTRACT = "gpu-platform-node-observation-managed-capture-check/v1"


def check(condition):
    if not condition:
        raise ValueError("NodeRelayCaptureCheckInvalid")


def bind(plan, receipt, target):
    """Only bounded planned capture; failed/legacy receipts cannot be upgraded."""
    header, snapshot = receipt["header"], receipt["snapshot"]
    registered = _unique_json(inputs(plan)["registration.json"], "NodeRelayRegistrationInvalid")
    source = registered["registration"]
    check(
        header["source_id"] == source["source_id"]
        and header["registration_digest"] == digest(registered)
        and header["expected_subject"] == plan["target"]["expected_subject"]
        and header["target_digest"] == digest(target)
        and header["image_id"] == "sha256:" + source["build_digest"]
        and all(
            target[k] == plan["target"][k] for k in ("cluster_uid", "node", "node_uid", "boot_id")
        )
        and snapshot["plan_fully_created"] is True
        and snapshot["api_objects_cleanup_complete"] is True
        and snapshot["stage_accepted"] is True
        and snapshot["session_api_terminal_success"] is True
        and all(
            snapshot[k] is False
            for k in (
                "unknown_create_outcome",
                "unconfirmed_create_current",
                "unknown_delete_outcome",
                "allocation_or_fence_authority",
                "physical_or_gpu_release_verified",
                "accounting_or_credit_authority",
            )
        )
    )
    stage, session = snapshot["stage_terminal"], snapshot["session_terminal"]
    check(
        stage["accepted"] is True
        and session["accepted"] is True
        and stage["job_complete"] is True
        and stage["job_failed"] is False
        and session["coordinator_restore_reported"] is True
        and session["coordinator_accepted"] is True
        and session["coordinator_decision"] == "ReadyObserved"
        and session["observation_end_reported"] == "DurationElapsed"
        and type(session["observation_duration_seconds_reported"]) is int
        and session["observation_duration_seconds_reported"] == DURATION_SECONDS
        and session["session_id"] == plan["target"]["session_id"]
        and type(session["raw_sequence"]) is int
        and session["raw_sequence"] == plan["target"]["retained_batches"]
        and session["raw_head"] == plan["target"]["head_hash"]
        and all(
            x["pod_phase"] == "Succeeded"
            and x["reason"] == "Completed"
            and type(x["exit_code"]) is int
            and x["exit_code"] == 0
            and type(x["restart_count"]) is int
            and x["restart_count"] == 0
            and x["runtime_image_id"] == header["image_id"]
            for x in (stage, session)
        )
    )
    created = snapshot["created"]
    check(len(created) == 7 and all(row["absent"] is True for row in created))
    system = target["system_namespace"]
    check(
        all(
            row["namespace"]
            == (None if row["kind"] in {"ClusterRole", "ClusterRoleBinding"} else system)
            for row in created
        )
    )
    for row in created:
        uuid(row["uid"])
    uuid(stage["pod_uid"])
    prefix = "nri-s1-" + source["source_id"].replace("-", "")
    check(
        created[5]["name"] == prefix + "-stage"
        and created[6]["name"] == prefix + "-session"
        and type(stage["pod_name"]) is str
        and NAME.fullmatch(stage["pod_name"])
        and stage["pod_name"].startswith(prefix + "-stage-")
    )
    return {
        # The retained writer lived in its historical system namespace. The
        # new relay/API placement does not change that capture lookup scope.
        **{k: v for k, v in plan["target"].items() if k not in RELAY_KEYS},
        "namespace": system,
        "namespace_uid": target["system_namespace_uid"],
    }, [
        {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {"namespace": system, "name": created[5]["name"], "uid": created[5]["uid"]},
        },
        {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"namespace": system, "name": created[6]["name"], "uid": created[6]["uid"]},
        },
        {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"namespace": system, "name": stage["pod_name"], "uid": stage["pod_uid"]},
        },
    ]


def inspect(api, plan, receipt, target):
    scope, writers = bind(plan, receipt, target)
    # Check named identities too: a replacement without the old labels still blocks.
    for _pass in (0, 1):
        for item in writers:
            api.current(scope, item, "get", creation=True)
            check(api.optional(item) is None)
        item = writers[1]
        api.current(scope, item, "list", creation=True)
        selector = "gpu-platform.dev/source=" + receipt["header"]["source_id"].replace("-", "")
        rows = api.get(
            "/api/v1/namespaces/"
            + scope["namespace"]
            + "/pods?labelSelector="
            + urllib.parse.quote(selector, safe="")
        )
        check(
            rows.get("apiVersion") == "v1"
            and rows.get("kind") == "PodList"
            and rows.get("items") == []
            and not rows.get("metadata", {}).get("continue")
        )
    return {
        "contract": CONTRACT,
        "plan_sha256": plan["plan_sha256"],
        "capture_receipt_sha256": digest(receipt),
        "capture_event_head": receipt["snapshot"]["event_head"],
        "source_id": receipt["header"]["source_id"],
        "session_id": plan["target"]["session_id"],
        "retained_bounded_capture_verified": True,
        "managed_capture_api_scope_clear": True,
        "known_writer_identities_absent": 3,
        "source_pod_lists_empty": 2,
        "capture_image_id": receipt["header"]["image_id"],
        "relay_image_id": plan["image_id"],
        "original_node_outbox_read_or_written": False,
        "source_private_key_read": False,
        "exclusive_host_writer_verified": False,
        "socket_restore_verified": False,
        "write_authorization_granted": False,
        "gap_removed": False,
        "execution_enabled": False,
        "accounting_eligible": False,
        "physical_release_verified": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--capture-receipt-file", required=True, type=Path)
    parser.add_argument("--capture-receipt-sha256", required=True)
    parser.add_argument("--capture-target-file", required=True, type=Path)
    parser.add_argument("--kubeconfig", required=True, type=Path)
    args = parser.parse_args(argv)
    api = None
    try:
        plan = load(args.directory, args.plan_sha256)
        receipt = LiveSessionLifecycleJournal.verify_retained_receipt(
            args.capture_receipt_file, args.capture_receipt_sha256
        )
        target = load_target(args.capture_target_file)
        bind(plan, receipt, target)
        api = RelayKubernetes(
            args.kubeconfig, plan["target"]["expected_subject"], plan["target"]["cluster_uid"]
        )
        result = inspect(api, plan, receipt, target)
        check(load(args.directory, args.plan_sha256) == plan)
        check(
            LiveSessionLifecycleJournal.verify_retained_receipt(
                args.capture_receipt_file, args.capture_receipt_sha256
            )
            == receipt
        )
        check(load_target(args.capture_target_file) == target)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print(json.dumps({"error": "NodeRelayCaptureCheckFailed"}), file=sys.stderr)
        return 1
    finally:
        if api is not None:
            api.close()


if __name__ == "__main__":
    raise SystemExit(main())
