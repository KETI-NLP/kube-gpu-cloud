"""Forward an authenticated controller session to the installed Unix socket."""

import asyncio
import hashlib
import hmac
import json
import os
import ssl
import stat
from pathlib import Path
from uuid import UUID

SOCKET = "/run/gpu-platform-runtime/session.sock"
CERTIFICATES = "/etc/gpu-platform/relay"
STATE = Path("/host-runtime-state")
TERMINAL_EVENT = "RuntimeHostRelayTerminal"


async def copy(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()


async def close(writer):
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 2)
    except (OSError, TimeoutError):
        writer.transport.abort()


def valid_header(raw, boot_id):
    if len(raw) != 74:
        return False
    try:
        attempt, boot = raw[:-1].decode("ascii").split(" ")
        return str(UUID(attempt)) == attempt and boot == boot_id and raw.endswith(b"\n")
    except ValueError:
        return False


def read_root_record(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if not (
            stat.S_ISREG(info.st_mode)
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == 0
            and info.st_nlink == 1
            and info.st_size <= 65536
        ):
            raise ValueError("Invalid original host record")
        return source.read(65537)


async def terminal_footer(header, boot_id):
    attempt = UUID(header[:36].decode())
    directory = STATE / ("service-control-" + attempt.hex)
    if directory.is_symlink():
        raise ValueError("Invalid host session")
    terminal = directory / "terminal.json"
    deadline = asyncio.get_running_loop().time() + 2
    while not terminal.exists() and asyncio.get_running_loop().time() < deadline:
        await asyncio.sleep(0.02)
    raw = read_root_record(terminal)
    result = json.loads(raw)
    launch = json.loads(read_root_record(directory / "launch-intent.json"))
    stream = read_root_record(directory / "stream-intent.json")
    if not (
        launch["boot_id"] == boot_id
        and result["profile"] == "gpu-platform-retained-installer-stream/v1"
        and result["stream_intent_sha256"] == hashlib.sha256(stream).hexdigest()
        and result["delivery_lost"] is False
        and result["input_uncertain"] is False
        and result["input_closed"] is True
        and type(result["original_child_exit_code"]) is int
        and 0 <= result["original_child_exit_code"] <= 125
    ):
        raise ValueError("Incomplete original host terminal")
    return (
        json.dumps(
            {
                "event": TERMINAL_EVENT,
                "attempt_id": str(attempt),
                "boot_id": boot_id,
                "terminal_sha256": hashlib.sha256(raw).hexdigest(),
                "exit_code": result["original_child_exit_code"],
            },
            separators=(",", ":"),
        ).encode()
        + b"\n"
    )


class Relay:
    def __init__(self, client_fingerprint, boot_id):
        self.client_fingerprint = client_fingerprint
        self.boot_id = boot_id
        self.session_open = False

    async def connection(self, upstream_reader, upstream_writer):
        claimed = False
        local_writer = None
        tasks = []
        try:
            certificate = upstream_writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
            if not certificate or not hmac.compare_digest(
                hashlib.sha256(certificate).hexdigest(), self.client_fingerprint
            ):
                return
            if self.session_open:
                return
            self.session_open = claimed = True
            header = await asyncio.wait_for(upstream_reader.readuntil(b"\n"), 8)
            if not valid_header(header, self.boot_id):
                return
            local_reader, local_writer = await asyncio.open_unix_connection(SOCKET)
            local_writer.write(header)
            await local_writer.drain()
            tasks = [
                asyncio.create_task(copy(upstream_reader, local_writer)),
                asyncio.create_task(copy(local_reader, upstream_writer)),
            ]
            completed, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            if tasks[1] in completed:
                tasks[1].result()
                upstream_writer.write(await terminal_footer(header, self.boot_id))
                await upstream_writer.drain()
        except (OSError, TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        except (KeyError, ValueError):
            pass
        finally:
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            if local_writer is not None:
                await close(local_writer)
            await close(upstream_writer)
            if claimed:
                self.session_open = False


async def main():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_cert_chain(f"{CERTIFICATES}/tls.crt", f"{CERTIFICATES}/tls.key")
    context.load_verify_locations(cafile=f"{CERTIFICATES}/client-ca.crt")
    relay = Relay(os.environ["GP_CLIENT_CERT_SHA256"], os.environ["GP_BOOT_ID"])
    server = await asyncio.start_server(
        relay.connection,
        host=os.environ["GP_LISTEN_ADDRESS"],
        port=int(os.environ["GP_LISTEN_PORT"]),
        ssl=context,
        ssl_handshake_timeout=8,
        ssl_shutdown_timeout=2,
        limit=4096,
        backlog=16,
    )
    print("runtime relay listening", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
