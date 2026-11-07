"""Reject independently authored daemon/template drift before any host effects."""

# ruff: noqa: F811
import base64
import hashlib
import inspect
import os
import subprocess

import pytest
from gpu_platform_evidence import canonical
from test_runtime_first_store_config import value  # noqa: F401

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame

FAULTS = (
    "host-cri",
    "foreign-rpc",
    "relative-rpc",
    "null-rpc",
    "numeric-rpc",
    "missing-rpc-path",
    "missing-rpc",
    "foreign-prefix",
    "missing-prefix",
    "foreign-netns",
    "relative-netns",
    "null-netns",
    "missing-netns",
    "missing-network",
    "state",
    "grpc",
    "missing-grpc",
    "effective-config",
)


def corrupt(value, fault):
    template = value["template"]
    execution = template["execution"]
    rpc = execution["rpc"]
    if fault in {"host-cri", "foreign-rpc", "relative-rpc", "null-rpc", "numeric-rpc"}:
        rpc["path"] = {
            "host-cri": value["prefix"] + "/state/host-cri.sock",
            "foreign-rpc": "/foreign/state/containerd.sock",
            "relative-rpc": "state/containerd.sock",
            "null-rpc": None,
            "numeric-rpc": 1,
        }[fault]
    elif fault == "missing-rpc-path":
        del rpc["path"]
    elif fault == "missing-rpc":
        del execution["rpc"]
    elif fault == "foreign-prefix":
        template["prefix"] = "/foreign"
    elif fault == "missing-prefix":
        del template["prefix"]
    elif fault in {"foreign-netns", "relative-netns", "null-netns"}:
        execution["network"]["directory"] = {
            "foreign-netns": "/foreign/state/netns",
            "relative-netns": "state/netns",
            "null-netns": None,
        }[fault]
    elif fault == "missing-netns":
        del execution["network"]["directory"]
    elif fault == "missing-network":
        del execution["network"]
    elif fault == "effective-config":
        template["runtime_config_base64"] = value["static"]["runtime_config_base64"]
    else:
        raw = base64.b64decode(value["static"]["runtime_config_base64"])
        if fault == "state":
            raw = raw.replace((value["prefix"] + '/state"').encode(), b'/foreign/state"')
        elif fault == "grpc":
            raw = raw.replace(b"/state/containerd.sock", b"/state/host-cri.sock")
        else:
            raw = raw.replace(b"[grpc]", b"[foreign]")
        value["static"]["runtime_config_base64"] = base64.b64encode(raw).decode()


@pytest.mark.parametrize("fault", FAULTS)
def test_cross_paths_fail_without_io_or_implicit_repair(value, fault, monkeypatch):
    corrupt(value, fault)
    before = canonical(value)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    monkeypatch.setattr(subprocess, "Popen", lambda *_a, **_kw: pytest.fail("host child"))
    with pytest.raises((ValueError, TypeError, KeyError)):
        frame.first_runtime_config(value)
    assert canonical(value) == before


@pytest.mark.parametrize("fault", FAULTS)
def test_packet_rejects_before_source_capture_credentials_or_child(value, fault, monkeypatch):
    corrupt(value, fault)
    monkeypatch.setattr(inspect, "getsource", lambda *_a: pytest.fail("packet source capture"))
    with pytest.raises((ValueError, TypeError, KeyError)):
        startup.packet(value)


@pytest.mark.parametrize("fault", ["host-cri", "state", "grpc", "effective-config"])
def test_remote_rechecks_even_when_local_packet_builder_is_bypassed(value, fault, monkeypatch):
    corrupt(value, fault)
    for key in ("first_driver", "bootstrap_journal", "driver_probe"):
        value[key + "_code"] = "# unused"
        value[key + "_sha256"] = hashlib.sha256(b"# unused").hexdigest()
    monkeypatch.setattr(frame, "first_image_inputs", lambda _v: None)
    monkeypatch.setattr(
        frame, "first_bootstrap_transport_inputs", lambda _v: pytest.fail("transport stage")
    )
    monkeypatch.setattr(frame, "stage_write", lambda *_a: pytest.fail("credential write"))
    with pytest.raises((ValueError, TypeError, KeyError)):
        frame._main(value, None, None)


def test_revalidation_after_mutation_cannot_reuse_earlier_acceptance(value):
    frame.first_runtime_config(value)
    corrupt(value, "host-cri")
    with pytest.raises(ValueError):
        frame.first_runtime_config(value)


def test_same_paths_do_not_make_semantic_but_byte_different_config_acceptable(value):
    raw = base64.b64decode(value["template"]["runtime_config_base64"])
    value["template"]["runtime_config_base64"] = base64.b64encode(raw + b"\n# drift\n").decode()
    with pytest.raises(ValueError):
        frame.first_runtime_config(value)
