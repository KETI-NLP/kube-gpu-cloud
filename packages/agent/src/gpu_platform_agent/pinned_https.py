"""Literal connection destination with the original HTTPS origin and TLS name.

Callers validate their OWN permitted address scope. No proxies, redirects,
credential discovery, DNS/hosts edits or authority are supplied here.
"""

import http.client
import ipaddress
import socket
import urllib.request
from functools import partial


def literal_address(value):
    """Pure canonical IP pin; no DNS, scope-ID, unspecified or multicast."""
    if type(value) is not str:
        raise ValueError("PinnedHTTPSLiteralAddressRequired")
    try:
        address = ipaddress.ip_address(value)
        if str(address) != value or "%" in value or address.is_unspecified or address.is_multicast:
            raise ValueError()
    except ValueError:
        raise ValueError("PinnedHTTPSLiteralAddressRequired") from None
    return value


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    _tunnel_host: str | None  # Original stdlib field omitted by its type stub.

    def __init__(self, host, *, connect_address, **kwargs):
        super().__init__(host, **kwargs)
        self.connect_address = connect_address
        self.pinned_context = kwargs["context"]
        self.connection_source = kwargs.get("source_address")

    def connect(self):
        # Never carry a proxy tunnel or change SNI/certificate/HTTP Host.
        if self._tunnel_host is not None:
            raise ValueError("PinnedHTTPSProxyRejected")
        self.sock = socket.create_connection(
            (self.connect_address, self.port), self.timeout, self.connection_source
        )
        try:
            self.sock = self.pinned_context.wrap_socket(self.sock, server_hostname=self.host)
        except BaseException:
            self.sock.close()
            raise


class PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, context, connect_address):
        super().__init__(context=context)
        self.connect_address = connect_address
        self.pinned_context = context

    def https_open(self, request):
        return self.do_open(
            partial(PinnedHTTPSConnection, connect_address=self.connect_address),
            request,
            context=self.pinned_context,
        )
