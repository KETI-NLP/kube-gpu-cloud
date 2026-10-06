"""Real archive/peer/ELF/signed history; Pod/store/native/OS rights are TEST."""

import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_image as images
import test_runtime_sandbox_cni as cni_f
import test_runtime_sandbox_oci_transport as transport_f
import test_runtime_sandbox_original_oci as original_f
import test_runtime_sandbox_provision as provision_f
from gpu_platform_agent import runtime_daemon_enrollment as enrollment
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_sandbox_execution import (
    SandboxExecutionError,
    SandboxSpec,
    prepare,
    sandbox_program,
)
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.runtime_sandbox_inputs import capture
from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApprovalError
from gpu_platform_agent.runtime_sandbox_user import SandboxUserError, SandboxUserPolicy
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_evidence import canonical

target = transport_f.target
elf = original_f.elf
setup = original_f.setup
binding = cni_f.binding
producer_binary = transport_f.producer_binary
cri_elf = provision_f.elf


@pytest.fixture
def provision_setup(target, tmp_path, cri_elf, monkeypatch):
    yield from provision_f.setup.__wrapped__(target, tmp_path, cri_elf, monkeypatch)


def approved(tmp_path, image_user="65535:65535"):
    def mutate(manifest, config, _bodies, add):
        config["config"] = {
            "Entrypoint": ["/command"],
            "Env": ["PATH=/usr/bin:/bin"],
            "User": image_user,
        }
        manifest["config"] = add(canonical(config), images.CONFIG)

    path, reference, *_ = images.make_archive(tmp_path, mutate=mutate)
    return SandboxImageApproval.from_archive(path, reference, "amd64")


def user(s, **changes):
    return SandboxUserPolicy(
        **(
            dict(
                member_sha256=s["original"].target.sha256,
                image_user="65535:65535",
                run_as_user=10001,
                run_as_group=10001,
                supplemental_groups=(10001,),
            )
            | changes
        )
    )


def frame(p):
    value = p.record()
    del value["member_sha256"]
    return value


@pytest.mark.parametrize(
    "values",
    [
        dict(run_as_user=None, run_as_group=None),
        dict(run_as_user=0, run_as_group=0),
        dict(run_as_user=2147483647, run_as_group=2147483647),
        dict(image_user="unused-named-image-user"),
    ],
)
def test_explicit_numeric_override_or_pair_has_no_host_name_lookup(setup, values):
    p = user(setup, **values)
    assert SandboxUserPolicy.from_record(p.record()) == p
    assert p.original(frame(p)) is None
    result = p.process()
    assert all(type(result[k]) is int for k in ["uid", "gid"])
    assert len(set(result["additionalGids"])) == len(result["additionalGids"])
    assert "image_user" not in repr(p)


@pytest.mark.parametrize(
    "values",
    [
        dict(run_as_user=True),
        dict(run_as_user=-1),
        dict(run_as_user=2147483648),
        dict(run_as_group=True),
        dict(run_as_group=None),
        dict(run_as_user=None),
        dict(supplemental_groups=[10001]),
        dict(supplemental_groups=(True,)),
        dict(supplemental_groups=(-1,)),
        dict(supplemental_groups=(2147483648,)),
        dict(supplemental_groups=(1, 1)),
        dict(supplemental_groups=tuple(range(33))),
        dict(image_user="name", run_as_user=None, run_as_group=None),
        dict(image_user="65535", run_as_user=None, run_as_group=None),
        dict(image_user="01:2", run_as_user=None, run_as_group=None),
        dict(image_user="2147483648:0", run_as_user=None, run_as_group=None),
        dict(image_user="user\0"),
        dict(member_sha256="foreign"),
    ],
)
def test_rejects_boolean_range_names_ambiguous_lookup_or_partial_override(setup, values):
    with pytest.raises(SandboxUserError):
        user(setup, **values)


@pytest.mark.parametrize(
    "bad", ["extra", "profile", "user", "group", "image", "bool", "null", "groups"]
)
def test_closed_original_user_never_adopts_changed_metadata(setup, bad):
    p = user(setup)
    changes = {
        "extra": {"authority": True},
        "profile": {"profile": "foreign"},
        "user": {"run_as_user": 0},
        "group": {"run_as_group": 0},
        "image": {"image_user": "0:0"},
        "bool": {"run_as_user": True},
        "null": {"run_as_user": None},
        "groups": {"supplemental_groups": [0]},
    }
    with pytest.raises(SandboxUserError):
        p.original(frame(p) | changes[bad])


def test_legacy_root_bytes_and_approved_nonroot_are_separate(setup, tmp_path):
    s = setup
    legacy = original_f.policy(s, deadline_parent=False, deadline_naming="receipt-v1")
    assert (
        legacy._render(s["original"].target, s["target"].container_id, s["target"].receipt_sha256)
        == s["inputs"]["raw_spec"]
    )
    assert "user_policy" not in s["policy"].record()
    assert SandboxSpec.from_record(s["policy"].record()) == s["policy"]
    image = approved(tmp_path)
    up = user(s)
    with pytest.raises(SandboxOCIApprovalError):
        original_f.policy(s, image_config=image.config, user_policy=up)  # Unverified image.
    with pytest.raises(SandboxOCIApprovalError):
        legacy.bind_original_user(frame(up))
    with pytest.raises(SandboxExecutionError):
        sandbox_program(image.config)  # Default remains root-only.
    p = original_f.policy(s, image_config=image.config, image_approval=image, user_policy=up)
    with pytest.raises(SandboxOCIApprovalError):
        original_f.policy(
            s,
            image_config=image.config,
            image_approval=image,
            user_policy=replace(up, member_sha256="b" * 64),
        )
    p.bind_original_user(frame(up))
    raw = p.original(original_f.original(s), s["target"].container_id)
    assert json.loads(raw)["process"]["user"] == {
        "uid": 10001,
        "gid": 10001,
        "additionalGids": [10001],
    }
    assert s["inputs"]["raw_spec"] == legacy._render(
        s["original"].target, s["target"].container_id, s["target"].receipt_sha256
    )


def test_actual_Go_original_store_nonroot_replay_lost_reply_and_worker_restart(
    setup, binding, tmp_path, producer_binary, monkeypatch
):
    cni, path, _, r = binding
    image, up = approved(tmp_path), user(setup)
    p = original_f.policy(
        setup,
        image_config=image.config,
        image_approval=image,
        user_policy=up,
        network_namespace=cni,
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
                },
                "linux": {
                    "security_context": {
                        "run_as_user": {"value": 10001},
                        "run_as_group": {"value": 10001},
                        "supplemental_groups": [10001],
                    }
                },
            },
        },
    }
    descriptor = {
        "digest": image.reference.rsplit("@", 1)[1],
        "mediaType": images.MANIFEST,
        "size": 100,
    }
    with transport_f.transport(setup, producer_binary, producer=p) as (
        plan,
        owner,
        proc,
        q,
        stop,
        thread,
    ):
        q |= dict(
            installed="true",
            original_store="true",
            original_image="true",
            image=json.dumps(json.loads(image.config)),
            network=str(path),
            metadata=json.dumps(metadata),
            image_target=json.dumps(descriptor),
            config_digest="sha256:" + image.config_sha256,
        )
        original_send, sends = enrollment.send, []

        def lost(channel, value, limit):
            sends.append(None)
            if len(sends) == 1:
                raise enrollment.EnrollmentError()
            return original_send(channel, value, limit)

        monkeypatch.setattr(enrollment, "send", lost)
        assert transport_f.command(proc, **q) == {"rejected": True}
        raw = plan.original_bytes
        assert raw is not None
        result = {"rejected": False, "spec_sha256": hashlib.sha256(raw).hexdigest()}
        assert transport_f.command(proc, **q) == result
        assert json.loads(raw)["process"]["user"] == up.process()
        with ThreadPoolExecutor(8) as pool:
            replay = list(
                pool.map(
                    lambda _: plan.original_oci(
                        q["cid"],
                        json.loads(plan.original_network),
                        json.loads(plan.original_image),
                        frame(up),
                    ),
                    range(32),
                )
            )
        assert all(v["spec_sha256"] == result["spec_sha256"] for v in replay)
        stop.set()
        thread.join()
        stop.clear()
        restarted = threading.Thread(target=owner.run, args=(stop,))
        restarted.start()
        try:
            assert transport_f.command(proc, **q) == result
        finally:
            stop.set()
            restarted.join()
        foreign = json.loads(json.dumps(metadata))
        foreign["Metadata"]["Config"]["linux"]["security_context"]["run_as_user"]["value"] = 0
        assert transport_f.command(proc, **(q | {"metadata": json.dumps(foreign)})) == {
            "rejected": True
        }
        assert plan.original_bytes == raw and not plan.preparation.graph.attempted
        assert original_f.execution.native_fixture.calls(setup["root"]) == []


def test_same_nonroot_policy_survives_signed_bootstrap_Known_restart(provision_setup, tmp_path):
    s = provision_setup
    image, up = approved(tmp_path), user(s)
    rootfs = ImageRootfs.prepare(
        image.archive,
        reference=image.reference,
        architecture="amd64",
        root=str(s["bundle"] / "rootfs"),
    )
    p = original_f.policy(
        s,
        image_config=image.config,
        image_approval=image,
        user_policy=up,
        deadline_parent=False,
        deadline_naming="receipt-v1",
    )
    raw = p._render(s["original"].target, s["target"].container_id, s["target"].receipt_sha256)
    inputs = s["inputs"] | dict(
        image=rootfs, image_config=image.config, raw_spec=raw, user_policy=up
    )
    target, policy = prepare(s["original"], **inputs)
    s["target"], s["policy"] = target, policy
    s["state"][0] = replace(s["state"][0], target_sha256=target.sha256)
    s["options"]["sandbox_spec"] = policy
    s["adapter"] = ScopedRunc(target, authority=object(), **s["options"])
    (s["bundle"] / "config.json").write_bytes(raw)
    assert SandboxSpec.from_record(policy.record()) == policy
    with provision_f.caller(s) as (original, scope):
        plan = capture(
            SandboxSourceTarget(target.member, target.container_id, target.receipt_sha256),
            s["original"],
            archive=image.archive,
            reference=image.reference,
            image_config=image.config,
            expected_spec_sha256=target.spec_sha256,
            network_namespace=policy.network_namespace,
            cpu_milli=policy.cpu_milli,
            memory_bytes=policy.memory_bytes,
            bundle=str(s["bundle"]),
            bundle_pin=s["options"]["bundle_pin"],
            current_reader=s["kwargs"]["current_reader"],
            clock=s["kwargs"]["clock"],
            user_policy=up,
        )
        actual_target, actual_policy = plan.materialize(scope)
        assert actual_target == target and actual_policy == policy
        handler, retained = provision_f.create(s, original, scope)
        assert handler.invoke("create")["native_invoked"]
        history = handler.authority.journal.bundle()
        handler.authority.close()
        with provision_f.restore(s, retained) as restored:
            assert restored.native.sandbox_spec.user_policy == up
            assert restored.authority.journal.bundle() == history
            assert not restored.invoke("create")["native_invoked"]
            assert restored.invoke("start")["native_invoked"]
    assert provision_f.calls(s["root"]) == ["create", "start"]
    assert json.loads((s["bundle"] / "config.json").read_bytes())["process"]["user"] == up.process()
