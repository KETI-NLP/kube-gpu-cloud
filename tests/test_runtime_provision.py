"""Real private OCI files/journal/ELF; kube/OS/BPF/sole creator are fixtures."""

import base64
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_image_native as fixtures
from gpu_platform_agent import runtime_gpu_node
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import canonical

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
PRIVATE_VALUE = "not-a-real-credential\n$(literal) 空"
network_pin_native = provision.network_pin


class KubeFixture:
    def __init__(self, target):
        self.objects = {}
        self.calls = []
        self.hook = lambda *_: None
        b = target.binding
        ns = b.namespace.name
        self.put(f"/api/v1/namespaces/{ns}", "Namespace", b.namespace)
        for s in b.secrets:
            v = self.put(f"/api/v1/namespaces/{ns}/secrets/{s.object.name}", "Secret", s.object, ns)
            v.update(
                type="Opaque", data={"token": base64.b64encode(PRIVATE_VALUE.encode()).decode()}
            )
            v["metadata"]["resourceVersion"] = s.resource_version
        for s in b.storage:
            v = self.put(
                f"/api/v1/namespaces/{ns}/persistentvolumeclaims/{s.claim.name}",
                "PersistentVolumeClaim",
                s.claim,
                ns,
            )
            v.update(
                spec={"volumeName": s.volume.name, "accessModes": [s.access_mode]},
                status={"phase": "Bound"},
            )
            v = self.put(f"/api/v1/persistentvolumes/{s.volume.name}", "PersistentVolume", s.volume)
            v.update(
                spec={
                    "accessModes": [s.access_mode],
                    "claimRef": {"name": s.claim.name, "uid": str(s.claim.uid), "namespace": ns},
                },
                status={"phase": "Bound"},
            )

    def put(self, path, kind, ref, ns=None):
        value = {
            "apiVersion": "v1",
            "kind": kind,
            "metadata": {"name": ref.name, "uid": str(ref.uid)},
        }
        if ns is not None:
            value["metadata"]["namespace"] = ns
        self.objects[path] = value
        return value

    def request(self, method, path, body=None, *, patch=False):
        assert method == "GET" and body is None and not patch
        self.calls.append(path)
        self.hook(path)
        return deepcopy(self.objects[path])


@pytest.fixture
def inputs(image_native, tmp_path, monkeypatch):
    h, current, _, counter, image, _ = image_native
    target = replace(h.native.target, spec_sha256="0" * 64)
    mounts = []
    for i, ref in enumerate(h.native.gpu_spec.program.draft.spec.storage_refs):
        source = tmp_path / f"managed-storage-{i}"
        source.mkdir(mode=0o700)
        mounts.append(
            {
                "destination": ref.mount_path,
                "source": str(source),
                "type": "bind",
                "options": ["bind", "nosuid", "nodev", "ro" if ref.read_only else "rw"],
            }
        )
    network = tmp_path / "fixture-network"
    network.write_bytes(b"fixture namespace, NOT a real network namespace")
    network.chmod(0o600)

    def network_pin(path):
        s = Path(path).stat()
        return s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode

    monkeypatch.setattr(provision, "network_pin", network_pin)
    api = KubeFixture(target)
    kwargs = {
        "program": h.native.gpu_spec.program,
        "image": image,
        "allocation": h.head_reader._local(h.native.target)[1]["allocation"],
        "mapping": h.native.gpu_spec.mapping,
        "mounts": mounts,
        "network_namespace": str(network),
        "api": api,
        "directory": str(tmp_path / "initial-bundle"),
        "anchor_sha256": h.installer.plan.anchor_sha256,
    }
    return target, kwargs, h, current, counter


@pytest.fixture
def prepared(inputs):
    target, kwargs, *_ = inputs
    return provision.prepare_bundle(target, **kwargs)


def factory_kwargs(bundle, inputs, tmp_path):
    _, _, old, current, _ = inputs
    current[0] = replace(current[0], target_sha256=bundle.target.sha256)
    old.installer.reader.plan = bundle.plan
    reader = RuntimeAllocationHeadReader(
        old.head_reader.box,
        old.head_reader.remote,
        bundle.target,
        registration_sha256=old.head_reader.registration_sha256,
        session_id=old.head_reader.session_id,
        max_age=old.head_reader.max_age,
        clock=old.clock,
    )
    provider_lease = threading.RLock()  # Fixture only; not actual sole-creator authority.
    return dict(
        creation_lease=lambda _target: provider_lease,
        binary=old.native.binary,
        binary_sha256=old.native.binary_sha256,
        runtime_root=old.native.root,
        root_pin=old.native.root_pin,
        journal_directory=tmp_path / "initial-journal",
        key_file=str(tmp_path / "image-key"),
        current_reader=lambda *_: current[0],
        head_reader=reader,
        os_reader=old.installer.reader,
        clock=old.clock,
    )


def install(node, inputs):
    old = inputs[2]
    node.handler.installer.run = old.installer.run
    node.device.kernel = old.authority.device_gate.kernel
    node.handler.install_deadline("anchor")
    node.handler.install_deadline("timer")
    node.device.install()


def test_first_OCI_exact_original_inputs_private_values_and_no_native_effect(prepared, inputs):
    target, kwargs, old, _, counter = inputs
    p = prepared
    raw = Path(p.directory, "config.json").read_bytes()
    body = json.loads(raw)
    assert raw == canonical(body) and p.target.spec_sha256 != target.spec_sha256
    assert p.plan.service == old.installer.plan.service
    assert body["process"]["args"] == list(kwargs["program"].draft.spec.argv)
    assert "TOKEN=" + PRIVATE_VALUE in body["process"]["env"]
    assert body["root"] == {"path": kwargs["image"].root, "readonly": True}
    assert Path(p.directory).stat().st_mode & 0o777 == 0o700
    assert Path(p.directory, "config.json").stat().st_mode & 0o777 == 0o600
    assert PRIVATE_VALUE not in repr(p) and PRIVATE_VALUE.encode() not in canonical(
        p.gpu_spec.record()
    )
    assert fixtures.calls(counter) == []
    assert not p.gpu_spec.spec(raw, p.target)["allocation_authority_verified"]
    assert not Path(p.directory, "initial-custody.json").exists()


@pytest.mark.parametrize("field", ["program", "image", "network_namespace"])
def test_no_optional_legacy_or_unmanaged_network_fallback(inputs, field):
    target, kwargs, *_ = inputs
    with pytest.raises(provision.ProvisionError):
        provision.prepare_bundle(target, **(kwargs | {field: None}))
    assert not Path(kwargs["directory"]).exists()


def test_existing_target_never_rebound_into_fresh_spec(inputs):
    t, kwargs, *_ = inputs
    with pytest.raises(provision.ProvisionError):
        provision.prepare_bundle(replace(t, spec_sha256="a" * 64), **kwargs)
    assert not Path(kwargs["directory"]).exists()


@pytest.mark.parametrize(
    "change",
    [
        "namespace-uid",
        "secret-uid",
        "rv",
        "kind",
        "namespace",
        "deleted",
        "type",
        "missing-key",
        "base64",
        "noncanonical",
        "unicode",
        "nul",
        "oversized",
        "stringData",
    ],
)
def test_secret_original_UID_RV_key_encoding_and_scope_fail_closed(inputs, change, capfd):
    t, kwargs, *_ = inputs
    api = kwargs["api"]
    ns = t.binding.namespace.name
    secret = api.objects[f"/api/v1/namespaces/{ns}/secrets/{t.binding.secrets[0].object.name}"]
    if change == "namespace-uid":
        api.objects[f"/api/v1/namespaces/{ns}"]["metadata"]["uid"] = "other"
    elif change in {"secret-uid", "rv", "namespace", "deleted"}:
        key = {
            "secret-uid": "uid",
            "rv": "resourceVersion",
            "namespace": "namespace",
            "deleted": "deletionTimestamp",
        }[change]
        secret["metadata"][key] = "other"
    elif change in {"kind", "type"}:
        secret[change] = "other"
    elif change == "missing-key":
        secret["data"] = {}
    elif change in {"base64", "noncanonical"}:
        secret["data"]["token"] = "%%%" if change == "base64" else "Zh=="
    elif change == "stringData":
        secret["stringData"] = {"token": PRIVATE_VALUE}
    else:
        raw = {"unicode": b"\xff", "nul": b"a\x00b", "oversized": b"x" * 8193}[change]
        secret["data"]["token"] = base64.b64encode(raw).decode()
    with pytest.raises(provision.ProvisionError, match="^RuntimeInitialProvisionRejected$"):
        provision.prepare_bundle(t, **kwargs)
    assert capfd.readouterr() == ("", "") and not Path(kwargs["directory"]).exists()


def test_empty_secret_is_literal_not_missing(inputs, prepared):
    t, kwargs, *_ = inputs
    api = kwargs["api"]
    api.objects[
        f"/api/v1/namespaces/{t.binding.namespace.name}/secrets/{t.binding.secrets[0].object.name}"
    ]["data"]["token"] = ""
    assert "TOKEN=" in provision.resolved_environment(api, t, kwargs["program"])


@pytest.mark.parametrize(
    "change",
    ["pvc-uid", "pv-uid", "pvc-phase", "pv-phase", "volumeName", "claim-uid", "claim-ns", "access"],
)
def test_bound_storage_references_are_not_just_names(inputs, change):
    t, kwargs, *_ = inputs
    s = next(s for s in t.binding.storage if s.rank == t.rank)
    api = kwargs["api"]
    pvc = api.objects[
        f"/api/v1/namespaces/{t.binding.namespace.name}/persistentvolumeclaims/{s.claim.name}"
    ]
    pv = api.objects[f"/api/v1/persistentvolumes/{s.volume.name}"]
    if change == "pvc-uid":
        pvc["metadata"]["uid"] = "other"
    elif change == "pv-uid":
        pv["metadata"]["uid"] = "other"
    elif change in {"pvc-phase", "pv-phase"}:
        (pvc if change == "pvc-phase" else pv)["status"]["phase"] = "Pending"
    elif change == "volumeName":
        pvc["spec"]["volumeName"] = "other"
    elif change in {"claim-uid", "claim-ns"}:
        pv["spec"]["claimRef"]["uid" if change == "claim-uid" else "namespace"] = "other"
    else:
        pv["spec"]["accessModes"] = []
    with pytest.raises(provision.ProvisionError):
        provision.prepare_bundle(t, **kwargs)


@pytest.mark.parametrize(
    "change", ["config", "config-public", "config-link", "bundle", "mount", "net", "secret"]
)
def test_original_inputs_changed_after_publication_reject_without_recapture(
    prepared, inputs, change
):
    p = prepared
    _, kwargs, *_ = inputs
    path = Path(p.directory, "config.json")
    if change == "config":
        path.write_bytes(b"{}")
    elif change == "config-public":
        path.chmod(0o644)
    elif change == "config-link":
        os.link(path, Path(p.directory, "copy"))
    elif change == "bundle":
        Path(p.directory).rename(Path(p.directory).with_name("retained"))
        Path(p.directory).mkdir(mode=0o700)
    elif change == "mount":
        source = Path(kwargs["mounts"][0]["source"])
        source.rename(source.with_name("retained-mount"))
        source.mkdir(mode=0o700)
    elif change == "net":
        net = Path(kwargs["network_namespace"])
        net.rename(net.with_name("retained-net"))
        net.write_bytes(b"new namespace")
    else:
        next(v for v in kwargs["api"].objects.values() if v["kind"] == "Secret")["metadata"][
            "resourceVersion"
        ] = "43"
    with pytest.raises(provision.ProvisionError):
        p.current()


def test_32_competing_initial_bundle_creators_only_one_publication(inputs):
    t, kwargs, *_ = inputs

    def create(_):
        try:
            return provision.prepare_bundle(t, **kwargs)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(create, range(32)))
    assert sum(r is not None for r in results) == 1


@pytest.mark.parametrize("failure", ["secret-after-publish", "fsync-config"])
def test_uncertain_partial_publication_retained_never_overwritten(inputs, monkeypatch, failure):
    t, kwargs, *_ = inputs
    if failure == "secret-after-publish":

        def change(path):
            if "/secrets/" in path and Path(kwargs["directory"], "config.json").exists():
                kwargs["api"].objects[path]["metadata"]["resourceVersion"] = "43"

        kwargs["api"].hook = change
    else:
        original = provision.os.fsync

        def fsync(fd):
            if Path(kwargs["directory"], "config.json").exists():
                raise OSError("private error")
            return original(fd)

        monkeypatch.setattr(provision.os, "fsync", fsync)
    with pytest.raises(provision.ProvisionError):
        provision.prepare_bundle(t, **kwargs)
    assert Path(kwargs["directory"], "config.json").exists()
    kwargs["api"].hook = lambda *_: None
    for v in kwargs["api"].objects.values():
        if v["kind"] == "Secret":
            v["metadata"]["resourceVersion"] = "42"
    with pytest.raises(provision.ProvisionError):
        provision.prepare_bundle(t, **kwargs)


def test_original_journal_bootstrap_creation_and_Known_restart(prepared, inputs, tmp_path):
    opts = factory_kwargs(prepared, inputs, tmp_path)
    node, receipt = provision.create_node(prepared, **opts)
    assert fixtures.calls(inputs[-1]) == []
    assert node.handler.authority.journal.state()["sequence"] == 0
    assert (
        PRIVATE_VALUE.encode()
        not in Path(opts["journal_directory"], "runtime-bootstrap.json").read_bytes()
    )
    install(node, inputs)
    assert node.handler.invoke("create")["native_invoked"]
    kernel = node.device.kernel
    node.handler.authority.close()
    Path(prepared.directory, "config.json").unlink()
    with runtime_gpu_node.restore(
        str(opts["journal_directory"]),
        receipt,
        current_reader=opts["current_reader"],
        head_reader=opts["head_reader"],
        os_reader=opts["os_reader"],
        clock=opts["clock"],
        kernel=kernel,
    ) as reopened:
        assert not reopened.handler.invoke("create")["native_invoked"]
        assert reopened.handler.invoke("kill")["native_invoked"]
    assert fixtures.calls(inputs[-1]) == ["create", "kill"]


def test_bootstrap_loss_keeps_claim_and_existing_journal_no_fresh_adoption(
    prepared, inputs, tmp_path, monkeypatch
):
    opts = factory_kwargs(prepared, inputs, tmp_path)

    def lost(*args, **kwargs):
        raise OSError("private bootstrap diagnostic")

    monkeypatch.setattr(provision.bootstrap, "retain", lost)
    with pytest.raises(provision.ProvisionError):
        provision.create_node(prepared, **opts)
    assert Path(opts["journal_directory"], "boundary.sqlite3").exists()
    assert Path(prepared.directory, "initial-custody.json").exists()
    with pytest.raises(provision.ProvisionError):
        provision.create_node(
            prepared, **(opts | {"journal_directory": tmp_path / "bypass-journal"})
        )
    assert not (tmp_path / "bypass-journal").exists() and fixtures.calls(inputs[-1]) == []


def test_32_competing_custody_creators_cannot_use_different_journals(prepared, inputs, tmp_path):
    opts = factory_kwargs(prepared, inputs, tmp_path)

    def create(i):
        try:
            return provision.create_node(
                prepared, **(opts | {"journal_directory": tmp_path / f"candidate-{i}"})
            )
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(create, range(32)))
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    winners[0][0].handler.authority.close()
    assert len(list(tmp_path.glob("candidate-*"))) == 1 and fixtures.calls(inputs[-1]) == []


@pytest.mark.parametrize("missing", ["head_reader", "current_reader", "creation_lease"])
def test_factory_never_supplies_missing_positive_provider(prepared, inputs, tmp_path, missing):
    opts = factory_kwargs(prepared, inputs, tmp_path)
    with pytest.raises(provision.ProvisionError):
        provision.create_node(prepared, **(opts | {missing: None}))
    assert not Path(opts["journal_directory"]).exists()


def test_Unresolved_effect_survives_original_bootstrap_restart(prepared, inputs, tmp_path):
    opts = factory_kwargs(prepared, inputs, tmp_path)
    node, receipt = provision.create_node(prepared, **opts)
    install(node, inputs)
    original = node.handler.authority.journal.append

    def lost(kind, *args):
        if kind == "Receipt":
            raise OSError("private native result")
        return original(kind, *args)

    node.handler.authority.journal.append = lost
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    kernel = node.device.kernel
    node.handler.authority.close()
    with runtime_gpu_node.restore(
        str(opts["journal_directory"]),
        receipt,
        current_reader=opts["current_reader"],
        head_reader=opts["head_reader"],
        os_reader=opts["os_reader"],
        clock=opts["clock"],
        kernel=kernel,
    ) as reopened:
        with pytest.raises(RuntimeHandlerError):
            reopened.handler.invoke("create")
    assert fixtures.calls(inputs[-1]) == ["create"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "launch_fenced",
        "target_sha256",
        "scope",
    ],
)
def test_initial_factory_rechecks_actual_provider_before_claim(prepared, inputs, tmp_path, field):
    opts = factory_kwargs(prepared, inputs, tmp_path)
    state = inputs[3]
    value = {
        "launch_fenced": True,
        "target_sha256": "f" * 64,
        "scope": replace(state[0].scope, boot_id="00000000-0000-4000-8000-000000000001"),
    }.get(field, False)
    state[0] = replace(state[0], **{field: value})
    with pytest.raises(provision.ProvisionError):
        provision.create_node(prepared, **opts)
    assert not Path(prepared.directory, "initial-custody.json").exists()
    assert not Path(opts["journal_directory"]).exists()


def test_revocation_after_claim_keeps_uncertain_original_custody(prepared, inputs, tmp_path):
    opts = factory_kwargs(prepared, inputs, tmp_path)

    def revoke(path):
        if Path(prepared.directory, "initial-custody.json").exists():
            inputs[3][0] = replace(inputs[3][0], permission_current=False)

    inputs[1]["api"].hook = revoke
    with pytest.raises(provision.ProvisionError):
        provision.create_node(prepared, **opts)
    assert Path(opts["journal_directory"], "boundary.sqlite3").exists()
    assert not Path(opts["journal_directory"], "runtime-bootstrap.json").exists()
    assert fixtures.calls(inputs[-1]) == []


def test_real_regular_file_or_symlink_is_not_network_namespace(tmp_path):
    path = tmp_path / "not-netns"
    path.write_bytes(b"not namespace")
    with pytest.raises(OSError):
        network_pin_native(str(path))
    link = tmp_path / "link"
    link.symlink_to("/proc/self/ns/net")
    with pytest.raises(OSError):
        network_pin_native(str(link))


def test_character_mount_pin_never_opens_device(monkeypatch):
    original = provision.os.open

    def observed(path, *args, **kwargs):
        assert path not in {"null", "/dev/null"}
        return original(path, *args, **kwargs)

    monkeypatch.setattr(provision.os, "open", observed)
    assert provision.source_pin("/dev/null")[-1] == os.makedev(1, 3)


def test_provider_lease_exit_loss_closes_handle_but_preserves_original_bootstrap(
    prepared, inputs, tmp_path
):
    opts = factory_kwargs(prepared, inputs, tmp_path)

    @contextmanager
    def lost(_target):
        yield
        raise OSError("private provider lease exit")

    with pytest.raises(provision.ProvisionError):
        provision.create_node(prepared, **(opts | {"creation_lease": lost}))
    path = Path(opts["journal_directory"], "runtime-bootstrap.json")
    assert path.exists()
    import hashlib

    receipt = hashlib.sha256(path.read_bytes()).hexdigest()
    with runtime_gpu_node.restore(
        str(opts["journal_directory"]),
        receipt,
        current_reader=opts["current_reader"],
        head_reader=opts["head_reader"],
        os_reader=opts["os_reader"],
        clock=opts["clock"],
    ) as restored:
        assert restored.handler.authority.journal.state()["sequence"] == 0
    assert fixtures.calls(inputs[-1]) == []
