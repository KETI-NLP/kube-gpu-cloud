"""Exercise the node relay with a local reply stream and private retained files."""

import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest


@pytest.fixture
def relay(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / "deploy/runtime-host/files/relay.py"
    spec = importlib.util.spec_from_file_location("relay_s1_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.STATE = tmp_path
    # Model the enrolled host owner's uid while retaining real directory/file/inode checks.
    real_stat = os.fstat

    def host_stat(fd):
        fields = list(real_stat(fd))
        fields[4] = 0
        return os.stat_result(fields)

    monkeypatch.setattr(module.os, "fstat", host_stat)
    return module


@pytest.mark.parametrize(
    "fault", [None, "other-boot", "other-attempt", "other-inode", "changed-wire", "missing"]
)
@pytest.mark.parametrize("preparing", [False, True])
def test_first_s1_precedes_later_replies_only_with_original(relay, tmp_path, fault, preparing):
    attempt, boot = uuid4(), str(uuid4())
    prefix = (
        b'{"event":"ReviewedHostHandlesRetained"}\n{"event":"ExecutionInputRetained"}\n'
        if preparing
        else b""
    )
    reply_file = "reply-00003.json" if preparing else "reply-00001.json"
    store = tmp_path / ("service-control-" + ("preparation-" if preparing else "") + attempt.hex)
    store.mkdir(mode=0o700)
    info = store.stat()

    def save(name, data):
        path = store / name
        path.write_bytes(data)
        path.chmod(0o600)

    save("launch-intent.json", json.dumps({"boot_id": boot, "wrapper_pid": 22}).encode())
    save(
        "stream-intent.json",
        json.dumps(
            {
                "profile": "gpu-platform-retained-installer-stream/v1",
                "directory_pin": [
                    info.st_dev,
                    info.st_ino + (fault == "other-inode"),
                    0,
                    info.st_mode,
                ],
                "original_wrapper_pid": 22,
            }
        ).encode(),
    )
    report = {
        "event": "NativeExecutionBootstrapRetained",
        "originals": {
            "startup": {
                "journal": {
                    "host_bootstrap": {
                        "target": {"boot_id": str(uuid4()) if fault == "other-boot" else boot}
                    },
                    "attempt_id": str(uuid4()) if fault == "other-attempt" else str(attempt),
                }
            }
        },
    }
    raw = json.dumps(report).encode() + b"\n"
    if fault != "missing":
        save(reply_file, b" " + raw if fault == "changed-wire" else raw)
    sent = bytearray()

    async def exercise():
        header = f"{attempt} {boot}\n".encode()
        service = relay.Relay(hashlib.sha256(b"controller").hexdigest(), boot, str(attempt))
        reader = asyncio.StreamReader()
        reader.feed_data(prefix + raw + b'{"later":true}\n')
        reader.feed_eof()
        writer = SimpleNamespace(write=sent.extend, drain=lambda: asyncio.sleep(0))
        forward = relay.forward_preparation if preparing else relay.forward_replies
        await forward(reader, writer, header, boot, service.remember_s1)
        service.preparation_open = preparing
        service.session_open = True

        async def replay(request, certificate=b"controller"):
            incoming = asyncio.StreamReader()
            incoming.feed_data(request)
            result = bytearray()
            peer = SimpleNamespace(getpeercert=lambda **_: certificate)
            outgoing = SimpleNamespace(
                get_extra_info=lambda _: peer,
                write=result.extend,
                drain=lambda: asyncio.sleep(0),
                close=lambda: None,
                wait_closed=lambda: asyncio.sleep(0),
            )
            await service.connection(incoming, outgoing)
            return bytes(result)

        # A replay completes with just its header; it never consumes launch data.
        assert await replay(b"read-s1 " + header) == raw
        assert await replay(b"read-s1 " + header) == raw
        assert not await replay(b"read-s1 " + header, b"other")
        assert not await replay(f"read-s1 {uuid4()} {boot}\n".encode())
        assert not await replay(header)
        original_s1, service.original_s1 = service.original_s1, None
        assert json.loads(await replay(b"read-s1 " + header)) == {
            "event": "RuntimeHostS1Pending",
            "attempt_id": str(attempt),
            "boot_id": boot,
        }
        service.original_s1 = original_s1
        assert service.session_open
        save(reply_file, raw + b"\n")
        assert not await replay(b"read-s1 " + header)
        save(reply_file, raw)
        service.session_open = False
        assert not await replay(b"read-s1 " + header)

        # A valid controller certificate on an idle relay must not reach the
        # host socket for a different attempt on the same boot.
        async def unexpected_connect(*args, **kwargs):
            pytest.fail("out-of-scope launch reached the host socket")

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(asyncio, "open_unix_connection", unexpected_connect)
            assert not await replay(f"{uuid4()} {boot}\n".encode())

    if fault:
        with pytest.raises((ValueError, FileNotFoundError)):
            asyncio.run(exercise())
        assert sent == prefix
    else:
        asyncio.run(exercise())
        assert sent == prefix + raw + b'{"later":true}\n'


@pytest.mark.parametrize("fault", [None, "wrong-boot", "wrong-attempt", "extra-bytes", "eof"])
def test_client_distinguishes_pinned_pending_reply_from_rejection(monkeypatch, capsys, fault):
    from scripts import runtime_host_relay_client as client

    attempt, boot = str(uuid4()), str(uuid4())
    response = {
        "event": "RuntimeHostS1Pending",
        "attempt_id": str(uuid4()) if fault == "wrong-attempt" else attempt,
        "boot_id": str(uuid4()) if fault == "wrong-boot" else boot,
    }
    sent = bytearray()

    async def open_connection(*args, **kwargs):
        reader = asyncio.StreamReader()
        if fault != "eof":
            reader.feed_data(json.dumps(response).encode() + b"\n")
        if fault == "extra-bytes":
            reader.feed_data(b"x")
        reader.feed_eof()
        peer = SimpleNamespace(getpeercert=lambda **_: b"server-certificate")
        return reader, SimpleNamespace(
            get_extra_info=lambda _: peer,
            write=sent.extend,
            drain=lambda: asyncio.sleep(0),
            close=lambda: None,
            wait_closed=lambda: asyncio.sleep(0),
        )

    monkeypatch.setattr(client.asyncio, "open_connection", open_connection)
    for method in ("load_verify_locations", "load_cert_chain"):
        monkeypatch.setattr(client.ssl.SSLContext, method, lambda *_args, **_kwargs: None)
    args = SimpleNamespace(
        address="127.0.0.1",
        port=8443,
        hostname="relay.local",
        attempt=attempt,
        boot=boot,
        ca="",
        certificate="",
        key="",
        read_s1=True,
        server_sha256=hashlib.sha256(b"server-certificate").hexdigest(),
    )
    if fault:
        with pytest.raises(ValueError):
            asyncio.run(client.connect(args))
    else:
        assert asyncio.run(client.connect(args)) == client.S1_PENDING
    assert capsys.readouterr().out == ""
    assert sent == f"read-s1 {attempt} {boot}\n".encode()
