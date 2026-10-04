"""Mandatory image/program factory and original bootstrap; providers are fixtures."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_provision as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_program import ServingProgram
from test_runtime_cri import class_target

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs


@pytest.mark.parametrize("bad", [False, True])
def test_first_original_custody_requires_typed_cri_and_keeps_full_program_image(
    inputs, tmp_path, bad
):
    target, kwargs, *_ = inputs
    target = class_target(target)
    old = kwargs["program"]
    kwargs["program"] = ServingProgram.prepare(
        target,
        old.draft,
        options_sha256=old.options_sha256,
        runtime_environment=json.loads(old.runtime_environment_json),
    )
    bundle = provision.prepare_bundle(target, **kwargs)
    assert json.loads(Path(bundle.directory, "config.json").read_bytes())["process"][
        "args"
    ] == kwargs["program"].command(bundle.target)
    factory = fixtures.factory_kwargs(bundle, inputs, tmp_path)
    options = CRINativeOptions("/run/containerd/runc/k8s.io", no_new_keyring=True)
    if bad:
        with pytest.raises(provision.ProvisionError):
            provision.create_node(bundle, **factory, cri=options.record())
        assert not factory["journal_directory"].exists()
        return
    node, receipt = provision.create_node(bundle, **factory, cri=options)
    try:
        native = node.handler.native
        assert native.cri == options
        assert native.gpu_spec.program == kwargs["program"]
        assert native.gpu_spec.image == kwargs["image"]
        _, _, restored, _ = bootstrap.load(str(factory["journal_directory"]), receipt)
        assert restored.cri == options
        assert restored.custody_sha256 == native.custody_sha256
        assert restored.gpu_spec.record() == native.gpu_spec.record()
        assert fixtures.fixtures.calls(inputs[-1]) == []
    finally:
        node.handler.authority.close()


def test_legacy_direct_class_program_cannot_be_new_CRI_custody(inputs, tmp_path):
    target, kwargs, *_ = inputs
    target = class_target(target)
    old = kwargs["program"]
    pinned = ServingProgram.prepare(
        target,
        old.draft,
        options_sha256=old.options_sha256,
        runtime_environment=json.loads(old.runtime_environment_json),
    )
    kwargs["program"] = replace(pinned, watchdog_sha256=None)
    bundle = provision.prepare_bundle(target, **kwargs)
    factory = fixtures.factory_kwargs(bundle, inputs, tmp_path)
    key_before = Path(factory["key_file"]).read_bytes()
    with pytest.raises(provision.ProvisionError):
        provision.create_node(
            bundle, **factory, cri=CRINativeOptions("/run/containerd/runc/k8s.io")
        )
    assert not factory["journal_directory"].exists()
    assert Path(factory["key_file"]).read_bytes() == key_before
    assert fixtures.fixtures.calls(inputs[-1]) == []
