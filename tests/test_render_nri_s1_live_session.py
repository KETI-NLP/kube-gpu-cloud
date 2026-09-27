"""Fresh live source plans keep host, identity, image, and authority boundaries exact."""

import copy
import json
import stat
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_live_registration import prepare_live_registration
from gpu_platform_evidence import canonical, digest
from test_nri_live_registration import inputs

from scripts import probe_nri_s1_host_impact as impact
from scripts import render_nri_s1_live_session as live
from scripts.verify_nri_s1_node_import import HELPER_CONTAINER, HELPER_IMAGE_ID, HELPER_NAMESPACE

IMAGE_REF = "localhost/gpu-platform/nri-observer:v0229"
IMAGE_ID = "sha256:" + "b" * 64
API_SERVER = "https://10.1.92.12:6443"
API_CA = "c" * 64


def write_private(path, value):
    path.write_bytes(canonical(value))
    path.chmod(0o600)


def fixture(tmp_path):
    tmp_path.chmod(0o700)
    target = {
        "contract": "gpu-platform-nri-s1-pilot-target/v2",
        "context": "pilot",
        "server": "https://rancher.invalid/k8s/clusters/local",
        "ca_sha256": "d" * 64,
        "cluster_uid": str(uuid4()),
        "system_namespace": "gpu-source-pilot",
        "system_namespace_uid": str(uuid4()),
        "trial_namespace": "gpu-trial-pilot",
        "trial_namespace_uid": str(uuid4()),
        "node": "workstation1",
        "node_uid": str(uuid4()),
        "boot_id": str(uuid4()),
    }
    target_file = tmp_path / "target.json"
    write_private(target_file, target)
    values = inputs(tmp_path)
    values["cluster_uid"] = target["cluster_uid"]
    values["node"] = {
        "name": target["node"],
        "uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "runtime": "containerd://2.2.3-k3s1",
    }
    values["build_digest"] = IMAGE_ID.removeprefix("sha256:")
    values["principal"] = f"system:serviceaccount:{target['system_namespace']}:boundary-observer1"
    prepare_live_registration(**values)
    helper_uid = str(uuid4())
    receipt = {
        "contract": impact.CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "expected_subject": "user-fixture",
        "helper": {
            "namespace": HELPER_NAMESPACE,
            "name": "nvidia-container-toolkit-daemonset-fixture",
            "uid": helper_uid,
            "container": HELPER_CONTAINER,
            "image_id": HELPER_IMAGE_ID,
            "node": target["node"],
            "host_root_read_only": True,
        },
        "socket": {
            "path": impact.SOCKET_PATH,
            "device": 26,
            "inode": 123,
            "uid": 0,
            "gid": 0,
            "mode": 0o755,
            "ctime_seconds": 1,
            "type": "socket",
        },
        "socket_parent": {
            "path": impact.SOCKET_PARENT,
            "device": 26,
            "inode": 122,
            "uid": 0,
            "gid": 0,
            "mode": 0o700,
            "ctime_seconds": 1,
            "type": "directory",
        },
        "journal_root": {
            "path": impact.JOURNAL_ROOT,
            "device": 64512,
            "inode": 124,
            "uid": 0,
            "gid": 0,
            "mode": 0o755,
            "ctime_seconds": 1,
            "type": "directory",
        },
        "planned_source_directory": {
            "parent": impact.JOURNAL_ROOT,
            "uid": 10001,
            "gid": 10001,
            "mode": 0o700,
        },
        "planned_socket_lease": {
            "path": impact.SOCKET_PATH,
            "device": 26,
            "inode": 123,
            "original_uid": 0,
            "original_gid": 0,
            "original_mode": 0o755,
            "leased_uid": 0,
            "leased_gid": 10001,
            "leased_mode": 0o770,
            "same_inode_restore_required": True,
        },
        "required_host_capabilities": ["CHOWN", "DAC_OVERRIDE", "FOWNER"],
        "target_current_before_and_after": True,
        "current_subject_and_exec_access_verified": True,
        "read_only_privileged_helper_exec_performed": True,
        "host_mutation_performed": False,
        "socket_connect_performed": False,
        "source_material_created": False,
        "socket_lease_authorized": False,
        "allocation_or_fence_authority": False,
        "physical_or_gpu_release_verified": False,
        "accounting_or_credit_authority": False,
    }
    host_impact = tmp_path / "host-impact.json"
    write_private(host_impact, receipt)
    options = {
        "source_directory": values["directory"],
        "target_file": target_file,
        "host_impact_file": host_impact,
        "attempt_id": str(uuid4()),
        "image_ref": IMAGE_REF,
        "image_id": IMAGE_ID,
        "api_server": API_SERVER,
        "api_ca_sha256": API_CA,
    }
    return target, values, options


def test_plan_has_exact_child_stage_native_coordinator_and_non_root_observer(tmp_path):
    target, source, options = fixture(tmp_path)
    values = live._inputs(**options)
    items = live.validate_plan(live._build(values), values)
    assert [row["kind"] for row in items] == [
        "ServiceAccount",
        "Secret",
        "ClusterRole",
        "ClusterRoleBinding",
        "NetworkPolicy",
        "Job",
        "Pod",
    ]
    source_id = json.loads((source["directory"] / "registration.json").read_text())["registration"][
        "source_id"
    ]
    journal = impact.JOURNAL_ROOT + "/" + source_id
    stage = items[5]["spec"]["template"]["spec"]
    assert stage["automountServiceAccountToken"] is False
    assert stage["volumes"] == [
        {
            "name": "source-input",
            "secret": {"secretName": items[1]["metadata"]["name"], "optional": False},
        },
        {"name": "journal", "hostPath": {"path": journal, "type": "DirectoryOrCreate"}},
    ]
    assert all(impact.SOCKET_PATH not in json.dumps(value) for value in stage["volumes"])
    stage_security = stage["containers"][0]["securityContext"]
    assert stage_security["privileged"] is False
    assert stage_security["capabilities"] == {
        "drop": ["ALL"],
        "add": ["CHOWN", "DAC_OVERRIDE", "FOWNER"],
    }

    pod = items[6]["spec"]
    assert pod["automountServiceAccountToken"] is False
    assert pod["volumes"][0]["hostPath"] == {"path": journal, "type": "Directory"}
    assert pod["volumes"][1]["hostPath"] == {"path": impact.SOCKET_PATH, "type": "Socket"}
    projected = pod["volumes"][2]["projected"]
    assert projected["defaultMode"] == 0o400
    assert projected["sources"][0]["serviceAccountToken"] == {
        "audience": live.TOKEN_AUDIENCE,
        "expirationSeconds": live.TOKEN_EXPIRATION_SECONDS,
        "path": "token",
    }
    identity, coordinator = pod["initContainers"]
    assert identity["name"] == "identity-stage"
    assert {mount["name"] for mount in identity["volumeMounts"]} == {
        "projected-identity",
        "private-identity",
    }
    assert coordinator["restartPolicy"] == "Always"
    assert coordinator["args"][-1] == "20"
    assert coordinator["startupProbe"]["timeoutSeconds"] == 5
    assert coordinator["startupProbe"]["failureThreshold"] == 4
    assert {mount["name"] for mount in coordinator["volumeMounts"]} == {"journal", "socket"}
    assert coordinator["volumeMounts"][1]["readOnly"] is False
    observer = pod["containers"][0]
    assert observer["securityContext"]["runAsUser"] == 10001
    assert observer["securityContext"]["capabilities"] == {"drop": ["ALL"]}
    assert next(m for m in observer["volumeMounts"] if m["name"] == "socket")["readOnly"] is True
    assert "--ready-receipt-file" in observer["args"]
    assert "--token-file" in observer["args"]
    assert items[4]["spec"]["egress"] == [
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.12/32"}}],
            "ports": [{"protocol": "TCP", "port": 6443}],
        }
    ]
    assert target["trial_namespace"] not in json.dumps(items)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda items: items[5]["spec"]["template"]["spec"]["volumes"][1]["hostPath"].update(
            {"path": impact.JOURNAL_ROOT}
        ),
        lambda items: items[6]["spec"]["initContainers"][1]["securityContext"].update(
            {"privileged": True}
        ),
        lambda items: items[6]["spec"].update({"automountServiceAccountToken": True}),
        lambda items: items[6]["spec"]["containers"][0]["volumeMounts"][1].update(
            {"readOnly": False}
        ),
        lambda items: items[6]["spec"]["volumes"][2]["projected"]["sources"][0][
            "serviceAccountToken"
        ].update({"expirationSeconds": 3600}),
        lambda items: items[6]["spec"]["containers"][0]["securityContext"].update({"runAsUser": 0}),
    ],
)
def test_plan_rejects_host_privilege_token_or_observer_expansion(tmp_path, mutate):
    _target, _source, options = fixture(tmp_path)
    values = live._inputs(**options)
    items = live._build(values)
    mutate(items)
    with pytest.raises(ValueError, match="PlanInvalid"):
        live.validate_plan(items, values)


def test_private_plan_round_trip_omits_secret_value_and_hash_from_receipt(tmp_path):
    _target, _source, options = fixture(tmp_path)
    output = tmp_path / "plan"
    receipt = live.render_plan(output, **options)
    assert receipt["secret_value_or_hash_recorded"] is False
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(row.stat().st_mode) == 0o600 for row in output.iterdir())
    stored = (output / "receipt.json").read_text()
    private_key = (options["source_directory"] / "private.key").read_text().strip()
    assert private_key not in stored
    assert digest(private_key) not in stored
    assert live.verify_directory(output, **options) == receipt

    pod = json.loads((output / live.PLAN_FILES[-1]).read_text())
    pod["spec"]["volumes"][1]["hostPath"]["type"] = "Directory"
    (output / live.PLAN_FILES[-1]).write_bytes(canonical(pod))
    with pytest.raises(ValueError, match="PlanInvalid"):
        live.verify_directory(output, **options)


def test_binding_image_and_host_impact_must_match_current_target(tmp_path):
    _target, _source, options = fixture(tmp_path)
    wrong_image = {**options, "image_id": "sha256:" + "e" * 64}
    with pytest.raises(ValueError, match="CurrentBindingMismatch"):
        live._inputs(**wrong_image)

    host = json.loads(options["host_impact_file"].read_text())
    host["socket_lease_authorized"] = True
    write_private(options["host_impact_file"], host)
    with pytest.raises(ValueError, match="ReceiptInvalid|HostImpactInvalid"):
        live._inputs(**options)


def test_plan_inputs_are_not_mutated(tmp_path):
    _target, _source, options = fixture(tmp_path)
    values = live._inputs(**options)
    original = copy.deepcopy(values["registered"])
    live._build(values)
    assert values["registered"] == original


def test_exact_v0230_probe_profile_remains_replayable(tmp_path):
    _target, _source, options = fixture(tmp_path)
    values = live._inputs(**options)
    legacy = live._build(
        values,
        ready_timeout_seconds=20,
        gate_timeout_seconds=1,
        token_audience=live.LEGACY_TOKEN_AUDIENCE,
    )

    assert live.validate_plan(legacy, values) == legacy


def test_rejected_45_second_pilot_profile_remains_cleanup_replayable(tmp_path):
    _target, _source, options = fixture(tmp_path)
    values = live._inputs(**options)
    rejected = live._build(
        values,
        ready_timeout_seconds=45,
        gate_timeout_seconds=5,
        token_audience=live.LEGACY_TOKEN_AUDIENCE,
    )

    assert live.validate_plan(rejected, values) == rejected


def test_rejected_service_audience_profile_remains_cleanup_replayable(tmp_path):
    _target, _source, options = fixture(tmp_path)
    values = live._inputs(**options)
    rejected = live._build(values, token_audience=live.LEGACY_TOKEN_AUDIENCE)

    assert live.validate_plan(rejected, values) == rejected
