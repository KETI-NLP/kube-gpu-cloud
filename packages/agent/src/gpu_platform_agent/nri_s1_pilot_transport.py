"""Pinned HTTPS transport for an explicitly scoped S1 pilot.

The transport performs no credential discovery and grants no installation
authority.  It becomes usable by the pilot CREATE/DELETE ports only after two
equal, exact identity snapshots succeed through the pinned endpoint and CA.
"""

import hashlib
import ipaddress
import os
import re
import ssl
import stat
import urllib.parse
import urllib.request
from copy import deepcopy

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS, NoRedirect
from gpu_platform_agent.nri_s1_preflight import inspect_pilot_identity
from gpu_platform_agent.nri_s1_review import pilot_scope, validate_pilot_target
from gpu_platform_agent.pinned_https import PinnedHTTPSHandler

MAX_CA_BYTES = 1024 * 1024


def _pinned_ca(path, expected_sha256):
    """Read one non-replaceable regular CA descriptor and verify its digest."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    except OSError:
        raise ProtocolError("pilot CA bundle unavailable") from None
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or not 0 < info.st_size <= MAX_CA_BYTES
        ):
            raise ProtocolError("pilot CA bundle must be a bounded regular file")
        value = os.read(fd, MAX_CA_BYTES + 1)
        if len(value) != info.st_size or hashlib.sha256(value).hexdigest() != expected_sha256:
            raise ProtocolError("pilot CA bundle mismatch")
        try:
            value.decode("ascii")
        except UnicodeDecodeError:
            raise ProtocolError("pilot CA bundle invalid") from None
        return value
    finally:
        os.close(fd)


class PilotTLSConfig:
    """Immutable file and target pins for the pilot transport."""

    def __init__(self, target, *, ca_file, token_file, connect_address=None):
        if (
            type(ca_file) is not str
            or not os.path.isabs(ca_file)
            or type(token_file) is not str
            or not os.path.isabs(token_file)
        ):
            raise ProtocolError("explicit pilot credential files required")
        self.target = deepcopy(target)
        try:
            validate_pilot_target(self.target)
        except (KeyError, TypeError, ValueError):
            raise ProtocolError("invalid pilot target") from None
        parsed = urllib.parse.urlsplit(self.target["server"])
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or ".." in parsed.path
        ):
            raise ProtocolError("explicit HTTPS pilot endpoint required")
        self.values = {
            "server": self.target["server"],
            "ca_file": ca_file,
            "ca_sha256": self.target["ca_sha256"],
            "token_file": token_file,
        }
        if connect_address is not None:
            try:
                if type(connect_address) is not str:
                    raise ValueError()
                address = ipaddress.ip_address(connect_address)
                if (
                    str(address) != connect_address
                    or "%" in connect_address
                    or address.is_unspecified
                    or address.is_multicast
                ):
                    raise ValueError()
            except ValueError:
                raise ProtocolError("literal pilot TLS destination required") from None
            # Independent trusted installation pin, not an incoming request.
            # Keep it in the original bootstrap's immutable configuration hash.
            self.values["connect_address"] = connect_address

    def __getitem__(self, key):
        return self.values[key]


class PilotKubernetesHTTPS(KubernetesHTTPS):
    """HTTPS API port pinned to one target, initially unverified and unapproved."""

    def __init__(self, config):
        if not isinstance(config, PilotTLSConfig):
            raise ProtocolError("pilot TLS configuration required")
        self.config = config
        self.target = deepcopy(config.target)
        self.scope = {key: self.target[key] for key in ("context", "server", "ca_sha256")}
        self.scope_verified = False
        ca = _pinned_ca(config["ca_file"], config["ca_sha256"])
        try:
            context = ssl.create_default_context(cadata=ca.decode("ascii"))
        except ssl.SSLError:
            raise ProtocolError("pilot CA bundle invalid") from None
        self.http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            PinnedHTTPSHandler(context, config["connect_address"])
            if "connect_address" in config.values
            else urllib.request.HTTPSHandler(context=context),
        )

    def request(self, method, path, body=None, *, patch=False):
        if method != "GET" and self.scope_verified is not True:
            raise ProtocolError("pilot transport scope not verified")
        return super().request(method, path, body, patch=patch)

    def delete_with_status(self, path, body):
        if self.scope_verified is not True:
            raise ProtocolError("pilot transport scope not verified")
        return super().delete_with_status(path, body)

    def logs_scoped(self, namespace, pod, container):
        """Read bounded logs only inside either namespace pinned by this target."""
        if (
            self.scope_verified is not True
            or namespace not in {self.target["system_namespace"], self.target["trial_namespace"]}
            or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", pod)
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", container)
        ):
            raise ProtocolError("pilot log scope not verified")
        return self._request(
            "GET",
            f"/api/v1/namespaces/{namespace}/pods/{pod}/log?container={container}&limitBytes=65536",
            text=True,
        )

    def verify_scope(self, registered):
        """Verify current target identity twice; this is not install approval."""
        self.scope_verified = False
        try:
            pilot_scope(self.target, registered)
            report = inspect_pilot_identity(self, registered, self.target)
        except Exception:
            self.scope_verified = False
            raise
        self.scope_verified = True
        return {
            **report,
            "api_endpoint_and_ca_verified": True,
            "transport_scope_verified": True,
            "credential_subject_verified": False,
            "namespace_isolation_verified": False,
            "install_authorized": False,
        }
