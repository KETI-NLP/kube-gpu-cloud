"""Pinned wire fixtures only; no daemon, source or execution authority."""

import pytest
from gpu_platform_evidence.runtime_cri_wire import (
    MAX_WIRE,
    message,
    sandbox_request,
    sandbox_response,
)


def request():
    value = message("RunPodSandboxRequest")()
    value.config.metadata.name = "original-pod"
    value.config.metadata.uid = "original-uid"
    value.config.metadata.namespace = "original-namespace"
    value.runtime_handler = "original-handler"
    return value


def verify(value):
    return sandbox_request(
        value.SerializeToString(deterministic=True),
        pod_name="original-pod",
        pod_uid="original-uid",
        namespace="original-namespace",
        runtime_handler="original-handler",
    )


@pytest.mark.parametrize("pid", [0, 1])
def test_original_closed_CPU_request(pid):
    value = request()
    value.config.linux.security_context.namespace_options.pid = pid
    assert verify(value) == value


@pytest.mark.parametrize(
    "bad",
    [
        "name",
        "uid",
        "namespace",
        "attempt",
        "handler",
        "metadata",
        "config",
        "windows",
        "privileged",
        "network",
        "ipc",
        "pid",
        "target",
    ],
)
def test_other_member_or_non_CPU_request_rejected(bad):
    value = request()
    if bad in {"name", "uid", "namespace"}:
        setattr(value.config.metadata, bad, "other")
    elif bad == "attempt":
        value.config.metadata.attempt = 1
    elif bad == "handler":
        value.runtime_handler = "other"
    elif bad in {"metadata", "config"}:
        (value.config if bad == "metadata" else value).ClearField(bad)
    elif bad == "windows":
        value.config.windows.SetInParent()
    elif bad == "privileged":
        value.config.linux.security_context.privileged = True
    elif bad == "target":
        value.config.linux.security_context.namespace_options.target_id = "other"
    else:
        setattr(value.config.linux.security_context.namespace_options, bad, 2)
    with pytest.raises(ValueError):
        verify(value)


@pytest.mark.parametrize(
    "bad", [b"", b"\x0a", b"\x98\x06\x01", b"x" * (MAX_WIRE + 1), "text", None]
)
def test_invalid_response_wire_rejected(bad):
    with pytest.raises(ValueError):
        sandbox_response(bad)


@pytest.mark.parametrize("cid", ["", "a" * 63, "A" * 64, "g" * 64])
def test_invalid_response_ID_rejected(cid):
    value = message("RunPodSandboxResponse")(pod_sandbox_id=cid)
    with pytest.raises(ValueError):
        sandbox_response(value.SerializeToString(deterministic=True))


@pytest.mark.parametrize("suffix", [b"\x98\x06\x01", b"\x0a\x40" + b"a" * 64])
def test_response_unknown_or_duplicate_fields_rejected(suffix):
    raw = message("RunPodSandboxResponse")(pod_sandbox_id="a" * 64).SerializeToString()
    with pytest.raises(ValueError):
        sandbox_response(raw + suffix)


def test_response_ID_is_only_metadata_and_pool_is_private():
    value = message("RunPodSandboxResponse")(pod_sandbox_id="a" * 64)
    assert sandbox_response(value.SerializeToString(deterministic=True)) == "a" * 64
    with pytest.raises(ValueError):
        message("StopPodSandboxRequest")


def test_request_unknown_and_duplicate_field_rejected():
    raw = request().SerializeToString(deterministic=True)
    for extra in (b"\x98\x06\x01", b"\x12\x10original-handler"):
        with pytest.raises(ValueError):
            sandbox_request(
                raw + extra,
                pod_name="original-pod",
                pod_uid="original-uid",
                namespace="original-namespace",
                runtime_handler="original-handler",
            )
