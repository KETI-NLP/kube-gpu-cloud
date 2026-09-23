import copy
import json
import sqlite3
import subprocess
import sys
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError
from gpu_platform_agent.node_journal import NodeJournal, private_read, write_new
from gpu_platform_agent.node_observer import main
from gpu_platform_agent.node_runtime import (
    CrictlReader,
    NodeConfig,
    NodeIdentity,
    bounded_command,
    collect,
    failed,
)
from gpu_platform_evidence import canonical, generate
from gpu_platform_evidence.node_observation import derive, sign, utc_ns, verify_bundle
from gpu_platform_evidence.serving import verify as serving_verify

NOW = utc_ns("2026-09-18T00:00:10.123456789Z")


@pytest.fixture
def observation():
    binding = {
        k: str(uuid4())
        for k in (
            "source_id",
            "group_id",
            "cluster_uid",
            "namespace_uid",
            "node_uid",
            "boot_id",
            "pod_uid",
        )
    }
    binding.update(
        context_hash="1" * 64,
        namespace="trial",
        node_name="node1",
        pod_name="group-0",
        container_name="main",
        container_id="containerd://" + "a" * 64,
    )
    pod = {
        "uid": binding["pod_uid"],
        "node_name": "node1",
        "container_id": binding["container_id"],
        "restart_count": 0,
    }
    snap = {k: binding[k] for k in ("cluster_uid", "namespace_uid", "node_uid", "boot_id")}
    snap.update(node_ready=True, runtime="containerd://2.2.3-k3s1", pod=pod)
    labels = {
        "io.kubernetes.pod.uid": binding["pod_uid"],
        "io.kubernetes.pod.name": "group-0",
        "io.kubernetes.pod.namespace": "trial",
        "io.kubernetes.container.name": "main",
    }
    item = {
        "id": "a" * 64,
        "podSandboxId": "b" * 64,
        "metadata": {"name": "main", "attempt": 0},
        "labels": labels,
    }
    status = {k: copy.deepcopy(item[k]) for k in ("id", "metadata", "labels")}
    status.update(
        state="CONTAINER_RUNNING",
        createdAt="2026-09-18T00:00:00.000000001Z",
        startedAt="2026-09-18T00:00:01.123456789Z",
        finishedAt="0001-01-01T00:00:00Z",
    )
    raw = {
        "error": None,
        "boot_before": binding["boot_id"],
        "boot_after": binding["boot_id"],
        "before": snap,
        "after": copy.deepcopy(snap),
        "runtime": {
            "runtimeName": "containerd",
            "runtimeVersion": "v2.2.3-k3s1",
            "runtimeApiVersion": "v1",
        },
        "containers": [item],
        "statuses": [status],
    }
    return binding, raw


def journal(tmp_path, observation):
    binding, raw = observation
    private, public = generate()
    with NodeJournal(tmp_path / "journal", binding, private, create=True) as j:
        first = j.append((NOW, NOW + 1, raw))
        second = j.append((NOW + 2, NOW + 3, raw))
        bundle = j.bundle()
    return private, public, first, second, bundle


def test_roundtrip_restart_export_nanoseconds_and_no_billing(tmp_path, observation):
    binding, raw = observation
    private, public, first, second, bundle = journal(tmp_path, observation)
    assert first["state"] == second["state"] == "Observed"
    assert first["containers"][0]["started_ns"] == utc_ns(raw["statuses"][0]["startedAt"])
    assert first["containers"][0]["started_ns"] % 10**9 == 123456789
    with NodeJournal(tmp_path / "journal", binding, private) as j:
        j.export(tmp_path / "bundle.json")
        assert j.bundle() == bundle
    assert json.loads((tmp_path / "bundle.json").read_bytes()) == bundle
    verified = verify_bundle(bundle, binding, public, expected_head=second["head"])
    assert (
        verified["records"] == 2
        and not verified["accounting_eligible"]
        and not verified["release_verified"]
    )
    assert private.encode() not in (tmp_path / "journal/observations.sqlite3").read_bytes()
    assert (tmp_path / "bundle.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize(
    "mutation",
    [
        "signature",
        "raw",
        "result",
        "sequence",
        "previous",
        "epoch",
        "scope",
        "reorder",
        "missing",
        "replay",
        "tail",
        "billing",
        "release",
        "extra",
    ],
)
def test_tamper_gap_replay_or_truncated_bundle_rejected(tmp_path, observation, mutation):
    binding, _ = observation
    private, public, _, last, bundle = journal(tmp_path, observation)
    record = bundle["records"][1]
    if mutation == "signature":
        record["signature"] = "0" * 128
    elif mutation == "raw":
        record["raw"]["statuses"][0]["state"] = "CONTAINER_EXITED"
    elif mutation == "result":
        record["body"]["result"]["state"] = "Unknown"
    elif mutation == "sequence":
        record["body"]["sequence"] = True
    elif mutation == "previous":
        record["body"]["previous_hash"] = "0" * 64
    elif mutation == "epoch":
        record["body"]["epoch"] = str(uuid4())
    elif mutation == "scope":
        record["body"]["scope"]["node_uid"] = str(uuid4())
    elif mutation == "reorder":
        bundle["records"].reverse()
    elif mutation == "missing":
        bundle["records"].pop(0)
    elif mutation == "replay":
        bundle["records"].append(copy.deepcopy(record))
    elif mutation == "tail":
        bundle["records"].pop()
    elif mutation == "billing":
        record["body"]["accounting_eligible"] = True
    elif mutation == "release":
        record["body"]["release_verified"] = True
    else:
        record["raw"]["env"] = "secret"
    # Even a valid signer cannot change conclusions or grant release through this domain.
    if mutation not in {"signature", "raw"}:
        record["signature"] = sign(private, record["body"])
    with pytest.raises(ValueError):
        verify_bundle(bundle, binding, public, expected_head=last["head"])


def test_explicit_trust_and_signature_domain_separation(tmp_path, observation):
    binding, _ = observation
    _, public, _, _, bundle = journal(tmp_path, observation)
    with pytest.raises(ValueError):
        verify_bundle(bundle, binding, generate()[1])
    for kind in ("usage", "release"):
        with pytest.raises(ValueError):
            serving_verify(
                public, kind, bundle["records"][0]["body"], bundle["records"][0]["signature"]
            )


@pytest.mark.parametrize(
    "change,issue",
    [
        ("boot", "BootChanged"),
        ("node", "ScopeChanged"),
        ("notready", "NodeNotReady"),
        ("podabsent", "PodAbsent"),
        ("poduid", "PodChanged"),
        ("restart", "ContainerRestarted"),
        ("empty", "ContainerSetIncompleteOrChanged"),
        ("otherid", "UnexpectedContainerGeneration"),
        ("attempt", "UnexpectedContainerGeneration"),
        ("runtime", "RuntimeUnsupported"),
        ("version", "RuntimeVersionChanged"),
        ("unknown", "ContainerStateUnknown"),
    ],
)
def test_uncertainty_is_retained_without_release(observation, change, issue):
    binding, raw = observation
    if change == "boot":
        raw["boot_after"] = str(uuid4())
    elif change == "node":
        raw["after"]["node_uid"] = str(uuid4())
    elif change == "notready":
        raw["after"]["node_ready"] = False
    elif change == "podabsent":
        raw["after"]["pod"] = None
    elif change == "poduid":
        raw["after"]["pod"]["uid"] = str(uuid4())
    elif change == "restart":
        raw["after"]["pod"]["restart_count"] = 1
    elif change == "empty":
        raw["containers"], raw["statuses"] = [], []
    elif change == "otherid":
        raw["containers"][0]["id"] = raw["statuses"][0]["id"] = "f" * 64
    elif change == "attempt":
        raw["containers"][0]["metadata"]["attempt"] = raw["statuses"][0]["metadata"]["attempt"] = 1
    elif change == "runtime":
        raw["runtime"]["runtimeName"] = "other"
    elif change == "version":
        raw["runtime"]["runtimeVersion"] = "v0.0.1"
    elif change == "unknown":
        raw["statuses"][0]["state"] = "CONTAINER_UNKNOWN"
    result = derive(binding, raw)
    assert result["state"] == "Unknown" and issue in result["issues"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("createdAt", "0001-01-01T00:00:00Z"),
        ("createdAt", "2026-09-18T00:00:04Z"),
        ("startedAt", "2026-09-18T00:00:01.1234567891Z"),
        ("startedAt", "2026-09-18T00:00:01"),
        ("finishedAt", "2026-09-18T00:00:02Z"),
        ("state", "STOPPED"),
    ],
)
def test_malformed_runtime_timestamps_and_states_rejected(observation, field, value):
    binding, raw = observation
    raw["statuses"][0][field] = value
    with pytest.raises(ValueError):
        derive(binding, raw)


def test_terminal_cri_time_is_not_gpu_return(tmp_path, observation):
    binding, raw = observation
    raw["statuses"][0].update(state="CONTAINER_EXITED", finishedAt="2026-09-18T00:00:09.987654321Z")
    _, public, _, end, bundle = journal(tmp_path, observation)
    assert end["state"] == "Observed" and end["containers"][0]["finished_ns"] % 10**9 == 987654321
    assert not verify_bundle(bundle, binding, public)["release_verified"]


class Identity:
    def __init__(self, raw):
        self.raw = raw

    def snapshot(self, binding):
        return copy.deepcopy(self.raw["before"])


class Runtime:
    def __init__(self, raw):
        self.raw = raw

    def version(self):
        return self.raw["runtime"]

    def containers(self, binding):
        return self.raw["containers"]

    def status(self, cid):
        return self.raw["statuses"][0]


@pytest.mark.parametrize(
    "error,code",
    [
        (OSError("secret"), "SourceUnavailable"),
        (KubernetesError(403), "SourceUnavailable"),
        (ValueError("secret"), "SourceInvalid"),
        (KeyError("secret"), "SourceInvalid"),
    ],
)
def test_failure_record_and_recovery_survive_restart(tmp_path, observation, error, code):
    binding, raw = observation
    private, public = generate()

    class Broken(Runtime):
        def version(self):
            raise error

    with NodeJournal(tmp_path / "j", binding, private, create=True) as j:
        bad = collect(
            binding, Identity(raw), Broken(raw), boot=lambda: binding["boot_id"], clock=lambda: NOW
        )
        assert j.append(bad)["issues"] == [code]
    with NodeJournal(tmp_path / "j", binding, private) as j:
        good = collect(
            binding,
            Identity(raw),
            Runtime(raw),
            boot=lambda: binding["boot_id"],
            clock=lambda: NOW + 1,
        )
        assert j.append(good)["state"] == "Observed"
        bundle = j.bundle()
    assert b"secret" not in canonical(bundle)
    assert verify_bundle(bundle, binding, public)["records"] == 2


def test_slow_read_and_clock_regression(observation):
    binding, raw = observation
    clock = iter([0, 31])
    sample = collect(
        binding,
        Identity(raw),
        Runtime(raw),
        boot=lambda: binding["boot_id"],
        clock=lambda: NOW,
        monotonic=lambda: next(clock),
    )
    assert sample[2] == failed("ObservationTooSlow")
    clock = iter([NOW, NOW - 1])
    with pytest.raises(ValueError):
        collect(
            binding,
            Identity(raw),
            Runtime(raw),
            boot=lambda: binding["boot_id"],
            clock=lambda: next(clock),
        )


def test_journal_locks_immutability_rollback_and_key_or_scope_change(tmp_path, observation):
    binding, raw = observation
    key, _ = generate()
    directory = tmp_path / "j"
    with NodeJournal(directory, binding, key, create=True) as j:
        with pytest.raises(BlockingIOError):
            NodeJournal(directory, binding, key)
        j.append((NOW, NOW, raw))
        for table in ("records", "identity"):
            with pytest.raises(sqlite3.IntegrityError):
                j.db.execute(f"DELETE FROM {table}")
        j.db.execute(
            "CREATE TRIGGER fail_insert BEFORE INSERT ON records BEGIN SELECT RAISE(ABORT,'disk test'); END"
        )
        with pytest.raises(sqlite3.IntegrityError):
            j.append((NOW, NOW, raw))
        assert len(j.bundle()["records"]) == 1
    with pytest.raises(ValueError):
        NodeJournal(directory, binding, generate()[0])
    changed = dict(binding, boot_id=str(uuid4()))
    with pytest.raises(ValueError):
        NodeJournal(directory, changed, key)
    with pytest.raises(FileExistsError):
        NodeJournal(directory, binding, key, create=True)


def test_bounded_subprocess_timeout_overflow_error_and_stderr():
    assert (
        bounded_command([sys.executable, "-c", "import sys;sys.stderr.write('secret');print('{}')"])
        == b"{}\n"
    )
    with pytest.raises(TimeoutError):
        bounded_command([sys.executable, "-c", "import time;time.sleep(30)"], timeout=0.03)
    with pytest.raises(ValueError):
        bounded_command([sys.executable, "-c", "print('x'*1000)"], limit=100)
    with pytest.raises(OSError, match="^Runtime read failed$"):
        bounded_command([sys.executable, "-c", "import sys;sys.stderr.write('secret');sys.exit(1)"])


def test_crictl_allowlist_and_secret_projection(observation):
    binding, raw = observation
    calls = []

    def run(args):
        calls.append(args)
        if args[-1] == "version":
            return b"Version: 0.1.0\nRuntimeName: containerd\nRuntimeVersion: v2.2.3-k3s1\nRuntimeApiVersion: v1\n"
        if "ps" in args:
            return canonical(
                {
                    "containers": [
                        raw["containers"][0] | {"annotations": {"secret": "never retained"}}
                    ]
                }
            )
        return canonical(
            {"status": raw["statuses"][0] | {"message": "secret"}, "info": {"env": "secret"}}
        )

    runtime = CrictlReader("/usr/bin/crictl", "unix:///run/containerd/containerd.sock", run=run)
    assert runtime.version() == raw["runtime"]
    assert runtime.containers(binding) == raw["containers"]
    assert runtime.status("a" * 64) == raw["statuses"][0]
    assert "--quiet" in calls[-1] and "--label" in calls[1] and "-a" in calls[1]
    before = len(calls)
    with pytest.raises(ValueError):
        runtime.status("--remove")
    assert len(calls) == before


def test_crictl_namespace_cleanup_view_is_labeled_and_bounded(observation):
    _binding, raw = observation
    calls = []

    def run(args):
        calls.append(args)
        return canonical({"containers": raw["containers"]})

    runtime = CrictlReader("/usr/bin/crictl", "unix:///run/containerd/containerd.sock", run=run)
    assert runtime.containers_in_namespace("gpu-source-pilot") == raw["containers"]
    assert calls[0][-1] == "io.kubernetes.pod.namespace=gpu-source-pilot"
    with pytest.raises(ValueError):
        runtime.containers_in_namespace("--all")
    assert len(calls) == 1

    runtime = CrictlReader(
        "/usr/bin/crictl",
        "unix:///run/containerd/containerd.sock",
        run=lambda _args: canonical({"containers": raw["containers"] * 1025}),
    )
    with pytest.raises(ValueError):
        runtime.containers_in_namespace("gpu-source-pilot")


@pytest.mark.parametrize(
    "payload",
    [
        b'{"containers":[],"containers":[{}]}',
        b'{"containers":[{"labels":{"pod":"first","pod":"second"}}]}',
        b'{"containers":[{"metadata":{"attempt":NaN}}]}',
        b'{"containers":[{"metadata":{"attempt":1e999}}]}',
        b'{"containers":\xff}',
        b'{"containers":',
    ],
)
def test_ambiguous_cri_containers_fail_closed_before_observation(observation, payload):
    binding, raw = observation

    def run(args):
        if args[-1] == "version":
            return b"Version: 0.1\nRuntimeName: containerd\nRuntimeVersion: v2\nRuntimeApiVersion: v1\n"
        return payload

    runtime = CrictlReader("/usr/bin/crictl", "unix:///run/containerd/containerd.sock", run=run)
    sample = collect(
        binding, Identity(raw), runtime, boot=lambda: binding["boot_id"], clock=lambda: NOW
    )
    assert sample[2] == failed("SourceInvalid")


@pytest.mark.parametrize(
    "payload",
    [
        b'{"status":{"id":"first","id":"second"}}',
        b'{"status":{"startedAt":-Infinity}}',
        b'{"status":{"metadata":{"attempt":1e999}}}',
        b'{"status":\xff}',
    ],
)
def test_ambiguous_cri_status_rejected(payload):
    runtime = CrictlReader(
        "/usr/bin/crictl", "unix:///run/containerd/containerd.sock", run=lambda _args: payload
    )
    with pytest.raises(ProtocolError):
        runtime.status("a" * 64)


def test_duplicate_cri_version_field_rejected():
    runtime = CrictlReader(
        "/usr/bin/crictl",
        "unix:///run/containerd/containerd.sock",
        run=lambda _args: (
            b"Version: 0.1\nRuntimeName: first\nRuntimeName: second\nRuntimeApiVersion: v1\n"
        ),
    )
    with pytest.raises(ValueError):
        runtime.version()


@pytest.mark.parametrize(
    "field,payload",
    [
        ("binding", b'{"source_id":"first","source_id":"second"}'),
        ("binding", b'{"source_id":NaN}'),
        ("binding", b'{"source_id":1e999}'),
        ("binding", b'{"source_id":\xff}'),
    ],
)
def test_ambiguous_local_binding_fails_before_journal(tmp_path, field, payload):
    source = tmp_path / field
    write_new(source, payload)
    with pytest.raises(SystemExit) as error:
        main(
            [
                "init",
                "--directory",
                str(tmp_path / "journal"),
                "--binding",
                str(source),
                "--key-file",
                str(tmp_path / "absent-key"),
            ]
        )
    assert error.value.code == 2
    assert not (tmp_path / "journal").exists()


def test_ambiguous_local_config_and_bundle_do_not_advance_journal(tmp_path, observation):
    binding, _raw = observation
    key, public = generate()
    binding_path, key_path = tmp_path / "binding", tmp_path / "key"
    write_new(binding_path, canonical(binding))
    write_new(key_path, key.encode())
    base = [
        "--directory",
        str(tmp_path / "journal"),
        "--binding",
        str(binding_path),
        "--key-file",
        str(key_path),
    ]
    main(["init", *base])
    config, bundle = tmp_path / "config", tmp_path / "bundle"
    write_new(config, b'{"server":"https://first","server":"https://second"}')
    write_new(bundle, b'{"records":[],"records":[{}]}')
    with pytest.raises(SystemExit) as collect_error:
        main(
            [
                "collect",
                *base,
                "--config",
                str(config),
                "--crictl",
                "/usr/bin/crictl",
                "--endpoint",
                "unix:///run/containerd/containerd.sock",
            ]
        )
    assert collect_error.value.code == 2
    with pytest.raises(SystemExit) as verify_error:
        main(
            [
                "verify",
                "--binding",
                str(binding_path),
                "--bundle",
                str(bundle),
                "--trusted-public-key",
                public,
                "--expected-head",
                "0" * 64,
            ]
        )
    assert verify_error.value.code == 2
    with NodeJournal(tmp_path / "journal", binding, key) as journal:
        assert journal.bundle()["records"] == []


@pytest.mark.parametrize(
    "endpoint",
    [
        "tcp://example:123",
        "unix://relative",
        "unix:///run/../secret",
        "unix:///run//socket",
        "unix:///run/socket;rm",
    ],
)
def test_remote_or_ambiguous_runtime_endpoints_rejected(endpoint):
    with pytest.raises(ValueError):
        CrictlReader("/bin/crictl", endpoint)


def test_private_files_symlinks_and_export_no_overwrite(tmp_path):
    path = tmp_path / "key"
    write_new(path, b"private")
    assert private_read(path, 7) == b"private"
    with pytest.raises(ValueError):
        private_read(path, 3)
    with pytest.raises(FileExistsError):
        write_new(path, b"replacement")
    link = tmp_path / "link"
    link.symlink_to(path)
    with pytest.raises(OSError):
        private_read(link, 100)
    path.chmod(0o644)
    with pytest.raises(ValueError):
        private_read(path, 100)
    assert path.read_bytes() == b"private"


def test_offline_cli_keygen_init_export_verify(tmp_path, observation, capsys):
    binding, raw = observation
    key, scope_file = tmp_path / "key", tmp_path / "binding.json"
    main(["keygen", "--key-file", str(key)])
    public = json.loads(capsys.readouterr().out)["public_key"]
    write_new(scope_file, canonical(binding))
    base = [
        "--directory",
        str(tmp_path / "j"),
        "--binding",
        str(scope_file),
        "--key-file",
        str(key),
    ]
    main(["init", *base])
    with NodeJournal(tmp_path / "j", binding, key.read_text().strip()) as j:
        result = j.append((NOW, NOW, raw))
    main(["export", *base, "--output", str(tmp_path / "out.json")])
    capsys.readouterr()
    main(
        [
            "verify",
            "--bundle",
            str(tmp_path / "out.json"),
            "--binding",
            str(scope_file),
            "--trusted-public-key",
            public,
            "--expected-head",
            result["head"],
        ]
    )
    assert json.loads(capsys.readouterr().out)["records"] == 1
    # A new interpreter must reopen the durable journal with the original key/binding.
    restarted = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_agent.node_observer",
            "export",
            *base,
            "--output",
            str(tmp_path / "restarted.json"),
        ],
        capture_output=True,
        text=True,
    )
    assert restarted.returncode == 0, restarted.stderr
    assert (tmp_path / "restarted.json").read_bytes() == (tmp_path / "out.json").read_bytes()
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_agent.node_observer",
            "verify",
            "--bundle",
            str(tmp_path / "out.json"),
            "--binding",
            str(scope_file),
            "--trusted-public-key",
            public,
            "--expected-head",
            "0" * 64,
        ],
        capture_output=True,
        text=True,
    )
    assert process.returncode == 2 and "no accounting or release" in process.stderr


def test_identity_uid_checks_get_only_and_pod_404(observation):
    binding, raw = observation

    class API:
        absent = False
        calls = []

        def request(self, method, path, body=None):
            self.calls.append((method, path))
            if "selfsubjectreviews" in path:
                return {"status": {"userInfo": {"username": "observer"}}}
            if path.endswith("kube-system"):
                return {"metadata": {"uid": binding["cluster_uid"]}}
            if path.endswith("namespaces/trial"):
                return {"metadata": {"uid": binding["namespace_uid"]}}
            if path.endswith("nodes/node1"):
                return {
                    "metadata": {"uid": binding["node_uid"]},
                    "status": {
                        "nodeInfo": {
                            "bootID": binding["boot_id"],
                            "containerRuntimeVersion": raw["before"]["runtime"],
                        },
                        "conditions": [{"type": "Ready", "status": "True"}],
                    },
                }
            if self.absent:
                raise KubernetesError(404)
            return {
                "metadata": {"uid": binding["pod_uid"]},
                "spec": {"nodeName": "node1"},
                "status": {
                    "containerStatuses": [
                        {"name": "main", "containerID": binding["container_id"], "restartCount": 0}
                    ]
                },
            }

    api = API()
    reader = NodeIdentity(api, "observer")
    assert reader.snapshot(binding) == raw["before"]
    api.absent = True
    assert reader.snapshot(binding)["pod"] is None
    assert all(m == "GET" or "selfsubjectreviews" in p for m, p in api.calls)
    with pytest.raises(ValueError):
        NodeIdentity(api, "wrong-observer").snapshot(binding)


@pytest.mark.parametrize(
    "field,value",
    [
        ("server", "http://example"),
        ("server", "https://user:pass@example"),
        ("observer_username", "system:admin"),
        ("ca_sha256", "bad"),
    ],
)
def test_explicit_tls_and_scoped_observer_config(field, value):
    config = {
        "server": "https://cluster.test",
        "ca_file": "/ca",
        "ca_sha256": "a" * 64,
        "token_file": "/token",
        "observer_username": "system:serviceaccount:trial:observer",
    }
    NodeConfig(config)
    config[field] = value
    with pytest.raises(ValueError):
        NodeConfig(config)


def test_realistic_init_and_restarted_containers_are_preserved_as_unknown(tmp_path, observation):
    binding, raw = observation
    for suffix, name, attempt in [("c", "init", 0), ("d", "main", 1)]:
        item = copy.deepcopy(raw["containers"][0])
        status = copy.deepcopy(raw["statuses"][0])
        for obj in (item, status):
            obj["id"] = suffix * 64
            obj["metadata"] = {"name": name, "attempt": attempt}
            obj["labels"]["io.kubernetes.container.name"] = name
        status.update(state="CONTAINER_EXITED", finishedAt="2026-09-18T00:00:04Z")
        raw["containers"].append(item)
        raw["statuses"].append(status)
    raw["before"]["pod"]["restart_count"] = raw["after"]["pod"]["restart_count"] = 1
    _, _, _, last, _ = journal(tmp_path, observation)
    assert last["state"] == "Unknown" and len(last["containers"]) == 3
    assert "ContainerRestarted" in last["issues"]


def test_capacity_limit_retains_all_prior_observations(tmp_path, observation, monkeypatch):
    import gpu_platform_agent.node_journal as module

    binding, raw = observation
    key, _ = generate()
    with NodeJournal(tmp_path / "j", binding, key, create=True) as j:
        j.append((NOW, NOW, raw))
        used = j.db.execute("SELECT length(body) FROM records").fetchone()[0]
        monkeypatch.setattr(module, "MAX_SPOOL", used + 1)
        with pytest.raises(ValueError):
            j.append((NOW, NOW, raw))
        assert len(j.bundle()["records"]) == 1


def test_corrupt_database_history_is_not_reinitialized(tmp_path, observation):
    binding, _ = observation
    key, _, _, _, _ = journal(tmp_path, observation)
    path = tmp_path / "journal/observations.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO records VALUES (4,'{}')")
    with pytest.raises(ValueError):
        NodeJournal(path.parent, binding, key)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM records").fetchone()[0] == 3


def test_clock_and_future_status_never_advance_journal(tmp_path, observation):
    binding, raw = observation
    key, _ = generate()
    with NodeJournal(tmp_path / "j", binding, key, create=True) as j:
        j.append((NOW, NOW, raw))
        with pytest.raises(ValueError):
            j.append((NOW - 1, NOW, raw))
        raw["statuses"][0]["startedAt"] = "2026-09-18T00:00:11Z"
        with pytest.raises(ValueError):
            j.append((NOW, NOW, raw))
        assert len(j.bundle()["records"]) == 1


def test_cli_collect_persists_before_export(tmp_path, observation, monkeypatch, capsys):
    from gpu_platform_agent import node_observer

    binding, raw = observation
    key, _ = generate()
    for name, value in [
        ("binding", canonical(binding)),
        ("key", key.encode()),
        (
            "config",
            canonical(
                {
                    "server": "https://cluster.test",
                    "ca_file": "/ca",
                    "ca_sha256": "a" * 64,
                    "token_file": "/token",
                    "observer_username": "system:serviceaccount:trial:observer",
                }
            ),
        ),
    ]:
        write_new(tmp_path / name, value)
    base = [
        "--directory",
        str(tmp_path / "j"),
        "--binding",
        str(tmp_path / "binding"),
        "--key-file",
        str(tmp_path / "key"),
    ]
    main(["init", *base])
    monkeypatch.setattr(NodeIdentity, "connect", lambda config: Identity(raw))
    monkeypatch.setattr(node_observer, "CrictlReader", lambda *args: Runtime(raw))
    original = node_observer.collect
    monkeypatch.setattr(
        node_observer,
        "collect",
        lambda *args: original(*args, boot=lambda: binding["boot_id"], clock=lambda: NOW),
    )
    capsys.readouterr()
    main(
        [
            "collect",
            *base,
            "--config",
            str(tmp_path / "config"),
            "--crictl",
            "/bin/crictl",
            "--endpoint",
            "unix:///run/runtime.sock",
        ]
    )
    assert json.loads(capsys.readouterr().out)["state"] == "Observed"
    with NodeJournal(tmp_path / "j", binding, key) as j:
        assert len(j.bundle()["records"]) == 1


def test_secret_extra_status_and_label_conflicts_are_not_signed(observation):
    binding, raw = observation
    raw["statuses"][0]["labels"]["io.kubernetes.pod.uid"] = str(uuid4())
    sample = collect(
        binding, Identity(raw), Runtime(raw), boot=lambda: binding["boot_id"], clock=lambda: NOW
    )
    assert sample[2] == failed("SourceInvalid")


def test_evidence_store_symlink_and_missing_journal_fail_closed(tmp_path, observation):
    binding, _ = observation
    key, _ = generate()
    directory = tmp_path / "j"
    with NodeJournal(directory, binding, key, create=True):
        pass
    linked = tmp_path / "link"
    linked.symlink_to(directory, target_is_directory=True)
    with pytest.raises(ValueError):
        NodeJournal(linked, binding, key)
    (directory / "observations.sqlite3").unlink()
    with pytest.raises(FileNotFoundError):
        NodeJournal(directory, binding, key)


def test_child_that_closes_stdout_but_hangs_is_a_source_timeout(observation):
    binding, raw = observation

    class Hung(Runtime):
        def version(self):
            return bounded_command(
                [sys.executable, "-c", "import os,time;os.close(1);time.sleep(30)"],
                timeout=0.05,
            )

    sample = collect(
        binding, Identity(raw), Hung(raw), boot=lambda: binding["boot_id"], clock=lambda: NOW
    )
    assert sample[2] == failed("SourceUnavailable")


def test_deep_runtime_json_is_a_bounded_source_failure(observation):
    binding, raw = observation

    class Deep(Runtime):
        def version(self):
            return json.loads("[" * 10000 + "]" * 10000)

    sample = collect(
        binding, Identity(raw), Deep(raw), boot=lambda: binding["boot_id"], clock=lambda: NOW
    )
    assert sample[2] == failed("SourceInvalid")
