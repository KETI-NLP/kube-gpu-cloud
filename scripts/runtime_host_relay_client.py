"""Pass one original installer session over mutually authenticated TLS."""

import argparse
import asyncio
import hashlib
import hmac
import ipaddress
import json
import re
import ssl
import sys
from uuid import UUID

LINE_LIMIT = 2 * 1024**2 + 1


def check(condition):
    if not condition:
        raise ValueError("HostRelayClientRejected")


async def transfer_stdin(writer):
    loop = asyncio.get_running_loop()
    reader = asyncio.StreamReader()
    transport, _ = await loop.connect_read_pipe(
        lambda: asyncio.StreamReaderProtocol(reader), sys.stdin.buffer
    )
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    finally:
        transport.close()


async def connect(args):
    address = ipaddress.ip_address(args.address)
    check(not (address.is_multicast or address.is_unspecified or address.is_link_local))
    check(0 < args.port < 65536)
    for value in (args.attempt, args.boot):
        check(str(UUID(value)) == value)
    check(bool(re.fullmatch(r"[a-f0-9]{64}", args.server_sha256)))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_verify_locations(cafile=args.ca)
    context.load_cert_chain(args.certificate, args.key)
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(
            str(address),
            args.port,
            ssl=context,
            server_hostname=args.hostname,
            ssl_handshake_timeout=8,
            ssl_shutdown_timeout=2,
            limit=LINE_LIMIT,
        ),
        10,
    )
    feeder = None
    try:
        cert = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
        check(cert and hmac.compare_digest(hashlib.sha256(cert).hexdigest(), args.server_sha256))
        writer.write(f"{args.attempt} {args.boot}\n".encode())
        await writer.drain()
        feeder = asyncio.create_task(transfer_stdin(writer))
        while raw := await reader.readline():
            check(raw.endswith(b"\n") and len(raw) <= LINE_LIMIT)
            result = json.loads(raw)
            if type(result) is dict and result.get("event") == "RuntimeHostRelayTerminal":
                check(
                    set(result)
                    == {"event", "attempt_id", "boot_id", "terminal_sha256", "exit_code"}
                )
                check(result["attempt_id"] == args.attempt and result["boot_id"] == args.boot)
                check(bool(re.fullmatch(r"[a-f0-9]{64}", result["terminal_sha256"])))
                code = result["exit_code"]
                check(type(code) is int and 0 <= code <= 125)
                return code
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
        raise ValueError("OriginalHostTerminalMissing")
    finally:
        if feeder is not None:
            feeder.cancel()
            await asyncio.gather(feeder, return_exceptions=True)
        writer.close()
        try:
            await asyncio.wait_for(writer.wait_closed(), 2)
        except (OSError, TimeoutError):
            writer.transport.abort()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "address",
        "hostname",
        "server-sha256",
        "ca",
        "certificate",
        "key",
        "attempt",
        "boot",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--port", required=True, type=int)
    try:
        return asyncio.run(connect(parser.parse_args()))
    except (OSError, ValueError, TimeoutError, TypeError):
        print("HostRelayClientRejectedOrUncertain", file=sys.stderr)
        return 126


if __name__ == "__main__":
    raise SystemExit(main())
