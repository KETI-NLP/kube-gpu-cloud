"""Offline S1 build context has only pinned deps and four local wheels."""

import json

import pytest

from scripts import prepare_nri_s1_image as image


def test_context_recipe_is_pinned_and_does_not_bundle_source():
    recipe = (image.ROOT / "deploy/nri-s1/Containerfile").read_text()
    assert "FROM " + image.BASE in recipe
    assert "--require-hashes" in recipe and "--no-deps /tmp/wheels/*.whl" in recipe
    assert "USER 10001:10001" in recipe
    assert "COPY ." not in recipe


@pytest.mark.parametrize("corruption", [None, "missing_wheel", "local_dependency", "wrong_sbom"])
def test_prepare_context_validates_generated_inventory(tmp_path, monkeypatch, corruption):
    calls = []

    def fake_uv(command, **kwargs):
        calls.append(command)
        assert kwargs["check"] is True
        assert kwargs["env"]["UV_OFFLINE"] == kwargs["env"]["UV_FROZEN"] == "1"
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
    assert json.loads((context / "provenance.json").read_text()) == manifest
