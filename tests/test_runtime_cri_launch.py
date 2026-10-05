"""Original approved protobuf handoff on real Go/Python/kernel control.

Creator, current policy, OS/BPF/GPU remain explicit fixtures, not live authority.
"""

import base64
import select
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_cri_control as c
import test_runtime_cri_first_create as f
from gpu_platform_agent import runtime_cri_launch as launch
from gpu_platform_agent import runtime_cri_origin as origin_module
from gpu_platform_agent import runtime_cri_transport as ipc

target = c.target
elf = c.elf
native_setup = c.native_setup
native_os = c.native_os
head = c.head
handler_setup = c.handler_setup
gpu_setup = c.gpu_setup
image_native = c.image_native
inputs = c.inputs
incoming = c.incoming
genesis = c.genesis
oracle = c.oracle
original_go_manager = c.original_go_manager


@contextmanager
def installed(genesis):
    with genesis[3].endpoint.scope() as group_origin:
        with c.installed(genesis, group_origin=group_origin) as value:
            yield value


def enrolled(server, genesis, *, wire=None):
    if wire is None:
        # ORIGINAL fixture creator prepares before any native client request.
        wire = base64.b64decode(c.command(genesis[4], operation="approved")["approved_create"])
    return launch.OriginalLaunch(server, wire)


@pytest.mark.parametrize("bad_wire", [False, True])
def test_original_go_launch_snapshot_before_same_owner(genesis, bad_wire, monkeypatch):
    with installed(genesis) as (server, listener, path, receipt):

        def forbidden(*args):
            raise AssertionError("Connect while shared native Create could hold its mutex")

        monkeypatch.setattr(origin_module, "_connect", forbidden)
        original = enrolled(server, genesis, wire=b"\x08\x80" if bad_wire else None)
        with ThreadPoolExecutor(max_workers=1) as pool:
            c.command(genesis[4], operation="launch-control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(original.handle, channel)
                if bad_wire:
                    with pytest.raises(launch.CRILaunchError):
                        task.result(timeout=10)
                    assert not server.used and server.first is None
                    f.unclaimed(genesis)
                    return
                c.state(genesis[4], "prepared")
                assert server.first.node is None and not server.first.started
                c.dispatch(genesis, receipt)
                # Existing helper finishes after same owner recorded native denial.
                until = time.monotonic() + 10
                while server.owner.completed < 1:
                    assert time.monotonic() < until
                    select.select([], [], [], 0.005)
                assert server.owner.rejected == 1
                c.command(genesis[4], operation="finish")
                task.result(timeout=10)
                c.state(genesis[4], "finished")
            first = server.first
            history = first.node.handler.authority.journal.bundle()
            assert first.origin.closed and not first.closed and server.thread.is_alive()
            # A successful member cannot enroll/reconnect as a new creation.
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
                client.connect(path)
                accepted, _ = listener.accept()
                with accepted, pytest.raises(launch.CRILaunchError):
                    original.handle(accepted)
            assert server.first is first and server.thread.is_alive()
            assert first.node.handler.authority.journal.bundle() == history


@pytest.mark.parametrize("bad", ["peer", "cid", "profile", "extra", "rights"])
def test_launch_foreign_lookup_never_exposes_original_or_enrolls(genesis, bad):
    with installed(genesis) as (server, listener, path, receipt):
        original = enrolled(server, genesis)
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.connect(path)
            channel, _ = listener.accept()
            query = {"profile": launch.PROFILE, "container_id": server.target.container_id}
            if bad == "cid":
                query["container_id"] = "b" * 64
            if bad == "profile":
                query["profile"] = "other"
            if bad == "extra":
                query["approved_create"] = "first-client-bytes"
            with open("/dev/null", "rb") as null:
                ipc.send(
                    client, query, launch.LIMIT, fds=(null.fileno(),) if bad == "rights" else ()
                )
                with channel, pytest.raises(launch.CRILaunchError):
                    original.handle(channel)
            assert client.recv(launch.LIMIT) == b""  # No original metadata disclosed.
        assert not server.used and server.first is None and server.owner is None
        f.unclaimed(genesis)


@pytest.mark.parametrize("bad", ["empty", "large", "not-bytes", "replace-wire", "hash", "fork"])
def test_launch_original_plan_is_bounded_and_not_rebased(genesis, bad):
    with installed(genesis) as (server, listener, path, receipt):
        if bad in {"empty", "large", "not-bytes"}:
            wire = {"empty": b"", "large": b"x" * 32769, "not-bytes": bytearray(b"x")}[bad]
            with pytest.raises(launch.CRILaunchError):
                launch.OriginalLaunch(server, wire)
        else:
            original = enrolled(server, genesis)
            if bad == "replace-wire":
                original.approved = b"first-client-replacement"
            if bad == "hash":
                original.approved_sha = "0" * 64
            if bad == "fork":
                original.pid += 1
            with pytest.raises(launch.CRILaunchError):
                original._current()
        assert not server.used and server.first is None
        f.unclaimed(genesis)


@pytest.mark.parametrize("after_send", [False, True])
def test_launch_response_loss_or_replacement_never_creates_custody(
    genesis, after_send, monkeypatch
):
    with installed(genesis) as (server, listener, path, receipt):
        original = enrolled(server, genesis)
        send = launch.send

        def lost(channel, value, limit):
            if after_send:
                send(channel, value, limit)
                original.approved = b"changed-after-original-lookup"
            else:
                raise OSError("private original response loss")

        monkeypatch.setattr(launch, "send", lost)
        with ThreadPoolExecutor(max_workers=1) as pool:
            c.command(genesis[4], operation="launch-control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(original.handle, channel)
                with pytest.raises(launch.CRILaunchError):
                    task.result(timeout=10)
        assert not server.used and server.first is None and server.owner is None
        f.unclaimed(genesis)


def member_endpoint(genesis, tmp_path):
    parent = genesis[3].endpoint
    directory = tmp_path / ("b" * 64)
    directory.mkdir(mode=0o700)
    record = directory / "bootstrap.json"
    record.write_bytes((Path(parent.bundle) / "bootstrap.json").read_bytes())
    record.chmod(0o600)
    return replace(
        parent,
        container_id="b" * 64,
        bundle=str(directory),
        bundle_pin=c.DirectoryPin.capture(str(directory)),
    )


def test_other_cid_reuses_held_group_origin_without_connect_or_closing_it(
    genesis, tmp_path, monkeypatch
):
    endpoint = member_endpoint(genesis, tmp_path)
    with genesis[3].endpoint.scope() as original:

        def forbidden(*args):
            raise AssertionError("shared native mutex must never be queried again")

        monkeypatch.setattr(origin_module, "_connect", forbidden)
        with endpoint.member_scope(original) as member:
            assert member.endpoint.container_id != original.endpoint.container_id
            assert member.current() == original.current() == genesis[3].identity
        assert member.closed and not original.closed
        assert original.current() == genesis[3].identity


@pytest.mark.parametrize(
    "bad",
    [
        "none",
        "fake",
        "closed",
        "socket",
        "pin",
        "boot",
        "exe",
        "namespaces",
        "bootstrap",
        "kernel-reader",
    ],
)
def test_other_cid_cannot_adopt_foreign_or_closed_group_origin(genesis, tmp_path, bad):
    endpoint = member_endpoint(genesis, tmp_path)
    with genesis[3].endpoint.scope() as original:
        parent = original
        if bad == "none":
            parent = None
        if bad == "fake":
            parent = object()
        if bad == "closed":
            original.close()
        if bad == "kernel-reader":
            original._kernel_reader = lambda: original.identity
        if bad == "socket":
            endpoint = replace(endpoint, socket_path=endpoint.socket_path + "other")
        if bad == "pin":
            endpoint = replace(
                endpoint,
                socket_pin=replace(endpoint.socket_pin, inode=endpoint.socket_pin.inode + 1),
            )
        if bad == "boot":
            endpoint = replace(endpoint, boot_id="00000000-0000-0000-0000-000000000001")
        if bad == "exe":
            endpoint = replace(endpoint, executable_sha256="0" * 64)
        if bad == "namespaces":
            endpoint = replace(endpoint, namespaces=((0, 0), *endpoint.namespaces[1:]))
        if bad == "bootstrap":
            with (Path(endpoint.bundle) / "bootstrap.json").open("ab") as record:
                record.write(b" ")
        with pytest.raises(origin_module.CRIOriginError):
            with endpoint.member_scope(parent):
                raise AssertionError("foreign member origin accepted")
    f.unclaimed(genesis)


def test_group_origin_loss_during_member_scope_never_requeries_or_adopts(genesis, tmp_path):
    endpoint = member_endpoint(genesis, tmp_path)
    with genesis[3].endpoint.scope() as original:
        with pytest.raises(origin_module.CRIOriginError):
            with endpoint.member_scope(original) as member:
                original.close()
                with pytest.raises(origin_module.CRIOriginError):
                    member.current()
        assert member.closed
    f.unclaimed(genesis)


def test_launch_requires_retained_group_not_legacy_connect_fallback(genesis):
    with c.installed(genesis) as (server, listener, path, receipt):
        wire = base64.b64decode(c.command(genesis[4], operation="approved")["approved_create"])
        with pytest.raises(launch.CRILaunchError):
            launch.OriginalLaunch(server, wire)
        assert not server.used and server.first is None
        f.unclaimed(genesis)
