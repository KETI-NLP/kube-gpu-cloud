"""Explicit local SDK spool relay. Never shares the execution agent credential."""

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

from gpu_platform_sdk.spool import ReportSpool

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.main import NoRedirect


class ReportTransport:
    def __init__(self, url, token):
        parsed = urllib.parse.urlsplit(url)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}
            or parsed.username
            or parsed.password
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ProtocolError("local report relay requires loopback HTTP origin")
        self.url, self.token = url.rstrip("/"), token
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def send(self, producer, body):
        request = urllib.request.Request(
            self.url + "/api/v1/report-producers/" + producer + "/reports",
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        with self.http.open(request, timeout=5) as response:
            data = response.read(65537)
            if len(data) > 65536:
                raise ProtocolError("report acknowledgement too large")
            return json.loads(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--identity", type=Path, required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--spool", type=Path, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    try:
        if args.token_file.is_symlink() or args.token_file.stat().st_mode & 0o077:
            raise ProtocolError("report credential must be owner-only")
        transport = ReportTransport(args.url, args.token_file.read_text().strip())
        with ReportSpool(args.spool, json.loads(args.identity.read_text())) as spool:
            print(
                json.dumps(
                    {"delivered": spool.deliver(transport.send), "remaining": len(spool.pending())}
                )
            )
    except (OSError, ValueError, ProtocolError):
        parser.exit(2, "Report relay failed; unacknowledged reports retained.\n")


if __name__ == "__main__":
    main()
