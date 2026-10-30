"""Real local containerd metadata/native stores, synthetic OCI; no GPU/cluster."""

import base64
import hashlib
import json
import os
import platform
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_image as image
from gpu_platform_agent import runtime_image_cache as cache
from gpu_platform_agent.runtime_image_prepare import prepare_cache_image
from test_runtime_image import entry, make_archive, tar

ARCH = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    repo = Path(__file__).resolve().parents[1]
    supplied = os.environ.get("GPU_PLATFORM_IMAGE_CACHE_TEST_HELPER")
    if supplied:
        path = Path(supplied)
        expected = os.environ["GPU_PLATFORM_IMAGE_CACHE_TEST_HELPER_SHA256"]
        assert path.is_absolute() and not path.is_symlink()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
        assert path.stat().st_size <= 64 * 1024**2
        return dict(helper=str(path), helper_sha256=expected)
    path = tmp_path_factory.mktemp("image-cache-bin") / "containerd-shim-gpu-platform-v1"
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        CGO_ENABLED="0",
        GOMODCACHE=os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_MODCACHE", str(repo / ".local/regression-cache/go-mod")
        ),
        GOCACHE=os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_BUILD_CACHE",
            str(repo / ".local/gp-native-fd-go-cache.e3T0skCz/cache"),
        ),
    )
    built = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-ldflags=-s -w",
            "-o",
            str(path),
            "./cmd/containerd-shim-gpu-platform-v1",
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        timeout=180,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    path.chmod(0o755)
    assert path.stat().st_size <= 64 * 1024**2
    return dict(helper=str(path), helper_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def pin(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        return cache.pin(fd)
    finally:
        os.close(fd)


def setup(tmp_path, *, layers=None, multi=False, zipped=True):
    root = tmp_path / "cache"
    root.mkdir(mode=0o700)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)
    path, reference, *_ = make_archive(
        tmp_path, layers, architecture=ARCH, multi=multi, zipped=zipped
    )
    source = dict(archive=path, reference=reference, architecture=ARCH)
    options = dict(
        root=str(root),
        expected_root_pin=pin(root),
        stage=str(stage),
        max_regular_bytes=1024**2,
        max_entries=1000,
    )
    return source, options


@pytest.mark.parametrize("multi", [False, True])
@pytest.mark.parametrize("zipped", [False, True])
def test_official_native_cache_original_metadata_identity_and_restart(
    tmp_path, binary, multi, zipped
):
    source, options = setup(tmp_path, multi=multi, zipped=zipped)
    archive_before = Path(source["archive"]).read_bytes()
    result = cache.prepare_cache([source], **options, **binary)
    assert result["status"] == "OfflineImageCacheVerifiedNotAdmitted"
    assert not result["native_owner_or_allocation_fence_release_accounting_authority"]
    assert not result["daemon_started"] and result["layer_content_bytes"] == 0
    approved = image.ImageRootfs.from_record(result["images"][0]["rootfs"])
    assert approved.reference == source["reference"] and approved.root.startswith(
        options["root"] + "/"
    )
    assert approved == image.ImageRootfs.prepare(
        source["archive"], reference=source["reference"], architecture=ARCH, root=approved.root
    )
    stages = list(Path(options["stage"]).iterdir())
    assert len(stages) == 1 and list(stages[0].iterdir()) == []
    blobs = Path(options["root"]) / "io.containerd.content.v1.content/blobs/sha256"
    assert len(list(blobs.iterdir())) == 3 if multi else len(list(blobs.iterdir())) == 2
    for path in blobs.iterdir():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == path.name
    before = Path(approved.root).stat()
    checked = cache.verify_cache(result, **binary)
    assert checked["check_only"] and checked["images"] == result["images"]
    assert Path(approved.root).stat().st_ino == before.st_ino
    assert Path(source["archive"]).read_bytes() == archive_before
    # A second FIRST seed is refused, never an implicit reopen/migration.
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([source], **options, **binary)


def test_76_layers_have_one_committed_root_and_no_layer_content(tmp_path, binary):
    layers = [tar([entry("bin", "directory"), entry("bin/old", content=b"x" * 16384)])]
    layers += [tar([entry("bin/program", content=str(i).encode())]) for i in range(74)]
    layers += [tar([entry("bin/.wh.old", content=b"")])]
    source, options = setup(tmp_path, layers=layers)
    result = cache.prepare_cache([source], **options, **binary)
    snapshots = Path(options["root"]) / "io.containerd.snapshotter.v1.native/snapshots"
    assert len(list(snapshots.iterdir())) == 1
    root = Path(result["images"][0]["rootfs"]["root"])
    assert (root / "bin/program").read_bytes() == b"73" and not (root / "bin/old").exists()
    assert (
        len(
            list(
                (Path(options["root"]) / "io.containerd.content.v1.content/blobs/sha256").iterdir()
            )
        )
        == 2
    )


def test_two_image_batch_and_combined_budget(tmp_path, binary):
    first, options = setup(tmp_path)
    second_path = tmp_path / "second"
    second_path.mkdir(mode=0o700)
    path, reference, *_ = make_archive(
        second_path, [tar([entry("other", content=b"second")])], architecture=ARCH
    )
    second = dict(archive=path, reference=reference, architecture=ARCH)
    result = cache.prepare_cache([first, second], **options, **binary)
    assert len(result["images"]) == 2
    assert cache.verify_cache(result, **binary)["images"] == result["images"]


def test_budget_is_combined_not_reset_for_each_image(tmp_path, binary):
    first, options = setup(tmp_path)
    second_path = tmp_path / "second"
    second_path.mkdir(mode=0o700)
    path, reference, *_ = make_archive(
        second_path, [tar([entry("other", content=b"second")])], architecture=ARCH
    )
    second = dict(archive=path, reference=reference, architecture=ARCH)
    options["max_regular_bytes"] = 4096
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([first, second], **options, **binary)
    assert list(Path(options["root"]).iterdir()) == []
    assert list(Path(options["stage"]).iterdir()) == []


@pytest.mark.parametrize("field", ["device", "inode", "owner", "group", "mode"])
def test_stale_cache_root_pin_rejects_before_any_artifact(tmp_path, binary, field):
    source, options = setup(tmp_path)
    options["expected_root_pin"][field] += 1
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([source], **options, **binary)
    assert not list(Path(options["root"]).iterdir()) and not list(Path(options["stage"]).iterdir())


@pytest.mark.parametrize(
    "kind", ["source", "root-content", "root-name", "json-content", "record-pin"]
)
def test_restart_reverification_rejects_drift_without_repair(tmp_path, binary, kind):
    source, options = setup(tmp_path)
    result = cache.prepare_cache([source], **options, **binary)
    root = Path(result["images"][0]["rootfs"]["root"])
    if kind == "source":
        with Path(source["archive"]).open("r+b") as f:
            f.write(b"corrupt selected archive header")
    elif kind == "root-content":
        (root / "bin/program").write_bytes(b"drift")
    elif kind == "root-name":
        root.rename(root.with_name("original-retained"))
        root.mkdir(mode=0o755)
    elif kind == "json-content":
        blob = (
            Path(options["root"])
            / "io.containerd.content.v1.content/blobs/sha256"
            / result["images"][0]["rootfs"]["config_sha256"]
        )
        blob.chmod(0o600)
        blob.write_bytes(b"{}")
    else:
        result["images"][0]["rootfs"]["inode"] += 1
    with pytest.raises(cache.ImageCacheError):
        cache.verify_cache(result, **binary)


def direct_plan(tmp_path):
    source, options = setup(tmp_path)
    original, docs, counts = prepare_cache_image(
        source["archive"],
        reference=source["reference"],
        architecture=ARCH,
        parent=options["stage"],
        name="prepared",
        max_regular_bytes=1024**2,
        max_entries=1000,
    )
    root_fd = os.open(options["root"], os.O_RDONLY | os.O_DIRECTORY)
    stage_fd = os.open(options["stage"], os.O_RDONLY | os.O_DIRECTORY)
    plan = dict(
        profile=cache.PROFILE,
        root=options["root"],
        root_fd=root_fd,
        root_pin=options["expected_root_pin"],
        images=[cache.request(source, original, docs, stage_fd, "prepared")],
    )
    return source, options, original, plan, (root_fd, stage_fd)


def invoke(binary, plan, fds, extra=b""):
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    return subprocess.run(
        [binary["helper"], "--gpu-platform-image-cache"],
        input=raw + extra,
        pass_fds=fds,
        capture_output=True,
        timeout=20,
    )


@pytest.mark.parametrize("fault", ["eof", "bad-ack"])
def test_lost_ack_retains_original_moved_inode_without_publishing_image(tmp_path, binary, fault):
    source, options, original, plan, fds = direct_plan(tmp_path)
    try:
        child = invoke(
            binary,
            plan,
            fds,
            b'{"commit":true,"plan_sha256":"wrong"}\n' if fault == "bad-ack" else b"",
        )
    finally:
        for fd in fds:
            os.close(fd)
    assert child.returncode == 1 and child.stderr == b"RuntimeOfflineImageCacheRejected\n"
    first = json.loads(child.stdout)
    assert first["phase"] == "prepared"
    moved = replace(original, root=first["images"][0]["root"])
    moved.current()
    assert moved.inode == original.inode
    assert not (
        Path(options["root"]) / "io.containerd.content.v1.content/blobs"
    ).exists() or not list(
        (Path(options["root"]) / "io.containerd.content.v1.content/blobs").rglob("[0-9a-f]" * 64)
    )
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([source], **options, **binary)
    moved.current()


@pytest.mark.parametrize(
    "fault", ["blob-hash", "reference", "foreign-architecture", "unknown-field", "duplicate-config"]
)
def test_invalid_control_metadata_is_rejected_before_cache_creation(tmp_path, binary, fault):
    _, options, _, plan, fds = direct_plan(tmp_path)
    try:
        if fault == "blob-hash":
            plan["images"][0]["blobs"][0]["data"] = base64.b64encode(b"corrupt").decode()
        elif fault == "reference":
            plan["images"][0]["reference"] = "nvcr.io/foreign@sha256:" + "a" * 64
        elif fault == "foreign-architecture":
            plan["images"][0]["architecture"] = "arm64" if ARCH == "amd64" else "amd64"
        elif fault == "unknown-field":
            plan["grant"] = True
        else:
            plan["images"].append(deepcopy(plan["images"][0]))
        child = invoke(binary, plan, fds)
    finally:
        for fd in fds:
            os.close(fd)
    assert (
        child.returncode == 1
        and child.stdout == b""
        and child.stderr == b"RuntimeOfflineImageCacheRejected\n"
    )
    assert list(Path(options["root"]).iterdir()) == []


def test_full_rootfs_validation_failure_after_move_never_acks_or_publishes(
    tmp_path, binary, monkeypatch
):
    source, options = setup(tmp_path)
    original = image.ImageRootfs.current

    def fail(self):
        if self.root.startswith(options["root"] + "/"):
            raise image.RuntimeImageError()
        return original(self)

    monkeypatch.setattr(image.ImageRootfs, "current", fail)
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([source], **options, **binary)
    snapshots = Path(options["root"]) / "io.containerd.snapshotter.v1.native/snapshots"
    assert len(list(snapshots.iterdir())) == 1
    assert list(Path(options["stage"]).iterdir())[0].is_dir()


def test_fresh_process_reopens_same_completed_cache(tmp_path, binary):
    source, options = setup(tmp_path)
    result = cache.prepare_cache([source], **options, **binary)
    code = """import json,sys
from gpu_platform_agent.runtime_image_cache import verify_cache
print(json.dumps(verify_cache(json.loads(sys.argv[1]),helper=sys.argv[2],helper_sha256=sys.argv[3])))
"""
    child = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            code,
            json.dumps(result),
            binary["helper"],
            binary["helper_sha256"],
        ],
        capture_output=True,
        timeout=30,
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout)["images"] == result["images"]


def test_wrong_helper_hash_is_not_executed_and_partial_staging_is_preserved(tmp_path, binary):
    source, options = setup(tmp_path)
    partial = Path(options["stage"]) / "original-unverified"
    partial.mkdir(mode=0o700)
    (partial / "retained").write_bytes(b"original partial")
    original_inode = partial.stat().st_ino
    wrong = dict(binary, helper_sha256="0" * 64)
    with pytest.raises(cache.ImageCacheError):
        cache.prepare_cache([source], **options, **wrong)
    assert list(Path(options["root"]).iterdir()) == []
    assert list(Path(options["stage"]).iterdir()) == [partial]
    assert partial.stat().st_ino == original_inode
    assert (partial / "retained").read_bytes() == b"original partial"


def test_parallel_seed_is_rejected_before_second_preparation(tmp_path, binary, monkeypatch):
    source, options = setup(tmp_path)
    entered, release = threading.Event(), threading.Event()
    original = cache._exchange

    def held(*args, **kwargs):
        entered.set()
        assert release.wait(15)
        return original(*args, **kwargs)

    monkeypatch.setattr(cache, "_exchange", held)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(cache.prepare_cache, [source], **options, **binary)
        try:
            assert entered.wait(15)
            with pytest.raises(cache.ImageCacheError):
                cache.prepare_cache([source], **options, **binary)
            assert len(list(Path(options["stage"]).iterdir())) == 1
        finally:
            release.set()
        result = first.result()
    assert cache.verify_cache(result, **binary)["images"] == result["images"]


def test_original_metadata_bytes_and_public_rootfs_only_api_remain_unchanged(tmp_path):
    source, options = setup(tmp_path, multi=True)
    root, docs, counts = prepare_cache_image(
        source["archive"],
        reference=source["reference"],
        architecture=ARCH,
        parent=options["stage"],
        name="original-metadata",
        max_regular_bytes=1024**2,
        max_entries=1000,
    )
    assert len(docs) == 3 and counts["entries"] == 4
    assert counts["regular_copy_bytes"] == 4096
    for sha, d in docs.items():
        assert "sha256:" + hashlib.sha256(d["data"]).hexdigest() == sha
    assert "sha256:" + root.config_sha256 in docs and "sha256:" + root.manifest_sha256 in docs
    assert source["reference"].rsplit("@", 1)[1] in docs
    assert type(image._archive_tree(source["archive"], source["reference"], ARCH)) is tuple
    assert len(image._archive_tree(source["archive"], source["reference"], ARCH)) == 4


def test_check_does_not_recreate_missing_backend_directory(tmp_path, binary):
    source, options = setup(tmp_path)
    result = cache.prepare_cache([source], **options, **binary)
    snapshots = Path(options["root"]) / "io.containerd.snapshotter.v1.native/snapshots"
    retained = snapshots.with_name("snapshots-retained")
    snapshots.rename(retained)
    with pytest.raises(cache.ImageCacheError):
        cache.verify_cache(result, **binary)
    assert not snapshots.exists() and retained.exists()


def test_explicit_restart_recheck_accepts_restored_identical_OCI_not_old_native_authority(
    tmp_path, binary
):
    source, options = setup(tmp_path)
    result = cache.prepare_cache([source], **options, **binary)
    historical = deepcopy(result)
    path = Path(source["archive"])
    data = path.read_bytes()
    path.rename(path.with_suffix(".retained"))
    path.write_bytes(data)
    path.chmod(0o600)
    checked = cache.verify_cache(result, **binary)
    assert checked["images"][0]["rootfs"] == result["images"][0]["rootfs"]
    assert checked["images"][0]["archive_pin"] != result["images"][0]["archive_pin"]
    assert result == historical
    assert not checked["native_owner_or_allocation_fence_release_accounting_authority"]


def test_lost_final_reply_recovers_completed_cache_from_original_inputs_only(
    tmp_path, binary, monkeypatch
):
    source, options = setup(tmp_path)
    original = cache.decode_json
    calls = []

    def lost(raw, *args, **kwargs):
        calls.append(raw)
        if len(calls) == 2:
            raise ValueError("lost final reply")
        return original(raw, *args, **kwargs)

    with monkeypatch.context() as m:
        m.setattr(cache, "decode_json", lost)
        with pytest.raises(cache.ImageCacheError):
            cache.prepare_cache([source], **options, **binary)
    # No returned seed record and no private hand-authored snapshot/DB change.
    result = cache.recover_cache(
        [source], root=options["root"], expected_root_pin=options["expected_root_pin"], **binary
    )
    assert result["completed_cache_recovered"] and len(result["images"]) == 1
    assert not result["native_owner_or_allocation_fence_release_accounting_authority"]
    assert cache.verify_cache(result, **binary)["images"] == result["images"]


def test_recover_never_promotes_unacknowledged_partial_to_committed_image(tmp_path, binary):
    source, options, _, plan, fds = direct_plan(tmp_path)
    try:
        child = invoke(binary, plan, fds)
    finally:
        for fd in fds:
            os.close(fd)
    assert child.returncode == 1
    with pytest.raises(cache.ImageCacheError):
        cache.recover_cache(
            [source], root=options["root"], expected_root_pin=options["expected_root_pin"], **binary
        )
    moved = json.loads(child.stdout)["images"][0]["root"]
    assert (Path(moved) / "bin/program").read_bytes() == b"original program\n"


def test_killed_own_cache_process_preserves_fsynced_data_and_partial_restart_refusal(
    tmp_path, binary
):
    source, options, original, plan, fds = direct_plan(tmp_path)
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    child = subprocess.Popen(
        [binary["helper"], "--gpu-platform-image-cache"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        pass_fds=fds,
    )
    try:
        child.stdin.write(raw)
        child.stdin.flush()
        first = json.loads(child.stdout.readline())
        assert first["phase"] == "prepared" and child.poll() is None
        # Exact own effects-free local cache PID only, never a native workload.
        child.kill()
        assert child.wait(timeout=10) == -9
    finally:
        for fd in fds:
            os.close(fd)
        child.stdin.close()
        child.stdout.close()
        child.stderr.close()
        if child.poll() is None:
            child.kill()
            child.wait(timeout=10)
    moved = replace(original, root=first["images"][0]["root"])
    moved.current()
    with pytest.raises(cache.ImageCacheError):
        cache.recover_cache(
            [source], root=options["root"], expected_root_pin=options["expected_root_pin"], **binary
        )
    moved.current()


def test_cli_failure_hides_private_request(tmp_path, capsys):
    from scripts.prepare_runtime_image_cache import main

    request = tmp_path / "request.json"
    request.write_bytes(b'{"secret":"DO_NOT_PRINT"}')
    request.chmod(0o600)
    with pytest.raises(SystemExit):
        main(["seed", "--request", str(request)])
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == "RuntimeOfflineImageCacheRejected\n"
