"""The secure import renderer makes an exact approval-gated four-object plan."""

import base64
import copy
import gzip
import hashlib
import ipaddress
import json
import shutil
import subprocess
from datetime import UTC, datetime, timedelta

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from scripts import render_nri_s1_secure_import as secure

NOW = datetime(2026, 9, 27, 3, 0, tzinfo=UTC)
ARTIFACT_SHA = "b71795f158e4fde981a7d904ad2dfe4cf350c2d0b976405632519f67f8abd20b"
TAR_SHA = "a1569da59fc58a4a7af237eb8da80792ae7876686f69f5f3b6e645322db9c7b8"
IMAGE_ID = "sha256:0eddcaa122830e6385a1cb2619d482fbde942f194c4de2471e23f4dba539574d"
HELPER_ID = secure.HELPER_DIGEST


def target():
    return {
        "boot_id": "b75565e4-29cf-4559-a17b-90371d0f177d",
        "ca_sha256": "7" * 64,
        "cluster_uid": "6ed4093c-ef08-4bab-947c-d60283ac91d1",
        "context": "local-direct-s1-v0201",
        "contract": secure.TARGET_CONTRACT,
        "node": "workstation1",
        "node_uid": "cc37d04e-4cc6-4613-b278-7b1f5ee6bea2",
        "server": "https://rancher.example.invalid/k8s/clusters/local",
        "system_namespace": "gpu-platform-pilot-system-v0201",
        "system_namespace_uid": "1d01e9a3-f032-4b42-bdb7-26fa31961818",
        "trial_namespace": "gpu-platform-pilot-trial-v0201",
        "trial_namespace_uid": "486d981e-c04b-4fc2-b7f7-6dfc127aa2c0",
    }


def certificate(*, address="10.1.92.1", before=None, after=None, ca=True):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, address)])
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(before or NOW - timedelta(minutes=1))
        .not_valid_after(after or NOW + timedelta(minutes=10))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
        .public_bytes(serialization.Encoding.PEM)
    )


def options(**changes):
    values = {
        "target": target(),
        "ca_pem": certificate(),
        "bearer": b"a" * 64 + b"\n",
        "endpoint_ip": "10.1.92.1",
        "endpoint_port": 18766,
        "artifact_bytes": 78337830,
        "artifact_sha256": ARTIFACT_SHA,
        "tar_bytes": 196661760,
        "tar_sha256": TAR_SHA,
        "image_ref": "gpu-platform-nri-s1:local-v0206-socket-lease",
        "image_id": IMAGE_ID,
        "helper_image_id": HELPER_ID,
        "now": NOW,
    }
    values.update(changes)
    return values


def private(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def test_exact_plan_has_four_pinned_objects_and_secret_isolated():
    bearer = b"a" * 64 + b"\n"
    plan = secure.render_plan(**options(bearer=bearer))
    assert [(item["kind"], item["metadata"]["name"]) for item in plan] == [
        ("ConfigMap", "nri-image-import-ca-v0209"),
        ("Secret", "nri-image-import-auth-v0209"),
        ("NetworkPolicy", "nri-image-import-egress-v0209"),
        ("Pod", "nri-image-import-v0209"),
    ]
    assert plan[1]["data"]["bearer"] == base64.b64encode(bearer.rstrip()).decode()
    for item in (plan[0], plan[2], plan[3]):
        assert bearer.rstrip() not in secure.canonical(item)
        assert base64.b64encode(bearer.rstrip()) not in secure.canonical(item)
    annotations = plan[3]["metadata"]["annotations"]
    assert annotations["gpu-platform.dev/cluster-uid"] == target()["cluster_uid"]
    assert annotations["gpu-platform.dev/node-uid"] == target()["node_uid"]
    assert annotations["gpu-platform.dev/boot-id"] == target()["boot_id"]
    assert annotations["gpu-platform.dev/helper-image-id"] == HELPER_ID


def test_pod_is_exact_bounded_and_ack_precedes_containerd_import():
    pod = secure.render_plan(**options())[3]
    spec = pod["spec"]
    container = spec["containers"][0]
    command = container["args"][0]
    assert spec["automountServiceAccountToken"] is False
    assert spec["nodeName"] == "workstation1"
    assert spec["activeDeadlineSeconds"] == 420
    assert container["imagePullPolicy"] == "Never"
    assert container["securityContext"] == {
        "runAsNonRoot": False,
        "runAsUser": 0,
        "runAsGroup": 0,
        "allowPrivilegeEscalation": False,
        "readOnlyRootFilesystem": True,
        "capabilities": {"drop": ["ALL"]},
    }
    host_paths = {
        volume["hostPath"]["path"]: volume["hostPath"]["type"]
        for volume in spec["volumes"]
        if "hostPath" in volume
    }
    assert host_paths == {secure.CTR_PATH: "File", secure.SOCKET_PATH: "Socket"}
    assert "/busybox/wget" not in command
    assert command.count("/usr/bin/openssl s_client") == 2
    assert command.count("-verify_return_error") == 2
    assert command.count("-verify_ip '10.1.92.1'") == 2
    assert command.count("-CAfile /etc/ssl/certs/ca-certificates.crt") == 2
    assert "HTTP/1.1 200 OK" in command and "HTTP/1.1 204 No Content" in command
    assert "--no-check-certificate" not in command
    assert command.index("/ack/") < command.index("images import")
    assert str(78337830) in command and ARTIFACT_SHA in command
    assert str(196661760) in command and TAR_SHA in command
    assert "images import --index-name 'gpu-platform-nri-s1:local-v0206-socket-lease'" in command
    assert "images rm" not in command and "content rm" not in command
    assert "set -o pipefail" in command
    assert "> /work/image.tar\n" not in command
    assert "'/work/image.tar'" not in command
    assert "' -\n" in command
    assert command.index("tar_digest=") < command.index("POST /ack/")
    assert command.rindex("sha256sum -c -") < command.index("images import")


@pytest.mark.parametrize("fault", [None, "size", "digest", "gzip-crc"])
def test_streamed_tar_verification_executes_without_materializing_tar(tmp_path, fault):
    payload = b"local fixture only: no containerd or network" * 4096
    compressed = gzip.compress(payload, mtime=0)
    if fault == "gzip-crc":
        compressed = compressed[:-8] + bytes([compressed[-8] ^ 1]) + compressed[-7:]
    artifact = tmp_path / "image.tar.gz"
    artifact.write_bytes(compressed)
    command = secure._command(
        endpoint_ip="10.1.92.1",
        endpoint_port=18766,
        artifact_bytes=len(compressed),
        artifact_sha256=hashlib.sha256(compressed).hexdigest(),
        tar_bytes=len(payload) + (fault == "size"),
        tar_sha256="f" * 64 if fault == "digest" else hashlib.sha256(payload).hexdigest(),
        image_ref="fixture:never-imported",
    )
    verify = command.split("done\n/busybox/rm -f /work/download.response\n", 1)[1].split("{\n", 1)[
        0
    ]
    # Execute exactly the emitted assignments/pipelines using local system tools.
    verify = "set -o pipefail\n" + verify.replace("/work", str(tmp_path))
    for name in ("stat", "sha256sum", "gzip", "wc"):
        executable = shutil.which(name)
        assert executable
        verify = verify.replace("/busybox/" + name, executable)
    result = subprocess.run(["bash", "-ec", verify], capture_output=True)
    assert (result.returncode == 0) == (fault is None)
    assert artifact.exists() and not (tmp_path / "image.tar").exists()


def test_policy_denies_ingress_and_all_egress_except_one_ip_port():
    policy = secure.render_plan(**options())[2]["spec"]
    assert policy["policyTypes"] == ["Ingress", "Egress"]
    # The Kubernetes API omits an empty ingress slice when serializing the
    # dry-run response.  With Ingress in policyTypes, omission still means
    # deny all ingress and keeps request/response structural verification exact.
    assert "ingress" not in policy
    assert policy["egress"] == [
        {
            "to": [{"ipBlock": {"cidr": "10.1.92.1/32"}}],
            "ports": [{"protocol": "TCP", "port": 18766}],
        }
    ]


@pytest.mark.parametrize(
    "endpoint", ["0.0.0.0", "127.0.0.1", "8.8.8.8", "169.254.1.1", "192.0.2.1", "224.0.0.1"]
)
def test_endpoint_must_be_non_loopback_private_ipv4(endpoint):
    with pytest.raises(ValueError, match="SecureImportEndpointInvalid"):
        secure.render_plan(**options(endpoint_ip=endpoint))


@pytest.mark.parametrize(
    "pem",
    [
        certificate(address="10.1.92.2"),
        certificate(after=NOW + timedelta(seconds=419)),
        certificate(after=NOW + timedelta(hours=2)),
        certificate(ca=False),
    ],
    ids=["wrong-ip", "short-lifetime", "long-lifetime", "not-ca"],
)
def test_certificate_requires_exact_ip_ca_and_bounded_current_lifetime(pem):
    with pytest.raises(ValueError, match="SecureImportCertificateInvalid"):
        secure.render_plan(**options(ca_pem=pem))


@pytest.mark.parametrize(
    "field,value,message",
    [
        ("bearer", b"z" * 64, "SecureImportBearerInvalid"),
        ("artifact_bytes", 0, "SecureImportArtifactInvalid"),
        ("artifact_sha256", "A" * 64, "SecureImportArtifactInvalid"),
        ("tar_bytes", 78337830, "SecureImportArtifactInvalid"),
        ("image_ref", "UPPER/ref:tag", "SecureImportImageInvalid"),
        ("image_id", "sha256:short", "SecureImportImageInvalid"),
        ("helper_image_id", "sha256:" + "c" * 64, "SecureImportImageInvalid"),
    ],
)
def test_invalid_secret_artifact_or_image_fails_closed(field, value, message):
    with pytest.raises(ValueError, match=message):
        secure.render_plan(**options(**{field: value}))


def test_private_output_receipt_is_secret_free_and_reverifiable(tmp_path):
    plan = secure.render_plan(**options())
    output = tmp_path / "plan"
    receipt = secure.write_plan(output, plan, target=target())
    assert oct(output.stat().st_mode & 0o777) == "0o700"
    for path in output.iterdir():
        assert oct(path.stat().st_mode & 0o777) == "0o600"
    raw_receipt = (output / "receipt.json").read_bytes()
    assert b"a" * 64 not in raw_receipt
    assert base64.b64encode(b"a" * 64) not in raw_receipt
    assert receipt["cluster_mutation_performed"] is False
    assert receipt["node_import_performed"] is False
    assert secure.verify_directory(output, now=NOW) == {
        "contract": secure.CONTRACT,
        "objects_verified": 4,
        "plan_sha256": receipt["plan_sha256"],
        "contains_secret_file": True,
        "cluster_mutation_performed": False,
    }
    with pytest.raises(ValueError, match="SecureImportOutputInvalid"):
        secure.write_plan(output, plan, target=target())


def test_manifest_tamper_is_rejected(tmp_path):
    output = tmp_path / "plan"
    secure.write_plan(output, secure.render_plan(**options()), target=target())
    pod = output / "04-pod.json"
    changed = json.loads(pod.read_bytes())
    changed["spec"]["nodeName"] = "other-node"
    pod.write_bytes(secure.canonical(changed) + b"\n")
    with pytest.raises(ValueError, match="SecureImportReceiptInvalid"):
        secure.verify_directory(output, now=NOW)


def test_rehashed_structural_tamper_is_rejected(tmp_path):
    output = tmp_path / "plan"
    secure.write_plan(output, secure.render_plan(**options()), target=target())
    policy_path = output / "03-network-policy.json"
    policy = json.loads(policy_path.read_bytes())
    policy["spec"]["egress"][0]["to"][0]["ipBlock"]["cidr"] = "10.1.92.2/32"
    raw = secure.canonical(policy) + b"\n"
    policy_path.write_bytes(raw)
    receipt_path = output / "receipt.json"
    receipt = json.loads(receipt_path.read_bytes())
    receipt["objects"][2]["bytes"] = len(raw)
    receipt["objects"][2]["sha256"] = hashlib.sha256(raw).hexdigest()
    receipt["plan_sha256"] = hashlib.sha256(
        secure.canonical([entry["sha256"] for entry in receipt["objects"]])
    ).hexdigest()
    receipt_path.write_bytes(secure.canonical(receipt) + b"\n")
    with pytest.raises(ValueError, match="SecureImportReceiptInvalid"):
        secure.verify_directory(output, now=NOW)


def test_plan_structural_tamper_is_rejected():
    plan = secure.render_plan(**options())
    changed = copy.deepcopy(plan)
    changed[3]["spec"]["volumes"][3]["hostPath"]["path"] = "/var/lib"
    with pytest.raises(ValueError, match="SecureImportPlanInvalid"):
        secure.validate_plan(changed, target=target(), bearer=b"a" * 64 + b"\n")


def test_plan_cannot_be_rebound_to_another_target_ca():
    plan = secure.render_plan(**options())
    changed_target = target()
    changed_target["ca_sha256"] = "8" * 64
    with pytest.raises(ValueError, match="SecureImportPlanInvalid"):
        secure.validate_plan(plan, target=changed_target, bearer=b"a" * 64 + b"\n")


def test_load_target_requires_private_exact_contract(tmp_path):
    source = private(tmp_path / "target.json", secure.canonical(target()))
    assert secure.load_target(source) == target()
    changed = target()
    changed["extra"] = True
    source.write_bytes(secure.canonical(changed))
    with pytest.raises(ValueError, match="SecureImportTargetInvalid"):
        secure.load_target(source)
    source.chmod(0o644)
    with pytest.raises(ValueError, match="ExactArtifactPrivateFileRequired"):
        secure.load_target(source)


def test_receipt_hash_matches_exact_file_digests(tmp_path):
    output = tmp_path / "plan"
    receipt = secure.write_plan(output, secure.render_plan(**options()), target=target())
    for entry in receipt["objects"]:
        raw = (output / entry["file"]).read_bytes()
        assert entry["bytes"] == len(raw)
        assert entry["sha256"] == hashlib.sha256(raw).hexdigest()


def test_expired_plan_is_structurally_reopenable_but_not_current(tmp_path):
    output = tmp_path / "plan"
    secure.write_plan(output, secure.render_plan(**options()), target=target())
    expired = NOW + timedelta(hours=2)
    with pytest.raises(ValueError, match="SecureImportReceiptInvalid"):
        secure.verify_directory(output, now=expired)
    assert (
        secure.verify_directory(output, now=expired, require_current=False)["objects_verified"] == 4
    )
