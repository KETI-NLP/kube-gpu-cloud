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

    def make(*, declared=False):
        pod = dict(
            apiVersion="v1",
            kind="Pod",
            metadata=dict(
                name="test-holder",
                namespace="test-system",
                **(
                    {
                        "labels": {"gpu-platform.dev/verification": "TEST-fixed"},
                        "annotations": {"gpu-platform.dev/test-policy": "TEST-fixed"},
                    }
                    if declared
                    else {}
                ),
            ),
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


def calico(row, *, ipv6=False):
    values = ["10.42.1.10/32"] + (["fd12::1/128"] if ipv6 else [])
    row["metadata"]["annotations"] = dict(
        row["metadata"].get("annotations", {}),
        **{
            module.CALICO + "containerID": "a" * 64,
            module.CALICO + "podIP": values[0],
            module.CALICO + "podIPs": ",".join(values),
        },
    )
    row["status"]["podIP"] = values[0].split("/")[0]
    row["status"]["podIPs"] = [{"ip": value.split("/")[0]} for value in values]


@pytest.mark.parametrize("ipv6", [False, True])
def test_post_create_calico_status_preserves_original_create_and_launches_once(factory, ipv6):
    transport, row, events, expected = factory(declared=True)
    original = copy.deepcopy(transport.holder)
    transport.current()  # First read need not contain CNI status yet.
    assert transport.network_pin is None
    calico(row, ipv6=ipv6)
    before = copy.deepcopy(row)
    startup = transport.launch_once(lambda: None, expected)
    assert startup.port.child is transport.child and transport.child.poll() is None
    assert row == before and transport.holder == original
    assert transport.network_pin == module.holder_metadata(original["object"], row)
    transport.current()
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert events.count("SSAR") == 1


@pytest.mark.parametrize(
    "fault",
    [
        "unknown",
        "input",
        "security",
        "label",
        "partial",
        "cid",
        "cid-type",
        "empty",
        "whitespace",
        "prefix",
        "multicast",
        "primary",
        "status-primary",
        "status-list",
        "status-missing",
        "duplicate-family",
        "more-than-two",
        "too-large",
    ],
)
def test_only_complete_current_calico_status_allowed_before_any_spawn(factory, fault):
    transport, row, events, expected = factory(declared=True)
    calico(row)
    a = row["metadata"]["annotations"]
    if fault == "unknown":
        a["other.example/runtime"] = "TEST-not-reviewed"
    elif fault == "input":
        a[module.CALICO + "ipv4pools"] = '["TEST-new-pool"]'
    elif fault == "security":
        a["gpu-platform.dev/test-policy"] = "TEST-changed"
    elif fault == "label":
        row["metadata"]["labels"] = {"gpu-platform.dev/verification": "changed"}
    elif fault == "partial":
        a.pop(module.CALICO + "podIP")
    elif fault == "cid":
        a[module.CALICO + "containerID"] = "g" * 64
    elif fault == "cid-type":
        a[module.CALICO + "containerID"] = ["TEST"]
    elif fault == "empty":
        a[module.CALICO + "podIPs"] = ""
    elif fault == "whitespace":
        a[module.CALICO + "podIPs"] += " "
    elif fault == "prefix":
        a[module.CALICO + "podIP"] = a[module.CALICO + "podIPs"] = "10.42.1.10/24"
    elif fault == "multicast":
        a[module.CALICO + "podIP"] = a[module.CALICO + "podIPs"] = "224.0.0.1/32"
    elif fault == "primary":
        a[module.CALICO + "podIP"] = "10.42.1.11/32"
    elif fault == "status-primary":
        row["status"]["podIP"] = "10.42.1.11"
    elif fault == "status-list":
        row["status"]["podIPs"] = [{"ip": "10.42.1.11"}]
    elif fault == "status-missing":
        row["status"].pop("podIPs")
    elif fault == "duplicate-family":
        a[module.CALICO + "podIPs"] += ",10.42.1.11/32"
    elif fault == "more-than-two":
        a[module.CALICO + "podIPs"] += ",fd12::1/128,10.42.1.11/32"
    else:
        a[module.CALICO + "podIPs"] = "1" * 129
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert transport.child is None and not transport.attempted and transport.network_pin is None
    assert events == ["GET"]


@pytest.mark.parametrize("fault", ["absent", "cid", "ip", "mutable-return", "access-race"])
def test_first_checked_network_snapshot_cannot_change_across_lifetime_or_access(factory, fault):
    transport, row, _, expected = factory(declared=True)
    calico(row)
    readback = transport.current()
    first_pin = transport.network_pin
    if fault == "mutable-return":
        readback["metadata"]["annotations"][module.CALICO + "containerID"] = "b" * 64
        transport.current()
        assert transport.network_pin == first_pin
        return
    if fault == "access-race":

        def access():
            row["metadata"]["annotations"][module.CALICO + "containerID"] = "b" * 64
            return True

        transport.check_exec = access
        transport.pin = transport._policy()  # TEST trusted setup; network pin is not reset.
    elif fault == "absent":
        row["metadata"]["annotations"] = {
            k: v for k, v in row["metadata"]["annotations"].items() if k not in module.CALICO_STATUS
        }
    elif fault == "cid":
        row["metadata"]["annotations"][module.CALICO + "containerID"] = "b" * 64
    else:
        a = row["metadata"]["annotations"]
        a[module.CALICO + "podIP"] = a[module.CALICO + "podIPs"] = "10.42.1.11/32"
        row["status"]["podIP"] = "10.42.1.11"
        row["status"]["podIPs"] = [{"ip": "10.42.1.11"}]
    with pytest.raises(ValueError):
        transport.launch_once(lambda: None, expected)
    assert (
        transport.child is None and not transport.attempted and transport.network_pin == first_pin
    )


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
