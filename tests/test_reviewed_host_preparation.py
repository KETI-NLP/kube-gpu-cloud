import io
import json
import os
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical

from scripts import runtime_reviewed_host_preparation as prep
from scripts.build_runtime_host_session import worker_source


def example():
    request = {
        k: str(uuid4())
        for k in (
            "cluster_uid",
            "node_uid",
            "boot_id",
            "attempt_id",
            "deployment_id",
            "scope_id",
            "namespace_uid",
            "sender_pod_uid",
            "review_uid",
            "request_uid",
        )
    }
    host = {k: request[k] for k in ("cluster_uid", "node_uid", "boot_id", "attempt_id")}
    request.update(
        action="StartOriginalSession",
        prepared_images_sha256="c" * 64,
        valid_until=(datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
    )
    pid = dict(
        pid=2423,
        parent_pid=42,
        start_ticks=1,
        boot_id=host["boot_id"],
        uid=0,
        gid=0,
        executable_sha256="a" * 64,
        cgroup="/",
        namespaces=[[1, 2]] * 3,
    )
    socket = dict(
        path=prep.PRIMARY_ENDPOINT, pin=dict(device=1, inode=12, owner=0, group=0, mode=0o140660)
    )
    packet = prep.preparation_packet(request, pid, socket)
    return host, json.loads(packet)


@pytest.mark.parametrize(
    "fault",
    [None, "foreign-node", "expired", "foreign-endpoint", "unknown-command", "legacy-start"],
)
def test_fixed_stream_replays_original_and_closes_owned_handles(monkeypatch, fault):
    host, value = example()
    if fault == "foreign-node":
        value["request"]["node_uid"] = str(uuid4())
    if fault == "expired":
        value["request"]["valid_until"] = datetime.now(UTC).isoformat()
    if fault == "foreign-endpoint":
        value["socket"]["path"] = "/run/other"
    if fault == "legacy-start":
        value["operator_token"] = "fixture"
    events = []

    @contextmanager
    def acquire(original, endpoint, boot, selection):
        assert (endpoint, boot, selection) == (
            prep.PRIMARY_ENDPOINT,
            host["boot_id"],
            value["socket"],
        )
        events.append("acquire")
        records = {"kubelet": asdict(original), "primary": asdict(original)}
        try:
            yield SimpleNamespace(identities=lambda: records)
        finally:
            events.append("release")

    monkeypatch.setattr(prep.os, "readlink", lambda _: "/usr/bin/kubelet")
    r, w = os.pipe()
    output = io.BytesIO()
    with os.fdopen(w, "wb") as send:
        send.write(
            canonical(value)
            + b"\nread-preparation\n"
            + (b"activate\n" if fault == "unknown-command" else b"close\n")
        )
    with os.fdopen(r, "rb") as incoming:
        if fault:
            with pytest.raises(ValueError):
                prep.serve_stream(host, acquire, incoming, output)
        else:
            prep.serve_stream(host, acquire, incoming, output)
    assert events == (["acquire", "release"] if fault in (None, "unknown-command") else [])
    if not fault:
        first, replay, closed = output.getvalue().splitlines()
        assert first == replay and json.loads(first)["event"] == prep.RESPONSE
        assert json.loads(closed) == dict(
            event="ReviewedHostPreparationClosed", attempt_id=host["attempt_id"]
        )


def test_preparation_claim_keeps_runtime_slot_and_loader_separate():
    host, _ = example()
    ns = {"__name__": "installed_worker"}
    exec(
        worker_source(
            "/var/lib/gpu-platform/runtime-pilot-" + "1" * 32,
            "2" * 64,
            host["cluster_uid"],
            host["node_uid"],
        ),
        ns,
    )

    def run(header):
        ns["socket_request"] = lambda: header
        ns["remote_main"] = lambda c, p, **options: (c, p, options)
        ns["sys"] = SimpleNamespace(flags=SimpleNamespace(optimize=0), argv=["worker"])
        return ns["main"]()

    header = [host["attempt_id"], host["boot_id"]]
    normal, legacy, normal_options = run(header)
    preparation, limited, options = run(["prepare", *header])
    assert normal_options == {} and options == {"preparation_body_limit": prep.MAX_TEMPLATE_MESSAGE}
    assert normal["session"] != preparation["session"] and normal["stage"] != preparation["stage"]
    assert "run_pinned_packet(" in legacy and "run_pinned_packet(" not in limited
    compile(limited, "installed_prepare", "exec")


@pytest.mark.parametrize(
    "fault",
    [None, "journal", "originals", "foreign-archive", "modified-measurements", "child-exited"],
)
def test_original_child_and_runtime_remain_together_until_close(monkeypatch, tmp_path, fault):
    from gpu_platform_agent.runtime_first_bootstrap_journal import FirstBootstrapJournal
    from test_runtime_first_bootstrap_journal import case

    host, value = example()
    host["prefix"] = "/var/lib/gpu-platform/runtime-pilot-" + "a" * 32
    directory = host["prefix"] + "/images/"
    monkeypatch.setattr(prep.platform, "machine", lambda: "x86_64")
    value["images"] = {
        role: dict(
            architecture="amd64",
            archive=directory + name,
            reference="repo@sha256:" + "a" * 64,
        )
        for role, name in [
            ("application", "approved-user-amd64-aaaaaaaaaaaa.tar"),
            ("sandbox", "original-pause.tar"),
        ]
    }
    host["reviewed_images"] = json.loads(json.dumps(value["images"]))
    measured = {"sandbox": {"tree_sha256": "c" * 64}, "application": {"tree_sha256": "d" * 64}}
    value["request"]["prepared_images_sha256"] = prep.digest(measured)
    if fault == "foreign-archive":
        value["images"]["application"]["archive"] = "/tmp/other.tar"
    events = []

    class Child:
        def __init__(self, images):
            assert images == value["images"]
            events.append("create")

        def prepare(self, *, report_images):
            assert report_images
            events.append("prepare")

        def original_measurements(self):
            return canonical(measured if fault != "modified-measurements" else {})

        def check_images(self):
            if fault == "child-exited" and "read" in events:
                raise ValueError("child exited")
            events.append("read")

        def close(self):
            events.append("close-child")

    @contextmanager
    def acquire(*_):
        events.append("enter")
        try:
            yield SimpleNamespace(
                identities=lambda: {
                    "kubelet": value["kubelet"],
                    "primary": value["kubelet"] | {"pid": 2424},
                }
            )
        finally:
            events.append("release")

    monkeypatch.setattr(prep, "PreparedKubeletChild", Child)
    monkeypatch.setattr(prep.os, "readlink", lambda _: "/usr/bin/kubelet")
    read, write = os.pipe()
    with os.fdopen(write, "wb") as out:
        out.write(b"read-preparation\n")
        if fault == "originals":
            supplied = dict(
                template={"execution": {"kubernetes": {"namespace": "test"}}},
                executor={"subject": "system:serviceaccount:test:executor"},
            )
            raw = canonical(supplied)
            out.write(
                f"bind-template {len(raw)}\n".encode() + raw + b"read-template\nread-s1\nread-s1\n"
            )
            monkeypatch.setattr(prep, "bind_execution_input", lambda packet, *_: packet["template"])
        out.write(b"close\n")
    if fault in ("journal", "originals"):
        startup, parent, parent_pin = case(tmp_path)
        value["journal_inputs"] = {}
        monkeypatch.setattr(prep, "journal_startup", lambda *args: (startup, parent_pin))
    if fault == "originals":
        init = value["kubelet"] | {"pid": 1, "parent_pid": 0}

        @contextmanager
        def pin(process):
            events.append(("pin", process.pid))
            try:
                yield SimpleNamespace(original=process, inspect=lambda: process)
            finally:
                events.append(("unpin", process.pid))

        monkeypatch.setattr(prep, "KernelProcessHandle", pin)
        root = tmp_path / "kubelet.conf.d"
        root.mkdir(mode=0o700)
        defaults = root / prep.route.DEFAULT
        defaults.write_bytes(b"original\n")
        defaults.chmod(0o600)
        monkeypatch.setattr(prep.route, "HOST", root)
        boot = prep.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        for source in (value["kubelet"], init, value["request"], host):
            source["boot_id"] = boot
        actor = prep.identity(value["kubelet"] | {"pid": 2425})
        monkeypatch.setattr(prep.ShimIdentity, "inspect_kernel", lambda _: actor)
        value["host_inputs"] = {"init": init, "route_expected": prep.route.snapshot(root)}
        value["journal_inputs"]["target"] = {"trial_namespace": "test"}
        value["execution_input"] = {
            "executor": {
                "subject": "system:serviceaccount:test:executor",
                "uid": str(uuid4()),
                "system_pod_create": False,
                "s1_name": "gp-s1-" + value["request"]["deployment_id"],
            },
            "template_sha256": prep.digest(supplied["template"]),
        }
    result = io.BytesIO()
    with os.fdopen(read, "rb") as source:
        if fault not in (None, "journal", "originals"):
            with pytest.raises(ValueError):
                prep.serve_preparation(value, host, acquire, source, result)
        else:
            prep.serve_preparation(
                value, host, acquire, source, result, journal_type=FirstBootstrapJournal
            )
            first, replay, *bindings, closed = result.getvalue().splitlines()
            assert first == replay
            if fault in ("journal", "originals"):
                assert json.loads(first)["journal"]["directory"] == startup["journal"]["directory"]
                assert list(parent.iterdir()) == [parent / startup["journal"]["attempt_id"]]
            if fault == "originals":
                assert len(bindings) == 4 and bindings[0] == bindings[1]
                assert bindings[2] == bindings[3]
                report = json.loads(bindings[2])
                assert report["event"] == "NativeExecutionBootstrapRetained"
                assert (
                    report["no_runtime_attempt"] and not report["physical_or_settlement_authority"]
                )
                sealed = report["originals"]
                assert sealed["bootstrap_journal"] == json.loads(first)["journal"]
                assert sealed["controller_execution_input"] == json.loads(bindings[0])
                assert sealed["prepared_template"] == supplied["template"]
                assert all(sealed[k] == v for k, v in json.loads(first)["host_originals"].items())
                assert json.loads(bindings[0]) == dict(
                    event="ExecutionInputRetained",
                    executor=supplied["executor"],
                    preparation_sha256=prep.digest(json.loads(first)),
                    template_sha256=prep.digest(supplied["template"]),
                )
                originals = json.loads(first)["host_originals"]
                assert originals["init"] == init and originals["actor"]["pid"] == actor.pid
                assert originals["prepared_images"] == measured
                assert originals["prepared_route"]["baseline_sha256"] == prep.digest(
                    value["host_inputs"]["route_expected"]
                )
                assert [e for e in events if isinstance(e, tuple)] == [
                    ("pin", 1),
                    ("pin", actor.pid),
                    ("unpin", actor.pid),
                    ("unpin", 1),
                ]
            assert json.loads(first)["prepared_images_sha256"] == prep.digest(measured)
            assert json.loads(closed)["event"] == "ReviewedHostPreparationClosed"
    assert events[-1] == "release"
    assert events.count("create") == (0 if fault == "foreign-archive" else 1)
    if "create" in events:
        assert events[-2] == "close-child"
    if not fault:
        assert events == ["enter", "create", "prepare", "read", "read", "close-child", "release"]


def test_packaged_child_and_parent_import_the_same_image_implementation():
    import subprocess
    import sys

    from scripts.build_runtime_host_session import image_child_modules

    script = (
        image_child_modules()
        + """
import inspect
check = "assert 'report_images' in inspect.signature(_m.PreparedKubeletChild.prepare).parameters"
exec(check)
header, point, _ = _m._BOOTSTRAP.partition("from gpu_platform_agent.runtime_kubelet_images import serve_child")
assert point
# Split at the final real import (the embedded modules are compressed).
import subprocess
subprocess.run([sys.executable, "-I", "-B", "-c", header + "import inspect\\n" + check], check=True)
"""
    )
    subprocess.run([sys.executable, "-I", "-B", "-c", script], check=True)


def test_installer_pins_image_references_and_content_addressed_archive_names():
    from scripts.build_runtime_host_session import installed_images

    path = "/var/lib/gpu-platform/runtime-pilot-" + "b" * 32 + "/images/"
    images = {
        role: {
            "architecture": "arm64",
            "reference": "repo@sha256:" + "a" * 64,
            "archive": path + name,
        }
        for role, name in (
            ("sandbox", "original-pause.tar"),
            ("application", "approved-user-arm64-aaaaaaaaaaaa.tar"),
        )
    }
    assert installed_images(images) == images
    images["application"]["reference"] = "repo@sha256:" + "c" * 64
    with pytest.raises(ValueError):
        installed_images(images)


def test_controller_reads_first_response_once_and_detects_changed_replay(monkeypatch):
    from scripts import runtime_host_relay_transport as relay

    host, offer = example()
    session = object.__new__(relay.ReviewedHostSession)
    session.plan, session.offer, session.original = host, offer, None
    checks, commands = [], []
    session.current = lambda: checks.append("current")
    session.channel = SimpleNamespace(sendall=commands.append)
    wire = b'{"test":"original"}\n'
    lines = iter([wire, wire, wire, b'{"test":"changed"}\n'])
    session.line = lambda: next(lines)
    accepted = []
    monkeypatch.setattr(
        relay, "preparation_receipt", lambda p, o, raw: accepted.append((p, o, raw))
    )
    assert session.read() == session.read() == {"test": "original"}
    with pytest.raises(ValueError):
        session.read()
    assert session.original == wire and accepted == [(host, offer, wire)]
    assert commands == [b"read-preparation\n"] * 3


@pytest.mark.parametrize("exit_code", [0, 1])
def test_expired_preparation_only_allows_terminal_readback(exit_code):
    from scripts import runtime_host_relay_transport as relay

    host, _ = example()
    session = object.__new__(relay.ReviewedHostSession)
    session.offer = {}
    session.plan = host
    session.deadline = datetime.now(UTC) - timedelta(seconds=1)
    ack = dict(event="ReviewedHostPreparationClosed", attempt_id=host["attempt_id"])
    footer = dict(
        event="RuntimeHostRelayTerminal",
        attempt_id=host["attempt_id"],
        boot_id=host["boot_id"],
        exit_code=exit_code,
        terminal_sha256="a" * 64,
    )
    session.reader = io.BytesIO(canonical(ack) + b"\n" + canonical(footer) + b"\n")
    commands = []
    session.channel = SimpleNamespace(sendall=commands.append, settimeout=lambda _: None)
    session.resources = SimpleNamespace(close=lambda: None)
    with pytest.raises(ValueError):
        session.line(original_s1=True)
    if exit_code:
        with pytest.raises(relay.HostPreparationEnded) as end:
            session.close()
        assert end.value.record == footer
    else:
        assert session.close() == footer
    assert commands == [b"close\n"]


def test_current_kubelet_confirmation_uses_same_offer_and_held_process(monkeypatch):
    from dataclasses import replace

    from scripts import runtime_host_relay_transport as relay

    host, offer = example()
    original = prep.identity(offer["kubelet"])
    live = replace(original, pid=original.pid + 1, start_ticks=original.start_ticks + 3)
    binary = "/var/lib/rancher/rke2/data/reviewed/bin/kubelet"

    def select(path, expected):
        assert path == binary and expected == original
        return live

    monkeypatch.setattr(prep, "current_kubelet", select)
    monkeypatch.setattr(
        prep, "check_start", lambda v, h, now: (original, now + timedelta(minutes=1))
    )
    offer["execution_input"] = {"template_sha256": "a" * 64}
    proposal = dict(operation="InspectReviewedKubelet", offer=offer, path=binary)
    outgoing = io.BytesIO()
    session = object.__new__(relay.ReviewedHostSession)
    session.offer = offer
    session.line = outgoing.getvalue
    session.current = lambda: None
    confirmed = []
    session.channel = SimpleNamespace(sendall=confirmed.append)
    held = []

    @contextmanager
    def handle(process):
        assert process == live
        held.append(process)
        try:
            yield SimpleNamespace(inspect=lambda: process)
        finally:
            held.pop()

    monkeypatch.setattr(prep, "KernelProcessHandle", handle)

    def read(stream, limit, deadline):
        if not held:
            return canonical(proposal) + b"\n"
        session.confirm_kubelet()
        return confirmed.pop()

    monkeypatch.setattr(prep, "read_command", read)

    def serve(actual, *args, **kwargs):
        assert held == [live] and prep.identity(actual["kubelet"]) == live
        assert canonical(actual) == canonical(session.offer)
        assert prep.identity(offer["kubelet"]) == original
        return "prepared"

    monkeypatch.setattr(prep, "serve_preparation", serve)
    assert prep.serve_stream(host, None, io.BytesIO(), outgoing) == "prepared"
    assert not held
    for wrong in (
        replace(live, executable_sha256="f" * 64),
        replace(live, cgroup="/other"),
        replace(live, boot_id=str(uuid4())),
        replace(live, uid=1),
    ):
        with pytest.raises(ValueError):
            prep.check_kubelet_incarnation(original, wrong)


def test_original_exit_before_preparation_is_identified_and_cannot_count_as_s1():
    from scripts import runtime_host_relay_transport as relay

    host, offer = example()
    session = object.__new__(relay.ReviewedHostSession)
    session.plan, session.offer = host, offer
    session.deadline = datetime.now(UTC) + timedelta(minutes=1)
    session.channel = SimpleNamespace(settimeout=lambda _: None)
    end = {k: host[k] for k in ("attempt_id", "boot_id")}
    end.update(event="RuntimeHostRelayTerminal", terminal_sha256="f" * 64, exit_code=1)
    session.reader = io.BytesIO(canonical(end) + b"\n")
    with pytest.raises(relay.HostPreparationEnded) as exc:
        session.line()
    assert exc.value.record == end
    session.reader = io.BytesIO(canonical(dict(end, attempt_id=str(uuid4()))) + b"\n")
    with pytest.raises(ValueError, match="OriginalHostRelayTransportRejected"):
        session.line()


def test_controller_closes_other_reviewed_host_after_terminal_loss(tmp_path):
    from scripts.runtime_operator_native_session import OriginalNativeOperatorSession

    session = object.__new__(OriginalNativeOperatorSession)
    session._pair = SimpleNamespace(_owner=lambda: None, directory=tmp_path)
    session._driver = None
    session._read_node_starts = lambda: {}
    session._preparation_terminals = {}
    closed = []

    def closing(uid):
        def close():
            closed.append(uid)
            if uid == "spark":
                raise EOFError()
            return {"event": "RuntimeHostRelayTerminal", "exit_code": 0}

        return SimpleNamespace(close=close, resources=SimpleNamespace(close=lambda: None))

    session._prepared_hosts = {n: closing(n) for n in ("workstation1", "spark")}
    with pytest.raises(EOFError):
        session.close_prepared_hosts()
    assert set(closed) == {"spark", "workstation1"}
    assert session._prepared_hosts == {"spark": None, "workstation1": None}


@pytest.mark.parametrize("change", [None, "defaults", "active", "other-plan", "retired"])
def test_retained_route_is_staged_once_and_checked_on_each_read(tmp_path, monkeypatch, change):
    from pathlib import Path

    from gpu_platform_agent import runtime_kubelet_route as route

    root = tmp_path / "kubelet.conf.d"
    root.mkdir(mode=0o700)
    defaults = root / route.DEFAULT
    defaults.write_bytes(b"original\n")
    defaults.chmod(0o600)
    monkeypatch.setattr(route, "HOST", root)
    host, _ = example()
    host.update(
        prefix="/var/lib/gpu-platform/runtime-pilot-" + "1" * 32,
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    expected = route.snapshot(root)
    receipt, current = prep.prepare_original_route(host, expected)
    own = Path(receipt["directory"])
    assert own.parent == root and own.name == ".gpu-platform-route-" + host["attempt_id"]
    assert set(os.listdir(own)) == {"body", "plan.json"}
    current()
    with pytest.raises(FileExistsError):
        prep.prepare_original_route(host, expected)
    assert not (root / route.LEAF).exists()
    if change == "defaults":
        defaults.write_bytes(b"changed\n")
    if change == "active":
        (root / route.LEAF).write_bytes(b"foreign\n")
    if change == "other-plan":
        (own / "plan.json").write_bytes(b"{}\n")
    if change == "retired":
        (own / "retire-intent.json").touch()
    if change:
        with pytest.raises(ValueError):
            current()
    else:
        current()
        assert defaults.read_bytes() == b"original\n"


def test_controller_validates_preparation_against_original_journal_and_offer(tmp_path):
    from uuid import UUID

    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from test_runtime_gpu_host_bootstrap import inputs

    from scripts.runtime_host_relay_transport import preparation_receipt

    startup = inputs(tmp_path)
    decl = startup["journal"]["host_bootstrap"]
    target = decl["target"]
    plan, offer = example()
    scope = {k: target[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    plan.update(scope, prefix=startup["daemon"]["prefix"])
    offer["request"].update(scope, namespace_uid=target["trial_namespace_uid"])
    offer["kubelet"]["boot_id"] = plan["boot_id"]
    attempt = UUID(plan["attempt_id"])
    stage = "/run/gp-original-ssh-stage-preparation-" + attempt.hex
    startup["bootstrap_credentials"] = dict(
        ca_file=stage + "/bootstrap-ca.pem",
        token_file=stage + "/bootstrap.token",
        connect_address="127.0.0.1",
    )
    pin = dict(device=1, inode=2, owner=0, mode=0o40700)
    store = dict(root="/TEST/store", root_pin=pin, helper_sha256="e" * 64)
    decl["daemon"].update(execution_profile=prep.NATIVE_IMAGES, image_store=store)
    startup["daemon"] = decl["daemon"]
    journal = startup["journal"]
    journal.update(
        attempt_id=str(attempt), directory=plan["prefix"] + "/state/journal/host/" + str(attempt)
    )
    (tmp_path / "journal").mkdir(mode=0o700)
    local = S1InstallJournal(
        **(journal | {"directory": str(tmp_path / "journal")}), registered=None, items=None
    )
    try:
        header = prep.digest(local.header)
    finally:
        local.close()
    offer["journal_inputs"] = {
        k: decl[k] for k in ("target", "expected_subject", "manager", "link_pin")
    }
    offer["journal_inputs"].update(image_store=store, connect_address="127.0.0.1")
    images = {
        k: dict(reference="repo@sha256:" + "d" * 64, architecture="amd64")
        for k in ("application", "sandbox")
    }
    offer["images"] = images
    measurements = {
        k: dict(v, manifest_sha256="d" * 64, config_sha256="a" * 64, tree_sha256="b" * 64)
        for k, v in images.items()
    }
    offer["request"]["prepared_images_sha256"] = prep.digest(measurements)
    init = offer["kubelet"] | {"pid": 1, "parent_pid": 0}
    offer["host_inputs"] = dict(
        init=init, route_expected=dict(directory=pin, defaults=pin | {"sha256": "b" * 64})
    )
    primary = offer["kubelet"] | {"pid": 42}
    route = dict(
        directory="/var/lib/rancher/rke2/agent/etc/kubelet.conf.d/.gpu-platform-route-"
        + str(attempt),
        listener=plan["prefix"] + "/state/k-" + attempt.hex[:16] + ".sock",
        plan_sha256="b" * 64,
        baseline_sha256=prep.digest(offer["host_inputs"]["route_expected"]),
    )
    source = dict(
        init=init,
        actor=offer["kubelet"] | {"pid": 2424},
        kubelet=offer["kubelet"],
        primary=primary,
        startup=startup,
        prepared_route=route,
        prepared_images=measurements,
    )
    receipt = dict(
        event=prep.RESPONSE,
        request_sha256=prep.digest(offer["request"]),
        attempt_id=str(attempt),
        boot_id=plan["boot_id"],
        kubelet_sha256=prep.digest(offer["kubelet"]),
        cri_peer_sha256=prep.digest(primary),
        socket=offer["socket"],
        prepared_images_sha256=prep.digest(measurements),
        host_originals=source,
        journal=dict(
            contract="gpu-platform-first-bootstrap-journal/v1",
            directory=journal["directory"],
            directory_pin=pin,
            header_sha256=header,
            event_head="f" * 64,
            runtime_attempted=False,
            allocation_fence_release_accounting_authority=False,
        ),
    )

    def accept():
        return preparation_receipt(plan, offer, canonical(receipt) + b"\n")

    assert accept() == receipt
    for obj, key, invalid in [
        (route, "baseline_sha256", "f" * 64),
        (source, "actor", init),
        (receipt["journal"], "header_sha256", "f" * 64),
        (startup["bootstrap_credentials"], "token_file", "/other/token"),
        (offer["request"], "namespace_uid", str(uuid4())),
    ]:
        previous = obj[key]
        obj[key] = invalid
        with pytest.raises(ValueError):
            accept()
        obj[key] = previous


@pytest.mark.parametrize("extended", [True, False])
def test_relay_client_accepts_large_preparation_only_when_requested(extended):
    import asyncio

    from scripts.runtime_host_relay_client import preparation_exchange

    host, offer = example()
    if extended:
        offer.update(images={}, journal_inputs={}, host_inputs={})
    wire = (
        canonical(
            dict(
                event=prep.RESPONSE,
                attempt_id=host["attempt_id"],
                boot_id=host["boot_id"],
                contents="x" * 5000,
            )
        )
        + b"\n"
    )
    closed = dict(event="ReviewedHostPreparationClosed", attempt_id=host["attempt_id"])
    terminal = dict(
        event="RuntimeHostRelayTerminal",
        attempt_id=host["attempt_id"],
        boot_id=host["boot_id"],
        exit_code=0,
        terminal_sha256="a" * 64,
    )

    async def exchange():
        reader = asyncio.StreamReader()
        reader.feed_data(wire * 2 + canonical(closed) + b"\n" + canonical(terminal) + b"\n")
        reader.feed_eof()
        commands = []

        async def drain():
            pass

        packet = canonical(offer) + b"\n"
        result = await preparation_exchange(
            reader,
            SimpleNamespace(write=commands.append, drain=drain),
            packet,
            host["attempt_id"],
            host["boot_id"],
        )
        assert commands == [packet, b"read-preparation\n", b"close\n"]
        return result

    if extended:
        assert asyncio.run(exchange()) == wire
    else:
        with pytest.raises(ValueError):
            asyncio.run(exchange())
