"""CPU-only fixed-Service client-go acceptance; never LWS/GPU authority.

Creation/UID cleanup use the existing guarded installer in the caller. Only a
bounded product user credential enters the private RAM client; never operator,
upstream reader, DB, issuer key, host mount, or Kubernetes service-account token.
"""

from __future__ import annotations

import inspect
import re
from uuid import UUID

from scripts.update_release_pilot_secret import check

CONTRACT = "gpu-platform-pilot-fixed-origin-client-go-probe/v1"
LABEL = "gpu-platform.dev/client-go-probe"


def manifests(namespace, node, image, run_id, dns_selector):
    check(str(UUID(run_id)) == run_id, "ClientProbeInvalidRun")
    for value in (namespace, node):
        check(
            re.fullmatch(r"[a-z0-9][a-z0-9-]{0,61}[a-z0-9]", value) is not None,
            "ClientProbeInvalidTarget",
        )
    check(
        namespace not in {"kube-system", "kube-public", "kube-node-lease", "default"},
        "ClientProbeReservedTarget",
    )
    check(
        re.fullmatch(r"gpu-platform-pilot-runtime:[A-Za-z0-9_.-]+", image) is not None,
        "ClientProbeInvalidImage",
    )
    check(
        isinstance(dns_selector, dict)
        and bool(dns_selector)
        and all(
            isinstance(k, str) and isinstance(v, str) and k and v for k, v in dns_selector.items()
        ),
        "ClientProbeDNSRequired",
    )
    name = "gp-clientgo-" + UUID(run_id).hex[:16]
    labels = {LABEL: run_id}
    policy = dict(
        apiVersion="networking.k8s.io/v1",
        kind="NetworkPolicy",
        metadata=dict(name=name, namespace=namespace),
        spec=dict(
            podSelector=dict(matchLabels=labels),
            policyTypes=["Ingress", "Egress"],
            egress=[
                dict(
                    to=[
                        dict(
                            namespaceSelector=dict(
                                matchLabels={"kubernetes.io/metadata.name": "kube-system"}
                            ),
                            podSelector=dict(matchLabels=dns_selector),
                        )
                    ],
                    ports=[dict(protocol=p, port=53) for p in ("TCP", "UDP")],
                ),
                dict(
                    to=[dict(podSelector=dict(matchLabels={"app.kubernetes.io/component": "api"}))],
                    ports=[dict(protocol="TCP", port=8443)],
                ),
            ],
        ),
    )
    pod = dict(
        apiVersion="v1",
        kind="Pod",
        metadata=dict(name=name, namespace=namespace, labels=labels),
        spec=dict(
            nodeName=node,
            nodeSelector={"kubernetes.io/arch": "amd64"},
            automountServiceAccountToken=False,
            activeDeadlineSeconds=900,
            restartPolicy="Never",
            securityContext=dict(
                runAsNonRoot=True,
                runAsUser=10001,
                runAsGroup=10001,
                fsGroup=10001,
                seccompProfile=dict(type="RuntimeDefault"),
            ),
            containers=[
                dict(
                    name="client",
                    image=image,
                    imagePullPolicy="Never",
                    command=[
                        "python",
                        "-B",
                        "-c",
                        "import os,time;os.umask(0o077);os.mkdir('/probe/private',0o700);time.sleep(850)",
                    ],
                    env=[
                        dict(name="NVIDIA_VISIBLE_DEVICES", value="void"),
                        dict(name="PYTHONDONTWRITEBYTECODE", value="1"),
                    ],
                    resources=dict(
                        requests=dict(cpu="100m", memory="128Mi"),
                        limits=dict(cpu="500m", memory="256Mi"),
                    ),
                    securityContext=dict(
                        allowPrivilegeEscalation=False,
                        readOnlyRootFilesystem=True,
                        capabilities=dict(drop=["ALL"]),
                    ),
                    volumeMounts=[dict(name="probe", mountPath="/probe")],
                )
            ],
            volumes=[dict(name="probe", emptyDir=dict(medium="Memory", sizeLimit="128Mi"))],
        ),
    )
    return [policy, pod]


RECEIVE_TOOL = r"""import hashlib,json,os,re,sys
size=int(sys.argv[1]);expected=sys.argv[2]
assert 0<size<=100*1024**2 and re.fullmatch('[a-f0-9]{64}',expected)
fd=os.open('/probe/private/kubectl',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o500)
hashed=hashlib.sha256();total=0
try:
    while True:
        chunk=sys.stdin.buffer.read(65536)
        if not chunk:break
        total+=len(chunk);assert total<=size;hashed.update(chunk)
        view=memoryview(chunk)
        while view:view=view[os.write(fd,view):]
    assert total==size and hashed.hexdigest()==expected
    os.fsync(fd)
finally:os.close(fd)
print(json.dumps({'bytes':total,'sha256':hashed.hexdigest()}))
"""


def run_client(inputs, root, invoke=None):
    """Run inside the no-SA RAM client. Return no tokens or raw exec stdout."""
    import base64
    import copy
    import hashlib
    import json
    import os
    import stat
    import subprocess
    import sys
    from uuid import UUID

    from gpu_platform_contracts.access_gateway import gateway_origin

    invoke = invoke or subprocess.run
    assert set(inputs) == {
        "namespace",
        "url",
        "lease_id",
        "attempt_id",
        "user_token",
        "ca_pem",
        "ca_sha256",
        "kubectl_sha256",
    }
    origin = f"https://gpu-platform-api.{inputs['namespace']}.svc.cluster.local:8443"
    assert gateway_origin(inputs["url"]) == origin
    for key in ("lease_id", "attempt_id"):
        assert str(UUID(inputs[key])) == inputs[key]
    info = root.stat()
    assert (
        root.is_absolute()
        and root.resolve() == root
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) in {0o700, 0o2700}
    )
    # emptyDir's fsGroup may give an owned mkdir(0700) directory SGID.
    # Normalize only that private directory, before any credential is written.
    if stat.S_IMODE(info.st_mode) == 0o2700:
        os.chmod(root, 0o700, follow_symlinks=False)
    assert isinstance(inputs["user_token"], str) and 0 < len(inputs["user_token"]) <= 4096
    assert hashlib.sha256(inputs["ca_pem"].encode()).hexdigest() == inputs["ca_sha256"]
    tool = root / "kubectl"
    assert (
        not tool.is_symlink()
        and hashlib.sha256(tool.read_bytes()).hexdigest() == inputs["kubectl_sha256"]
    )
    credential, ca, kube = root / "user.token", root / "ca.pem", root / "user-kubeconfig.json"

    def write(path, raw):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            view = memoryview(raw)
            while view:
                view = view[os.write(fd, view) :]
            os.fsync(fd)
        finally:
            os.close(fd)

    env = {k: v for k, v in os.environ.items() if k in {"PATH", "LANG", "LC_ALL", "TZ"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def command(argv):
        result = invoke(argv, capture_output=True, env=env, timeout=30)
        assert len(result.stdout) <= 65536 and len(result.stderr) <= 65536
        return result

    token_owned = False
    try:
        write(credential, inputs["user_token"].encode())
        token_owned = True
        write(ca, inputs["ca_pem"].encode())
        base = [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_cli.main",
            "--url",
            origin,
            "--token-file",
            str(credential),
            "--ca-file",
            str(ca),
            "--ca-sha256",
            inputs["ca_sha256"],
            "cluster",
            "access",
        ]
        exported = command(
            [*base, "kubeconfig", inputs["lease_id"], inputs["attempt_id"], "--file", str(kube)]
        )
        assert (
            exported.returncode == 0
            and json.loads(exported.stdout)["credentials_embedded"] is False
        )
        saved = json.loads(kube.read_bytes())
        user = saved["users"][0]["user"]
        assert (
            set(user) == {"exec"}
            and user["exec"]["interactiveMode"] == "Never"
            and user["exec"]["provideClusterInfo"] is True
        )
        assert inputs["user_token"] not in kube.read_text() and "token" not in user

        def kubectl(path):
            return command(
                [
                    str(tool),
                    "--kubeconfig",
                    str(path),
                    "--cache-dir",
                    str(root / "cache"),
                    "--request-timeout=10s",
                    "api-resources",
                    "--cached=false",
                    "-o",
                    "name",
                ]
            )

        discovery = kubectl(kube)
        assert discovery.returncode == 0
        resources = sorted(discovery.stdout.decode().splitlines())
        assert resources == sorted(
            ["pods", "statefulsets.apps", "leaderworkersets.leaderworkerset.x-k8s.io"]
        )
        rejected = []
        for fault in ("server", "CA", "attempt_UID"):
            changed = copy.deepcopy(saved)
            cluster = changed["clusters"][0]["cluster"]
            if fault == "server":
                cluster["server"] = cluster["server"].replace(":8443/", ":8444/")
            elif fault == "CA":
                # Still parseable PEM: client-go must reach the exec binding
                # gate rather than fail early while parsing an invalid CA.
                cluster["certificate-authority-data"] = base64.b64encode(
                    (inputs["ca_pem"] + "\n").encode()
                ).decode()
            else:
                cluster["server"] = cluster["server"].replace(
                    inputs["attempt_id"], "00000000-0000-0000-0000-000000000000"
                )
            path = root / (fault + ".json")
            write(path, json.dumps(changed).encode())
            failed = kubectl(path)
            assert (
                failed.returncode != 0
                and b"Exec authentication failed: invalid gateway binding or local file."
                in failed.stderr
            )
            assert not failed.stdout.strip()
            rejected.append(fault)
        assert json.loads(kube.read_bytes()) == saved
        return dict(
            contract="gpu-platform-pilot-fixed-origin-client-go-probe/v1",
            fixed_Service_DNS_TLS_and_exec_discovery=True,
            advertised_resources=resources,
            modified_cluster_exec_denied_before_issuance=rejected,
            raw_MAC_or_product_token_output=False,
            native_LWS_snapshot_or_GPU_accepted=False,
        )
    finally:
        if token_owned and credential.exists():
            credential.unlink()


CLIENT_PROGRAM = (
    "import json,sys\nfrom pathlib import Path\n"
    + inspect.getsource(run_client)
    + "\nprint(json.dumps(run_client(json.load(sys.stdin),Path('/probe/private'))))\n"
)
