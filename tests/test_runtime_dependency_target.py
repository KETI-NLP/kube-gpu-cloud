"""Target metadata/compatibility only, never native GPU or execution authority."""

import json
import os

import pytest
import test_runtime_kubelet_artifacts as elf_f
import test_runtime_pilot_inputs as prepare_f
import test_runtime_pilot_install as install_f
import test_runtime_whole_artifacts as whole
from gpu_platform_evidence import canonical

from scripts import install_runtime_pilot_inputs as module


def manifest(filename):
    return dict(
        contract="gpu-platform-dependency-wheel-set/v1",
        packages={"fixture": dict(version="1.0", filename=filename, sha256="a" * 64)},
    )


@pytest.mark.parametrize(
    "architecture,filename,floor",
    [
        ("amd64", "fixture-1.0-py3-none-any.whl", (2, 0)),
        ("arm64", "fixture-1.0-py2.py3-none-any.whl", (2, 0)),
        ("arm64", "fixture-1.0-py310-none-any.whl", (2, 0)),
        ("amd64", "fixture-1.0-cp312-none-any.whl", (2, 0)),
        ("amd64", "fixture-1.0-cp312-cp312-manylinux_2_17_x86_64.whl", (2, 17)),
        ("arm64", "fixture-1.0-cp312-cp312-manylinux2014_aarch64.whl", (2, 17)),
        ("arm64", "fixture-1.0-cp311-abi3-manylinux_2_34_aarch64.whl", (2, 34)),
        (
            "arm64",
            "fixture-1.0-cp310-abi3-manylinux2014_aarch64.manylinux_2_17_aarch64.whl",
            (2, 17),
        ),
        ("amd64", "fixture-1.0-cp312-cp312-manylinux2010_x86_64.whl", (2, 12)),
        ("amd64", "fixture-1.0-cp312-cp312-manylinux1_x86_64.whl", (2, 5)),
        ("arm64", "fixture-1.0-cp312-cp312-manylinux_2_40_aarch64.whl", (2, 40)),
    ],
)
def test_cp312_linux_target_and_minimum_glibc_not_development_host_tags(
    architecture, filename, floor
):
    assert module.dependency_target(manifest(filename), architecture) == floor


@pytest.mark.parametrize(
    "filename",
    [
        "fixture-1.0-cp312-cp312-manylinux2014_x86_64.whl",
        "fixture-1.0-cp311-cp311-manylinux2014_aarch64.whl",
        "fixture-1.0-cp313-abi3-manylinux2014_aarch64.whl",
        "fixture-1.0-cp312-cp312t-manylinux2014_aarch64.whl",
        "fixture-1.0-pp312-pypy312_pp73-manylinux2014_aarch64.whl",
        "fixture-1.0-cp312-cp312-musllinux_1_2_aarch64.whl",
        "fixture-1.0-cp312-cp312-linux_aarch64.whl",
        "fixture-1.0-cp312-cp312-macosx_11_0_arm64.whl",
        "fixture-1.0-cp312-cp312-win_arm64.whl",
        "fixture-1.0-cp312-cp312-manylinux2010_aarch64.whl",
        "fixture-1.0-py2-none-any.whl",
        "fixture-1.0-py313-none-any.whl",
        "fixture-1.0-py3-cp312-any.whl",
        "fixture-1.0-cp312-cp312-any.whl",
        "../fixture-1.0-py3-none-any.whl",
        "fixture.whl",
    ],
)
def test_foreign_cpu_python_abi_or_undeclared_libc_never_accepted_as_arm64(filename):
    with pytest.raises(module.InstallationError):
        module.dependency_target(manifest(filename), "arm64")


@pytest.mark.parametrize("bad", ["contract", "empty", "hash", "version", "extra", "filename-type"])
def test_target_metadata_closed_original_shape(bad):
    value = manifest("fixture-1.0-py3-none-any.whl")
    if bad == "contract":
        value["contract"] += "foreign"
    elif bad == "empty":
        value["packages"] = {}
    elif bad == "hash":
        value["packages"]["fixture"]["sha256"] = True
    elif bad == "version":
        value["packages"]["fixture"]["version"] = True
    elif bad == "extra":
        value["packages"]["fixture"]["authority"] = True
    else:
        value["packages"]["fixture"]["filename"] = True
    with pytest.raises(module.InstallationError):
        module.dependency_target(value, "arm64")


def test_compressed_tags_choose_compatible_floor_and_all_packages_need_it():
    value = manifest("fixture-1.0-cp312-cp312-manylinux_2_40_aarch64.manylinux2014_aarch64.whl")
    assert module.dependency_target(value, "arm64") == (2, 17)
    value["packages"]["other"] = manifest("other-1.0-cp311-abi3-manylinux_2_34_aarch64.whl")[
        "packages"
    ]["fixture"]
    assert module.dependency_target(value, "arm64") == (2, 34)


@pytest.mark.parametrize(
    "libc,version", [("glibc", "2.33"), ("musl", "1.2.5"), ("", ""), ("glibc", "unknown")]
)
def test_native_host_libc_below_target_or_unknown_rejected_before_staging(
    monkeypatch, libc, version
):
    value = dict(
        contract=module.WHOLE_FRONTEND_PROFILE,
        architecture="arm64",
        dependency_wheel_manifest=manifest("fixture-1.0-cp311-abi3-manylinux_2_34_aarch64.whl"),
    )
    monkeypatch.setattr(module.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(module.platform, "libc_ver", lambda: (libc, version))
    with pytest.raises(module.InstallationError):
        module.host_manifest_compatible(value)


def test_native_current_host_minimum_and_legacy_no_new_target_requirement(monkeypatch):
    monkeypatch.setattr(module.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(module.platform, "libc_ver", lambda: ("glibc", "2.39"))
    value = dict(
        contract=module.WHOLE_FRONTEND_PROFILE,
        architecture="arm64",
        dependency_wheel_manifest=manifest("fixture-1.0-cp311-abi3-manylinux_2_34_aarch64.whl"),
    )
    module.host_manifest_compatible(value)
    monkeypatch.setattr(module.platform, "libc_ver", lambda: pytest.fail("legacy libc read"))
    module.host_manifest_compatible(dict(contract=module.FRONTEND_PROFILE, architecture="arm64"))


@pytest.fixture
def source(tmp_path):
    return whole.source.__wrapped__(tmp_path)


def test_wrong_target_wheel_rejected_before_capsule_output(source):
    dep = source["dep"]
    name = "fixturedep-1.0-cp312-cp312-manylinux2014_aarch64.whl"
    target = dep.with_name(name)
    dep.rename(target)
    with pytest.raises(prepare_f.module.InputCapsuleError):
        prepare_f.build(source)
    assert not source["kwargs"]["output_dir"].exists()


@pytest.mark.parametrize("bad", ["foreign-cpu", "script", "truncated"])
def test_wrong_target_installer_executable_rejected_before_capsule_output(source, bad):
    raw = {
        "foreign-cpu": elf_f.elf("arm64"),
        "script": b"#!/bin/sh\nexit 0\n",
        "truncated": elf_f.elf("amd64")[:32],
    }[bad]
    source["kwargs"]["uv_binary"].write_bytes(raw)
    with pytest.raises(prepare_f.module.InputCapsuleError):
        prepare_f.build(source)
    assert not source["kwargs"]["output_dir"].exists()


@pytest.mark.parametrize("bad", ["foreign-cpu", "script", "truncated"])
def test_forged_installer_executable_cannot_consume_install_leaf(source, tmp_path, bad):
    result = prepare_f.build(source)
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )

    def mutate(entries):
        binary = next(e for e in entries if e[0].name == "bin/uv")
        raw = {
            "foreign-cpu": elf_f.elf("arm64"),
            "script": b"#!/bin/sh\nexit 0\n",
            "truncated": elf_f.elf("amd64")[:32],
        }[bad]
        binary[1] = raw
        binary[0].size = len(raw)
        row = next(e for e in entries if e[0].name == "manifest.json")
        body = json.loads(row[1])
        body["files"]["bin/uv"]["sha256"] = elf_f.sha(raw)
        body["files"]["bin/uv"]["bytes"] = len(raw)
        row[1] = canonical(body)

    install_f.rewrite(fixture, mutate)
    with pytest.raises(module.InstallationError):
        install_f.install(fixture)
    assert not fixture["destination"].exists()


@pytest.mark.parametrize("bad", ["cpu", "abi", "filename", "digest", "missing", "extra"])
def test_forged_dependency_target_or_unbound_manifest_cannot_consume_leaf(source, tmp_path, bad):
    result = prepare_f.build(source)
    fixture = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )

    def mutate(entries):
        row = next(e for e in entries if e[0].name == "manifest.json")
        body = json.loads(row[1])
        packages = body["dependency_wheel_manifest"]["packages"]
        item = next(iter(packages.values()))
        if bad == "cpu":
            item["filename"] = "fixturedep-1.0-cp312-cp312-manylinux2014_aarch64.whl"
        elif bad == "abi":
            item["filename"] = "fixturedep-1.0-cp311-cp311-manylinux2014_x86_64.whl"
        elif bad == "filename":
            item["filename"] = "foreign-1.0-py3-none-any.whl"
        elif bad == "digest":
            item["sha256"] = "0" * 64
        elif bad == "missing":
            body["dependency_wheel_manifest"]["packages"] = {}
        else:
            packages["extra"] = dict(
                version="1.0", filename="extra-1.0-py3-none-any.whl", sha256="0" * 64
            )
        row[1] = canonical(body)

    install_f.rewrite(fixture, mutate)
    with pytest.raises(module.InstallationError):
        install_f.install(fixture)
    assert not fixture["destination"].exists()


def test_native_libc_failure_does_not_consume_host_install_leaf(source, tmp_path, monkeypatch):
    result = prepare_f.build(source)
    leaf = tmp_path / "host-leaf"
    original_uid = os.geteuid()
    uid_calls, reviews = [], []

    def installer_uid():
        uid_calls.append(True)
        return 0 if len(uid_calls) == 1 else original_uid  # Explicit TEST operator gate only.

    def incompatible(value):
        reviews.append(value)
        raise module.InstallationError()

    monkeypatch.setattr(module.os, "geteuid", installer_uid)
    monkeypatch.setattr(module, "installation_prefix", lambda _: leaf)
    monkeypatch.setattr(module, "host_manifest_compatible", incompatible)
    with pytest.raises(module.InstallationError):
        module.install_files(
            source["kwargs"]["output_dir"] / "inputs.tar", result["capsule_sha256"]
        )
    assert not leaf.exists()
    assert len(reviews) == 1 and reviews[0]["contract"] == module.WHOLE_FRONTEND_PROFILE
