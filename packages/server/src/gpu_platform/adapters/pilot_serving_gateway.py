"""Bind the existing pilot DB role/listener to a registered control gateway.

This is transport configuration only, never admission, allocation or accounting.
The worker consumes public pins and its own DSN, not the API private key.
"""

import hashlib
import ssl
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from cryptography import x509
from gpu_platform_contracts.serving_gateway import ServingControlGatewayBindingV2
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.oidc import OidcConfig


@dataclass(frozen=True)
class PilotServingGateway:
    binding: ServingControlGatewayBindingV2
    database_url: str = field(repr=False)

    @classmethod
    def load(cls, values, catalog, *, database_url, database_ca_file, oidc, api_tls=None):
        if not isinstance(values, dict) or set(values) != {"binding", "ca_file"}:
            raise ValueError("explicit pilot control gateway binding and CA required")
        binding = ServingControlGatewayBindingV2.model_validate(values["binding"])
        peer = binding.control_plane
        identity = OidcConfig(**oidc)
        origin = urlsplit(identity.jwks_url)
        if (
            identity.connect_address != str(peer.identity.address)
            or origin.hostname != str(peer.identity.server_name)
            or (origin.port or 443) != peer.identity.port
            or identity.ca_sha256 != peer.identity.ca_sha256
            or identity.ca_file is None
        ):
            raise ValueError("pilot OIDC transport differs from control identity peer")
        for path, expected in (
            (values["ca_file"], peer.ca_sha256),
            (database_ca_file, peer.database.ca_sha256),
            (identity.ca_file, peer.identity.ca_sha256),
        ):
            raw = private_read(path, 65536, private=False)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("pilot control CA pin mismatch")
            ssl.create_default_context(cadata=raw.decode("ascii"))
        if not catalog or not catalog.transports:
            raise ValueError("pilot control gateway requires fixed cluster transports")
        for api in catalog.transports.values():
            origin = urlsplit(str(api.http.base_url))
            if (
                origin.scheme != "https"
                or origin.hostname != str(peer.kubernetes.address)
                or origin.port != peer.kubernetes.port
                or api.ca_sha256 != peer.kubernetes.ca_sha256
            ):
                raise ValueError("pilot Kubernetes transport differs from control peer")
        parsed = conninfo_to_dict(database_url)
        database = peer.database
        if (
            parsed.get("host") != database.server_name
            or parsed.get("port", "5432") != str(database.port)
            or parsed.get("hostaddr", str(database.address)) != str(database.address)
            or parsed.get("sslmode") != "verify-full"
            or parsed.get("sslrootcert") != database_ca_file
            or not all(parsed.get(k) for k in ("user", "dbname", "password"))
            or any(k in parsed for k in ("service", "servicefile", "passfile"))
        ):
            raise ValueError("selected pilot database credential differs from control peer")
        if api_tls is not None:
            if api_tls["listen_host"] != "0.0.0.0" or api_tls["listen_port"] != peer.listen_port:
                raise ValueError("pilot API listener differs from control binding")
            raw = private_read(api_tls["cert_file"], 65536, private=False)
            if hashlib.sha256(raw).hexdigest() != api_tls["certificate_sha256"]:
                raise ValueError("pilot API certificate pin changed")
            cert = x509.load_pem_x509_certificate(raw)
            names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            if peer.server_name not in names.get_values_for_type(x509.DNSName):
                raise ValueError("pilot control API TLS name differs")
            private_read(api_tls["key_file"], 65536)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(api_tls["cert_file"], api_tls["key_file"])
        # Keep the loader-selected user/password/database/verify-full settings.
        # Only fix the already approved DB address; no second credential source.
        return cls(binding, make_conninfo(database_url, hostaddr=str(database.address)))
