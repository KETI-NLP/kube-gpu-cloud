"""Package an existing platform API Deployment with the verified recovery modules."""

import argparse
import copy
import json
import shutil
from pathlib import Path


def package(baseline: Path, output: Path, *, current_release=False):
    deployment = json.loads(baseline.read_bytes())
    metadata = deployment["metadata"]
    if (
        deployment["apiVersion"] != "apps/v1"
        or deployment["kind"] != "Deployment"
        or metadata["name"] != "gpu-platform-api"
        or metadata.get("ownerReferences")
        or metadata.get("deletionTimestamp")
    ):
        raise ValueError("Expected one live, top-level platform API Deployment")
    containers = deployment["spec"]["template"]["spec"]["containers"]
    (product,) = (container for container in containers if container["name"] == "product")
    original_spec = copy.deepcopy(deployment["spec"])
    volume_name = "host-only-incident-verifier"
    review_volume_name = "incident-review-bundles"
    if current_release:
        if (
            metadata.get("annotations", {}).get("meta.helm.sh/release-name")
            != "gp-central-host-only-recovery"
        ):
            raise ValueError("Unexpected API Helm release")
        pod = deployment["spec"]["template"]["spec"]
        (volume,) = [v for v in pod["volumes"] if v["name"] == volume_name]
        if not volume["configMap"]["name"].startswith("gp-central-recovery-"):
            raise ValueError("Unexpected API module volume")
        pod["volumes"].remove(volume)
        review_volumes = [v for v in pod["volumes"] if v["name"] == review_volume_name]
        if len(review_volumes) > 1:
            raise ValueError("Unexpected duplicate incident review volumes")
        for rv in review_volumes:
            if not rv["configMap"]["name"].startswith("gp-central-reviews-"):
                raise ValueError("Unexpected API incident review volume")
            pod["volumes"].remove(rv)
        product["volumeMounts"] = [
            m for m in product["volumeMounts"] if m["name"] not in (volume_name, review_volume_name)
        ]
    elif any(
        m["name"] in (volume_name, review_volume_name) for m in product.get("volumeMounts", [])
    ):
        raise ValueError("Use --current-release for the installed deployment")
    annotations = dict(metadata.get("annotations", {}))
    for key in (
        "kubectl.kubernetes.io/last-applied-configuration",
        "deployment.kubernetes.io/revision",
    ):
        annotations.pop(key, None)
    view = dict(
        apiVersion=deployment["apiVersion"],
        kind=deployment["kind"],
        uid=metadata["uid"],
        metadata=dict(
            name=metadata["name"],
            namespace=metadata["namespace"],
            labels=metadata.get("labels", {}),
            annotations=annotations,
        ),
        spec=deployment["spec"],
    )
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "deploy/central-recovery", output)
    if current_release:
        (output / "current-spec.json").write_text(json.dumps(original_spec))
    (output / "baseline.json").write_text(json.dumps(view))
    modules = output / "modules"
    modules.mkdir()
    for table, name in (
        ("contracts", "incident_custody"),
        ("contracts", "serving_gateway"),
        ("evidence", "incident_host_only_closure"),
        ("evidence", "incident_pre_native_closure"),
    ):
        source = root / f"packages/{table}/src/gpu_platform_{table}/{name}.py"
        shutil.copyfile(source, modules / source.name)
    application = root / "packages/server/src/gpu_platform/application"
    for part in ("resolution", "maintenance", "reboot", "pre_native"):
        source = application / f"serving_incident_{part}.py"
        shutil.copyfile(source, modules / source.name)
    source = application.parent / "adapters/postgres/serving_invocations.py"
    shutil.copyfile(source, modules / source.name)
    source = application.parent / "adapters/postgres/serving_incidents.py"
    shutil.copyfile(source, modules / "postgres_serving_incidents.py")
    for part in ("serving_gateway_network", "user_serving_placement"):
        source = application.parent / "adapters" / f"{part}.py"
        shutil.copyfile(source, modules / source.name)
    for layer, module in (
        ("domain", "serving_metering"),
        ("application", "user_invocations"),
        ("application", "user_serving_routes"),
    ):
        source = application.parent / layer / f"{module}.py"
        shutil.copyfile(source, modules / source.name)
    for layer in ("adapters/postgres", "application", "transport"):
        source = application.parent / layer / "serving_observations.py"
        shutil.copyfile(source, modules / f"{source.parent.name}_serving_observations.py")
    for layer, name in (
        ("application", "serving_metering"),
        ("transport", "serving_metering"),
        ("adapters/postgres", "allocation_authority"),
        ("adapters/postgres", "release_authority"),
    ):
        source = application.parent / layer / f"{name}.py"
        shutil.copyfile(source, modules / f"{source.parent.name}_{name}.py")
    for part in ("application", "transport"):
        source = application.parent / part / "serving_scopes.py"
        shutil.copyfile(source, modules / f"{part}_serving_scopes.py")

    # Some modules share a basename across the server, contracts and evidence packages.
    paths = []
    for package, names in (
        (
            "gpu_platform_contracts",
            (
                "serving_scopes",
                "serving_resources",
                "workload_bindings",
                "serving_incidents",
                "serving_engine_profiles",
            ),
        ),
        (
            "gpu_platform_evidence",
            (
                "dra_claim",
                "dra_cancellation",
                "dra_allocator_transition",
                "allocation_authority",
                "incident_device_epoch",
            ),
        ),
        (
            "gpu_platform/adapters",
            (
                "lws_runtime",
                "user_lws",
                "user_lws_runtime",
                "serving_graph",
                "serving_scope_resources",
                "user_gateway",
                "user_serving_catalog",
            ),
        ),
        ("gpu_platform/transport", ("user_serving",)),
        (
            "gpu_platform/application",
            (
                "serving_incident_driver",
                "serving_incident_device_epoch",
                "serving_incident_task_return",
                "serving_incident_claim_cancel",
                "admission",
                "serving_reservations",
                "serving_groups",
                "serving_release_candidates",
                "budget_preview",
                "serving",
            ),
        ),
        (
            "gpu_platform/adapters/postgres",
            (
                "credit_execution",
                "accounting",
                "credit_management",
                "policy",
                "reservation_evidence",
                "serving_scopes",
                "serving_groups",
            ),
        ),
        (
            "gpu_platform/domain",
            (
                "serving_resource_budget",
                "serving_scopes",
                "serving_incident_scope",
                "serving_backends",
                "serving_dra_release",
            ),
        ),
    ):
        project = {"gpu_platform_contracts": "contracts", "gpu_platform_evidence": "evidence"}.get(
            package, "server"
        )
        for name in names:
            path = f"{package}/{name}.py"
            filename = path.replace("/", "__")
            shutil.copyfile(root / "packages" / project / "src" / path, modules / filename)
            paths.append({"filename": filename, "path": path})
    (output / "dra-module-paths.json").write_text(json.dumps(paths))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--current-release", action="store_true")
    args = parser.parse_args()
    package(args.baseline, args.output, current_release=args.current_release)
