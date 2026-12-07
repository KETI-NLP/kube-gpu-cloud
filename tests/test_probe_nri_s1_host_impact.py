"""The pilot host-impact probe is exact, read-only, restart-verifiable evidence."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from test_nri_s1_secure_import_lifecycle import SUBJECT
from test_probe_nri_s1_pilot_target import s1_scope_scenario
from test_verify_nri_s1_node_import import Runner, helper, subject

from scripts import probe_nri_s1_host_impact as impact
from scripts import verify_nri_s1_node_import as node_verification


def scenario(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    tmp_path.chmod(0o700)
    kubeconfig, target_file, target, probe_responses = s1_scope_scenario(tmp_path)
    helper_value = helper(target)
    socket = "26\t2076240\t0\t0\t755\t1790402751\tsocket\n"
    parent = "26\t2354\t0\t0\t700\t1790402750\tdirectory\n"
    journal = "64512\t1851364\t0\t0\t755\t1790402749\tdirectory\n"
    responses = [
        *copy.deepcopy(probe_responses),
        copy.deepcopy(probe_responses[0]),
        subject(),
        "yes\n",
        {"apiVersion": "v1", "kind": "PodList", "items": [helper_value]},
        socket,
        copy.deepcopy(helper_value),
        parent,
        copy.deepcopy(helper_value),
        journal,
        copy.deepcopy(helper_value),
        *copy.deepcopy(probe_responses),
    ]
    return {
        "kubeconfig": kubeconfig,
        "target_file": target_file,
        "target": target,
        "helper": helper_value,
        "responses": responses,
        "output": tmp_path / "host-impact.json",
    }


def run(value, runner):
    return impact.probe_host_impact(
        kubeconfig=value["kubeconfig"],
        target_file=value["target_file"],
        expected_subject=SUBJECT,
        output=value["output"],
        runner=runner,
    )


def test_exact_stat_snapshot_is_durable_non_authoritative_and_read_only(tmp_path):
    value = scenario(tmp_path)
    runner = Runner(value["responses"])
    receipt = run(value, runner)
    assert len(runner.calls) == 28
    assert receipt["socket"] == {
        "path": impact.SOCKET_PATH,
        "device": 26,
        "inode": 2076240,
        "uid": 0,
        "gid": 0,
        "mode": 0o755,
        "ctime_seconds": 1790402751,
        "type": "socket",
    }
    assert receipt["socket_parent"]["mode"] == 0o700
    assert receipt["journal_root"]["mode"] == 0o755
    assert receipt["planned_socket_lease"]["same_inode_restore_required"] is True
    assert receipt["host_mutation_performed"] is False
    assert receipt["socket_connect_performed"] is False
    assert receipt["socket_lease_authorized"] is False
    assert receipt["allocation_or_fence_authority"] is False
    assert receipt["accounting_or_credit_authority"] is False
    assert value["output"].stat().st_mode & 0o777 == 0o600
    assert "synthetic secret" not in value["output"].read_text()

    exec_calls = [call for call in runner.calls if "exec" in call]
    assert len(exec_calls) == 3
    commands = [call[call.index("--") + 1 :] for call in exec_calls]
    assert [command[-1] for command in commands] == [
        impact.SOCKET_PATH,
        impact.SOCKET_PARENT,
        impact.JOURNAL_ROOT,
    ]
    assert all(command[:3] == ["chroot", "/host", impact.HOST_STAT] for command in commands)
    forbidden = {"chmod", "chown", "mkdir", "install", "rm", "mv", "cp", "touch"}
    assert all(not forbidden.intersection(command) for command in commands)

    restarted = impact.verify_host_impact_receipt(value["output"], target_file=value["target_file"])
    assert restarted == receipt


def test_subject_or_exec_access_change_blocks_host_exec(tmp_path):
    value = scenario(tmp_path)
    value["responses"][11] = "no\n"
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="AccessDenied"):
        run(value, runner)
    assert len(runner.calls) == 12
    assert all("exec" not in call for call in runner.calls)
    assert not value["output"].exists()


@pytest.mark.parametrize(
    ("index", "replacement", "message"),
    [
        (13, "26\t2076240\t0\t0\t755\t1\tsymbolic link\n", "StatInvalid"),
        (13, "26\t2076240\t0\t0\t770\t1\tsocket\n", "PolicyMismatch"),
        (15, "26\t2354\t0\t0\t755\t1\tdirectory\n", "PolicyMismatch"),
        (17, "64512\t1851364\t0\t0\t775\t1\tdirectory\n", "PolicyMismatch"),
    ],
)
def test_type_or_current_policy_mismatch_is_rejected(tmp_path, index, replacement, message):
    value = scenario(tmp_path)
    value["responses"][index] = replacement
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match=message):
        run(value, runner)
    assert not value["output"].exists()


def test_helper_uid_change_after_stat_is_rejected(tmp_path):
    value = scenario(tmp_path)
    changed = copy.deepcopy(value["helper"])
    changed["metadata"]["uid"] = str(uuid4())
    value["responses"][14] = changed
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="HelperChanged"):
        run(value, runner)
    assert len(runner.calls) == 15
    assert not value["output"].exists()


def test_target_drift_after_stats_prevents_receipt(tmp_path):
    value = scenario(tmp_path)
    value["responses"][-1]["status"]["nodeInfo"]["bootID"] = str(uuid4())
    runner = Runner(value["responses"])
    with pytest.raises(ValueError, match="PilotIdentityMismatch"):
        run(value, runner)
    assert not value["output"].exists()


def test_existing_output_and_non_private_parent_stop_before_network(tmp_path):
    existing = scenario(tmp_path / "existing")
    existing["output"].write_text("existing")
    existing["output"].chmod(0o600)
    runner = Runner([])
    with pytest.raises(ValueError, match="ReceiptExists"):
        run(existing, runner)
    assert runner.calls == []

    public = scenario(tmp_path / "public")
    public["output"].parent.chmod(0o755)
    runner = Runner([])
    with pytest.raises(ValueError, match="ReceiptPathInvalid"):
        run(public, runner)
    assert runner.calls == []


def test_receipt_tamper_and_target_mismatch_are_rejected(tmp_path):
    value = scenario(tmp_path)
    receipt = run(value, Runner(value["responses"]))
    stored = {key: item for key, item in receipt.items() if key != "receipt_sha256"}
    stored["planned_socket_lease"]["leased_mode"] = 0o777
    value["output"].write_text(json.dumps(stored))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        impact.verify_host_impact_receipt(value["output"])

    stored["planned_socket_lease"]["leased_mode"] = 0o770
    value["output"].write_text(json.dumps(stored))
    changed = copy.deepcopy(value["target"])
    changed["boot_id"] = str(uuid4())
    value["target_file"].write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="TargetMismatch"):
        impact.verify_host_impact_receipt(value["output"], target_file=value["target_file"])


def test_receipt_creation_has_one_winner(tmp_path):
    path = tmp_path / "race.json"
    value = {"contract": "race-fixture"}

    def write():
        try:
            impact._write_new(path, value)
        except ValueError as error:
            return str(error)
        return "written"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: write(), range(2)))
    assert sorted(results) == ["S1HostImpactReceiptWriteFailed", "written"]
    assert json.loads(path.read_text()) == value


def test_stat_parser_rejects_multiline_negative_and_wrong_type():
    with pytest.raises(ValueError, match="StatInvalid"):
        impact._parse_stat("1\t2\t0\t0\t755\t1\tsocket\nextra\n", path="/x", expected_type="socket")
    with pytest.raises(ValueError, match="StatInvalid"):
        impact._parse_stat("1\t2\t0\t0\t755\t1\tsocket\n\n", path="/x", expected_type="socket")
    with pytest.raises(ValueError, match="StatInvalid"):
        impact._parse_stat("1\t-2\t0\t0\t755\t1\tsocket\n", path="/x", expected_type="socket")
    with pytest.raises(ValueError, match="StatInvalid"):
        impact._parse_stat("1\t2\t0\t0\t755\t1\tdirectory\n", path="/x", expected_type="socket")


def test_receipt_rejects_changed_pinned_helper_identity(tmp_path):
    value = scenario(tmp_path)
    receipt = run(value, Runner(value["responses"]))
    stored = {key: item for key, item in receipt.items() if key != "receipt_sha256"}
    stored["helper"]["image_id"] = "example.invalid/changed@sha256:" + "1" * 64
    value["output"].write_text(json.dumps(stored))
    with pytest.raises(ValueError, match="ReceiptInvalid"):
        impact.verify_host_impact_receipt(value["output"])


def test_helper_contract_constants_are_the_current_node_import_pins():
    assert impact.HELPER_IMAGE_ID == node_verification.HELPER_IMAGE_ID
    assert impact.HELPER_CONTAINER == node_verification.HELPER_CONTAINER


@pytest.mark.parametrize("managed", [False, True])
def test_pinned_bundle_selects_original_management_record_for_native_node(tmp_path, managed):
    value = scenario(tmp_path)
    recorded = run(value, Runner(value["responses"]))
    row = json.loads(value["output"].read_bytes())
    management = value["target"]
    native = dict(management, server="https://kubernetes.default.svc:443", ca_sha256="a" * 64)
    value["target_file"].write_text(json.dumps(native))
    pair = dict(
        profile="gpu-platform-runtime-host-inputs/v1",
        nodes={native["node_uid"]: dict(native=native, management=management, receipt=row)},
    )
    if managed:
        binding = dict(request={"scope_id": str(uuid4())}, request_uid=str(uuid4()))
        pair = dict(
            profile="gpu-platform-nvidia-host-inputs/v1",
            **binding,
            observer_inputs=dict(pair, **binding),
        )
    value["output"].write_text(json.dumps(pair))

    def read(sha):
        return impact.verify_host_impact_receipt(
            value["output"], target_file=value["target_file"], host_inputs_sha=sha
        )

    sha = impact.digest(pair)
    assert read(sha) == recorded
    with pytest.raises(ValueError, match="BundleMismatch"):
        read("0" * 64)
    if managed:
        wrong = dict(pair, request_uid=str(uuid4()))
        value["output"].write_text(json.dumps(wrong))
        with pytest.raises(ValueError, match="BundleMismatch"):
            read(impact.digest(wrong))
        value["output"].write_text(json.dumps(pair))
    for key in ("boot_id", "node_uid", "trial_namespace_uid"):
        value["target_file"].write_text(json.dumps(dict(native, **{key: str(uuid4())})))
        with pytest.raises(ValueError, match="TargetMismatch"):
            read(sha)
