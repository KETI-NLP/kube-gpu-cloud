"""Synthetic OCI/launcher fixtures, never native or GPU authority."""

import base64
import csv
import hashlib
import io
import json
import os
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_agent.runtime_image import _archive_tree
from test_runtime_image import make_archive

from scripts import prepare_nri_arm64_offline_image as arm


def frozen_layout(tmp_path, monkeypatch, *, architecture="arm64"):
    base, reference, *_ = make_archive(tmp_path, architecture=architecture)
    monkeypatch.setattr(arm, "BASE_REFERENCE", reference)
    layout = tmp_path / "layout"
    layout.mkdir(mode=0o700)
    with tarfile.open(base) as archive:
        for entry in archive:
            if entry.isfile():
                path = layout / entry.name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.write_bytes(archive.extractfile(entry).read())
                path.chmod(0o600)
    return layout, base, reference


def test_same_frozen_layout_canonical_encoding_preserves_full_content(tmp_path, monkeypatch):
    layout, base, reference = frozen_layout(tmp_path, monkeypatch)
    before = {str(p.relative_to(layout)): p.read_bytes() for p in layout.rglob("*") if p.is_file()}
    target = tmp_path / "base.tar"
    result = arm.materialize_frozen_base(layout, target)
    assert (
        _archive_tree(str(target), reference, "arm64")[:3]
        == _archive_tree(base, reference, "arm64")[:3]
    )
    assert not result["execution_or_authority"] and result["reference"] == reference
    assert before == {
        str(p.relative_to(layout)): p.read_bytes() for p in layout.rglob("*") if p.is_file()
    }
    again = tmp_path / "again.tar"
    arm.materialize_frozen_base(layout, again)
    assert target.read_bytes() == again.read_bytes()
    with pytest.raises(FileExistsError):
        arm.materialize_frozen_base(layout, target)


@pytest.mark.parametrize(
    "fault",
    [
        "reference",
        "blob",
        "size",
        "missing",
        "extra",
        "symlink",
        "hardlink",
        "directory-mode",
        "architecture",
    ],
)
def test_layout_recovery_never_substitutes_content_or_enters_preparation(
    tmp_path, monkeypatch, fault
):
    layout, base, reference = frozen_layout(
        tmp_path, monkeypatch, architecture="amd64" if fault == "architecture" else "arm64"
    )
    index_path = layout / "index.json"
    index = json.loads(index_path.read_bytes())
    root = index["manifests"][0]
    blob = layout / "blobs/sha256" / root["digest"][7:]
    if fault == "reference":
        monkeypatch.setattr(
            arm, "BASE_REFERENCE", reference.rsplit("@", 1)[0] + "@sha256:" + "a" * 64
        )
    elif fault == "blob":
        blob.write_bytes(blob.read_bytes() + b"TEST-drift")
    elif fault == "size":
        root["size"] += 1
        index_path.write_text(json.dumps(index))
    elif fault == "missing":
        blob.unlink()
    elif fault == "extra":
        (layout / "unexpected").write_bytes(b"TEST-not-base")
    elif fault == "symlink":
        original = blob.read_bytes()
        blob.unlink()
        other = tmp_path / "other"
        other.write_bytes(original)
        blob.symlink_to(other)
    elif fault == "hardlink":
        os.link(blob, tmp_path / "alias")
    elif fault == "directory-mode":
        layout.chmod(0o777)
    monkeypatch.setattr(
        arm, "_prepare", lambda **kw: pytest.fail("unverified base entered prepare")
    )
    output = tmp_path / "not-created"
    with pytest.raises((ValueError, OSError)):
        arm.prepare_from_layout(
            base=layout,
            wheels="TEST",
            dependencies="TEST",
            uv="TEST",
            output=output,
            image_tag="test:local",
        )
    assert not output.exists()


def test_layout_metadata_annotations_are_not_copied_to_artifact(tmp_path, monkeypatch):
    layout, _, _ = frozen_layout(tmp_path, monkeypatch)
    path = layout / "index.json"
    index = json.loads(path.read_bytes())
    index["manifests"][0]["annotations"] = {"test": "TEST-outer-data-not-image"}
    path.write_text(json.dumps(index))
    target = tmp_path / "base.tar"
    arm.materialize_frozen_base(layout, target)
    assert b"TEST-outer-data-not-image" not in target.read_bytes()


def test_layout_concurrent_creators_publish_one_complete_same_base(tmp_path, monkeypatch):
    layout, original, reference = frozen_layout(tmp_path, monkeypatch)
    target = tmp_path / "raced.tar"

    def create():
        try:
            return arm.materialize_frozen_base(layout, target)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: create(), range(2)))
    assert len([r for r in results if r is not None]) == 1
    assert (
        _archive_tree(str(target), reference, "arm64")[:3]
        == _archive_tree(original, reference, "arm64")[:3]
    )


def test_explicit_layout_and_legacy_prepare_do_not_fallback_into_each_other(tmp_path, monkeypatch):
    layout, base, _ = frozen_layout(tmp_path, monkeypatch)
    calls = []

    def prepared(**kwargs):
        assert Path(kwargs["base"]).is_file()
        assert kwargs["base_layout"]["archive_sha256"] == arm.sha(kwargs["base"])
        calls.append(Path(kwargs["base"]))
        return "TEST-prepared"

    monkeypatch.setattr(arm, "_prepare", prepared)
    assert (
        arm.prepare_from_layout(
            base=layout,
            wheels="TEST",
            dependencies="TEST",
            uv="TEST",
            output="TEST",
            image_tag="test:local",
        )
        == "TEST-prepared"
    )
    assert len(calls) == 1 and not calls[0].exists()  # Only own generated /tmp base removed.
    with pytest.raises(ValueError):
        arm.prepare(
            base=base,
            wheels="TEST",
            dependencies="TEST",
            uv="TEST",
            output="TEST",
            image_tag="test:local",
        )
    assert len(calls) == 1


def test_layout_cli_rejects_mixed_or_incomplete_modes_before_effects():
    for argv in (
        ["--base-layout", "TEST"],
        ["--verify", "TEST", "--base-layout", "TEST"],
        ["--base", "TEST", "--base-layout", "TEST"],
    ):
        with pytest.raises(SystemExit) as e:
            arm.main(argv)
        assert e.value.code == 2


def stage(root):
    result = root / "stage"
    result.mkdir(mode=0o700)
    (result / "bin").mkdir(mode=0o700)
    script = result / "bin/gpu-platform-nri-canary"
    script.write_bytes(
        b"#!/private/build/python\nimport sys\nfrom demo import main\nsys.exit(main())\n"
    )
    script.chmod(0o755)
    (result / "demo.py").write_bytes(b"def main(): return 0\n")
    (result / "demo.py").chmod(0o644)
    info = result / "demo-1.dist-info"
    info.mkdir(mode=0o700)
    record = info / "RECORD"
    rows = []
    for p in (script, result / "demo.py"):
        raw = p.read_bytes()
        rows.append(
            [
                str(p.relative_to(result)),
                "sha256="
                + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("="),
                str(len(raw)),
            ]
        )
    rows.append(["demo-1.dist-info/RECORD", "", ""])
    with record.open("w") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)
    record.chmod(0o644)
    return result


def test_launcher_relocates_without_execution_and_rehashes_exact_record(tmp_path):
    s = stage(tmp_path)
    before = (s / "bin/gpu-platform-nri-canary").read_bytes()
    result = arm.relocate_launchers(s)
    raw = (s / "bin/gpu-platform-nri-canary").read_bytes()
    assert raw == b"#!/usr/local/bin/python\n" + before.split(b"\n", 1)[1]
    assert result == {"gpu-platform-nri-canary": hashlib.sha256(raw).hexdigest()}
    rows = list(csv.reader(io.StringIO((s / "demo-1.dist-info/RECORD").read_text())))
    assert rows[0][1] == "sha256=" + base64.urlsafe_b64encode(
        hashlib.sha256(raw).digest()
    ).decode().rstrip("=") and rows[0][2] == str(len(raw))


@pytest.mark.parametrize(
    "bad", ["hash", "size", "missing", "duplicate", "foreign-path", "nonpython", "symlink"]
)
def test_launcher_rejects_unbound_or_unsafe_data_before_relocation(tmp_path, bad):
    s = stage(tmp_path)
    script = s / "bin/gpu-platform-nri-canary"
    record = s / "demo-1.dist-info/RECORD"
    original = script.read_bytes()
    rows = list(csv.reader(io.StringIO(record.read_text())))
    if bad == "hash":
        rows[0][1] = "sha256=" + "x" * 43
    elif bad == "size":
        rows[0][2] = "1"
    elif bad == "missing":
        rows = rows[1:]
    elif bad == "duplicate":
        rows.insert(0, rows[0][:])
    elif bad == "foreign-path":
        rows[0][0] = "../../../bin/gpu-platform-nri-canary"
    elif bad == "nonpython":
        script.write_bytes(b"#!/bin/sh\nexit 0\n")
    else:
        script.unlink()
        script.symlink_to(s / "demo.py")
    with record.open("w") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)
    with pytest.raises(ValueError):
        arm.relocate_launchers(s)
    if bad not in ("nonpython", "symlink"):
        assert script.read_bytes() == original


@pytest.mark.parametrize("bad", ["symlink-file", "symlink-directory", "hardlink", "fifo"])
def test_layer_rejects_special_or_shared_files(tmp_path, bad):
    s = stage(tmp_path)
    if bad == "symlink-file":
        (s / "other").symlink_to(s / "demo.py")
    elif bad == "symlink-directory":
        (s / "other").symlink_to(s / "bin", target_is_directory=True)
    elif bad == "hardlink":
        os.link(s / "demo.py", s / "other")
    else:
        os.mkfifo(s / "other")
    with pytest.raises(ValueError):
        arm.staged_layer(s)


@pytest.mark.parametrize("bound", ["MAX_FILE", "MAX_STAGE"])
def test_layer_bounds_before_publication(tmp_path, monkeypatch, bound):
    s = stage(tmp_path)
    monkeypatch.setattr(arm, bound, 1)
    with pytest.raises(ValueError):
        arm.staged_layer(s)


def test_private_build_files_are_root_owned_readable_not_writable_by_observer(tmp_path):
    s = stage(tmp_path)
    (s / "demo.py").chmod(0o600)
    layer, _ = arm.staged_layer(s)
    with tarfile.open(fileobj=io.BytesIO(layer)) as archive:
        for m in archive:
            assert m.uid == m.gid == 0 and not m.mode & 0o022
            if m.isdir() or m.name.startswith("usr/local/bin/"):
                assert m.mode == 0o755
            else:
                assert m.mode == 0o644


@pytest.mark.parametrize("zipped", [True, False])
@pytest.mark.parametrize("multi", [True, False])
def test_oci_append_preserves_original_blobs_and_arm_diff_ids(tmp_path, zipped, multi):
    base, reference, *_ = make_archive(tmp_path, architecture="arm64", zipped=zipped, multi=multi)
    original = Path(base).read_bytes()
    s = stage(tmp_path)
    arm.relocate_launchers(s)
    before = json.loads(_archive_tree(base, reference, "arm64")[3])
    destination = tmp_path / "observer.tar"
    v = arm.append_oci(base, reference, s, destination, "observer:local")
    actual = _archive_tree(str(destination), v["reference"], "arm64")
    config = json.loads(actual[3])
    assert config["rootfs"]["diff_ids"][:-1] == before["rootfs"]["diff_ids"]
    assert (
        config["config"]["User"] == "10001:10001"
        and config["config"]["Entrypoint"] == [arm.ENTRYPOINT]
        and config["config"]["Cmd"] is None
    )
    assert (
        not v["target_execution"]
        and not v["cluster_installation"]
        and not v["native_or_accounting_authority"]
    )
    assert Path(base).read_bytes() == original
    assert v["image_tag"] == "docker.io/library/observer:local"
    with tarfile.open(base) as old, tarfile.open(destination) as new:
        for m in old:
            if m.name.startswith("blobs/"):
                assert new.extractfile(m.name).read() == old.extractfile(m).read()
    second = tmp_path / "again.tar"
    arm.append_oci(base, reference, s, second, "observer:local")
    assert second.read_bytes() == destination.read_bytes()


@pytest.mark.parametrize("bad", ["arch", "digest", "tag", "existing", "broken-link"])
def test_invalid_base_or_output_never_adopts_or_overwrites(tmp_path, bad):
    base, reference, *_ = make_archive(tmp_path, architecture="amd64" if bad == "arch" else "arm64")
    s = stage(tmp_path)
    target = tmp_path / "observer.tar"
    tag = "observer:local"
    if bad == "digest":
        reference = reference.rsplit("@", 1)[0] + "@sha256:" + "a" * 64
    if bad == "tag":
        tag = "UPPER/tag:bad"
    if bad == "existing":
        target.write_bytes(b"preserve")
    if bad == "broken-link":
        target.symlink_to(tmp_path / "absent")
    with pytest.raises((ValueError, FileExistsError)):
        arm.append_oci(base, reference, s, target, tag)
    if bad == "existing":
        assert target.read_bytes() == b"preserve"
    if bad == "broken-link":
        assert target.is_symlink()


def test_concurrent_creators_have_one_complete_artifact(tmp_path):
    base, reference, *_ = make_archive(tmp_path, architecture="arm64")
    s = stage(tmp_path)
    target = tmp_path / "observer.tar"

    def run():
        try:
            return arm.append_oci(base, reference, s, target, "observer:local")
        except (ValueError, FileExistsError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(lambda _: run(), range(2)))
    accepted = [v for v in values if v]
    assert len(accepted) == 1
    assert _archive_tree(str(target), accepted[0]["reference"], "arm64")[:2] == (
        accepted[0]["manifest_sha256"],
        accepted[0]["config_sha256"],
    )


@pytest.mark.parametrize("bad", [None, "installed", "layer", "unsafe-data", "duplicate"])
def test_original_wheel_payload_must_match_staging_and_final_layer(tmp_path, bad):
    s = stage(tmp_path)
    wheel = tmp_path / "demo-1-py3-none-any.whl"
    name = "demo.py" if bad != "unsafe-data" else "demo.data/data/payload"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr(name, b"def main(): return 0\n")
        archive.writestr("demo-1.dist-info/RECORD", b"original RECORD, deliberately relocated")
    files = {
        "usr/local/lib/python3.12/site-packages/demo.py": hashlib.sha256(
            (s / "demo.py").read_bytes()
        ).hexdigest()
    }
    if bad == "installed":
        (s / "demo.py").write_bytes(b"tampered")
    if bad == "layer":
        files["usr/local/lib/python3.12/site-packages/demo.py"] = "a" * 64
    if bad:
        with pytest.raises(ValueError):
            arm.verify_wheel_files([wheel, wheel] if bad == "duplicate" else [wheel], s, files)
    else:
        assert arm.verify_wheel_files([wheel], s, files) == {
            "demo.py": hashlib.sha256((s / "demo.py").read_bytes()).hexdigest()
        }


@pytest.mark.parametrize("bad", [None, "partial", "hash", "grant", "missing-provenance"])
def test_readonly_completed_artifact_recovery_never_repairs_or_grants(tmp_path, bad):
    base, reference, *_ = make_archive(tmp_path, architecture="arm64")
    s = stage(tmp_path)
    out = tmp_path / "output"
    out.mkdir(mode=0o700)
    value = arm.append_oci(base, reference, s, out / "observer.tar", "observer:local")
    value.update(
        contract="gpu-platform-nri-arm64-offline-image/v1",
        architecture="arm64",
        registry_push_pull_or_Docker=False,
        security_scan_or_cluster_acceptance=False,
    )
    if bad == "hash":
        value["archive_sha256"] = "a" * 64
    if bad == "grant":
        value["native_or_accounting_authority"] = True
    if bad == "partial":
        (out / "observer.tar").write_bytes(b"partial")
    if bad != "missing-provenance":
        (out / "provenance.json").write_text(json.dumps(value))
        (out / "provenance.json").chmod(0o600)
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    if bad:
        with pytest.raises(ValueError):
            arm.verify_prepared(out)
    else:
        assert arm.verify_prepared(out)["prepared_archive_verified"] is True
    assert before == {p.name: p.read_bytes() for p in out.iterdir()}


def test_cli_missing_or_mixed_prepare_verify_inputs_refuse_before_effects(tmp_path):
    for args in ([], ["--verify", str(tmp_path), "--base", "unused"]):
        with pytest.raises(SystemExit) as e:
            arm.main(args)
        assert e.value.code == 2


@pytest.mark.parametrize("missing", ["append-manifest", "manifest", "layer", "payload"])
def test_missing_extracted_stream_is_explicitly_rejected_without_repair(
    tmp_path, monkeypatch, missing
):
    base, reference, *_ = make_archive(tmp_path, architecture="arm64")
    s = stage(tmp_path)
    out = tmp_path / "output"
    out.mkdir(mode=0o700)
    destination = out / "observer.tar"
    before = {}
    if missing == "append-manifest":
        absent = "blobs/sha256/" + _archive_tree(base, reference, "arm64")[0]
    else:
        value = arm.append_oci(base, reference, s, destination, "observer:local")
        value.update(
            contract="gpu-platform-nri-arm64-offline-image/v1",
            architecture="arm64",
            registry_push_pull_or_Docker=False,
            security_scan_or_cluster_acceptance=False,
        )
        (out / "provenance.json").write_text(json.dumps(value))
        (out / "provenance.json").chmod(0o600)
        absent = (
            "usr/local/lib/python3.12/site-packages/demo.py"
            if missing == "payload"
            else "blobs/sha256/"
            + value["manifest_sha256" if missing == "manifest" else "layer_sha256"]
        )
        before = {p.name: p.read_bytes() for p in out.iterdir()}
    verified = False
    original_verify = arm._archive_tree
    original_extract = tarfile.TarFile.extractfile

    def verify(*args, **kwargs):
        nonlocal verified
        result = original_verify(*args, **kwargs)
        verified = True
        return result

    def extract(archive, member):
        name = member.name if isinstance(member, tarfile.TarInfo) else member
        if verified and name == absent:
            return None
        return original_extract(archive, member)

    monkeypatch.setattr(arm, "_archive_tree", verify)
    monkeypatch.setattr(tarfile.TarFile, "extractfile", extract)
    with pytest.raises(ValueError, match="ARMObserverImageRejected"):
        if missing == "append-manifest":
            arm.append_oci(base, reference, s, destination, "observer:local")
        else:
            arm.verify_prepared(out)
    assert before == {p.name: p.read_bytes() for p in out.iterdir()}
