"""The post-import smoke plan is exact, non-root, hostPath-free, and non-authoritative."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from test_verify_nri_s1_node_import import Runner, run, scenario

from scripts import render_nri_s1_no_hostpath_smoke as smoke


def inputs(tmp_path):
    imported = scenario(tmp_path)
    run(imported, Runner(imported["responses"]))
    pod, binding = smoke.render_plan(
        target=imported["target"],
        import_plan_directory=imported["plan_directory"],
        import_receipt_path=imported["output"],
    )
    return imported, pod, binding


def test_exact_plan_has_no_host_path_gpu_token_or_privilege(tmp_path):
    imported, pod, binding = inputs(tmp_path)
    receipt = smoke.write_plan(
        tmp_path / "smoke-plan", pod, target=imported["target"], binding=binding
    )
    verified = smoke.verify_directory(
        tmp_path / "smoke-plan",
        target=imported["target"],
        import_plan_directory=imported["plan_directory"],
        import_receipt_path=imported["output"],
    )
    assert verified["receipt_sha256"] == receipt["receipt_sha256"]
    assert verified["host_paths"] == 0
    assert verified["gpu_requested"] == 0
    spec = pod["spec"]
    container = spec["containers"][0]
    assert spec["automountServiceAccountToken"] is False
    assert "volumes" not in spec
    assert "volumeMounts" not in container
    assert container["securityContext"] == {
        "runAsNonRoot": True,
        "runAsUser": 10001,
        "runAsGroup": 10001,
        "allowPrivilegeEscalation": False,
        "readOnlyRootFilesystem": True,
        "privileged": False,
        "capabilities": {"drop": ["ALL"]},
    }
    assert container["image"] == imported["image_ref"]
    assert container["imagePullPolicy"] == "Never"
    raw = json.dumps(pod)
    assert "hostPath" not in raw
    assert "nvidia.com/gpu" not in raw
    assert "synthetic secret" not in (tmp_path / "smoke-plan" / "receipt.json").read_text()


@pytest.mark.parametrize(
    "path,value",
    [
        (("spec", "containers", 0, "securityContext", "privileged"), True),
        (("spec", "containers", 0, "resources", "limits", "nvidia.com/gpu"), "1"),
        (("spec", "volumes"), [{"name": "host", "hostPath": {"path": "/"}}]),
        (("spec", "automountServiceAccountToken"), True),
        (("metadata", "namespace"), "other"),
    ],
)
def test_security_or_scope_tamper_is_rejected(tmp_path, path, value):
    imported, pod, binding = inputs(tmp_path)
    changed = copy.deepcopy(pod)
    cursor = changed
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = value
    with pytest.raises(ValueError, match="PlanInvalid"):
        smoke.validate_plan(changed, target=imported["target"], binding=binding)


def test_import_receipt_or_target_drift_is_rejected(tmp_path):
    imported, _pod, _binding = inputs(tmp_path)
    receipt = json.loads(imported["output"].read_text())
    receipt["image_ref"] = "local.invalid/changed:image"
    imported["output"].write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="ImportBindingInvalid"):
        smoke.render_plan(
            target=imported["target"],
            import_plan_directory=imported["plan_directory"],
            import_receipt_path=imported["output"],
        )

    imported = scenario(tmp_path / "target-drift")
    run(imported, Runner(imported["responses"]))
    changed_target = copy.deepcopy(imported["target"])
    changed_target["boot_id"] = str(uuid4())
    with pytest.raises(ValueError, match="ImportBindingInvalid"):
        smoke.render_plan(
            target=changed_target,
            import_plan_directory=imported["plan_directory"],
            import_receipt_path=imported["output"],
        )


def test_plan_directory_has_one_winner_and_tamper_fails_restart_verify(tmp_path):
    imported, pod, binding = inputs(tmp_path)
    output = tmp_path / "competing-plan"

    def write():
        try:
            smoke.write_plan(output, pod, target=imported["target"], binding=binding)
        except ValueError as error:
            return str(error)
        return "written"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: write(), range(2)))
    assert sorted(results) == ["NoHostPathSmokeOutputInvalid", "written"]

    plan = json.loads((output / smoke.PLAN_FILE).read_text())
    plan["spec"]["containers"][0]["securityContext"]["privileged"] = True
    (output / smoke.PLAN_FILE).write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="PlanInvalid"):
        smoke.verify_directory(
            output,
            target=imported["target"],
            import_plan_directory=imported["plan_directory"],
            import_receipt_path=imported["output"],
        )
