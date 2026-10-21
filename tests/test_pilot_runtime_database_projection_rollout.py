"""Synthetic rollout/CAS coverage for the actual existing-install repair path."""

import copy
from uuid import uuid4

import pytest
from test_release_pilot_kubernetes_bundle import arguments
from test_release_pilot_kubernetes_bundle import load as read_bundle
from test_release_pilot_kubernetes_bundle import manifest as source_manifest

from scripts import release_pilot_kubernetes_bundle as bundle
from scripts import update_release_pilot_runtime as runtime


@pytest.fixture
def prepared(tmp_path):
    manifest = source_manifest.__wrapped__(tmp_path)
    bundle.render(arguments(tmp_path, manifest))
    return {
        item["metadata"]["name"]: item
        for item in read_bundle(tmp_path / "bundle/50-runtime.json")["items"]
        if item["kind"] == "Deployment"
    }


def original(prepared, name, variant="legacy"):
    current = copy.deepcopy(prepared[name])
    current["metadata"].update(uid=str(uuid4()), resourceVersion="42")
    current["metadata"].setdefault("finalizers", []).append("fixture.invalid/preserve")
    pod = current["spec"]["template"]["spec"]
    for c in [*pod["initContainers"], *pod["containers"]]:
        c["image"] = "runtime:old"
    if variant != "isolated":
        init = bundle._volume_materializer("runtime:old", runtime.SECRET)
        if variant == "legacy":
            init["command"][2] = init["command"][2].replace(
                "cp --no-preserve=mode /input/* /runtime/;", "cp /input/* /runtime/;", 1
            )
        pod["initContainers"][0] = init
    return current


def options(current):
    return dict(
        namespace=current["metadata"]["namespace"],
        name=current["metadata"]["name"],
        deployment_uid=current["metadata"]["uid"],
        expected_current_image="runtime:old",
        desired_image="runtime:new",
        desired_image_id="sha256:" + "a" * 64,
        release="v0.829",
        manifest_sha256="b" * 64,
        isolate_runtime_database_role=True,
    )


@pytest.mark.parametrize("name", runtime.DEPLOYMENTS)
@pytest.mark.parametrize("variant", ["legacy", "mode-safe", "isolated"])
def test_existing_runtime_projection_CAS_preserves_other_fields_and_response_loss(
    prepared, name, variant
):
    current = original(prepared, name, variant)
    snapshot = copy.deepcopy(current)
    kwargs = options(current)
    request, summary = runtime.prepare_deployment(current, **kwargs)
    assert current == snapshot and summary["state"] == "original"
    assert summary["runtime_database_role_isolated"] is True
    pod = request["spec"]["template"]["spec"]
    assert pod["initContainers"][0] == bundle._volume_materializer(
        "runtime:new", runtime.SECRET, database_role=runtime.DEPLOYMENTS[name]
    )
    expected, baseline = runtime.prepare_deployment(
        current, **(kwargs | {"isolate_runtime_database_role": False})
    )
    expected["spec"]["template"]["spec"]["initContainers"][0]["command"] = pod["initContainers"][0][
        "command"
    ]
    assert request == expected
    assert request["metadata"]["uid"] == current["metadata"]["uid"]
    assert request["metadata"]["resourceVersion"] == "42"
    applied = copy.deepcopy(request)
    applied["metadata"]["resourceVersion"] = "43"
    rerun, receipt = runtime.prepare_deployment(applied, **kwargs)
    assert receipt["state"] == "desired" and rerun == applied
    assert receipt["desired_spec_sha256"] == summary["desired_spec_sha256"]
    assert baseline["state"] == "original"


@pytest.mark.parametrize(
    "fault",
    [
        "foreign_command",
        "foreign_secret",
        "foreign_role",
        "missing_init",
        "init_security",
        "init_name",
        "unknown_name",
        "secret_volume",
        "runtime_volume",
        "product_secret_mount",
        "sidecar_secret_mount",
    ],
)
def test_projection_refuses_unreviewed_shape_without_mutation(prepared, fault):
    current = original(prepared, "gpu-platform-api")
    pod = current["spec"]["template"]["spec"]
    if fault == "foreign_command":
        pod["initContainers"][0]["command"][2] += "; echo foreign"
    elif fault == "foreign_secret":
        pod["initContainers"][0]["volumeMounts"][0]["mountPath"] = "/foreign"
    elif fault == "foreign_role":
        pod["containers"][0]["command"][1] = "worker"
    elif fault == "missing_init":
        pod["initContainers"] = []
    elif fault == "init_security":
        pod["initContainers"][0]["securityContext"]["runAsUser"] = 0
    elif fault == "init_name":
        pod["initContainers"][0]["name"] = "foreign"
    elif fault == "secret_volume":
        pod["volumes"][0]["secret"]["secretName"] = "foreign"
    elif fault == "runtime_volume":
        pod["volumes"][1] = {"name": "runtime", "persistentVolumeClaim": {"claimName": "foreign"}}
    elif fault == "product_secret_mount":
        pod["containers"][0]["volumeMounts"].append(
            {"name": "private-inputs", "mountPath": "/extra"}
        )
    elif fault == "sidecar_secret_mount":
        pod["containers"][-1]["volumeMounts"].append(
            {"name": "private-inputs", "mountPath": "/extra"}
        )
    else:
        current["metadata"]["name"] = "foreign"
    before = copy.deepcopy(current)
    with pytest.raises(ValueError, match="PilotDeploymentProjectionDrift"):
        runtime.prepare_deployment(current, **options(current))
    assert current == before


def test_desired_marker_cannot_adopt_legacy_projection(prepared):
    current = original(prepared, "gpu-platform-api")
    kwargs = options(current)
    # Simulate a release-only image update with no credential projection repair.
    applied, _ = runtime.prepare_deployment(
        current, **(kwargs | {"isolate_runtime_database_role": False})
    )
    with pytest.raises(ValueError, match="PilotDeploymentProjectionDrift"):
        runtime.prepare_deployment(applied, **kwargs)


@pytest.mark.parametrize("value", [None, 0, 1, "true"])
def test_projection_option_is_boolean_before_any_external_IO(value):
    from types import SimpleNamespace

    with pytest.raises(ValueError, match="PilotRolloutInputInvalid"):
        runtime.run(SimpleNamespace(isolate_runtime_database_role=value))


@pytest.mark.parametrize("name", runtime.DEPLOYMENTS)
@pytest.mark.parametrize("variant", ["legacy", "mode-safe", "isolated"])
def test_known_kubernetes_materializer_defaults_are_preserved(prepared, name, variant):
    current = original(prepared, name, variant)
    defaults = {
        "resources": {},
        "terminationMessagePath": "/dev/termination-log",
        "terminationMessagePolicy": "File",
    }
    current["spec"]["template"]["spec"]["initContainers"][0].update(defaults)
    snapshot = copy.deepcopy(current)
    kwargs = options(current)
    request, summary = runtime.prepare_deployment(current, **kwargs)
    assert current == snapshot and summary["state"] == "original"
    init = request["spec"]["template"]["spec"]["initContainers"][0]
    assert {key: init[key] for key in defaults} == defaults
    expected = bundle._volume_materializer(
        "runtime:new", runtime.SECRET, database_role=runtime.DEPLOYMENTS[name]
    )
    assert init == expected | defaults
    applied = copy.deepcopy(request)
    applied["metadata"]["resourceVersion"] = "43"
    rerun, receipt = runtime.prepare_deployment(applied, **kwargs)
    assert rerun == applied and receipt["state"] == "desired"
    assert receipt["desired_spec_sha256"] == summary["desired_spec_sha256"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("resources", {"requests": {"cpu": "1"}}),
        ("terminationMessagePath", "/foreign/path"),
        ("terminationMessagePolicy", "FallbackToLogsOnError"),
        ("env", []),
        ("lifecycle", {}),
    ],
)
def test_nondefault_or_unknown_materializer_fields_still_refused(prepared, key, value):
    current = original(prepared, "gpu-platform-api")
    current["spec"]["template"]["spec"]["initContainers"][0][key] = value
    before = copy.deepcopy(current)
    with pytest.raises(ValueError, match="PilotDeploymentProjectionDrift"):
        runtime.prepare_deployment(current, **options(current))
    assert current == before
