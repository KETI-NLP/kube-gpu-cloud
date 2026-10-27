"""Pure namespace input checks, never actual CNI/native/GPU acceptance."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent.runtime_application_namespaces import (
    ApplicationNamespaceABIError,
    check_application_namespace_abi,
)
from gpu_platform_evidence.runtime_cri_wire import message


def policy(kind):
    request = message(kind)()
    request.config.linux.security_context.namespace_options.pid = 1
    return request


def wires():
    return policy("RunPodSandboxRequest"), policy("CreateContainerRequest")


def check(requests):
    return check_application_namespace_abi(
        *(r.SerializeToString(deterministic=True) for r in requests)
    )


@pytest.mark.parametrize("userns", [False, True])
def test_closed_namespace_input_preserves_original_bytes_without_IO(userns, monkeypatch):
    import os
    import subprocess

    requests = wires()
    if userns:
        for r in requests:
            r.config.linux.security_context.namespace_options.userns_options.mode = 2
    before = [r.SerializeToString(deterministic=True) for r in requests]
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("effect"))
    assert check(requests) is None
    assert [r.SerializeToString(deterministic=True) for r in requests] == before


@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize(
    "change",
    [
        "absent",
        "host-network",
        "host-ipc",
        "shared-pid",
        "host-pid",
        "target-pid",
        "target-id",
        "userns",
        "uids",
        "gids",
    ],
)
def test_unsupported_namespace_fails_before_lookup(side, change):
    requests = wires()
    security = requests[side].config.linux.security_context
    n = security.namespace_options
    if change == "absent":
        security.ClearField("namespace_options")
    elif change == "host-network":
        n.network = 2
    elif change == "host-ipc":
        n.ipc = 2
    elif change == "shared-pid":
        n.pid = 0
    elif change == "host-pid":
        n.pid = 2
    elif change == "target-pid":
        n.pid = 3
    elif change == "target-id":
        n.target_id = "foreign"
    else:
        n.userns_options.mode = 0 if change == "userns" else 2
        if change in {"uids", "gids"}:
            getattr(n.userns_options, change).add(host_id=1, container_id=1, length=1)
    before = [r.SerializeToString(deterministic=True) for r in requests]
    with pytest.raises(ApplicationNamespaceABIError):
        check(requests)
    assert [r.SerializeToString(deterministic=True) for r in requests] == before


@pytest.mark.parametrize(
    "bad", [b"", b"\xff", "not-bytes", pytest.param(b"x" * 1048577, id="oversized")]
)
def test_bad_wire_never_becomes_namespace_policy(bad):
    valid = wires()[0].SerializeToString(deterministic=True)
    with pytest.raises(ApplicationNamespaceABIError):
        check_application_namespace_abi(valid, bad)


def test_32_concurrent_independent_namespace_inputs_never_share_policy():
    def worker(_):
        requests = wires()
        before = [r.SerializeToString(deterministic=True) for r in requests]
        check(requests)
        return before == [r.SerializeToString(deterministic=True) for r in requests]

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(pool.map(worker, range(32)))
