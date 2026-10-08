"""Offline named route RBAC and original UID cleanup; no actual privileges.

Kubernetes/current RuntimeClass positives are TEST snapshots, never native
handler, allocation, fence, physical release or GPU/LWS execution acceptance.
"""

import copy
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_contracts.dependencies import check_runtime_class
from gpu_platform_contracts.planning import DraftError
from test_cleanup_release_pilot_route_rbac import fixture as cleanup_case
from test_release_pilot_route_rbac import args

from scripts import cleanup_release_pilot_route_rbac as cleanup
from scripts.render_release_pilot_route_rbac import render

UID = "00000000-0000-0000-0000-000000000461"
PIN = "gpu-platform-scoped=" + UID


def inputs(tmp_path, **values):
    value = args(tmp_path)
    value.runtime_class = PIN
    for k, v in values.items():
        setattr(value, k, v)
    return value


def objects(tmp_path):
    return json.loads((tmp_path / "rbac/route-rbac.json").read_bytes())["items"]


@pytest.mark.parametrize("budget", [False, True])
@pytest.mark.parametrize("explicit_none", [False, True])
def test_original_v1_manifest_binding_and_receipt_bytes_preserved(tmp_path, budget, explicit_none):
    value = args(tmp_path)
    value.resource_budget_reads = budget
    if explicit_none:
        value.runtime_class = None
    receipt = render(value)
    expected = (
        (
            "b9a54a0b2a30086f8660a47f417cc40f8fe59f2e001162187c00de90186cf943",
            "4727332a8508287e6b8a32b20ada6f992c97da20f8f86e1b29f15e3fc12cdca3",
            "1a93bb5acb13e51347a521a61612f80bc88e18df819eda3c2103dcfb7c2b05db",
        )
        if budget
        else (
            "81c649eef009b54b4d635025c3990947627c505e9c40f65f095ca77b51eb5ea8",
            "e27e86cfef6562e390ed33de06e6867179fd374d3cc605d5562aa876dc800b61",
            "3ac61d85e405485e0f0ae2423e81344f146a3595181e503b3051953efee52aeb",
        )
    )
    assert (
        tuple(receipt[k] for k in ("manifest_sha256", "binding_manifest_sha256", "receipt_sha256"))
        == expected
    )
    assert receipt["contract"].endswith("/v1") and "runtime_class" not in receipt


@pytest.mark.parametrize("budget", [False, True])
def test_v2_grants_exactly_one_named_RuntimeClass_GET_and_no_native_authority(tmp_path, budget):
    receipt = render(inputs(tmp_path, resource_budget_reads=budget))
    items = objects(tmp_path)
    rules = [
        rule
        for item in items
        for rule in item.get("rules", [])
        if "runtimeclasses" in rule["resources"]
    ]
    assert rules == [
        {
            "apiGroups": ["node.k8s.io"],
            "resources": ["runtimeclasses"],
            "resourceNames": ["gpu-platform-scoped"],
            "verbs": ["get"],
        }
    ]
    for verb, name in [
        ("list", None),
        ("watch", "gpu-platform-scoped"),
        ("patch", "gpu-platform-scoped"),
        ("delete", "gpu-platform-scoped"),
        ("get", "foreign"),
    ]:
        assert not any(verb in r["verbs"] and name in r["resourceNames"] for r in rules)
    assert len(items) == 10
    assert receipt["contract"].endswith("/v2") and receipt["runtime_class_get_only"] is True
    assert receipt["runtime_class"] == {"name": "gpu-platform-scoped", "uid": UID}
    assert (
        receipt["actual_apply_performed"] is receipt["secret_read"] is receipt["pod_exec"] is False
    )
    assert receipt["namespace_or_rbac_write"] is False


@pytest.mark.parametrize(
    "bad",
    [
        True,
        [],
        "",
        "bad",
        "*=",
        "gpu=bad",
        "../gpu=" + UID,
        "gpu.other=" + UID,
        "gpu=" + UID + "=extra",
    ],
)
def test_bad_runtime_pin_rejected_before_output(tmp_path, bad):
    with pytest.raises((ValueError, TypeError)):
        render(inputs(tmp_path, runtime_class=bad))
    assert not (tmp_path / "rbac").exists()


def test_v2_names_do_not_overwrite_legacy_or_recreated_class_custody(tmp_path):
    legacy = args(tmp_path)
    a = render(legacy)
    b = render(inputs(tmp_path, output_directory=str(tmp_path / "gpu")))
    c = render(
        inputs(
            tmp_path,
            output_directory=str(tmp_path / "recreated"),
            runtime_class="gpu-platform-scoped=" + str(uuid4()),
        )
    )

    def paths(receipt):
        return {(o["kind"], o["namespace"], o["name"]) for o in receipt["objects"]}

    assert paths(a).isdisjoint(paths(b)) and paths(b).isdisjoint(paths(c))
    assert a["manifest_sha256"] != b["manifest_sha256"] != c["manifest_sha256"]


def test_same_scope_namespaced_rules_and_subject_remain_unchanged(tmp_path):
    legacy = render(args(tmp_path))
    old = objects(tmp_path)
    render(inputs(tmp_path, output_directory=str(tmp_path / "gpu")))
    new = json.loads((tmp_path / "gpu/route-rbac.json").read_bytes())["items"]
    for one, two in zip(old, new, strict=True):
        if one["kind"] == "Role":
            assert one["rules"] == two["rules"]
        if one["kind"].endswith("Binding"):
            assert one["subjects"] == two["subjects"]
    assert legacy["actual_apply_performed"] is False


@pytest.mark.parametrize("fault", ["uid", "handler", "deleted", "overhead", "scheduling"])
def test_offline_reader_pin_is_not_current_handler_or_allocation_authority(tmp_path, fault):
    receipt = render(inputs(tmp_path))
    pin = {
        "contract": "user-serving-runtime-class-v1",
        "object": receipt["runtime_class"],
        "handler": "gpu-platform-scoped",
    }
    obj = {
        "apiVersion": "node.k8s.io/v1",
        "kind": "RuntimeClass",
        "metadata": dict(receipt["runtime_class"]),
        "handler": pin["handler"],
    }
    check_runtime_class(pin, obj)  # Existing TEST snapshot validator, no native current proof.
    if fault == "uid":
        obj["metadata"]["uid"] = str(uuid4())
    elif fault == "deleted":
        obj["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "handler":
        obj["handler"] = "foreign"
    else:
        obj[fault] = {"TEST": "unsupported"}
    with pytest.raises(DraftError):
        check_runtime_class(pin, obj)


def test_concurrent_render_one_private_leaf_and_no_overwrite_on_restart(tmp_path):
    values = inputs(tmp_path)

    def attempt(_):
        try:
            return render(copy.deepcopy(values))
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(attempt, range(32)))
    assert sum(r is not None for r in results) == 1
    before = {p.name: p.read_bytes() for p in (tmp_path / "rbac").iterdir()}
    with pytest.raises(FileExistsError):
        render(values)
    assert before == {p.name: p.read_bytes() for p in (tmp_path / "rbac").iterdir()}


def test_official_CLI_explicit_RuntimeClass_pin(tmp_path):
    values = inputs(tmp_path)
    argv = []
    for key, value in vars(values).items():
        for v in value if isinstance(value, list) else [value]:
            argv += ["--" + key.replace("_", "-"), v]
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(Path(__file__).resolve().parents[1] / "scripts/render_release_pilot_route_rbac.py"),
            *argv,
        ],
        capture_output=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["runtime_class"] == {"name": "gpu-platform-scoped", "uid": UID}


def test_Owned_cleanup_needs_no_new_RuntimeClass_read_and_original_response_loss_resumes(
    tmp_path, monkeypatch
):
    args, state, bodies = cleanup_case(tmp_path, monkeypatch, runtime_class=PIN)
    # Fake API has no RuntimeClass at all. Owned RBAC revocation must not require
    # admission/handler/class existence, nor delete a class or release a GPU.
    state.lost = True
    with pytest.raises(TimeoutError):
        cleanup.execute(args)
    assert len(state.deletes) == 1
    assert cleanup.execute(args)["accepted"] is True
    assert len(state.deletes) == len(set(state.deletes)) == 10
    assert all("/rbac.authorization.k8s.io/" in path for path in state.deletes)
    assert all(cleanup._path(body) not in state.objects for body in bodies)
    assert cleanup.execute(args)["execution_release_authority"] is False
    assert len(state.deletes) == 10


@pytest.mark.parametrize("fault", ["list", "foreign", "wildcard"])
def test_privilege_drift_blocks_all_UID_deletes(tmp_path, monkeypatch, fault):
    args, state, bodies = cleanup_case(tmp_path, monkeypatch, runtime_class=PIN)
    role = next(b for b in bodies if b["kind"] == "ClusterRole")
    rule = state.objects[cleanup._path(role)]["rules"][-1]
    if fault == "list":
        rule["verbs"].append("list")
    else:
        rule["resourceNames"] = ["foreign" if fault == "foreign" else "*"]
    with pytest.raises(ValueError, match="RouteCleanupPrivilegesChanged"):
        cleanup.execute(args)
    assert state.deletes == []


@pytest.mark.parametrize("fault", ["contract", "uid", "get_only"])
def test_original_receipt_reconstruction_rejects_tamper_before_external_IO(tmp_path, fault):
    render(inputs(tmp_path))
    path = tmp_path / "rbac/receipt.json"
    receipt = json.loads(path.read_bytes())
    if fault == "contract":
        receipt["contract"] = "gpu-platform-release-pilot-route-rbac/v1"
    elif fault == "uid":
        receipt["runtime_class"]["uid"] = str(uuid4())
    else:
        receipt["runtime_class_get_only"] = False
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="Route(Manifest|Receipt)Changed"):
        cleanup._rendered(path.parent)
