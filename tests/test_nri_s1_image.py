"""Offline S1 build context has only pinned deps and four local wheels."""

import json
from hashlib import sha256

import pytest

from scripts import prepare_nri_s1_image as image


def test_context_recipe_is_pinned_and_does_not_bundle_source():
    recipe = (image.ROOT / "deploy/nri-s1/Containerfile").read_text()
    assert "FROM " + image.BASE in recipe
    assert "--require-hashes" in recipe and "--no-deps /tmp/wheels/*.whl" in recipe
    assert "--no-index --find-links=/tmp/deps" in recipe
    assert "COPY deps/ /tmp/deps/" in recipe
    assert "COPY os-debs/" in recipe
    assert image.OS_PATCH_SHA256 in recipe
    assert "dpkg -i /tmp/os-debs/" in recipe
    assert "dpkg --print-architecture" in recipe
    assert "USER 10001:10001" in recipe
    assert "COPY ." not in recipe


def test_stage_exact_os_patch_rejects_tamper_and_wrong_metadata(tmp_path, monkeypatch):
    context = tmp_path / "context"
    source = tmp_path / "source"
    context.mkdir()
    source.mkdir()
    (context / "provenance.json").write_text(json.dumps({"files": {}}))
    package = source / image.OS_PATCH_FILE
    package.write_bytes(b"synthetic package")
    monkeypatch.setattr(image, "OS_PATCH_SIZE", package.stat().st_size)
    monkeypatch.setattr(image, "OS_PATCH_SHA256", sha256(package.read_bytes()).hexdigest())
    monkeypatch.setattr(image, "_deb_fields", lambda path: image.OS_PATCH_FIELDS)
    result = image.stage_os_patch(context, package)
    assert result["offline_os_patch_verified"] is True
    assert result["files"] == {"os-debs/" + image.OS_PATCH_FILE: image.OS_PATCH_SHA256}
    assert image.stage_os_patch(context, context / "os-debs" / image.OS_PATCH_FILE) == result
    package.write_bytes(b"changed")
    with pytest.raises(ValueError, match="S1OSPatchInvalid"):
        image.stage_os_patch(context, package)
    package.write_bytes(b"synthetic package")
    monkeypatch.setattr(image, "_deb_fields", lambda path: ("wrong", "version", "arch"))
    with pytest.raises(ValueError, match="S1OSPatchInvalid"):
        image.stage_os_patch(context, package)


def test_stage_dependency_wheels_requires_exact_names_versions_and_hashes(tmp_path):
    context = tmp_path / "context"
    source = tmp_path / "source"
    context.mkdir()
    source.mkdir()
    wheels = {
        "alpha-1.2.3-py3-none-any.whl": b"alpha wheel",
        "beta-4.5.6-py3-none-any.whl": b"beta wheel",
    }
    requirements = "".join(
        name.split("-", 1)[0]
        + "=="
        + name.split("-")[1]
        + " --hash=sha256:"
        + sha256(raw).hexdigest()
        + "\n"
        for name, raw in wheels.items()
    )
    (context / "requirements.txt").write_text(requirements)
    (context / "provenance.json").write_text(json.dumps({"files": {}}))
    for name, raw in wheels.items():
        (source / name).write_bytes(raw)
    result = image.stage_dependencies(context, source)
    assert result["offline_wheelhouse_verified"] is True
    assert set(result["files"]) == {"deps/" + name for name in wheels}
    assert image.stage_dependencies(context, context / "deps") == result
    (source / "alpha-1.2.3-py3-none-any.whl").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="S1DependencyWheelhouseInvalid"):
        image.stage_dependencies(context, source)


@pytest.mark.parametrize("corruption", [None, "missing_wheel", "local_dependency", "wrong_sbom"])
def test_prepare_context_validates_generated_inventory(tmp_path, monkeypatch, corruption):
    calls = []
    monkeypatch.delenv("UV_CACHE_DIR", raising=False)

    def fake_uv(command, **kwargs):
        calls.append(command)
        assert kwargs["check"] is True
        assert kwargs["env"]["UV_OFFLINE"] == kwargs["env"]["UV_FROZEN"] == "1"
        assert kwargs["env"]["UV_CACHE_DIR"] == str(image.ROOT / ".local/uv-cache")
        if command[1] == "build":
            package = command[command.index("--package") + 1]
            if not (corruption == "missing_wheel" and package == image.PACKAGES[-1]):
                wheel = (
                    tmp_path
                    / next(tmp_path.iterdir()).name
                    / "wheels"
                    / (package.replace("-", "_") + "-0.1.0-py3-none-any.whl")
                )
                wheel.write_bytes(package.encode())
        else:
            target = command[command.index("--output-file") + 1]
            if command[command.index("--format") + 1] == "requirements.txt":
                value = (
                    "-e file:///unsafe"
                    if corruption == "local_dependency"
                    else "grpcio==1.84.0 --hash=sha256:123\n"
                )
            else:
                value = json.dumps(
                    {
                        "bomFormat": "bad" if corruption == "wrong_sbom" else "CycloneDX",
                        "specVersion": "1.5",
                        "components": [],
                    }
                )
            from pathlib import Path

            Path(target).write_text(value)

    monkeypatch.setattr(image.subprocess, "run", fake_uv)
    if corruption is not None:
        with pytest.raises(RuntimeError, match="IncompleteS1BuildContext"):
            image.prepare(uv="/fake/uv", parent=tmp_path)
        return
    context, manifest = image.prepare(uv="/fake/uv", parent=tmp_path)
    assert len(calls) == 6
    assert set(manifest["files"]) == {
        "Containerfile",
        "requirements.txt",
        "lock-dependencies.cdx.json",
        *(
            "wheels/" + package.replace("-", "_") + "-0.1.0-py3-none-any.whl"
            for package in image.PACKAGES
        ),
    }
    assert manifest["lock_sha256"] == image.sha256(image.ROOT / "uv.lock")
    assert manifest["review_only"] is True and manifest["image_digest_verified"] is False
    assert manifest["offline_wheelhouse_verified"] is False
    assert manifest["offline_os_patch_verified"] is False
    assert json.loads((context / "provenance.json").read_text()) == manifest
