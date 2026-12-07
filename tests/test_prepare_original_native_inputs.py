"""Synthetic declarations and CPU-only preparation; never cluster/GPU proof."""

import base64
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_daemon_process import image_store_config
from gpu_platform_contracts.workload_bindings import PlacementBinding
from gpu_platform_evidence import canonical
from test_runtime_first_bootstrap_transport import value as bootstrap_target
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_operating_member_path import planned as planned
from test_runtime_operator_native_pair_owner import rows as rows

from scripts import prepare_original_native_inputs as module
from scripts.runtime_operator_native_pair import bind_rows


@pytest.fixture
def preparation(rows, planned):
    document, _, case = planned
    actual = case[2]
    runtime = actual.binding.model_dump(mode="json")
    runtime.pop("attempt_id")
    runtime.pop("deadline")
    runtime["runtime_class"]["handler"] = "test-independent"
    runtime["nodes"] = [
        dict(name=r["name"], uid=r["expected"]["node_uid"], rank=i, architecture="amd64")
        for i, r in enumerate(rows)
    ]
    runtime["cluster_uid"] = rows[0]["expected"]["cluster_uid"]
    runtime = PlacementBinding.model_validate(runtime).model_dump(mode="json")
    placement = dict(
        contract="user-serving-placement-v1",
        profile_id=str(uuid4()),
        tenant_id=str(uuid4()),
        project_id=str(uuid4()),
        pool_id=str(uuid4()),
        deployment_id=str(uuid4()),
        revision=2,
        runtime=runtime,
        gateway=None,
    )
    nodes = {}
    executor = dict(name="agent-execution", uid=str(uuid4()))
    for row in rows:
        doc = copy.deepcopy(document)
        old = doc["execution"]["gpu"]["mapping"]["scope"]
        scope = {k: row["expected"][k] for k in ("cluster_uid", "node_uid", "boot_id")}
        # Explicit synthetic fixture composition only. Production never rebases.
        raw = canonical(doc)
        for k in scope:
            raw = raw.replace(old[k].encode(), scope[k].encode())
        raw = raw.replace(b"/var/lib/gpu-platform/TEST-independent", row["plan"]["prefix"].encode())
        doc = json.loads(raw)
        config = base64.b64decode(doc["runtime_config_base64"])
        config = config.replace(
            b"/var/lib/gpu-platform/TEST-independent", row["plan"]["prefix"].encode()
        )
        config = config.replace(b"TEST-independent", b"test-independent")
        prefix = row["plan"]["prefix"]
        static = (
            f'root="{prefix}/root"\nstate="{prefix}/state"\n[grpc]\naddress="{prefix}/state/containerd.sock"\n'.encode()
            + config
        )
        store = dict(
            root="/TEST/independent-cache/root",
            root_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
            helper_sha256="a" * 64,
        )
        doc.update(
            prefix=prefix,
            handler="test-independent",
            runtime_config_base64=base64.b64encode(
                image_store_config(static, prefix, store["root"])
            ).decode(),
        )
        execution = doc["execution"]
        execution["network"]["directory"] = prefix + "/state/netns"
        execution["rpc"].update(
            path=prefix + "/state/containerd.sock",
            native_pod_mounts=dict(
                profile="runtime-original-pod-native-mounts/v1",
                daemon_root=store["root"],
                daemon_root_pin=store["root_pin"],
            ),
        )
        execution["kubernetes"].update(
            cluster_uid=scope["cluster_uid"],
            namespace=runtime["namespace"]["name"],
            namespace_uid=runtime["namespace"]["uid"],
            connect_address="192.0.2.1",
        )
        target_value = bootstrap_target.__wrapped__()["target"]
        target_value.update(
            scope,
            node=row["name"],
            architecture="amd64",
            trial_namespace=runtime["namespace"]["name"],
            trial_namespace_uid=runtime["namespace"]["uid"],
        )
        first = dict(
            prefix=prefix,
            manifest_sha256=row["plan"]["manifest_sha256"],
            original_manager=dict(boot_id=scope["boot_id"]),
            original_kubelet=dict(boot_id=scope["boot_id"]),
            files={},
            caller={},
            original_cgroup_namespace=[1, 2],
            primary_endpoint="/TEST/primary.sock",
            native_root=dict(pin=store["root_pin"]),
        )
        application = dict(
            archive=execution["gpu"]["archive"],
            reference="TEST/image@sha256:" + "b" * 64,
            architecture="amd64",
        )
        pause = execution["sandbox"]["user"] | dict(
            archive=execution["sandbox"]["archive"],
            reference=execution["sandbox"]["reference"],
            architecture="amd64",
        )
        inputs = dict(
            existing_runtime_layout={},
            pause=pause,
            application_image=application,
            source_inputs={},
            template_stage=prefix + "/state/first-input-policy",
            static_runtime_config_base64=base64.b64encode(static).decode(),
            image_store=store,
            resources={},
            kubelet_facts={},
        )
        nodes[row["name"]] = dict(
            target=target_value,
            attempt_id=row["plan"]["attempt_id"],
            expected_subject=row["expected"]["executor_subject"],
            executor_service_account=copy.deepcopy(executor),
            first=first,
            placement=copy.deepcopy(placement),
            template=doc,
            template_inputs=inputs,
            keys=dict(keys={k: dict(path=execution[k]["key_file"]) for k in ("sandbox", "gpu")}),
            link_pin={},
            native={
                k: execution["kubernetes"][k] for k in ("server", "connect_address", "ca_sha256")
            },
            bootstrap_connect_address="192.0.2.1",
            route_expected={},
            manager_library=dict(path="/TEST/libsystemd.so", sha256="a" * 64),
        )
    return dict(profile=module.PROFILE, rows=rows, nodes=nodes)


def now(value):
    return datetime.fromisoformat(
        next(iter(value["nodes"].values()))["placement"]["runtime"]["issued_at"]
    )


def test_full_existing_template_config_assets_and_pair_binding_without_launch(preparation):
    for node in preparation["nodes"].values():
        node["first"]["primary_path_pin"] = dict(
            device=2, inode=12, owner=0, group=0, mode=0o140660
        )
    before = canonical(preparation)
    # bind_rows legitimately validates existing local SSH/key metadata; no SSH launch.
    result = module.assemble_pair(preparation, observed_at=now(preparation))
    assert canonical(preparation) == before
    assert (
        len(result["inputs"]) == 2
        and bind_rows(preparation["rows"], result["inputs"]) == result["rows"]
    )
    for row in result["rows"]:
        v = result["inputs"][row["name"]]
        assert v["stage"] == "/run/gp-original-ssh-stage-" + v["attempt_id"].replace("-", "")
        assert (
            v["primary_path_pin"] == preparation["nodes"][row["name"]]["first"]["primary_path_pin"]
        )
        assert row["expected"]["executor_subject"] == v["executor_subject"]
        assert "native_token" not in v and "operating_tls" not in v
    result["rows"][0]["plan"]["host"] = "192.0.2.99"
    assert canonical(preparation) == before


@pytest.mark.parametrize(
    "fault",
    [
        "expired",
        "future",
        "node",
        "boot",
        "cluster",
        "namespace",
        "handler",
        "prefix",
        "config",
        "key",
        "private",
        "attempt",
        "extra",
        "mapping",
        "management-subject",
        "node-map-name",
        "executor-missing",
        "executor-uid",
        "executor-extra",
        "executor-other-uid",
        "executor-other-name",
    ],
)
def test_bad_second_input_rejected_before_any_output(preparation, tmp_path, fault):
    value = preparation["nodes"][preparation["rows"][1]["name"]]
    if fault in {"expired", "future"}:
        key = "expires_at" if fault == "expired" else "issued_at"
        value["placement"]["runtime"][key] = (
            "2000-01-01T00:00:00Z" if fault == "expired" else "2999-01-01T00:00:00Z"
        )
    elif fault in {"node", "boot", "cluster"}:
        value["target"][
            {"node": "node_uid", "boot": "boot_id", "cluster": "cluster_uid"}[fault]
        ] = str(uuid4())
    elif fault == "namespace":
        value["target"]["trial_namespace_uid"] = str(uuid4())
    elif fault == "handler":
        value["template"]["handler"] = "other-handler"
    elif fault == "prefix":
        value["first"]["prefix"] += "-other"
    elif fault == "config":
        value["template_inputs"]["static_runtime_config_base64"] = "%%%"
    elif fault == "key":
        value["keys"]["keys"]["gpu"]["path"] += "-other"
    elif fault == "private":
        value["template_inputs"]["native_token"] = "TEST-never-save"
    elif fault == "attempt":
        value["attempt_id"] = str(uuid4())
    elif fault == "extra":
        value["approved"] = True
    elif fault == "management-subject":
        value["expected_subject"] = "other-manager"
    elif fault == "node-map-name":
        preparation["nodes"]["other-node"] = preparation["nodes"].pop(
            preparation["rows"][1]["name"]
        )
    elif fault == "executor-missing":
        del value["executor_service_account"]
    elif fault == "executor-uid":
        value["executor_service_account"]["uid"] = "not-a-uid"
    elif fault == "executor-extra":
        value["executor_service_account"]["approved"] = True
    elif fault == "executor-other-uid":
        value["executor_service_account"]["uid"] = str(uuid4())
    elif fault == "executor-other-name":
        value["executor_service_account"]["name"] = "other-executor"
    else:
        value["template"]["execution"]["gpu"]["mapping"]["scope"]["node_uid"] = str(uuid4())
    with pytest.raises((ValueError, KeyError, TypeError)):
        module.publish(preparation, tmp_path / "rejected", observed_at=now(preparation))
    assert not (tmp_path / "rejected").exists()


def test_publish_is_private_exclusive_and_not_owner_adoption(preparation, tmp_path):
    root = tmp_path / "prepared"
    receipt = module.publish(preparation, root, observed_at=now(preparation))
    assert receipt["nodes"] == 2 and not receipt["S1_or_GPU_or_accounting_authority"]
    assert root.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in root.iterdir())
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    with pytest.raises(FileExistsError):
        module.publish(preparation, root, observed_at=now(preparation))
    assert {p.name: p.read_bytes() for p in root.iterdir()} == before


def test_competing_prepare_has_one_publisher_no_overwrite(preparation, tmp_path):
    def publish(_):
        try:
            return module.publish(preparation, tmp_path / "once", observed_at=now(preparation))
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(publish, range(4)))
    assert sum(v is not None for v in results) == 1


def test_cli_rejects_hash_or_private_input_without_secret_output(preparation, tmp_path, capsys):
    path = tmp_path / "input.json"
    path.write_bytes(canonical(preparation))
    path.chmod(0o600)
    args = [
        "--input",
        str(path),
        "--input-sha256",
        "0" * 64,
        "--directory",
        str(tmp_path / "rejected"),
    ]
    assert module.main(args) == 2 and not (tmp_path / "rejected").exists()
    preparation["nodes"][preparation["rows"][0]["name"]]["native_token"] = "TEST-secret"
    path.write_bytes(canonical(preparation))
    args[3] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert module.main(args) == 2 and "TEST-secret" not in capsys.readouterr().out


@pytest.mark.parametrize("field", sorted(module.PRIVATE_FIELDS))
def test_private_input_rejected_even_in_tuple_before_public_output(preparation, tmp_path, field):
    node = next(iter(preparation["nodes"].values()))
    node["first"]["files"]["unexpected"] = ({field: "TEST-private"},)
    with pytest.raises(ValueError):
        module.publish(preparation, tmp_path / "rejected", observed_at=now(preparation))
    assert not (tmp_path / "rejected").exists()


def test_caller_mutation_during_node_assembly_does_not_change_copied_pair(preparation, monkeypatch):
    expected = module.assemble_pair(preparation, observed_at=now(preparation))
    original = module.assemble_node

    def mutate(*args, **kwargs):
        preparation["rows"][1]["plan"]["host"] = "192.0.2.99"
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "assemble_node", mutate)
    assert module.assemble_pair(preparation, observed_at=now(preparation)) == expected


def test_partial_output_is_retained_and_cannot_be_restarted(preparation, tmp_path, monkeypatch):
    original = module._write_new

    def fail_receipt(path, *args):
        if path.name == "receipt.json":
            raise OSError("TEST disk failure")
        return original(path, *args)

    monkeypatch.setattr(module, "_write_new", fail_receipt)
    root = tmp_path / "partial"
    with pytest.raises(OSError):
        module.publish(preparation, root, observed_at=now(preparation))
    before = (root / "prepared.json").read_bytes()
    assert not (root / "receipt.json").exists()
    monkeypatch.setattr(module, "_write_new", original)
    with pytest.raises(FileExistsError):
        module.publish(preparation, root, observed_at=now(preparation))
    assert (root / "prepared.json").read_bytes() == before


def test_cli_current_synthetic_pair_success_and_replay_rejected(preparation, tmp_path, capsys):
    current = datetime.now().astimezone()
    for node in preparation["nodes"].values():
        node["placement"]["runtime"].update(
            issued_at=(current - timedelta(minutes=1)).isoformat(),
            expires_at=(current + timedelta(hours=1)).isoformat(),
        )
    path, root = tmp_path / "input.json", tmp_path / "output"
    path.write_bytes(canonical(preparation))
    path.chmod(0o600)
    args = [
        "--input",
        str(path),
        "--input-sha256",
        hashlib.sha256(path.read_bytes()).hexdigest(),
        "--directory",
        str(root),
    ]
    assert module.main(args) == 0
    assert module.main(args) == 2
    reports = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert not reports[0]["SSH_launched"] and reports[1]["state"] == "Rejected"


def test_executor_is_explicit_and_never_inferred_from_user_pod_account(preparation):
    for node in preparation["nodes"].values():
        node["placement"]["runtime"]["service_account"]["name"] = "workload"
    prepared = module.assemble_pair(preparation, observed_at=now(preparation))
    assert all(
        v["executor_subject"].endswith(":agent-execution") for v in prepared["inputs"].values()
    )
    assert all(
        v["user_runtime"]["service_account"]["name"] == "workload"
        for v in prepared["inputs"].values()
    )


@pytest.mark.parametrize(
    "fault",
    [None, "foreign-scope", "foreign-archive", "foreign-request", "unexpected-field", "privileged"],
)
def test_original_host_accepts_controller_template_only_for_its_review(preparation, fault):
    from scripts import runtime_reviewed_host_preparation as host_session

    node = next(iter(preparation["nodes"].values()))
    target, template = node["target"], node["template"]
    request = dict(
        namespace_uid=target["trial_namespace_uid"],
        deployment_id=node["placement"]["deployment_id"],
        attempt_id=node["attempt_id"],
    )
    images = {
        name: dict(archive=template["execution"][section]["archive"])
        for name, section in (("sandbox", "sandbox"), ("application", "gpu"))
    }
    images["sandbox"]["reference"] = template["execution"]["sandbox"]["reference"]
    offer = dict(request=request, host_inputs={}, journal_inputs=dict(target=target), images=images)
    host = {k: target[k] for k in ("boot_id", "cluster_uid", "node_uid")} | dict(
        prefix=template["prefix"]
    )
    executor = dict(
        subject="system:serviceaccount:" + target["trial_namespace"] + ":executor",
        uid=node["executor_service_account"]["uid"],
        s1_name="gp-s1-" + request["deployment_id"],
        system_pod_create=False,
    )
    msg = dict(template=template, executor=executor, request_sha256=host_session.digest(request))
    offer["execution_input"] = dict(
        template_sha256=host_session.digest(template), executor=copy.deepcopy(executor)
    )
    if fault == "foreign-scope":
        host["node_uid"] = str(uuid4())
    elif fault == "foreign-archive":
        images["application"]["archive"] += ".other"
    elif fault == "foreign-request":
        request["attempt_id"] = str(uuid4())
    elif fault == "unexpected-field":
        msg["command"] = "unexpected"
    elif fault == "privileged":
        executor["system_pod_create"] = True
    if fault:
        with pytest.raises(ValueError):
            host_session.bind_execution_input(msg, offer, host)
    else:
        result = host_session.bind_execution_input(msg, offer, host)
        assert result == template and result is not template
