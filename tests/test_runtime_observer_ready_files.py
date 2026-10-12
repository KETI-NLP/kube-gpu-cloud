"""TEST Kubernetes/host ownership; real local files/FD reads and embedded CPU code."""

# ruff: noqa: F811
import copy
import inspect
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical, digest
from test_runtime_serving_observation_barrier import scenario  # noqa: F401

from scripts import runtime_observer_ready_files as module


@pytest.fixture
def reader(scenario):
    s = scenario
    reads = next(iter(s.sources.values()))
    node = reads.binding["node"]["uid"]
    ns = "gpu-operator"
    nsuid, uid, ds = str(uuid4()), str(uuid4()), str(uuid4())
    container = "nvidia-container-toolkit-ctr"
    pod = dict(
        apiVersion="v1",
        kind="Pod",
        metadata=dict(
            name="TEST-helper",
            namespace=ns,
            uid=uid,
            ownerReferences=[dict(kind="DaemonSet", uid=ds, controller=True)],
        ),
        spec=dict(
            nodeName=reads.journal.target["node"],
            volumes=[dict(name="host-root", hostPath=dict(path="/"))],
            containers=[
                dict(
                    name=container,
                    image="TEST-existing",
                    volumeMounts=[dict(name="host-root", mountPath="/host", readOnly=True)],
                )
            ],
        ),
        status=dict(
            phase="Running",
            containerStatuses=[
                dict(
                    name=container,
                    ready=True,
                    restartCount=0,
                    imageID="sha256:" + "c" * 64,
                    containerID="containerd://TEST-original",
                    state=dict(running=dict(startedAt="TEST-original")),
                )
            ],
        ),
    )
    helper = dict(
        metadata=copy.deepcopy(pod["metadata"]),
        node=pod["spec"]["nodeName"],
        controller_uid=ds,
        container=container,
        image="TEST-existing",
        image_id="sha256:" + "c" * 64,
        container_id="containerd://TEST-original",
        restart_count=0,
        namespace_uid=nsuid,
        spec_sha256=digest(pod["spec"]),
    )
    reads.api.namespaces[ns] = dict(
        apiVersion="v1", kind="Namespace", metadata=dict(name=ns, uid=nsuid)
    )
    reads.api.objects["/api/v1/namespaces/" + ns + "/pods/TEST-helper"] = pod
    calls = []

    def run(args, *, body=None):
        calls.append((args, body))
        if args[0] == "auth":
            return canonical(
                dict(status=dict(userInfo=dict(username=reads.journal.header["expected_subject"])))
            )
        compile(args[-1], "<embedded-original-file-reader>", "exec")
        return canonical(dict(ready=s.receipts[node], plan=s.plans[node]))

    kube = SimpleNamespace(subject=reads.journal.header["expected_subject"], _run=run)
    value = module.RuntimeReadyFilesReader(
        kube,
        reads.api,
        reads.journal,
        reads.registered,
        helper,
        "/var/lib/gpu-platform/runtime-pilot-TEST".lower(),
        "d" * 64,
    )
    return SimpleNamespace(value=value, reads=reads, s=s, node=node, pod=pod, calls=calls)


def test_original_pair_read_current_journal_unchanged_and_no_credentials(reader):
    r = reader
    head = r.reads.journal.snapshot()["event_head"]
    start = len(r.reads.api.calls)
    ready, plan = r.value()
    assert ready == r.s.receipts[r.node] and plan == r.s.plans[r.node]
    assert r.reads.journal.snapshot()["event_head"] == head
    args, body = next((a, b) for a, b in r.calls if a[0] == "exec")
    assert args[args.index("chroot") + 1] == "/host" and "-B" in args
    assert not any(
        s in json.loads(body) for s in ("token", "key", "ca", "kubeconfig", "private_key")
    )
    assert set(json.loads(body)) == {
        "registered",
        "attempt_id",
        "ready_sha256",
        "plan_sha256",
        "prefix",
        "manifest_sha256",
    }
    assert all(
        m in {"GET", "LOG"}
        or (
            m == "POST"
            and p
            in {module.lifecycle.SELF_SUBJECT_REVIEW, module.lifecycle.SELF_SUBJECT_ACCESS_REVIEW}
        )
        for m, p in r.reads.api.calls[start:]
    )


@pytest.mark.parametrize(
    "fault",
    [
        "observer",
        "helper-UID",
        "helper-spec",
        "helper-owner",
        "helper-image",
        "helper-restart",
        "helper-mount",
        "helper-container",
        "helper-namespace",
        "subject",
        "response-hash",
        "post-helper",
        "post-observer",
        "registered",
    ],
)
def test_original_pair_drift_fails_closed_without_writes_or_retry(reader, fault):
    r = reader
    run = r.value.kubernetes._run
    observer = r.reads.api.objects[
        module.lifecycle._path(r.reads.journal.plan[module.lifecycle.SESSION_INDEX])
    ]
    if fault == "observer":
        observer["status"]["containerStatuses"][0]["ready"] = False
    if fault == "helper-UID":
        r.pod["metadata"]["uid"] = str(uuid4())
    if fault == "helper-spec":
        r.pod["spec"]["hostPID"] = True
    if fault == "helper-owner":
        r.pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    if fault == "helper-image":
        r.pod["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "e" * 64
    if fault == "helper-restart":
        r.pod["status"]["containerStatuses"][0]["restartCount"] = 1
    if fault == "helper-mount":
        r.pod["spec"]["containers"][0]["volumeMounts"][0]["readOnly"] = False
    if fault == "helper-container":
        r.pod["status"]["containerStatuses"][0]["containerID"] = "containerd://foreign"
    if fault == "helper-namespace":
        r.reads.api.namespaces["gpu-operator"]["metadata"]["uid"] = str(uuid4())
    if fault == "registered":
        r.value.registered["registration"]["epoch"] = str(uuid4())
    if fault in {"subject", "response-hash", "post-helper", "post-observer"}:

        def changed(args, *, body=None):
            raw = run(args, body=body)
            if fault == "subject" and args[0] == "auth":
                return canonical(dict(status=dict(userInfo=dict(username="foreign"))))
            if args[0] == "exec":
                if fault == "response-hash":
                    value = json.loads(raw)
                    value["ready"]["head"] = "e" * 64
                    return canonical(value)
                if fault == "post-helper":
                    r.pod["metadata"]["uid"] = str(uuid4())
                if fault == "post-observer":
                    observer["metadata"]["uid"] = str(uuid4())
            return raw

        r.value.kubernetes._run = changed
    with pytest.raises(ValueError):
        r.value()
    assert len([a for a, b in r.calls if a[0] == "exec"]) <= 1


def test_pair_same_UID_normal_RV_churn_is_not_stale(reader):
    r = reader
    run = r.value.kubernetes._run

    def changed(args, *, body=None):
        raw = run(args, body=body)
        r.pod["metadata"]["resourceVersion"] = "normal-heartbeat"
        return raw

    r.value.kubernetes._run = changed
    assert r.value()[0] == r.s.receipts[r.node]


@pytest.fixture
def local_pair(reader, tmp_path, monkeypatch):
    """Real local files, TEST host/root/10001/boot/mount path. Not native evidence."""
    from gpu_platform_agent import scoped_runc

    r = reader
    r.value()
    args, body = next((a, b) for a, b in r.calls if a[0] == "exec")
    wire = json.loads(body)
    directory = tmp_path / "original"
    directory.mkdir(mode=0o700)
    prefix = tmp_path / "prefix"
    prefix.mkdir(mode=0o700)
    manifest = prefix / "manifest.json"
    manifest.write_bytes(b"TEST-original-manifest")
    import hashlib

    wire["manifest_sha256"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    plan = directory / "socket-lease-session-plan.json"
    ready = directory / "nri-runtime-ready.json"
    plan.write_bytes(canonical(r.s.plans[r.node]))
    plan.chmod(0o600)
    ready.write_bytes(canonical(r.s.receipts[r.node]))
    ready.chmod(0o600)
    real_opened = scoped_runc.opened
    virtual = (
        "/var/lib/gpu-platform/boundary-observer/" + r.reads.registered["registration"]["source_id"]
    )

    @contextmanager
    def mapped(path, **kw):
        with real_opened(str(directory) if path == virtual else path, **kw) as fd:
            yield fd

    monkeypatch.setattr(scoped_runc, "opened", mapped)
    real_read = Path.read_bytes
    real_text = Path.read_text
    monkeypatch.setattr(
        Path,
        "read_bytes",
        lambda p: (
            real_read(manifest) if str(p) == wire["prefix"] + "/manifest.json" else real_read(p)
        ),
    )
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda p, *a, **kw: (
            r.reads.registered["registration"]["scope"]["boot_id"]
            if str(p) == "/proc/sys/kernel/random/boot_id"
            else real_text(p, *a, **kw)
        ),
    )
    original_fstat, original_stat = os.fstat, os.stat

    def fake_owner(info, owner):
        return (
            SimpleNamespace(**{k: getattr(info, k) for k in dir(info) if k.startswith("st_")}, **{})
            if info.st_uid == owner
            else SimpleNamespace(
                **{
                    k: (owner if k == "st_uid" else getattr(info, k))
                    for k in dir(info)
                    if k.startswith("st_")
                }
            )
        )

    def expected(fd):
        name = os.readlink("/proc/self/fd/" + str(fd))
        return (
            0
            if name == str(plan)
            else 10001
            if name in {str(directory), str(ready)}
            else original_fstat(fd).st_uid
        )

    monkeypatch.setattr(os, "fstat", lambda fd: fake_owner(original_fstat(fd), expected(fd)))

    def owner_stat(path, *a, **kw):
        info = original_stat(path, *a, **kw)
        return (
            fake_owner(info, 0 if str(path) == plan.name else 10001)
            if kw.get("dir_fd") is not None and str(path) in {plan.name, ready.name}
            else info
        )

    monkeypatch.setattr(os, "stat", owner_stat)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    return SimpleNamespace(wire=wire, directory=directory, plan=plan, ready=ready)


def test_real_local_fd_pair_no_content_or_mode_changes(local_pair):
    p = local_pair
    before = (p.plan.read_bytes(), p.ready.read_bytes())
    result = module.read_original_files(p.wire)
    assert (p.plan.read_bytes(), p.ready.read_bytes()) == before
    assert set(result) == {"ready", "plan"} and not result["ready"]["accounting_eligible"]


@pytest.mark.parametrize(
    "fault", ["plan-owner", "mode", "symlink", "hardlink", "hash", "duplicate", "missing", "fifo"]
)
def test_local_files_reject_wrong_owner_mode_link_hash_JSON_or_kind(local_pair, monkeypatch, fault):
    p = local_pair
    if fault == "plan-owner":
        fstat = os.fstat

        def foreign(fd):
            info = fstat(fd)
            if os.readlink("/proc/self/fd/" + str(fd)) == str(p.plan):
                return SimpleNamespace(
                    **{k: (10001 if k == "st_uid" else getattr(info, k)) for k in vars(info)}
                )
            return info

        monkeypatch.setattr(os, "fstat", foreign)
    if fault == "mode":
        p.plan.chmod(0o644)
    if fault == "symlink":
        p.plan.rename(p.plan.with_suffix(".old"))
        p.plan.symlink_to(p.plan.with_suffix(".old"))
    if fault == "hardlink":
        os.link(p.plan, p.plan.with_suffix(".link"))
    if fault == "hash":
        p.wire["plan_sha256"] = "e" * 64
    if fault == "duplicate":
        p.plan.write_bytes(b'{"source_id":"a","source_id":"b"}')
    if fault == "missing":
        p.ready.unlink()
    if fault == "fifo":
        p.plan.unlink()
        os.mkfifo(p.plan, 0o600)
    with pytest.raises((ValueError, OSError, ProtocolError)):
        module.read_original_files(p.wire)


def test_embedded_CPU_child_fails_before_host_access_without_root(reader):
    r = reader
    r.value()
    args, body = next((a, b) for a, b in r.calls if a[0] == "exec")
    code = args[-1]
    assert (
        inspect.getsource(module.read_original_files) in code
        or repr(inspect.getsource(module.read_original_files)) in code
    )
    out = subprocess.run([sys.executable, "-I", "-B", "-c", code], input=body, capture_output=True)
    assert out.returncode != 0 and b"OriginalRuntimeReadyFilesRejected" in out.stderr


@pytest.mark.parametrize("fault", ["content", "mode", "replace", "unlink", "symlink"])
def test_original_file_read_race_retains_no_false_pair(local_pair, monkeypatch, fault):
    p = local_pair
    read = os.read
    attempted = False

    def raced(fd, size):
        nonlocal attempted
        raw = read(fd, size)
        if not attempted and os.readlink("/proc/self/fd/" + str(fd)) == str(p.plan):
            attempted = True
            if fault == "content":
                p.plan.write_bytes(b"changed-original-plan")
            if fault == "mode":
                p.plan.chmod(0o644)
            if fault == "replace":
                replacement = p.plan.with_suffix(".replacement")
                replacement.write_bytes(p.plan.read_bytes())
                replacement.chmod(0o600)
                os.replace(replacement, p.plan)
            if fault == "unlink":
                p.plan.unlink()
            if fault == "symlink":
                original = p.plan.with_suffix(".original")
                p.plan.rename(original)
                p.plan.symlink_to(original)
        return raw

    monkeypatch.setattr(os, "read", raced)
    with pytest.raises((ValueError, OSError, ProtocolError)):
        module.read_original_files(p.wire)
    assert attempted
