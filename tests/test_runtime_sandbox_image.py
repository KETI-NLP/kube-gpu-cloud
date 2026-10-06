"""Real archive/config/tree bytes and Go peer; positive store/kernel rights TEST."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_image as images
import test_runtime_sandbox_cni as cni_f
import test_runtime_sandbox_oci_transport as transport_f
import test_runtime_sandbox_original_oci as original_f
from gpu_platform_agent import runtime_image
from gpu_platform_agent.runtime_sandbox_image import (
    PROFILE,
    SandboxImageApproval,
    SandboxImageError,
)
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApprovalError

target = transport_f.target
elf = original_f.elf
setup = original_f.setup
binding = cni_f.binding
producer_binary = transport_f.producer_binary


def approved(tmp_path, *, multi=False, architecture="amd64"):
    def mutate(manifest, config, _bodies, add):
        config["config"] = {"Entrypoint": ["/command"], "Env": ["PATH=/usr/bin:/bin"]}
        # Valid NONcanonical original blob, not JSON reserialization.
        manifest["config"] = add(json.dumps(config, indent=2).encode(), images.CONFIG)

    path, reference, _, _, _ = images.make_archive(
        tmp_path, mutate=mutate, multi=multi, architecture=architecture
    )
    return SandboxImageApproval.from_archive(path, reference, architecture)


def frame(p):
    return {
        "profile": PROFILE,
        "architecture": p.architecture,
        "target_digest": p.reference.rsplit("@", 1)[1],
        "config_digest": "sha256:" + p.config_sha256,
    }


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
def test_same_verified_archive_supplies_original_config_without_second_claim(
    tmp_path, architecture, multi
):
    p = approved(tmp_path, multi=multi, architecture=architecture)
    raw = runtime_image.archive_config(p.archive, p.reference, architecture)
    assert p.config == raw and b"\n" in raw
    assert hashlib.sha256(raw).hexdigest() == p.config_sha256
    assert runtime_image.archive_tree(p.archive, p.reference, architecture) == (
        p.manifest_sha256,
        p.config_sha256,
        p.tree_sha256,
    )
    assert p.original(frame(p)) is None
    if multi:
        assert frame(p)["target_digest"] != "sha256:" + p.manifest_sha256
    assert "Entrypoint" not in repr(p)


@pytest.mark.parametrize(
    "bad", ["field", "profile", "architecture", "manifest", "config", "type", "missing"]
)
def test_original_image_never_adopts_foreign_root_config_or_architecture(tmp_path, bad):
    p = approved(tmp_path, multi=True)
    value = frame(p)
    changes = {
        "field": {"authority": True},
        "profile": {"profile": "foreign"},
        "architecture": {"architecture": "arm64"},
        "manifest": {"target_digest": "sha256:" + p.manifest_sha256},
        "config": {"config_digest": "sha256:" + "b" * 64},
        "type": {"config_digest": None},
        "missing": {},
    }
    value |= changes[bad]
    if bad == "missing":
        del value["profile"]
    with pytest.raises(SandboxImageError):
        p.original(value)


@pytest.mark.parametrize("bad", ["inode", "bytes", "mode", "owner", "rebase"])
def test_archive_current_pin_and_declaration_cannot_rebase(tmp_path, bad):
    p = approved(tmp_path)
    path = Path(p.archive)
    if bad == "inode":
        path.rename(path.with_name("retained.tar"))
        path.write_bytes(path.with_name("retained.tar").read_bytes())
    elif bad == "bytes":
        path.write_bytes(path.read_bytes() + b"\0")
    elif bad == "mode":
        path.chmod(0o644)
    elif bad == "owner":
        object.__setattr__(p, "_pid", p._pid + 1)
    else:
        object.__setattr__(p, "reference", "foreign@sha256:" + "a" * 64)
    with pytest.raises(SandboxImageError):
        p.current()


def test_unverified_root_reference_or_archive_cannot_construct_approval(tmp_path):
    p = approved(tmp_path)
    with pytest.raises(SandboxImageError):
        replace(p, reference="foreign@sha256:" + "a" * 64)
    Path(p.archive).write_bytes(b"not an OCI archive")
    with pytest.raises(SandboxImageError):
        SandboxImageApproval.from_archive(p.archive, p.reference, p.architecture)


def test_same_archive_declaration_checked_before_launch_no_config_reencoding(setup, tmp_path):
    image = approved(tmp_path)
    p = original_f.policy(setup, image_config=image.config, image_approval=image)
    p.bind_original_image(frame(image))
    with pytest.raises(SandboxOCIApprovalError):
        original_f.policy(setup).bind_original_image(frame(image))
    with pytest.raises(SandboxOCIApprovalError):
        original_f.policy(setup, image_approval=image)  # Different raw config bytes.
    values = dict(
        image_config=image.config,
        network_namespace=p.network_namespace,
        cpu_milli=p.cpu_milli,
        memory_bytes=p.memory_bytes,
        deadline_anchor_sha256="f" * 64,
        archive=image.archive,
        reference=image.reference,
    )
    p.declared(original_f.original(setup), **values)
    with pytest.raises(SandboxOCIApprovalError):
        p.declared(original_f.original(setup), **(values | {"archive": "foreign"}))
    with pytest.raises(SandboxOCIApprovalError):
        p.declared(original_f.original(setup), **(values | {"reference": "foreign"}))


def test_actual_Go_store_image_metadata_same_CNI_archive_and_worker_replay(
    setup, binding, tmp_path, producer_binary
):
    cni, path, _, r = binding
    image = approved(tmp_path, multi=True)
    p = original_f.policy(
        setup, image_config=image.config, image_approval=image, network_namespace=cni
    )
    metadata = {
        "Version": "v1",
        "Metadata": {
            "ID": r["container_id"],
            "NetNSPath": str(path),
            "Config": {
                "metadata": {
                    "name": r["pod_name"],
                    "namespace": r["pod_namespace"],
                    "uid": r["pod_uid"],
                }
            },
        },
    }
    descriptor = {"digest": frame(image)["target_digest"], "mediaType": images.INDEX, "size": 100}
    with transport_f.transport(setup, producer_binary, producer=p) as (plan, _, proc, q, _, _):
        q |= dict(
            installed="true",
            original_store="true",
            original_image="true",
            image=json.dumps(json.loads(image.config)),
            network=str(path),
            metadata=json.dumps(metadata),
            image_target=json.dumps(descriptor),
            config_digest=frame(image)["config_digest"],
        )
        first = transport_f.command(proc, **q)
        assert first == {
            "rejected": False,
            "spec_sha256": hashlib.sha256(plan.original_bytes).hexdigest(),
        }
        with ThreadPoolExecutor(max_workers=8) as pool:
            replays = list(
                pool.map(
                    lambda _: plan.original_oci(
                        q["cid"], json.loads(plan.original_network), frame(image)
                    ),
                    range(32),
                )
            )
        assert all(v["spec_sha256"] == first["spec_sha256"] for v in replays)
        assert transport_f.command(proc, **q) == first
        assert plan.preparation.graph.receipt is None and not plan.attempted
        foreign = descriptor | {"digest": "sha256:" + "a" * 64}
        assert transport_f.command(proc, **(q | {"image_target": json.dumps(foreign)})) == {
            "rejected": True
        }
        assert transport_f.command(proc, **(q | {"config_digest": "sha256:" + "b" * 64})) == {
            "rejected": True
        }
        Path(image.archive).chmod(0o644)
        assert transport_f.command(proc, **q) == {"rejected": True}
