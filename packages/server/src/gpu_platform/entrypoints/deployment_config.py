"""Strict pilot process configuration; secret values stay in private referenced files."""

import hashlib
import json
import os
import platform
import re
import ssl
import stat
import sys
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from psycopg.conninfo import conninfo_to_dict

from gpu_platform.adapters.oidc import OidcConfig

PILOT_CONTRACT = "gpu-platform-pilot-deployment/v1"
SCHEMA_VERSION = 68
SHA256 = re.compile(r"[0-9a-f]{64}")
PROCESS_ROLES = (
    "migration",
    "api",
    "worker",
    "user-serving-worker",
    "serving-scope-worker",
)
MAX_CONFIG = 4 * 1024 * 1024
SERVING_AUTHORITY = "postgres-current-head-v1"
RELEASE_PACKAGES = {
    "gpu-platform-agent",
    "gpu-platform-cli",
    "gpu-platform-client",
    "gpu-platform-contracts",
    "gpu-platform-evidence",
    "gpu-platform-server",
    "gpu-platform-training-sdk",
}


def serving_authority_contract(value, *, profile):
    """Pilot never opts out of central evidence validation on a missing setting.

    Preserve the legacy local-only fixture composition. This selects existing
    transactional providers, not a new authority, source or settlement grant.
    """
    if value is None:
        return SERVING_AUTHORITY if profile == "pilot" else None
    if type(value) is not str or value != SERVING_AUTHORITY:
        raise ValueError("unsupported serving authority provider")
    return value


def _private_bytes(path: Path, maximum: int):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("private deployment input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("owner-private regular deployment input required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("deployment input is too large")
        return value
    finally:
        os.close(descriptor)


def _public_bytes(path: Path, maximum: int):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("pinned deployment file is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("non-writable regular pinned file required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("pinned deployment file is too large")
        return value
    finally:
        os.close(descriptor)


def _local_bytes(path: Path, maximum: int):
    """Read the legacy local-only fixture config without strengthening its old mode contract."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        raise ValueError("local configuration is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ValueError("regular bounded local configuration required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("local configuration is too large")
        return value
    finally:
        os.close(descriptor)


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate deployment JSON key")
            value[key] = item
        return value

    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise ValueError("invalid deployment JSON") from None


def _exact(value, required, optional=()):
    if not isinstance(value, dict) or set(value) != set(required) | (set(value) & set(optional)):
        raise ValueError("unexpected deployment fields")
    if set(required) - set(value):
        raise ValueError("missing deployment fields")


def _absolute(value):
    if not isinstance(value, str):
        raise ValueError("absolute deployment path required")
    path = Path(value)
    if not path.is_absolute():
        raise ValueError("absolute deployment path required")
    return path


def _sha(value):
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError("lowercase SHA-256 required")
    return value


def _pinned(path, digest, maximum):
    raw = _public_bytes(path, maximum)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("pinned deployment file hash changed")
    return raw


def _private_json(path):
    resolved = path if isinstance(path, Path) and path.is_absolute() else _absolute(path)
    return _json(_private_bytes(resolved, MAX_CONFIG))


def _release(value):
    _exact(
        value,
        {
            "manifest_file",
            "manifest_sha256",
            "python_version",
            "architecture",
            "kubernetes_version",
            "volcano_version",
            "lws_version",
        },
    )
    manifest = _absolute(value["manifest_file"])
    document = _json(_pinned(manifest, _sha(value["manifest_sha256"]), 1024 * 1024))
    expected_python = ".".join(str(part) for part in sys.version_info[:3])
    if value["python_version"] != expected_python or value["architecture"] != platform.machine():
        raise ValueError("installed Python or architecture differs from release pin")
    _exact(document, {"contract", "python_version", "architecture", "packages"})
    if (
        document["contract"] != "gpu-platform-wheel-set/v1"
        or document["python_version"] != value["python_version"]
        or document["architecture"] != value["architecture"]
        or not isinstance(document["packages"], dict)
        or set(document["packages"]) != RELEASE_PACKAGES
        or any(_sha(digest) != digest for digest in document["packages"].values())
    ):
        raise ValueError("release manifest does not match this deployment")
    for key in ("kubernetes_version", "volcano_version", "lws_version"):
        if not isinstance(value[key], str) or not 1 <= len(value[key]) <= 128:
            raise ValueError("explicit external controller version required")
    return {
        **value,
        "manifest_file": str(manifest),
    }


def _database(value, selected):
    _exact(value, {"ca_file", "ca_sha256", "dsn_files"})
    ca_file = _absolute(value["ca_file"])
    _pinned(ca_file, _sha(value["ca_sha256"]), 1024 * 1024)
    try:
        ssl.create_default_context(cafile=str(ca_file))
    except ssl.SSLError:
        raise ValueError("invalid database CA bundle") from None
    files = value["dsn_files"]
    if not isinstance(files, dict) or set(files) != set(PROCESS_ROLES):
        raise ValueError("one database credential file per process role is required")
    paths = {role: _absolute(files[role]) for role in PROCESS_ROLES}
    if len(set(paths.values())) != len(paths):
        raise ValueError("database credential files cannot be shared by process roles")
    selected = set(selected)
    if not selected or selected - set(PROCESS_ROLES):
        raise ValueError("invalid database process selection")
    resolved: dict[str, str] = {}
    principals: set[str] = set()
    endpoints = set()
    for role, path in paths.items():
        if role not in selected:
            continue
        try:
            dsn = _private_bytes(path, 8192).decode().strip()
            parsed = conninfo_to_dict(dsn)
        except (UnicodeDecodeError, ValueError):
            raise ValueError("invalid private database credential") from None
        rootcert = parsed.get("sslrootcert")
        principal = parsed.get("user")
        if (
            parsed.get("sslmode") != "verify-full"
            or not isinstance(rootcert, str)
            or Path(rootcert) != ca_file
            or not parsed.get("host")
            or not parsed.get("dbname")
            or not isinstance(principal, str)
            or not principal
            or not parsed.get("password")
            or any(
                key in parsed
                for key in (
                    "service",
                    "servicefile",
                    "passfile",
                    "sslcert",
                    "sslkey",
                    "sslpassword",
                    "sslcrl",
                    "sslcrldir",
                )
            )
        ):
            raise ValueError("explicit verify-full database credential required")
        if principal in principals:
            raise ValueError("database principals cannot be shared by process roles")
        principals.add(principal)
        endpoints.add(
            (
                parsed.get("host"),
                parsed.get("hostaddr"),
                parsed.get("port", "5432"),
                parsed.get("dbname"),
            )
        )
        resolved[role] = dsn
    if len(selected) > 1 and len(endpoints) != 1:
        raise ValueError("all process credentials must name one exact database endpoint")
    return ca_file, paths, resolved


def _transport(value, contract=None):
    required = {"server", "ca_file", "ca_sha256", "token_file", "cluster_uid"}
    if contract is not None:
        required.add("contract")
    _exact(value, required)
    if contract is not None and value["contract"] != contract:
        raise ValueError("unexpected private adapter contract")
    parsed = urlsplit(value["server"])
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("fixed HTTPS adapter origin required")
    UUID(str(value["cluster_uid"]))
    ca_file = _absolute(value["ca_file"])
    _pinned(ca_file, _sha(value["ca_sha256"]), 1024 * 1024)
    token_file = _absolute(value["token_file"])
    token = _private_bytes(token_file, 16384).strip()
    if not token or re.fullmatch(rb"[A-Za-z0-9._~\-]+", token) is None:
        raise ValueError("bounded private adapter credential required")
    return {
        **value,
        "ca_file": str(ca_file),
        "token_file": str(token_file),
        "cluster_uid": str(UUID(str(value["cluster_uid"]))),
    }


def _serving_catalog(path):
    from gpu_platform.adapters.user_serving_catalog import UserServingCatalog

    path = _absolute(path)
    value = _private_json(path)
    _exact(value, {"contract", "clusters"}, {"engines", "placements", "engine_trust"})
    if value["contract"] != "user-serving-transports-v1" or not isinstance(value["clusters"], list):
        raise ValueError("explicit private serving catalog required")
    if not value["clusters"]:
        raise ValueError("at least one serving cluster transport is required")
    seen = set()
    for transport in value["clusters"]:
        _exact(
            transport,
            {"cluster_uid", "server", "ca_file", "ca_sha256", "token_file"},
        )
        normalized = _transport(transport)
        if normalized["cluster_uid"] in seen:
            raise ValueError("ambiguous serving cluster transport")
        seen.add(normalized["cluster_uid"])
    trust = value.get("engine_trust", [])
    if not isinstance(trust, list):
        raise ValueError("invalid engine trust catalog")
    for item in trust:
        _exact(item, {"ca_sha256", "ca_file"})
        _pinned(_absolute(item["ca_file"]), _sha(item["ca_sha256"]), 1024 * 1024)
    catalog = UserServingCatalog.load(str(path))
    catalog.close()
    return str(path)


def _scope_provisioner(path):
    from gpu_platform.adapters.serving_scope_provisioner import (
        KubernetesServingScopeProvisioner,
    )

    value = _transport(_private_json(path), "serving-scope-provisioner-v1")
    provisioner = KubernetesServingScopeProvisioner.load(value)
    provisioner.close()
    return value


def _private_adapter(path, kind):
    from gpu_platform.adapters.access_signer import LocalAccessSigner
    from gpu_platform.adapters.cluster_signer import LocalClusterSigner
    from gpu_platform.adapters.object_provider import load_reader_provider

    value = _private_json(path)
    if kind == "access_issuer":
        LocalAccessSigner.load(value)
    elif kind == "cluster_issuer":
        LocalClusterSigner.load(value)
    else:
        provider = load_reader_provider(value)
        if (kind == "log_provider") != (provider.config.contract == "restricted-log-v1"):
            raise ValueError("reader and log provider contracts must remain distinct")
    return value


def _validate_api_adapters(values):
    from gpu_platform.adapters.access_signer import LocalAccessSigner
    from gpu_platform.adapters.cluster_signer import LocalClusterSigner
    from gpu_platform.adapters.object_provider import (
        KubernetesObjectProvider,
        ProviderConfig,
        load_reader_provider,
    )
    from gpu_platform.application.cluster_sessions import validate_cluster_signers

    access = LocalAccessSigner.load(values["access_issuer"]) if "access_issuer" in values else None
    cluster = (
        LocalClusterSigner.load(values["cluster_issuer"]) if "cluster_issuer" in values else None
    )
    validate_cluster_signers(access, cluster)
    reader = (
        load_reader_provider(values["reader_provider"]) if "reader_provider" in values else None
    )
    log = (
        KubernetesObjectProvider(ProviderConfig.load(values["log_provider"]))
        if "log_provider" in values
        else None
    )
    if log and (
        not reader
        or any(
            log.descriptor()[key] == reader.descriptor()[key]
            for key in ("id", "service_account_uid", "token_sha256")
        )
    ):
        raise ValueError("independent dedicated log provider required")


def _api_tls(value):
    _exact(
        value,
        {
            "listen_host",
            "listen_port",
            "certificate_file",
            "certificate_sha256",
            "private_key_file",
        },
    )
    if (
        not isinstance(value["listen_host"], str)
        or not value["listen_host"]
        or any(character.isspace() for character in value["listen_host"])
        or not isinstance(value["listen_port"], int)
        or isinstance(value["listen_port"], bool)
        or not 1 <= value["listen_port"] <= 65535
    ):
        raise ValueError("explicit API TLS listener required")
    certificate = _absolute(value["certificate_file"])
    certificate_sha256 = _sha(value["certificate_sha256"])
    _pinned(certificate, certificate_sha256, 1024 * 1024)
    key = _absolute(value["private_key_file"])
    _private_bytes(key, 1024 * 1024)
    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certificate, key)
    except (OSError, ssl.SSLError):
        raise ValueError("invalid or mismatched API TLS certificate and key") from None
    return {
        "listen_host": value["listen_host"],
        "listen_port": value["listen_port"],
        "cert_file": str(certificate),
        "certificate_sha256": certificate_sha256,
        "key_file": str(key),
    }


def load(path: Path, process: str):
    # Local development retains its existing permissive fixture format.  A file
    # claiming the pilot profile is reopened without following links and checked.
    initial = _json(_local_bytes(path, MAX_CONFIG))
    if not isinstance(initial, dict) or initial.get("profile") != "pilot":
        return initial
    value = _json(_private_bytes(path, MAX_CONFIG))
    required = {
        "contract",
        "profile",
        "deployment_id",
        "schema_version",
        "auth_mode",
        "oidc",
        "release",
        "database",
        "cursor_secret_file",
        "api_tls",
        "runtime_mode",
        "bootstrap_authority",
    }
    optional = {
        "access_issuer",
        "reader_provider",
        "log_provider",
        "cluster_issuer",
        "gateway_tls",
        "observation_archive",
        "user_serving_catalog",
        "serving_scope_provisioner",
        "serving_authority",
        "serving_control_gateway",
    }
    _exact(value, required, optional)
    if "serving_control_gateway" in value:
        from gpu_platform_contracts.serving_gateway import ServingControlGatewayBindingV2

        gateway = value["serving_control_gateway"]
        _exact(gateway, {"binding", "ca_file"})
        binding = ServingControlGatewayBindingV2.model_validate(gateway["binding"])
        if "gateway_tls" in value:
            raise ValueError("pilot control gateway cannot mix gateway listener contracts")
        if process in {"api", "openapi", "check", "user-serving-worker"}:
            _pinned(_absolute(gateway["ca_file"]), binding.control_plane.ca_sha256, 65536)
    if (
        value["contract"] != PILOT_CONTRACT
        or value["profile"] != "pilot"
        or value["schema_version"] != SCHEMA_VERSION
        or value["auth_mode"] != "oidc-access-token"
        or value["runtime_mode"] != "registered-agents-only"
        or value["bootstrap_authority"] != "database-owner-offline-v1"
        or process not in {*PROCESS_ROLES, "openapi", "check", "migrate"}
    ):
        raise ValueError("unsupported pilot deployment contract")
    if not isinstance(value["deployment_id"], str):
        raise ValueError("deployment UUID required")
    UUID(value["deployment_id"])
    if not isinstance(value["oidc"], dict):
        raise ValueError("explicit OIDC configuration required")
    OidcConfig(**value["oidc"])
    authority = serving_authority_contract(value.get("serving_authority"), profile="pilot")
    archive = value.get("observation_archive")
    if archive is not None:
        _exact(archive, {"root", "store_id"})
        root = _absolute(archive["root"])
        if (
            str(root) != archive["root"]
            or root == Path("/")
            or ".." in root.parts
            or type(archive["store_id"]) is not str
            or str(UUID(archive["store_id"])) != archive["store_id"]
        ):
            raise ValueError("canonical observation archive root and store UUID required")
    if process in {"api", "openapi", "check", "user-serving-worker"} and not value.get(
        "user_serving_catalog"
    ):
        raise ValueError("pilot API and serving worker require the private serving catalog")
    if process in {"serving-scope-worker", "check"} and not value.get("serving_scope_provisioner"):
        raise ValueError("pilot scope worker requires its provisioner configuration")
    role = (
        "api"
        if process in {"openapi", "check"}
        else "migration"
        if process == "migrate"
        else process
    )
    administrative = process in {"check", "migrate"}
    selected_roles = PROCESS_ROLES if administrative else (role,)
    release = _release(value["release"])
    ca_file, dsn_files, dsns = _database(value["database"], selected_roles)
    cursor = None
    api_tls = None
    if process in {"api", "openapi", "check"}:
        try:
            cursor = _private_bytes(_absolute(value["cursor_secret_file"]), 4096).decode().strip()
        except UnicodeDecodeError:
            raise ValueError("invalid private cursor secret") from None
        if len(cursor) < 32:
            raise ValueError("owner-private cursor secret of at least 32 characters required")
        api_tls = _api_tls(value["api_tls"])
        if value.get("gateway_tls") is not None:
            from gpu_platform.adapters.gateway_tls import GatewayTLS

            GatewayTLS.load(value["gateway_tls"], pilot_api_tls=api_tls)
    adapters = {}
    if process in {"api", "check"}:
        for kind in ("access_issuer", "reader_provider", "log_provider", "cluster_issuer"):
            if value.get(kind):
                adapters[kind] = _private_adapter(value[kind], kind)
        _validate_api_adapters(adapters)
    if process in {"api", "openapi", "user-serving-worker", "check"}:
        adapters["user_serving_catalog"] = _serving_catalog(value["user_serving_catalog"])
    if process in {"serving-scope-worker", "check"}:
        adapters["serving_scope_provisioner"] = _scope_provisioner(
            value["serving_scope_provisioner"]
        )
    result = {key: item for key, item in value.items() if key not in {"database", "release"}}
    if process not in {"api", "openapi", "check"}:
        result.pop("gateway_tls", None)
    if process not in {"api", "openapi", "check", "user-serving-worker"}:
        result.pop("serving_control_gateway", None)
    for kind in (
        "access_issuer",
        "reader_provider",
        "log_provider",
        "cluster_issuer",
        "user_serving_catalog",
        "serving_scope_provisioner",
    ):
        result.pop(kind, None)
    result.update(
        {
            "database_url": dsns[role],
            "database_role": role,
            "database_ca_file": str(ca_file),
            "database_dsn_files": {key: str(item) for key, item in dsn_files.items()},
            "database_principals": {
                key: conninfo_to_dict(item)["user"] for key, item in dsns.items()
            },
            "release": release,
            "serving_authority": authority,
            **adapters,
        }
    )
    if cursor is not None:
        result["cursor_secret"] = cursor
    if api_tls is not None:
        result["api_tls"] = api_tls
    if "serving_control_gateway" in result:
        from gpu_platform.adapters.pilot_serving_gateway import PilotServingGateway
        from gpu_platform.adapters.user_serving_catalog import UserServingCatalog

        catalog = UserServingCatalog.load(result["user_serving_catalog"])
        try:
            PilotServingGateway.load(
                result["serving_control_gateway"],
                catalog,
                database_url=result["database_url"],
                database_ca_file=result["database_ca_file"],
                oidc=result["oidc"],
                api_tls=api_tls,
            )
        finally:
            catalog.close()
    return result
