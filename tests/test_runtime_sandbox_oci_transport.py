"""Real Go/Python pinned kernel transport; TEST central/store/native rights.

No real CRI daemon, host/runtime configuration, GPU or accounting is changed.
"""

import hashlib
import json
import os
import socket
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_sandbox_original_oci as original_f
from gpu_platform_agent import runtime_daemon_enrollment as enrollment
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin, send
from gpu_platform_agent.runtime_daemon_supply import DaemonSupplyError
from gpu_platform_agent.runtime_sandbox_source import OriginalSandboxSourcePlan
from gpu_platform_agent.scoped_runc import DirectoryPin

elf = original_f.elf
setup = original_f.setup


@pytest.fixture
def target():
    return replace(
        original_f.target.__wrapped__(),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )


@pytest.fixture(scope="module")
def producer_binary(tmp_path_factory):
    root = tmp_path_factory.mktemp("original-oci-transport")
    repo = Path(__file__).resolve().parents[1]
    path = root / "transportfixture"
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_MODCACHE", str(repo / ".local/runtime-native-go-mod")
        ),
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(root / "cache")),
    )
    result = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-modfile=ociproducer/build.mod",
            "-o",
            str(path),
            "./ociproducer/internal/transportfixture",
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    path.chmod(0o755)
    return path


def command(process, **query):
    process.stdin.write(json.dumps(query) + "\n")
    process.stdin.flush()
    return json.loads(process.stdout.readline())


@contextmanager
def transport(s, binary, *, configured=True, self_peer=False, producer=None):
    fresh = original_f.original(s)
    producer = original_f.policy(s) if producer is None else producer
    with tempfile.TemporaryDirectory(prefix="gp-ot-", dir="/tmp") as directory:
        root = Path(directory)
        records = root / "records"
        records.mkdir(mode=0o700)
        (records / "enrollment").mkdir(mode=0o700)
        (records / "enrollment/k8s.io").mkdir(mode=0o700)
        process = subprocess.Popen(
            [str(binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        assert json.loads(process.stdout.readline()) == {"ready": True}
        try:
            with (
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener,
                KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
                KernelProcessHandle(
                    ShimIdentity.inspect_kernel(os.getpid() if self_peer else process.pid)
                ) as daemon,
            ):
                path = str(root / "enroll")
                listener.bind(path)
                os.chmod(path, 0o600)
                listener.listen(8)
                listener.setblocking(False)
                plan = OriginalSandboxSourcePlan(
                    fresh,
                    build_member=lambda *_: pytest.fail("no store enrollment expected"),
                    creator=creator,
                    daemon_handle=daemon,
                    source_root=str(records),
                    producer=producer if configured else None,
                )
                owner = enrollment.OriginalDaemonEnrollmentOwner(
                    plan,
                    listener,
                    path,
                    DirectoryPin.capture(directory),
                    SocketPin.capture(path),
                )
                stop = threading.Event()
                worker_errors = []

                def run():
                    try:
                        owner.run(stop)
                    except Exception:
                        worker_errors.append(True)  # Deliberate stale metadata, no private error.

                thread = threading.Thread(target=run)
                owner.publish()
                thread.start()
                query = dict(
                    root=str(records),
                    cid=s["target"].container_id,
                    pod_uid=fresh.target.pod_uid,
                    member_sha256=fresh.target.sha256,
                )
                try:
                    yield plan, owner, process, query, stop, thread
                finally:
                    stop.set()
                    thread.join()
                    owner.close()
                    plan.close()
        finally:
            process.stdin.close()
            process.wait(timeout=10)  # Own effects-free TEST driver only; never a native effect.
            process.stdout.close()


def test_actual_pinned_Go_producer_replays_same_pending_CID_and_worker_restart(
    setup, producer_binary
):
    s = setup
    with transport(s, producer_binary) as (plan, owner, process, query, stop, thread):
        before = Path(owner.published[0]).read_bytes()
        expected = hashlib.sha256(
            plan.producer.original(plan.preparation, query["cid"])
        ).hexdigest()
        result = {"rejected": False, "spec_sha256": expected}
        assert command(process, **query) == result
        assert plan.original_request == query["cid"]
        assert plan.preparation.graph.receipt is None and not plan.attempted
        assert command(process, **query) == result
        stop.set()
        thread.join()
        stop.clear()
        restarted = threading.Thread(target=owner.run, args=(stop,))
        restarted.start()
        try:
            assert command(process, **query) == result
        finally:
            stop.set()
            restarted.join()
        assert Path(owner.published[0]).read_bytes() == before
        assert original_f.execution.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("bad", ["CID", "Pod", "member", "record", "late", "current"])
def test_pinned_transport_denies_foreign_stale_or_late_original_input(setup, producer_binary, bad):
    with transport(setup, producer_binary) as (plan, owner, process, query, *_):
        if bad == "CID":
            assert command(process, **query)["rejected"] is False
            query["cid"] = "b" * 64
        elif bad == "Pod":
            query["pod_uid"] = "11111111-1111-4111-8111-111111111111"
        elif bad == "member":
            query["member_sha256"] = "b" * 64
        elif bad == "record":
            path = Path(owner.published[0])
            path.chmod(0o644)  # Own TEST declaration only; no node/runtime changes.
        elif bad == "late":
            plan.preparation.accept(json.loads(setup["original"].graph.receipt))
        else:
            plan.preparation.lost = True
        assert command(process, **query) == {"rejected": True}
        assert original_f.execution.native_fixture.calls(setup["root"]) == []


@pytest.mark.parametrize("configured", [False, True])
def test_unconfigured_CPU_and_foreign_kernel_peer_are_not_first_client_approval(
    setup,
    producer_binary,
    configured,
):
    with transport(setup, producer_binary, configured=configured) as (_, owner, process, query, *_):
        if configured:
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel:
                channel.settimeout(10)  # Own rejected TEST client observation only.
                channel.connect(owner.path)
                try:
                    send(
                        channel,
                        dict(
                            profile=enrollment.PROFILE,
                            operation="original-oci",
                            namespace="k8s.io",
                            container_id=query["cid"],
                            pod_uid=query["pod_uid"],
                        ),
                        65536,
                    )
                    received = channel.recv(65536)
                except (BrokenPipeError, ConnectionResetError):
                    received = b""  # Rejection may close before reading unauthenticated bytes.
                assert received == b""  # Current Python is NOT the retained daemon.
        else:
            assert command(process, **query) == {"rejected": True}


def test_lost_reply_replays_metadata_only_without_new_CID_or_graph(
    setup, producer_binary, monkeypatch
):
    with transport(setup, producer_binary) as (plan, owner, process, query, *_):
        original_send, calls = enrollment.send, []

        def lost(channel, value, limit):
            calls.append(None)
            if len(calls) == 1:
                raise enrollment.EnrollmentError()
            return original_send(channel, value, limit)

        monkeypatch.setattr(enrollment, "send", lost)
        assert command(process, **query) == {"rejected": True}
        retained = plan.original_bytes
        assert retained is not None and plan.original_request == query["cid"]
        assert command(process, **query)["rejected"] is False
        assert plan.original_bytes == retained and not plan.preparation.graph.attempted
        assert plan.member is None and plan.source is None


def test_same_plan_32_metadata_races_and_store_CID_binding(setup, producer_binary):
    with transport(setup, producer_binary) as (plan, _, _, query, *_):
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: plan.original_oci(query["cid"]), range(32)))
        assert all(r == results[0] for r in results)
        receipt = json.loads(setup["original"].graph.receipt)
        plan._validate_receipt(receipt)
        with pytest.raises(DaemonSupplyError):
            plan._validate_receipt(receipt | {"container_id": "b" * 64})
        assert not plan.preparation.graph.attempted


@pytest.mark.parametrize("extra", [None, {}, {"request_sha256": "a" * 64}, True])
def test_CPU_packet_rejects_even_present_null_GPU_create_before_metadata_effects(
    setup, producer_binary, extra
):
    # Same-process peer is an explicit TEST daemon handle. No live daemon or
    # allocation authority is supplied; exercise the real closed dispatcher.
    with transport(setup, producer_binary, self_peer=True) as (plan, owner, _, query, *_):
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel:
            channel.settimeout(5)
            channel.connect(owner.path)
            send(
                channel,
                dict(
                    profile=enrollment.PROFILE,
                    operation="original-oci",
                    namespace="k8s.io",
                    container_id=query["cid"],
                    pod_uid=plan.pod_uid,
                    original_create=extra,
                ),
                enrollment.LIMIT,
            )
            try:
                received = channel.recv(enrollment.LIMIT)
            except (BrokenPipeError, ConnectionResetError):
                received = b""
            assert received == b""
        assert plan.original_request is plan.original_bytes is None
        assert plan.member is plan.source is None and not plan.preparation.graph.attempted
        assert original_f.execution.native_fixture.calls(setup["root"]) == []


def test_failed_renderer_is_consumed_and_never_regenerated(setup, producer_binary, monkeypatch):
    with transport(setup, producer_binary) as (plan, _, process, query, *_):
        calls = []

        def oversize(*_):
            calls.append(None)
            return b" " * 32769

        monkeypatch.setattr(type(plan.producer), "original", oversize)
        assert command(process, **query) == {"rejected": True}
        assert plan.original_request == query["cid"] and plan.original_bytes is None
        assert command(process, **query) == {"rejected": True}
        assert len(calls) == 1


@pytest.mark.parametrize("bad", ["valid", "command", "environment", "CNI", "user", "legacy"])
def test_actual_installed_member_reference_and_original_image_CNI_match(
    setup, producer_binary, bad
):
    with transport(setup, producer_binary, configured=bad != "legacy") as (
        plan,
        owner,
        process,
        query,
        *_,
    ):
        image = json.loads(setup["inputs"]["image_config"])
        network = setup["inputs"]["network_namespace"]
        if bad == "command":
            image["config"]["Entrypoint"] = ["/foreign"]
        elif bad == "environment":
            image["config"]["Env"] = ["A=foreign"]
        elif bad == "CNI":
            network = "/run/netns/foreign"
        elif bad == "user":
            image["config"]["User"] = "10001"
        query.update(
            installed="true", image=json.dumps(image), network=network, member_sha256="b" * 64
        )  # Incoming/user hash is NOT the installation input.
        result = command(process, **query)
        if bad == "valid":
            record = json.loads(Path(owner.published[0]).read_bytes())
            assert record["profile"] == enrollment.PRODUCER_RECORD_PROFILE
            assert record["member_sha256"] == plan.preparation.target.sha256
            assert result["rejected"] is False
        else:
            assert result == {"rejected": True}
        if bad in {"user", "legacy"}:
            assert plan.original_request is None  # Invalid inputs/reference before metadata RPC.
        assert plan.member is None and not plan.preparation.graph.attempted
