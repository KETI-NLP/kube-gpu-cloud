"""Check the controller's gateway TLS and authentication challenge before preparing nodes."""

import json
import sys
from http.client import HTTPSConnection
from pathlib import Path

from gpu_platform_client.loopback_tls import pinned_context


def check_gateway(host, ca_hash):
    context = pinned_context(Path("/input/gateway-ca.pem"), ca_hash)
    connection = HTTPSConnection(host, 8443, context=context, timeout=8)
    try:
        connection.request("GET", "/api/v1/me")
        status = connection.getresponse().status
        if status != 401:
            raise ValueError(f"GatewayAuthenticationChallengeUnexpected({status})")
    finally:
        connection.close()
    return {"gateway_tls_verified": True, "unauthenticated_http_status": status}


if __name__ == "__main__":
    result = check_gateway(*sys.argv[1:])
    Path("/dev/termination-log").write_text(json.dumps(result))
