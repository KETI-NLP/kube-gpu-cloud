"""Offline first-team support envelope and acceptance-run planning."""

import hashlib
import json
import os
import re
import stat
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment import _safe_path, _write_new

SPEC_CONTRACT = "gpu-platform-pilot-support-spec/v1"
GATE_CONTRACT = "gpu-platform-pilot-gates/v1"
PLAN_CONTRACT = "gpu-platform-pilot-acceptance-plan/v1"
BUNDLE_CONTRACT = "gpu-platform-pilot-acceptance-bundle/v1"
MAX_FILE = 8 * 1024 * 1024
MAX_INTEGER = 10**12
SHA256 = re.compile(r"[0-9a-f]{64}")

ENVIRONMENT_IDS = tuple(f"ENV-{number:02d}" for number in range(1, 12))
PREREQUISITE_GATES = ("P1-O3", "P1-V1", "P1-V2", "P2-D1")
TARGET_FIELDS = (
    "tenant_count",
    "team_count",
    "project_count",
    "user_count",
    "worker_nodes",
    "gpu_nodes",
    "gpus_per_node",
    "max_queued_workloads",
    "max_concurrent_training_groups",
    "max_concurrent_serving_groups",
    "training_nodes",
    "training_gpus_per_rank",
    "training_max_seconds",
    "serving_nodes",
    "serving_gpus_per_rank",
    "serving_max_seconds",
    "invocation_slots_per_group",
)
OBJECTIVE_FIELDS = (
    "api_p95_ms",
    "invocation_p95_ms",
    "state_lag_seconds",
    "eta_freshness_seconds",
    "revocation_seconds",
)
RETENTION_FIELDS = (
    "raw_bytes_per_source",
    "raw_total_bytes",
    "raw_seconds",
    "audit_seconds",
)
RECOVERY_FIELDS = ("rpo_seconds", "rto_seconds")
BUDGET_FIELDS = (
    "repetitions",
    "training_group_runs",
    "serving_group_runs",
    "fault_injection_runs",
    "upgrade_runs",
    "backup_restore_runs",
    "upgrade_seconds_per_run",
    "setup_cleanup_seconds_per_run",
    "gpu_seconds",
    "wall_seconds",
    "namespaces",
)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate acceptance JSON key")
            value[key] = item
        return value

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError("invalid acceptance JSON") from None


def _file(path, maximum=MAX_FILE):
    path = _safe_path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("acceptance input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("non-writable regular acceptance input required")
        raw = os.read(descriptor, maximum + 1)
        if len(raw) > maximum:
            raise ValueError("acceptance input is too large")
        return path, raw
    finally:
        os.close(descriptor)


def _section(value, name, fields):
    section = value.get(name)
    if not isinstance(section, dict) or set(section) != set(fields):
        raise ValueError(f"exact {name} fields required")
    result = {}
    for field in fields:
        item = section[field]
        if item is not None and (
            isinstance(item, bool) or not isinstance(item, int) or item < 1 or item > MAX_INTEGER
        ):
            raise ValueError(f"positive integer or null required for {name}.{field}")
        result[field] = item
    return result


def _reference(value, *, status_key, accepted):
    if (
        not isinstance(value, dict)
        or set(value) != {status_key, "evidence_file", "evidence_sha256"}
        or value[status_key] not in accepted
    ):
        raise ValueError("invalid acceptance evidence reference")
    status = value[status_key]
    if status in {"unresolved", "blocked"}:
        if value["evidence_file"] is not None or value["evidence_sha256"] is not None:
            raise ValueError("unresolved acceptance input cannot claim evidence")
        return {status_key: status, "evidence_file": None, "evidence_sha256": None}
    if not isinstance(value["evidence_file"], str):
        raise ValueError("acceptance evidence path required")
    path, raw = _file(Path(value["evidence_file"]))
    digest = value["evidence_sha256"]
    if not isinstance(digest, str) or SHA256.fullmatch(digest) is None or _sha(raw) != digest:
        raise ValueError("acceptance evidence hash mismatch")
    return {status_key: status, "evidence_file": str(path), "evidence_sha256": digest}


def _normalize_spec(value):
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "contract",
            "envelope_id",
            "revision",
            "target",
            "objectives",
            "retention",
            "recovery",
            "test_budget",
            "environment",
        }
        or value["contract"] != SPEC_CONTRACT
        or not isinstance(value["revision"], int)
        or isinstance(value["revision"], bool)
        or value["revision"] < 1
        or value["revision"] > MAX_INTEGER
    ):
        raise ValueError("exact pilot support specification required")
    try:
        if str(UUID(value["envelope_id"])) != value["envelope_id"]:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError("canonical support envelope UUID required") from None
    environment = value["environment"]
    if not isinstance(environment, dict) or set(environment) != set(ENVIRONMENT_IDS):
        raise ValueError("ENV-01 through ENV-11 are required")
    result = {
        "contract": SPEC_CONTRACT,
        "envelope_id": value["envelope_id"],
        "revision": value["revision"],
        "target": _section(value, "target", TARGET_FIELDS),
        "objectives": _section(value, "objectives", OBJECTIVE_FIELDS),
        "retention": _section(value, "retention", RETENTION_FIELDS),
        "recovery": _section(value, "recovery", RECOVERY_FIELDS),
        "test_budget": _section(value, "test_budget", BUDGET_FIELDS),
        "environment": {
            name: _reference(
                environment[name], status_key="status", accepted={"resolved", "unresolved"}
            )
            for name in ENVIRONMENT_IDS
        },
    }
    return result


def _support_spec(path):
    path, raw = _file(path)
    return path, raw, _normalize_spec(_json(raw))


def _normalize_gates(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"contract", "gates"}
        or value["contract"] != GATE_CONTRACT
        or not isinstance(value["gates"], dict)
        or set(value["gates"]) != set(PREREQUISITE_GATES)
    ):
        raise ValueError("exact pilot prerequisite gate register required")
    gates = {
        name: _reference(
            value["gates"][name], status_key="status", accepted={"accepted", "blocked"}
        )
        for name in PREREQUISITE_GATES
    }
    return {"contract": GATE_CONTRACT, "gates": gates}


def _gate_register(path):
    path, raw = _file(path)
    return path, raw, _normalize_gates(_json(raw))


def _missing(section, name):
    return [f"{name}.{key}" for key, value in section.items() if value is None]


def _minimum_budget(target, budget, recovery):
    keys = (
        "project_count",
        "max_concurrent_training_groups",
        "max_concurrent_serving_groups",
        "training_nodes",
        "training_gpus_per_rank",
        "training_max_seconds",
        "serving_nodes",
        "serving_gpus_per_rank",
        "serving_max_seconds",
    )
    budget_parameters = (
        "repetitions",
        "upgrade_seconds_per_run",
        "setup_cleanup_seconds_per_run",
    )
    if (
        any(target[key] is None for key in keys)
        or any(budget[key] is None for key in budget_parameters)
        or recovery["rto_seconds"] is None
    ):
        return None
    repetitions = budget["repetitions"]
    training_runs = repetitions * (
        target["project_count"] + target["max_concurrent_training_groups"]
    )
    serving_runs = repetitions * (target["project_count"] + target["max_concurrent_serving_groups"])
    fault_runs = 7 * repetitions
    training_group_gpu_seconds = (
        target["training_nodes"] * target["training_gpus_per_rank"] * target["training_max_seconds"]
    )
    serving_group_gpu_seconds = (
        target["serving_nodes"] * target["serving_gpus_per_rank"] * target["serving_max_seconds"]
    )
    setup_cleanup_seconds = budget["setup_cleanup_seconds_per_run"]
    gpu_seconds = (
        training_runs * training_group_gpu_seconds
        + serving_runs * serving_group_gpu_seconds
        + fault_runs * max(training_group_gpu_seconds, serving_group_gpu_seconds)
        + training_runs
        * target["training_nodes"]
        * target["training_gpus_per_rank"]
        * setup_cleanup_seconds
        + serving_runs
        * target["serving_nodes"]
        * target["serving_gpus_per_rank"]
        * setup_cleanup_seconds
        + fault_runs
        * max(
            target["training_nodes"] * target["training_gpus_per_rank"],
            target["serving_nodes"] * target["serving_gpus_per_rank"],
        )
        * setup_cleanup_seconds
    )
    total_runs = training_runs + serving_runs + fault_runs + repetitions + repetitions
    wall_seconds = (
        training_runs * target["training_max_seconds"]
        + serving_runs * target["serving_max_seconds"]
        + fault_runs * max(target["training_max_seconds"], target["serving_max_seconds"])
        + repetitions * budget["upgrade_seconds_per_run"]
        + repetitions * recovery["rto_seconds"]
        + total_runs * setup_cleanup_seconds
    )
    return {
        "training_group_runs": training_runs,
        "serving_group_runs": serving_runs,
        "fault_injection_runs": fault_runs,
        "upgrade_runs": repetitions,
        "backup_restore_runs": repetitions,
        "gpu_seconds": gpu_seconds,
        "wall_seconds": wall_seconds,
        "namespaces": target["project_count"]
        + target["max_concurrent_training_groups"]
        + target["max_concurrent_serving_groups"],
    }


def _compile(spec, gates):
    target = spec["target"]
    budget = spec["test_budget"]
    unresolved = []
    for name in ("target", "objectives", "retention", "recovery", "test_budget"):
        unresolved.extend(_missing(spec[name], name))
    unresolved.extend(
        name for name, item in spec["environment"].items() if item["status"] == "unresolved"
    )
    blocked = [name for name, item in gates["gates"].items() if item["status"] == "blocked"]
    constraints = []
    for field, expected in (("training_nodes", 2), ("serving_nodes", 2)):
        if target[field] is not None and target[field] != expected:
            constraints.append(f"target.{field}:current-contract-exactly-{expected}")
    for field, maximum in (
        ("training_gpus_per_rank", 1),
        ("training_max_seconds", 60),
        ("serving_gpus_per_rank", 1),
        ("serving_max_seconds", 870),
    ):
        if target[field] is not None and target[field] > maximum:
            constraints.append(f"target.{field}:exceeds-first-release-bound-{maximum}")
    for field, minimum in (("project_count", 2), ("user_count", 2)):
        if target[field] is not None and target[field] < minimum:
            constraints.append(f"target.{field}:whole-journey-requires-{minimum}")
    capacity_fields = (
        "gpu_nodes",
        "gpus_per_node",
        "max_concurrent_training_groups",
        "max_concurrent_serving_groups",
        "training_nodes",
        "training_gpus_per_rank",
        "serving_nodes",
        "serving_gpus_per_rank",
    )
    if all(target[field] is not None for field in capacity_fields):
        available = target["gpu_nodes"] * target["gpus_per_node"]
        required = (
            target["max_concurrent_training_groups"]
            * target["training_nodes"]
            * target["training_gpus_per_rank"]
            + target["max_concurrent_serving_groups"]
            * target["serving_nodes"]
            * target["serving_gpus_per_rank"]
        )
        if required > available:
            constraints.append("target.concurrent_gpu_capacity:insufficient")
    queue_fields = (
        "max_queued_workloads",
        "max_concurrent_training_groups",
        "max_concurrent_serving_groups",
    )
    if all(target[field] is not None for field in queue_fields) and target[
        "max_queued_workloads"
    ] < (target["max_concurrent_training_groups"] + target["max_concurrent_serving_groups"]):
        constraints.append("target.max_queued_workloads:below-concurrent-groups")
    minimum = _minimum_budget(target, budget, spec["recovery"])
    deficits = []
    if minimum is not None:
        for field, required in minimum.items():
            if budget[field] is None or budget[field] < required:
                deficits.append(f"test_budget.{field}:requires-at-least-{required}")
    blockers = sorted(
        [f"unresolved:{name}" for name in unresolved]
        + [f"gate:{name}" for name in blocked]
        + [f"constraint:{name}" for name in constraints]
        + [f"budget:{name}" for name in deficits]
    )
    return {
        "contract": PLAN_CONTRACT,
        "envelope_id": spec["envelope_id"],
        "revision": spec["revision"],
        "declared_ready_for_acceptance_run": not blockers,
        "support_accepted": False,
        "evidence_semantics_validated": False,
        "blockers": blockers,
        "minimum_test_budget": minimum,
        "declared_test_budget": budget,
        "required_prerequisite_gates": list(PREREQUISITE_GATES),
        "required_environment_inputs": list(ENVIRONMENT_IDS),
        "fault_scenarios": [
            "authorization-revocation",
            "deadline-drain",
            "source-gap",
            "database-outage",
            "worker-restart",
            "node-failure",
            "engine-failure",
        ],
        "cluster_contacted": False,
        "database_contacted": False,
        "host_changed": False,
    }


def acceptance_plan(spec_path: Path, gates_path: Path):
    _, _, spec = _support_spec(spec_path)
    _, _, gates = _gate_register(gates_path)
    return _compile(spec, gates)


def acceptance_bundle(spec_path: Path, gates_path: Path, output: Path):
    spec_path, spec_raw, spec = _support_spec(spec_path)
    gates_path, gates_raw, gates = _gate_register(gates_path)
    plan = _compile(spec, gates)
    files = {
        "support-spec.json": _canonical(spec),
        "gate-register.json": _canonical(gates),
        "acceptance-plan.json": _canonical(plan),
    }
    pinned = {
        "support_spec": {"path": str(spec_path), "sha256": _sha(spec_raw)},
        "gate_register": {"path": str(gates_path), "sha256": _sha(gates_raw)},
    }
    for name, item in spec["environment"].items():
        if item["status"] == "resolved":
            pinned[name] = {
                "path": item["evidence_file"],
                "sha256": item["evidence_sha256"],
            }
    for name, item in gates["gates"].items():
        if item["status"] == "accepted":
            pinned[name] = {
                "path": item["evidence_file"],
                "sha256": item["evidence_sha256"],
            }
    manifest = {
        "contract": BUNDLE_CONTRACT,
        "envelope_id": spec["envelope_id"],
        "revision": spec["revision"],
        "declared_ready_for_acceptance_run": plan["declared_ready_for_acceptance_run"],
        "support_accepted": False,
        "evidence_semantics_validated": False,
        "files": {name: _sha(raw) for name, raw in sorted(files.items())},
        "pinned_inputs": dict(sorted(pinned.items())),
        "cluster_contacted": False,
        "database_contacted": False,
        "host_changed": False,
    }
    manifest_raw = _canonical(manifest)
    output = _safe_path(output)
    created = []
    directory_created = False
    try:
        output.mkdir(mode=0o700)
        directory_created = True
        for name, raw in sorted(files.items()):
            _write_new(output / name, raw, 0o600)
            created.append(output / name)
        _write_new(output / "bundle.json", manifest_raw, 0o600)
        created.append(output / "bundle.json")
        descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except Exception:
        if directory_created:
            for path in reversed(created):
                path.unlink(missing_ok=True)
            try:
                output.rmdir()
            except OSError:
                pass
        raise
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest_raw),
        "envelope_id": spec["envelope_id"],
        "revision": spec["revision"],
        "declared_ready_for_acceptance_run": plan["declared_ready_for_acceptance_run"],
        "support_accepted": False,
        "evidence_semantics_validated": False,
        "blocker_count": len(plan["blockers"]),
        "cluster_contacted": False,
        "database_contacted": False,
        "host_changed": False,
    }


def verify_acceptance_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if not isinstance(expected_sha256, str) or SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("expected acceptance bundle SHA-256 required")
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o077
    ):
        raise ValueError("owner-private acceptance bundle directory required")
    manifest_path, manifest_raw = _file(directory / "bundle.json")
    if manifest_path.parent != directory or _sha(manifest_raw) != expected_sha256:
        raise ValueError("acceptance bundle manifest changed")
    manifest = _json(manifest_raw)
    manifest_fields = {
        "contract",
        "envelope_id",
        "revision",
        "declared_ready_for_acceptance_run",
        "support_accepted",
        "evidence_semantics_validated",
        "files",
        "pinned_inputs",
        "cluster_contacted",
        "database_contacted",
        "host_changed",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != manifest_fields
        or manifest.get("contract") != BUNDLE_CONTRACT
        or manifest.get("support_accepted") is not False
        or manifest.get("evidence_semantics_validated") is not False
        or manifest.get("cluster_contacted") is not False
        or manifest.get("database_contacted") is not False
        or manifest.get("host_changed") is not False
        or not isinstance(manifest.get("files"), dict)
        or not isinstance(manifest.get("pinned_inputs"), dict)
        or set(manifest["files"])
        != {"support-spec.json", "gate-register.json", "acceptance-plan.json"}
        or {path.name for path in directory.iterdir()} != set(manifest["files"]) | {"bundle.json"}
    ):
        raise ValueError("invalid acceptance bundle manifest")
    for name, digest in manifest["files"].items():
        _, raw = _file(directory / name)
        if not isinstance(digest, str) or SHA256.fullmatch(digest) is None or _sha(raw) != digest:
            raise ValueError("acceptance bundle file changed")
    for item in manifest["pinned_inputs"].values():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise ValueError("invalid pinned acceptance input")
        _, raw = _file(Path(item["path"]))
        if _sha(raw) != item["sha256"]:
            raise ValueError("pinned acceptance input changed")
    spec = _normalize_spec(_json(_file(directory / "support-spec.json")[1]))
    gates = _normalize_gates(_json(_file(directory / "gate-register.json")[1]))
    plan = _json(_file(directory / "acceptance-plan.json")[1])
    expected_pins = {"support_spec", "gate_register"}
    expected_pins.update(
        name for name, item in spec["environment"].items() if item["status"] == "resolved"
    )
    expected_pins.update(
        name for name, item in gates["gates"].items() if item["status"] == "accepted"
    )
    if set(manifest["pinned_inputs"]) != expected_pins:
        raise ValueError("exact pinned acceptance inputs required")
    _, source_spec_raw = _file(Path(manifest["pinned_inputs"]["support_spec"]["path"]))
    _, source_gates_raw = _file(Path(manifest["pinned_inputs"]["gate_register"]["path"]))
    if (
        _normalize_spec(_json(source_spec_raw)) != spec
        or _normalize_gates(_json(source_gates_raw)) != gates
    ):
        raise ValueError("pinned acceptance source binding changed")
    for name in ENVIRONMENT_IDS:
        if spec["environment"][name]["status"] == "resolved" and manifest["pinned_inputs"][
            name
        ] != {
            "path": spec["environment"][name]["evidence_file"],
            "sha256": spec["environment"][name]["evidence_sha256"],
        }:
            raise ValueError("environment evidence binding changed")
    for name in PREREQUISITE_GATES:
        if gates["gates"][name]["status"] == "accepted" and manifest["pinned_inputs"][name] != {
            "path": gates["gates"][name]["evidence_file"],
            "sha256": gates["gates"][name]["evidence_sha256"],
        }:
            raise ValueError("prerequisite evidence binding changed")
    if _compile(spec, gates) != plan:
        raise ValueError("acceptance plan changed")
    if (
        manifest.get("envelope_id") != spec["envelope_id"]
        or manifest.get("revision") != spec["revision"]
        or manifest.get("declared_ready_for_acceptance_run")
        != plan["declared_ready_for_acceptance_run"]
    ):
        raise ValueError("acceptance bundle binding changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "envelope_id": spec["envelope_id"],
        "revision": spec["revision"],
        "declared_ready_for_acceptance_run": plan["declared_ready_for_acceptance_run"],
        "support_accepted": False,
        "evidence_semantics_validated": False,
        "files_verified": len(manifest["files"]) + 1,
        "pinned_inputs_verified": len(manifest["pinned_inputs"]),
        "cluster_contacted": False,
        "database_contacted": False,
        "host_changed": False,
    }
