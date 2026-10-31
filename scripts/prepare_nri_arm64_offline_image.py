"""Assemble the ARM observer from existing offline bytes, without target execution.

The legacy AMD image/OS-patch path is unchanged. This prepares an OCI artifact,
not an installation, vulnerability acceptance, NRI grant or accounting authority.
Only the previously acquired ARM Python base is accepted by the public CLI.
"""

import argparse
import base64
import copy
import csv
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from gpu_platform_agent.runtime_image import _archive_tree, identity
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_evidence import canonical

from scripts.prepare_nri_s1_image import PACKAGES, _name, _requirements
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.verify_release_install import MODULES, _runtime_payload

REPO = Path(__file__).resolve().parents[1]
BASE_REFERENCE = "docker.io/library/python@sha256:739ba32ae445e8d58f3d90feb85f83bebc8346f8dd280fa1eb5848f4ff1ed163"
BASE_SHA256 = "c71aac9637a75e8c1c5e10e0796dbe6b073a3f6e6bf9092bcd0994dd586d8aed"
BASE_BYTES = 47185920
CONFIG_MEDIA = "application/vnd.oci.image.config.v1+json"
MANIFEST_MEDIA = "application/vnd.oci.image.manifest.v1+json"
LAYER_MEDIA = "application/vnd.oci.image.layer.v1.tar"
MAX_FILE = 128 * 1024**2
MAX_STAGE = 512 * 1024**2
ENTRYPOINT = "/usr/local/bin/gpu-platform-nri-canary"


def check(value, code="ARMObserverImageRejected"):
    if not value:
        raise ValueError(code)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relocate_launchers(stage):
    """Replace only UV's generated shebang and rehash its original RECORD row."""
    stage = Path(stage)
    scripts = stage / "bin"
    check(scripts.is_dir() and not scripts.is_symlink())
    changed = {}
    for path in sorted(scripts.iterdir()):
        check(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_FILE)
        original = path.read_bytes()
        check(original.startswith(b"#!") and b"\n" in original)
        # UV's Python console launcher is data. Never import/run ARM modules.
        rest = original.split(b"\n", 1)[1]
        check(b"import " in rest and b"sys.exit" in rest)
        updated = b"#!/usr/local/bin/python\n" + rest
        records = []
        for record in stage.glob("*.dist-info/RECORD"):
            rows = list(csv.reader(io.StringIO(record.read_text())))
            for row in rows:
                check(len(row) == 3)
                candidate = (stage / row[0]).resolve()
                # UV target installs record entrypoints under bin/. No fallback
                # to a basename, host prefix, or a different distribution.
                if candidate == path.resolve():
                    check(
                        row[1]
                        == "sha256="
                        + base64.urlsafe_b64encode(hashlib.sha256(original).digest())
                        .decode()
                        .rstrip("=")
                    )
                    check(row[2] == str(len(original)))
                    records.append((record, rows, row))
        check(len(records) == 1, "ARMObserverLauncherRecordRejected")
        record, rows, row = records[0]
        row[1] = "sha256=" + base64.urlsafe_b64encode(
            hashlib.sha256(updated).digest()
        ).decode().rstrip("=")
        row[2] = str(len(updated))
        path.write_bytes(updated)
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows(rows)
        record.write_text(out.getvalue())
        changed[path.name] = hashlib.sha256(updated).hexdigest()
    check("gpu-platform-nri-canary" in changed)
    return changed


def staged_layer(stage):
    """One reproducible root-owned layer, only regular files/directories."""
    stage = Path(stage)
    check(stage.is_dir() and not stage.is_symlink())
    total = 0
    files = {}
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as out:
        # The target installation's bin directory is a sibling of site-packages
        # in the image, not a bin directory imported as a Python package.
        directories = {
            "usr",
            "usr/local",
            "usr/local/bin",
            "usr/local/lib",
            "usr/local/lib/python3.12",
            "usr/local/lib/python3.12/site-packages",
        }
        entries = []
        for path in sorted(stage.rglob("*")):
            info = path.lstat()
            check(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode))
            rel = path.relative_to(stage)
            name = (
                "usr/local/" + str(rel)
                if rel.parts[0] == "bin"
                else "usr/local/lib/python3.12/site-packages/" + str(rel)
            )
            if path.is_dir():
                directories.add(name)
                continue
            check(info.st_size <= MAX_FILE and info.st_nlink == 1)
            with opened(str(path), directory=False) as fd:
                before = os.fstat(fd)
                with os.fdopen(os.dup(fd), "rb") as stream:
                    raw = stream.read(MAX_FILE + 1)
                check(identity(os.fstat(fd)) == identity(before) and len(raw) == before.st_size)
            total += len(raw)
            check(total <= MAX_STAGE)
            entries.append(
                (name, raw, 0o755 if rel.parts[0] == "bin" or info.st_mode & 0o111 else 0o644)
            )
            parent = Path(name).parent
            while str(parent) != ".":
                directories.add(str(parent))
                parent = parent.parent
        check(len(entries) > 0 and len(entries) + len(directories) <= 20000)
        for name in sorted(directories, key=lambda n: (n.count("/"), n)):
            entry = tarfile.TarInfo(name)
            entry.type = tarfile.DIRTYPE
            entry.mode = 0o755
            out.addfile(entry)
        for name, raw, mode in entries:
            entry = tarfile.TarInfo(name)
            entry.size = len(raw)
            entry.mode = mode
            out.addfile(entry, io.BytesIO(raw))
            files[name] = hashlib.sha256(raw).hexdigest()
    return buffer.getvalue(), files


def verify_wheel_files(wheels, stage, layer_files=None):
    """Every original wheel payload except its relocated RECORD stays exact."""
    expected = {}
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue
                name = member.filename
                check(
                    not name.startswith("/") and all(p not in {".", ".."} for p in Path(name).parts)
                )
                check(".data/" not in name and member.file_size <= MAX_FILE)
                if ".dist-info/" in name and name.endswith("/RECORD"):
                    continue
                check(name not in expected)
                expected[name] = hashlib.sha256(archive.read(member)).hexdigest()
    check(expected)
    for name, want in expected.items():
        check(sha(Path(stage) / name) == want, "ARMObserverInstalledPayloadRejected")
        if layer_files is not None:
            check(
                layer_files.get("usr/local/lib/python3.12/site-packages/" + name) == want,
                "ARMObserverLayerPayloadRejected",
            )
    return expected


def append_oci(base, reference, stage, destination, image_tag):
    """Byte-preserving OCI base append. Uses the existing full tree verifier."""
    check(re.fullmatch(r"[a-z0-9./_-]+:[A-Za-z0-9._-]+", image_tag) is not None)
    repository = image_tag.rsplit(":", 1)[0]
    first = repository.split("/", 1)[0]
    if "/" not in repository:
        image_tag = "docker.io/library/" + image_tag
    elif "." not in first and ":" not in first and first != "localhost":
        image_tag = "docker.io/" + image_tag
    before_base = identity(Path(base).lstat())
    manifest_sha, config_sha, base_tree, config_raw = _archive_tree(str(base), reference, "arm64")
    check(identity(Path(base).lstat()) == before_base)
    layer, files = staged_layer(stage)
    layer_sha = hashlib.sha256(layer).hexdigest()
    config = json.loads(config_raw)
    check(config["architecture"] == "arm64")
    config = copy.deepcopy(config)
    config["rootfs"]["diff_ids"].append("sha256:" + layer_sha)
    settings = config.setdefault("config", {})
    settings.update(User="10001:10001", Entrypoint=[ENTRYPOINT], Cmd=None, WorkingDir="/")
    env = [
        v
        for v in settings.get("Env", [])
        if v.split("=", 1)[0] not in {"PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED"}
    ]
    settings["Env"] = env + ["PYTHONDONTWRITEBYTECODE=1", "PYTHONUNBUFFERED=1"]
    config.setdefault("history", []).append(
        dict(created_by="gpu-platform offline ARM observer append; no target execution")
    )
    destination = Path(destination)
    check(not destination.exists())
    # Copy verified blobs without unpacking any base rootfs onto the host.
    with (
        Path(base).open("rb") as base_stream,
        tarfile.open(fileobj=base_stream, mode="r:") as original,
    ):
        check(identity(os.fstat(base_stream.fileno())) == before_base)
        manifest_stream = original.extractfile("blobs/sha256/" + manifest_sha)
        if manifest_stream is None:
            raise ValueError("ARMObserverImageRejected")
        manifest = json.loads(manifest_stream.read())
        manifest = copy.deepcopy(manifest)
        config_bytes = canonical(config)
        new_config_sha = hashlib.sha256(config_bytes).hexdigest()
        manifest["config"] = dict(
            mediaType=CONFIG_MEDIA, digest="sha256:" + new_config_sha, size=len(config_bytes)
        )
        manifest["layers"].append(
            dict(mediaType=LAYER_MEDIA, digest="sha256:" + layer_sha, size=len(layer))
        )
        manifest_bytes = canonical(manifest)
        new_manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
        index = canonical(
            dict(
                schemaVersion=2,
                mediaType="application/vnd.oci.image.index.v1+json",
                manifests=[
                    dict(
                        mediaType=MANIFEST_MEDIA,
                        digest="sha256:" + new_manifest_sha,
                        size=len(manifest_bytes),
                        platform=dict(os="linux", architecture="arm64"),
                        annotations={"org.opencontainers.image.ref.name": image_tag},
                    )
                ],
            )
        )
        descriptor = os.open(
            destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
        )
        with (
            os.fdopen(descriptor, "wb") as stream,
            tarfile.open(fileobj=stream, mode="w", format=tarfile.PAX_FORMAT) as out,
        ):
            for entry in original:
                if not entry.name.startswith("blobs/sha256/"):
                    continue
                check(entry.isfile())
                out.addfile(entry, original.extractfile(entry))
            for name, raw in (
                ("blobs/sha256/" + layer_sha, layer),
                ("blobs/sha256/" + new_config_sha, config_bytes),
                ("blobs/sha256/" + new_manifest_sha, manifest_bytes),
                ("oci-layout", canonical(dict(imageLayoutVersion="1.0.0"))),
                ("index.json", index),
            ):
                entry = tarfile.TarInfo(name)
                entry.size = len(raw)
                entry.mode = 0o644
                out.addfile(entry, io.BytesIO(raw))
        check(identity(os.fstat(base_stream.fileno())) == before_base)
    check(identity(Path(base).lstat()) == before_base)
    with destination.open("rb") as stream:
        os.fsync(stream.fileno())
        # Reopen the completed artifact through the original full verifier.
    new_reference = image_tag.split(":", 1)[0] + "@sha256:" + new_manifest_sha
    verified = _archive_tree(str(destination), new_reference, "arm64")
    check(verified[:2] == (new_manifest_sha, new_config_sha))
    check(json.loads(verified[3])["config"]["User"] == "10001:10001")
    return dict(
        base_manifest_sha256=manifest_sha,
        base_config_sha256=config_sha,
        base_tree_sha256=base_tree,
        manifest_sha256=new_manifest_sha,
        config_sha256=new_config_sha,
        tree_sha256=verified[2],
        reference=new_reference,
        image_tag=image_tag,
        archive_bytes=destination.stat().st_size,
        archive_sha256=sha(destination),
        layer_sha256=layer_sha,
        layer_files=files,
        target_execution=False,
        cluster_installation=False,
        native_or_accounting_authority=False,
    )


def prepare(*, base, wheels, dependencies, uv, output, image_tag, runner=subprocess.run):
    base = Path(base)
    check(base.stat().st_size == BASE_BYTES and sha(base) == BASE_SHA256)
    return _prepare(
        base=base,
        wheels=wheels,
        dependencies=dependencies,
        uv=uv,
        output=output,
        image_tag=image_tag,
        runner=runner,
    )


def materialize_frozen_base(layout, destination):
    """The SAME immutable base as a closed OCI layout, not historical tar bytes.

    No registry, extraction, arbitrary base selection, ARM execution or grant.
    Each content byte stays pinned by BASE_REFERENCE and the full rootfs verifier.
    Legacy prepare retains its original exact archive SHA/size check.
    """
    layout, destination = Path(layout), Path(destination)
    with opened(str(layout), directory=True) as fd:
        before = identity(os.fstat(fd))

        def read(name):
            with opened(str(layout / name), directory=False) as source:
                info = os.fstat(source)
                check(
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= MAX_FILE
                )
                with os.fdopen(os.dup(source), "rb") as stream:
                    raw = stream.read(MAX_FILE + 1)
                check(len(raw) == info.st_size and identity(os.fstat(source)) == identity(info))
                return raw

        check(json.loads(read("oci-layout")) == {"imageLayoutVersion": "1.0.0"})
        index = json.loads(read("index.json"))
        check(index.get("schemaVersion") == 2 and len(index.get("manifests", [])) == 1)
        root = index["manifests"][0]
        check(root["digest"] == BASE_REFERENCE.rsplit("@", 1)[1])
        root = {key: root[key] for key in ("mediaType", "size", "digest")}
        contents: dict[str, bytes] = {}

        def blob(d):
            digest = d["digest"]
            check(type(digest) is str and re.fullmatch(r"sha256:[a-f0-9]{64}", digest))
            name = "blobs/sha256/" + digest[7:]
            raw = read(name)
            check(type(d["size"]) is int and len(raw) == d["size"])
            check(hashlib.sha256(raw).hexdigest() == digest[7:])
            check(name not in contents or contents[name] == raw)
            contents[name] = raw
            return raw

        manifest = json.loads(blob(root))
        check(manifest.get("schemaVersion") == 2 and manifest.get("mediaType") == MANIFEST_MEDIA)
        check(root["mediaType"] == MANIFEST_MEDIA and 0 < len(manifest["layers"]) <= 32)
        blob(manifest["config"])
        for layer in manifest["layers"]:
            blob(layer)
        expected = {*contents, "oci-layout", "index.json"}
        files = set()
        for p in layout.rglob("*"):
            info = p.lstat()
            check(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode))
            name = str(p.relative_to(layout))
            check(name in expected or name in {"blobs", "blobs/sha256"})
            if stat.S_ISREG(info.st_mode):
                files.add(name)
        check(files == expected and identity(os.fstat(fd)) == before)
        contents["oci-layout"] = canonical(dict(imageLayoutVersion="1.0.0"))
        contents["index.json"] = canonical(dict(schemaVersion=2, manifests=[root]))
        with opened(str(destination.parent), directory=True):
            out_fd = os.open(
                destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
            )
        with os.fdopen(out_fd, "wb") as stream:
            with tarfile.open(fileobj=stream, mode="w", format=tarfile.PAX_FORMAT) as out:
                for name, raw in sorted(contents.items()):
                    entry = tarfile.TarInfo(name)
                    entry.size, entry.mode = len(raw), 0o644
                    out.addfile(entry, io.BytesIO(raw))
            stream.flush()
            os.fsync(stream.fileno())
        check(identity(os.fstat(fd)) == before)
    verified = _archive_tree(str(destination), BASE_REFERENCE, "arm64")
    return dict(
        reference=BASE_REFERENCE,
        manifest_sha256=verified[0],
        config_sha256=verified[1],
        tree_sha256=verified[2],
        archive_sha256=sha(destination),
        archive_bytes=destination.stat().st_size,
        execution_or_authority=False,
    )


def prepare_from_layout(
    *, base, wheels, dependencies, uv, output, image_tag, runner=subprocess.run
):
    """Explicit offline encoding, never fallback after failed legacy preparation."""
    with tempfile.TemporaryDirectory(prefix="gpu-arm-frozen-base.", dir="/tmp") as temporary:
        archive = Path(temporary) / "base.tar"
        receipt = materialize_frozen_base(base, archive)
        return _prepare(
            base=archive,
            wheels=wheels,
            dependencies=dependencies,
            uv=uv,
            output=output,
            image_tag=image_tag,
            runner=runner,
            base_layout=receipt,
        )


def _prepare(*, base, wheels, dependencies, uv, output, image_tag, runner, base_layout=None):
    base = Path(base)
    wheels = Path(wheels)
    dependencies = Path(dependencies)
    output = Path(output)
    base_sha256 = sha(base)
    _archive_tree(str(base), BASE_REFERENCE, "arm64")
    payload = _runtime_payload(wheels, REPO)
    before_lock = sha(REPO / "uv.lock")
    output.mkdir(mode=0o700, exist_ok=False)
    (output / "deps").mkdir(mode=0o700)
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "UV_OFFLINE": "true",
        "UV_CACHE_DIR": str(output / "uv-cache"),
        "UV_NO_CONFIG": "true",
    }
    export = runner(
        [
            str(uv),
            "export",
            "--offline",
            "--frozen",
            "--no-dev",
            "--package",
            "gpu-platform-agent",
            "--no-emit-local",
            "--no-annotate",
            "--no-header",
        ],
        cwd=REPO,
        env=env,
        capture_output=True,
        timeout=60,
    )
    check(export.returncode == 0, "ARMObserverLockExportRejected")
    _write_new(output / "requirements.txt", export.stdout, 0o600)
    pins = _requirements(output / "requirements.txt")
    selected = []
    dep_hashes = {}
    for name, (version, hashes) in pins.items():
        found = [
            p
            for p in dependencies.glob("*.whl")
            if _name(p.name.split("-", 1)[0]) == name
            and p.name.split("-")[1] == version
            and sha(p) in hashes
        ]
        check(len(found) == 1, "ARMObserverDependencyRejected")
        p = found[0]
        check(not p.is_symlink())
        selected.append(p)
        dep_hashes[p.name] = sha(p)
    products = [p for p in wheels.glob("*.whl") if _name(p.name.split("-", 1)[0]) in PACKAGES]
    check(len(products) == len(PACKAGES) == 4)
    inputs = {str(p): sha(p) for p in [*products, *selected]}
    stage = output / "site-packages"
    command = [
        str(uv),
        "pip",
        "install",
        "--offline",
        "--no-index",
        "--no-build",
        "--no-deps",
        "--no-python-downloads",
        "--no-config",
        "--link-mode",
        "copy",
        "--python-version",
        "3.12",
        "--python-platform",
        "aarch64-manylinux_2_28",
        "--target",
        str(stage),
        *[str(p) for p in products],
        *[str(p) for p in selected],
    ]
    install = runner(command, cwd=REPO, env=env, capture_output=True, timeout=120, umask=0o077)
    _write_new(output / "install.private.log", install.stdout + install.stderr, 0o600)
    check(install.returncode == 0, "ARMObserverCrossInstallRejected")
    launchers = relocate_launchers(stage)
    installed_payload = verify_wheel_files([*products, *selected], stage)
    observer_payload = {
        n: h for n, h in payload.items() if n.split("/", 1)[0] in {MODULES[p] for p in PACKAGES}
    }
    check(observer_payload and all(sha(stage / n) == h for n, h in observer_payload.items()))
    check(
        inputs == {p: sha(p) for p in inputs}
        and before_lock == sha(REPO / "uv.lock")
        and payload == _runtime_payload(wheels, REPO)
    )
    result = append_oci(base, BASE_REFERENCE, stage, output / "observer.tar", image_tag)
    check(
        verify_wheel_files([*products, *selected], stage, result["layer_files"])
        == installed_payload
    )
    check(inputs == {p: sha(p) for p in inputs} and before_lock == sha(REPO / "uv.lock"))
    result.update(
        contract="gpu-platform-nri-arm64-offline-image/v1",
        architecture="arm64",
        base_archive_sha256=base_sha256,
        python_version="3.12.15",
        lock_sha256=before_lock,
        product_wheels={p.name: inputs[str(p)] for p in products},
        dependency_wheels=dep_hashes,
        launcher_SHA256=launchers,
        observer_package_payload_files=observer_payload,
        observer_payload_sha256=hashlib.sha256(canonical(observer_payload)).hexdigest(),
        input_whole_product_payload_sha256=hashlib.sha256(canonical(payload)).hexdigest(),
        AMD_legacy_OS_patch_path_unchanged=True,
        registry_push_pull_or_Docker=False,
        security_scan_or_cluster_acceptance=False,
    )
    if base_layout is not None:
        check(
            base_layout["reference"] == BASE_REFERENCE
            and base_layout["archive_sha256"] == base_sha256
        )
        result["frozen_base_layout"] = base_layout
    _write_new(output / "provenance.json", (json.dumps(result, indent=2) + "\n").encode(), 0o600)
    return result


def verify_prepared(output):
    """Read-only recovery of completed bytes, never retry/repair a partial build."""
    from scripts.exact_artifact_files import read_private

    output = Path(output)
    value = json.loads(read_private(output / "provenance.json", maximum=2 * 1024**2))
    check(
        value.get("contract") == "gpu-platform-nri-arm64-offline-image/v1"
        and value.get("architecture") == "arm64"
    )
    check(
        all(
            value.get(k) is False
            for k in (
                "target_execution",
                "cluster_installation",
                "native_or_accounting_authority",
                "registry_push_pull_or_Docker",
                "security_scan_or_cluster_acceptance",
            )
        )
    )
    artifact = output / "observer.tar"
    check(
        artifact.stat().st_size == value["archive_bytes"]
        and sha(artifact) == value["archive_sha256"]
    )
    verified = _archive_tree(str(artifact), value["reference"], "arm64")
    check(verified[:3] == (value["manifest_sha256"], value["config_sha256"], value["tree_sha256"]))
    config = json.loads(verified[3])
    check(
        config["config"]["User"] == "10001:10001" and config["config"]["Entrypoint"] == [ENTRYPOINT]
    )
    # Recheck the appended layer's declared root ownership/readability. It is
    # immutable runtime data, not the private owner-only build staging tree.
    with tarfile.open(artifact) as outer:
        blob = outer.extractfile("blobs/sha256/" + value["manifest_sha256"])
        if blob is None:
            raise ValueError("ARMObserverImageRejected")
        manifest = json.loads(blob.read())
        last = manifest["layers"][-1]
        layer = outer.extractfile("blobs/sha256/" + last["digest"][7:])
        if layer is None:
            raise ValueError("ARMObserverImageRejected")
        observed = {}
        with tarfile.open(fileobj=layer, mode="r:") as archive:
            for member in archive:
                check(member.uid == member.gid == 0 and not member.mode & 0o022)
                if member.isdir():
                    check(member.mode == 0o755)
                    continue
                check(member.isfile() and member.mode in (0o644, 0o755))
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError("ARMObserverImageRejected")
                digest = hashlib.sha256()
                while chunk := stream.read(1024**2):
                    digest.update(chunk)
                observed[member.name] = digest.hexdigest()
        check(observed == value["layer_files"])
    return {**value, "prepared_archive_verified": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify", help="Read-only verification of an already completed output directory"
    )
    parser.add_argument("--base-layout", help="The same frozen base as a closed OCI directory")
    for name in ("base", "wheels", "dependencies", "uv", "output", "image-tag"):
        parser.add_argument("--" + name)
    args = parser.parse_args(argv)
    if args.verify:
        if any(
            getattr(args, key) is not None
            for key in (
                "base",
                "base_layout",
                "wheels",
                "dependencies",
                "uv",
                "output",
                "image_tag",
            )
        ):
            parser.error("--verify cannot be combined with preparation inputs")
        result = verify_prepared(args.verify)
    else:
        if (args.base is None) == (args.base_layout is None) or any(
            getattr(args, key) is None
            for key in ("wheels", "dependencies", "uv", "output", "image_tag")
        ):
            parser.error("preparation requires exactly one base encoding and all five other inputs")
        builder = prepare_from_layout if args.base_layout is not None else prepare
        result = builder(
            base=args.base_layout if args.base_layout is not None else args.base,
            wheels=args.wheels,
            dependencies=args.dependencies,
            uv=args.uv,
            output=args.output,
            image_tag=args.image_tag,
        )
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "contract",
                    "architecture",
                    "manifest_sha256",
                    "config_sha256",
                    "archive_bytes",
                    "archive_sha256",
                    "target_execution",
                    "cluster_installation",
                )
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
