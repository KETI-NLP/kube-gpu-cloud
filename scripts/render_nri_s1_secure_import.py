"""Render and verify the approval-gated NRI S1 secure image import objects."""

import argparse
import base64
import hashlib
import ipaddress
import json
import os
import re
import stat
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exact_artifact_files import (  # noqa: E402, I001
    MAX_ARTIFACT_BYTES,
    TOKEN,
    read_private as _read_private,
)

CONTRACT = "gpu-platform-nri-s1-secure-import/v1"
TARGET_CONTRACT = "gpu-platform-nri-s1-pilot-target/v2"
TARGET_ARCH_CONTRACT = "gpu-platform-nri-s1-pilot-target/v3"
LABEL = "v0209-secure-image-import"
HELPER_DIGEST = "sha256:c927adbc9b7755c5cb90022fdcc5c1295f5fe5fe1f38200a2dc65e85632b029c"
HELPER_IMAGE = "nvcr.io/nvidia/k8s/container-toolkit@" + HELPER_DIGEST
CTR_PATH = "/var/lib/rancher/rke2/bin/ctr"
SOCKET_PATH = "/run/k3s/containerd/containerd.sock"
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
IMAGE_REF = re.compile(r"[a-z0-9./_-]+:[A-Za-z0-9._-]+\Z")
DNS_LABEL = re.compile(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?\Z")
UUID = re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-[1-5][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}\Z")
RFC1918 = tuple(
    ipaddress.ip_network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
ANNOTATION_KEYS = {
    "gpu-platform.dev/artifact-bytes",
    "gpu-platform.dev/artifact-sha256",
    "gpu-platform.dev/boot-id",
    "gpu-platform.dev/certificate-sha256",
    "gpu-platform.dev/cluster-uid",
    "gpu-platform.dev/endpoint",
    "gpu-platform.dev/helper-image-id",
    "gpu-platform.dev/image-id",
    "gpu-platform.dev/image-ref",
    "gpu-platform.dev/namespace-uid",
    "gpu-platform.dev/node-uid",
    "gpu-platform.dev/tar-bytes",
    "gpu-platform.dev/tar-sha256",
    "gpu-platform.dev/target-ca-sha256",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_target(path):
    try:
        target = json.loads(_read_private(path, maximum=16384))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("SecureImportTargetInvalid") from error
    required = {
        "boot_id",
        "ca_sha256",
        "cluster_uid",
        "context",
        "contract",
        "node",
        "node_uid",
        "server",
        "system_namespace",
        "system_namespace_uid",
        "trial_namespace",
        "trial_namespace_uid",
    }
    check(type(target) is dict, "SecureImportTargetInvalid")
    if target.get("contract") == TARGET_ARCH_CONTRACT:
        required = required | {"architecture"}
    check(set(target) == required, "SecureImportTargetInvalid")
    target_architecture(target)
    for field in (
        "boot_id",
        "cluster_uid",
        "node_uid",
        "system_namespace_uid",
        "trial_namespace_uid",
    ):
        check(
            type(target[field]) is str and UUID.fullmatch(target[field]),
            "SecureImportTargetInvalid",
        )
    check(
        type(target["ca_sha256"]) is str and SHA256.fullmatch(target["ca_sha256"]),
        "SecureImportTargetInvalid",
    )
    for field in ("node", "system_namespace", "trial_namespace"):
        check(
            type(target[field]) is str
            and len(target[field]) <= 63
            and DNS_LABEL.fullmatch(target[field]),
            "SecureImportTargetInvalid",
        )
    check(
        type(target["server"]) is str
        and target["server"].startswith("https://")
        and type(target["context"]) is str
        and 0 < len(target["context"]) <= 253,
        "SecureImportTargetInvalid",
    )
    return target


def target_architecture(target):
    """Legacy v2 remains AMD-only; v3 requires an explicit closed architecture."""
    check(type(target) is dict, "SecureImportTargetInvalid")
    if target.get("contract") == TARGET_CONTRACT:
        check("architecture" not in target, "SecureImportTargetInvalid")
        return "amd64"
    check(
        target.get("contract") == TARGET_ARCH_CONTRACT
        and type(target.get("architecture")) is str
        and target["architecture"] in {"amd64", "arm64"},
        "SecureImportTargetInvalid",
    )
    return target["architecture"]


def validate_certificate(raw, endpoint_ip, *, now=None):
    try:
        certificate = x509.load_pem_x509_certificate(raw)
        alternative_names = certificate.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        ).value
        basic = certificate.extensions.get_extension_for_class(x509.BasicConstraints).value
    except (ValueError, x509.ExtensionNotFound) as error:
        raise ValueError("SecureImportCertificateInvalid") from error
    current = now or datetime.now(UTC)
    not_before = certificate.not_valid_before_utc
    not_after = certificate.not_valid_after_utc
    addresses = alternative_names.get_values_for_type(x509.IPAddress)
    public_key = certificate.public_key()
    signature_hash_algorithm = certificate.signature_hash_algorithm
    if not isinstance(public_key, rsa.RSAPublicKey) or signature_hash_algorithm is None:
        raise ValueError("SecureImportCertificateInvalid")
    try:
        check(
            certificate.public_bytes(serialization.Encoding.PEM) == raw
            and ipaddress.ip_address(endpoint_ip) in addresses
            and certificate.subject == certificate.issuer
            and basic.ca
            and public_key.key_size >= 2048
            and not_before <= current
            and not_after >= current + timedelta(seconds=420)
            and not_after - not_before <= timedelta(hours=1),
            "SecureImportCertificateInvalid",
        )
        public_key.verify(
            certificate.signature,
            certificate.tbs_certificate_bytes,
            padding.PKCS1v15(),
            signature_hash_algorithm,
        )
    except (InvalidSignature, TypeError, ValueError) as error:
        raise ValueError("SecureImportCertificateInvalid") from error
    return certificate.fingerprint(hashes.SHA256()).hex()


def validate_inputs(
    *,
    target,
    ca_pem,
    bearer,
    endpoint_ip,
    endpoint_port,
    artifact_bytes,
    artifact_sha256,
    tar_bytes,
    tar_sha256,
    image_ref,
    image_id,
    helper_image_id,
    now=None,
):
    target_architecture(target)
    try:
        address = ipaddress.ip_address(endpoint_ip)
    except ValueError:
        raise ValueError("SecureImportEndpointInvalid") from None
    check(
        address.version == 4
        and any(address in network for network in RFC1918)
        and not address.is_loopback
        and not address.is_unspecified
        and not address.is_multicast
        and type(endpoint_port) is int
        and 0 < endpoint_port <= 65535,
        "SecureImportEndpointInvalid",
    )
    check(TOKEN.fullmatch(bearer) is not None, "SecureImportBearerInvalid")
    check(
        type(artifact_bytes) is int
        and 0 < artifact_bytes <= MAX_ARTIFACT_BYTES
        and type(tar_bytes) is int
        and artifact_bytes < tar_bytes <= 400 * 1024 * 1024
        and type(artifact_sha256) is str
        and SHA256.fullmatch(artifact_sha256)
        and type(tar_sha256) is str
        and SHA256.fullmatch(tar_sha256)
        and artifact_sha256 != tar_sha256,
        "SecureImportArtifactInvalid",
    )
    check(
        type(image_ref) is str
        and IMAGE_REF.fullmatch(image_ref)
        and type(image_id) is str
        and IMAGE_ID.fullmatch(image_id)
        and type(helper_image_id) is str
        and IMAGE_ID.fullmatch(helper_image_id),
        "SecureImportImageInvalid",
    )
    check(helper_image_id == HELPER_DIGEST, "SecureImportImageInvalid")
    certificate_sha256 = validate_certificate(ca_pem, str(address), now=now)
    return str(address), certificate_sha256


def _annotations(
    target,
    *,
    endpoint_ip,
    endpoint_port,
    artifact_bytes,
    artifact_sha256,
    tar_bytes,
    tar_sha256,
    image_ref,
    image_id,
    helper_image_id,
    certificate_sha256,
):
    return {
        "gpu-platform.dev/artifact-bytes": str(artifact_bytes),
        "gpu-platform.dev/artifact-sha256": artifact_sha256,
        "gpu-platform.dev/boot-id": target["boot_id"],
        "gpu-platform.dev/certificate-sha256": certificate_sha256,
        "gpu-platform.dev/cluster-uid": target["cluster_uid"],
        "gpu-platform.dev/endpoint": f"{endpoint_ip}:{endpoint_port}",
        "gpu-platform.dev/helper-image-id": helper_image_id,
        "gpu-platform.dev/image-id": image_id,
        "gpu-platform.dev/image-ref": image_ref,
        "gpu-platform.dev/namespace-uid": target["system_namespace_uid"],
        "gpu-platform.dev/node-uid": target["node_uid"],
        "gpu-platform.dev/tar-bytes": str(tar_bytes),
        "gpu-platform.dev/tar-sha256": tar_sha256,
        "gpu-platform.dev/target-ca-sha256": target["ca_sha256"],
    }


def _metadata(name, target, annotations):
    return {
        "name": name,
        "namespace": target["system_namespace"],
        "labels": {"gpu-platform.dev/pilot": LABEL},
        "annotations": annotations,
    }


def _command(
    *, endpoint_ip, endpoint_port, artifact_bytes, artifact_sha256, tar_bytes, tar_sha256, image_ref
):
    endpoint = f"{endpoint_ip}:{endpoint_port}"
    artifact_path = f"/artifact/{artifact_sha256}"
    ack_path = f"/ack/{artifact_sha256}"
    ack_body = f"sha256={artifact_sha256}"
    return f"""set -o pipefail
test -x /host/ctr
test -x /usr/bin/openssl
token="$(/busybox/cat /run/import-auth/bearer)"
test "${{#token}}" -eq 64
case "$token" in *[!0-9a-f]*) exit 41;; esac
attempt=1
while true; do
  /busybox/rm -f /work/download.response /work/image.tar.gz
  if {{
    /busybox/printf 'GET {artifact_path} HTTP/1.1\\r\\nHost: {endpoint}\\r\\nAuthorization: Bearer %s\\r\\nConnection: close\\r\\n\\r\\n' "$token"
  }} | /usr/bin/openssl s_client -quiet -ignore_unexpected_eof \
      -connect '{endpoint}' -verify 100 -verify_return_error \
      -verify_ip '{endpoint_ip}' -CAfile /etc/ssl/certs/ca-certificates.crt \
      > /work/download.response; then
    exec 3< /work/download.response
    status=''
    IFS= read -r status <&3 || true
    headers_complete=false
    if test "$status" = "$(/busybox/printf 'HTTP/1.1 200 OK\\r')"; then
      while IFS= read -r header <&3; do
        if test "$header" = "$(/busybox/printf '\\r')"; then
          headers_complete=true
          break
        fi
      done
    fi
    if test "$headers_complete" = true; then
      /busybox/cat <&3 > /work/image.tar.gz
      exec 3<&-
      break
    fi
    exec 3<&-
  fi
  test "$attempt" -lt 3
  attempt=$((attempt + 1))
done
/busybox/rm -f /work/download.response
test "$(/busybox/stat -c %s /work/image.tar.gz)" = {artifact_bytes}
echo '{artifact_sha256}  /work/image.tar.gz' | /busybox/sha256sum -c -
tar_size="$(/busybox/gzip -dc /work/image.tar.gz | /busybox/wc -c)"
test "$tar_size" -eq {tar_bytes}
tar_digest="$(/busybox/gzip -dc /work/image.tar.gz | /busybox/sha256sum)"
test "$tar_digest" = '{tar_sha256}  -'
{{
  /busybox/printf 'POST {ack_path} HTTP/1.1\\r\\nHost: {endpoint}\\r\\nAuthorization: Bearer %s\\r\\nContent-Type: application/x-www-form-urlencoded\\r\\nContent-Length: {len(ack_body)}\\r\\nConnection: close\\r\\n\\r\\n{ack_body}' "$token"
}} | /usr/bin/openssl s_client -quiet -ignore_unexpected_eof \
    -connect '{endpoint}' -verify 100 -verify_return_error \
    -verify_ip '{endpoint_ip}' -CAfile /etc/ssl/certs/ca-certificates.crt \
    > /work/ack.response
exec 4< /work/ack.response
ack_status=''
IFS= read -r ack_status <&4 || true
exec 4<&-
test "$ack_status" = "$(/busybox/printf 'HTTP/1.1 204 No Content\\r')"
/busybox/rm -f /work/ack.response
unset token
test "$(/busybox/stat -c %s /work/image.tar.gz)" = {artifact_bytes}
echo '{artifact_sha256}  /work/image.tar.gz' | /busybox/sha256sum -c -
/busybox/gzip -dc /work/image.tar.gz | /host/ctr --address /run/containerd.sock --namespace k8s.io images import --index-name '{image_ref}' -
/host/ctr --address /run/containerd.sock --namespace k8s.io images inspect '{image_ref}'
echo 'GPU_PLATFORM_IMPORT_COMPLETE artifact={artifact_sha256} image={image_ref}'
"""


def render_plan(
    *,
    target,
    ca_pem,
    bearer,
    endpoint_ip,
    endpoint_port,
    artifact_bytes,
    artifact_sha256,
    tar_bytes,
    tar_sha256,
    image_ref,
    image_id,
    helper_image_id,
    now=None,
):
    endpoint_ip, certificate_sha256 = validate_inputs(
        target=target,
        ca_pem=ca_pem,
        bearer=bearer,
        endpoint_ip=endpoint_ip,
        endpoint_port=endpoint_port,
        artifact_bytes=artifact_bytes,
        artifact_sha256=artifact_sha256,
        tar_bytes=tar_bytes,
        tar_sha256=tar_sha256,
        image_ref=image_ref,
        image_id=image_id,
        helper_image_id=helper_image_id,
        now=now,
    )
    annotations = _annotations(
        target,
        endpoint_ip=endpoint_ip,
        endpoint_port=endpoint_port,
        artifact_bytes=artifact_bytes,
        artifact_sha256=artifact_sha256,
        tar_bytes=tar_bytes,
        tar_sha256=tar_sha256,
        image_ref=image_ref,
        image_id=image_id,
        helper_image_id=helper_image_id,
        certificate_sha256=certificate_sha256,
    )
    ca = {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": _metadata("nri-image-import-ca-v0209", target, annotations),
        "immutable": True,
        "data": {"ca-certificates.crt": ca_pem.decode("ascii")},
    }
    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": _metadata("nri-image-import-auth-v0209", target, annotations),
        "immutable": True,
        "type": "Opaque",
        "data": {"bearer": base64.b64encode(bearer.rstrip(b"\n")).decode("ascii")},
    }
    policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": _metadata("nri-image-import-egress-v0209", target, annotations),
        "spec": {
            "podSelector": {"matchLabels": {"gpu-platform.dev/pilot": LABEL}},
            "policyTypes": ["Ingress", "Egress"],
            "egress": [
                {
                    "to": [{"ipBlock": {"cidr": endpoint_ip + "/32"}}],
                    "ports": [{"protocol": "TCP", "port": endpoint_port}],
                }
            ],
        },
    }
    pod = {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": _metadata("nri-image-import-v0209", target, annotations),
        "spec": {
            "automountServiceAccountToken": False,
            "enableServiceLinks": False,
            "nodeName": target["node"],
            "restartPolicy": "Never",
            "activeDeadlineSeconds": 420,
            "terminationGracePeriodSeconds": 1,
            "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
            "containers": [
                {
                    "name": "importer",
                    "image": HELPER_IMAGE,
                    "imagePullPolicy": "Never",
                    "command": ["/bin/sh", "-eu", "-c"],
                    "args": [
                        _command(
                            endpoint_ip=endpoint_ip,
                            endpoint_port=endpoint_port,
                            artifact_bytes=artifact_bytes,
                            artifact_sha256=artifact_sha256,
                            tar_bytes=tar_bytes,
                            tar_sha256=tar_sha256,
                            image_ref=image_ref,
                        )
                    ],
                    "securityContext": {
                        "runAsNonRoot": False,
                        "runAsUser": 0,
                        "runAsGroup": 0,
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "capabilities": {"drop": ["ALL"]},
                    },
                    "resources": {
                        "requests": {"cpu": "50m", "memory": "64Mi", "ephemeral-storage": "320Mi"},
                        "limits": {"cpu": "500m", "memory": "256Mi", "ephemeral-storage": "400Mi"},
                    },
                    "volumeMounts": [
                        {"name": "work", "mountPath": "/work"},
                        {
                            "name": "ca",
                            "mountPath": "/etc/ssl/certs/ca-certificates.crt",
                            "subPath": "ca-certificates.crt",
                            "readOnly": True,
                        },
                        {"name": "auth", "mountPath": "/run/import-auth", "readOnly": True},
                        {"name": "host-ctr", "mountPath": "/host/ctr", "readOnly": True},
                        {
                            "name": "containerd-socket",
                            "mountPath": "/run/containerd.sock",
                            "readOnly": True,
                        },
                    ],
                }
            ],
            "volumes": [
                {"name": "work", "emptyDir": {"sizeLimit": "400Mi"}},
                {"name": "ca", "configMap": {"name": ca["metadata"]["name"], "defaultMode": 292}},
                {
                    "name": "auth",
                    "secret": {"secretName": secret["metadata"]["name"], "defaultMode": 256},
                },
                {"name": "host-ctr", "hostPath": {"path": CTR_PATH, "type": "File"}},
                {"name": "containerd-socket", "hostPath": {"path": SOCKET_PATH, "type": "Socket"}},
            ],
        },
    }
    plan = [ca, secret, policy, pod]
    validate_plan(plan, target=target, bearer=bearer)
    return plan


def validate_plan(plan, *, target, bearer=None, now=None):
    check(type(plan) is list and len(plan) == 4, "SecureImportPlanInvalid")
    expected = [
        ("ConfigMap", "nri-image-import-ca-v0209"),
        ("Secret", "nri-image-import-auth-v0209"),
        ("NetworkPolicy", "nri-image-import-egress-v0209"),
        ("Pod", "nri-image-import-v0209"),
    ]
    for item, identity in zip(plan, expected, strict=True):
        check(
            type(item) is dict
            and (item.get("kind"), item.get("metadata", {}).get("name")) == identity
            and set(item.get("metadata", {})) == {"name", "namespace", "labels", "annotations"}
            and item["metadata"].get("namespace") == target["system_namespace"]
            and item["metadata"].get("labels") == {"gpu-platform.dev/pilot": LABEL},
            "SecureImportPlanInvalid",
        )
    annotations = plan[0]["metadata"].get("annotations")
    check(
        type(annotations) is dict
        and set(annotations) == ANNOTATION_KEYS
        and all(item["metadata"].get("annotations") == annotations for item in plan)
        and annotations.get("gpu-platform.dev/cluster-uid") == target["cluster_uid"]
        and annotations.get("gpu-platform.dev/namespace-uid") == target["system_namespace_uid"]
        and annotations.get("gpu-platform.dev/node-uid") == target["node_uid"]
        and annotations.get("gpu-platform.dev/boot-id") == target["boot_id"],
        "SecureImportPlanInvalid",
    )
    check(
        target.get("ca_sha256") is None
        or annotations.get("gpu-platform.dev/target-ca-sha256") == target["ca_sha256"],
        "SecureImportPlanInvalid",
    )
    try:
        endpoint_ip, endpoint_port_raw = annotations["gpu-platform.dev/endpoint"].rsplit(":", 1)
        endpoint_address = ipaddress.ip_address(endpoint_ip)
        endpoint_port = int(endpoint_port_raw)
        artifact_bytes = int(annotations["gpu-platform.dev/artifact-bytes"])
        tar_bytes = int(annotations["gpu-platform.dev/tar-bytes"])
        artifact_sha256 = annotations["gpu-platform.dev/artifact-sha256"]
        tar_sha256 = annotations["gpu-platform.dev/tar-sha256"]
        image_ref = annotations["gpu-platform.dev/image-ref"]
        image_id = annotations["gpu-platform.dev/image-id"]
        helper_image_id = annotations["gpu-platform.dev/helper-image-id"]
        ca_pem = plan[0]["data"]["ca-certificates.crt"].encode("ascii")
        secret_bearer = base64.b64decode(plan[1]["data"]["bearer"], validate=True)
        certificate = x509.load_pem_x509_certificate(ca_pem)
        certificate_sha256 = validate_certificate(
            ca_pem,
            endpoint_ip,
            now=now or certificate.not_valid_before_utc + timedelta(seconds=1),
        )
    except (KeyError, ValueError, TypeError, UnicodeEncodeError) as error:
        raise ValueError("SecureImportPlanInvalid") from error
    check(
        endpoint_address.version == 4
        and any(endpoint_address in network for network in RFC1918)
        and 0 < endpoint_port <= 65535
        and 0 < artifact_bytes <= MAX_ARTIFACT_BYTES
        and artifact_bytes < tar_bytes <= 400 * 1024 * 1024
        and SHA256.fullmatch(artifact_sha256)
        and SHA256.fullmatch(tar_sha256)
        and artifact_sha256 != tar_sha256
        and IMAGE_REF.fullmatch(image_ref)
        and SHA256.fullmatch(annotations.get("gpu-platform.dev/target-ca-sha256", ""))
        and set(plan[0]) == {"apiVersion", "kind", "metadata", "immutable", "data"}
        and plan[0].get("apiVersion") == "v1"
        and plan[0].get("immutable") is True
        and set(plan[0].get("data", {})) == {"ca-certificates.crt"}
        and set(plan[1]) == {"apiVersion", "kind", "metadata", "immutable", "type", "data"}
        and plan[1].get("apiVersion") == "v1"
        and plan[1].get("immutable") is True
        and plan[1].get("type") == "Opaque"
        and set(plan[1].get("data", {})) == {"bearer"}
        and TOKEN.fullmatch(secret_bearer) is not None
        and annotations.get("gpu-platform.dev/certificate-sha256") == certificate_sha256,
        "SecureImportPlanInvalid",
    )
    if bearer is not None:
        check(
            plan[1].get("data", {}).get("bearer")
            == base64.b64encode(bearer.rstrip(b"\n")).decode("ascii"),
            "SecureImportPlanInvalid",
        )
        for item in (plan[0], plan[2], plan[3]):
            check(bearer.rstrip(b"\n") not in canonical(item), "SecureImportPlanInvalid")
    check(
        set(plan[2]) == {"apiVersion", "kind", "metadata", "spec"}
        and plan[2].get("apiVersion") == "networking.k8s.io/v1"
        and plan[2].get("spec")
        == {
            "podSelector": {"matchLabels": {"gpu-platform.dev/pilot": LABEL}},
            "policyTypes": ["Ingress", "Egress"],
            "egress": [
                {
                    "to": [{"ipBlock": {"cidr": endpoint_ip + "/32"}}],
                    "ports": [{"protocol": "TCP", "port": endpoint_port}],
                }
            ],
        },
        "SecureImportPlanInvalid",
    )
    try:
        pod = plan[3]
        container = pod["spec"]["containers"][0]
        host_paths = {
            volume["hostPath"]["path"]: volume["hostPath"]["type"]
            for volume in pod["spec"]["volumes"]
            if "hostPath" in volume
        }
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("SecureImportPlanInvalid") from error
    current_command = _command(
        endpoint_ip=endpoint_ip,
        endpoint_port=endpoint_port,
        artifact_bytes=artifact_bytes,
        artifact_sha256=artifact_sha256,
        tar_bytes=tar_bytes,
        tar_sha256=tar_sha256,
        image_ref=image_ref,
    )
    # Cleanup must remain possible for the exact OpenSSL plan produced just
    # before --index-name was added.  New renders always use current_command;
    # this one-line predecessor is accepted only as an immutable existing
    # plan and cannot be produced by render_plan.
    predecessor_command = current_command.replace(
        f"images import --index-name '{image_ref}' /work/image.tar",
        "images import /work/image.tar",
        1,
    )
    check(
        set(pod) == {"apiVersion", "kind", "metadata", "spec"}
        and pod.get("apiVersion") == "v1"
        and set(pod["spec"])
        == {
            "automountServiceAccountToken",
            "enableServiceLinks",
            "nodeName",
            "restartPolicy",
            "activeDeadlineSeconds",
            "terminationGracePeriodSeconds",
            "securityContext",
            "containers",
            "volumes",
        }
        and pod["spec"]["automountServiceAccountToken"] is False
        and pod["spec"]["enableServiceLinks"] is False
        and pod["spec"]["nodeName"] == target["node"]
        and pod["spec"]["activeDeadlineSeconds"] == 420
        and pod["spec"]["restartPolicy"] == "Never"
        and pod["spec"]["terminationGracePeriodSeconds"] == 1
        and pod["spec"]["securityContext"] == {"seccompProfile": {"type": "RuntimeDefault"}}
        and len(pod["spec"]["containers"]) == 1
        and set(container)
        == {
            "name",
            "image",
            "imagePullPolicy",
            "command",
            "args",
            "securityContext",
            "resources",
            "volumeMounts",
        }
        and container["name"] == "importer"
        and container["image"] == HELPER_IMAGE
        and container["imagePullPolicy"] == "Never"
        and container["command"] == ["/bin/sh", "-eu", "-c"]
        and container["securityContext"]
        == {
            "runAsNonRoot": False,
            "runAsUser": 0,
            "runAsGroup": 0,
            "allowPrivilegeEscalation": False,
            "readOnlyRootFilesystem": True,
            "capabilities": {"drop": ["ALL"]},
        }
        and container["resources"]
        == {
            "requests": {"cpu": "50m", "memory": "64Mi", "ephemeral-storage": "320Mi"},
            "limits": {"cpu": "500m", "memory": "256Mi", "ephemeral-storage": "400Mi"},
        }
        and container["volumeMounts"]
        == [
            {"name": "work", "mountPath": "/work"},
            {
                "name": "ca",
                "mountPath": "/etc/ssl/certs/ca-certificates.crt",
                "subPath": "ca-certificates.crt",
                "readOnly": True,
            },
            {"name": "auth", "mountPath": "/run/import-auth", "readOnly": True},
            {"name": "host-ctr", "mountPath": "/host/ctr", "readOnly": True},
            {
                "name": "containerd-socket",
                "mountPath": "/run/containerd.sock",
                "readOnly": True,
            },
        ]
        and container["args"] in ([current_command], [predecessor_command])
        and IMAGE_ID.fullmatch(image_id)
        and IMAGE_ID.fullmatch(helper_image_id)
        and host_paths == {CTR_PATH: "File", SOCKET_PATH: "Socket"}
        and pod["spec"]["volumes"]
        == [
            {"name": "work", "emptyDir": {"sizeLimit": "400Mi"}},
            {
                "name": "ca",
                "configMap": {"name": "nri-image-import-ca-v0209", "defaultMode": 292},
            },
            {
                "name": "auth",
                "secret": {"secretName": "nri-image-import-auth-v0209", "defaultMode": 256},
            },
            {"name": "host-ctr", "hostPath": {"path": CTR_PATH, "type": "File"}},
            {
                "name": "containerd-socket",
                "hostPath": {"path": SOCKET_PATH, "type": "Socket"},
            },
        ],
        "SecureImportPlanInvalid",
    )
    return True


def _new_directory(path):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "SecureImportOutputInvalid")
    try:
        os.mkdir(path, 0o700)
    except OSError as error:
        raise ValueError("SecureImportOutputInvalid") from error
    opened = os.lstat(path)
    check(
        stat.S_ISDIR(opened.st_mode)
        and opened.st_uid == os.geteuid()
        and stat.S_IMODE(opened.st_mode) == 0o700,
        "SecureImportOutputInvalid",
    )
    return path


def _write_new(path, raw):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        written = 0
        while written < len(raw):
            count = os.write(descriptor, raw[written:])
            check(count > 0, "SecureImportOutputInvalid")
            written += count
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_plan(directory, plan, *, target):
    validate_plan(plan, target=target)
    directory = _new_directory(directory)
    files = []
    names = ("01-ca.json", "02-secret.json", "03-network-policy.json", "04-pod.json")
    for name, item in zip(names, plan, strict=True):
        raw = canonical(item) + b"\n"
        _write_new(directory / name, raw)
        files.append(
            {
                "file": name,
                "kind": item["kind"],
                "name": item["metadata"]["name"],
                "namespace": item["metadata"]["namespace"],
                "bytes": len(raw),
                "sha256": _sha(raw),
                "contains_secret": item["kind"] == "Secret",
            }
        )
    receipt = {
        "contract": CONTRACT,
        "cluster_uid": target["cluster_uid"],
        "namespace_uid": target["system_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "target_ca_sha256": target["ca_sha256"],
        "objects": files,
        "plan_sha256": _sha(canonical([entry["sha256"] for entry in files])),
        "cluster_mutation_performed": False,
        "node_import_performed": False,
        "explicit_approval_required_before_create": True,
    }
    _write_new(directory / "receipt.json", canonical(receipt) + b"\n")
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return receipt


def verify_directory(directory, *, now=None, require_current=True):
    check(type(require_current) is bool, "SecureImportReceiptInvalid")
    directory = Path(directory)
    check(directory.is_absolute() and ".." not in directory.parts, "SecureImportOutputInvalid")
    opened = os.lstat(directory)
    check(
        stat.S_ISDIR(opened.st_mode)
        and opened.st_uid == os.geteuid()
        and stat.S_IMODE(opened.st_mode) == 0o700,
        "SecureImportOutputInvalid",
    )
    receipt = json.loads(_read_private(directory / "receipt.json", maximum=65536))
    check(receipt.get("contract") == CONTRACT, "SecureImportReceiptInvalid")
    digests = []
    plan = []
    expected_files = ("01-ca.json", "02-secret.json", "03-network-policy.json", "04-pod.json")
    entries = receipt.get("objects", [])
    check(
        type(entries) is list and [entry.get("file") for entry in entries] == list(expected_files),
        "SecureImportReceiptInvalid",
    )
    for entry in entries:
        check(
            set(entry)
            == {"file", "kind", "name", "namespace", "bytes", "sha256", "contains_secret"},
            "SecureImportReceiptInvalid",
        )
        raw = _read_private(directory / entry["file"], maximum=1024 * 1024)
        check(
            len(raw) == entry["bytes"] and _sha(raw) == entry["sha256"],
            "SecureImportReceiptInvalid",
        )
        item = json.loads(raw)
        check(
            item.get("kind") == entry["kind"]
            and item.get("metadata", {}).get("name") == entry["name"],
            "SecureImportReceiptInvalid",
        )
        digests.append(entry["sha256"])
        plan.append(item)
    check(
        len(digests) == 4
        and _sha(canonical(digests)) == receipt.get("plan_sha256")
        and receipt.get("cluster_mutation_performed") is False
        and receipt.get("node_import_performed") is False,
        "SecureImportReceiptInvalid",
    )
    verification_target = {
        "system_namespace": plan[0]["metadata"].get("namespace"),
        "node": plan[3].get("spec", {}).get("nodeName"),
        "cluster_uid": receipt.get("cluster_uid"),
        "system_namespace_uid": receipt.get("namespace_uid"),
        "node_uid": receipt.get("node_uid"),
        "boot_id": receipt.get("boot_id"),
        "ca_sha256": receipt.get("target_ca_sha256"),
    }
    try:
        validation_time = (now or datetime.now(UTC)) if require_current else None
        validate_plan(plan, target=verification_target, now=validation_time)
    except (IndexError, KeyError, ValueError, TypeError) as error:
        raise ValueError("SecureImportReceiptInvalid") from error
    return {
        "contract": CONTRACT,
        "objects_verified": 4,
        "plan_sha256": receipt["plan_sha256"],
        "contains_secret_file": True,
        "cluster_mutation_performed": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    render = subparsers.add_parser("render")
    render.add_argument("--target", required=True)
    render.add_argument("--ca-certificate", required=True)
    render.add_argument("--token-file", required=True)
    render.add_argument("--endpoint-ip", required=True)
    render.add_argument("--endpoint-port", required=True, type=int)
    render.add_argument("--artifact-bytes", required=True, type=int)
    render.add_argument("--artifact-sha256", required=True)
    render.add_argument("--tar-bytes", required=True, type=int)
    render.add_argument("--tar-sha256", required=True)
    render.add_argument("--image-ref", required=True)
    render.add_argument("--image-id", required=True)
    render.add_argument("--helper-image-id", required=True)
    render.add_argument("--output-directory", required=True)
    verify = subparsers.add_parser("verify")
    verify.add_argument("--directory", required=True)
    args = parser.parse_args(argv)
    if args.command == "verify":
        print(json.dumps(verify_directory(args.directory), sort_keys=True))
        return
    target = load_target(args.target)
    ca_pem = _read_private(args.ca_certificate, maximum=1024 * 1024)
    bearer = _read_private(args.token_file, maximum=65)
    plan = render_plan(
        target=target,
        ca_pem=ca_pem,
        bearer=bearer,
        endpoint_ip=args.endpoint_ip,
        endpoint_port=args.endpoint_port,
        artifact_bytes=args.artifact_bytes,
        artifact_sha256=args.artifact_sha256,
        tar_bytes=args.tar_bytes,
        tar_sha256=args.tar_sha256,
        image_ref=args.image_ref,
        image_id=args.image_id,
        helper_image_id=args.helper_image_id,
    )
    receipt = write_plan(args.output_directory, plan, target=target)
    print(
        json.dumps(
            {
                "contract": receipt["contract"],
                "objects_rendered": len(receipt["objects"]),
                "plan_sha256": receipt["plan_sha256"],
                "cluster_mutation_performed": False,
                "explicit_approval_required_before_create": True,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
