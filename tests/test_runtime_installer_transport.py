"""Real disposable CPU process/pipe; Kubernetes/native facts are TEST only."""

import copy
import json
import os
import sys
import threading
from uuid import uuid4

import pytest

from scripts import runtime_installer_transport as module


@pytest.fixture
def factory(tmp_path):
    owned = []

    def make():
        pod = dict(
            apiVersion="v1",
            kind="Pod",
            metadata=dict(name="test-holder", namespace="test-system"),
            spec=dict(
                nodeName="test-node",
                containers=[
                    dict(
                        name="installer",
                        image="TEST-only",
                        volumeMounts=[
                            dict(
                                name="stage",
                                mountPath="/host/var/lib/gpu-platform/runtime-first-stage-test",
                            )
                        ],
                    )
                ],
                volumes=[dict(name="stage", emptyDir=dict(medium="Memory", sizeLimit="256Mi"))],
            ),
        )
        holder = dict(uid=str(uuid4()), object=pod, image_id="sha256:" + "a" * 64)
        row = dict(
            pod,
            metadata=dict(pod["metadata"], uid=holder["uid"]),
            status=dict(
                phase="Running",
                containerStatuses=[
                    dict(
                        name="installer",
                        ready=True,
                        restartCount=0,
                        imageID=holder["image_id"],
                        state=dict(running=dict(startedAt="TEST-only")),
                    )
                ],
            ),
        )
        events = []

        def current():
            events.append("GET")
            return copy.deepcopy(row)

        def access():
            events.append("SSAR")
            return True

        # Fake kubectl executable: an actual local process with binary pipes.
        base = (sys.executable, "-I", "-u", "-c", "import sys;sys.stdin.buffer.read()")
        transport = module.OriginalInstallerTransport(
            base,
            (),
            holder,
            current,
            access,
            "/var/lib/gpu-platform/runtime-pilot-test",
            tmp_path / str(uuid4()),
        )
        owned.append(transport)
        expected = dict(
            cluster_uid=str(uuid4()),
            node_uid=str(uuid4()),
            boot_id=str(uuid4()),
            namespace="test-user",
            namespace_uid=str(uuid4()),
            executor_subject="system:serviceaccount:test-user:agent-execution",
            attempt_id=str(uuid4()),
        )
        return transport, row, events, expected

    yield make
    for transport in owned:
        if transport.child is not None:
            # Explicit TEST owner cleanup only; production never auto-terminates.
            transport.child.stdin.close()
            transport.child.wait(timeout=5)
            transport.child.stdout.close()


def test_direct_original_child_once_and_private_intent(factory):
    transport, _, events, expected = factory()
    startup = transport.launch_once(lambda: None, expected)
    assert startup.port.child is transport.child and not transport.child.text_mode
    assert events == ["GET", "SSAR", "GET"]
    assert transport.child.poll() is None
    intent = json.loads((transport.directory / "launch-intent.json").read_bytes())
    assert intent["automatic_retry"] is False and intent["credentials_recorded"] is False
    assert os.stat(transport.directory / "stderr.private.log").st_mode & 0o777 == 0o600
    argv = transport.child.args
    assert argv[-1] == module.LAUNCHER and "-t" not in argv
    assert argv[-8:] == (
        "chroot",
        "/host",
        transport.prefix + "/python/bin/python",
        "-I",
        "-B",
        "-u",
        "-c",
        module.LAUNCHER,
    )
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child.poll() is None


@pytest.mark.parametrize(
    "fault", ["uid", "namespace", "deletion", "spec", "phase", "ready", "restart", "image", "state"]
)
def test_changed_current_holder_rejected_before_spawn(factory, fault):
    transport, row, _, expected = factory()
    status = row["status"]["containerStatuses"][0]
    if fault == "uid":
        row["metadata"]["uid"] = str(uuid4())
    elif fault == "namespace":
        row["metadata"]["namespace"] = "foreign"
    elif fault == "deletion":
        row["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "spec":
        row["spec"] = dict(row["spec"], hostNetwork=True)
    elif fault == "phase":
        row["status"]["phase"] = "Pending"
    elif fault == "ready":
        status["ready"] = False
    elif fault == "restart":
        status["restartCount"] = 1
    elif fault == "image":
        status["imageID"] = "sha256:" + "b" * 64
    else:
        status["state"] = dict(terminated=dict(exitCode=0))
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child is None and not transport.attempted


def test_access_race_and_denial(factory):
    transport, row, _, expected = factory()

    def access():
        row["metadata"]["uid"] = str(uuid4())
        return True

    transport.check_exec = access
    transport.pin = transport._policy()  # TEST trusted setup
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert not transport.attempted
    transport.check_exec = lambda: False
    transport.pin = transport._policy()
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child is None


def test_spawn_failure_poisoned_no_retry_or_reopen(factory, monkeypatch):
    transport, _, _, expected = factory()
    calls = []

    def fail(*args, **kwargs):
        calls.append(1)
        raise OSError("TEST launch outcome")

    monkeypatch.setattr(module.subprocess, "Popen", fail)
    with pytest.raises(OSError):
        transport.launch_once(lambda: None, expected)
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert calls == [1] and transport.attempted
    with pytest.raises(FileExistsError):
        module.OriginalInstallerTransport(
            transport.base,
            (),
            transport.holder,
            transport.read_current,
            transport.check_exec,
            transport.prefix,
            transport.directory,
        )


def test_adapter_failure_retains_actual_child(factory, monkeypatch):
    transport, _, _, expected = factory()

    def fail(*args, **kwargs):
        raise ValueError("TEST adapter failure")

    monkeypatch.setattr(module, "OriginalInstallerStartup", fail)
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child.poll() is None and transport.startup is None
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child.poll() is None


def test_mutation_thread_and_invalid_input_rejected(factory):
    transport, _, _, expected = factory()
    errors = []

    def other_thread():
        try:
            transport.current()
        except ValueError:
            errors.append(True)

    thread = threading.Thread(target=other_thread)
    thread.start()
    thread.join()
    assert errors == [True]
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, {}, timeout=30)
    assert not transport.attempted
    transport.holder["uid"] = str(uuid4())
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child is None
