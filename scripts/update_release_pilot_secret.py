"""CAS-update only the release/auth/TLS fields of an existing pilot Secret.

Ordinary release updates preserve database credentials, cursor material,
bootstrap input and serving catalogs byte-for-byte. Credential rotation uses a
separate pinned prepare helper. Secret values are never printed.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from psycopg.conninfo import conninfo_to_dict

MAX_RESPONSE = 4 * 1024 * 1024
SECRET = "gpu-platform-private-inputs"
REPLACED = {"release.json", "oidc-ca.pem", "api-ca.pem", "api.crt", "api.key"}
CREDENTIAL_KEYS = {
    "migration.dsn",
    "api.dsn",
    "worker.dsn",
    "user-serving-worker.dsn",
    "serving-scope-worker.dsn",
    "api.crt",
    "api.key",
    "cursor.secret",
}


def _data_sha256(data: dict) -> str:
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def prepare_rotated_credentials(
    current: dict,
    desired_data: dict,
    *,
    namespace: str,
    expected_uid: str,
    expected_original_data_sha256: str,
    replace_api_ca: bool = False,
) -> tuple[dict, dict]:
    """Prepare one exact Secret CAS request; snapshots are not live authorization.

    The first return value contains private credentials. Only the second value is
    suitable for logging. No DB operation, Kubernetes request or retry is made.
    """
    metadata = current.get("metadata", {})
    data = current.get("data")
    if not isinstance(metadata, dict) or not isinstance(data, dict):
        raise ValueError("PilotCredentialSecretChanged")
    check(type(replace_api_ca) is bool, "PilotCredentialCaReplacementInvalid")
    check(current.get("immutable", False) is False, "PilotCredentialSecretImmutable")
    changed_keys = CREDENTIAL_KEYS | ({"api-ca.pem"} if replace_api_ca else set())
    check(
        current.get("apiVersion") == "v1"
        and current.get("kind") == "Secret"
        and current.get("type") == "Opaque"
        and metadata.get("name") == SECRET
        and metadata.get("namespace") == namespace
        and metadata.get("uid") == expected_uid
        and isinstance(metadata.get("resourceVersion"), str)
        and metadata["resourceVersion"]
        and not metadata.get("deletionTimestamp")
        and isinstance(data, dict)
        and isinstance(desired_data, dict)
        and set(data) == set(desired_data)
        and CREDENTIAL_KEYS | {"config.json"} <= set(data),
        "PilotCredentialSecretChanged",
    )
    state = (
        "desired"
        if data == desired_data
        else "original"
        if _data_sha256(data) == expected_original_data_sha256
        else None
    )
    check(state is not None, "PilotCredentialSecretDrift")
    try:
        before = json.loads(decoded(data, "config.json"))
        after = json.loads(decoded(desired_data, "config.json"))
        preserved = copy.deepcopy(before)
        preserved["api_tls"]["certificate_sha256"] = after["api_tls"]["certificate_sha256"]
    except (ValueError, TypeError, KeyError):
        raise ValueError("PilotCredentialConfigChanged") from None
    check(
        before.get("schema_version") == after.get("schema_version") == SCHEMA_VERSION
        and before.get("contract") == after.get("contract") == "gpu-platform-pilot-deployment/v1"
        and preserved == after
        and all(
            data[key] == desired_data[key]
            for key in data
            if key not in changed_keys | {"config.json"}
        )
        and after["api_tls"]["certificate_sha256"]
        == hashlib.sha256(decoded(desired_data, "api.crt")).hexdigest(),
        "PilotCredentialConfigChanged",
    )
    try:
        for name in CREDENTIAL_KEYS:
            if not name.endswith(".dsn"):
                continue
            previous_dsn = conninfo_to_dict(decoded(data, name).decode().strip())
            desired_dsn = conninfo_to_dict(decoded(desired_data, name).decode().strip())
            check(
                {k: v for k, v in previous_dsn.items() if k != "password"}
                == {k: v for k, v in desired_dsn.items() if k != "password"},
                "PilotCredentialDsnScopeChanged",
            )
    except Exception:
        raise ValueError("PilotCredentialDsnScopeChanged") from None
    request = copy.deepcopy(current)
    request["data"] = copy.deepcopy(desired_data)
    return request, {
        "state": state,
        "secret_uid": expected_uid,
        "resource_version": metadata["resourceVersion"],
        "desired_data_sha256": _data_sha256(desired_data),
        "non_credential_values_preserved": True,
        "api_ca_replacement_requested": replace_api_ca,
        "database_passwords_verified": False,
        "existing_sessions_revoked": False,
        "cluster_mutation_performed": False,
    }


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def private_file(path: Path) -> None:
    info = path.lstat()
    check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and not info.st_mode & 0o077,
        "owner-private kubeconfig required",
    )


def command(args: list[str], *, runner=subprocess.run, body: bytes | None = None) -> bytes:
    result = runner(
        args,
        input=body,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=20,
        check=False,
    )
    check(result.returncode == 0, "Kubernetes request failed")
    check(len(result.stdout) <= MAX_RESPONSE, "Kubernetes response too large")
    return result.stdout


def object_get(base: list[str], path: str, *, runner=subprocess.run) -> dict:
    try:
        value = json.loads(command([*base, "get", "--raw", path], runner=runner))
    except json.JSONDecodeError:
        raise ValueError("invalid Kubernetes response") from None
    check(isinstance(value, dict), "invalid Kubernetes response")
    return value


def rendered_secret(directory: Path) -> dict:
    value = json.loads((directory / "20-migrate.json").read_bytes())
    matches = [
        item
        for item in value.get("items", [])
        if item.get("kind") == "Secret" and item.get("metadata", {}).get("name") == SECRET
    ]
    check(len(matches) == 1, "rendered pilot Secret required")
    return matches[0]


def decoded(data: dict, name: str) -> bytes:
    try:
        return base64.b64decode(data[name], validate=True)
    except (KeyError, ValueError):
        raise ValueError("invalid Secret data") from None


def write_new(path: Path, value: bytes) -> None:
    check(path.is_absolute() and path.is_relative_to(Path("/tmp")), "private /tmp output required")
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(value):
            written = os.write(descriptor, value[offset:])
            check(written > 0, "public CA write failed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def prepare(current: dict, candidate: dict, namespace: str, expected_uid: str) -> tuple[dict, dict]:
    metadata = current.get("metadata", {})
    check(
        current.get("apiVersion") == "v1"
        and current.get("kind") == "Secret"
        and current.get("type") == "Opaque"
        and metadata.get("name") == SECRET
        and metadata.get("namespace") == namespace
        and metadata.get("uid") == expected_uid
        and isinstance(metadata.get("resourceVersion"), str)
        and not metadata.get("deletionTimestamp"),
        "current pilot Secret identity changed",
    )
    current_data = current.get("data")
    candidate_data = candidate.get("data")
    if not isinstance(current_data, dict) or not isinstance(candidate_data, dict):
        raise ValueError("Secret data required")
    check(REPLACED | {"config.json"} <= set(candidate_data), "rendered auth material incomplete")
    check(
        {"config.json", "release.json", "db-ca.pem", "api.crt", "api.key"} <= set(current_data),
        "current pilot Secret incomplete",
    )
    current_config = json.loads(decoded(current_data, "config.json"))
    candidate_config = json.loads(decoded(candidate_data, "config.json"))
    if not isinstance(current_config, dict) or not isinstance(candidate_config, dict):
        raise ValueError("pilot config contract changed")
    check(
        current_config.get("contract") == "gpu-platform-pilot-deployment/v1"
        and current_config.get("schema_version") == SCHEMA_VERSION
        and candidate_config.get("contract") == current_config["contract"]
        and candidate_config.get("schema_version") == SCHEMA_VERSION,
        "pilot config contract changed",
    )
    merged_config = dict(current_config)
    for key in ("release", "oidc", "api_tls"):
        merged_config[key] = candidate_config[key]
    merged_data = dict(current_data)
    for key in REPLACED:
        merged_data[key] = candidate_data[key]
    merged_data["config.json"] = base64.b64encode(
        json.dumps(merged_config, sort_keys=True, separators=(",", ":")).encode()
    ).decode()
    merged_data.pop("route.token", None)
    request = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            key: metadata[key]
            for key in ("name", "namespace", "uid", "resourceVersion", "labels", "annotations")
            if key in metadata
        },
        "type": "Opaque",
        "data": merged_data,
    }
    summary = {
        "secret_uid": expected_uid,
        "resource_version_before": metadata["resourceVersion"],
        "release_manifest_sha256": hashlib.sha256(decoded(merged_data, "release.json")).hexdigest(),
        "oidc_ca_sha256": hashlib.sha256(decoded(merged_data, "oidc-ca.pem")).hexdigest(),
        "api_certificate_sha256": hashlib.sha256(decoded(merged_data, "api.crt")).hexdigest(),
        "database_ca_preserved": merged_data["db-ca.pem"] == current_data["db-ca.pem"],
        "dsn_values_preserved": all(
            merged_data.get(key) == value
            for key, value in current_data.items()
            if key.endswith(".dsn")
        ),
        "cursor_preserved": merged_data.get("cursor.secret") == current_data.get("cursor.secret"),
        "static_route_token_absent": "route.token" not in merged_data,
    }
    return request, summary


def update(args, *, runner=subprocess.run) -> dict:
    kubeconfig = Path(args.kubeconfig)
    private_file(kubeconfig)
    UUID(args.namespace_uid)
    UUID(args.secret_uid)
    candidate = rendered_secret(Path(args.bundle_directory))
    base = [
        "kubectl",
        "--kubeconfig",
        str(kubeconfig),
        "--context",
        args.context,
        "--request-timeout=10s",
    ]
    namespace = object_get(base, f"/api/v1/namespaces/{args.namespace}", runner=runner)
    check(
        namespace.get("metadata", {}).get("uid") == args.namespace_uid
        and not namespace.get("metadata", {}).get("deletionTimestamp"),
        "pilot namespace identity changed",
    )
    path = f"/api/v1/namespaces/{args.namespace}/secrets/{SECRET}"
    current = object_get(base, path, runner=runner)
    request, summary = prepare(current, candidate, args.namespace, args.secret_uid)
    replace = [*base, "replace", "--validate=strict", "-o", "name"]
    if args.dry_run:
        replace.append("--dry-run=server")
    replace.extend(["-f", "-"])
    output = command(replace, runner=runner, body=json.dumps(request).encode())
    check(output == f"secret/{SECRET}\n".encode(), "unexpected Kubernetes replace response")
    if args.api_ca_output:
        write_new(Path(args.api_ca_output), decoded(request["data"], "api-ca.pem"))
    if args.dry_run:
        return {**summary, "dry_run": True, "secret_mutated": False}
    after = object_get(base, path, runner=runner)
    check(after.get("metadata", {}).get("uid") == args.secret_uid, "pilot Secret UID changed")
    expected = request["data"]
    check(after.get("data") == expected, "pilot Secret data not current")
    return {
        **summary,
        "dry_run": False,
        "secret_mutated": True,
        "resource_version_after": after["metadata"]["resourceVersion"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="CAS-update an existing Kubernetes pilot Secret.")
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--context", default="local")
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--namespace-uid", required=True)
    parser.add_argument("--secret-uid", required=True)
    parser.add_argument("--bundle-directory", required=True)
    parser.add_argument("--api-ca-output")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    print(json.dumps(update(parser.parse_args()), sort_keys=True))


if __name__ == "__main__":
    main()
