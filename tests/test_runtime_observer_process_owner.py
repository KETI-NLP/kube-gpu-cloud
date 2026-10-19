"""Actual LOCAL fork; source/host/transport inputs are TEST, not native authority."""

import hashlib
import os
import select
import signal
from functools import partial
from types import SimpleNamespace

import pytest
from gpu_platform_evidence import canonical, digest

from scripts.observer_outbox_reader import ObserverOutboxReader
from scripts.runtime_live_publisher_link import LivePublisherLink
from scripts.runtime_observer_ready_files import RuntimeReadyFilesReader
from scripts.runtime_scheduled_observer_factory import (
    PreparedObservationNode,
    ScheduledObserverFactory,
)


class NoInheritedIO:
    def __getattr__(self, name):
        raise AssertionError("TEST inherited resource touched before owner rejection")

    def __call__(self, *args, **kwargs):
        raise AssertionError("TEST inherited callback touched before owner rejection")


def reject_in_child(call, expected):
    """Only this pure TEST child may be reaped on a failed deadline, never a live observer."""
    receive, send = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(receive)
        try:
            try:
                call()
            except ValueError as error:
                result = b"rejected" if str(error) == expected else b"wrong-rejection"
            except BaseException:
                result = b"inherited-IO-or-other-error"
            else:
                result = b"not-rejected"
            os.write(send, result)
        finally:
            os.close(send)
            os._exit(0)
    os.close(send)
    reaped = False
    try:
        assert select.select([receive], [], [], 5)[0], "TEST child reached an inherited lock"
        result = os.read(receive, 64)
        pid, status = os.waitpid(child, 0)
        reaped = True
        assert pid == child and os.waitstatus_to_exitcode(status) == 0
        assert result == b"rejected", result
    finally:
        os.close(receive)
        if not reaped:
            os.kill(child, signal.SIGKILL)
            os.waitpid(child, 0)


@pytest.fixture
def resources(tmp_path):
    blocked = NoInheritedIO()
    ca = b"TEST-public-CA"
    target = dict(
        cluster_uid="TEST-cluster",
        node_uid="TEST-node",
        boot_id="TEST-boot",
        node="TEST-node-name",
        system_namespace="TEST-system",
        system_namespace_uid="TEST-system-uid",
    )
    journal = SimpleNamespace(
        header=dict(expected_subject="TEST-subject", registration_digest=digest({})), target=target
    )
    kube = SimpleNamespace(subject="TEST-subject")
    outbox = ObserverOutboxReader(
        kube,
        blocked,
        journal,
        {},
        "https://TEST.invalid",
        "TEST-token",
        ca,
        hashlib.sha256(ca).hexdigest(),
    )
    files = RuntimeReadyFilesReader(
        kube,
        blocked,
        journal,
        {},
        dict(metadata=dict(namespace="gpu-operator"), container="nvidia-container-toolkit-ctr"),
        "/var/lib/gpu-platform/runtime-pilot-test",
        "a" * 64,
    )
    pub_target = target | dict(
        relay_namespace=target["system_namespace"],
        relay_namespace_uid=target["system_namespace_uid"],
    )
    reader = SimpleNamespace(registered={}, journal=journal, bind_publisher=lambda *args: None)
    link = LivePublisherLink(
        blocked, SimpleNamespace(plan=dict(registered={}, target=pub_target)), reader, blocked
    )
    factory = ScheduledObserverFactory(
        tmp_path / "factory",
        blocked,
        blocked,
        blocked,
        blocked,
        kube,
        {
            "TEST-a": dict(api=blocked, publisher_api=blocked),
            "TEST-b": dict(api=blocked, publisher_api=blocked),
        },
        tmp_path / "admission",
        {},
        ca,
        hashlib.sha256(ca).hexdigest(),
    )
    node = PreparedObservationNode(
        blocked, journal, {}, blocked, blocked, blocked, tmp_path / "node", {}, "TEST-key"
    )
    assert all(value.pid == os.getpid() for value in (node, factory, outbox, files, link))
    assert node.pin == canonical(({}, "TEST-key", {}))
    factory._current()
    return SimpleNamespace(
        node=node, factory=factory, outbox=outbox, files=files, link=link, blocked=blocked
    )


@pytest.mark.parametrize(
    "method",
    [
        "registration_confirmed",
        "register_once",
        "current_source",
        "reconcile_registration",
        "_sync",
    ],
)
def test_source_registration_and_replay_reject_fork_before_private_files_or_network(
    resources, method
):
    r = resources
    r.node.directory = r.blocked
    reject_in_child(getattr(r.node, method), "ScheduledObservationFactoryRejected")
    assert r.node.pid == os.getpid()


@pytest.mark.parametrize("method", ["preflight", "build"])
def test_factory_rejects_fork_before_fingerprint_and_source_generation(resources, method):
    r = resources
    r.factory._fingerprint = r.blocked
    call = (
        r.factory.preflight
        if method == "preflight"
        else lambda: r.factory.build("TEST-a", {}, [], {})
    )
    reject_in_child(call, "ScheduledObservationFactoryRejected")
    assert not r.factory.built and not r.factory.retained


@pytest.mark.parametrize("method", ["bind_publisher", "read", "initialized", "published"])
def test_outbox_rejects_fork_before_inherited_journal_or_exec(resources, method):
    r = resources
    r.outbox.journal = r.blocked
    if method == "bind_publisher":
        call = partial(r.outbox.bind_publisher, r.blocked, r.blocked)
    elif method == "read":
        call = partial(r.outbox.read, "TEST-session", 1, "a" * 64, published=True)
    else:
        call = partial(getattr(r.outbox, method), "TEST-session", 1, "a" * 64)
    reject_in_child(call, "ObserverOutboxReadRejected")
    assert r.outbox.publisher is None


@pytest.mark.parametrize("method", ["__call__", "_current_helper"])
def test_host_ready_reader_rejects_fork_before_journal_or_host_exec(resources, method):
    r = resources
    r.files.journal = r.blocked
    reject_in_child(getattr(r.files, method), "OriginalRuntimeReadyReadRejected")


@pytest.mark.parametrize(
    "method",
    [
        "current",
        "initialized",
        "dry_run",
        "create_next",
        "recover_creation",
        "read_published_prefix",
        "delete_next",
    ],
)
def test_publisher_even_known_uid_cleanup_rejects_fork_before_inherited_locks(resources, method):
    r = resources
    r.link.journal = r.blocked
    if method == "initialized":
        call = partial(r.link.initialized, {})
    elif method == "read_published_prefix":
        call = partial(r.link.read_published_prefix, "TEST-session", 1, "a" * 64)
    else:
        call = getattr(r.link, method)
    reject_in_child(call, "LivePublisherLinkRejected")
