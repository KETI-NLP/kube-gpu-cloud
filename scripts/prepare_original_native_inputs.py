"""Assemble independent inputs for the existing original SSH/native pair.

Preparation only: no SSH, credential issuance, source registration, S1, GPU or
accounting. Never rebase a retained packet or adopt an old live owner. The live
pair/native frame must recheck all identities, current authority and real FDs.
"""

import argparse
import base64
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.nri_s1_review import validate_pilot_target
from gpu_platform_agent.runtime_member_compile import prepare_template
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import ObjectRef
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import shape

from scripts import runtime_original_native_frame as frame
from scripts.exact_artifact_files import read_private
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_operator_native_pair import bind_rows
from scripts.runtime_original_installer_startup import packet

PROFILE = "gpu-platform-original-native-input-preparation/v1"
PRIVATE_FIELDS = frozenset(
    {
        "bootstrap_token",
        "operator_token",
        "native_token",
        "bootstrap_ca_hex",
        "native_ca_hex",
        "observation_tls",
        "operating_tls",
        "server_key_hex",
        "controller_key_hex",
        "first_driver_code",
        "first_driver_sha256",
        "bootstrap_journal_code",
        "bootstrap_journal_sha256",
        "driver_probe_code",
        "driver_probe_sha256",
    }
)


def check(value):
    if not value:
        raise ValueError("OriginalNativeInputPreparationRejected")


def public_only(value):
    if type(value) is dict:
        check(not (value.keys() & PRIVATE_FIELDS))
        for item in value.values():
            public_only(item)
    elif type(value) is list:
        for item in value:
            public_only(item)


def preparation_handler(runtime, *, node_owned):
    selected = runtime["runtime_class"]
    if selected["handler"] == "nvidia":
        # This template describes the installer's private preparation daemon.
        # Only the controller dispatches the workload via the registered NVIDIA class.
        check(node_owned and selected["object"]["name"] == "nvidia")
        return "gpu-platform"
    return selected["handler"]


def assemble_node(value, *, observed_at, remote_root=False, node_owned=False):
    """Pure join of separately authored facts, template and placement.

    The explicit new attempt determines only its private SSH stage. No path,
    template, namespace, source, pin or resource is repaired or retargeted.
    No fact/receipt here proves freshness, original custody or GPU authority.
    """
    value = json.loads(canonical(value))
    public_only(value)
    shape(
        value,
        "target attempt_id expected_subject executor_service_account first placement template template_inputs keys link_pin native bootstrap_connect_address route_expected manager_library",
    )
    check(type(observed_at) is datetime and observed_at.utcoffset() is not None)
    validate_pilot_target(value["target"])
    profile = ServingPlacementProfile.model_validate(value["placement"])
    # The user Pod's workload account is NOT the native executor. Its explicit
    # current name/UID is supplied independently; this parses metadata only.
    executor = ObjectRef.model_validate(value["executor_service_account"])
    check(profile.runtime.issued_at <= observed_at < profile.runtime.expires_at)
    runtime = profile.runtime.model_dump(mode="json")
    target, first, inputs = value["target"], value["first"], value["template_inputs"]
    check(runtime["cluster_uid"] == target["cluster_uid"])
    check(
        runtime["namespace"]
        == dict(name=target["trial_namespace"], uid=target["trial_namespace_uid"])
    )
    nodes = [n for n in runtime["nodes"] if n["uid"] == target["node_uid"]]
    check(
        len(nodes) == 1
        and nodes[0]["name"] == target["node"]
        and nodes[0]["architecture"] == target["architecture"]
    )
    check(type(value["expected_subject"]) is str and 0 < len(value["expected_subject"]) <= 256)
    attempt = UUID(value["attempt_id"])
    check(str(attempt) == value["attempt_id"])
    for key in ("original_manager", "original_kubelet"):
        check(first[key]["boot_id"] == target["boot_id"])
    template = prepare_template(value["template"], remote_root=remote_root)
    check(
        template["prefix"] == first["prefix"]
        and template["handler"] == preparation_handler(runtime, node_owned=node_owned)
    )
    execution = template["execution"]
    check(
        execution["gpu"]["mapping"]["scope"]
        == {k: target[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    )
    native = execution["kubernetes"]
    check(all(native[k] == v for k, v in value["native"].items()))
    check(
        native["cluster_uid"] == runtime["cluster_uid"]
        and native["namespace"] == runtime["namespace"]["name"]
        and native["namespace_uid"] == runtime["namespace"]["uid"]
    )
    shape(value["native"], "server connect_address ca_sha256")
    selected = dict(
        layout=dict(directory_pins=inputs["existing_runtime_layout"]),
        keys=value["keys"],
        pause=inputs["pause"],
        user_archive=dict(destination=inputs["application_image"]["archive"]),
        source_inputs=inputs["source_inputs"],
        link_pin=value["link_pin"],
    )
    check(frame.bind_original_assets(execution, selected) == execution)
    result = dict(
        attempt_id=str(attempt),
        prefix=first["prefix"],
        manifest_sha256=first["manifest_sha256"],
        target=target,
        expected_subject=value["expected_subject"],
        executor_subject="system:serviceaccount:"
        + runtime["namespace"]["name"]
        + ":"
        + executor.name,
        stage="/run/gp-original-ssh-stage-" + attempt.hex,
        bootstrap_connect_address=value["bootstrap_connect_address"],
        native=value["native"],
        user_runtime=runtime,
        template=template,
        template_stage=inputs["template_stage"],
        static=dict(
            runtime_config_base64=inputs["static_runtime_config_base64"],
            infrastructure=execution["infrastructure"],
            GPU_mapping=execution["gpu"]["mapping"],
        ),
        application_image=inputs["application_image"],
        image_store=inputs["image_store"],
        source_inputs=selected,
        route_expected=value["route_expected"],
        independent_native_root_pin=first["native_root"]["pin"],
        resources=inputs["resources"],
        kubelet_facts=inputs["kubelet_facts"],
        manager_library=value["manager_library"]["path"],
        manager_library_sha256=value["manager_library"]["sha256"],
        **{
            k: first[k]
            for k in (
                "files",
                "caller",
                "original_manager",
                "original_kubelet",
                "original_cgroup_namespace",
                "primary_endpoint",
            )
        },
    )
    if "primary_path_pin" in first:
        result["primary_path_pin"] = frame.selected_primary_socket(first)["pin"]
    # Reuse full existing image/config/transport/code validation. The result is
    # an uncredentialed declaration, NOT a complete runnable bootstrap packet.
    check(frame.first_runtime_config(result) == base64.b64decode(template["runtime_config_base64"]))
    packet(result)
    return result


def assemble_pair(value, *, observed_at, remote_root=False, host_relay=False, starter_subject=None):
    value = json.loads(canonical(value))
    shape(value, "profile rows nodes")
    check(value["profile"] == PROFILE and type(value["nodes"]) is dict)
    public_only(value)
    inputs = {
        name: assemble_node(
            v,
            observed_at=observed_at,
            remote_root=remote_root,
            node_owned=host_relay and starter_subject is not None,
        )
        for name, v in value["nodes"].items()
    }
    check(all(name == v["target"]["node"] for name, v in inputs.items()))
    for row in value["rows"]:
        node = inputs[row["name"]]
        if starter_subject is None:
            check(row["expected"]["executor_subject"] == node["expected_subject"])
        else:
            check(host_relay and node["expected_subject"] == starter_subject)
            check(starter_subject != node["executor_subject"])
            check(row["expected"]["executor_subject"] == node["executor_subject"])
    rows = bind_rows(value["rows"], inputs, host_relay=host_relay)
    profiles = [v["placement"] for v in value["nodes"].values()]
    check(len(profiles) == 2 and profiles[0] == profiles[1])
    executors = [v["executor_service_account"] for v in value["nodes"].values()]
    check(executors[0] == executors[1])
    return dict(profile=PROFILE, rows=rows, inputs=inputs)


def publish(value, directory, *, observed_at, remote_root=False):
    prepared = assemble_pair(value, observed_at=observed_at, remote_root=remote_root)
    root = create_directory(Path(directory))
    pin = directory_pin(root)
    current_directory(root, pin)
    _write_new(root / "prepared.json", canonical(prepared), 0o600)
    receipt = dict(
        profile=PROFILE,
        prepared_sha256=digest(prepared),
        nodes=2,
        credentials_issued_or_recorded=False,
        SSH_launched=False,
        S1_or_GPU_or_accounting_authority=False,
    )
    current_directory(root, pin)
    _write_new(root / "receipt.json", canonical(receipt), 0o600)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    current_directory(root, pin)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument(
        "--author",
        action="store_true",
        help="Author templates from explicit independent facts first; still preparation only",
    )
    parser.add_argument(
        "--remote-root", action="store_true", help="Check declared remote root pins in preparation"
    )
    args = parser.parse_args(argv)
    try:
        raw = read_private(args.input, maximum=8 * 1048576)
        check(hashlib.sha256(raw).hexdigest() == args.input_sha256)
        value = decode_json(raw, PROFILE)
        observed_at = datetime.now(UTC)
        if args.author:
            from scripts.author_original_native_template import author_pair

            value = author_pair(value, observed_at=observed_at, remote_root=args.remote_root)
        result = publish(
            value, args.directory, observed_at=observed_at, remote_root=args.remote_root
        )
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0
    except (Exception, KeyboardInterrupt):
        # Never echo private input or exception text. Partial output is retained.
        print(
            json.dumps(dict(profile=PROFILE, state="Rejected", automatic_retry=False)), flush=True
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
