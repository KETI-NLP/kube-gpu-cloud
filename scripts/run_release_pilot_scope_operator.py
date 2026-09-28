"""Drive one reviewed serving-scope command through an owner-private kubectl proxy."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from uuid import UUID

import httpx

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.adapters.postgres.database import Database  # noqa: E402
from gpu_platform.adapters.serving_scope_provisioner import (  # noqa: E402
    KubernetesServingScopeProvisioner,
)
from gpu_platform.application.serving_scope_operator import (  # noqa: E402
    IMMUTABLE_DESCRIPTOR_KEYS,
    ServingScopeOneShotOperator,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import private_fd, read_private  # noqa: E402

PLAN_CONTRACT = "gpu-platform-serving-scope-owner-plan/v1"
RECEIPT_CONTRACT = "gpu-platform-release-pilot-scope-owner-receipt/v1"
PROXY_CHECK_CONTRACT = "gpu-platform-release-pilot-scope-owner-proxy-check/v1"
MAX_PRIVATE_BYTES = 1024 * 1024
MAX_RESPONSE_BYTES = 1024 * 1024
CLUSTER_PATH = "/api/v1/namespaces/kube-system"
PLAN_FILE = "plan.json"
RECEIPT_FILE = "receipt.json"
PLAN_KEYS = IMMUTABLE_DESCRIPTOR_KEYS | {
    "expected_subject",
    "prepared_at",
    "descriptor_sha256",
}


def _check(condition, code):
    if not condition:
        raise ValueError(code)


def _write_new(path, value):
    raw = canonical(value) + b"\n"
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            _check(written > 0, "ScopeOperatorWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _new_directory(path):
    path = Path(path)
    _check(path.is_absolute() and ".." not in path.parts, "ScopeOperatorDirectoryInvalid")
    try:
        os.mkdir(path, 0o700)
    except OSError as error:
        raise ValueError("ScopeOperatorDirectoryExists") from error
    info = os.lstat(path)
    _check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "ScopeOperatorDirectoryInvalid",
    )
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return path


def _existing_directory(path):
    path = Path(path)
    info = os.lstat(path)
    _check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "ScopeOperatorDirectoryInvalid",
    )
    return path


def _unique_json(raw, code):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            _check(key not in value, code)
            value[key] = item
        return value

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeDecodeError, ValueError):
        raise ValueError(code) from None
    _check(isinstance(value, dict), code)
    return value


def _plan(path):
    value = _unique_json(read_private(path, maximum=MAX_PRIVATE_BYTES), "ScopeOperatorPlanInvalid")
    _check(
        set(value) == PLAN_KEYS
        and value.get("contract") == PLAN_CONTRACT
        and value.get("descriptor_sha256")
        == digest({key: item for key, item in value.items() if key != "descriptor_sha256"}),
        "ScopeOperatorPlanInvalid",
    )
    UUID(value["scope_id"])
    UUID(value["command_id"])
    UUID(value["cluster_uid"])
    return value


def _database_url(path):
    raw = read_private(path, maximum=64 * 1024)
    try:
        value = raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise ValueError("ScopeOperatorDatabaseUrlInvalid") from None
    _check(value and "\x00" not in value and "\n" not in value, "ScopeOperatorDatabaseUrlInvalid")
    return value


def _whoami(kubeconfig_fd, expected_subject, *, runner=subprocess.run):
    _check(
        isinstance(expected_subject, str)
        and 0 < len(expected_subject) <= 256
        and expected_subject.strip() == expected_subject
        and all(32 < ord(value) < 127 for value in expected_subject),
        "ScopeOperatorSubjectInvalid",
    )
    try:
        result = runner(
            [
                "kubectl",
                "--kubeconfig",
                f"/proc/self/fd/{kubeconfig_fd}",
                "--request-timeout=10s",
                "auth",
                "whoami",
                "-o",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            pass_fds=(kubeconfig_fd,),
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("ScopeOperatorSubjectUnavailable") from None
    _check(
        result.returncode == 0 and len(result.stdout.encode("utf-8")) <= 64 * 1024,
        "ScopeOperatorSubjectUnavailable",
    )
    value = _unique_json(result.stdout.encode(), "ScopeOperatorSubjectUnavailable")
    actual = value.get("status", {}).get("userInfo", {}).get("username")
    _check(
        value.get("apiVersion") == "authentication.k8s.io/v1"
        and value.get("kind") == "SelfSubjectReview"
        and actual == expected_subject,
        "ScopeOperatorSubjectChanged",
    )
    return actual


def _fd_identity(descriptor):
    info = os.fstat(descriptor)
    _check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and info.st_mode & 0o077 == 0
        and 0 < info.st_size <= MAX_PRIVATE_BYTES,
        "ScopeOperatorCredentialChanged",
    )
    raw = bytearray()
    offset = 0
    while offset < info.st_size:
        part = os.pread(descriptor, min(4096, info.st_size - offset), offset)
        _check(part, "ScopeOperatorCredentialChanged")
        raw.extend(part)
        offset += len(part)
    _check(len(raw) == info.st_size, "ScopeOperatorCredentialChanged")
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        hashlib.sha256(raw).digest(),
    )


def _method_paths(objects):
    allowed = {CLUSTER_PATH: {"GET"}}
    for item in objects:
        allowed.setdefault(item["collection_path"], set()).add("POST")
        allowed.setdefault(item["object_path"], set()).update({"GET", "DELETE"})
    return allowed


class KubectlProxyAPI:
    """Exact-path local UDS proxy; kubeconfig bytes never leave the inherited FD."""

    def __init__(
        self,
        kubeconfig,
        expected_subject,
        allowed,
        *,
        runner=subprocess.run,
        popen=subprocess.Popen,
        client_factory=httpx.Client,
    ):
        self.allowed = allowed
        self.counts: Counter[str] = Counter()
        self.kubeconfig_fd, _ = private_fd(kubeconfig, maximum=MAX_PRIVATE_BYTES)
        self.kubeconfig_identity = _fd_identity(self.kubeconfig_fd)
        self.process = None
        self.http: httpx.Client | None = None
        self.directory = None
        try:
            self.subject = _whoami(self.kubeconfig_fd, expected_subject, runner=runner)
            self._credential_current()
            self.directory = Path(tempfile.mkdtemp(prefix="gpu-scope-owner-"))
            os.chmod(self.directory, 0o700)
            socket_path = self.directory / "proxy.sock"
            accepted = "^(?:" + "|".join(re.escape(path) for path in sorted(allowed)) + ")$"
            self.process = popen(
                [
                    "kubectl",
                    "--kubeconfig",
                    f"/proc/self/fd/{self.kubeconfig_fd}",
                    "--request-timeout=10s",
                    "proxy",
                    "--unix-socket=" + str(socket_path),
                    "--api-prefix=/",
                    "--accept-hosts=^localhost$",
                    "--accept-paths=" + accepted,
                    "--reject-methods=^(CONNECT|HEAD|OPTIONS|PATCH|PUT|TRACE)$",
                    "--www=",
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                pass_fds=(self.kubeconfig_fd,),
                umask=0o077,
            )
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise ValueError("ScopeOperatorProxyFailed")
                try:
                    info = os.lstat(socket_path)
                except FileNotFoundError:
                    time.sleep(0.02)
                    continue
                _check(
                    stat.S_ISSOCK(info.st_mode)
                    and info.st_uid == os.geteuid()
                    and info.st_mode & 0o077 == 0,
                    "ScopeOperatorProxyInvalid",
                )
                break
            else:
                raise ValueError("ScopeOperatorProxyTimeout")
            self._credential_current()
            self.http = client_factory(
                base_url="http://localhost/",
                transport=httpx.HTTPTransport(uds=str(socket_path)),
                trust_env=False,
                follow_redirects=False,
                timeout=10,
            )
        except BaseException:
            self.close()
            raise

    def _credential_current(self):
        _check(
            _fd_identity(self.kubeconfig_fd) == self.kubeconfig_identity,
            "ScopeOperatorCredentialChanged",
        )

    def request(self, method, path, body=None):
        _check(method in self.allowed.get(path, set()), "ScopeOperatorPathDenied")
        _check(
            (method == "POST") == (body is not None) or method == "DELETE",
            "ScopeOperatorBodyInvalid",
        )
        if method == "DELETE":
            _check(isinstance(body, dict), "ScopeOperatorBodyInvalid")
        self._credential_current()
        assert self.http is not None
        self.counts[method] += 1
        started = time.monotonic()
        with self.http.stream(
            method,
            path,
            json=body,
            headers={"Accept": "application/json", "Accept-Encoding": "identity"},
        ) as response:
            if response.status_code not in {200, 201, 202}:
                return response.status_code, {}
            _check(
                response.headers.get("Content-Encoding", "identity") == "identity",
                "ScopeOperatorResponseEncodingInvalid",
            )
            _check(
                response.headers.get("Content-Type", "").split(";", 1)[0].strip()
                == "application/json",
                "ScopeOperatorResponseTypeInvalid",
            )
            data = bytearray()
            for part in response.iter_raw():
                _check(time.monotonic() - started <= 10, "ScopeOperatorResponseTimeout")
                data.extend(part)
                _check(len(data) <= MAX_RESPONSE_BYTES, "ScopeOperatorResponseTooLarge")
        value = _unique_json(bytes(data), "ScopeOperatorResponseInvalid")
        return response.status_code, value

    def close(self):
        if self.http is not None:
            self.http.close()
            self.http = None
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
            self.process = None
        if hasattr(self, "kubeconfig_fd"):
            os.close(self.kubeconfig_fd)
            del self.kubeconfig_fd
        if self.directory is not None:
            shutil.rmtree(self.directory)
            self.directory = None


def prepare(args):
    output = _new_directory(args.directory)
    db = None
    api = None
    try:
        db = Database(_database_url(args.database_url_file), max_size=2)
        api = KubectlProxyAPI(args.kubeconfig, args.expected_subject, {CLUSTER_PATH: {"GET"}})
        runtime = KubernetesServingScopeProvisioner(api, args.expected_cluster_uid)
        core = ServingScopeOneShotOperator(db.uow, runtime).prepare(
            args.scope_id, args.expected_cluster_uid, args.expected_plan_sha256
        )
        value = {
            **core,
            "contract": PLAN_CONTRACT,
            "expected_subject": api.subject,
            "prepared_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        value["descriptor_sha256"] = digest(value)
        _write_new(output / PLAN_FILE, value)
        directory_fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return {
            "contract": PLAN_CONTRACT,
            "scope_id": value["scope_id"],
            "command_id": value["command_id"],
            "descriptor_sha256": value["descriptor_sha256"],
            "cluster_mutation_performed": False,
        }
    except BaseException:
        if not any(output.iterdir()):
            output.rmdir()
        raise
    finally:
        if api is not None:
            api.close()
        if db is not None:
            db.close()


def proxy_check(args):
    api = KubectlProxyAPI(args.kubeconfig, args.expected_subject, {CLUSTER_PATH: {"GET"}})
    try:
        KubernetesServingScopeProvisioner(api, args.expected_cluster_uid).assert_cluster(
            {"cluster_uid": args.expected_cluster_uid}
        )
        return {
            "contract": PROXY_CHECK_CONTRACT,
            "cluster_uid": str(args.expected_cluster_uid),
            "subject": api.subject,
            "allowed_paths": 1,
            "get_requests": api.counts["GET"],
            "cluster_mutation_performed": False,
        }
    finally:
        api.close()


def execute(args):
    directory = _existing_directory(args.directory)
    value = _plan(directory / PLAN_FILE)
    _check(not (directory / RECEIPT_FILE).exists(), "ScopeOperatorReceiptExists")
    core = {key: value[key] for key in IMMUTABLE_DESCRIPTOR_KEYS}
    allowed = _method_paths(core["objects"])
    db = Database(_database_url(args.database_url_file), max_size=2)
    api = None
    try:
        api = KubectlProxyAPI(args.kubeconfig, value["expected_subject"], allowed)
        runtime = KubernetesServingScopeProvisioner(api, core["cluster_uid"])
        result = ServingScopeOneShotOperator(db.uow, runtime).execute(
            core, max_turns=args.max_turns
        )
        receipt = {
            "contract": RECEIPT_CONTRACT,
            "descriptor_sha256": value["descriptor_sha256"],
            "expected_subject": value["expected_subject"],
            "cluster_uid": value["cluster_uid"],
            "plan_sha256": value["plan_sha256"],
            "namespace": value["namespace"],
            "queue": value["queue"],
            "api_requests": {key: api.counts[key] for key in ("GET", "POST", "DELETE")},
            "result": result,
        }
        receipt["receipt_sha256"] = digest(receipt)
        _write_new(directory / RECEIPT_FILE, receipt)
        return {
            "contract": RECEIPT_CONTRACT,
            "scope_id": result["scope_id"],
            "command_id": result["command_id"],
            "accepted": result["accepted"],
            "receipt_sha256": receipt["receipt_sha256"],
        }
    finally:
        if api is not None:
            api.close()
        db.close()


def verify(args):
    directory = _existing_directory(args.directory)
    value = _plan(directory / PLAN_FILE)
    receipt_path = directory / RECEIPT_FILE
    if not receipt_path.exists():
        return {
            "contract": PLAN_CONTRACT,
            "descriptor_sha256": value["descriptor_sha256"],
            "receipt_present": False,
        }
    receipt = _unique_json(
        read_private(receipt_path, maximum=MAX_PRIVATE_BYTES), "ScopeOperatorReceiptInvalid"
    )
    _check(
        set(receipt)
        == {
            "contract",
            "descriptor_sha256",
            "expected_subject",
            "cluster_uid",
            "plan_sha256",
            "namespace",
            "queue",
            "api_requests",
            "result",
            "receipt_sha256",
        }
        and receipt["contract"] == RECEIPT_CONTRACT
        and receipt["descriptor_sha256"] == value["descriptor_sha256"]
        and receipt["receipt_sha256"]
        == digest({key: item for key, item in receipt.items() if key != "receipt_sha256"}),
        "ScopeOperatorReceiptInvalid",
    )
    return {
        "contract": RECEIPT_CONTRACT,
        "descriptor_sha256": value["descriptor_sha256"],
        "receipt_sha256": receipt["receipt_sha256"],
        "accepted": receipt["result"]["accepted"],
        "receipt_present": True,
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--kubeconfig", type=Path, required=True)
    prepare_parser.add_argument("--database-url-file", type=Path, required=True)
    prepare_parser.add_argument("--directory", type=Path, required=True)
    prepare_parser.add_argument("--scope-id", type=UUID, required=True)
    prepare_parser.add_argument("--expected-cluster-uid", type=UUID, required=True)
    prepare_parser.add_argument("--expected-plan-sha256", required=True)
    prepare_parser.add_argument("--expected-subject", required=True)
    execute_parser = sub.add_parser("execute")
    execute_parser.add_argument("--kubeconfig", type=Path, required=True)
    execute_parser.add_argument("--database-url-file", type=Path, required=True)
    execute_parser.add_argument("--directory", type=Path, required=True)
    execute_parser.add_argument("--max-turns", type=int, default=64)
    proxy_parser = sub.add_parser("proxy-check")
    proxy_parser.add_argument("--kubeconfig", type=Path, required=True)
    proxy_parser.add_argument("--expected-cluster-uid", type=UUID, required=True)
    proxy_parser.add_argument("--expected-subject", required=True)
    verify_parser = sub.add_parser("verify")
    verify_parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        actions = {
            "prepare": prepare,
            "execute": execute,
            "proxy-check": proxy_check,
            "verify": verify,
        }
        result = actions[args.action](args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    if args.action == "execute" and not result["accepted"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
