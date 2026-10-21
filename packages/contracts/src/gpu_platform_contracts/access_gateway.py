"""Canonical configured HTTPS origin for restricted cluster-access descriptors.

This is an address contract, not a grant, discovery, DNS lookup or redirect.
"""

import ipaddress
import re
from urllib.parse import urlsplit


def gateway_origin(value):
    try:
        if not isinstance(value, str) or "%" in value or any(c.isspace() for c in value):
            raise ValueError
        url = urlsplit(value)
        host, port = url.hostname, url.port
        if (
            url.scheme != "https"
            or not host
            or not port
            or url.username is not None
            or url.password is not None
            or url.path
            or url.query
            or url.fragment
        ):
            raise ValueError
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if (
                re.fullmatch(r"[0-9.]+", host)
                or len(host) > 253
                or not all(
                    re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                    for label in host.split(".")
                )
            ):
                raise ValueError from None
            authority = host
        else:
            if address.is_unspecified or address.is_multicast:
                raise ValueError
            authority = f"[{address}]" if address.version == 6 else str(address)
        if value != f"https://{authority}:{port}":
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Canonical configured HTTPS gateway origin required") from None
    return value
