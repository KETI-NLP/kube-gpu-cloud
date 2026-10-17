"""Real Go/Unix gRPC/pidfd; original execution/source/native are TEST ports."""

import array
import base64
import hashlib
import json
import os
import select
import signal
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grpc
import pytest
import test_runtime_gpu_host_execution as fixtures
from gpu_platform_agent import runtime_kubelet_ingress as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_gpu_host_execution_stages import requests

target = fixtures.target
coordinator = fixtures.coordinator

# Explicit disposable client, NOT a real node kubelet. Both its PID and ELF
# are bound before Go's first connection; peer/transport is actual kernel IO.
CLIENT = """import base64,grpc,json,sys
from concurrent.futures import ThreadPoolExecutor
channel=grpc.insecure_channel('unix:'+sys.argv[1],options=[('grpc.enable_retries',0),('grpc.enable_http_proxy',0)])
print('ready',flush=True)
for line in sys.stdin:
 q=json.loads(line)
 if q is None: break
 try:
  data=base64.b64decode(q['raw'])
  if q.get('parallel'):
   def call(_): return base64.b64encode(channel.unary_unary(q['method'])(data,timeout=q.get('timeout',20))).decode()
   with ThreadPoolExecutor(max_workers=16) as pool: result=list(pool.map(call,range(q['parallel'])))
   print(json.dumps({'responses':result}),flush=True)
   continue
  if q.get('stream'):
   result=channel.stream_unary(q['method'])(iter([data,data]),timeout=q.get('timeout',5))
  else:
   result=channel.unary_unary(q['method'])(data,timeout=q.get('timeout',5))
  print(json.dumps({'raw':base64.b64encode(result).decode()}),flush=True)
 except grpc.RpcError as e: print(json.dumps({'error':e.code().name}),flush=True)
channel.close()
"""


@pytest.fixture
def declaration(target):
    value = fixtures.declaration.__wrapped__(target)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    value["allocation_plan"]["boot_id"] = value["source"]["session_id"] = boot
    value["gpu"]["mapping"]["scope"]["boot_id"] = boot
    return value


@pytest.fixture(scope="module")
def bridge_binary(tmp_path_factory):
    repo = Path(__file__).resolve().parents[1]
    directory = tmp_path_factory.mktemp("kubelet-bridge-build")
    binary = directory / "kubeletbridge"
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", "/tmp/gp313.SOURCE/go-mod"),
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(directory / "cache")),
        GOMAXPROCS="2",
    )
    subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-o",
            str(binary),
            "./internal/kubeletbridge",
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        check=True,
        timeout=180,
    )
    binary.chmod(0o700)  # TEST ELF must satisfy the unchanged executable pin policy.
    return binary


def line(process):
    check = select.select([process.stdout], [], [], 20)[0]
    assert check, "TEST client observation timeout"
    return process.stdout.readline().decode().strip()


@pytest.fixture
def pipeline(coordinator, bridge_binary, tmp_path):
    frame, runtime, events, objects, port = coordinator
    frame.prepare()
    runtime.owner.creator_identity = ShimIdentity.inspect_kernel(os.getpid())
    path = str(tmp_path / "ingress.sock")
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(path)
    os.chmod(path, 0o600)
    listener.listen(16)
    channel, child_channel = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    client = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", CLIENT, path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    helper = kubelet = frontend = ingress = None
    try:
        assert line(client) == "ready"
        kubelet = KernelProcessHandle(ShimIdentity.inspect_kernel(client.pid))
        helper = subprocess.Popen(
            [
                str(bridge_binary),
                str(kubelet.fd),
                str(child_channel.fileno()),
                str(listener.fileno()),
            ],
            pass_fds=(kubelet.fd, child_channel.fileno(), listener.fileno()),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert line(helper) == "original-kubelet-ingress-started", helper.stderr.read().decode()
        frontend = KernelProcessHandle(ShimIdentity.inspect_kernel(helper.pid))
        ingress = module.OriginalKubeletIngress(
            frame,
            kubelet=kubelet,
            frontend=frontend,
            frontend_sha256=hashlib.sha256(bridge_binary.read_bytes()).hexdigest(),
            channel=channel,
        )

        def query(method, raw, *, timeout=10, stream=False, service=True):
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(ingress.handle_once) if service else None
                client.stdin.write(
                    (
                        json.dumps(
                            dict(
                                method=method,
                                raw=base64.b64encode(raw).decode(),
                                timeout=timeout,
                                stream=stream,
                            )
                        )
                        + "\n"
                    ).encode()
                )
                client.stdin.flush()
                result = json.loads(line(client))
                if pending is not None:
                    accepted = pending.result(20)
                    if accepted and result == {"error": "DEADLINE_EXCEEDED"}:
                        # Only this ORIGINAL disposable TEST helper; diagnose
                        # a confirmed reply stall, never signal node/native.
                        signal.pidfd_send_signal(frontend.fd, signal.SIGQUIT)
                        helper.wait(timeout=10)
                        diagnostic = tmp_path / "original-helper-stack.txt"
                        fd = os.open(diagnostic, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                        with os.fdopen(fd, "wb") as output:
                            output.write(helper.stderr.read())
                    assert accepted == ("raw" in result)
                return result

        yield ingress, frame, events, objects, port, query, client, helper, child_channel, path
    finally:
        if ingress is not None:
            ingress.close()
        channel.close()
        child_channel.close()
        listener.close()
        # Only these original disposable TEST children, never host/kubelet/native.
        for process in (helper, client):
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=10)
                if process.stdin:
                    process.stdin.close()
                process.stdout.close()
                process.stderr.close()
        for handle in (frontend, kubelet):
            if handle is not None:
                handle.close()


@pytest.mark.parametrize("independent_run", range(5))
def test_real_grpc_same_original_execution_three_stages_and_confirmed_reply_replay(
    pipeline, independent_run
):
    ingress, frame, events, _, _, query, *_ = pipeline
    responses = []
    for method, raw in zip(module.METHODS[:3], requests(frame), strict=True):
        response = query(method, raw)
        assert "raw" in response
        responses.append(response)
    assert frame.stage == "started"
    assert (
        message("RunPodSandboxResponse")
        .FromString(base64.b64decode(responses[0]["raw"]))
        .pod_sandbox_id
        == "1" * 64
    )
    assert (
        message("CreateContainerResponse")
        .FromString(base64.b64decode(responses[1]["raw"]))
        .container_id
        == "2" * 64
    )
    assert responses[2]["raw"] == ""
    before = [e for e in events if e.endswith(".run")]
    frame.restart_workers()
    for method, raw, previous in zip(module.METHODS[:3], requests(frame), responses, strict=True):
        assert query(method, raw) == previous
    assert [e for e in events if e.endswith(".run")] == before
    assert (
        events.count("sandbox-rpc.run")
        == events.count("create.run")
        == events.count("start.run")
        == 1
    )
    assert (
        frame.kubelet_ingress is ingress and frame.status()["execution_authority_verified"] is False
    )


@pytest.mark.parametrize("operation", range(3))
@pytest.mark.parametrize("change", ["empty", "unknown", "foreign"])
def test_real_grpc_foreign_bytes_reject_without_effect_or_poison(pipeline, operation, change):
    _, frame, events, _, _, query, *_ = pipeline
    for index in range(operation):
        assert "raw" in query(module.METHODS[index], requests(frame)[index])
    raw = requests(frame)[operation]
    bad = {"empty": b"", "unknown": raw + b"\x98\x06\x01", "foreign": b"TEST-foreign"}[change]
    before = [e for e in events if e.endswith(".run")]
    assert query(module.METHODS[operation], bad) == {"error": "INVALID_ARGUMENT"}
    assert not frame.failed and [e for e in events if e.endswith(".run")] == before
    assert "raw" in query(module.METHODS[operation], raw)


def test_same_uid_foreign_process_is_denied_before_python_dispatch_listener_survives(pipeline):
    _, frame, events, _, _, query, *_, path = pipeline
    before = list(events)
    with grpc.insecure_channel("unix:" + path, options=[("grpc.enable_retries", 0)]) as foreign:
        with pytest.raises(grpc.RpcError):
            foreign.unary_unary(module.METHODS[0])(requests(frame)[0], timeout=0.3)
    assert events == before
    assert "raw" in query(module.METHODS[0], requests(frame)[0])


@pytest.mark.parametrize(
    "method",
    [
        "/runtime.v1.RuntimeService/UpdateRuntimeConfig",
        "/runtime.v1.RuntimeService/ExecSync",
        "/runtime.v1.RuntimeService/ReopenContainerLog",
        "/runtime.v1.RuntimeService/ContainerStats",
        "/foreign.v1.Service/Create",
    ],
)
def test_unimplemented_methods_are_not_synthesized_as_ready_or_release(pipeline, method):
    _, frame, events, _, _, query, *_ = pipeline
    before = list(events)
    assert query(method, b"", service=False) == {"error": "UNIMPLEMENTED"}
    assert events == before and frame.stage == "prepared"


def test_streaming_extra_request_never_reaches_original_owner(pipeline):
    _, frame, events, _, _, query, *_ = pipeline
    before = list(events)
    assert query(module.METHODS[0], requests(frame)[0], stream=True, service=False) == {
        "error": "INVALID_ARGUMENT"
    }
    assert events == before


@pytest.mark.parametrize("stage", range(3))
def test_original_response_uncertainty_never_retries_native_rpc(pipeline, stage):
    _, frame, events, _, port, query, *_ = pipeline
    for index in range(stage):
        assert "raw" in query(module.METHODS[index], requests(frame)[index])
    name = ("sandbox-rpc", "create", "start")[stage]
    original = port.run

    def lost(self):
        result = original(self)
        if self.name == name:
            raise TimeoutError("TEST-private-original-response-lost")
        return result

    port.run = lost
    assert query(module.METHODS[stage], requests(frame)[stage]) == {"error": "UNAVAILABLE"}
    assert query(module.METHODS[stage], requests(frame)[stage]) == {"error": "FAILED_PRECONDITION"}
    assert frame.failed and events.count(name + ".run") == 1


def test_source_revocation_rejects_confirmed_metadata_replay(pipeline):
    ingress, frame, events, _, _, query, *_ = pipeline
    raw = requests(frame)[0]
    assert "raw" in query(module.METHODS[0], raw)
    confirmed = tuple(ingress.responses_pin)
    before = [e for e in events if e.endswith(".run")]
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
    with pytest.raises(module.KubeletIngressError):
        ingress.dispatch(module.METHODS[0], raw)
    assert tuple(ingress.responses_pin) == confirmed
    assert [e for e in events if e.endswith(".run")] == before


def test_constructor_replacement_cannot_overwrite_original_port(pipeline):
    ingress, frame, *_ = pipeline
    with pytest.raises(module.KubeletIngressError):
        module.OriginalKubeletIngress(
            frame,
            kubelet=ingress.kubelet,
            frontend=ingress.frontend,
            frontend_sha256=ingress.frontend_sha256,
            channel=ingress.channel,
        )
    assert frame.kubelet_ingress is ingress
    ingress.current()


def test_32_same_response_requests_have_one_effect_and_current_rechecks(pipeline):
    ingress, frame, events, *_ = pipeline
    raw = requests(frame)[0]
    with ThreadPoolExecutor(max_workers=16) as pool:
        responses = list(pool.map(lambda _: ingress.dispatch(module.METHODS[0], raw), range(32)))
    assert len(set(responses)) == 1 and events.count("sandbox-rpc.run") == 1
    assert not frame.failed


@pytest.mark.parametrize("which", ["kubelet", "frontend"])
def test_original_process_loss_denies_before_any_effect(pipeline, which):
    ingress, frame, events, _, _, _, client, helper, *_ = pipeline
    process = client if which == "kubelet" else helper
    process.terminate()
    process.wait(timeout=5)
    before = list(events)
    with pytest.raises(module.KubeletIngressError):
        ingress.dispatch(module.METHODS[0], requests(frame)[0])
    assert events == before and not frame.failed


def send_client(client, method, raw, *, timeout=10):
    client.stdin.write(
        (
            json.dumps(dict(method=method, raw=base64.b64encode(raw).decode(), timeout=timeout))
            + "\n"
        ).encode()
    )
    client.stdin.flush()


@pytest.mark.parametrize("bad", ["nonce", "magic", "short", "status", "error-body", "oversize"])
def test_bad_backend_reply_latches_transport_without_dispatch_or_retry(pipeline, bad):
    ingress, frame, events, _, _, _, client, *_ = pipeline
    raw = requests(frame)[0]
    send_client(client, module.METHODS[0], raw)
    original = ingress.channel.recv(module.HEADER + module.MAX_WIRE + 1)
    prefix = module.MAGIC + original[8:24]
    reply = prefix + b"\0" + b"TEST metadata"
    if bad == "nonce":
        reply = module.MAGIC + b"\0" * 16 + reply[24:]
    elif bad == "magic":
        reply = b"foreign!" + reply[8:]
    elif bad == "short":
        reply = b""
    elif bad == "status":
        reply = prefix + b"\xff"
    elif bad == "error-body":
        reply = prefix + b"\x01not-empty"
    elif bad == "oversize":
        reply = prefix + b"\0" + b"x" * (module.MAX_WIRE + 1)
    ingress.channel.send(reply)
    assert json.loads(line(client)) == {"error": "UNAVAILABLE"}
    send_client(client, module.METHODS[0], raw)
    assert json.loads(line(client)) == {"error": "UNAVAILABLE"}
    ingress.channel.settimeout(0.05)
    with pytest.raises(TimeoutError):
        ingress.channel.recv(1)
    assert not any(e.endswith(".run") for e in events) and not frame.failed


def test_lost_client_reply_after_confirmed_original_result_replays_metadata_only(pipeline):
    ingress, frame, events, _, port, query, client, *_ = pipeline
    entered, release = threading.Event(), threading.Event()
    original = port.run

    def held(self):
        result = original(self)
        if self.name == "sandbox-rpc":
            entered.set()
            assert release.wait(10)
        return result

    port.run = held
    raw = requests(frame)[0]
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(ingress.handle_once)
        send_client(client, module.METHODS[0], raw, timeout=1)
        try:
            assert entered.wait(5)
            result = json.loads(line(client))
        finally:
            release.set()
        assert pending.result(10)
    assert "raw" in query(module.METHODS[0], raw)
    assert events.count("sandbox-rpc.run") == 1 and not frame.failed
    # Same grpc-go server deadline RST/client alarm race as the routed loss
    # test. First verify the confirmed effect is retained and never repeated.
    assert result in ({"error": "DEADLINE_EXCEEDED"}, {"error": "CANCELLED"})


def test_close_waits_for_confirmed_dispatch_and_keeps_borrowed_native_handles(pipeline):
    ingress, frame, _, _, port, *_ = pipeline
    entered, release, closed = threading.Event(), threading.Event(), threading.Event()
    original = port.run

    def held(self):
        if self.name == "sandbox-rpc":
            entered.set()
            assert release.wait(10)
        return original(self)

    port.run = held
    with ThreadPoolExecutor(max_workers=2) as pool:
        dispatching = pool.submit(ingress.dispatch, module.METHODS[0], requests(frame)[0])
        assert entered.wait(5)

        def close():
            ingress.close()
            closed.set()

        closing = pool.submit(close)
        try:
            assert not closed.wait(0.05)
        finally:
            release.set()
        assert dispatching.result(10)
        closing.result(10)
    assert ingress.closed and not frame.closed and not frame.source.closed
    assert ingress.kubelet.fd is not None and ingress.frontend.fd is not None


@pytest.mark.parametrize("field", ["pid", "raw", "cache", "helper-hash", "channel"])
def test_original_pin_and_cached_reply_tamper_rejected_before_effect(pipeline, field):
    ingress, frame, events, *_ = pipeline
    raw = requests(frame)[0]
    original = None
    if field == "pid":
        ingress.pid += 1
    elif field == "raw":
        frame.value["rpc"]["timeout"] += 1
    elif field == "cache":
        ingress.responses["foreign"] = (raw, b"TEST")
    elif field == "helper-hash":
        ingress.frontend_sha256 = "a" * 64
    else:
        original = ingress.channel
        ingress.channel = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    before = list(events)
    try:
        with pytest.raises(module.KubeletIngressError):
            ingress.dispatch(module.METHODS[0], raw)
        assert events == before
    finally:
        if field == "pid":
            ingress.pid -= 1
        if original is not None:
            ingress.channel.close()
            ingress.channel = original


def test_oversize_grpc_request_never_reaches_python(pipeline):
    _, frame, events, _, _, query, *_ = pipeline
    before = list(events)
    assert (
        query(module.METHODS[0], b"x" * (module.MAX_WIRE + 1), service=False)["error"]
        == "RESOURCE_EXHAUSTED"
    )
    assert events == before and not frame.failed


def test_32_constructor_attempts_keep_original_binding_and_effects(pipeline):
    ingress, frame, events, *_ = pipeline
    before = list(events)

    def duplicate(_):
        with pytest.raises(module.KubeletIngressError):
            module.OriginalKubeletIngress(
                frame,
                kubelet=ingress.kubelet,
                frontend=ingress.frontend,
                frontend_sha256=ingress.frontend_sha256,
                channel=ingress.channel,
            )

    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(duplicate, range(32)))
    assert frame.kubelet_ingress is ingress and events == before
    ingress.current()


def test_received_rights_closed_and_no_source_execution(pipeline):
    ingress, frame, events, _, _, _, _, _, inherited, *_ = pipeline
    packet = module.MAGIC + b"t" * 16 + b"\x01" + requests(frame)[0]
    before = len(os.listdir("/proc/self/fd"))
    inherited.sendmsg(
        [packet], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [ingress.kubelet.fd]))]
    )
    with pytest.raises(module.KubeletIngressError):
        ingress.handle_once()
    assert len(os.listdir("/proc/self/fd")) == before
    assert ingress.kubelet.fd is not None and not any(e.endswith(".run") for e in events)


def test_go_received_rights_rejected_and_original_handle_preserved(pipeline):
    ingress, frame, events, _, _, _, client, *_ = pipeline
    send_client(client, module.METHODS[0], requests(frame)[0])
    packet = ingress.channel.recv(module.HEADER + module.MAX_WIRE + 1)
    reply = module.MAGIC + packet[8:24] + b"\0TEST"
    ingress.channel.sendmsg(
        [reply], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [ingress.kubelet.fd]))]
    )
    assert json.loads(line(client)) == {"error": "UNAVAILABLE"}
    assert ingress.kubelet.inspect() == ingress.kubelet_identity
    assert not any(e.endswith(".run") for e in events)


@pytest.mark.parametrize("name", ["run_sandbox", "create_container", "start_container"])
def test_closed_metadata_port_denies_without_native_or_borrowed_fd_close(pipeline, name):
    ingress, frame, events, *_ = pipeline
    ingress.close()
    before = list(events)
    with pytest.raises(module.KubeletIngressError):
        ingress.dispatch(
            module.METHODS[["run_sandbox", "create_container", "start_container"].index(name)],
            requests(frame)[0],
        )
    assert events == before and not frame.closed and not frame.source.closed
    assert ingress.kubelet.fd is not None and ingress.frontend.fd is not None


def test_32_actual_http2_concurrent_calls_use_one_original_rpc(pipeline):
    ingress, frame, events, _, _, _, client, *_ = pipeline
    raw = requests(frame)[0]

    def serve():
        for _ in range(32):
            assert ingress.handle_once()

    with ThreadPoolExecutor(max_workers=1) as pool:
        serving = pool.submit(serve)
        client.stdin.write(
            (
                json.dumps(
                    dict(
                        method=module.METHODS[0],
                        raw=base64.b64encode(raw).decode(),
                        parallel=32,
                        timeout=20,
                    )
                )
                + "\n"
            ).encode()
        )
        client.stdin.flush()
        response = json.loads(line(client))
        serving.result(20)
    assert len(response["responses"]) == 32 and len(set(response["responses"])) == 1
    assert events.count("sandbox-rpc.run") == 1 and not frame.failed
