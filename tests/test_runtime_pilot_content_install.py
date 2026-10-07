"""Payload-addressed byte staging, not native/creator or GPU authority."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_pilot_inputs as prepare_f
import test_runtime_pilot_install as install_f
from gpu_platform_evidence import canonical

from scripts import install_runtime_pilot_inputs as module
from scripts.verify_release_install import _runtime_payload


def content(source):
    payload = _runtime_payload(source["kwargs"]["wheel_dir"], source["kwargs"]["project_root"])
    prefix = module.content_prefix(hashlib.sha256(canonical(payload)).hexdigest())
    prepare_f.fresh(source)
    source["config"].write_text(
        source["config"].read_text().replace(prepare_f.module.FRESH_PREFIX, str(prefix))
    )
    source["kwargs"]["profile"] = module.CONTENT_PROFILE
    return source


@pytest.fixture
def inputs(tmp_path):
    source = content(prepare_f.inputs.__wrapped__(tmp_path))
    result = prepare_f.build(source)
    return dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "installed",
    )


def test_same_payload_exact_fixed_leaf_no_new_native_authority(inputs):
    manifest = install_f.install(inputs)
    expected = hashlib.sha256(canonical(manifest["package_payload"])).hexdigest()
    assert manifest["source_payload_sha256"] == expected
    assert module.installation_prefix(manifest) == module.content_prefix(expected)
    assert manifest["installation_prefix"] == str(module.content_prefix(expected))
    assert manifest["credentials_and_keys_included"] == 0
    assert not manifest["daemon_started"] and not manifest["pilot_installed"]
    original = (inputs["destination"] / "manifest.json").read_bytes()
    with pytest.raises(module.InstallationError):
        install_f.install(inputs)
    assert (inputs["destination"] / "manifest.json").read_bytes() == original


@pytest.mark.parametrize(
    "bad", ["digest", "prefix", "payload", "empty", "traversal", "hash", "legacy", "extra-field"]
)
def test_manifest_substitution_rejected_before_output(inputs, bad):
    def mutate(entries):
        row = next(e for e in entries if e[0].name == "manifest.json")
        v = json.loads(row[1])
        if bad == "digest":
            v["source_payload_sha256"] = "f" * 64
        elif bad == "prefix":
            v["installation_prefix"] = str(module.READY_PREFIX)
        elif bad == "payload":
            v["package_payload"][next(iter(v["package_payload"]))] = "f" * 64
        elif bad == "empty":
            v["package_payload"] = {}
        elif bad == "traversal":
            v["package_payload"] = {"../escape": "a" * 64}
        elif bad == "hash":
            v["package_payload"] = {"package/__init__.py": True}
        elif bad == "legacy":
            v["contract"] = module.READY_PROFILE
        else:
            v["source_payload_sha256"] = {"caller_chosen_path": "/etc"}
        row[1] = canonical(v)

    install_f.rewrite(inputs, mutate)
    with pytest.raises(module.InstallationError):
        install_f.install(inputs)
    assert not inputs["destination"].exists()


@pytest.mark.parametrize(
    "bad",
    [None, True, 42, "", "a" * 63, "A" * 64, "a" * 65, "../etc", "/tmp/escape", "a" * 64 + "/x"],
)
def test_destination_not_selected_by_path_or_invalid_digest(bad):
    with pytest.raises(module.InstallationError):
        module.content_prefix(bad)


def test_canonical_order_and_unicode_payload_are_bound():
    payload = {"package/프로그램.py": "a" * 64, "package/__init__.py": "b" * 64}
    digest = hashlib.sha256(canonical(payload)).hexdigest()
    manifest = dict(
        contract=module.CONTENT_PROFILE,
        package_payload=dict(reversed(list(payload.items()))),
        source_payload_sha256=digest,
        installation_prefix=str(module.content_prefix(digest)),
    )
    assert module.installation_prefix(manifest) == module.content_prefix(digest)


def test_original_unix_socket_paths_fit_and_full_digest_remains_bound():
    first, second = "a" * 32 + "b" * 32, "a" * 32 + "c" * 32
    prefix = module.content_prefix(first)
    assert prefix == module.content_prefix(second)
    for leaf in ("/state/containerd.sock", "/state/containerd.ttrpc"):
        assert len((str(prefix) + leaf).encode()) <= 107
    payload = {"package/__init__.py": "d" * 64}
    actual = hashlib.sha256(canonical(payload)).hexdigest()
    manifest = dict(
        contract=module.CONTENT_PROFILE,
        package_payload=payload,
        source_payload_sha256=first,
        installation_prefix=str(prefix),
    )
    assert actual != first
    with pytest.raises(module.InstallationError):
        module.installation_prefix(manifest)


def test_concurrent_same_output_one_winner_no_adoption(inputs):
    def attempt(_):
        try:
            return install_f.install(inputs)
        except module.InstallationError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(16)))
    assert sum(r is not None for r in results) == 1
    original = (inputs["destination"] / "manifest.json").read_bytes()
    with pytest.raises(module.InstallationError):
        install_f.install(inputs)
    assert (inputs["destination"] / "manifest.json").read_bytes() == original


def test_partial_output_failure_is_preserved_not_reentered(inputs, monkeypatch):
    install_f.test_fsync_failure_retains_partial_and_restart_is_not_adoption(inputs, monkeypatch)


@pytest.mark.parametrize("bad", ["old-config", "foreign-config", "changed-source"])
def test_builder_mismatch_creates_no_capsule(tmp_path, bad):
    source = content(prepare_f.inputs.__wrapped__(tmp_path))
    text = source["config"].read_text()
    prefix = str(
        module.content_prefix(
            hashlib.sha256(
                canonical(
                    _runtime_payload(
                        source["kwargs"]["wheel_dir"], source["kwargs"]["project_root"]
                    )
                )
            ).hexdigest()
        )
    )
    if bad == "old-config":
        source["config"].write_text(text.replace(prefix, str(module.READY_PREFIX)))
    elif bad == "foreign-config":
        source["config"].write_text(text.replace(prefix, "/tmp/foreign"))
    else:
        source["sources"][0].write_bytes(b"changed original source")
    with pytest.raises(prepare_f.module.InputCapsuleError):
        prepare_f.build(source)
    assert not source["kwargs"]["output_dir"].exists()
