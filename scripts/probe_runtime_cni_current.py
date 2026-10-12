"""Read-only current Canal credential SHA, never token export or CNI execution.

Original config/ELF/file identity must match. Only a credential content rotation
may be projected after independent original CA and native TLS SSR verification.
Caller obtains endpoint/principal from CURRENT Kubernetes Service/Canal spec.
No file writes, credential issuance, source epoch, allocation/fence/accounting.
"""

import base64
import hashlib
import http.client
import ipaddress
import json
import os
import re
import ssl
import stat
import sys
import time
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit

from gpu_platform_agent.scoped_runc import file_identity, opened
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence.node_observation import sha, uuid

CONFIG = Path("/etc/cni/net.d/10-canal.conflist")
CREDENTIAL = Path("/etc/cni/net.d/calico-kubeconfig")
BINARIES = Path("/opt/cni/bin")
CA = Path("/var/lib/rancher/rke2/agent/server-ca.crt")
BOOT = Path("/proc/sys/kernel/random/boot_id")
OWNER = 0
NAMES = {"loopback", "calico", "host-local", "portmap", "bandwidth"}


def check(value):
    if not value:
        raise ValueError("RuntimeCNIInputsRejected")


def pin(info):
    return dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)


def read(path, maximum, *, expected=None, keep=True):
    with opened(str(path), directory=False) as fd:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == OWNER)
        check(before.st_nlink == 1 and not before.st_mode & 0o6022)
        check(0 < before.st_size <= maximum)
        if expected is not None:
            check(pin(before) == {k: expected[k] for k in pin(before)})
            check(before.st_size == expected["bytes"])
        raw, hashed, size = b"", hashlib.sha256(), 0
        while part := os.read(fd, min(65536, before.st_size + 1 - size)):
            size += len(part)
            check(size <= before.st_size)
            hashed.update(part)
            if keep:
                raw += part
        check(size == before.st_size and file_identity(os.fstat(fd)) == file_identity(before))
        check(os.fstat(fd).st_gid == before.st_gid)
        with opened(str(path), directory=False) as current:
            check(file_identity(os.fstat(current)) == file_identity(before))
        return raw, hashed.hexdigest(), (file_identity(before), before.st_gid)


def one(raw, key):
    matches = re.findall(r"^\s*" + key + r":\s*(\S+)\s*$", raw, re.M)
    check(len(matches) == 1)
    value = matches[0]
    if value.startswith('"'):
        value = decode_json(value.encode(), "RuntimeCNIInputsRejected")
    check(type(value) is str and value and not value.startswith("'"))
    check(not any(c.isspace() for c in value))
    return value


def authenticate(endpoint, ca, credential, principal):
    """Native CA+hostname validation; redirects are NEVER followed."""
    origin = urlsplit(endpoint)
    context = ssl.create_default_context(cadata=ca.decode())
    connection = http.client.HTTPSConnection(origin.hostname, 443, timeout=15, context=context)
    try:
        connection.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            body=json.dumps(dict(apiVersion="authentication.k8s.io/v1", kind="SelfSubjectReview")),
            headers={"Authorization": "Bearer " + credential, "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        check(response.status == 201)
        raw = response.read(65537)
        check(len(raw) <= 65536)
        result = decode_json(raw, "RuntimeCNIInputsRejected")
        check(result["status"]["userInfo"]["username"] == principal)
    finally:
        connection.close()


def project(value):
    check(type(value) is dict and set(value) == {"inputs", "endpoint", "principal", "boot_id"})
    uuid(value["boot_id"])
    check(BOOT.read_text().strip() == value["boot_id"])
    origin = urlsplit(value["endpoint"])
    check(origin.scheme == "https" and origin.port == 443 and origin.path in {"", "/"})
    check(not origin.username and not origin.password and not origin.query and not origin.fragment)
    check(ipaddress.ip_address(origin.hostname).version == 4)
    check(
        re.fullmatch(
            r"system:serviceaccount:kube-system:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
            value["principal"],
        )
    )
    items = deepcopy(value["inputs"])
    check(type(items) is dict and set(items) == {"profile", "config", "credential", "binaries"})
    check(items["profile"] == "gpu-platform-original-canal-cni-inputs/v1")
    check(type(items["binaries"]) is dict and set(items["binaries"]) == NAMES)
    rows = [
        (items["config"], CONFIG, 0o600, 1024**2),
        (items["credential"], CREDENTIAL, 0o600, 1024**2),
        *[
            (items["binaries"][name], BINARIES / name, 0o755, 128 * 1024**2)
            for name in sorted(NAMES)
        ],
    ]
    before, content = {}, None
    old_digest = items["credential"]["sha256"]
    for item, path, mode, maximum in rows:
        check(
            type(item) is dict
            and set(item) == {"path", "device", "inode", "owner", "mode", "bytes", "sha256"}
        )
        check(item["path"] == str(path))
        check(
            all(
                type(item[k]) is int and item[k] >= 0
                for k in ("device", "inode", "owner", "mode", "bytes")
            )
        )
        check(
            item["inode"] > 0
            and item["device"] > 0
            and item["owner"] == OWNER
            and item["mode"] == stat.S_IFREG | mode
        )
        sha(item["sha256"])
        raw, digest, identity = read(path, maximum, expected=item, keep=path == CREDENTIAL)
        if path == CREDENTIAL:
            content = raw.decode()
            item["sha256"] = digest
        else:
            check(digest == item["sha256"])
        before[str(path)] = identity
    if content is None:
        raise ValueError("RuntimeCNIInputsRejected")
    check(
        not re.search(
            r"^\s*(exec|auth-provider|insecure-skip-tls-verify|client-key(?:-data)?|client-certificate(?:-data)?):",
            content,
            re.M,
        )
    )
    check(one(content, "server") == value["endpoint"])
    credential = one(content, "token")
    parts = credential.split(".")
    check(len(parts) == 3)
    claims = decode_json(
        base64.urlsafe_b64decode(parts[1] + "=" * ((-len(parts[1])) % 4)),
        "RuntimeCNIInputsRejected",
    )
    check(
        claims["sub"] == value["principal"]
        and type(claims["exp"]) is int
        and claims["exp"] > time.time() + 600
    )
    embedded_ca = base64.b64decode(one(content, "certificate-authority-data"), validate=True)
    original_ca, ca_digest, ca_identity = read(CA, 1024**2)
    check(original_ca == embedded_ca)
    authenticate(value["endpoint"], original_ca, credential, value["principal"])
    for item, path, _, maximum in rows:
        _, digest, identity = read(path, maximum, expected=item, keep=False)
        check(identity == before[str(path)] and digest == item["sha256"])
    final_ca, final_digest, final_identity = read(CA, 1024**2)
    check((final_ca, final_digest, final_identity) == (original_ca, ca_digest, ca_identity))
    check(BOOT.read_text().strip() == value["boot_id"])
    return dict(
        inputs=items,
        credential_external_SHA_change_only=old_digest != items["credential"]["sha256"],
        original_config_ELF_and_credential_identity_preserved=True,
        current_original_CA_equal=True,
        TLS_authenticated_principal=value["principal"],
        token_claims_exp=claims["exp"],
        credential_contents_exported=False,
        credential_claims_not_authority=True,
        host_writes=0,
        CNI_execution=0,
        allocation_fence_or_return_authority=False,
    )


def main():
    try:
        check(os.geteuid() == os.getegid() == 0)
        raw = sys.stdin.buffer.read(32769)
        check(len(raw) <= 32768)
        print(json.dumps(project(decode_json(raw, "RuntimeCNIInputsRejected"))))
        return 0
    except Exception:
        print("RuntimeCNIInputsRejected")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
