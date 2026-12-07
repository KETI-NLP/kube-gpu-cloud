"""Package controller-only modules with the cached runtime controller image for offline Helm upgrades."""

import argparse
import hashlib
import shutil
from pathlib import Path

MODULES = (
    "admit_user_serving",
    "pilot_maintenance_admission",
    "author_original_native_template",
    "exact_artifact_files",
    "prepare_original_native_inputs",
    "prepare_runtime_controller_input",
    "run_original_native_operator",
    "run_helm_runtime_controller",
    "runtime_gateway_preflight",
    "runtime_reviewed_host_preparation",
    "runtime_host_relay_client",
    "runtime_host_relay_transport",
    "runtime_node_identity",
    "runtime_gpu_inventory",
    "runtime_operator_credentials",
    "runtime_controller_access",
    "check_runtime_host_replay",
    "runtime_executor_evidence",
    "runtime_host_input_records",
    "runtime_scheduled_observer_factory",
    "render_nri_s1_live_session",
    "runtime_compact_observer",
    "runtime_support_capacity",
    "render_live_observation_publisher",
    "publish_live_observation",
    "nri_s1_live_session_lifecycle",
    "probe_nri_s1_host_impact",
    "runtime_operator_native_session",
    "runtime_nvidia_serving",
    "runtime_dra_selection",
    "runtime_original_installer_port",
    "runtime_original_installer_startup",
    "runtime_s1_publication",
    "runtime_original_start_review",
    "runtime_start_dispatch",
)


def package(output):
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "deploy/runtime-controller", output)
    # This code lives in the reviewed image. A chart-only controller update must
    # not pair a new S1 verifier with an older native producer.
    frame = root / "scripts/runtime_original_native_frame.py"
    (output / "native-frame.sha256").write_text(hashlib.sha256(frame.read_bytes()).hexdigest())
    journal = root / "packages/agent/src/gpu_platform_agent/runtime_first_bootstrap_journal.py"
    (output / "installed-journal.sha256").write_text(
        hashlib.sha256(journal.read_bytes()).hexdigest()
    )
    modules = output / "modules"
    modules.mkdir()
    for module in MODULES:
        shutil.copyfile(root / "scripts" / (module + ".py"), modules / (module + ".py"))
    publisher = output / "publisher"
    publisher.mkdir()
    shutil.copyfile(
        root / "packages/cli/src/gpu_platform_cli/usage_publisher.py",
        publisher / "usage_publisher.py",
    )
    # Ship the exact HTTP client that supports authenticated usage drafts.
    client = root / "packages/client/src/gpu_platform_client"
    for name in ("__init__.py", "client.py", "loopback_tls.py"):
        shutil.copyfile(client / name, publisher / name)
    contracts = output / "contracts"
    contracts.mkdir()
    for name in ("workload_bindings", "serving_scopes", "serving_resources"):
        shutil.copyfile(
            root / "packages/contracts/src/gpu_platform_contracts" / f"{name}.py",
            contracts / f"{name}.py",
        )
    shutil.copyfile(
        root / "packages/contracts/src/gpu_platform_contracts/serving_gateway.py",
        contracts / "serving_gateway.py",
    )
    shutil.copyfile(
        root / "packages/server/src/gpu_platform/adapters/serving_gateway_network.py",
        contracts / "serving_gateway_network.py",
    )
    shutil.copyfile(
        root / "packages/server/src/gpu_platform/adapters/user_lws.py",
        contracts / "user_lws.py",
    )
    shutil.copyfile(
        root / "packages/server/src/gpu_platform/domain/serving_metering.py",
        contracts / "serving_metering.py",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
