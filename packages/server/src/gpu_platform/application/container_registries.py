"""v4.28.0 Universal Container Registry Hub:
- Register external & cloud OCI registries: AWS ECR (pure-stdlib SigV4 token exchange),
  GCP Artifact Registry (_json_key), Docker Hub, GHCR, NVIDIA NGC, Harbor, and Custom OCI v2.
- Encrypted credential storage at rest (HKDF-CTR + HMAC-SHA256, zero plaintext leakage).
- Live OCI v2 `/v2/` connectivity & Bearer/Basic authentication testing.
- Multi-cluster Kubernetes `kubernetes.io/dockerconfigjson` `imagePullSecrets` synchronization.
- One-click In-Cluster OCI Registry provisioning (PVC + Deployment + Service + Pull-Through Cache).
- Dynamic image supply-chain allowlist & Pod `imagePullSecrets` resolution.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.cluster_registry import decrypt_blob, encrypt_blob
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.security_guardrails import (
    DEFAULT_ALLOWED_REGISTRIES,
    evaluate_image_policy,
)
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_REGISTRIES = "v4_28_container_registries"

SUPPORTED_REGISTRY_PROVIDERS = frozenset(
    {
        "aws_ecr",
        "gcp_gar",
        "dockerhub",
        "ghcr",
        "ngc",
        "harbor",
        "custom_oci",
        "in_cluster",
    }
)
SUPPORTED_IN_CLUSTER_ENGINES = frozenset({"registry2", "zot"})
_REG_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9\-_.]{1,62}$")
_K8S_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _normalize_endpoint(
    provider: str,
    endpoint: str,
    *,
    aws_account_id: str = "",
    aws_region: str = "",
    gcp_location: str = "",
) -> str:
    p = provider.strip().lower()
    raw = endpoint.strip()
    if raw:
        raw = re.sub(r"^https?://", "", raw, flags=re.IGNORECASE).rstrip("/")
        return raw
    if p == "dockerhub":
        return "registry-1.docker.io"
    if p == "ghcr":
        return "ghcr.io"
    if p == "ngc":
        return "nvcr.io"
    if p == "aws_ecr":
        acct = aws_account_id.strip()
        reg = (aws_region or "ap-northeast-2").strip()
        if not acct:
            raise ValueError(
                "aws_account_id or endpoint (e.g. 123456789012.dkr.ecr.ap-northeast-2.amazonaws.com) is required for aws_ecr"
            )
        return f"{acct}.dkr.ecr.{reg}.amazonaws.com"
    if p == "gcp_gar":
        loc = (gcp_location or "asia-northeast3").strip()
        return loc if loc.endswith("pkg.dev") else f"{loc}-docker.pkg.dev"
    raise ValueError(f"endpoint is required for provider '{p}'")


# ---------------------------------------------------------------------------
# Pure-stdlib AWS SigV4 ECR GetAuthorizationToken
# ---------------------------------------------------------------------------


def _aws_sigv4_sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def fetch_aws_ecr_docker_credentials(
    *,
    aws_access_key_id: str,
    aws_secret_access_key: str,
    aws_region: str,
    aws_session_token: str = "",
    timeout: float = 8.0,
) -> tuple[str, str, str]:
    """Call AWS ECR GetAuthorizationToken using pure-stdlib SigV4.

    Returns `(docker_username, docker_password, expires_at_iso)`.
    """
    region = (aws_region or "ap-northeast-2").strip()
    host = f"api.ecr.{region}.amazonaws.com"
    url = f"https://{host}/"
    payload = "{}"
    now = datetime.now(UTC)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    target = "AmazonEC2ContainerRegistry_V20150921.GetAuthorizationToken"

    canon_headers_map = {
        "content-type": "application/x-amz-json-1.1",
        "host": host,
        "x-amz-date": amz_date,
        "x-amz-target": target,
    }
    if aws_session_token.strip():
        canon_headers_map["x-amz-security-token"] = aws_session_token.strip()
    sorted_keys = sorted(canon_headers_map.keys())
    canon_headers = "".join(f"{k}:{canon_headers_map[k]}\n" for k in sorted_keys)
    signed_headers = ";".join(sorted_keys)
    canon_req = f"POST\n/\n\n{canon_headers}\n{signed_headers}\n{payload_hash}"
    cred_scope = f"{date_stamp}/{region}/ecr/aws4_request"
    string_to_sign = (
        f"AWS4-HMAC-SHA256\n{amz_date}\n{cred_scope}\n"
        f"{hashlib.sha256(canon_req.encode('utf-8')).hexdigest()}"
    )
    k_date = _aws_sigv4_sign(("AWS4" + aws_secret_access_key.strip()).encode("utf-8"), date_stamp)
    k_region = _aws_sigv4_sign(k_date, region)
    k_service = _aws_sigv4_sign(k_region, "ecr")
    k_signing = _aws_sigv4_sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    auth_header = (
        f"AWS4-HMAC-SHA256 Credential={aws_access_key_id.strip()}/{cred_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    headers = {
        "Content-Type": "application/x-amz-json-1.1",
        "X-Amz-Date": amz_date,
        "X-Amz-Target": target,
        "Authorization": auth_header,
    }
    if aws_session_token.strip():
        headers["X-Amz-Security-Token"] = aws_session_token.strip()

    req = urllib.request.Request(url, data=payload.encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    auth_list = list(data.get("authorizationData") or [])
    if not auth_list:
        raise RuntimeError("AWS ECR returned empty authorizationData")
    token_b64 = str(auth_list[0]["authorizationToken"])
    decoded = base64.b64decode(token_b64).decode("utf-8")
    user, _, pwd = decoded.partition(":")
    exp_ts = auth_list[0].get("expiresAt")
    exp_iso = (
        datetime.fromtimestamp(float(exp_ts), UTC).isoformat()
        if isinstance(exp_ts, (int, float))
        else _now_iso()
    )
    return user or "AWS", pwd, exp_iso


def build_dockerconfigjson_secret(
    *,
    secret_name: str,
    namespace: str,
    endpoint: str,
    username: str,
    password: str,
    registry_id: str,
    provider: str,
) -> dict[str, Any]:
    """Build a valid Kubernetes `kubernetes.io/dockerconfigjson` Secret manifest."""
    auth_b64 = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
    # Include both bare host and https:// for Docker Hub compatibility
    auths: dict[str, Any] = {
        endpoint: {"username": username, "password": password, "auth": auth_b64}
    }
    if endpoint in {"registry-1.docker.io", "docker.io"}:
        auths["https://index.docker.io/v1/"] = {
            "username": username,
            "password": password,
            "auth": auth_b64,
        }
    docker_cfg = json.dumps({"auths": auths}, separators=(",", ":")).encode("utf-8")
    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "type": "kubernetes.io/dockerconfigjson",
        "metadata": {
            "name": secret_name,
            "namespace": namespace,
            "labels": {
                "gpu-platform.io/registry-id": registry_id,
                "gpu-platform.io/registry-provider": provider,
                "gpu-platform.io/managed-by": "kube-gpu-cloud",
            },
        },
        "data": {
            ".dockerconfigjson": base64.b64encode(docker_cfg).decode("ascii"),
        },
    }


def _parse_www_authenticate_bearer(header_val: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if not header_val.lower().startswith("bearer "):
        return out
    rest = header_val[7:]
    for m in re.finditer(r'([a-zA-Z0-9_-]+)="([^"]*)"', rest):
        out[m.group(1).lower()] = m.group(2)
    return out


def probe_oci_registry_v2(
    *,
    endpoint: str,
    username: str = "",
    password: str = "",
    use_http: bool = False,
    insecure_skip_tls_verify: bool = False,
    timeout: float = 6.0,
) -> dict[str, Any]:
    """Live OCI Distribution v2 `/v2/` connectivity & authentication probe."""
    t0 = time.monotonic()
    scheme = "http" if use_http else "https"
    url = f"{scheme}://{endpoint.rstrip('/')}/v2/"
    ctx = ssl._create_unverified_context() if (not use_http and insecure_skip_tls_verify) else None
    headers = {"Accept": "application/json"}
    if username or password:
        tok = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
        headers["Authorization"] = f"Basic {tok}"

    try:
        req = urllib.request.Request(url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            ms = round((time.monotonic() - t0) * 1000.0, 1)
            return {
                "ok": True,
                "status": "Connected",
                "http_status": int(resp.status),
                "api_version": resp.headers.get("Docker-Distribution-Api-Version", "registry/2.0"),
                "latency_ms": ms,
                "checked_at": _now_iso(),
            }
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            www_auth = exc.headers.get("WWW-Authenticate", "")
            challenge = _parse_www_authenticate_bearer(www_auth)
            realm = challenge.get("realm")
            if realm:
                qs: dict[str, str] = {}
                if challenge.get("service"):
                    qs["service"] = challenge["service"]
                tok_url = realm + (("?" + urllib.parse.urlencode(qs)) if qs else "")
                tok_headers = {"Accept": "application/json"}
                if username or password:
                    b = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
                    tok_headers["Authorization"] = f"Basic {b}"
                try:
                    treq = urllib.request.Request(tok_url, headers=tok_headers, method="GET")
                    with urllib.request.urlopen(treq, timeout=timeout, context=ctx) as tresp:
                        tdata = json.loads(tresp.read().decode("utf-8"))
                        bearer = str(tdata.get("token") or tdata.get("access_token") or "")
                        if bearer:
                            v2req = urllib.request.Request(
                                url,
                                headers={
                                    "Authorization": f"Bearer {bearer}",
                                    "Accept": "application/json",
                                },
                                method="GET",
                            )
                            with urllib.request.urlopen(
                                v2req, timeout=timeout, context=ctx
                            ) as v2resp:
                                ms = round((time.monotonic() - t0) * 1000.0, 1)
                                return {
                                    "ok": True,
                                    "status": "Connected",
                                    "http_status": int(v2resp.status),
                                    "auth_flow": "oci_bearer_exchange",
                                    "latency_ms": ms,
                                    "checked_at": _now_iso(),
                                }
                except Exception as tok_exc:
                    ms = round((time.monotonic() - t0) * 1000.0, 1)
                    return {
                        "ok": False,
                        "status": "AuthFailed",
                        "http_status": 401,
                        "error": f"OCI Bearer token exchange failed: {tok_exc}",
                        "latency_ms": ms,
                        "checked_at": _now_iso(),
                    }
        ms = round((time.monotonic() - t0) * 1000.0, 1)
        return {
            "ok": False,
            "status": "AuthFailed" if exc.code in (401, 403) else "Error",
            "http_status": int(exc.code),
            "error": f"HTTP {exc.code}: {exc.reason}",
            "latency_ms": ms,
            "checked_at": _now_iso(),
        }
    except Exception as exc:
        ms = round((time.monotonic() - t0) * 1000.0, 1)
        return {
            "ok": False,
            "status": "Unreachable",
            "http_status": 0,
            "error": str(exc),
            "latency_ms": ms,
            "checked_at": _now_iso(),
        }


def build_in_cluster_registry_manifests(
    *,
    name: str,
    namespace: str,
    engine: str = "registry2",
    storage_class: str = "longhorn",
    size_gib: int = 200,
    service_type: str = "NodePort",
    node_port: int | None = 31550,
    pull_through_upstream: str | None = None,
    registry_id: str,
) -> dict[str, dict[str, Any]]:
    """Build complete Kubernetes manifests (PVC + Deployment + Service) for an In-Cluster OCI Registry."""
    clean = re.sub(r"[^a-z0-9-]", "-", name.strip().lower()).strip("-")[:42] or "oci-reg"
    app_name = f"gp-reg-{clean}"
    labels = {
        "app.kubernetes.io/name": app_name,
        "app.kubernetes.io/component": "container-registry",
        "gpu-platform.io/registry-id": registry_id,
        "gpu-platform.io/managed-by": "kube-gpu-cloud",
    }
    pvc_name = f"{app_name}-data"
    pvc = {
        "apiVersion": "v1",
        "kind": "PersistentVolumeClaim",
        "metadata": {"name": pvc_name, "namespace": namespace, "labels": labels},
        "spec": {
            "accessModes": ["ReadWriteOnce"],
            "storageClassName": storage_class.strip() or "longhorn",
            "resources": {"requests": {"storage": f"{int(size_gib)}Gi"}},
        },
    }

    if engine == "zot":
        image = "ghcr.io/project-zot/zot-linux-amd64:v2.1.1"
        cport = 5000
        mount_path = "/var/lib/registry"
        env: list[dict[str, str]] = []
    else:
        image = "registry:2.8.3"
        cport = 5000
        mount_path = "/var/lib/registry"
        env = [
            {"name": "REGISTRY_STORAGE_DELETE_ENABLED", "value": "true"},
            {"name": "REGISTRY_HTTP_ADDR", "value": "0.0.0.0:5000"},
        ]
        if pull_through_upstream and pull_through_upstream.strip():
            env.append({"name": "REGISTRY_PROXY_REMOTEURL", "value": pull_through_upstream.strip()})

    deployment = {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {"name": app_name, "namespace": namespace, "labels": labels},
        "spec": {
            "replicas": 1,
            "selector": {"matchLabels": {"app.kubernetes.io/name": app_name}},
            "template": {
                "metadata": {"labels": labels},
                "spec": {
                    "containers": [
                        {
                            "name": "registry",
                            "image": image,
                            "ports": [{"containerPort": cport, "name": "http"}],
                            "env": env,
                            "volumeMounts": [{"name": "registry-storage", "mountPath": mount_path}],
                            "readinessProbe": {
                                "httpGet": {"path": "/v2/", "port": cport},
                                "initialDelaySeconds": 5,
                                "periodSeconds": 10,
                            },
                            "livenessProbe": {
                                "httpGet": {"path": "/v2/", "port": cport},
                                "initialDelaySeconds": 10,
                                "periodSeconds": 20,
                            },
                        }
                    ],
                    "volumes": [
                        {
                            "name": "registry-storage",
                            "persistentVolumeClaim": {"claimName": pvc_name},
                        }
                    ],
                },
            },
        },
    }

    svc_type = "NodePort" if str(service_type).strip().lower() == "nodeport" else "ClusterIP"
    port_spec: dict[str, Any] = {
        "name": "http",
        "port": 5000,
        "targetPort": cport,
        "protocol": "TCP",
    }
    if svc_type == "NodePort" and node_port is not None:
        port_spec["nodePort"] = int(node_port)
    service = {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {"name": app_name, "namespace": namespace, "labels": labels},
        "spec": {
            "type": svc_type,
            "selector": {"app.kubernetes.io/name": app_name},
            "ports": [port_spec],
        },
    }
    return {"pvc": pvc, "deployment": deployment, "service": service}


class ContainerRegistryManager:
    """Universal Container Registry Hub (External Cloud/Private + In-Cluster OCI Provisioning)."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        master_secret: str | None = None,
        k8s_executor: Any | None = None,
        probe_executor: Any | None = None,
        ecr_token_fetcher: Any | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        raw_master = (
            master_secret
            or os.environ.get("GPU_PLATFORM_SECRETS_KEY")
            or "kube-gpu-cloud-default-registry-key-rotate-in-prod"
        )
        self._master_key = hashlib.sha256(raw_master.encode("utf-8")).digest()
        self._k8s_executor = k8s_executor
        self._probe_executor = probe_executor
        self._ecr_token_fetcher = ecr_token_fetcher

    def _call_cluster_k8s(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        cluster_registry: Any | None = None,
    ) -> tuple[int, dict[str, Any]]:
        if self._k8s_executor is not None:
            return self._k8s_executor(cluster_id, method, path, payload)
        if cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
            return cluster_registry.k8s_request(tenant_id, cluster_id, method, path, payload)
        raise RuntimeError(
            f"Live Kubernetes API unavailable for cluster '{cluster_id}' (no cluster_registry configured)"
        )

    def _resolve_docker_creds(
        self, provider: str, creds: dict[str, Any]
    ) -> tuple[str, str, str | None]:
        """Return `(username, password, token_expires_at_or_None)` for any supported registry provider."""
        p = provider.strip().lower()
        if p == "aws_ecr":
            ak = str(creds.get("aws_access_key_id") or "").strip()
            sk = str(creds.get("aws_secret_access_key") or "").strip()
            reg = str(creds.get("aws_region") or "ap-northeast-2").strip()
            st = str(creds.get("aws_session_token") or "").strip()
            if not ak or not sk:
                raise ValueError(
                    "aws_access_key_id and aws_secret_access_key are required for aws_ecr"
                )
            fetcher = self._ecr_token_fetcher or fetch_aws_ecr_docker_credentials
            user, pwd, exp_iso = fetcher(
                aws_access_key_id=ak,
                aws_secret_access_key=sk,
                aws_region=reg,
                aws_session_token=st,
            )
            return user, pwd, exp_iso
        if p == "gcp_gar":
            sa_json = str(creds.get("service_account_json") or "").strip()
            if not sa_json:
                raise ValueError("service_account_json is required for gcp_gar")
            # Validate JSON structure
            parsed = json.loads(sa_json)
            if not isinstance(parsed, dict) or not parsed.get("client_email"):
                raise ValueError(
                    "service_account_json must be a valid GCP Service Account JSON with client_email"
                )
            return "_json_key", sa_json, None
        if p == "ngc":
            api_key = str(
                creds.get("password") or creds.get("token") or creds.get("api_key") or ""
            ).strip()
            return "$oauthtoken", api_key, None
        if p == "ghcr":
            user = str(creds.get("username") or "x-access-token").strip()
            pwd = str(creds.get("token") or creds.get("password") or "").strip()
            return user, pwd, None
        user = str(creds.get("username") or "").strip()
        pwd = str(creds.get("password") or creds.get("token") or "").strip()
        return user, pwd, None

    @staticmethod
    def _public_record(rec: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in rec.items() if k != "encrypted_credentials"}

    def test_credentials(
        self,
        *,
        provider: str,
        endpoint: str = "",
        credentials: dict[str, Any] | None = None,
        use_http: bool = False,
        insecure_skip_tls_verify: bool = False,
    ) -> dict[str, Any]:
        p = provider.strip().lower()
        if p not in SUPPORTED_REGISTRY_PROVIDERS:
            raise ValueError(
                f"Unsupported provider '{p}'; choose from {sorted(SUPPORTED_REGISTRY_PROVIDERS)}"
            )
        creds = dict(credentials or {})
        norm_ep = _normalize_endpoint(
            p,
            endpoint,
            aws_account_id=str(creds.get("aws_account_id") or ""),
            aws_region=str(creds.get("aws_region") or "ap-northeast-2"),
            gcp_location=str(creds.get("gcp_location") or "asia-northeast3"),
        )
        user, pwd, exp = self._resolve_docker_creds(p, creds)
        probe_fn = self._probe_executor or probe_oci_registry_v2
        res = probe_fn(
            endpoint=norm_ep,
            username=user,
            password=pwd,
            use_http=use_http,
            insecure_skip_tls_verify=insecure_skip_tls_verify,
        )
        res["endpoint"] = norm_ep
        res["provider"] = p
        if exp:
            res["token_expires_at"] = exp
        return res

    def register_registry(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        provider: str,
        endpoint: str = "",
        repository_prefix: str = "",
        credentials: dict[str, Any] | None = None,
        pull_secret_name: str = "",
        allowed_clusters: list[str] | None = None,
        use_http: bool = False,
        insecure_skip_tls_verify: bool = False,
        test_connection: bool = False,
        description: str = "",
    ) -> dict[str, Any]:
        clean_name = name.strip().lower()
        if not clean_name or not _REG_NAME_RE.match(clean_name):
            raise ValueError("Registry name must be 2-63 chars of [a-z0-9-_.]")
        p = provider.strip().lower()
        if p not in SUPPORTED_REGISTRY_PROVIDERS:
            raise ValueError(
                f"Unsupported provider '{p}'; choose from {sorted(SUPPORTED_REGISTRY_PROVIDERS)}"
            )
        creds = dict(credentials or {})
        norm_ep = _normalize_endpoint(
            p,
            endpoint,
            aws_account_id=str(creds.get("aws_account_id") or ""),
            aws_region=str(creds.get("aws_region") or "ap-northeast-2"),
            gcp_location=str(creds.get("gcp_location") or "asia-northeast3"),
        )
        # Validate credential schema (for gcp_gar JSON check, aws_ecr key check)
        if p == "gcp_gar" and creds.get("service_account_json"):
            parsed = json.loads(str(creds["service_account_json"]))
            if not isinstance(parsed, dict) or not parsed.get("client_email"):
                raise ValueError("service_account_json must contain client_email")
        if p == "aws_ecr" and (
            not creds.get("aws_access_key_id") or not creds.get("aws_secret_access_key")
        ):
            raise ValueError("aws_access_key_id and aws_secret_access_key are required for aws_ecr")

        probe_res: dict[str, Any] | None = None
        if test_connection:
            probe_res = self.test_credentials(
                provider=p,
                endpoint=norm_ep,
                credentials=creds,
                use_http=use_http,
                insecure_skip_tls_verify=insecure_skip_tls_verify,
            )

        reg_id = f"reg_{uuid4().hex[:12]}"
        sec_name = (
            pull_secret_name.strip().lower()
            or f"gp-regcred-{re.sub(r'[^a-z0-9-]', '-', clean_name).strip('-')[:40]}"
        )
        if not _K8S_LABEL_RE.match(sec_name):
            raise ValueError("pull_secret_name must be a valid Kubernetes secret name")

        repo_pref = repository_prefix.strip().strip("/")
        image_prefix = f"{norm_ep}/{repo_pref}/" if repo_pref else f"{norm_ep}/"
        has_auth = bool(
            creds.get("username")
            or creds.get("password")
            or creds.get("token")
            or creds.get("api_key")
            or creds.get("aws_access_key_id")
            or creds.get("service_account_json")
        )
        enc_blob = encrypt_blob(self._master_key, json.dumps(creds))
        now = _now_iso()
        rec: dict[str, Any] = {
            "id": reg_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "provider": p,
            "endpoint": norm_ep,
            "repository_prefix": repo_pref,
            "image_prefix": image_prefix,
            "pull_secret_name": sec_name,
            "has_credentials": has_auth,
            "encrypted_credentials": enc_blob,
            "allowed_clusters": [
                str(c).strip() for c in (allowed_clusters or []) if str(c).strip()
            ],
            "use_http": bool(use_http),
            "insecure_skip_tls_verify": bool(insecure_skip_tls_verify),
            "description": description.strip(),
            "status": (probe_res["status"] if probe_res else "Registered"),
            "last_probe": probe_res,
            "synced_clusters": [],
            "in_cluster_spec": None,
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._store.put(_NS_REGISTRIES, reg_id, rec, tenant_id=tenant_id)
        return self._public_record(rec)

    def provision_in_cluster_registry(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        cluster_id: str,
        namespace: str = "gpu-platform-registry",
        engine: str = "registry2",
        storage_class: str = "longhorn",
        size_gib: int = 200,
        service_type: str = "NodePort",
        node_port: int | None = 31550,
        pull_through_upstream: str | None = None,
        external_host: str = "127.0.0.1",
        provision_k8s: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Provision (or generate manifests for) an In-Cluster OCI Registry (PVC + Deployment + Service)."""
        clean_name = name.strip().lower()
        if not clean_name or not _REG_NAME_RE.match(clean_name):
            raise ValueError("Registry name must be 2-63 chars of [a-z0-9-_.]")
        eng = engine.strip().lower() or "registry2"
        if eng not in SUPPORTED_IN_CLUSTER_ENGINES:
            raise ValueError(f"engine must be one of {sorted(SUPPORTED_IN_CLUSTER_ENGINES)}")
        clean_ns = (namespace or "gpu-platform-registry").strip().lower()
        if not _K8S_LABEL_RE.match(clean_ns):
            raise ValueError("namespace must be a valid DNS-1123 label")
        if size_gib < 10 or size_gib > 51200:
            raise ValueError("size_gib must be between 10 and 51200")
        if node_port is not None and not (30000 <= int(node_port) <= 32767):
            raise ValueError("node_port must be between 30000 and 32767")

        reg_id = f"reg_{uuid4().hex[:12]}"
        manifests = build_in_cluster_registry_manifests(
            name=clean_name,
            namespace=clean_ns,
            engine=eng,
            storage_class=storage_class,
            size_gib=int(size_gib),
            service_type=service_type,
            node_port=node_port,
            pull_through_upstream=pull_through_upstream,
            registry_id=reg_id,
        )
        svc_name = str(manifests["service"]["metadata"]["name"])
        is_np = manifests["service"]["spec"]["type"] == "NodePort"
        endpoint = (
            f"{external_host.strip() or '127.0.0.1'}:{node_port}"
            if (is_np and node_port)
            else f"{svc_name}.{clean_ns}.svc.cluster.local:5000"
        )

        provisioned_live = False
        apply_results: list[dict[str, Any]] = []
        if provision_k8s:
            # Ensure namespace exists (ignore 409)
            ns_sc, _ = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cluster_id,
                method="POST",
                path="/api/v1/namespaces",
                payload={"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": clean_ns}},
                cluster_registry=cluster_registry,
            )
            apply_results.append({"kind": "Namespace", "name": clean_ns, "http_status": ns_sc})
            steps = [
                (
                    "PersistentVolumeClaim",
                    f"/api/v1/namespaces/{clean_ns}/persistentvolumeclaims",
                    manifests["pvc"],
                ),
                (
                    "Deployment",
                    f"/apis/apps/v1/namespaces/{clean_ns}/deployments",
                    manifests["deployment"],
                ),
                ("Service", f"/api/v1/namespaces/{clean_ns}/services", manifests["service"]),
            ]
            for kind, path, mf in steps:
                sc, body = self._call_cluster_k8s(
                    tenant_id=tenant_id,
                    cluster_id=cluster_id,
                    method="POST",
                    path=path,
                    payload=mf,
                    cluster_registry=cluster_registry,
                )
                if sc not in (200, 201, 409):
                    raise ValueError(f"Failed to deploy {kind} ({sc}): {body.get('message', '')}")
                apply_results.append(
                    {"kind": kind, "name": mf["metadata"]["name"], "http_status": sc}
                )
            provisioned_live = True

        now = _now_iso()
        rec: dict[str, Any] = {
            "id": reg_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": clean_name,
            "provider": "in_cluster",
            "endpoint": endpoint,
            "repository_prefix": "",
            "image_prefix": f"{endpoint}/",
            "pull_secret_name": f"gp-regcred-{re.sub(r'[^a-z0-9-]', '-', clean_name).strip('-')[:40]}",
            "has_credentials": False,
            "encrypted_credentials": encrypt_blob(self._master_key, "{}"),
            "allowed_clusters": [cluster_id],
            "use_http": True,
            "insecure_skip_tls_verify": True,
            "description": (
                f"In-cluster {eng} OCI registry on '{cluster_id}'"
                + (
                    f" (pull-through cache: {pull_through_upstream})"
                    if pull_through_upstream
                    else ""
                )
            ),
            "status": "Running" if provisioned_live else "ManifestReady",
            "last_probe": None,
            "synced_clusters": [],
            "in_cluster_spec": {
                "cluster_id": cluster_id,
                "namespace": clean_ns,
                "engine": eng,
                "storage_class": storage_class,
                "size_gib": int(size_gib),
                "service_type": manifests["service"]["spec"]["type"],
                "node_port": node_port if is_np else None,
                "pull_through_upstream": (pull_through_upstream or "").strip() or None,
                "provisioned_live": provisioned_live,
                "apply_results": apply_results,
                "manifests": manifests,
            },
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._store.put(_NS_REGISTRIES, reg_id, rec, tenant_id=tenant_id)
        return self._public_record(rec)

    def list_registries(
        self, tenant_id: str, *, cluster_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_REGISTRIES, tenant_id=tenant_id)
        out: list[dict[str, Any]] = []
        for r in rows:
            allowed_c = list(r.get("allowed_clusters") or [])
            if cluster_id and cluster_id.strip() not in {"", "all", "*"}:
                if allowed_c and cluster_id.strip() not in allowed_c:
                    continue
            out.append(self._public_record(r))
        out.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return out

    def get_registry(self, tenant_id: str, registry_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_REGISTRIES, registry_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return self._public_record(rec)

    def test_saved_registry(
        self,
        tenant_id: str,
        registry_id: str,
        *,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        rec = self._store.get(_NS_REGISTRIES, registry_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Registry '{registry_id}' not found")
        probe: dict[str, Any] | None = None
        if str(rec.get("provider") or "") == "in_cluster":
            spec = (
                rec.get("in_cluster_spec") if isinstance(rec.get("in_cluster_spec"), dict) else {}
            )
            if (
                spec
                and bool(spec.get("provisioned_live"))
                and (self._k8s_executor is not None or cluster_registry is not None)
            ):
                cid = str(spec.get("cluster_id") or "in-cluster-local")
                ns = str(spec.get("namespace") or "gpu-platform-registry")
                svc_mf = (
                    (spec.get("manifests") or {}).get("service")
                    if isinstance(spec.get("manifests"), dict)
                    else {}
                )
                svc_name = str(
                    ((svc_mf or {}).get("metadata") or {}).get("name") or f"gp-reg-{rec['name']}"
                )
                t0 = time.perf_counter()
                try:
                    sc, _body = self._call_cluster_k8s(
                        tenant_id=tenant_id,
                        cluster_id=cid,
                        method="GET",
                        path=f"/api/v1/namespaces/{ns}/services/http:{svc_name}:5000/proxy/v2/",
                        cluster_registry=cluster_registry,
                    )
                    lat = round((time.perf_counter() - t0) * 1000.0, 1)
                    ok = sc in (200, 401)
                    probe = {
                        "ok": ok,
                        "status": "Connected" if ok else "Error",
                        "http_status": sc,
                        "error": None if ok else f"K8s Service Proxy /v2/ returned HTTP {sc}",
                        "latency_ms": lat,
                        "checked_at": _now_iso(),
                        "endpoint": str(rec["endpoint"]),
                        "provider": "in_cluster",
                        "probe_transport": "k8s_service_proxy",
                    }
                except Exception as exc:
                    lat = round((time.perf_counter() - t0) * 1000.0, 1)
                    probe = {
                        "ok": False,
                        "status": "Unreachable",
                        "http_status": 0,
                        "error": f"K8s Service Proxy probe failed: {exc}",
                        "latency_ms": lat,
                        "checked_at": _now_iso(),
                        "endpoint": str(rec["endpoint"]),
                        "provider": "in_cluster",
                        "probe_transport": "k8s_service_proxy",
                    }
        if probe is None:
            creds = json.loads(decrypt_blob(self._master_key, str(rec["encrypted_credentials"])))
            probe = self.test_credentials(
                provider=str(rec["provider"]),
                endpoint=str(rec["endpoint"]),
                credentials=creds,
                use_http=bool(rec.get("use_http", False)),
                insecure_skip_tls_verify=bool(rec.get("insecure_skip_tls_verify", False)),
            )
        with self._lock:
            rec["status"] = probe["status"]
            rec["last_probe"] = probe
            rec["updated_at"] = _now_iso()
            self._store.put(_NS_REGISTRIES, registry_id, rec, tenant_id=tenant_id)
        return {"registry": self._public_record(rec), "probe": probe}

    def sync_pull_secret_to_cluster(
        self,
        *,
        tenant_id: str,
        registry_id: str,
        cluster_id: str,
        namespace: str = "default",
        cluster_registry: Any | None = None,
    ) -> dict[str, Any]:
        """Generate & upsert a Kubernetes `imagePullSecret` on a target registered cluster (auto-refreshes AWS ECR!)."""
        rec = self._store.get(_NS_REGISTRIES, registry_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Registry '{registry_id}' not found")
        clean_ns = (namespace or "default").strip().lower()
        if not _K8S_LABEL_RE.match(clean_ns):
            raise ValueError("namespace must be a valid DNS-1123 label")
        creds = json.loads(decrypt_blob(self._master_key, str(rec["encrypted_credentials"])))
        user, pwd, exp = self._resolve_docker_creds(str(rec["provider"]), creds)
        sec_name = str(rec["pull_secret_name"])
        secret_manifest = build_dockerconfigjson_secret(
            secret_name=sec_name,
            namespace=clean_ns,
            endpoint=str(rec["endpoint"]),
            username=user,
            password=pwd,
            registry_id=registry_id,
            provider=str(rec["provider"]),
        )
        sc, body = self._call_cluster_k8s(
            tenant_id=tenant_id,
            cluster_id=cluster_id,
            method="POST",
            path=f"/api/v1/namespaces/{clean_ns}/secrets",
            payload=secret_manifest,
            cluster_registry=cluster_registry,
        )
        action = "created"
        if sc == 409:
            sc, body = self._call_cluster_k8s(
                tenant_id=tenant_id,
                cluster_id=cluster_id,
                method="PUT",
                path=f"/api/v1/namespaces/{clean_ns}/secrets/{sec_name}",
                payload=secret_manifest,
                cluster_registry=cluster_registry,
            )
            action = "updated"
        if sc not in (200, 201):
            raise ValueError(f"K8s imagePullSecret sync failed ({sc}): {body.get('message', '')}")

        entry = {
            "cluster_id": cluster_id,
            "namespace": clean_ns,
            "secret_name": sec_name,
            "action": action,
            "synced_at": _now_iso(),
            "token_expires_at": exp,
        }
        with self._lock:
            synced = [
                s
                for s in (rec.get("synced_clusters") or [])
                if not (s.get("cluster_id") == cluster_id and s.get("namespace") == clean_ns)
            ]
            synced.append(entry)
            rec["synced_clusters"] = synced
            rec["updated_at"] = _now_iso()
            self._store.put(_NS_REGISTRIES, registry_id, rec, tenant_id=tenant_id)
        return entry

    def allowed_image_prefixes(
        self, tenant_id: str, *, cluster_id: str | None = None
    ) -> tuple[str, ...]:
        """Return dynamic image allowlist merging default system registries + tenant registered registries."""
        env_reg = os.environ.get("GPU_PLATFORM_ALLOWED_REGISTRIES", "").strip()
        base = (
            [r.strip() for r in env_reg.split(",") if r.strip()]
            if env_reg
            else list(DEFAULT_ALLOWED_REGISTRIES)
        )
        for r in self.list_registries(tenant_id, cluster_id=cluster_id):
            pref = str(r.get("image_prefix") or "")
            if pref and pref not in base:
                base.append(pref)
            # Also accept docker.io / library shorthand when dockerhub is registered
            if r.get("provider") == "dockerhub":
                for alias in ("docker.io/", "registry-1.docker.io/"):
                    if alias not in base:
                        base.append(alias)
        return tuple(base)

    def resolve_image_and_pull_secrets(
        self,
        *,
        tenant_id: str,
        image: str,
        cluster_id: str | None = None,
        require_digest: bool = False,
    ) -> dict[str, Any]:
        """Evaluate image policy against dynamic tenant registries and return matching K8s `imagePullSecrets`."""
        allowed = self.allowed_image_prefixes(tenant_id, cluster_id=cluster_id)
        policy = evaluate_image_policy(
            image, allowed_registries=allowed, require_digest=require_digest
        )
        pull_secrets: list[dict[str, str]] = []
        matched_reg_ids: list[str] = []
        ref = image.strip()
        for r in self.list_registries(tenant_id, cluster_id=cluster_id):
            pref = str(r.get("image_prefix") or "")
            ep = str(r.get("endpoint") or "")
            is_match = (pref and ref.startswith(pref)) or (ep and ref.startswith(ep + "/"))
            if r.get("provider") == "dockerhub" and ref.startswith("docker.io/"):
                is_match = True
            if is_match:
                matched_reg_ids.append(str(r["id"]))
                if r.get("has_credentials") and r.get("pull_secret_name"):
                    pull_secrets.append({"name": str(r["pull_secret_name"])})
        return {
            **policy,
            "matched_registry_ids": matched_reg_ids,
            "image_pull_secrets": pull_secrets,
        }

    def delete_registry(
        self,
        *,
        tenant_id: str,
        registry_id: str,
        delete_k8s_resources: bool = False,
        cluster_registry: Any | None = None,
    ) -> dict[str, Any] | None:
        rec = self._store.get(_NS_REGISTRIES, registry_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        k8s_deleted: list[str] = []
        ic = rec.get("in_cluster_spec")
        if delete_k8s_resources and isinstance(ic, dict) and bool(ic.get("provisioned_live")):
            cid = str(ic["cluster_id"])
            ns = str(ic["namespace"])
            mf = ic.get("manifests") or {}
            svc_name = str(((mf.get("service") or {}).get("metadata") or {}).get("name") or "")
            dep_name = str(((mf.get("deployment") or {}).get("metadata") or {}).get("name") or "")
            for kind, path in (
                ("Service", f"/api/v1/namespaces/{ns}/services/{svc_name}"),
                ("Deployment", f"/apis/apps/v1/namespaces/{ns}/deployments/{dep_name}"),
            ):
                if not svc_name and kind == "Service":
                    continue
                sc, _ = self._call_cluster_k8s(
                    tenant_id=tenant_id,
                    cluster_id=cid,
                    method="DELETE",
                    path=path,
                    cluster_registry=cluster_registry,
                )
                if sc in (200, 202, 204, 404):
                    k8s_deleted.append(f"{kind}/{ns}/{svc_name if kind == 'Service' else dep_name}")
        with self._lock:
            self._store.delete(_NS_REGISTRIES, registry_id)
        return {"deleted": True, "id": registry_id, "k8s_deleted": k8s_deleted}


def register_container_registry_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    master_secret: str | None = None,
) -> ContainerRegistryManager:
    mgr = ContainerRegistryManager(state_store=state_store, master_secret=master_secret)
    app.state.container_registry_manager = mgr

    @app.get("/api/v1/registries", include_in_schema=False)
    def list_registries_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {
            "items": mgr.list_registries(tid, cluster_id=cluster_id),
            "allowed_prefixes": list(mgr.allowed_image_prefixes(tid, cluster_id=cluster_id)),
            "supported_providers": sorted(SUPPORTED_REGISTRY_PROVIDERS),
        }

    @app.post("/api/v1/registries/test", include_in_schema=False)
    async def test_unsaved_registry_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            res = mgr.test_credentials(
                provider=str(body.get("provider") or "custom_oci"),
                endpoint=str(body.get("endpoint") or ""),
                credentials=body.get("credentials") or body,
                use_http=bool(body.get("use_http", False)),
                insecure_skip_tls_verify=bool(body.get("insecure_skip_tls_verify", False)),
            )
            return JSONResponse(res)
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"ok": False, "status": "InvalidInput", "error": str(exc)}, status_code=422
            )

    @app.post("/api/v1/registries", include_in_schema=False)
    async def register_registry_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            creds = dict(body.get("credentials") or {})
            # Allow flat convenience fields in request body
            for k in (
                "username",
                "password",
                "token",
                "api_key",
                "aws_account_id",
                "aws_region",
                "aws_access_key_id",
                "aws_secret_access_key",
                "aws_session_token",
                "gcp_location",
                "service_account_json",
            ):
                if body.get(k) and k not in creds:
                    creds[k] = body[k]
            rec = mgr.register_registry(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name") or ""),
                provider=str(body.get("provider") or "custom_oci"),
                endpoint=str(body.get("endpoint") or ""),
                repository_prefix=str(body.get("repository_prefix") or ""),
                credentials=creds,
                pull_secret_name=str(body.get("pull_secret_name") or ""),
                allowed_clusters=list(body.get("allowed_clusters") or []),
                use_http=bool(body.get("use_http", False)),
                insecure_skip_tls_verify=bool(body.get("insecure_skip_tls_verify", False)),
                test_connection=bool(body.get("test_connection", False)),
                description=str(body.get("description") or ""),
            )
            return JSONResponse(rec, status_code=201)
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/registries/provision-in-cluster", include_in_schema=False)
    async def provision_in_cluster_registry_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            reg = getattr(app.state, "cluster_registry", None)
            cid = str(body.get("cluster_id") or "").strip()
            if not cid or cid.lower() == "auto":
                d_cls = (
                    reg.get_default_cluster(tid)
                    if (reg is not None and hasattr(reg, "get_default_cluster"))
                    else None
                )
                cid = str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
            rec = mgr.provision_in_cluster_registry(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name") or "local-oci"),
                cluster_id=cid,
                namespace=str(body.get("namespace") or "gpu-platform-registry"),
                engine=str(body.get("engine") or "registry2"),
                storage_class=str(body.get("storage_class") or "longhorn"),
                size_gib=int(body.get("size_gib", 200)),
                service_type=str(body.get("service_type") or "NodePort"),
                node_port=int(body["node_port"]) if body.get("node_port") is not None else 31550,
                pull_through_upstream=body.get("pull_through_upstream"),
                external_host=str(body.get("external_host") or "127.0.0.1"),
                provision_k8s=bool(body.get("provision_k8s", False)),
                cluster_registry=reg,
            )
            return JSONResponse(rec, status_code=201)
        except (ValueError, KeyError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "ProvisionError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/registries/resolve-image", include_in_schema=False)
    async def resolve_image_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        try:
            body = await request.json()
            res = mgr.resolve_image_and_pull_secrets(
                tenant_id=tid,
                image=str(body.get("image") or ""),
                cluster_id=body.get("cluster_id"),
                require_digest=bool(body.get("require_digest", False)),
            )
            return JSONResponse(res)
        except (ValueError, KeyError) as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/registries/{registry_id}/test", include_in_schema=False)
    def test_saved_registry_route(
        registry_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            return JSONResponse(
                mgr.test_saved_registry(
                    tid,
                    registry_id,
                    cluster_registry=getattr(app.state, "cluster_registry", None),
                )
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "ProbeError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/registries/{registry_id}/sync-secret", include_in_schema=False)
    async def sync_registry_secret_route(
        registry_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json() if (await request.body()) else {}
            reg = getattr(app.state, "cluster_registry", None)
            cid = str(body.get("cluster_id") or "").strip()
            if not cid or cid.lower() == "auto":
                d_cls = (
                    reg.get_default_cluster(tid)
                    if (reg is not None and hasattr(reg, "get_default_cluster"))
                    else None
                )
                cid = str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
            res = mgr.sync_pull_secret_to_cluster(
                tenant_id=tid,
                registry_id=registry_id,
                cluster_id=cid,
                namespace=str(body.get("namespace") or "default"),
                cluster_registry=reg,
            )
            return JSONResponse(res)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "SyncError", "message": str(exc)}}, status_code=422
            )

    @app.delete("/api/v1/registries/{registry_id}", include_in_schema=False)
    def delete_registry_route(
        registry_id: str,
        delete_k8s_resources: bool = False,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        res = mgr.delete_registry(
            tenant_id=tid,
            registry_id=registry_id,
            delete_k8s_resources=delete_k8s_resources,
            cluster_registry=getattr(app.state, "cluster_registry", None),
        )
        if res is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Registry not found"}}, status_code=404
            )
        return res

    return mgr
