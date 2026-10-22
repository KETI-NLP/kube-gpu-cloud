"""CPU probe safety and client protocol; not actual cluster acceptance."""

import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts import probe_pilot_client_go as probe


def test_cpu_scope_has_no_ambient_authority_or_gpu():
    policies, pod = probe.manifests(
        "pilot-ns",
        "workstation1",
        "gpu-platform-pilot-runtime:local-test",
        str(uuid4()),
        {"k8s-app": "kube-dns"},
    )
    spec = pod["spec"]
    assert spec["automountServiceAccountToken"] is False
    assert not any(k in spec for k in ("hostPID", "hostNetwork", "hostIPC", "runtimeClassName"))
    assert spec["activeDeadlineSeconds"] == 900 and spec["restartPolicy"] == "Never"
    assert spec["volumes"] == [
        dict(name="probe", emptyDir=dict(medium="Memory", sizeLimit="128Mi"))
    ]
    c = spec["containers"][0]
    assert c["imagePullPolicy"] == "Never" and c["securityContext"]["readOnlyRootFilesystem"]
    assert c["securityContext"]["capabilities"]["drop"] == ["ALL"]
    assert set(c["resources"]["limits"]) == {"cpu", "memory"}
    assert "app.kubernetes.io/name" not in pod["metadata"]["labels"]
    assert "Ingress" in policies["spec"]["policyTypes"] and "ingress" not in policies["spec"]
    assert [[p["port"] for p in rule["ports"]] for rule in policies["spec"]["egress"]] == [
        [53, 53],
        [8443],
    ]


@pytest.mark.parametrize("fault", ["reserved", "node", "image", "run", "DNS"])
def test_render_rejects_unscoped_inputs(fault):
    v = [
        "pilot-ns",
        "workstation1",
        "gpu-platform-pilot-runtime:test",
        str(uuid4()),
        {"k8s-app": "kube-dns"},
    ]
    at, value = {
        "reserved": (0, "default"),
        "node": (1, "../node"),
        "image": (2, "arbitrary:latest"),
        "run": (3, "not-UUID"),
        "DNS": (4, {}),
    }[fault]
    v[at] = value
    with pytest.raises(ValueError):
        probe.manifests(*v)


@pytest.fixture
def case(tmp_path):
    tmp_path.chmod(0o700)
    raw = b"TEST-kubectl-binary"
    (tmp_path / "kubectl").write_bytes(raw)
    namespace = "pilot-ns"
    values = dict(
        namespace=namespace,
        url=f"https://gpu-platform-api.{namespace}.svc.cluster.local:8443",
        lease_id=str(uuid4()),
        attempt_id=str(uuid4()),
        user_token="TEST-product-credential",
        ca_pem="TEST-CA\n",
        ca_sha256=hashlib.sha256(b"TEST-CA\n").hexdigest(),
        kubectl_sha256=hashlib.sha256(raw).hexdigest(),
    )
    calls = []
    c = SimpleNamespace(root=tmp_path, values=values, calls=calls, fault=None)

    def invoke(argv, **kw):
        calls.append(argv)
        assert values["user_token"] not in json.dumps(argv)
        assert kw["timeout"] == 30 and not any("PROXY" in k for k in kw["env"])
        if "gpu_platform_cli.main" in argv:
            path = Path(argv[-1])
            server = (
                values["url"] + f"/kubernetes/{values['lease_id']}/attempts/{values['attempt_id']}"
            )
            config = dict(
                clusters=[
                    dict(
                        cluster={
                            "server": server,
                            "certificate-authority-data": base64.b64encode(
                                values["ca_pem"].encode()
                            ).decode(),
                        }
                    )
                ],
                users=[
                    dict(user=dict(exec=dict(interactiveMode="Never", provideClusterInfo=True)))
                ],
            )
            path.write_text(json.dumps(config))
            path.chmod(0o600)
            return SimpleNamespace(
                returncode=1 if c.fault == "export" else 0,
                stdout=b'{"credentials_embedded":false}',
                stderr=b"",
            )
        path = Path(argv[argv.index("--kubeconfig") + 1])
        if path.name == "user-kubeconfig.json":
            return SimpleNamespace(
                returncode=0,
                stdout=b"pods\nstatefulsets.apps\nleaderworkersets.leaderworkerset.x-k8s.io\n"
                if c.fault != "resources"
                else b"pods\njobs.batch\n",
                stderr=b"",
            )
        changed = json.loads(path.read_bytes())["clusters"][0]["cluster"]
        if path.stem == "CA":
            assert (
                base64.b64decode(changed["certificate-authority-data"])
                == values["ca_pem"].encode() + b"\n"
            )
        return SimpleNamespace(
            returncode=1,
            stdout=b"",
            stderr=b"network timeout"
            if c.fault == "wrong_denial"
            else b"Exec authentication failed: invalid gateway binding or local file.",
        )

    c.invoke = invoke
    return c


def test_client_uses_existing_CLI_and_exact_negative_binding_gate(case):
    c = case
    result = probe.run_client(c.values, c.root, c.invoke)
    assert result["fixed_Service_DNS_TLS_and_exec_discovery"]
    assert result["modified_cluster_exec_denied_before_issuance"] == ["server", "CA", "attempt_UID"]
    assert not result["native_LWS_snapshot_or_GPU_accepted"]
    assert len(c.calls) == 5 and not (c.root / "user.token").exists()
    assert c.values["user_token"] not in json.dumps(result)
    compile(probe.CLIENT_PROGRAM, "TEST-client-program", "exec")


def test_owned_fsgroup_private_directory_is_normalized_before_credentials(case):
    case.root.chmod(0o2700)
    result = probe.run_client(case.values, case.root, case.invoke)
    assert result["fixed_Service_DNS_TLS_and_exec_discovery"]
    assert os.stat(case.root).st_mode & 0o7777 == 0o700
    assert not (case.root / "user.token").exists()


@pytest.mark.parametrize("fault", ["export", "resources", "wrong_denial"])
def test_failed_protocol_is_not_acceptance_and_credential_is_removed(case, fault):
    case.fault = fault
    with pytest.raises(AssertionError):
        probe.run_client(case.values, case.root, case.invoke)
    assert not (case.root / "user.token").exists()


@pytest.mark.parametrize("fault", ["origin", "CA", "tool", "existing"])
def test_input_drift_or_preexisting_file_is_never_overwritten(case, fault):
    c = case
    if fault == "origin":
        c.values["url"] += "/arbitrary"
    elif fault == "CA":
        c.values["ca_sha256"] = "0" * 64
    elif fault == "tool":
        (c.root / "kubectl").write_bytes(b"TEST-changed")
    else:
        (c.root / "user.token").write_bytes(b"TEST-preserve-original")
    with pytest.raises((AssertionError, ValueError, FileExistsError)):
        probe.run_client(c.values, c.root, c.invoke)
    assert c.calls == []
    if fault == "existing":
        assert (c.root / "user.token").read_bytes() == b"TEST-preserve-original"


@pytest.mark.parametrize("fault", [None, "short", "hash", "extra"])
def test_actual_receive_child_checks_bytes_and_preserves_partial(tmp_path, fault):
    tmp_path.chmod(0o700)
    raw = b"TEST-binary"
    size = len(raw)
    hashed = hashlib.sha256(raw).hexdigest()
    program = probe.RECEIVE_TOOL.replace("/probe/private", str(tmp_path))
    if fault == "short":
        raw = raw[:-1]
    elif fault == "extra":
        raw += b"extra"
    elif fault == "hash":
        hashed = "0" * 64
    r = subprocess.run(
        [sys.executable, "-B", "-c", program, str(size), hashed],
        input=raw,
        capture_output=True,
        timeout=10,
    )
    assert (r.returncode == 0) == (fault is None)
    saved = (tmp_path / "kubectl").read_bytes()
    again = subprocess.run(
        [sys.executable, "-B", "-c", program, str(size), hashed],
        input=b"TEST-overwrite",
        capture_output=True,
        timeout=10,
    )
    assert again.returncode != 0 and (tmp_path / "kubectl").read_bytes() == saved
    assert os.stat(tmp_path / "kubectl").st_mode & 0o777 == 0o500
