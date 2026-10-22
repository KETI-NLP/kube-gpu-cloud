"""Stage existing private access adapters; no key generation, API calls or activation."""

import hashlib
import json
from pathlib import Path

from gpu_platform.adapters.access_signer import LocalAccessSigner
from gpu_platform.adapters.cluster_signer import LocalClusterSigner
from gpu_platform.adapters.object_provider import load_reader_provider
from gpu_platform.adapters.serving_access_provider import CONTRACT as SERVING_READER
from gpu_platform.application.cluster_sessions import validate_cluster_signers
from gpu_platform.entrypoints.deployment_config import _json, _private_bytes, _public_bytes
from gpu_platform_contracts.access_gateway import gateway_origin

CLUSTER_FILES = frozenset(
    {
        "access-cluster.json",
        "access-cluster.key",
        "access-reader.json",
        "access-reader.token",
        "access-reader-ca.pem",
    }
)
PROBE_FILES = frozenset({"access-probe.json", "access-probe.key"})

MERGE = (
    "import json,pathlib,sys; p=pathlib.Path('/runtime/config.json'); "
    "c=json.loads(p.read_bytes()); a=json.loads(pathlib.Path('/access/adapter-config.json').read_bytes()); "
    "(set(a) in ({'cluster_issuer','reader_provider','gateway_tls'}, "
    "{'cluster_issuer','reader_provider','gateway_tls','access_issuer'}) and not set(a)&set(c)) "
    "or sys.exit('AccessConfigInvalid'); "
    "c.update(a); p.write_text(json.dumps(c,sort_keys=True))"
)


def access_materializer(command):
    """The same exact API-only suffix for initial supply and image upgrades."""
    import shlex

    result = command[:]
    result[2] += (
        "; /usr/local/bin/python3.12 -c "
        + shlex.quote(MERGE)
        + "; for access_input in /access/access-*; do "
        'cp --no-preserve=mode "$access_input" /runtime/; done; chmod 0600 /runtime/access-*'
    )
    return result


def _path(value):
    if (
        not isinstance(value, str)
        or not Path(value).is_absolute()
        or str(Path(value)) != value
        or ".." in Path(value).parts
    ):
        raise ValueError("absolute private access input path required")
    return Path(value)


def prepare(path, origin, *, cluster_uid, namespace=None, namespace_uid=None):
    """Copy validated original bytes into the renderer's API-only material set.

    Registration/namespace authority and dedicated reader RBAC are deliberately
    verified by the existing runtime provider, not inferred from these files.
    """
    if path is None and origin is None:
        return {}, {}, None
    if path is None or origin is None:
        raise ValueError("access input spec and fixed gateway origin must be supplied together")
    gateway_origin(origin)
    from urllib.parse import urlsplit

    if urlsplit(origin).port != 8443:
        raise ValueError("pilot access origin must use the existing API listener port")
    pins: dict[Path, bytes] = {}

    def read(source, maximum, *, public=False):
        source = _path(str(source))
        value = (_public_bytes if public else _private_bytes)(source, maximum)
        if source in pins and pins[source] != value:
            raise ValueError("access input changed during staging")
        pins[source] = value
        return value

    spec = _json(read(_path(str(path)), 65536))
    required = {"cluster_issuer", "reader_provider"}
    if not isinstance(spec, dict) or not required <= set(spec) <= required | {"access_issuer"}:
        raise ValueError("explicit cluster issuer and reader input paths required")
    documents = {name: _json(read(_path(value), 65536)) for name, value in spec.items()}
    cluster = LocalClusterSigner.load(documents["cluster_issuer"])
    probe = (
        LocalAccessSigner.load(documents["access_issuer"]) if "access_issuer" in documents else None
    )
    validate_cluster_signers(probe, cluster)
    provider = load_reader_provider(documents["reader_provider"])
    reader = provider.config
    if reader.contract not in {"restricted-reader-v1", SERVING_READER} or any(
        value is not None and str(getattr(reader.binding, key)) != str(value)
        for key, value in (
            ("cluster_uid", cluster_uid),
            ("namespace", namespace),
            ("namespace_uid", namespace_uid),
        )
    ):
        raise ValueError("dedicated summary reader must match the declared execution namespace")
    provider.current()
    provider_descriptor = provider.descriptor()
    files = {
        "access-cluster.key": read(documents["cluster_issuer"]["key_file"], 32),
        "access-reader.token": read(reader.token_file, 16384),
        "access-reader-ca.pem": read(reader.ca_file, 65536, public=True),
    }
    if files["access-cluster.key"] != cluster.secret:
        raise ValueError("cluster signing key changed during staging")
    if probe is not None:
        files["access-probe.key"] = read(documents["access_issuer"]["key_file"], 32)
        if files["access-probe.key"] != probe.secret:
            raise ValueError("probe signing key changed during staging")
    configs: dict[str, object] = {}
    for name, document in documents.items():
        target = {
            "cluster_issuer": "access-cluster",
            "access_issuer": "access-probe",
            "reader_provider": "access-reader",
        }[name]
        value = dict(document)
        if name == "reader_provider":
            value.update(
                token_file="/runtime/access-reader.token", ca_file="/runtime/access-reader-ca.pem"
            )
        else:
            value["key_file"] = f"/runtime/{target}.key"
        files[target + ".json"] = json.dumps(value, sort_keys=True).encode()
        configs[name] = f"/runtime/{target}.json"
    for source, expected in pins.items():
        reader_fn = _public_bytes if source == Path(reader.ca_file) else _private_bytes
        if reader_fn(source, max(len(expected), 1)) != expected:
            raise ValueError("access input changed during staging")
    provider.current()
    cluster.current()
    configs["gateway_tls"] = dict(
        origin=origin,
        ca_file="/runtime/api-ca.pem",
        cert_file="/runtime/api.crt",
        key_file="/runtime/api.key",
    )
    return (
        configs,
        files,
        dict(
            configured=True,
            input_files=len(files),
            reader_contract=reader.contract,
            reader_service_account=provider_descriptor["service_account_name"],
            reader_config_hash=provider_descriptor["config_hash"],
            input_sha256=hashlib.sha256(
                json.dumps(
                    {str(source): hashlib.sha256(raw).hexdigest() for source, raw in pins.items()},
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest(),
            serving_LWS_target_supported=reader.contract == SERVING_READER,
            actual_target_registration_or_RBAC_verified=False,
            key_generation=False,
            issuer_or_provider_activated=False,
            credentials_issued=False,
            LWS_agent_bridge_created=False,
            cluster_contacted=False,
        ),
    )
