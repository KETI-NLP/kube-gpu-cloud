"""Local S1 image inventory is pinned, bounded and explicitly non-authoritative."""

import copy
import hashlib
import json
import subprocess
import sys

import pytest

from scripts import inspect_nri_s1_image as inventory

IMAGE_ID = "sha256:" + "a" * 64
LAYER = "sha256:" + "b" * 64


def fixture(tmp_path):
    context = tmp_path / "context"
    wheels = context / "wheels"
    wheels.mkdir(parents=True)
    (context / "Containerfile").write_bytes(
        (inventory.build.ROOT / "deploy/nri-s1/Containerfile").read_bytes()
    )
    (context / "requirements.txt").write_text(
        "annotated-types==0.8.0 \\\n+    --hash=sha256:" + "0" * 64 + "\n"
    )
    (context / "lock-dependencies.cdx.json").write_text('{"bomFormat":"CycloneDX"}\n')
    for package in inventory.build.PACKAGES:
        (wheels / (package.replace("-", "_") + "-0.1.0-py3-none-any.whl")).write_bytes(b"wheel")
    files = {
        str(path.relative_to(context)): inventory.build.sha256(path)
        for path in sorted(context.rglob("*"))
        if path.is_file()
    }
    provenance = {
        "review_only": True,
        "base": inventory.build.BASE,
        "lock_sha256": inventory.build.sha256(inventory.build.ROOT / "uv.lock"),
        "files": files,
        "sbom_scope": "lock dependency graph, not built OCI layers",
        "image_digest_verified": False,
        "offline_wheelhouse_verified": False,
        "offline_os_patch_verified": False,
    }
    (context / "provenance.json").write_text(json.dumps(provenance))
    info = {
        "Id": IMAGE_ID,
        "Os": "linux",
        "Architecture": "amd64",
        "Config": {"User": "10001:10001", "Entrypoint": ["/usr/local/bin/gpu-platform-nri-canary"]},
        "RootFS": {"Layers": [LAYER]},
        "RepoDigests": [],
    }
    python = [
        {"name": "annotated-types", "version": "0.8.0"},
        *({"name": name, "version": "0.1.0"} for name in inventory.build.PACKAGES),
        {"name": "pip", "version": "25.0.1"},
    ]
    return context, info, python


class FakeDocker:
    def __init__(self, info, python):
        self.info = info
        self.python = python
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append(args)
        if args[:3] == ["docker", "image", "inspect"]:
            result = json.dumps(self.info)
        elif "/usr/bin/dpkg-query" in args:
            result = "ii \tdpkg\t1.0\tamd64\nii \tbase-files\t12.4\tamd64\n"
        else:
            result = json.dumps(self.python)
        return subprocess.CompletedProcess(args, 0, result, "")


def test_local_inventory_pins_context_id_and_no_network_or_mount(tmp_path):
    context, info, python = fixture(tmp_path)
    docker = FakeDocker(info, python)
    report = inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=docker)
    assert report["os_package_count"] == 2
    assert report["python_package_count"] == len(inventory.build.PACKAGES) + 2
    assert report["repo_digests_recorded"] == []
    assert report["image_built_from_context_proven"] is False
    assert report["registry_pull_verified"] is False
    assert report["install_authorized"] is False
    assert len(docker.calls) == 3
    for call in docker.calls[1:]:
        assert call[: len(inventory.DOCKER_RUN)] == list(inventory.DOCKER_RUN)
        assert IMAGE_ID in call
        assert "--volume" not in call and "-v" not in call
    assert report == inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=docker)


def test_cli_writes_private_full_package_report_without_stdout_package_list(
    tmp_path, monkeypatch, capsys
):
    output = tmp_path / "packages.json"
    report = {
        "image_id": IMAGE_ID,
        "os_packages": [{"name": "base-files", "version": "12"}],
        "python_packages": [{"name": "gpu-platform-agent", "version": "0.1.0"}],
    }
    monkeypatch.setattr(inventory, "inspect", lambda *_: report.copy())
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "inspect",
            "--context",
            "unused",
            "--image",
            "unused",
            "--expected-image-id",
            IMAGE_ID,
            "--packages-output",
            str(output),
        ],
    )
    inventory.main()
    printed = json.loads(capsys.readouterr().out)
    assert "os_packages" not in printed and "python_packages" not in printed
    assert json.loads(output.read_text()) == report
    assert printed["packages_output_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert output.stat().st_mode & 0o077 == 0
    with pytest.raises(FileExistsError):
        inventory.main()


@pytest.mark.parametrize(
    "change, reason",
    [
        ("id", "S1ImageIdentityMismatch"),
        ("user", "S1ImageIdentityMismatch"),
        ("entrypoint", "S1ImageIdentityMismatch"),
        ("layer", "S1ImageIdentityMismatch"),
        ("pin", "S1ImageDependencyPinMismatch"),
        ("extra", "S1ImageDependencyPinMismatch"),
        ("duplicate", "S1ImagePythonInventoryInvalid"),
    ],
)
def test_image_or_python_inventory_tamper_fails_closed(tmp_path, change, reason):
    context, info, python = fixture(tmp_path)
    if change == "id":
        info["Id"] = "sha256:" + "c" * 64
    elif change == "user":
        info["Config"]["User"] = "0:0"
    elif change == "entrypoint":
        info["Config"]["Entrypoint"] = ["/bin/sh"]
    elif change == "layer":
        info["RootFS"]["Layers"] = []
    elif change == "pin":
        python[0]["version"] = "0.7.0"
    elif change == "extra":
        python.append({"name": "unreviewed", "version": "1.0"})
    else:
        python.append(copy.deepcopy(python[0]))
    with pytest.raises(ValueError, match=reason):
        inventory.inspect(
            context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=FakeDocker(info, python)
        )


def test_context_hash_tamper_fails_before_docker(tmp_path):
    context, info, python = fixture(tmp_path)
    (context / "requirements.txt").write_text("changed")
    docker = FakeDocker(info, python)
    with pytest.raises(ValueError, match="S1ImageBuildContextMismatch"):
        inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=docker)
    assert docker.calls == []


def test_staged_os_patch_requires_installed_version(tmp_path, monkeypatch):
    context, info, python = fixture(tmp_path)
    source = tmp_path / "source"
    source.mkdir()
    package = source / inventory.build.OS_PATCH_FILE
    package.write_bytes(b"synthetic patch")
    monkeypatch.setattr(inventory.build, "OS_PATCH_SIZE", package.stat().st_size)
    monkeypatch.setattr(
        inventory.build,
        "OS_PATCH_SHA256",
        inventory.build.sha256(package),
    )
    monkeypatch.setattr(
        inventory.build, "_deb_fields", lambda path: inventory.build.OS_PATCH_FIELDS
    )
    inventory.build.stage_os_patch(context, package)

    class PatchedDocker(FakeDocker):
        os_version = inventory.build.OS_PATCH_FIELDS[1]

        def __call__(self, args, **kwargs):
            result = super().__call__(args, **kwargs)
            if "/usr/bin/dpkg-query" in args:
                result = subprocess.CompletedProcess(
                    args,
                    0,
                    result.stdout + f"ii \tlibpcre2-8-0\t{self.os_version}\tamd64\n",
                    "",
                )
            return result

    docker = PatchedDocker(info, python)
    assert (
        inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=docker)[
            "offline_os_patch_verified"
        ]
        is True
    )
    docker.os_version = "10.42-1"
    with pytest.raises(ValueError, match="S1ImageOSPatchMismatch"):
        inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=docker)


def test_uninstalled_os_package_fails_closed(tmp_path):
    context, info, python = fixture(tmp_path)

    class BadOS(FakeDocker):
        def __call__(self, args, **kwargs):
            result = super().__call__(args, **kwargs)
            if "/usr/bin/dpkg-query" in args:
                return subprocess.CompletedProcess(args, 0, "rc \tdpkg\t1.0\tamd64\n", "")
            return result

    with pytest.raises(ValueError, match="S1ImageOSInventoryInvalid"):
        inventory.inspect(context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=BadOS(info, python))


def test_failed_docker_command_and_unpinned_ref_are_rejected(tmp_path):
    context, info, python = fixture(tmp_path)

    class Failed(FakeDocker):
        def __call__(self, args, **kwargs):
            return subprocess.CompletedProcess(args, 1, "", "sensitive error")

    with pytest.raises(ValueError, match="S1ImageInventoryCommandFailed"):
        inventory.inspect(
            context, "gpu-platform-nri-s1:test", IMAGE_ID, runner=Failed(info, python)
        )
    with pytest.raises(ValueError, match="S1ImageIDRequired"):
        inventory.inspect(context, "--bad", IMAGE_ID, runner=Failed(info, python))
