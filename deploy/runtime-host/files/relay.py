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
MAX_REPLY = 2 * 1024**2 + 1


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


def read_root_record(path, *, dir_fd=None, maximum=65536):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if not (
            stat.S_ISREG(info.st_mode)
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == 0
            and info.st_nlink == 1
            and 0 < info.st_size <= maximum
        ):
            raise ValueError("Invalid original host record")
        raw = source.read(maximum + 1)
        if len(raw) != info.st_size:
            raise ValueError("Changed original host record")
        return raw


def check_first_s1(raw, attempt, boot_id, *, preparation_reply=None):
    """Bind the live reply to the retained first record of this original stream."""
    report = json.loads(raw)
    if not isinstance(report, dict):
        raise ValueError("Invalid original host reply")
    if report.get("event") != "NativeExecutionBootstrapRetained":
        return False
    journal = report["originals"]["startup"]["journal"]
    if preparation_reply is None:
        directory = STATE / ("service-control-" + attempt.hex)
        reply_name = "reply-00001.json"
    else:
        if not 2 <= preparation_reply <= 4096:
            raise ValueError("Invalid preparation reply position")
        directory = STATE / ("service-control-preparation-" + attempt.hex)
        reply_name = f"reply-{preparation_reply:05d}.json"
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError("Invalid original host directory")
        stream = json.loads(read_root_record("stream-intent.json", dir_fd=fd))
        launch = json.loads(read_root_record("launch-intent.json", dir_fd=fd))
        first = read_root_record(reply_name, dir_fd=fd, maximum=MAX_REPLY)
        if not (
            journal["attempt_id"] == str(attempt)
            and journal["host_bootstrap"]["target"]["boot_id"] == boot_id == launch["boot_id"]
            and stream["profile"] == "gpu-platform-retained-installer-stream/v1"
            and stream["directory_pin"] == [info.st_dev, info.st_ino, info.st_uid, info.st_mode]
            and stream["original_wrapper_pid"] == launch["wrapper_pid"]
            and hmac.compare_digest(raw, first)
            and os.path.samestat(info, directory.lstat())
        ):
            raise ValueError("Original host S1 mismatch")
    finally:
        os.close(fd)
    return True


async def forward_replies(reader, writer, header, boot_id, remember=None):
    first = await reader.readline()
    if not first:
        return
    if len(first) > MAX_REPLY or not first.endswith(b"\n"):
        raise ValueError("Incomplete original host reply")
    original = check_first_s1(first, UUID(header[:36].decode("ascii")), boot_id)
    writer.write(first)
    await writer.drain()
    if original and remember is not None:
        remember(header, first)
    await copy(reader, writer)


async def forward_preparation(reader, writer, header, boot_id, remember):
    # The wrapper numbers and fsyncs complete reply lines before forwarding them.
    attempt = UUID(header[:36].decode("ascii"))
    index = 0
    bound = False
    while raw := await reader.readline():
        index += 1
        if index > 4096 or len(raw) > MAX_REPLY or not raw.endswith(b"\n"):
            raise ValueError("Incomplete preparation reply")
        reply = json.loads(raw)
        if not isinstance(reply, dict):
            raise ValueError("Invalid preparation reply")
        event = reply.get("event")
        if event == "NativeExecutionBootstrapRetained":
            if not bound or not check_first_s1(raw, attempt, boot_id, preparation_reply=index):
                raise ValueError("Unbound preparation S1")
            remember(header, raw, index)
            writer.write(raw)
            await writer.drain()
            await copy(reader, writer)
            return
        if event == "ExecutionInputRetained":
            bound = True
        writer.write(raw)
        await writer.drain()


async def terminal_footer(header, boot_id, *, preparing=False):
    attempt = UUID(header[:36].decode())
    directory = STATE / ("service-control-" + ("preparation-" if preparing else "") + attempt.hex)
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
    def __init__(self, client_fingerprint, boot_id, replay_attempt=None):
        self.client_fingerprint = client_fingerprint
        self.boot_id = boot_id
        self.session_open = False
        self.preparation_open = False
        self.replay_header = (
            f"{UUID(replay_attempt)} {boot_id}\n".encode("ascii") if replay_attempt else None
        )
        self.original_s1 = None

    def remember_s1(self, header, raw, preparation_reply=None):
        if header == self.replay_header:
            self.original_s1 = (raw, preparation_reply)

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
            header = await asyncio.wait_for(upstream_reader.readuntil(b"\n"), 8)
            if header.startswith(b"inspect-s1 "):
                if header[len(b"inspect-s1 ") :] == self.replay_header:
                    state = "inactive"
                    if self.session_open:
                        state = "ready" if self.original_s1 is not None else "pending"
                    reply = dict(
                        event="RuntimeHostReplayStatus",
                        attempt_id=self.replay_header[:36].decode(),
                        boot_id=self.boot_id,
                        state=state,
                    )
                    upstream_writer.write(json.dumps(reply).encode("ascii") + b"\n")
                    await upstream_writer.drain()
                return
            if header.startswith(b"read-s1 "):
                if self.session_open and header[8:] == self.replay_header:
                    attempt = UUID(header[8:44].decode("ascii"))
                    if self.original_s1 is None:
                        upstream_writer.write(
                            json.dumps(
                                dict(
                                    event="RuntimeHostS1Pending",
                                    attempt_id=str(attempt),
                                    boot_id=self.boot_id,
                                )
                            ).encode("ascii")
                            + b"\n"
                        )
                        await upstream_writer.drain()
                    else:
                        raw, index = self.original_s1
                        if self.preparation_open != (index is not None):
                            raise ValueError("Changed original stream")
                        if check_first_s1(raw, attempt, self.boot_id, preparation_reply=index):
                            upstream_writer.write(raw)
                            await upstream_writer.drain()
                return
            preparing = header.startswith(b"prepare ")
            if preparing and (self.replay_header is None or header[8:] != self.replay_header):
                return
            original = header[8:] if preparing else header
            if self.session_open or not valid_header(original, self.boot_id):
                return
            if self.replay_header is not None and original != self.replay_header:
                return
            self.session_open = claimed = True
            self.preparation_open = preparing
            local_reader, local_writer = await asyncio.open_unix_connection(SOCKET, limit=MAX_REPLY)
            local_writer.write(header)
            await local_writer.drain()
            tasks = [
                asyncio.create_task(copy(upstream_reader, local_writer)),
                asyncio.create_task(
                    forward_preparation(
                        local_reader, upstream_writer, original, self.boot_id, self.remember_s1
                    )
                    if preparing
                    else forward_replies(
                        local_reader, upstream_writer, header, self.boot_id, self.remember_s1
                    )
                ),
            ]
            completed, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            if tasks[1] in completed:
                tasks[1].result()
                upstream_writer.write(
                    await terminal_footer(original, self.boot_id, preparing=True)
                    if preparing
                    else await terminal_footer(original, self.boot_id)
                )
                await upstream_writer.drain()
        except (OSError, TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        except (KeyError, ValueError):
            pass
        finally:
            if claimed:
                self.original_s1 = None
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            if local_writer is not None:
                await close(local_writer)
            await close(upstream_writer)
            if claimed:
                self.session_open = False
                self.preparation_open = False


async def main():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_cert_chain(f"{CERTIFICATES}/tls.crt", f"{CERTIFICATES}/tls.key")
    context.load_verify_locations(cafile=f"{CERTIFICATES}/client-ca.crt")
    relay = Relay(
        os.environ["GP_CLIENT_CERT_SHA256"],
        os.environ["GP_BOOT_ID"],
        os.getenv("GP_S1_REPLAY_ATTEMPT"),
    )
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
