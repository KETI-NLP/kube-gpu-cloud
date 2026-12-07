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
from datetime import UTC, datetime
from uuid import UUID

LINE_LIMIT = 2 * 1024**2 + 1
S1_PENDING = 75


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


async def preparation_exchange(reader, writer, packet, attempt, boot):
    check(0 < len(packet) <= 16384 and packet.endswith(b"\n") and packet.count(b"\n") == 1)
    offer = json.loads(packet)
    check(type(offer) is dict)
    until = datetime.fromisoformat(offer["request"]["valid_until"])
    receipt_limit = 65536 if "host_inputs" in offer else 4096

    def remaining():
        seconds = (until - datetime.now(UTC)).total_seconds()
        check(seconds > 0)
        return seconds

    remaining()
    writer.write(packet)
    await writer.drain()

    async def response(limit=4096, timeout=25):
        raw = await asyncio.wait_for(reader.readline(), min(remaining(), timeout))
        check(0 < len(raw) <= limit and raw.endswith(b"\n"))
        return raw

    original = await response(receipt_limit, 645 if "images" in offer else 25)
    body = json.loads(original)
    check(body["event"] == "ReviewedHostHandlesRetained")
    check(body["attempt_id"] == attempt and body["boot_id"] == boot)
    writer.write(b"read-preparation\n")
    await writer.drain()
    check(await response(receipt_limit) == original)
    writer.write(b"close\n")
    await writer.drain()
    check(
        json.loads(await response())
        == {"event": "ReviewedHostPreparationClosed", "attempt_id": attempt}
    )
    terminal = json.loads(await response())
    check(set(terminal) == {"event", "attempt_id", "boot_id", "exit_code", "terminal_sha256"})
    check(terminal["event"] == "RuntimeHostRelayTerminal" and terminal["boot_id"] == boot)
    check(
        terminal["attempt_id"] == attempt
        and type(terminal["exit_code"]) is int
        and terminal["exit_code"] == 0
    )
    check(re.fullmatch(r"[a-f0-9]{64}", terminal["terminal_sha256"]))
    check(not await asyncio.wait_for(reader.read(1), 5))
    return original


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
        header = f"{args.attempt} {args.boot}\n".encode()
        if getattr(args, "inspect_s1", False):
            writer.write(b"inspect-s1 " + header)
            await writer.drain()
            raw = await asyncio.wait_for(reader.readline(), 10)
            check(raw.endswith(b"\n") and len(raw) <= 1024)
            status = json.loads(raw)
            check(status["state"] in {"inactive", "pending", "ready"})
            check(
                status
                == dict(
                    event="RuntimeHostReplayStatus",
                    attempt_id=args.attempt,
                    boot_id=args.boot,
                    state=status["state"],
                )
            )
            check(not await asyncio.wait_for(reader.read(1), 5))
            sys.stdout.write(status["state"] + "\n")
            return 0
        if args.read_s1:
            writer.write(b"read-s1 " + header)
            await writer.drain()
            raw = await asyncio.wait_for(reader.readline(), 10)
            check(raw.endswith(b"\n") and len(raw) <= LINE_LIMIT)
            result = json.loads(raw)
            check(type(result) is dict)
            check(not await asyncio.wait_for(reader.read(1), 5))
            if result.get("event") == "RuntimeHostS1Pending":
                check(
                    result
                    == {
                        "event": "RuntimeHostS1Pending",
                        "attempt_id": args.attempt,
                        "boot_id": args.boot,
                    }
                )
                return S1_PENDING
            check(result.get("event") == "NativeExecutionBootstrapRetained")
            journal = result["originals"]["startup"]["journal"]
            check(journal["attempt_id"] == args.attempt)
            check(journal["host_bootstrap"]["target"]["boot_id"] == args.boot)
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
            return 0
        writer.write((b"prepare " if getattr(args, "prepare_host", False) else b"") + header)
        await writer.drain()
        if getattr(args, "prepare_host", False):
            wire = await preparation_exchange(
                reader, writer, sys.stdin.buffer.read(16385), args.attempt, args.boot
            )
            sys.stdout.buffer.write(wire)
            return 0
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inspect-s1", action="store_true")
    mode.add_argument("--prepare-host", action="store_true")
    mode.add_argument(
        "--read-s1", action="store_true", help="Read the first S1 from the active original stream"
    )
    try:
        return asyncio.run(connect(parser.parse_args()))
    except (OSError, ValueError, TimeoutError, TypeError, KeyError):
        print("HostRelayClientRejectedOrUncertain", file=sys.stderr)
        return 126


if __name__ == "__main__":
    raise SystemExit(main())
