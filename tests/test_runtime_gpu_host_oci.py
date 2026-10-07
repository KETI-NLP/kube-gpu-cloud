"""Original received OCI, first typed custody/head; host/OS/GPU TEST ports only.

No actual GPU, launch/fence, physical return or central settlement acceptance.
"""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path

import pytest
import test_runtime_gpu_host_head as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_allocation_head import AllocationHeadError
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup
ready = f.ready
declared = f.declared


def create(r):
    return f.f.create(r)


def path(r):
    return Path(r["options"]["directory"], "config.json")


def first(r):
    r["options"].pop("expected_spec_sha256")
    return path(r).read_bytes()


def test_received_OCI_hash_before_original_first_claim_without_precomputed_hash(declared):
    r = declared
    raw = first(r)
    original = dict(r["factory"])
    node, receipt, _ = create(r)
    final = node.handler.native.target
    assert final.spec_sha256 == hashlib.sha256(raw).hexdigest()
    assert path(r).read_bytes() == raw
    assert node.handler.head_reader is r["config"].head_reader
    assert node.handler.head_reader.target_sha256 == final.sha256
    body = bootstrap.load(str(node.handler.authority.journal.directory), receipt)[0]
    assert body["target"]["spec_sha256"] == final.spec_sha256
    assert body["source_policy"] == bootstrap.source_policy(r["config"].head_reader)
    assert r["factory"] == original and not r["wire"].calls
    assert node.handler.authority.journal.state()["sequence"] == 0
    with pytest.raises(AllocationHeadError):
        node.handler.head_reader.inspect(final)
    with pytest.raises(provision.ProvisionError):
        create(r)  # Observing bytes never permits first claim reacquisition.


@pytest.mark.parametrize("value", ["f" * 64, True, False, 0, b"a" * 64])
def test_explicit_expected_hash_never_falls_back_to_observed_hash(declared, value):
    r = declared
    raw = path(r).read_bytes()
    r["options"]["expected_spec_sha256"] = value
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert not r["config"].attempted and path(r).read_bytes() == raw
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


@pytest.mark.parametrize("change", ["legacy", "callback-lease", "string-managed", "int-managed"])
def test_observed_hash_requires_managed_exact_original_lease_before_hardening(declared, change):
    r = declared
    raw = first(r)
    options = dict(r["options"])
    if change == "legacy":
        options["gpu_managed"] = False
    elif change == "callback-lease":
        options["creation_lease"] = lambda _t: nullcontext()
    else:
        options["gpu_managed"] = 1 if change == "int-managed" else "true"
    with pytest.raises(provision.ProvisionError):
        handoff.handoff_bundle(r["target"], **options)
    assert path(r).read_bytes() == raw and not r["config"].attempted


@pytest.mark.parametrize(
    "change", ["command", "capability", "mount", "netns", "device", "root", "seccomp"]
)
def test_observing_incoming_hash_does_not_approve_OCI_privileges_or_program(declared, change):
    r = declared
    raw = first(r)
    body = json.loads(raw)
    if change == "command":
        body["process"]["args"] = ["/bin/sh"]
    elif change == "capability":
        body["process"]["capabilities"]["effective"] = ["CAP_SYS_ADMIN"]
    elif change == "mount":
        body["mounts"].append(
            dict(destination="/host", type="bind", source="/", options=["rbind", "rw"])
        )
    elif change == "netns":
        next(n for n in body["linux"]["namespaces"] if n["type"] == "network")["path"] = (
            "/TEST/foreign/netns"
        )
    elif change == "device":
        body["linux"]["resources"]["devices"].append(dict(allow=True, access="rwm"))
    elif change == "root":
        body["root"]["readonly"] = False
    else:
        body["linux"].pop("seccomp")
    altered = canonical(body)
    path(r).write_bytes(altered)  # TEST incoming bytes only, never product edit/OCI rewrite.
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert path(r).read_bytes() == altered and not r["config"].attempted
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


def test_replaced_OCI_during_approval_keeps_original_attempt_unconsumed(declared, monkeypatch):
    r = declared
    raw = first(r)
    original = handoff.GPUSpec.prepare
    changed = []

    def replace_file(*args, **kwargs):
        approval = original(*args, **kwargs)
        old = path(r).with_name("config.original-TEST-retained")
        path(r).rename(old)
        path(r).write_bytes(raw)
        path(r).chmod(0o600)
        changed.append(old)
        return approval

    monkeypatch.setattr(handoff.GPUSpec, "prepare", replace_file)
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert changed and changed[0].read_bytes() == path(r).read_bytes() == raw
    assert not r["config"].attempted
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


def test_two_observed_first_factories_keep_one_original_head_claim(declared):
    r = declared
    raw = first(r)

    def attempt():
        try:
            return create(r)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(v is not None for v in results) == 1
    assert len(r["s"]["nodes"]) == 1 and path(r).read_bytes() == raw
    assert r["config"].head_reader is r["s"]["nodes"][0].handler.head_reader


def test_claim_reply_loss_after_observed_hash_retains_original_bytes_and_reader(
    declared, monkeypatch
):
    r = declared
    raw = first(r)
    claim = provision.claim_custody

    def lost(*args, **kwargs):
        claim(*args, **kwargs)
        raise OSError("TEST original claim reply lost")

    monkeypatch.setattr(provision, "claim_custody", lost)
    with pytest.raises(provision.ProvisionError):
        create(r)
    retained = Path(r["options"]["directory"], "initial-custody.json").read_bytes()
    reader = r["config"].head_reader
    with pytest.raises(provision.ProvisionError):
        create(r)
    assert Path(r["options"]["directory"], "initial-custody.json").read_bytes() == retained
    assert path(r).read_bytes() == raw and r["config"].head_reader is reader
