"""Real durable journal/PG/API; every CUDA call is an explicit synthetic fixture."""

import copy
import ctypes as c
import hashlib
import json
import os
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.postgres.database import PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform_agent import incident_cuda_probe as cuda
from gpu_platform_agent import incident_driver as native
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_driver as contract
from gpu_platform_evidence.node_observation import public_key
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_maintenance import transitions
from test_quota_accounting import query
from test_runtime_allocation_head_api import APITransport
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


class Function:
    def __init__(self, library, name):
        self.library, self.name = library, name

    def __call__(self, *args):
        lib, name = self.library, self.name
        lib.calls.append(name)
        if name == lib.fault:
            return 999
        if name == "cuDriverGetVersion":
            args[0]._obj.value = 12090
        elif name == "cuDeviceGetCount":
            args[0]._obj.value = 1
        elif name == "cuDeviceGet":
            args[0]._obj.value = 0
        elif name == "cuDeviceGetUuid_v2":
            args[0]._obj[:] = UUID(lib.device["uuid"][4:]).bytes
        elif name == "cuDeviceGetPCIBusId":
            args[0].value = lib.device["pci"].encode()
        elif name == "cuCtxCreate_v2":
            args[0]._obj.value = 123
        elif name == "cuMemAlloc_v2":
            args[0]._obj.value = 456
        elif name == "cuMemcpyDtoH_v2":
            c.memset(args[0], 0 if lib.fault == "pattern" else 0xA5, args[2])
        return 0


class Library:
    def __init__(self, binding, fault=None):
        self.device, self.fault, self.calls = copy.deepcopy(binding["devices"][0]), fault, []
        for name in cuda.signatures():
            setattr(self, name, Function(self, name))


@pytest.fixture
def sample_binding():
    return dict(
        profile=contract.PROFILE,
        maintenance_id=str(uuid4()),
        maintenance_sha256="a" * 64,
        plan_sha256="b" * 64,
        quarantine_sha256="c" * 64,
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=str(uuid4()),
        after_sha256="d" * 64,
        maintenance_head="e" * 64,
        source_id=str(uuid4()),
        source_epoch=str(uuid4()),
        source_revision=1,
        source_registration_sha256="f" * 64,
        public_key=public_key("a" * 64),
        library="/usr/lib/x86_64-linux-gnu/libcuda.so.580.0",
        library_sha256="a" * 64,
        devices=[dict(uuid="GPU-" + str(uuid4()), pci="0000:00:00.0", major=195, minor=0)],
    )


@pytest.fixture
def driver_case(h, maintenance_case, monkeypatch, tmp_path):
    case = maintenance_case
    _, body = transitions(h, case, monkeypatch)
    anchor = case["manager"].observe(
        h.operator, case["row"]["id"], body, case["revision"], "observe"
    )
    manager = ServingIncidentDriverService(h.db.uow)
    view = manager.read(h.operator, case["row"]["id"])
    assert len(view["inputs"]) == 2 and not view["probe_current"]
    with open("/usr/bin/true", "rb") as stream:
        binary_sha = hashlib.sha256(stream.read()).hexdigest()
    bindings, paths, remotes = [], [], []
    for index, node in enumerate(view["inputs"]):
        binding, _ = native.selected(
            view,
            node["scope"]["node_uid"],
            "/usr/lib/x86_64-linux-gnu/libcuda.so.580.0",
            binary_sha,
        )
        bindings.append(binding)
        paths.append(tmp_path / f"probe-{index}")
        remotes.append(
            native.DriverProbeRemote(
                AuthorityRemote(
                    "release", "http://127.0.0.1", h.operator, opener=APITransport(h.client)
                ),
                case["row"]["id"],
            )
        )
    original_opened = native.opened

    @contextmanager
    def fixture_elf(path, **kwargs):
        # Root ELF is /usr/bin/true; no GPU library is ever loaded by parent tests.
        with original_opened("/usr/bin/true", **kwargs) as fd:
            yield fd

    monkeypatch.setattr(native, "opened", fixture_elf)
    monkeypatch.setattr(native, "persistent_store", lambda journal: journal._paths_current())
    # No real device FD, CUDA call or cgroup permission is used by this fixture.
    monkeypatch.setattr(native, "device_access", lambda binding: None)
    monkeypatch.setattr(
        native.native,
        "host_snapshot",
        lambda b: next(
            n["host"] for n in view["inputs"] if n["scope"]["node_uid"] == b["node_uid"]
        ),
    )
    libraries = []

    def synthetic_child(fd, binding, node):
        library = Library(binding)
        libraries.append(library)
        return cuda.exercise(library, binding, lambda: None)

    monkeypatch.setattr(native, "run_child", synthetic_child)
    return dict(
        case=case,
        manager=manager,
        view=view,
        anchor=anchor,
        bindings=bindings,
        paths=paths,
        remotes=remotes,
        libraries=libraries,
    )


def bundles(f):
    return [
        native.probe(path, binding, key, remote, create=True)
        for path, binding, key, remote in zip(
            f["paths"], f["bindings"], f["case"]["keys"], f["remotes"], strict=True
        )
    ]


def retain(h, f, journals, key="retain"):
    return f["manager"].retain(
        h.operator,
        f["case"]["row"]["id"],
        dict(journals=journals, reason="TEST own-context probe"),
        f["case"]["revision"],
        key,
    )


def test_native_signed_probe_real_API_restart_and_independent_review_never_refunds(h, driver_case):
    f, before = driver_case, accounting(h)
    journals = bundles(f)
    assert all(len(lib.calls) == 13 for lib in f["libraries"])
    for path, binding, key, remote, journal in zip(
        f["paths"], f["bindings"], f["case"]["keys"], f["remotes"], journals, strict=True
    ):
        assert native.probe(path, binding, key, remote) == journal
        assert contract.replay(journal, binding, public_key(key))["probe"] is not None
    assert len(f["libraries"]) == 2
    saved = retain(h, f, journals)
    assert saved["state"] == "DriverProbeRetained"
    assert retain(h, f, journals) == saved
    restarted = ServingIncidentDriverService(h.db.uow)
    assert restarted.read(h.operator, f["case"]["row"]["id"])["probe_current"]
    values = dict(probe_id=saved["id"], receipt_sha256=digest(saved), reason="TEST independent")
    with pytest.raises(Problem):
        restarted.review(h.operator, f["case"]["row"]["id"], values, f["case"]["revision"], "self")
    with h.db.uow() as u:
        reviewer = UserWorkloadService.actor(u, h.bob)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    reviewed = restarted.review(
        h.bob, f["case"]["row"]["id"], values, f["case"]["revision"], "review"
    )
    assert reviewed["state"] == "DriverProbeReviewed" and not reviewed["device_reaccepted"]
    assert not reviewed["reservation_released"] and not reviewed["credit_hold_released"]
    assert accounting(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "cuInit",
        "cuCtxCreate_v2",
        "cuMemAlloc_v2",
        "cuMemsetD8_v2",
        "cuMemcpyDtoH_v2",
        "pattern",
        "cuMemFree_v2",
        "cuCtxDestroy_v2",
    ],
)
def test_CUDA_failure_never_returns_positive_and_disposes_only_owned_handles(sample_binding, fault):
    binding = sample_binding
    library = Library(binding, fault)
    with pytest.raises(ValueError):
        cuda.exercise(library, binding, lambda: None)
    assert library.calls.count("cuMemFree_v2") <= 1
    assert library.calls.count("cuCtxDestroy_v2") <= 1
    if "cuMemAlloc_v2" in library.calls and fault != "cuCtxCreate_v2":
        assert library.calls[-1] == "cuCtxDestroy_v2"


def test_current_revocation_after_context_create_still_destroys_owned_context(sample_binding):
    binding = sample_binding
    library = Library(binding)

    def current():
        if "cuCtxCreate_v2" in library.calls:
            raise RuntimeError("TEST revoked")

    with pytest.raises(ValueError):
        cuda.exercise(library, binding, current)
    assert "cuMemAlloc_v2" not in library.calls and library.calls[-1] == "cuCtxDestroy_v2"


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "directory-owner",
        "directory-writable",
        "missing",
        "denied",
        "symlink",
        "regular",
        "owner",
        "hardlink",
        "major",
        "minor",
        "replaced",
        "fd-changed",
    ],
)
def test_device_access_checks_real_FD_rights_and_identity_without_CUDA(
    sample_binding, monkeypatch, fault
):
    actual_os = os
    calls, opened_fds, closed_fds = [], [], []
    infos = {}

    def info(mode, inode, major=195, minor=0):
        return SimpleNamespace(
            st_mode=mode,
            st_uid=0,
            st_dev=11,
            st_ino=inode,
            st_nlink=1,
            st_size=0,
            st_mtime_ns=1,
            st_ctime_ns=1,
            st_rdev=actual_os.makedev(major, minor),
        )

    root = info(stat.S_IFDIR | 0o755, 71)
    if fault == "directory-owner":
        root.st_uid = 123
    if fault == "directory-writable":
        root.st_mode |= 0o002

    @contextmanager
    def directory(path, *, directory):
        assert path == "/dev" and directory
        yield 71

    def opening(name, flags, *, dir_fd):
        assert dir_fd == 71 and flags == (
            actual_os.O_RDWR | actual_os.O_NONBLOCK | actual_os.O_NOFOLLOW | actual_os.O_CLOEXEC
        )
        calls.append(name)
        if fault in {"missing", "denied", "symlink"} and name == "nvidia0":
            raise OSError({"missing": 2, "denied": 1, "symlink": 40}[fault], "TEST")
        fd = 72 + len(opened_fds)
        opened_fds.append(fd)
        major, minor = {"nvidiactl": (195, 255), "nvidia-uvm": (237, 0), "nvidia0": (195, 0)}[name]
        observed = info(stat.S_IFCHR | 0o666, fd, major, minor)
        if name == "nvidia0":
            if fault == "regular":
                observed.st_mode = stat.S_IFREG | 0o666
            if fault == "owner":
                observed.st_uid = 123
            if fault == "hardlink":
                observed.st_nlink = 2
            if fault == "major":
                observed.st_rdev = actual_os.makedev(196, 0)
            if fault == "minor":
                observed.st_rdev = actual_os.makedev(195, 1)
        infos[fd] = name, observed
        return fd

    observations = {}

    def fstat(fd):
        if fd == 71:
            return root
        name, observed = infos[fd]
        observations[fd] = observations.get(fd, 0) + 1
        if fault == "fd-changed" and name == "nvidia0" and observations[fd] > 1:
            return SimpleNamespace(**(vars(observed) | dict(st_ino=999)))
        return observed

    def path_stat(name, *, dir_fd, follow_symlinks):
        assert dir_fd == 71 and follow_symlinks is False
        observed = next(i for n, i in infos.values() if n == name)
        if fault == "replaced" and name == "nvidia0":
            return SimpleNamespace(**(vars(observed) | dict(st_ino=999)))
        return observed

    monkeypatch.setattr(native, "opened", directory)
    monkeypatch.setattr(
        native,
        "os",
        SimpleNamespace(
            open=opening,
            close=closed_fds.append,
            fstat=fstat,
            stat=path_stat,
            major=actual_os.major,
            minor=actual_os.minor,
            **{
                n: getattr(actual_os, n)
                for n in ("O_RDWR", "O_NONBLOCK", "O_NOFOLLOW", "O_CLOEXEC")
            },
        ),
    )
    if fault is None:
        assert native.device_access(sample_binding) is None
    else:
        with pytest.raises(ValueError, match="^IncidentDriverDeviceAccessUnavailable$"):
            native.device_access(sample_binding)
    assert closed_fds == opened_fds  # Including the failing identity's FD.
    assert calls == (
        []
        if fault in {"directory-owner", "directory-writable"}
        else ["nvidiactl", "nvidia-uvm", "nvidia0"]
    )


def test_device_confinement_rejects_before_dispatch_and_empty_journal_can_resume(
    h, driver_case, monkeypatch
):
    f = driver_case
    path, binding, key, remote = (
        f["paths"][0],
        f["bindings"][0],
        f["case"]["keys"][0],
        f["remotes"][0],
    )
    before = accounting(h)

    def denied(_):
        raise ValueError("IncidentDriverDeviceAccessUnavailable")

    monkeypatch.setattr(native, "device_access", denied)
    with pytest.raises(ValueError, match="DeviceAccessUnavailable"):
        native.probe(path, binding, key, remote, create=True)
    with SignedDispatchJournal(path, binding, key, contract=contract) as journal:
        assert journal.state()["sequence"] == 0 and journal.bundle()["records"] == []
    with pytest.raises(ValueError, match="DeviceAccessUnavailable"):
        native.probe(path, binding, key, remote)
    assert f["libraries"] == [] and accounting(h) == before
    monkeypatch.setattr(native, "device_access", lambda _: None)
    bundle = native.probe(path, binding, key, remote)  # Same empty store, no CUDA was dispatched.
    assert contract.replay(bundle, binding, public_key(key))["sequence"] == 2
    assert len(f["libraries"]) == 1 and accounting(h) == before


@pytest.mark.parametrize("failure", ["timeout", "post-check", "dispatch-reply", "result-reply"])
def test_local_failure_and_commit_response_loss_never_reissues_probe(
    h, driver_case, monkeypatch, failure
):
    f = driver_case
    original_append, original_child = SignedDispatchJournal.append, native.run_child
    if failure == "timeout":

        def timeout(*args):
            raise subprocess.TimeoutExpired("TEST child", 45)

        monkeypatch.setattr(native, "run_child", timeout)
    elif failure == "post-check":

        def changed(*args):
            value = original_child(*args)
            f["remotes"][0].transport.token = "TEST revoked"
            return value

        monkeypatch.setattr(native, "run_child", changed)
    else:

        def lost(self, kind, *args, **kwargs):
            result = original_append(self, kind, *args, **kwargs)
            if kind == (
                "DriverProbeDispatch" if failure == "dispatch-reply" else "DriverProbeCompleted"
            ):
                raise OSError("TEST lost commit response")
            return result

        monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    path, binding, key, remote = (
        f["paths"][0],
        f["bindings"][0],
        f["case"]["keys"][0],
        f["remotes"][0],
    )
    before = accounting(h)
    with pytest.raises((ValueError, OSError, subprocess.TimeoutExpired)):
        native.probe(path, binding, key, remote, create=True)
    count = len(f["libraries"])
    if failure == "result-reply":
        assert (
            native.probe(path, binding, key, remote)["records"][-1]["body"]["kind"]
            == "DriverProbeCompleted"
        )
    else:
        with pytest.raises(ValueError):
            native.probe(path, binding, key, remote)
    assert len(f["libraries"]) == count and accounting(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "signature",
        "prefix",
        "scope",
        "missing",
        "cleanup",
        "device",
        "caller-flags",
        "bool-status",
        "bool-device",
    ],
)
def test_invalid_probe_never_creates_central_receipt_or_financial_change(h, driver_case, fault):
    f = driver_case
    journals = bundles(f)
    if fault == "signature":
        journals[0]["records"][1]["signature"] = "0" * 128
    elif fault == "prefix":
        journals[0]["records"] = journals[0]["records"][1:]
    elif fault == "scope":
        journals[0]["scope"]["plan_sha256"] = "f" * 64
    elif fault == "missing":
        journals[0] = {}
    elif fault == "cleanup":
        journals[0]["records"][1]["body"]["payload"]["devices"][0]["calls"].pop()
    elif fault == "device":
        journals[0]["scope"]["devices"][0]["pci"] = "0000:ff:00.0"
    elif fault == "bool-status":
        journals[0]["records"][1]["body"]["payload"]["devices"][0]["calls"][0]["status"] = False
    elif fault == "bool-device":
        journals[0]["records"][1]["body"]["payload"]["devices"][0]["device"]["minor"] = False
    else:
        journals[0]["records"][1]["body"]["release_verified"] = True
    if fault in {"cleanup", "caller-flags", "bool-status", "bool-device"}:
        previous = "0" * 64
        for number, record in enumerate(journals[0]["records"], 1):
            body = record["body"]
            body.update(
                sequence=number, previous_hash=previous, payload_sha256=digest(body["payload"])
            )
            journals[0]["records"][number - 1] = contract.signed(
                f["case"]["keys"][0], contract.JOURNAL, body
            )
            previous = digest(journals[0]["records"][number - 1])
    before = accounting(h)
    with pytest.raises(Problem):
        retain(h, f, journals)
    assert accounting(h) == before
    assert f["manager"].read(h.operator, f["case"]["row"]["id"])["probe"] is None


def test_concurrent_retention_audit_rollback_and_lost_central_reply(h, driver_case, monkeypatch):
    f, before = driver_case, accounting(h)
    journals = bundles(f)
    with monkeypatch.context() as patch:
        patch.setattr(
            Operations, "audit", lambda *args: (_ for _ in ()).throw(RuntimeError("TEST audit"))
        )
        with pytest.raises(RuntimeError):
            retain(h, f, journals)
    assert f["manager"].read(h.operator, f["case"]["row"]["id"])["probe"] is None
    original = PgUnitOfWork.commit
    with monkeypatch.context() as patch:

        def lost(self):
            original(self)
            raise OSError("TEST committed response lost")

        patch.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(OSError):
            retain(h, f, journals)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: h.db.run(lambda: retain(h, f, journals)), range(4)))
    assert all(v == values[0] for v in values)
    assert accounting(h) == before


def test_source_revocation_stales_probe_but_history_remains_and_no_native_retry(h, driver_case):
    f = driver_case
    journals = bundles(f)
    saved = retain(h, f, journals)
    query(h, "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1")
    view = f["manager"].read(h.operator, f["case"]["row"]["id"])
    assert view["probe"] == saved and not view["inputs"] and not view["probe_current"]
    assert retain(h, f, journals) == saved
    with pytest.raises(Problem):
        f["manager"].review(
            h.operator,
            f["case"]["row"]["id"],
            dict(probe_id=saved["id"], receipt_sha256=digest(saved), reason="TEST stale"),
            f["case"]["revision"],
            "stale-review",
        )


def test_probe_CLI_status_and_read_do_not_expose_private_key(h, driver_case, tmp_path, monkeypatch):
    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    f = driver_case
    row = f["case"]["row"]
    app = typer.Typer()
    register_serving_cli(
        app,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    result = CliRunner().invoke(
        app,
        [
            "serving",
            "incident-driver-probe",
            row["id"],
        ],
    )
    assert result.exit_code == 0, result.output
    assert len(json.loads(result.output)["inputs"]) == 2
    response = h.client.get(
        f"/api/v1/user-serving-deployments/{row['id']}/incident/driver-probe",
        headers={"Authorization": "Bearer " + h.operator},
    )
    assert response.status_code == 200 and f["case"]["keys"][0] not in response.text
    assert response.json()["inputs"][0]["scope"]["public_key"] == public_key(f["case"]["keys"][0])
    assert canonical(response.json()) and digest(response.json())
    journals = bundles(f)
    binding_path, key_path, output = (
        tmp_path / "binding.json",
        tmp_path / "key",
        tmp_path / "status.json",
    )
    binding_path.write_bytes(canonical(f["bindings"][0]))
    binding_path.chmod(0o600)
    key_path.write_text(f["case"]["keys"][0])
    key_path.chmod(0o600)
    monkeypatch.setattr(
        native.sys,
        "argv",
        [
            "incident-driver",
            "status",
            "--directory",
            str(f["paths"][0]),
            "--binding",
            str(binding_path),
            "--key-file",
            str(key_path),
            "--output",
            str(output),
        ],
    )
    native.main()
    assert json.loads(output.read_bytes()) == journals[0]
    assert f["case"]["keys"][0].encode() not in output.read_bytes()
    # Exercise real official client/CLI POST routes over the same ASGI transport.
    retain_path = tmp_path / "retain.json"
    retain_path.write_bytes(canonical(dict(journals=journals, reason="TEST CLI retain")))
    retained = CliRunner().invoke(
        app,
        [
            "serving",
            "incident-driver-retain",
            row["id"],
            str(retain_path),
            "--revision",
            str(f["case"]["revision"]),
            "--key",
            "cli-retain",
        ],
    )
    assert retained.exit_code == 0, retained.output
    saved = json.loads(retained.output)
    promote(h, h.bob)
    reviewer_cli = typer.Typer()
    register_serving_cli(
        reviewer_cli,
        lambda _: Client("http://testserver", h.bob, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    review_path = tmp_path / "review.json"
    review_path.write_bytes(
        canonical(
            dict(probe_id=saved["id"], receipt_sha256=digest(saved), reason="TEST CLI review")
        )
    )
    reviewed = CliRunner().invoke(
        reviewer_cli,
        [
            "serving",
            "incident-driver-review",
            row["id"],
            str(review_path),
            "--revision",
            str(f["case"]["revision"]),
            "--key",
            "cli-review",
        ],
    )
    assert reviewed.exit_code == 0, reviewed.output
    assert json.loads(reviewed.output)["state"] == "DriverProbeReviewed"
    assert f["case"]["keys"][0] not in reviewed.output


def test_worker_rewinds_inherited_library_fd_and_never_loads_real_CUDA(sample_binding, monkeypatch):
    binding = sample_binding
    expected = dict(boot_id=binding["boot_id"], test="synthetic host")
    binding["after_sha256"] = digest(expected)
    with open("/usr/bin/true", "rb") as stream:
        binding["library_sha256"] = hashlib.sha256(stream.read()).hexdigest()
        os.lseek(stream.fileno(), 128, os.SEEK_SET)
        monkeypatch.setattr(cuda.host, "host_snapshot", lambda _: expected)
        monkeypatch.setattr(cuda.host, "_read", lambda *args: binding["boot_id"].encode())
        monkeypatch.setattr(
            cuda,
            "os",
            SimpleNamespace(
                getuid=lambda: 0,
                getgid=lambda: 0,
                getpid=os.getpid,
                lseek=os.lseek,
                SEEK_SET=os.SEEK_SET,
                RTLD_NOW=os.RTLD_NOW,
                RTLD_LOCAL=os.RTLD_LOCAL,
            ),
        )

        class Loaded(Library):
            def __init__(self, *args, **kwargs):
                super().__init__(binding)

        monkeypatch.setattr(cuda.c, "CDLL", Loaded)
        value = cuda.worker(stream.fileno(), binding, {}, expected)
        assert contract.result(value, binding) == value


def test_tmp_key_cannot_authorize_driver_probe_even_when_private(tmp_path):
    key = tmp_path / "key"
    key.write_text("a" * 64)
    key.chmod(0o600)
    with pytest.raises(ValueError):
        native.read_key(key, persistent=True)


def test_child_command_is_fixed_and_contains_no_key_or_operator_credential(
    sample_binding, monkeypatch
):
    binding = sample_binding
    value = cuda.exercise(Library(binding), binding, lambda: None)
    calls = []

    def execute(argv, **kwargs):
        calls.append((argv, kwargs))
        return SimpleNamespace(returncode=0, stdout=canonical(value))

    monkeypatch.setattr(native.subprocess, "run", execute)
    node = dict(maintenance_scope={"TEST": "scope"}, host={"TEST": "host"})
    assert native.run_child(17, binding, node) == value
    argv, options = calls[0]
    assert argv == [
        native.sys.executable,
        "-I",
        "-B",
        "-m",
        "gpu_platform_agent.incident_cuda_probe",
        "17",
    ]
    assert options["timeout"] == 45 and options["pass_fds"] == (17,) and options["close_fds"]
    assert options["env"] == {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    assert set(json.loads(options["input"])) == {
        "binding",
        "maintenance_scope",
        "host",
        "parent_pid",
    }
    assert json.loads(options["input"])["parent_pid"] == os.getpid()
    assert not {"key", "token", "credential"} & set(json.loads(options["input"]))


@pytest.mark.parametrize("fault", ["uuid", "pci", "pid"])
def test_wrong_device_or_process_cannot_use_a_context(sample_binding, monkeypatch, fault):
    binding = sample_binding
    library = Library(binding)
    if fault == "uuid":
        library.device["uuid"] = "GPU-" + str(uuid4())
    elif fault == "pci":
        library.device["pci"] = "0000:ff:00.0"
    else:
        real_pid = os.getpid
        monkeypatch.setattr(
            cuda, "os", SimpleNamespace(getpid=lambda: real_pid() + int(bool(library.calls)))
        )
    with pytest.raises(ValueError):
        cuda.exercise(library, binding, lambda: None)
    assert "cuCtxCreate_v2" not in library.calls


def promote(h, credential):
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, credential)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (actor.id,),
    )


def test_maintenance_review_keeps_probe_anchor_stable_but_contributor_cannot_review_probe(
    h, driver_case
):
    f = driver_case
    journals = bundles(f)
    promote(h, h.bob)
    f["case"]["manager"].review(
        h.bob,
        f["case"]["row"]["id"],
        dict(
            maintenance_id=f["anchor"]["id"],
            receipt_sha256=digest(f["anchor"]),
            plan_sha256=f["bindings"][0]["plan_sha256"],
            reason="TEST maintenance review",
        ),
        f["case"]["revision"],
        "maintenance-review",
    )
    saved = retain(h, f, journals)
    assert f["manager"].read(h.operator, f["case"]["row"]["id"])["probe_current"]
    with pytest.raises(Problem):
        f["manager"].review(
            h.bob,
            f["case"]["row"]["id"],
            dict(probe_id=saved["id"], receipt_sha256=digest(saved), reason="TEST same reviewer"),
            f["case"]["revision"],
            "probe-review",
        )


def test_source_change_after_probe_rejects_independent_review_not_just_self_review(h, driver_case):
    f = driver_case
    saved = retain(h, f, bundles(f))
    promote(h, h.bob)
    query(h, "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1")
    before = accounting(h)
    with pytest.raises(Problem):
        f["manager"].review(
            h.bob,
            f["case"]["row"]["id"],
            dict(probe_id=saved["id"], receipt_sha256=digest(saved), reason="TEST changed source"),
            f["case"]["revision"],
            "review-changed",
        )
    assert accounting(h) == before


def test_prepared_without_kernel_transition_has_no_driver_probe_inputs(h, maintenance_case):
    from test_incident_maintenance import prepare

    prepare(h, maintenance_case)
    manager = ServingIncidentDriverService(h.db.uow)
    view = manager.read(h.operator, maintenance_case["row"]["id"])
    assert not view["inputs"] and not view["probe_current"] and view["probe"] is None


@pytest.mark.parametrize("fault", ["stale-CAS", "unauthorized", "authority-flag"])
def test_HTTP_driver_retention_checks_CAS_auth_and_closed_contract(h, driver_case, fault):
    f = driver_case
    path = f"/api/v1/user-serving-deployments/{f['case']['row']['id']}/incident/driver-probe"
    body = dict(journals=bundles(f), reason="TEST HTTP")
    headers = {
        "Authorization": "Bearer " + (h.token if fault == "unauthorized" else h.operator),
        "If-Match": f'"{f["case"]["revision"] - int(fault == "stale-CAS")}"',
        "Idempotency-Key": "http-check",
    }
    if fault == "authority-flag":
        body["device_reaccepted"] = True
    before = accounting(h)
    response = h.client.post(path, json=body, headers=headers)
    assert (
        response.status_code
        == {"stale-CAS": 409, "unauthorized": 403, "authority-flag": 422}[fault]
    ), response.text
    assert accounting(h) == before


def test_new_current_source_key_does_not_rewrite_or_adopt_original_maintenance_journal(
    h, maintenance_case, monkeypatch, tmp_path
):
    from gpu_platform_evidence import generate

    case = maintenance_case
    _, body = transitions(h, case, monkeypatch)
    original = copy.deepcopy(body["journals"])
    keys = []
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator)
        for _, release in case["pairs"]:
            source_id = release["registration"]["source_id"]
            old = u.conn.execute(
                "SELECT body,revision FROM control.release_authority_sources WHERE id=%s",
                (source_id,),
            ).fetchone()
            value = old["body"]
            key, pub = generate()
            keys.append(key)
            value["registration"].update(
                public_key=pub, epoch=str(uuid4()), revision=old["revision"] + 1
            )
            u.release_authority.register(
                value,
                hashlib.sha256(uuid4().bytes).hexdigest(),
                old["revision"],
                actor=actor,
                project_id=UUID(case["row"]["project_id"]),
            )
        u.commit()
    case["manager"].observe(h.operator, case["row"]["id"], body, case["revision"], "observe")
    manager = ServingIncidentDriverService(h.db.uow)
    view = manager.read(h.operator, case["row"]["id"])
    journals = []
    for index, (node, key) in enumerate(zip(view["inputs"], keys, strict=True)):
        binding, _ = native.selected(
            view,
            node["scope"]["node_uid"],
            "/usr/lib/aarch64-linux-gnu/libcuda.so.580.178.04",
            "a" * 64,
        )
        journal = SignedDispatchJournal(
            tmp_path / f"rotated-{index}", binding, key, contract=contract, create=True
        )
        try:
            journal.append("DriverProbeDispatch", payload=dict(nonce=str(uuid4())))
            journal.append(
                "DriverProbeCompleted",
                payload=cuda.exercise(Library(binding), binding, lambda: None),
            )
            journals.append(journal.bundle())
        finally:
            journal.close()
        assert binding["public_key"] == public_key(key) != public_key(case["keys"][index])
    result = manager.retain(
        h.operator,
        case["row"]["id"],
        dict(journals=journals, reason="TEST rotated source"),
        case["revision"],
        "retain-rotated",
    )
    assert not result["device_reaccepted"] and not result["historical_usage_verified"]
    assert body["journals"] == original


def test_wrong_parent_rejects_before_changing_any_process_signal_setting():
    with pytest.raises(ValueError):
        cuda.arm_parent_death(os.getppid() + 1)


def test_actual_CPU_child_exits_when_its_original_probe_parent_dies():
    import select
    import signal
    import sys

    # Real local CPU processes only; never worker/exercise/CUDA.
    child = "import os,time;from gpu_platform_agent.incident_cuda_probe import arm_parent_death;arm_parent_death(os.getppid());print('armed',flush=True);time.sleep(20)"
    parent = (
        "import subprocess,sys;child=subprocess.Popen([sys.executable,'-I','-c',"
        + repr(child)
        + "],stdout=subprocess.PIPE);assert child.stdout.readline()==b'armed\\n';print(child.pid,flush=True);sys.stdin.buffer.read(1)"
    )
    process = subprocess.Popen(
        [sys.executable, "-I", "-c", parent],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    descriptor = None
    try:
        assert select.select([process.stdout], [], [], 8)[0]
        pid = int(process.stdout.readline())
        descriptor = os.pidfd_open(pid)
        process.kill()
        process.wait(timeout=5)
        poll = select.poll()
        poll.register(descriptor, select.POLLIN)
        assert poll.poll(5000), "own diagnostic child must not outlive its original parent"
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        if descriptor is not None:
            try:
                signal.pidfd_send_signal(descriptor, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.close(descriptor)
        if process.stdin:
            process.stdin.close()
        if process.stdout:
            process.stdout.close()
