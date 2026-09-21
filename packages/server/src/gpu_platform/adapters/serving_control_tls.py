"""Explicit experimental network listener and verify-full DB configuration.

This only assembles local transport configuration. The route reader separately checks
the gateway Pod, TLS Secret and complete NetworkPolicy set before dispatch/invocation.
"""

import hashlib
import ssl
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from cryptography import x509
from gpu_platform_contracts.serving_gateway import ServingControlGatewayBinding
from psycopg.conninfo import make_conninfo

from gpu_platform.adapters.object_provider import private_read


@dataclass(frozen=True)
class ServingControlTLS:
    binding: ServingControlGatewayBinding
    database_url: str = field(repr=False)
    cert_file: str
    key_file: str = field(repr=False)

    @classmethod
    def load(cls, values, catalog):
        required = {
            "binding",
            "ca_file",
            "cert_file",
            "key_file",
            "database_ca_file",
            "database_user",
            "database_name",
            "database_password_file",
        }
        if set(values) != required:
            raise ValueError("explicit control TLS configuration required")
        b = ServingControlGatewayBinding.model_validate(values["binding"])
        c = b.control_plane
        for field_name, expected in (
            ("ca_file", c.ca_sha256),
            ("database_ca_file", c.database.ca_sha256),
        ):
            raw = private_read(values[field_name], 65536, private=False)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("control CA pin mismatch")
            ssl.create_default_context(cadata=raw.decode("ascii"))
        private_read(values["key_file"], 65536)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(values["cert_file"], values["key_file"])
        cert = x509.load_pem_x509_certificate(
            private_read(values["cert_file"], 65536, private=False)
        )
        names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        if c.server_name not in names.get_values_for_type(x509.DNSName):
            raise ValueError("explicit API TLS name required")
        password = private_read(values["database_password_file"], 4096).decode().strip()
        if not password or any(ch.isspace() for ch in password):
            raise ValueError("private database password required")
        peer = c.database
        dsn = make_conninfo(
            host=str(peer.server_name),
            hostaddr=str(peer.address),
            port=peer.port,
            dbname=values["database_name"],
            user=values["database_user"],
            password=password,
            sslmode="verify-full",
            gssencmode="disable",
            sslrootcert=values["database_ca_file"],
            connect_timeout=5,
        )
        if not catalog or not catalog.transports:
            raise ValueError("control gateway requires fixed cluster transports")
        for api in catalog.transports.values():
            origin = urlsplit(str(api.http.base_url))
            if (
                origin.hostname != str(c.kubernetes.address)
                or origin.port != c.kubernetes.port
                or api.ca_sha256 != c.kubernetes.ca_sha256
            ):
                raise ValueError("Kubernetes transport differs from approved control peer")
        return cls(b, dsn, values["cert_file"], values["key_file"])
