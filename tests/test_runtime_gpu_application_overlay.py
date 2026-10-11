"""Pinned original Go consumer; TEST native/central/store rights, no GPU grant."""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import threading
from pathlib import Path

import pytest
import test_runtime_gpu_oci_source as source_f
from gpu_platform_agent import runtime_daemon_enrollment as enrollment
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

from scripts import build_runtime_daemon_overlay as module

inputs = source_f.inputs
target = source_f.target
elf = source_f.elf
native_setup = source_f.native_setup
native_os = source_f.native_os
head = source_f.head
handler_setup = source_f.handler_setup
gpu_setup = source_f.gpu_setup
image_native = source_f.image_native
source = source_f.source


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    repo = Path(__file__).resolve().parents[1]
    original = (
        Path(os.environ["GPU_PLATFORM_NATIVE_GO_MODCACHE"])
        / "github.com/containerd/containerd/v2@v2.2.3"
    )
    root = tmp_path_factory.mktemp("original-GPU-consumer")
    upstream = root / "upstream/v2@v2.2.3"
    shutil.copytree(original, upstream, symlinks=True)
    pins = {
        str(p.relative_to(original)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in original.rglob("*")
        if p.is_file()
    }
    assert len(pins) == 1409 and all(
        not (upstream / n).is_symlink() and module.sha((upstream / n).read_bytes()) == h
        for n, h in pins.items()
    )
    go = repo / ".local/serving-v045/research/go/bin/go"
    module.generate(
        upstream,
        root / "overlay",
        go,
        sandbox_producer=True,
        creator_custody=True,
        gpu_producer=True,
    )
    return repo, upstream, root, go


def test_original_GPU_callsite_order_full_wire_retention_and_no_default_CDI(generated):
    _, upstream, root, _ = generated
    raw = (upstream / "internal/cri/server/container_create.go").read_bytes()
    body = module.transform_gpu_application(raw)
    assert module.sha(raw) == module.APPLICATION_PIN
    assert body.index(b"originalGPUCreateWire(") < body.index(b"c.containerNameIndex.Reserve(")
    assert body.index(b"c.originalGPUApplication(") < body.index(b"c.os.MkdirAll(")
    assert body.count(b"retErr != nil && originalGPUOCI == nil") == 7
    assert b"retErr != nil && !originalGPUAttempt" in body
    assert b"originalGPUStoreLease(r.ctx" in body
    assert (
        b"originalGPUOCI.Install(), c.nri.WithContainerAdjustment(), originalGPUOCI.Verify()"
        in body
    )
    assert b"opts = append(opts, snapshotOpts...)" in body
    assert b"if originalGPUOCI == nil { specOpts, err =" in body
    receipt = json.loads((root / "overlay/manifest.json").read_bytes())
    assert receipt["original_GPU_pre_store_consumer"] is True
    assert len(json.loads((root / "overlay/overlay.json").read_bytes())["Replace"]) == 12
    assert not receipt["actual_installation_or_GPU_accepted"]


@pytest.mark.parametrize("bad", ["bytes", "already", "type"])
def test_unknown_original_GPU_source_rejected_without_mutation(generated, bad):
    _, upstream, _, _ = generated
    raw = (upstream / "internal/cri/server/container_create.go").read_bytes()
    value = (
        raw + b"x"
        if bad == "bytes"
        else module.transform_gpu_application(raw)
        if bad == "already"
        else raw.decode()
    )
    with pytest.raises(module.OverlayError):
        module.transform_gpu_application(value)


@pytest.mark.parametrize(
    "bad",
    [
        "producer-file",
        "library-file",
        "missing-field",
        "drop-extension",
        "false",
        "creator-missing",
        "nonbool",
    ],
)
def test_mixed_GPU_consumer_extension_rejected_before_binary(generated, tmp_path, monkeypatch, bad):
    _, upstream, _, go = generated
    output = tmp_path / "new"
    if bad in {"creator-missing", "nonbool"}:
        with pytest.raises(module.OverlayError):
            module.generate(
                upstream,
                output,
                go,
                sandbox_producer=True,
                creator_custody=bad != "creator-missing",
                gpu_producer=1 if bad == "nonbool" else True,
            )
        assert not output.exists()
        return
    value = module.generate(
        upstream, output, go, sandbox_producer=True, creator_custody=True, gpu_producer=True
    )
    fields = [
        "application_producer_sha256",
        "gpu_application_sha256",
        "original_application_producer_template_sha256",
        "original_gpu_application_template_sha256",
        "original_GPU_pre_store_consumer",
    ]
    if bad.endswith("-file"):
        name = (
            "original_application_producer.go"
            if bad == "producer-file"
            else "original_gpu_application.go"
        )
        (output / name).write_bytes((output / name).read_bytes() + b"// TEST mutation\n")
    elif bad == "drop-extension":
        for key in fields:
            del value[key]
        for name in ["original_application_producer.go", "original_gpu_application.go"]:
            (output / name).unlink()
    elif bad == "missing-field":
        del value[fields[0]]
    else:
        value["original_GPU_pre_store_consumer"] = False
    (output / "manifest.json").write_text(json.dumps(value))
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **kw: calls.append(a))
    with pytest.raises(module.OverlayError):
        module.build_pair(output, go, "amd64")
    assert not calls


def go_env(generated):
    _, upstream, root, _ = generated
    return dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        CGO_ENABLED="0",
        GOMAXPROCS="2",
        GOMODCACHE=os.environ["GPU_PLATFORM_NATIVE_GO_MODCACHE"],
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(root / "cache")),
    )


@pytest.mark.parametrize("process", ["first", "new-process"])
def test_actual_go_GPU_specopts_current_bytes_NRI_drift(generated, process):
    repo, _, root, go = generated
    path = root / (process + "-tests.go")
    path.write_bytes((repo / "scripts/runtime-daemon/gpu_application_test.go.tmpl").read_bytes())
    overlay = json.loads((root / "overlay/overlay.json").read_bytes())
    overlay["Replace"][
        str(repo / "packages/agent/native/ociproducer/original_gpu_application_test.go")
    ] = str(path)
    view = root / (process + "-overlay.json")
    view.write_text(json.dumps(overlay))
    result = subprocess.run(
        [
            str(go),
            "test",
            "-count=1",
            "-json",
            "-mod=readonly",
            "-modfile=" + str(root / "overlay/build.mod"),
            "-overlay=" + str(view),
            "./ociproducer",
        ],
        cwd=repo / "packages/agent/native",
        env=go_env(generated),
        capture_output=True,
        timeout=300,
    )
    (root / (process + "-go.jsonl")).write_bytes(result.stdout + result.stderr)
    assert result.returncode == 0, result.stdout + result.stderr
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    cases = [
        v["Test"]
        for v in rows
        if v.get("Action") == "pass" and v.get("Test", "").startswith("TestOriginalGPU")
    ]
    assert len(cases) == len(set(cases)) == 46


@pytest.fixture(scope="module")
def binary(generated):
    repo, _, root, go = generated
    code = root / "gpu-driver.go"
    code.write_bytes(
        (repo / "scripts/runtime-daemon/gpu_application_transport.go.tmpl").read_bytes()
    )
    binary = root / "gpu-driver"
    result = subprocess.run(
        [
            str(go),
            "build",
            "-mod=readonly",
            "-modfile=" + str(root / "overlay/build.mod"),
            "-overlay=" + str(root / "overlay/overlay.json"),
            "-o",
            str(binary),
            str(code),
        ],
        cwd=repo / "packages/agent/native",
        env=go_env(generated),
        capture_output=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    binary.chmod(0o755)
    return binary


def test_actual_go_full_Create_unknown_fields_and_nonexpiring_lease(generated):
    repo, upstream, root, go = generated
    path = root / "original_application_producer_test.go"
    path.write_bytes(
        (repo / "scripts/runtime-daemon/application_producer_test.go.tmpl").read_bytes()
    )
    overlay = json.loads((root / "overlay/overlay.json").read_bytes())
    overlay["Replace"][
        str(upstream / "internal/cri/server/original_application_producer_test.go")
    ] = str(path)
    view = root / "request-lease-overlay.json"
    view.write_text(json.dumps(overlay))
    result = subprocess.run(
        [
            str(go),
            "test",
            "-count=1",
            "-json",
            "-run=^TestOriginalGPU",
            "-mod=readonly",
            "-modfile=" + str(root / "overlay/build.mod"),
            "-overlay=" + str(view),
            "github.com/containerd/containerd/v2/internal/cri/server",
        ],
        cwd=repo / "packages/agent/native",
        env=go_env(generated),
        capture_output=True,
        timeout=300,
    )
    (root / "request-lease-go.jsonl").write_bytes(result.stdout + result.stderr)
    assert result.returncode == 0, result.stdout + result.stderr
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    cases = [
        v["Test"]
        for v in rows
        if v.get("Action") == "pass" and v.get("Test", "").startswith("TestOriginalGPU")
    ]
    assert len(cases) == len(set(cases)) == 11


@pytest.mark.parametrize("bad", ["valid", "spec", "store", "current", "same-query"])
def test_actual_Go_Python_original_GPU_peer_full_lifetime(source, binary, tmp_path, bad):
    plan, _, e, controls, args, _ = source
    records = tmp_path / "records"
    records.mkdir(mode=0o700)
    (records / "enrollment").mkdir(mode=0o700)
    (records / "enrollment/k8s.io").mkdir(mode=0o700)
    with subprocess.Popen(
        [str(binary)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as process:
        assert json.loads(process.stdout.readline()) == {"ready": True}

        def command(value):
            process.stdin.write(json.dumps(value) + "\n")
            process.stdin.flush()
            return json.loads(process.stdout.readline())

        metadata = dict(
            Version="v1",
            Metadata=dict(
                ID=args[1]["container_id"],
                NetNSPath=args[1]["network_namespace"],
                Config=dict(
                    metadata=dict(
                        name="original-pod", namespace=plan.binding.namespace.name, uid=plan.pod_uid
                    )
                ),
            ),
        )
        image = json.loads(e.application_image.config)
        query = dict(
            operation="prepare",
            root=str(records),
            cid=args[0],
            sandbox_id=args[1]["container_id"],
            pod_uid=plan.pod_uid,
            pod_name="original-pod",
            pod_namespace=plan.binding.namespace.name,
            request_sha256=args[4]["request_sha256"],
            metadata=json.dumps(metadata),
            image=json.dumps(image),
            target=json.dumps(
                dict(
                    mediaType="application/vnd.oci.image.manifest.v1+json",
                    digest=args[2]["target_digest"],
                    size=1,
                )
            ),
            config_digest=args[2]["config_digest"],
            network=args[1]["network_namespace"],
            security=json.dumps(
                dict(
                    run_as_user=dict(value=plan.binding.run_as_user),
                    run_as_group=dict(value=plan.binding.run_as_group),
                )
            ),
        )
        expected = command(query)["network"]  # Explicit original TEST store input, not authority.
        e.network.receipt = canonical(expected)
        plan.source_root = str(records)
        with KernelProcessHandle(ShimIdentity.inspect_kernel(process.pid)) as daemon:
            plan.daemon_handle = daemon
            plan.policy = plan._policy()  # TEST installation before publication only.
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
                path = str(tmp_path / "enroll")
                listener.bind(path)
                os.chmod(path, 0o600)
                listener.listen(8)
                listener.setblocking(False)
                owner = enrollment.OriginalDaemonEnrollmentOwner(
                    plan,
                    listener,
                    path,
                    DirectoryPin.capture(str(tmp_path)),
                    SocketPin.capture(path),
                )
                owner.publish()
                stop = threading.Event()
                errors = []

                def serve():
                    try:
                        owner.run(stop)
                    except Exception:
                        errors.append(True)

                original = plan.producer.original
                calls = []

                def checked(*values):
                    calls.append(True)
                    if bad == "current" and len(calls) == 2:
                        controls["live"] = False
                    if bad == "same-query" and len(calls) == 2:
                        return original(*values) + b" "
                    return original(*values)

                plan.producer.original = checked
                thread = threading.Thread(target=serve)
                thread.start()
                try:
                    result = command(dict(operation="run", drift=bad))
                    assert result["rejected"] == (bad != "valid")
                    if bad == "valid":
                        assert (
                            result["spec_sha256"] == hashlib.sha256(plan.original_bytes).hexdigest()
                        )
                        assert len(calls) == 4
                    assert plan.member is plan.source is plan.target is e.gpu_lease._bound is None
                finally:
                    stop.set()
                    thread.join(8)
                    assert not thread.is_alive()
                    owner.close()
        process.stdin.close()
        process.wait(timeout=10)
        process.stdout.close()
