"""Pure original startup/daemon config agreement, not cache or native authority."""

import ast
import base64
import inspect
import os
import subprocess
import tomllib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent.runtime_daemon_process import image_store_config, runtime_handler_options
from gpu_platform_agent.runtime_pod_mounts import PROFILE
from gpu_platform_evidence import canonical
from test_runtime_cri_options import PREFIX, config

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame


@pytest.fixture
def value():
    pin = dict(device=1, inode=2, owner=0, mode=0o40700)
    raw = (
        f'root = "{PREFIX}/root"\nstate = "{PREFIX}/state"\n'
        f'[grpc]\naddress = "{PREFIX}/state/containerd.sock"\n'
    ).encode() + config()
    return dict(
        prefix=PREFIX,
        static=dict(runtime_config_base64=base64.b64encode(raw).decode()),
        image_store=dict(
            root="/independent-original-cache/root", root_pin=pin, helper_sha256="a" * 64
        ),
        template=dict(
            prefix=PREFIX,
            runtime_config_base64=base64.b64encode(
                image_store_config(raw, PREFIX, "/independent-original-cache/root")
            ).decode(),
            execution=dict(
                network=dict(directory=PREFIX + "/state/netns"),
                rpc=dict(
                    path=PREFIX + "/state/containerd.sock",
                    native_pod_mounts=dict(
                        profile=PROFILE,
                        daemon_root="/independent-original-cache/root",
                        daemon_root_pin=deepcopy(pin),
                    ),
                ),
            ),
        ),
    )


def test_same_daemon_effective_root_and_unchanged_handler_before_IO(value, monkeypatch):
    before = canonical(value)
    raw = base64.b64decode(value["static"]["runtime_config_base64"])
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("native call"))
    changed = frame.first_runtime_config(value)
    assert changed == image_store_config(raw, PREFIX, value["image_store"]["root"])
    assert tomllib.loads(changed.decode()) == tomllib.loads(raw.decode()) | {
        "root": value["image_store"]["root"]
    }
    assert runtime_handler_options(changed, PREFIX, "TEST-independent") == runtime_handler_options(
        raw, PREFIX, "TEST-independent"
    )
    assert canonical(value) == before


def test_legacy_no_store_and_no_pod_recipe_is_byte_exact(value):
    del value["image_store"], value["template"]["execution"]["rpc"]["native_pod_mounts"]
    value["template"]["runtime_config_base64"] = value["static"]["runtime_config_base64"]
    assert frame.first_runtime_config(value) == base64.b64decode(
        value["static"]["runtime_config_base64"]
    )


def test_explicit_default_root_pod_recipe_no_retarget(value):
    del value["image_store"]
    value["template"]["runtime_config_base64"] = value["static"]["runtime_config_base64"]
    value["template"]["execution"]["rpc"]["native_pod_mounts"]["daemon_root"] = PREFIX + "/root"
    assert frame.first_runtime_config(value) == base64.b64decode(
        value["static"]["runtime_config_base64"]
    )


@pytest.mark.parametrize(
    "fault",
    [
        "old-root",
        "pin",
        "profile",
        "extra-policy",
        "store-root",
        "store-pin",
        "store-null",
        "already-derived",
        "root-absent",
        "base64",
        "base64-type",
        "empty",
        "duplicate-root",
        "null-policy",
        "no-store-other-root",
        "static-root",
    ],
)
def test_different_root_or_pin_never_rebased_into_a_passing_policy(value, fault, monkeypatch):
    policy = value["template"]["execution"]["rpc"]["native_pod_mounts"]
    if fault == "old-root":
        policy["daemon_root"] = PREFIX + "/root"
    elif fault == "pin":
        policy["daemon_root_pin"]["inode"] += 1
    elif fault == "profile":
        policy["profile"] = "foreign"
    elif fault == "extra-policy":
        policy["approved"] = True
    elif fault == "store-root":
        value["image_store"]["root"] = "/another-cache/root"
    elif fault == "store-pin":
        value["image_store"]["root_pin"]["mode"] |= 0o020
    elif fault == "store-null":
        value["image_store"] = None
    elif fault == "base64":
        value["static"]["runtime_config_base64"] = "%%%"
    elif fault == "base64-type":
        value["static"]["runtime_config_base64"] = True
    elif fault == "empty":
        value["static"]["runtime_config_base64"] = ""
    elif fault == "null-policy":
        value["template"]["execution"]["rpc"]["native_pod_mounts"] = None
    else:
        raw = base64.b64decode(value["static"]["runtime_config_base64"])
        if fault == "already-derived":
            raw = image_store_config(raw, PREFIX, value["image_store"]["root"])
        elif fault == "root-absent":
            raw = config()
        elif fault in {"no-store-other-root", "static-root"}:
            raw = raw.replace((PREFIX + "/root").encode(), b"/foreign/root")
            if fault == "no-store-other-root":
                del value["image_store"]
                policy["daemon_root"] = "/foreign/root"
        else:
            raw += b'\nroot="/other"\nroot="/duplicate"\n'
        value["static"]["runtime_config_base64"] = base64.b64encode(raw).decode()
    before = canonical(value)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    with pytest.raises((ValueError, TypeError, KeyError)):
        frame.first_runtime_config(value)
    assert canonical(value) == before


def test_packet_rejects_store_policy_mismatch_before_child_or_credentials(value, monkeypatch):
    value["template"]["execution"]["rpc"]["native_pod_mounts"]["daemon_root_pin"]["inode"] += 1
    monkeypatch.setattr(subprocess, "Popen", lambda *_a, **_kw: pytest.fail("child"))
    with pytest.raises(ValueError):
        startup.packet(value)


def test_32_competitors_do_not_rebase_or_change_originals(value):
    before = canonical(value)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda _: frame.first_runtime_config(value), range(32)))
    assert len(set(rows)) == 1 and canonical(value) == before


def test_full_frame_checks_config_before_first_private_write_and_consumes_same_bytes():
    tree = ast.parse(inspect.getsource(frame._main))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    image = next(n.lineno for n in calls if n.func.id == "first_image_inputs")
    cfg = next(n.lineno for n in calls if n.func.id == "first_runtime_config")
    write = min(n.lineno for n in calls if n.func.id == "write")
    assert image < cfg < write
    source = inspect.getsource(frame._main)
    assert "base64.b64encode(prepared_runtime_config).decode()" in source
    assert 'document["runtime_config_base64"] = v["static"]["runtime_config_base64"]' not in source
