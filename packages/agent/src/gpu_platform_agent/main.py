"""Local-only agent runner. No Kubernetes client, shell execution, or GPU calls."""

import argparse
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from gpu_platform_agent.journal import Journal, ProtocolError, initialize


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Transport:
    def __init__(self, url, agent_id, token):
        parsed = urllib.parse.urlsplit(url)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ProtocolError("local agent requires a loopback HTTP origin")
        self.url = url.rstrip("/") + "/api/v1/agents/" + agent_id
        self.token = token
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, path, body=None):
        request = urllib.request.Request(
            self.url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        with self.http.open(request, timeout=5) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
            if len(raw) > 4 * 1024 * 1024:
                raise ProtocolError("response too large")
            return json.loads(raw)


def cycle(journal, transport):
    def flush():
        for body in journal.pending():
            reply = transport.request("/observations", body)
            journal.acknowledge(reply["source_id"], reply["ack_seq"])

    # Retain all durable observations on a lost response; duplicates are legal.
    flush()
    reply = transport.request("/commands")
    journal.acknowledge(reply["source_id"], reply["ack_seq"])
    for command in reply["items"]:
        journal.apply(command)
    journal.refresh()
    flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init", "run"])
    parser.add_argument("--directory", type=Path, default=Path(".local/agent"))
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "init":
            print(json.dumps(initialize(args.directory)))
            return
        with Journal(args.directory) as journal:
            transport = Transport(
                args.url,
                journal.identity["agent_id"],
                (args.directory / "agent.token").read_text().strip(),
            )
            while True:
                try:
                    cycle(journal, transport)
                except urllib.error.URLError:
                    # A disconnected API must not prevent local deadline observations.
                    journal.refresh()
                    if args.once:
                        raise
                    print("Agent API unavailable; retained journal for retry.", flush=True)
                if args.once:
                    return
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error, ProtocolError, ValueError, KeyError):
        parser.exit(2, "Agent failed; check local journal, registration and protocol.\n")


if __name__ == "__main__":
    main()
