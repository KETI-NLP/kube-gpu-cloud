"""Import success requires current Pod plus independent node ref/content evidence."""

import copy
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from test_nri_s1_secure_import_lifecycle import API, SUBJECT
from test_probe_nri_s1_pilot_target import s1_scope_scenario
from test_render_nri_s1_secure_import import certificate, options

from scripts import nri_s1_secure_import_lifecycle as lifecycle
from scripts import render_nri_s1_secure_import as renderer
from scripts import serve_exact_artifact as transfer
from scripts import verify_nri_s1_node_import as verification


class Runner:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def __call__(self, args, **kwargs):
        assert kwargs["capture_output"] is True
        assert kwargs["text"] is True
        assert kwargs["timeout"] in {15, 20}
        assert kwargs["check"] is False
        assert len(kwargs["pass_fds"]) == 1
        descriptor = kwargs["pass_fds"][0]
        assert args[args.index("--kubeconfig") + 1] == f"/proc/self/fd/{descriptor}"
        self.calls.append(args)
        value = self.responses[len(self.calls) - 1]
        output = json.dumps(value) if isinstance(value, dict) else value
        return subprocess.CompletedProcess(args, 0, output, "")


def subject():
    return {
        "apiVersion": "authentication.k8s.io/v1",
        "kind": "SelfSubjectReview",
        "status": {"userInfo": {"username": SUBJECT}},
    }


def helper(target, *, uid=None):
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": "nvidia-container-toolkit-daemonset-fixture",
            "namespace": verification.HELPER_NAMESPACE,
            "uid": uid or str(uuid4()),
            "resourceVersion": "91",
            "labels": {"app": "nvidia-container-toolkit-daemonset"},
        },
        "spec": {
            "nodeName": target["node"],
            "containers": [
                {
                    "name": verification.HELPER_CONTAINER,
                    "securityContext": {"privileged": True},
                    "volumeMounts": [{"name": "host-root", "mountPath": "/host", "readOnly": True}],
                }
            ],
            "volumes": [{"name": "host-root", "hostPath": {"path": "/"}}],
        },
        "status": {
            "containerStatuses": [
                {
                    "name": verification.HELPER_CONTAINER,
                    "ready": True,
                    "imageID": verification.HELPER_IMAGE_ID,
                }
            ]
        },
    }


def scenario(tmp_path, *, create_count=4, transfer_ack=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    tmp_path.chmod(0o700)
    kubeconfig, target_file, target, probe_responses = s1_scope_scenario(tmp_path)
    now = datetime.now(UTC)
    ca = certificate(before=now - timedelta(minutes=1), after=now + timedelta(minutes=10))
    plan_value = renderer.render_plan(**options(target=target, ca_pem=ca, now=now))
    plan_directory = tmp_path / "plan"
    renderer.write_plan(plan_directory, plan_value, target=target)

    transfer_directory = tmp_path / "transfer"
    annotations = plan_value[3]["metadata"]["annotations"]
    prepared = {
        "contract": transfer.RECEIPT_CONTRACT,
        "phase": "Prepared",
        "artifact_bytes": int(annotations["gpu-platform.dev/artifact-bytes"]),
        "artifact_sha256": annotations["gpu-platform.dev/artifact-sha256"],
        "certificate_sha256": annotations["gpu-platform.dev/certificate-sha256"],
        "certificate_pem_sha256": hashlib.sha256(ca).hexdigest(),
        "bearer_sha256": "e" * 64,
        "bind": "10.1.92.1",
        "port": 18766,
        "allowed_client_cidrs": ["10.0.0.0/8"],
        "maximum_downloads": 3,
        "cluster_mutation_performed": False,
        "node_import_performed": False,
    }
    transfer_receipt = transfer.ExactArtifactTransferReceipt(transfer_directory, prepared)
    transfer_receipt.record_ready("10.1.92.1", 18766)
    if transfer_ack:
        transfer_receipt.record_ack("10.1.92.11", 1)

    journal_directory = tmp_path / "journal"
    journal_directory.mkdir(mode=0o700)
    attempt_id = str(uuid4())
    journal = lifecycle.SecureImportLifecycleJournal(
        journal_directory,
        plan_directory,
        target,
        attempt_id,
        SUBJECT,
    )
    api = API(target)
    for _index in range(create_count):
        lifecycle.create_next_object(api, journal, expected_subject=SUBJECT, now=now)
    snapshot = journal.snapshot()
    journal.close()

    pod = copy.deepcopy(plan_value[3])
    pod["metadata"].update(
        uid=snapshot["created"][-1]["uid"] if create_count == 4 else str(uuid4()),
        resourceVersion="51",
    )
    pod["status"] = {
        "phase": "Succeeded",
        "containerStatuses": [
            {
                "name": "importer",
                "image": renderer.HELPER_IMAGE,
                "imageID": verification.HELPER_IMAGE_ID,
                "restartCount": 0,
                "state": {
                    "terminated": {
                        "exitCode": 0,
                        "reason": "Completed",
                        "finishedAt": "2026-09-27T06:00:00Z",
                    }
                },
            }
        ],
    }
    helper_value = helper(target)
    marker = (
        "GPU_PLATFORM_IMPORT_COMPLETE artifact="
        + annotations["gpu-platform.dev/artifact-sha256"]
        + " image="
        + annotations["gpu-platform.dev/image-ref"]
    )
    image_ref = annotations["gpu-platform.dev/image-ref"]
    manifest = "sha256:" + "9" * 64
    listing = (
        "REF TYPE DIGEST SIZE PLATFORMS LABELS\n"
        + image_ref
        + " application/vnd.docker.distribution.manifest.v2+json "
        + manifest
        + " 187 MiB linux/amd64 -\n"
    )
    responses = [
        *copy.deepcopy(probe_responses),
        copy.deepcopy(probe_responses[0]),
        pod,
        subject(),
        "yes\n",
        "ctr import output\n" + marker + "\n",
        {"apiVersion": "v1", "kind": "PodList", "items": [helper_value]},
        subject(),
        "yes\n",
        listing,
        copy.deepcopy(helper_value),
        subject(),
        "yes\n",
        image_ref + "\n",
        copy.deepcopy(helper_value),
        *copy.deepcopy(probe_responses),
    ]
    return {
        "kubeconfig": kubeconfig,
        "target_file": target_file,
        "target": target,
        "plan_directory": plan_directory,
        "journal_directory": journal_directory,
        "transfer_directory": transfer_directory,
        "attempt_id": attempt_id,
        "output": tmp_path / "node-import-receipt.json",
        "responses": responses,
        "image_ref": image_ref,
        "manifest": manifest,
        "helper": helper_value,
    }


def run(value, runner):
    return verification.verify_node_import(
        kubeconfig=value["kubeconfig"],
        target_file=value["target_file"],
        plan_directory=value["plan_directory"],
        journal_directory=value["journal_directory"],
        transfer_receipt_directory=value["transfer_directory"],
        attempt_id=value["attempt_id"],
        expected_subject=SUBJECT,
        output=value["output"],
        runner=runner,
    )


def test_current_pod_log_and_independent_node_content_are_bound(tmp_path):
    value = scenario(tmp_path)
    runner = Runner(value["responses"])
    receipt = run(value, runner)
    assert len(runner.calls) == 32
    assert receipt["imported_manifest_digest"] == value["manifest"]
    assert receipt["node_reference_verified"] is True
    assert receipt["current_platform_content_ready_verified"] is True
    assert receipt["no_host_path_smoke_verified"] is False
    assert receipt["physical_or_gpu_release_verified"] is False
    assert receipt["accounting_or_credit_authority"] is False
    assert value["output"].stat().st_mode & 0o777 == 0o600
    assert "synthetic secret" not in value["output"].read_text()
    exec_calls = [call for call in runner.calls if "exec" in call]
    assert len(exec_calls) == 2
    commands = [call[call.index("--") + 1 :] for call in exec_calls]
    assert commands[0][-3:] == ["images", "list", "name==" + value["image_ref"]]
    assert commands[1][-4:] == [
        "images",
        "check",
        "--quiet",
        "name==" + value["image_ref"],
    ]
    assert all("import" not in command and "rm" not in command for command in commands)
    restarted = verification.verify_node_import_receipt(
        value["output"], target_file=value["target_file"]
    )
    assert restarted == receipt


def test_helper_list_item_may_omit_type_meta_but_exact_get_may_not(tmp_path):
    value = scenario(tmp_path)
    exact = copy.deepcopy(value["helper"])
    list_item = value["responses"][14]["items"][0]
    list_item.pop("apiVersion")
    list_item.pop("kind")

    receipt = run(value, Runner(value["responses"]))
    assert receipt["helper"]["uid"] == value["helper"]["metadata"]["uid"]

    exact.pop("apiVersion")
    exact.pop("kind")
    with pytest.raises(ValueError, match="HelperChanged"):
        verification._helper_evidence(exact, value["target"])


def test_api_added_cni_annotations_and_cached_helper_tag_are_accepted(tmp_path):
    value = scenario(tmp_path)
    pod = value["responses"][10]
    pod["metadata"]["annotations"]["cni.projectcalico.org/containerID"] = "a" * 64
    pod["metadata"]["annotations"]["cni.projectcalico.org/podIP"] = ""
    pod["status"]["containerStatuses"][0]["image"] = verification.HELPER_IMAGE_TAG

    receipt = run(value, Runner(value["responses"]))
    assert receipt["node_reference_verified"] is True


def test_unknown_helper_status_tag_is_rejected_even_with_pinned_image_id(tmp_path):
    value = scenario(tmp_path)
    value["responses"][10]["status"]["containerStatuses"][0]["image"] = "example.invalid/wrong:tag"
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="PodNotAccepted"):
        run(value, runner)
    assert len(runner.calls) == 11


def test_incomplete_transfer_or_lifecycle_stops_before_network(tmp_path):
    transfer_incomplete = scenario(tmp_path / "transfer-incomplete", transfer_ack=False)
    transfer_runner = Runner([])
    with pytest.raises(ValueError, match="TransferOrPlanInvalid"):
        run(transfer_incomplete, transfer_runner)
    assert transfer_runner.calls == []
    assert not transfer_incomplete["output"].exists()

    lifecycle_incomplete = scenario(tmp_path / "lifecycle-incomplete", create_count=3)
    lifecycle_runner = Runner([])
    with pytest.raises(ValueError, match="LifecycleInvalid"):
        run(lifecycle_incomplete, lifecycle_runner)
    assert lifecycle_runner.calls == []
    assert not lifecycle_incomplete["output"].exists()


def test_import_pod_failure_stops_before_log_or_privileged_exec(tmp_path):
    value = scenario(tmp_path)
    value["responses"][10]["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 1
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="PodNotAccepted"):
        run(value, runner)
    assert len(runner.calls) == 11
    assert all("exec" not in call for call in runner.calls)
    assert not value["output"].exists()


def test_import_pod_helper_image_identity_is_required(tmp_path):
    value = scenario(tmp_path)
    value["responses"][10]["status"]["containerStatuses"][0]["imageID"] = "docker://wrong"
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="PodNotAccepted"):
        run(value, runner)
    assert len(runner.calls) == 11
    assert all("exec" not in call for call in runner.calls)
    assert not value["output"].exists()


def test_subject_or_exec_access_change_blocks_privileged_exec(tmp_path):
    value = scenario(tmp_path)
    value["responses"][12] = "no\n"
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="AccessDenied"):
        run(value, runner)
    assert len(runner.calls) == 13
    assert all("exec" not in call for call in runner.calls)
    assert not value["output"].exists()


def test_helper_uid_change_after_read_only_exec_is_rejected(tmp_path):
    value = scenario(tmp_path)
    changed = copy.deepcopy(value["helper"])
    changed["metadata"]["uid"] = str(uuid4())
    value["responses"][18] = changed
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="HelperChanged"):
        run(value, runner)
    assert len(runner.calls) == 19
    assert not value["output"].exists()


@pytest.mark.parametrize(
    "change,message", [("digest", "ReferenceInvalid"), ("ready", "ContentIncomplete")]
)
def test_wrong_reference_or_incomplete_content_is_rejected(tmp_path, change, message):
    value = scenario(tmp_path)
    if change == "digest":
        value["responses"][17] = value["responses"][17].replace(value["manifest"], "sha256:bad")
    else:
        value["responses"][21] = ""
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match=message):
        run(value, runner)
    assert not value["output"].exists()


def test_target_drift_after_exec_prevents_receipt(tmp_path):
    value = scenario(tmp_path)
    value["responses"][-1]["status"]["nodeInfo"]["bootID"] = str(uuid4())
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        run(value, runner)
    # The closing probe fails as soon as it observes the changed node boot ID.
    assert len(runner.calls) == 28
    assert not value["output"].exists()


def test_existing_output_rejected_before_local_or_network_reads(tmp_path):
    value = scenario(tmp_path)
    value["output"].write_text("existing")
    value["output"].chmod(0o600)
    runner = Runner([])
    with pytest.raises(ValueError, match="ReceiptExists"):
        run(value, runner)
    assert runner.calls == []


def test_non_private_output_parent_rejected_before_network(tmp_path):
    value = scenario(tmp_path)
    value["output"].parent.chmod(0o755)
    runner = Runner([])
    with pytest.raises(ValueError, match="ReceiptPathInvalid"):
        run(value, runner)
    assert runner.calls == []


def test_receipt_tamper_and_target_mismatch_are_rejected(tmp_path):
    value = scenario(tmp_path)
    receipt = run(value, Runner(value["responses"]))
    stored = {key: item for key, item in receipt.items() if key != "receipt_sha256"}
    stored["imported_manifest_digest"] = "sha256:bad"
    value["output"].write_text(json.dumps(stored))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        verification.verify_node_import_receipt(value["output"])

    stored["imported_manifest_digest"] = value["manifest"]
    value["output"].write_text(json.dumps(stored))
    changed_target = copy.deepcopy(value["target"])
    changed_target["boot_id"] = str(uuid4())
    value["target_file"].write_text(json.dumps(changed_target))
    with pytest.raises(ValueError, match="ReceiptTargetMismatch"):
        verification.verify_node_import_receipt(value["output"], target_file=value["target_file"])


def test_receipt_creation_has_one_winner_under_output_race(tmp_path):
    output = tmp_path / "race.json"
    receipt = {"contract": "race-fixture"}

    def write():
        try:
            verification._write_new(output, receipt)
        except ValueError as error:
            return str(error)
        return "written"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: write(), range(2)))
    assert sorted(results) == ["NodeImportReceiptWriteFailed", "written"]
    assert json.loads(output.read_text()) == receipt
