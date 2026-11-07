"""Real CPU pipes/files, TEST ownership/tmpfs positives; kernel fstatfs is separate."""

# ruff: noqa: F811
import copy
import os

import pytest
from test_runtime_control_transport import certificates  # noqa: F401
from test_runtime_installer_transport import factory  # noqa: F401

from scripts import runtime_installer_transport as transport
from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as native


def pod():
    return dict(
        spec=dict(
            containers=[
                dict(
                    name="installer",
                    volumeMounts=[
                        dict(
                            name="stage",
                            mountPath="/host/var/lib/gpu-platform/runtime-first-stage-test",
                        )
                    ],
                )
            ],
            volumes=[dict(name="stage", emptyDir=dict(sizeLimit="256Mi"))],
        )
    )


def test_pure_plan_changes_only_medium_not_input_mounts_permissions_or_live_Pod():
    original = pod()
    before = copy.deepcopy(original)
    with pytest.raises(ValueError):
        transport.credential_stage_path(original)
    planned = transport.plan_credential_stage(original)
    assert original == before and planned is not original
    assert transport.plan_credential_stage(planned) == planned
    assert (
        transport.credential_stage_path(planned) == "/var/lib/gpu-platform/runtime-first-stage-test"
    )
    planned["spec"]["volumes"][0]["emptyDir"].pop("medium")
    assert planned == before


@pytest.mark.parametrize(
    "fault",
    [
        "disk",
        "huge",
        "missing-limit",
        "hostPath",
        "extra-source",
        "duplicate-volume",
        "duplicate-mount",
        "readOnly",
        "subPath",
        "propagation",
        "relative",
        "traversal",
        "foreign-path",
        "nested-mount",
        "sidecar",
        "init",
        "ephemeral",
    ],
)
def test_unsafe_stage_request_is_rejected(fault):
    p = transport.plan_credential_stage(pod())
    s = p["spec"]
    v = s["volumes"][0]
    m = s["containers"][0]["volumeMounts"][0]
    if fault == "disk":
        v["emptyDir"]["medium"] = ""
    elif fault == "huge":
        v["emptyDir"]["sizeLimit"] = "10Gi"
    elif fault == "missing-limit":
        v["emptyDir"].pop("sizeLimit")
    elif fault == "hostPath":
        v.pop("emptyDir")
        v["hostPath"] = dict(path="/tmp")
    elif fault == "extra-source":
        v["secret"] = dict(secretName="TEST")
    elif fault == "duplicate-volume":
        s["volumes"].append(copy.deepcopy(v))
    elif fault == "duplicate-mount":
        s["containers"][0]["volumeMounts"].append(copy.deepcopy(m))
    elif fault == "readOnly":
        m["readOnly"] = True
    elif fault == "subPath":
        m["subPath"] = "TEST"
    elif fault == "propagation":
        m["mountPropagation"] = "Bidirectional"
    elif fault == "relative":
        m["mountPath"] = "relative"
    elif fault == "traversal":
        m["mountPath"] += "/../other"
    elif fault == "foreign-path":
        m["mountPath"] = "/host/tmp/TEST"
    elif fault == "nested-mount":
        s["containers"][0]["volumeMounts"].append(
            dict(name="disk", mountPath=m["mountPath"] + "/bootstrap.token")
        )
    elif fault == "sidecar":
        s["containers"].append(dict(name="TEST"))
    else:
        s["initContainers" if fault == "init" else "ephemeralContainers"] = [dict(name="TEST")]
    with pytest.raises((ValueError, KeyError)):
        transport.credential_stage_path(p)
    if fault != "disk":
        with pytest.raises((ValueError, KeyError)):
            transport.plan_credential_stage(p)


def wire(expected, stage):
    return startup.packet(
        dict(
            stage=stage,
            target={n: expected[n] for n in ("cluster_uid", "node_uid", "boot_id")},
            attempt_id=expected["attempt_id"],
            executor_subject=expected["executor_subject"],
            user_runtime=dict(
                namespace=dict(name=expected["namespace"], uid=expected["namespace_uid"])
            ),
            bootstrap_token="TEST-not-a-real-credential",
        )
    )


def test_disk_holder_even_with_matching_pinned_spec_cannot_spawn(factory):
    t, row, _, expected = factory()
    row["spec"]["volumes"][0]["emptyDir"].pop("medium")
    t.holder["object"]["spec"] = copy.deepcopy(row["spec"])
    t.pin = t._policy()  # TEST trusted setup
    with pytest.raises(ValueError):
        t.launch_once(lambda: None, expected)
    assert t.child is None and not t.attempted and not (t.directory / "launch-intent.json").exists()


@pytest.mark.parametrize("fault", ["UID", "permission", "stage-path", "callback", "callback-race"])
def test_current_stage_and_permission_recheck_before_any_private_pipe_bytes(factory, fault):
    t, row, events, expected = factory()
    state = {"allowed": True}
    t.check_exec = lambda: state["allowed"]
    t.pin = t._policy()  # TEST setup before launch
    s = t.launch_once(lambda: None, expected)
    stage = s.credential_stage
    if fault == "UID":
        row["metadata"]["uid"] = "00000000-0000-4000-8000-000000000001"
    elif fault == "permission":
        state["allowed"] = False
    elif fault == "stage-path":
        stage += "-foreign"
    elif fault == "callback":
        s.before_send = lambda: None
    else:
        original = t.read_current

        def current():
            s.before_send = lambda: None
            return original()

        t.read_current = current
        t.pin = t._policy()  # TEST same current return; startup callback substitution
    with pytest.raises(ValueError):
        s.send(wire(expected, stage))
    assert not s.write_attempted and not s.sent and t.child.poll() is None


def test_valid_memory_stage_current_pair_sends_once_without_retaining_credential(factory):
    t, _, events, expected = factory()
    s = t.launch_once(lambda: None, expected)
    s.send(wire(expected, s.credential_stage))
    assert s.sent and s.write_attempted and events == ["GET", "SSAR", "GET", "GET", "SSAR", "GET"]
    assert "TEST-not-a-real-credential" not in repr(vars(s))
    with pytest.raises(ValueError):
        s.send(wire(expected, s.credential_stage))


def test_real_kernel_filesystem_query_is_not_a_Pod_medium_claim():
    fd = os.open("/dev/shm", os.O_RDONLY | os.O_DIRECTORY)
    try:
        assert native.stage_filesystem(fd) == 0x01021994
    finally:
        os.close(fd)


@pytest.fixture
def TEST_root_tmpfs(tmp_path, monkeypatch):
    root = tmp_path / "stage"
    root.mkdir(mode=0o700)
    real = os.fstat

    def TEST_stat(fd):
        fields = list(real(fd))
        fields[4] = fields[5] = 0
        return os.stat_result(fields)

    monkeypatch.setattr(native.os, "fstat", TEST_stat)
    monkeypatch.setattr(native, "stage_filesystem", lambda fd: 0x01021994)
    yield root


@pytest.mark.parametrize(
    "leaf", ["bootstrap.token", "operating-server_key.pem", "observation-server_key.pem"]
)
def test_actual_stage_fd_relative_write_exclusive_and_restored_FDs(TEST_root_tmpfs, leaf):
    root = TEST_root_tmpfs
    before = set(os.listdir("/proc/self/fd"))
    with native.credential_stage(root) as (fd, pin):
        receipt = native.stage_write(root, fd, pin, leaf, b"TEST-only")
        assert receipt["pin"]["mode"] == 0o100600 and (root / leaf).read_bytes() == b"TEST-only"
        with pytest.raises(FileExistsError):
            native.stage_write(root, fd, pin, leaf, b"TEST-other")
    assert set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("mode", ["operating", "observation"])
def test_control_TLS_binder_uses_actual_original_stage_writer_and_refuses_restart(
    certificates, TEST_root_tmpfs, monkeypatch, mode
):
    from contextlib import ExitStack

    from gpu_platform_agent.runtime_host_owned_command import _Custody
    from test_runtime_original_observation_frame import execution, material
    from test_runtime_original_operating_frame import execution as operating_execution
    from test_runtime_original_operating_frame import operating_material

    # Root/tmpfs are explicit TEST inputs. The original dirfd/O_EXCL/fsync,
    # custody, PEM parsing, memory TLS handshake and loopback bind are real.
    monkeypatch.setattr(native.os, "geteuid", lambda: 0)
    monkeypatch.setattr(native.os, "getuid", lambda: 0)
    root = TEST_root_tmpfs
    bind = (
        native.bind_original_operating if mode == "operating" else native.bind_original_observation
    )
    value = operating_execution() if mode == "operating" else execution()
    tls = operating_material(certificates) if mode == "operating" else material(certificates)
    before = set(os.listdir("/proc/self/fd"))
    with native.credential_stage(root) as (fd, pin):

        def write(leaf, raw):
            return native.stage_write(root, fd, pin, leaf, raw)

        def current():
            native.stage_current(root, fd, pin)

        with ExitStack() as stack:
            result, client, retained = bind(
                value,
                tls,
                stage=root,
                write=write,
                stack=stack,
                custody=_Custody(stack),
                current=current,
            )
            control = result[mode + "_control"]
            assert control["listener"]["address"][0] == "127.0.0.1"
            assert client is not None and retained.operating is (mode == "operating")
            expected = {
                mode + "-" + field + ".pem"
                for field in (
                    "ca",
                    "server_certificate",
                    "server_key",
                    "controller_certificate",
                    "controller_key",
                )
            }
            assert {p.name for p in root.iterdir()} == expected <= native.STAGE_CONTROL_FILES
            original = {p.name: p.read_bytes() for p in root.iterdir()}
        # Same stage/packet after close is not a new FIRST/replay grant.
        with ExitStack() as stack, pytest.raises(FileExistsError):
            bind(
                value,
                tls,
                stage=root,
                write=write,
                stack=stack,
                custody=_Custody(stack),
                current=current,
            )
        assert {p.name: p.read_bytes() for p in root.iterdir()} == original
    assert set(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("leaf", sorted(native.STAGE_CONTROL_FILES))
def test_control_stage_has_exact_64KiB_limit_before_any_file_write(TEST_root_tmpfs, leaf):
    root = TEST_root_tmpfs
    with native.credential_stage(root) as (fd, pin):
        with pytest.raises(ValueError):
            native.stage_write(root, fd, pin, leaf, b"x" * 65537)
        assert not list(root.iterdir())
        native.stage_write(root, fd, pin, leaf, b"x" * 65536)
        assert (root / leaf).read_bytes() == b"x" * 65536
        with pytest.raises(FileExistsError):
            native.stage_write(root, fd, pin, leaf, b"different")


@pytest.mark.parametrize(
    "leaf",
    [
        "operating-extra.pem",
        "observation-extra.pem",
        "operating-ca.pem.bak",
        "Operating-ca.pem",
        "../operating-ca.pem",
        "/operating-ca.pem",
        "source.key",
        True,
        [],
    ],
)
def test_control_stage_rejects_unknown_names_and_paths_before_any_IO(monkeypatch, leaf):
    monkeypatch.setattr(native.os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    with pytest.raises(ValueError):
        native.stage_write(None, None, None, leaf, b"TEST-only")


@pytest.mark.parametrize("fault", ["disk", "permission", "replacement", "symlink", "closed-FD"])
@pytest.mark.parametrize(
    "leaf", ["bootstrap.token", "operating-server_key.pem", "observation-server_key.pem"]
)
def test_kernel_stage_current_rejection_before_write(
    TEST_root_tmpfs, monkeypatch, fault, tmp_path, leaf
):
    root = TEST_root_tmpfs
    with native.credential_stage(root) as (fd, pin):
        if fault == "disk":
            monkeypatch.setattr(native, "stage_filesystem", lambda fd: 0xEF53)
        elif fault == "permission":
            root.chmod(0o755)
        elif fault in {"replacement", "symlink"}:
            retained = tmp_path / "retained"
            root.rename(retained)
            if fault == "replacement":
                root.mkdir(mode=0o700)
            else:
                root.symlink_to(retained, target_is_directory=True)
        else:
            other = tmp_path / "other"
            other.mkdir(mode=0o700)
            new = os.open(other, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.dup2(new, fd)
            finally:
                os.close(new)
        with pytest.raises((ValueError, OSError)):
            native.stage_write(root, fd, pin, leaf, b"TEST-no-write")
    assert not list(tmp_path.rglob(leaf))


@pytest.mark.parametrize(
    "leaf", ["bootstrap.token", "operating-server_key.pem", "observation-server_key.pem"]
)
def test_path_swap_after_current_cannot_redirect_bytes_to_new_disk_path(
    TEST_root_tmpfs, monkeypatch, tmp_path, leaf
):
    root = TEST_root_tmpfs
    real = os.open
    retained = tmp_path / "original-Memory-TEST"
    with native.credential_stage(root) as (fd, pin):

        def swapped(path, flags, *args, **kwargs):
            if path == leaf and flags & os.O_CREAT:
                root.rename(retained)
                root.mkdir(mode=0o700)
            return real(path, flags, *args, **kwargs)

        monkeypatch.setattr(native.os, "open", swapped)
        with pytest.raises(ValueError):
            native.stage_write(root, fd, pin, leaf, b"TEST-held-Memory-only")
    assert not (root / leaf).exists()
    assert (retained / leaf).read_bytes() == b"TEST-held-Memory-only"


@pytest.mark.parametrize(
    "leaf", ["bootstrap.token", "operating-server_key.pem", "observation-server_key.pem"]
)
def test_partial_write_preserved_no_implicit_retry_or_erasure(TEST_root_tmpfs, monkeypatch, leaf):
    root = TEST_root_tmpfs
    real = os.write
    calls = []

    def partial(fd, data):
        calls.append(1)
        if len(calls) == 1:
            return real(fd, data[:2])
        raise OSError("TEST partial effect")

    with native.credential_stage(root) as (fd, pin):
        with monkeypatch.context() as patch:
            patch.setattr(native.os, "write", partial)
            with pytest.raises(OSError):
                native.stage_write(root, fd, pin, leaf, b"TEST")
        assert (root / leaf).read_bytes() == b"TE"
        with pytest.raises(FileExistsError):
            native.stage_write(root, fd, pin, leaf, b"TEST")


@pytest.mark.parametrize("leaf", ["operating-server_key.pem", "observation-server_key.pem"])
def test_concurrent_control_write_has_one_original_file_not_replacement(TEST_root_tmpfs, leaf):
    from concurrent.futures import ThreadPoolExecutor

    root = TEST_root_tmpfs
    with native.credential_stage(root) as (fd, pin):

        def attempt(data):
            try:
                native.stage_write(root, fd, pin, leaf, data)
                return data
            except FileExistsError:
                return None

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(attempt, (b"TEST-one", b"TEST-two")))
        assert results.count(None) == 1
        assert (root / leaf).read_bytes() == next(data for data in results if data is not None)


def test_main_rejects_nonMemory_before_decoding_or_writing_any_credential(tmp_path, monkeypatch):
    import io
    import json

    root = tmp_path / "stage"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(
        native.sys,
        "stdin",
        type(
            "TESTInput",
            (),
            dict(
                buffer=io.BytesIO(
                    json.dumps(dict(stage=str(root), bootstrap_token="TEST-not-secret")).encode()
                    + b"\n"
                )
            ),
        )(),
    )
    with pytest.raises(ValueError):
        native.main()
    assert not list(root.iterdir())
