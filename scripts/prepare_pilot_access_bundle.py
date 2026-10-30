"""Attach supplied access adapters to a copy of one already-rendered private pilot.

No new bootstrap identities, keys, tokens, RBAC, API calls or activation. The
source bundle is never edited; a receipt is published last in a new /tmp output.
"""

import argparse
import base64
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.install_release_pilot_bundle import load_bundle, read_private  # noqa: E402
from scripts.pilot_api_access_inputs import prepare  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    SCHEMA_VERSION,
    _private_output_directory,
    _runtime_secret_projection,
    _write_new,
)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def attach(directory, expected_sha256, access_inputs, output_directory):
    output_path = Path(output_directory)
    if (
        not output_path.is_absolute()
        or not output_path.is_relative_to(Path("/tmp"))
        or ".." in output_path.parts
        or output_path.parent.resolve(strict=True) != output_path.parent
    ):
        raise ValueError("canonical new /tmp output with non-symlink parents required")
    root = Path(directory)
    original, documents = load_bundle(root, expected_sha256)
    documents = copy.deepcopy(documents)
    secrets = [
        item
        for doc in documents.values()
        for item in doc
        if item["kind"] == "Secret" and item["metadata"]["name"] == "gpu-platform-private-inputs"
    ]
    if len(secrets) != 1:
        raise ValueError("one original private inputs Secret required")
    secret = secrets[0]
    data = secret["data"]

    def decode(name):
        return base64.b64decode(data[name], validate=True)

    config = json.loads(decode("config.json"))
    if any(
        name in config
        for name in ("access_issuer", "cluster_issuer", "reader_provider", "gateway_tls")
    ) or any(name.startswith("access-") for name in data):
        raise ValueError(
            "initial access attachment only; existing keys/epochs require their rotation path"
        )
    origin = f"https://gpu-platform-api.{original['namespace']}.svc.cluster.local:8443"
    additions, files, summary = prepare(
        access_inputs,
        origin,
        cluster_uid=original["cluster_uid"],
    )
    if summary is None:
        raise ValueError("explicit existing access input spec required")
    # Agent or central LWS target/namespace are declared inputs, not authorization.
    # Existing central activation checks must resolve the real registered target.
    # In particular, this operation does not create an agent for a central LWS.
    if (
        config["profile"] != "pilot"
        or type(config.get("schema_version")) is not int
        or config["schema_version"] != SCHEMA_VERSION
        or config["schema_version"] != original["schema_version"]
        or config["api_tls"]["listen_port"] != 8443
        or hashlib.sha256(decode("api.crt")).hexdigest() != config["api_tls"]["certificate_sha256"]
    ):
        raise ValueError("original pilot API TLS binding changed")
    # Keep original TLS/OIDC/DB/bootstrap/accounting material byte-for-byte.
    config.update(additions)
    data["config.json"] = base64.b64encode(_canonical(config)).decode()
    for name, raw in files.items():
        data[name] = base64.b64encode(raw).decode()
    runtime = documents["50-runtime"]
    deployments = [item for item in runtime if item["kind"] == "Deployment"]
    if len(deployments) != 4:
        raise ValueError("four original runtime deployments required")
    for item in deployments:
        pod = item["spec"]["template"]["spec"]
        role = item["metadata"]["name"].removeprefix("gpu-platform-")
        volumes = [v for v in pod["volumes"] if v["name"] == "private-inputs"]
        if len(volumes) != 1:
            raise ValueError("one original private input volume required")
        volumes[0]["secret"] = _runtime_secret_projection(
            secret["metadata"]["name"], role, tuple(files) if role == "api" else ()
        )
    # Private files are original bytes, never reissued to make stale auth appear current.
    extras = {
        name: read_private(root / name, maximum=65536)
        for name in ("oidc-signing.key", "operator.token", "user.token")
    }
    for role in ("operator", "user"):
        if hashlib.sha256(extras[role + ".token"]).hexdigest() != original[role + "_token_sha256"]:
            raise ValueError("original product login changed")
    key = load_pem_private_key(extras["oidc-signing.key"], password=None)
    if not isinstance(key, RSAPrivateKey):
        raise ValueError("original RSA issuer key required")
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    identity = [
        item
        for item in documents["15-identity"]
        if item["kind"] == "Secret" and item["metadata"]["name"] == "pilot-oidc-material"
    ]
    if len(identity) != 1:
        raise ValueError("one original OIDC public material required")
    public = json.loads(base64.b64decode(identity[0]["data"]["jwks.json"], validate=True))
    if not any(
        k.get("kid") == original["oidc_signing_kid"]
        and all(k.get(n) == jwk[n] for n in ("kty", "n", "e"))
        for k in public["keys"]
    ):
        raise ValueError("original issuer key changed")
    load_bundle(root, expected_sha256)
    result = copy.deepcopy(original)
    result["access_inputs"] = {
        **summary,
        "original_bootstrap_agent_and_source_preserved": True,
        "serving_LWS_target_supported": summary["serving_LWS_target_supported"],
        "runtime_API_only_private_material": True,
        "source_bundle_sha256": expected_sha256,
    }
    output = _private_output_directory(output_path)
    for name, document in documents.items():
        raw = _canonical(dict(apiVersion="v1", kind="List", items=document))
        _write_new(output / (name + ".json"), raw, 0o600)
        result["phases"][name + ".json"] = hashlib.sha256(raw).hexdigest()
    for name, raw in extras.items():
        _write_new(output / name, raw, 0o600)
    # Fail closed on source drift or any interrupted publication, using existing reader.
    load_bundle(root, expected_sha256)
    if any(read_private(root / name, maximum=65536) != raw for name, raw in extras.items()):
        raise ValueError("original login/key bytes changed during publication")
    if prepare(access_inputs, origin, cluster_uid=original["cluster_uid"]) != (
        additions,
        files,
        summary,
    ):
        raise ValueError("access input changed during publication")
    raw = _canonical(result)
    digest = hashlib.sha256(raw).hexdigest()
    _write_new(output / "receipt.json", raw, 0o600)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    load_bundle(output, digest)
    return dict(
        receipt_sha256=digest,
        source_bundle_sha256=expected_sha256,
        private_adapter_files=len(files),
        original_bootstrap_DB_TLS_OIDC_material_preserved=True,
        runtime_API_only_private_material=True,
        actual_apply_or_activation=False,
        serving_LWS_target_supported=summary["serving_LWS_target_supported"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--access-inputs", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = attach(
            args.bundle, args.expected_sha256, args.access_inputs, args.output_directory
        )
    except Exception as error:
        parser.error(type(error).__name__ + ": private access attachment failed")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
