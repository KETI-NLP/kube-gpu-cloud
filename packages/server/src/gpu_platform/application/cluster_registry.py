"""v4.8.0 Multi-Cluster Kubeconfig Registry, Encrypted Credential Store & Live K8s Connector.

Allows platform administrators to register external or additional Kubernetes GPU clusters via
kubeconfig YAML/JSON upload or paste (UI, API, CLI), test live connectivity before saving,
store credentials encrypted at rest (HKDF-CTR + HMAC-SHA256, zero plaintext leakage), and
switch active clusters across Telemetry, Topology, Services/Storage, Pod Logs, and MCP tools.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_CLUSTERS = "v4_8_cluster_registry"
BUILTIN_CLUSTER_ID = "in-cluster-local"
_CLUSTER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9\-_.]{0,62}$")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


# ---------------------------------------------------------------------------
# Zero-dependency HKDF-CTR + HMAC-SHA256 encryption (matches dx_volumes_secrets)
# ---------------------------------------------------------------------------


def _derive_keystream(master_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(master_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_blob(master_key: bytes, plaintext: str) -> str:
    nonce = secrets.token_bytes(16)
    raw = plaintext.encode("utf-8")
    ks = _derive_keystream(master_key, nonce, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, ks, strict=True))
    mac = hmac.new(master_key, nonce + ct, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + mac + ct).decode("ascii")


def decrypt_blob(master_key: bytes, token: str) -> str:
    blob = base64.urlsafe_b64decode(token.encode("ascii"))
    if len(blob) < 48:
        raise ValueError("Corrupted encrypted cluster credential")
    nonce, mac, ct = blob[:16], blob[16:48], blob[48:]
    expected = hmac.new(master_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        raise ValueError("Cluster credential MAC verification failed")
    ks = _derive_keystream(master_key, nonce, len(ct))
    return bytes(a ^ b for a, b in zip(ct, ks, strict=True)).decode("utf-8")


# ---------------------------------------------------------------------------
# Zero-dependency Kubeconfig YAML / JSON Parser
# ---------------------------------------------------------------------------


def _parse_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s or s in {"null", "~"}:
        return None
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if s == "{}":
        return {}
    if s == "[]":
        return []
    if re.fullmatch(r"-?\d+", s):
        try:
            return int(s)
        except ValueError:
            pass
    return s


def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx]
    return line


def _parse_yaml_block(lines: list[tuple[int, str]], start: int, min_indent: int) -> tuple[Any, int]:
    """Minimal, deterministic YAML parser sufficient for all standard kubeconfig files."""
    if start >= len(lines):
        return {}, start
    first_indent, first_text = lines[start]
    if first_text.startswith("- ") or first_text == "-":
        items: list[Any] = []
        idx = start
        while idx < len(lines):
            ind, txt = lines[idx]
            if ind < min_indent or ind != first_indent or not (txt.startswith("- ") or txt == "-"):
                break
            rest = txt[2:].strip() if txt.startswith("- ") else ""
            idx += 1
            if not rest:
                if idx < len(lines) and lines[idx][0] > ind:
                    val, idx = _parse_yaml_block(lines, idx, lines[idx][0])
                    items.append(val)
                else:
                    items.append(None)
            elif ":" in rest and not rest.startswith(("'", '"', "http://", "https://")):
                k, _, v = rest.partition(":")
                item_dict: dict[str, Any] = {}
                key = k.strip().strip('"').strip("'")
                val_str = v.strip()
                if val_str:
                    item_dict[key] = _parse_scalar(val_str)
                elif idx < len(lines) and lines[idx][0] > ind + 1:
                    sub, idx = _parse_yaml_block(lines, idx, lines[idx][0])
                    item_dict[key] = sub
                else:
                    item_dict[key] = None
                # Collect sibling keys indented deeper than '-'
                while idx < len(lines) and lines[idx][0] > ind:
                    sub_ind, sub_txt = lines[idx]
                    if sub_txt.startswith("- "):
                        break
                    sk, sep, sv = sub_txt.partition(":")
                    if not sep:
                        idx += 1
                        continue
                    skey = sk.strip().strip('"').strip("'")
                    sval = sv.strip()
                    idx += 1
                    if sval:
                        item_dict[skey] = _parse_scalar(sval)
                    elif idx < len(lines) and lines[idx][0] > sub_ind:
                        sub_v, idx = _parse_yaml_block(lines, idx, lines[idx][0])
                        item_dict[skey] = sub_v
                    else:
                        item_dict[skey] = None
                items.append(item_dict)
            else:
                items.append(_parse_scalar(rest))
        return items, idx

    mapping: dict[str, Any] = {}
    idx = start
    while idx < len(lines):
        ind, txt = lines[idx]
        if ind < min_indent:
            break
        if ind > first_indent:
            # Unexpected over-indented line; skip gracefully
            idx += 1
            continue
        if txt.startswith("- "):
            break
        k, sep, v = txt.partition(":")
        if not sep:
            idx += 1
            continue
        key = k.strip().strip('"').strip("'")
        val_str = v.strip()
        idx += 1
        if val_str:
            mapping[key] = _parse_scalar(val_str)
        elif idx < len(lines) and (
            lines[idx][0] > ind
            or (lines[idx][0] == ind and (lines[idx][1].startswith("- ") or lines[idx][1] == "-"))
        ):
            sub, idx = _parse_yaml_block(lines, idx, lines[idx][0])
            mapping[key] = sub
        else:
            mapping[key] = None
    return mapping, idx


def parse_kubeconfig_document(raw_text: str) -> dict[str, Any]:
    """Parse a kubeconfig string (JSON or YAML) into a Python dict."""
    text = str(raw_text or "").strip()
    if not text:
        raise ValueError("kubeconfig content is empty")
    if text.startswith("{"):
        doc = json.loads(text)
        if not isinstance(doc, dict):
            raise ValueError("kubeconfig JSON root must be an object")
        return doc
    try:
        import yaml  # type: ignore[import-untyped]

        loaded = yaml.safe_load(text)
        if isinstance(loaded, dict):
            return loaded
    except Exception:
        pass
    # Pre-process YAML double-quoted backslash line continuations (used by Rancher / Go YAML v2/v3
    # for long certificate-authority-data / client-certificate-data / client-key-data values).
    raw_lines = text.splitlines()
    joined_lines: list[str] = []
    i = 0
    while i < len(raw_lines):
        cur = raw_lines[i]
        while cur.rstrip().endswith("\\") and i + 1 < len(raw_lines):
            cur = cur.rstrip()[:-1] + raw_lines[i + 1].lstrip()
            i += 1
        joined_lines.append(cur)
        i += 1

    prepared: list[tuple[int, str]] = []
    for raw_line in joined_lines:
        cleaned = _strip_yaml_comment(raw_line).rstrip()
        if not cleaned.strip() or cleaned.strip() in {"---", "..."}:
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        prepared.append((indent, cleaned.lstrip(" ")))
    if not prepared:
        raise ValueError("kubeconfig contains no valid YAML keys")
    parsed, _ = _parse_yaml_block(prepared, 0, prepared[0][0])
    if not isinstance(parsed, dict):
        raise ValueError("kubeconfig root must be a YAML mapping")
    return parsed


def extract_kubeconfig_connection(
    raw_text: str, *, context_name: str | None = None
) -> dict[str, Any]:
    """Extract normalized connection settings & credentials from a kubeconfig YAML/JSON."""
    doc = parse_kubeconfig_document(raw_text)
    clusters_list = doc.get("clusters") or []
    contexts_list = doc.get("contexts") or []
    users_list = doc.get("users") or []
    if not isinstance(clusters_list, list) or not clusters_list:
        raise ValueError("kubeconfig must define at least one entry under 'clusters'")

    clusters_by_name: dict[str, dict[str, Any]] = {}
    for item in clusters_list:
        if isinstance(item, dict) and item.get("name"):
            raw_c = item.get("cluster")
            clusters_by_name[str(item["name"])] = dict(raw_c) if isinstance(raw_c, dict) else {}

    users_by_name: dict[str, dict[str, Any]] = {}
    for item in users_list:
        if isinstance(item, dict) and item.get("name"):
            raw_u = item.get("user")
            users_by_name[str(item["name"])] = dict(raw_u) if isinstance(raw_u, dict) else {}

    contexts_by_name: dict[str, dict[str, Any]] = {}
    for item in contexts_list:
        if isinstance(item, dict) and item.get("name"):
            raw_ctx = item.get("context")
            contexts_by_name[str(item["name"])] = dict(raw_ctx) if isinstance(raw_ctx, dict) else {}

    available_contexts = list(contexts_by_name.keys())
    chosen_ctx = (context_name or "").strip() or str(doc.get("current-context") or "").strip()
    if chosen_ctx and chosen_ctx not in contexts_by_name:
        if contexts_by_name:
            raise ValueError(
                f"Context '{chosen_ctx}' not found in kubeconfig (available: {', '.join(available_contexts)})"
            )
    if not chosen_ctx and available_contexts:
        chosen_ctx = available_contexts[0]

    ctx_def = contexts_by_name.get(chosen_ctx, {})
    cluster_ref = str(ctx_def.get("cluster") or next(iter(clusters_by_name.keys())))
    user_ref = str(
        ctx_def.get("user") or (next(iter(users_by_name.keys())) if users_by_name else "")
    )
    default_ns = str(ctx_def.get("namespace") or "default")

    cluster_cfg = clusters_by_name.get(cluster_ref)
    if not cluster_cfg:
        raise ValueError(f"Cluster '{cluster_ref}' referenced by context '{chosen_ctx}' not found")
    server = str(cluster_cfg.get("server") or "").strip().rstrip("/")
    parsed_url = urllib.parse.urlparse(server)
    if parsed_url.scheme not in {"https", "http"} or not parsed_url.netloc:
        raise ValueError(f"Invalid Kubernetes API server URL in kubeconfig: '{server}'")

    user_cfg = users_by_name.get(user_ref, {})
    ca_data = str(cluster_cfg.get("certificate-authority-data") or "").strip()
    insecure = bool(cluster_cfg.get("insecure-skip-tls-verify", False))
    token = str(user_cfg.get("token") or "").strip()
    client_cert_data = str(user_cfg.get("client-certificate-data") or "").strip()
    client_key_data = str(user_cfg.get("client-key-data") or "").strip()
    username = str(user_cfg.get("username") or "").strip()
    password = str(user_cfg.get("password") or "").strip()

    if client_cert_data and client_key_data:
        auth_mode = "client-cert"
    elif token:
        auth_mode = "bearer-token"
    elif username and password:
        auth_mode = "basic"
    else:
        auth_mode = "none"

    return {
        "server": server,
        "context": chosen_ctx or cluster_ref,
        "cluster_ref": cluster_ref,
        "user_ref": user_ref,
        "default_namespace": default_ns,
        "available_contexts": available_contexts or [cluster_ref],
        "auth_mode": auth_mode,
        "ca_data": ca_data,
        "insecure_skip_tls_verify": insecure,
        "token": token,
        "client_cert_data": client_cert_data,
        "client_key_data": client_key_data,
        "username": username,
        "password": password,
    }


# ---------------------------------------------------------------------------
# Live Kubernetes HTTP Client using Extracted Kubeconfig Credentials
# ---------------------------------------------------------------------------


def _b64_decode_pem(data: str) -> bytes:
    cleaned = "".join(str(data or "").split())
    return base64.b64decode(cleaned)


def kubeconfig_http_get(
    conn: dict[str, Any],
    path: str,
    *,
    timeout: float = 6.0,
    expect_json: bool = True,
) -> Any:
    """Perform a read-only GET against a registered Kubernetes cluster using its kubeconfig credentials.

    Uses in-memory `ssl.create_default_context(cadata=...)` so hardened readOnlyRootFilesystem
    containers with no writable `/tmp` work cleanly for CA + bearer-token / basic kubeconfigs.
    Falls back to `/dev/shm` when writing short-lived 0600 client-cert PEMs if `/tmp` is read-only.
    """
    server = str(conn["server"]).rstrip("/")
    url = f"{server}/{path.lstrip('/')}"
    headers: dict[str, str] = {
        "Accept": "application/json" if expect_json else "text/plain, */*",
    }
    if conn.get("token"):
        headers["Authorization"] = f"Bearer {conn['token']}"
    elif conn.get("username") and conn.get("password"):
        raw = f"{conn['username']}:{conn['password']}".encode()
        headers["Authorization"] = f"Basic {base64.b64encode(raw).decode('ascii')}"

    ctx: ssl.SSLContext | None = None
    if url.startswith("https://"):
        if conn.get("insecure_skip_tls_verify"):
            ctx = ssl._create_unverified_context()
        elif conn.get("ca_data"):
            ca_pem = _b64_decode_pem(str(conn["ca_data"])).decode("utf-8", errors="replace")
            ctx = ssl.create_default_context(cadata=ca_pem)
        else:
            ctx = ssl.create_default_context()

    has_client_cert = bool(conn.get("client_cert_data") and conn.get("client_key_data"))
    if ctx is not None and has_client_cert:
        tmp_base = None
        for cand in (os.environ.get("TMPDIR"), "/tmp", "/dev/shm"):
            if cand and os.path.isdir(cand) and os.access(cand, os.W_OK):
                tmp_base = cand
                break
        with tempfile.TemporaryDirectory(prefix="gp-kc-", dir=tmp_base) as td:
            os.chmod(td, 0o700)
            cert_path = Path(td) / "client.crt"
            key_path = Path(td) / "client.key"
            cert_path.write_bytes(_b64_decode_pem(str(conn["client_cert_data"])))
            key_path.write_bytes(_b64_decode_pem(str(conn["client_key_data"])))
            os.chmod(cert_path, 0o600)
            os.chmod(key_path, 0o600)
            ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body) if expect_json else body

    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        return json.loads(body) if expect_json else body


def kubeconfig_http_request(
    conn: dict[str, Any],
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout: float = 8.0,
) -> tuple[int, dict[str, Any]]:
    """Perform a Zero-SSH K8s API request (GET/POST/PUT/PATCH/DELETE) against any registered cluster.

    Returns `(http_status_code, parsed_json_dict)` safely without leaking credentials.
    """
    server = str(conn["server"]).rstrip("/")
    url = f"{server}/{path.lstrip('/')}"
    m = method.strip().upper()
    headers: dict[str, str] = {"Accept": "application/json"}
    if conn.get("token"):
        headers["Authorization"] = f"Bearer {conn['token']}"
    elif conn.get("username") and conn.get("password"):
        raw = f"{conn['username']}:{conn['password']}".encode()
        headers["Authorization"] = f"Basic {base64.b64encode(raw).decode('ascii')}"

    data_bytes: bytes | None = None
    if payload is not None:
        data_bytes = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = (
            "application/merge-patch+json" if m == "PATCH" else "application/json"
        )

    ctx: ssl.SSLContext | None = None
    if url.startswith("https://"):
        if conn.get("insecure_skip_tls_verify"):
            ctx = ssl._create_unverified_context()
        elif conn.get("ca_data"):
            ca_pem = _b64_decode_pem(str(conn["ca_data"])).decode("utf-8", errors="replace")
            ctx = ssl.create_default_context(cadata=ca_pem)
        else:
            ctx = ssl.create_default_context()

    def _exec(ssl_ctx: ssl.SSLContext | None) -> tuple[int, dict[str, Any]]:
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=m)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ssl_ctx) as resp:
                raw_text = resp.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(raw_text) if raw_text.strip() else {}
                except Exception:
                    parsed = {"raw": raw_text[:400]}
                return int(resp.status), parsed
        except urllib.error.HTTPError as exc:
            err_text = exc.read().decode("utf-8", errors="replace")
            try:
                parsed_err = json.loads(err_text) if err_text.strip() else {}
            except Exception:
                parsed_err = {"message": err_text[:400]}
            return int(exc.code), parsed_err

    has_client_cert = bool(conn.get("client_cert_data") and conn.get("client_key_data"))
    if ctx is not None and has_client_cert:
        tmp_base = None
        for cand in (os.environ.get("TMPDIR"), "/tmp", "/dev/shm"):
            if cand and os.path.isdir(cand) and os.access(cand, os.W_OK):
                tmp_base = cand
                break
        with tempfile.TemporaryDirectory(prefix="gp-kc-", dir=tmp_base) as td:
            os.chmod(td, 0o700)
            cert_path = Path(td) / "client.crt"
            key_path = Path(td) / "client.key"
            cert_path.write_bytes(_b64_decode_pem(str(conn["client_cert_data"])))
            key_path.write_bytes(_b64_decode_pem(str(conn["client_key_data"])))
            os.chmod(cert_path, 0o600)
            os.chmod(key_path, 0o600)
            ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
            return _exec(ctx)

    return _exec(ctx)


def test_kubeconfig_connection(conn: dict[str, Any], *, timeout: float = 6.0) -> dict[str, Any]:
    """Verify live reachability of a Kubernetes cluster (/version + /api/v1/nodes + DRA GPU count)."""
    t0 = time.monotonic()
    try:
        ver = kubeconfig_http_get(conn, "/version", timeout=timeout, expect_json=True)
        k8s_version = str((ver or {}).get("gitVersion") or "unknown")
        nodes_doc = kubeconfig_http_get(conn, "/api/v1/nodes", timeout=timeout, expect_json=True)
        items = (nodes_doc or {}).get("items") or []
        node_names: list[str] = []
        gpu_count = 0
        for n in items:
            meta = n.get("metadata") or {}
            if meta.get("name"):
                node_names.append(str(meta["name"]))
            cap = (n.get("status") or {}).get("capacity") or {}
            for k in ("nvidia.com/gpu", "amd.com/gpu"):
                if cap.get(k):
                    try:
                        gpu_count += int(str(cap[k]))
                    except ValueError:
                        pass
        # Also inspect NVIDIA DRA ResourceSlices if classic capacity is 0
        if gpu_count == 0:
            try:
                slices_doc = kubeconfig_http_get(
                    conn,
                    "/apis/resource.k8s.io/v1/resourceslices",
                    timeout=timeout,
                    expect_json=True,
                )
                for sl in (slices_doc or {}).get("items") or []:
                    spec = sl.get("spec") or {}
                    if "nvidia" in str(spec.get("driver") or "").lower():
                        gpu_count += len(spec.get("devices") or [])
            except Exception:
                pass
        latency_ms = round((time.monotonic() - t0) * 1000.0, 1)
        return {
            "ok": True,
            "status": "Connected",
            "server": conn["server"],
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "k8s_version": k8s_version,
            "node_count": len(items),
            "gpu_count": gpu_count,
            "node_names": node_names,
            "latency_ms": latency_ms,
            "checked_at": _now_iso(),
        }
    except urllib.error.HTTPError as exc:
        return {
            "ok": False,
            "status": f"HTTP {exc.code}",
            "server": conn["server"],
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "error": f"Kubernetes API HTTP {exc.code}: {exc.reason}",
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 1),
            "checked_at": _now_iso(),
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "Unreachable",
            "server": conn["server"],
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "error": str(exc),
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 1),
            "checked_at": _now_iso(),
        }


# ---------------------------------------------------------------------------
# v4.11.0 Multi-Cluster Remote Kubeconfig Live Pollers (Topology/Services/Storage/Logs)
# ---------------------------------------------------------------------------


def _safe_remote_get(conn: dict[str, Any], path: str, *, timeout: float = 3.5) -> dict[str, Any]:
    try:
        res = kubeconfig_http_get(conn, path, timeout=timeout, expect_json=True)
        return res if isinstance(res, dict) else {}
    except Exception:
        return {}


def _remote_get_or_error(
    conn: dict[str, Any], path: str, *, timeout: float = 3.5
) -> tuple[dict[str, Any], str | None]:
    """Fetch a primary K8s resource or return (empty, error_message) immediately for fail-fast polling."""
    try:
        res = kubeconfig_http_get(conn, path, timeout=timeout, expect_json=True)
        return (res if isinstance(res, dict) else {}), None
    except Exception as exc:
        return {}, str(exc)


_UNREACHABLE_HINT = "Verify remote Kubernetes API reachability (firewall/subnet) and API pod Egress NetworkPolicy (TCP 443/6443)."
_LOOPBACK_HINT = (
    "Detected loopback address (127.0.0.1/localhost) in kubeconfig server URL. "
    "Inside a Kubernetes Pod, 127.0.0.1 points to the Pod itself — replace it with the cluster's routable node/VIP IP "
    "(e.g. https://<node-ip>:6443) and verify Egress NetworkPolicy (TCP 443/6443)."
)
_LOCAL_NODE_UIDS_CACHE: dict[str, Any] = {"uids": set(), "checked": False}


def _validate_server_url(raw_url: str) -> str:
    url = str(raw_url or "").strip().rstrip("/")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(
            "API Server URL must be a valid http:// or https:// URL (e.g. https://203.0.113.10:16443)"
        )
    return url


def _get_in_cluster_node_uids() -> set[str]:
    if _LOCAL_NODE_UIDS_CACHE["checked"]:
        return set(_LOCAL_NODE_UIDS_CACHE["uids"])
    _LOCAL_NODE_UIDS_CACHE["checked"] = True
    try:
        host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
        port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
        tok_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
        ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
        if not host or not tok_path.exists():
            return set()
        token = tok_path.read_text(encoding="utf-8").strip()
        ctx = (
            ssl.create_default_context(cafile=str(ca_path))
            if ca_path.exists()
            else ssl._create_unverified_context()
        )
        req = urllib.request.Request(
            f"https://{host}:{port}/api/v1/nodes",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, context=ctx, timeout=2.0) as resp:
            doc = json.loads(resp.read().decode("utf-8"))
            uids = {
                str((n.get("metadata") or {}).get("uid") or "").strip()
                for n in (doc.get("items") or [])
                if (n.get("metadata") or {}).get("uid")
            }
            _LOCAL_NODE_UIDS_CACHE["uids"] = uids
            return set(uids)
    except Exception:
        return set()


def _scrape_remote_dcgm_metrics(
    conn: dict[str, Any], pods_doc: dict[str, Any], *, timeout: float = 1.5
) -> dict[tuple[str, int], dict[str, Any]]:
    """Best-effort fast DCGM scrape over remote K8s API pod proxy for real SM/VRAM/Temp/Power."""
    dcgm_pods: list[tuple[str, str]] = []
    for p in pods_doc.get("items") or []:
        meta = p.get("metadata") or {}
        pname = str(meta.get("name") or "")
        ns = str(meta.get("namespace") or "")
        phase = str((p.get("status") or {}).get("phase") or "")
        if phase == "Running" and "dcgm-exporter" in pname.lower() and ns:
            dcgm_pods.append((ns, pname))
    if not dcgm_pods:
        return {}
    try:
        from gpu_platform.application.cluster_monitor import _parse_dcgm_per_gpu_metrics
    except Exception:
        return {}
    merged: dict[tuple[str, int], dict[str, Any]] = {}
    for ns, pname in dcgm_pods[:4]:
        try:
            text = str(
                kubeconfig_http_get(
                    conn,
                    f"/api/v1/namespaces/{ns}/pods/{pname}:9400/proxy/metrics",
                    timeout=timeout,
                    expect_json=False,
                )
            )
            merged.update(_parse_dcgm_per_gpu_metrics(text))
        except Exception:
            continue
    return merged


def _parse_k8s_cpu_cores(raw: Any) -> float:
    s = str(raw or "").strip()
    if not s:
        return 0.0
    try:
        if s.endswith("n"):
            return float(s[:-1]) / 1e9
        if s.endswith("u"):
            return float(s[:-1]) / 1e6
        if s.endswith("m"):
            return float(s[:-1]) / 1000.0
        return float(s)
    except Exception:
        return 0.0


def _parse_k8s_mem_gib(raw: Any) -> float:
    s = str(raw or "").strip()
    if not s:
        return 0.0
    try:
        if s.endswith("Ki"):
            return float(s[:-2]) / (1024.0 * 1024.0)
        if s.endswith("Mi"):
            return float(s[:-2]) / 1024.0
        if s.endswith("Gi"):
            return float(s[:-2])
        if s.endswith("Ti"):
            return float(s[:-2]) * 1024.0
        if s.endswith("K"):
            return float(s[:-1]) / 1e6
        if s.endswith("M"):
            return float(s[:-1]) / 1e3
        if s.endswith("G"):
            return float(s[:-1])
        return float(s) / (1024.0**3)
    except Exception:
        return 0.0


def poll_remote_cluster_topology(conn: dict[str, Any], *, timeout: float = 3.5) -> dict[str, Any]:
    """Poll real Nodes, DRA ResourceSlices, Metrics-Server & Pods from a registered kubeconfig cluster (fail-fast)."""
    nodes_doc, err = _remote_get_or_error(conn, "/api/v1/nodes", timeout=timeout)
    srv = str(conn.get("server") or "")
    hint = _LOOPBACK_HINT if ("127.0.0.1" in srv or "localhost" in srv) else _UNREACHABLE_HINT
    if err is not None:
        return {
            "cluster": {
                "id": conn.get("id"),
                "name": conn.get("name") or conn.get("context") or "remote-cluster",
                "server": srv,
                "source": "kubeconfig_remote_unreachable",
                "is_simulated": False,
                "unreachable": True,
                "error": err,
                "hint": hint,
                "total_nodes": 0,
                "ready_nodes": 0,
                "total_gpus": 0,
                "allocated_gpus": 0,
                "free_gpus": 0,
                "avg_sm_util_pct": 0.0,
                "used_vram_gib": 0.0,
                "total_vram_gib": 0.0,
                "total_power_kw": 0.0,
                "avg_temp_c": 0.0,
                "rdma_nodes": 0,
                "ib_tx_gbps": 0.0,
                "active_smart_allocations": 0,
            },
            "unreachable": True,
            "error": err,
            "hint": hint,
            "zones": [],
            "fabric": {
                "inter_node": "Unreachable Registered Cluster",
                "rdma_nodes": 0,
                "switches": [],
            },
            "history": [],
            "fetched_at": _now_iso(),
        }

    # If this registered kubeconfig points to the same Kubernetes cluster where DCGM & node probes live
    # (detected reliably via shared K8s node UUIDs, even through Rancher proxy / router NAT!),
    # seamlessly enrich with full live DRA + DCGM + hardware probe telemetry!
    local_node_uids = _get_in_cluster_node_uids()
    if local_node_uids:
        remote_node_uids = {
            str((n.get("metadata") or {}).get("uid") or "").strip()
            for n in (nodes_doc.get("items") or [])
            if (n.get("metadata") or {}).get("uid")
        }
        if remote_node_uids & local_node_uids:
            try:
                from gpu_platform.application.cluster_monitor import poll_in_cluster_k8s_nodes

                live_res = poll_in_cluster_k8s_nodes()
                if live_res.get("ok") and live_res.get("nodes"):
                    return {
                        "_local_enriched_nodes": live_res["nodes"],
                        "_local_dcgm_live": bool(live_res.get("dcgm_live")),
                        "cluster": {
                            "id": conn.get("id"),
                            "name": conn.get("name") or conn.get("context") or "registered-cluster",
                            "server": srv,
                            "source": "kubeconfig_dcgm_live"
                            if live_res.get("dcgm_live")
                            else "kubeconfig_k8s_live",
                            "is_simulated": False,
                        },
                        "fetched_at": _now_iso(),
                    }
            except Exception:
                pass

    slices_doc = _safe_remote_get(conn, "/apis/resource.k8s.io/v1/resourceslices", timeout=timeout)
    metrics_doc = _safe_remote_get(conn, "/apis/metrics.k8s.io/v1beta1/nodes", timeout=timeout)
    pods_doc = _safe_remote_get(conn, "/api/v1/pods", timeout=timeout)
    remote_dcgm = _scrape_remote_dcgm_metrics(conn, pods_doc, timeout=min(timeout, 1.5))

    metrics_by_node: dict[str, dict[str, Any]] = {}
    for m in metrics_doc.get("items") or []:
        mname = str((m.get("metadata") or {}).get("name") or "")
        if mname:
            metrics_by_node[mname] = m.get("usage") or {}

    dra_by_node: dict[str, list[dict[str, Any]]] = {}
    for sl in slices_doc.get("items") or []:
        spec = sl.get("spec") or {}
        if "nvidia" not in str(spec.get("driver") or "").lower():
            continue
        nname = str(spec.get("nodeName") or "")
        if not nname:
            continue
        for dev in spec.get("devices") or []:
            attrs = dev.get("attributes") or {}
            caps = dev.get("capacity") or {}
            prod = str(((attrs.get("productName") or {}).get("string")) or "NVIDIA-GPU")
            mem_raw = ((caps.get("memory") or {}).get("value")) or "0"
            vram_gib = 0.0
            try:
                ms = str(mem_raw)
                if ms.endswith("Mi"):
                    vram_gib = round(float(ms[:-2]) / 1024.0, 1)
                elif ms.endswith("Gi"):
                    vram_gib = round(float(ms[:-2]), 1)
                elif ms.isdigit():
                    vram_gib = round(float(ms) / (1024.0**3), 1)
            except Exception:
                vram_gib = 0.0
            vram_val = vram_gib or 24.0
            numa_attr = attrs.get("resource.kubernetes.io/numaNode") or {}
            numa_val = numa_attr.get("int") if "int" in numa_attr else None
            mig_prof = str((attrs.get("profile") or {}).get("string") or "")
            if not mig_prof and str((attrs.get("type") or {}).get("string") or "").lower() == "mig":
                mig_prof = f"mig-{int(round(vram_val))}g"
            dra_by_node.setdefault(nname, []).append(
                {
                    "node": nname,
                    "gpu_index": len(dra_by_node.get(nname, [])),
                    "gpu_sku": prod.replace(" ", "-"),
                    "architecture": str((attrs.get("architecture") or {}).get("string") or ""),
                    "addressing_mode": str((attrs.get("addressingMode") or {}).get("string") or ""),
                    "driver_version": str((attrs.get("driverVersion") or {}).get("version") or ""),
                    "cuda_cc": str((attrs.get("cudaComputeCapability") or {}).get("version") or ""),
                    "uuid": str((attrs.get("uuid") or {}).get("string") or ""),
                    "pci_bus_id": str(
                        (attrs.get("resource.kubernetes.io/pciBusID") or {}).get("string") or ""
                    ),
                    "pcie_root": str(
                        (attrs.get("resource.kubernetes.io/pcieRoot") or {}).get("string") or ""
                    ),
                    "numa_node": int(numa_val) if numa_val is not None else None,
                    "mig_profile": mig_prof,
                    "total_vram_gib": vram_val,
                    "vram_total_gib": vram_val,
                    "used_vram_gib": 0.0,
                    "vram_used_gib": 0.0,
                    "sm_util_pct": 0.0,
                    "temp_c": 0.0,
                    "power_watts": 0.0,
                    "power_w": 0.0,
                    "status": "IdleFree",
                    "health_state": "IdleFree",
                    "allocated": False,
                    "pod_name": "",
                    "workload": None,
                }
            )

    pods_by_node: dict[str, list[str]] = {}
    gpu_pods_by_node: dict[str, list[str]] = {}
    for p in pods_doc.get("items") or []:
        spec = p.get("spec") or {}
        nname = str(spec.get("nodeName") or "")
        pname = str((p.get("metadata") or {}).get("name") or "")
        if nname and pname and str((p.get("status") or {}).get("phase") or "") == "Running":
            pods_by_node.setdefault(nname, []).append(pname)
            has_gpu_req = bool(spec.get("resourceClaims"))
            if not has_gpu_req:
                for c_spec in spec.get("containers") or []:
                    res = c_spec.get("resources") or {}
                    lim = res.get("limits") or {}
                    req = res.get("requests") or {}
                    if (
                        int(str(lim.get("nvidia.com/gpu") or req.get("nvidia.com/gpu") or "0") or 0)
                        > 0
                    ):
                        has_gpu_req = True
                        break
            if has_gpu_req:
                gpu_pods_by_node.setdefault(nname, []).append(pname)

    zones_map: dict[str, list[dict[str, Any]]] = {}
    total_nodes = 0
    ready_nodes = 0
    total_gpus = 0
    allocated_gpus = 0
    total_vram = 0.0

    for n in nodes_doc.get("items") or []:
        total_nodes += 1
        meta = n.get("metadata") or {}
        labels = meta.get("labels") or {}
        nname = str(meta.get("name") or f"node-{total_nodes}")
        zone = str(labels.get("topology.kubernetes.io/zone") or "default-zone")
        status_obj = n.get("status") or {}
        conds = {c.get("type"): c.get("status") for c in (status_obj.get("conditions") or [])}
        is_ready = conds.get("Ready") == "True"
        if is_ready:
            ready_nodes += 1
        cap = status_obj.get("capacity") or {}
        n_gpus = list(dra_by_node.get(nname, []))
        if not n_gpus:
            classic_cnt = int(str(cap.get("nvidia.com/gpu") or "0") or 0)
            sku_lbl = str(labels.get("nvidia.com/gpu.product") or "NVIDIA-GPU")
            vram_est = 80.0 if ("H100" in sku_lbl or "A100" in sku_lbl) else 24.0
            for idx in range(classic_cnt):
                n_gpus.append(
                    {
                        "node": nname,
                        "gpu_index": idx,
                        "gpu_sku": sku_lbl,
                        "total_vram_gib": vram_est,
                        "vram_total_gib": vram_est,
                        "used_vram_gib": 0.0,
                        "vram_used_gib": 0.0,
                        "sm_util_pct": 0.0,
                        "temp_c": 0.0,
                        "power_watts": 0.0,
                        "power_w": 0.0,
                        "status": "IdleFree",
                        "health_state": "IdleFree",
                        "allocated": False,
                        "pod_name": "",
                        "workload": None,
                    }
                )
        node_gpu_pods = list(gpu_pods_by_node.get(nname, []))
        for idx, g_item in enumerate(n_gpus):
            dcgm_g = remote_dcgm.get((nname, int(g_item.get("gpu_index", idx))))
            if dcgm_g is not None:
                g_item["sm_util_pct"] = float(dcgm_g.get("sm_util_pct", 0.0))
                g_item["temp_c"] = float(dcgm_g.get("temp_c", 0.0))
                g_item["power_w"] = float(dcgm_g.get("power_w", 0.0))
                g_item["power_watts"] = float(dcgm_g.get("power_w", 0.0))
                g_item["vram_used_gib"] = float(dcgm_g.get("vram_used_gib", 0.0))
                g_item["used_vram_gib"] = float(dcgm_g.get("vram_used_gib", 0.0))
                if float(dcgm_g.get("vram_total_gib", 0.0)) > 0:
                    g_item["vram_total_gib"] = float(dcgm_g["vram_total_gib"])
                    g_item["total_vram_gib"] = float(dcgm_g["vram_total_gib"])
            if idx < len(node_gpu_pods):
                g_item["allocated"] = True
                g_item["pod_name"] = node_gpu_pods[idx]
                g_item["workload"] = node_gpu_pods[idx]
                g_item["status"] = "Healthy"
                g_item["health_state"] = "Healthy"
                allocated_gpus += 1
        total_gpus += len(n_gpus)
        total_vram += sum(float(g.get("vram_total_gib", 0.0)) for g in n_gpus)
        ip = ""
        for addr in status_obj.get("addresses") or []:
            if addr.get("type") == "InternalIP":
                ip = str(addr.get("address") or "")
                break
        node_info = status_obj.get("nodeInfo") or {}
        alloc_obj = status_obj.get("allocatable") or {}
        cpu_cap = max(0.0, _parse_k8s_cpu_cores(cap.get("cpu")))
        ram_cap = round(max(0.0, _parse_k8s_mem_gib(cap.get("memory"))), 1)
        ephem_cap_gib = round(max(0.0, _parse_k8s_mem_gib(cap.get("ephemeral-storage"))), 1)
        ephem_alloc_gib = round(max(0.0, _parse_k8s_mem_gib(alloc_obj.get("ephemeral-storage"))), 1)
        st_total_gib = ephem_cap_gib or ephem_alloc_gib
        st_avail_gib = ephem_alloc_gib or ephem_cap_gib
        has_disk_pressure = conds.get("DiskPressure") == "True"
        st_sched_gib = 0.0 if has_disk_pressure else st_avail_gib
        m_usage = metrics_by_node.get(nname) or {}
        cpu_used = _parse_k8s_cpu_cores(m_usage.get("cpu"))
        ram_used = _parse_k8s_mem_gib(m_usage.get("memory"))
        cpu_pct = round(min(100.0, (cpu_used / cpu_cap) * 100.0), 1) if cpu_cap > 0 else 0.0
        ram_pct = round(min(100.0, (ram_used / ram_cap) * 100.0), 1) if ram_cap > 0 else 0.0
        zones_map.setdefault(zone, []).append(
            {
                "node": nname,
                "zone": zone,
                "rack": str(labels.get("topology.kubernetes.io/rack") or "rack-01"),
                "status": "Ready" if is_ready else "NotReady",
                "ip": ip,
                "kubelet_version": str(node_info.get("kubeletVersion") or ""),
                "arch": str(node_info.get("architecture") or ""),
                "cpu_cores": int(round(cpu_cap)),
                "cpu_util_pct": cpu_pct,
                "ram_gib": ram_cap,
                "ram_util_pct": ram_pct,
                "storage_total_gib": st_total_gib,
                "storage_available_gib": st_avail_gib,
                "storage_schedulable_gib": st_sched_gib,
                "disk_pressure": has_disk_pressure,
                "gpus": n_gpus,
                "running_pods": pods_by_node.get(nname, [])[:12],
                "interconnect": {
                    "type": "Ethernet (Kubeconfig)",
                    "rdma_enabled": False,
                    "bandwidth_gbps": 0.0,
                    "probe_observed": False,
                },
            }
        )

    zones_out = [
        {
            "zone": z,
            "node_count": len(ns),
            "total_gpus": sum(len(x["gpus"]) for x in ns),
            "allocated_gpus": sum(1 for x in ns for g in x["gpus"] if g.get("allocated")),
            "nodes": ns,
        }
        for z, ns in sorted(zones_map.items())
    ]

    return {
        "cluster": {
            "id": conn.get("id"),
            "name": conn.get("name") or conn.get("context") or "remote-cluster",
            "server": conn.get("server"),
            "source": "kubeconfig_remote_live",
            "is_simulated": False,
            "total_nodes": total_nodes,
            "ready_nodes": ready_nodes,
            "total_gpus": total_gpus,
            "allocated_gpus": allocated_gpus,
            "free_gpus": max(0, total_gpus - allocated_gpus),
            "avg_sm_util_pct": 0.0,
            "used_vram_gib": 0.0,
            "total_vram_gib": round(total_vram, 1),
            "total_power_kw": 0.0,
            "avg_temp_c": 0.0,
            "rdma_nodes": 0,
            "ib_tx_gbps": 0.0,
            "active_smart_allocations": 0,
        },
        "zones": zones_out,
        "fabric": {
            "inter_node": "Remote Kubeconfig Cluster (Ethernet/Unprobed)",
            "rdma_nodes": 0,
            "switches": [
                {
                    "id": "sw-remote-eth",
                    "name": f"Remote Cluster LAN ({conn.get('name') or conn.get('context')})",
                    "kind": "ethernet",
                    "speed_gbps": 0.0,
                    "node_count": total_nodes,
                }
            ],
        },
        "history": [],
        "fetched_at": _now_iso(),
    }


def poll_remote_cluster_services(conn: dict[str, Any], *, timeout: float = 3.5) -> dict[str, Any]:
    """Poll real K8s services/workloads placement from a registered kubeconfig cluster (fail-fast)."""
    from gpu_platform.application.cluster_services_storage import build_services_inventory

    pods_doc, err = _remote_get_or_error(conn, "/api/v1/pods", timeout=timeout)
    if err is not None:
        inv = build_services_inventory(
            pods=[],
            services=[],
            deployments=[],
            statefulsets=[],
            daemonsets=[],
            source=f"kubeconfig_remote_unreachable:{conn.get('name') or conn.get('id')}",
        )
        inv["cluster_id"] = conn.get("id")
        inv["cluster_name"] = conn.get("name")
        inv["unreachable"] = True
        inv["error"] = err
        inv["hint"] = _UNREACHABLE_HINT
        return inv
    pods = pods_doc.get("items") or []
    services = _safe_remote_get(conn, "/api/v1/services", timeout=timeout).get("items") or []
    deployments = (
        _safe_remote_get(conn, "/apis/apps/v1/deployments", timeout=timeout).get("items") or []
    )
    statefulsets = (
        _safe_remote_get(conn, "/apis/apps/v1/statefulsets", timeout=timeout).get("items") or []
    )
    daemonsets = (
        _safe_remote_get(conn, "/apis/apps/v1/daemonsets", timeout=timeout).get("items") or []
    )
    inv = build_services_inventory(
        pods=pods,
        services=services,
        deployments=deployments,
        statefulsets=statefulsets,
        daemonsets=daemonsets,
        source=f"kubeconfig_remote:{conn.get('name') or conn.get('id')}",
    )
    inv["cluster_id"] = conn.get("id")
    inv["cluster_name"] = conn.get("name")
    inv["unreachable"] = False
    return inv


def poll_remote_cluster_storage(conn: dict[str, Any], *, timeout: float = 3.5) -> dict[str, Any]:
    """Poll real Longhorn disks, PVCs, PVs & StorageClasses from a registered kubeconfig cluster (fail-fast)."""
    from gpu_platform.application.cluster_services_storage import build_storage_inventory

    nodes_doc, err = _remote_get_or_error(conn, "/api/v1/nodes", timeout=timeout)
    if err is not None:
        inv = build_storage_inventory(
            longhorn_nodes=[],
            pvcs=[],
            pvs=[],
            storage_classes=[],
            k8s_nodes=[],
            source=f"kubeconfig_remote_unreachable:{conn.get('name') or conn.get('id')}",
        )
        inv["cluster_id"] = conn.get("id")
        inv["cluster_name"] = conn.get("name")
        inv["unreachable"] = True
        inv["error"] = err
        inv["hint"] = _UNREACHABLE_HINT
        return inv
    k8s_nodes = nodes_doc.get("items") or []
    lh_nodes = (
        _safe_remote_get(conn, "/apis/longhorn.io/v1beta2/nodes", timeout=timeout).get("items")
        or []
    )
    pvcs = (
        _safe_remote_get(conn, "/api/v1/persistentvolumeclaims", timeout=timeout).get("items") or []
    )
    pvs = _safe_remote_get(conn, "/api/v1/persistentvolumes", timeout=timeout).get("items") or []
    scs = (
        _safe_remote_get(conn, "/apis/storage.k8s.io/v1/storageclasses", timeout=timeout).get(
            "items"
        )
        or []
    )
    inv = build_storage_inventory(
        longhorn_nodes=lh_nodes,
        pvcs=pvcs,
        pvs=pvs,
        storage_classes=scs,
        k8s_nodes=k8s_nodes,
        source=f"kubeconfig_remote:{conn.get('name') or conn.get('id')}",
    )
    inv["cluster_id"] = conn.get("id")
    inv["cluster_name"] = conn.get("name")
    inv["unreachable"] = False
    return inv


def poll_remote_cluster_pod_logs(
    conn: dict[str, Any],
    *,
    namespace: str,
    pod_name: str,
    container: str | None = None,
    tail_lines: int = 120,
    previous: bool = False,
    timeout: float = 8.0,
) -> dict[str, Any]:
    """Fetch read-only pod logs from a registered external kubeconfig cluster."""
    from gpu_platform.application.cluster_services_storage import validate_k8s_resource_name

    ns = validate_k8s_resource_name(namespace, "namespace")
    pod = validate_k8s_resource_name(pod_name, "pod_name")
    tail = max(1, min(1000, int(tail_lines)))
    cont = validate_k8s_resource_name(container, "container") if container else None
    if not cont:
        try:
            pod_obj = kubeconfig_http_get(
                conn,
                f"/api/v1/namespaces/{ns}/pods/{pod}",
                timeout=min(timeout, 4.0),
                expect_json=True,
            )
            c_list = list(((pod_obj.get("spec") or {}).get("containers")) or [])
            if c_list and c_list[0].get("name"):
                cont = str(c_list[0]["name"])
        except Exception:
            pass
    qs: dict[str, Any] = {"tailLines": tail, "timestamps": "true"}
    if cont:
        qs["container"] = cont
    if previous:
        qs["previous"] = "true"
    path = f"/api/v1/namespaces/{ns}/pods/{pod}/log?{urllib.parse.urlencode(qs)}"
    try:
        text = str(kubeconfig_http_get(conn, path, timeout=timeout, expect_json=False))
        lines = text.splitlines()
        return {
            "ok": True,
            "source": f"kubeconfig_remote:{conn.get('name') or conn.get('id')}",
            "cluster_id": conn.get("id"),
            "namespace": ns,
            "pod": pod,
            "container": cont,
            "tail_lines": tail,
            "line_count": len(lines),
            "logs": text[-65536:],
            "fetched_at": _now_iso(),
        }
    except Exception as exc:
        return {
            "ok": False,
            "source": f"kubeconfig_remote:{conn.get('name') or conn.get('id')}",
            "cluster_id": conn.get("id"),
            "namespace": ns,
            "pod": pod,
            "error": str(exc),
            "line_count": 0,
            "logs": "",
            "fetched_at": _now_iso(),
        }


# ---------------------------------------------------------------------------
# ClusterRegistryManager (Multi-Tenant, Encrypted at Rest)
# ---------------------------------------------------------------------------


class ClusterRegistryManager:
    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        master_secret: str | None = None,
    ) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        seed = (
            master_secret
            or os.environ.get("GPU_PLATFORM_SECRETS_KEY")
            or "kube-gpu-cloud-default-cluster-registry-key-v48"
        )
        self._master_key = hashlib.sha256(f"cluster-registry::{seed}".encode()).digest()
        self._lock = threading.Lock()

    def _public_record(self, rec: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": rec["id"],
            "name": rec["name"],
            "description": rec.get("description", ""),
            "server": rec["server"],
            "context": rec["context"],
            "default_namespace": rec.get("default_namespace", "default"),
            "available_contexts": list(rec.get("available_contexts") or []),
            "auth_mode": rec.get("auth_mode", "none"),
            "has_ca": bool(rec.get("has_ca")),
            "insecure_skip_tls_verify": bool(rec.get("insecure_skip_tls_verify")),
            "is_default": bool(rec.get("is_default")),
            "is_builtin": False,
            "status": rec.get("status", "Registered"),
            "k8s_version": rec.get("k8s_version"),
            "node_count": rec.get("node_count", 0),
            "gpu_count": rec.get("gpu_count", 0),
            "node_names": list(rec.get("node_names") or []),
            "latency_ms": rec.get("latency_ms"),
            "last_error": rec.get("last_error"),
            "last_checked_at": rec.get("last_checked_at"),
            "created_at": rec.get("created_at"),
            "created_by": rec.get("created_by"),
        }

    def builtin_cluster_summary(self) -> dict[str, Any]:
        in_cluster = bool(os.environ.get("KUBERNETES_SERVICE_HOST"))
        host = os.environ.get("KUBERNETES_SERVICE_HOST", "")
        port = os.environ.get("KUBERNETES_SERVICE_PORT", "443")
        return {
            "id": BUILTIN_CLUSTER_ID,
            "name": "Local In-Cluster Kubernetes",
            "description": "Automatic read-only in-cluster ServiceAccount connection where this control plane runs.",
            "server": f"https://{host}:{port}" if host else "in-cluster://auto",
            "context": "in-cluster",
            "default_namespace": "default",
            "available_contexts": ["in-cluster"],
            "auth_mode": "service-account",
            "has_ca": in_cluster,
            "insecure_skip_tls_verify": False,
            "is_default": True,
            "is_builtin": True,
            "status": "Connected (In-Cluster)" if in_cluster else "Local / Dev Mode",
            "k8s_version": None,
            "node_count": None,
            "gpu_count": None,
            "node_names": [],
            "latency_ms": None,
            "last_error": None,
            "last_checked_at": None,
            "created_at": None,
            "created_by": "system",
        }

    def list_clusters(self, tenant_id: str) -> list[dict[str, Any]]:
        """Return ONLY Admin-registered kubeconfig clusters (v4.15.0: zero hardcoded built-in cluster)."""
        rows = self._store.list(_NS_CLUSTERS, tenant_id=tenant_id)
        custom = [self._public_record(r) for r in rows]
        custom.sort(key=lambda x: (not x["is_default"], str(x["name"]).lower()))
        return custom

    def get_default_cluster(self, tenant_id: str) -> dict[str, Any] | None:
        items = self.list_clusters(tenant_id)
        if not items:
            return None
        for c in items:
            if c.get("is_default"):
                return c
        return items[0]

    def set_default_cluster(self, tenant_id: str, cluster_id: str) -> dict[str, Any]:
        with self._lock:
            target = self._store.get(_NS_CLUSTERS, cluster_id)
            if target is None or target.get("tenant_id") != tenant_id:
                raise KeyError(f"Cluster '{cluster_id}' not found")
            for prev in self._store.list(_NS_CLUSTERS, tenant_id=tenant_id):
                want = prev["id"] == cluster_id
                if bool(prev.get("is_default")) != want:
                    prev["is_default"] = want
                    self._store.put(_NS_CLUSTERS, prev["id"], prev, tenant_id=tenant_id)
            target["is_default"] = True
            self._store.put(_NS_CLUSTERS, cluster_id, target, tenant_id=tenant_id)
            return self._public_record(target)

    def register_cluster(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        kubeconfig: str,
        name: str | None = None,
        context_name: str | None = None,
        description: str = "",
        server_override: str | None = None,
        insecure_skip_tls_verify: bool | None = None,
        set_default: bool = False,
        verify_connection: bool = True,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        conn = extract_kubeconfig_connection(kubeconfig, context_name=context_name)
        if server_override is not None and str(server_override).strip():
            conn["server"] = _validate_server_url(server_override)
        if insecure_skip_tls_verify is not None:
            conn["insecure_skip_tls_verify"] = bool(insecure_skip_tls_verify)
        display_name = (name or "").strip() or conn["context"] or conn["cluster_ref"]
        slug = re.sub(r"[^a-z0-9\-_.]+", "-", display_name.lower()).strip("-._")[:48]
        cid = f"cls-{slug or 'k8s'}-{uuid4().hex[:6]}"
        if not _CLUSTER_ID_RE.match(cid):
            cid = f"cls-{uuid4().hex[:10]}"

        probe_res: dict[str, Any] | None = None
        if verify_connection:
            probe_res = test_kubeconfig_connection(conn)
            if not probe_res.get("ok") and (
                "127.0.0.1" in conn["server"] or "localhost" in conn["server"]
            ):
                probe_res["hint"] = _LOOPBACK_HINT

        secret_payload = json.dumps(
            {
                "server": conn["server"],
                "context": conn["context"],
                "default_namespace": conn["default_namespace"],
                "ca_data": conn["ca_data"],
                "insecure_skip_tls_verify": conn["insecure_skip_tls_verify"],
                "token": conn["token"],
                "client_cert_data": conn["client_cert_data"],
                "client_key_data": conn["client_key_data"],
                "username": conn["username"],
                "password": conn["password"],
            },
            separators=(",", ":"),
        )
        encrypted = encrypt_blob(self._master_key, secret_payload)

        with self._lock:
            existing = self._store.list(_NS_CLUSTERS, tenant_id=tenant_id)
            effective_default = bool(set_default) or (len(existing) == 0)
            if effective_default:
                for prev in existing:
                    if prev.get("is_default"):
                        prev["is_default"] = False
                        self._store.put(_NS_CLUSTERS, prev["id"], prev, tenant_id=tenant_id)

            rec: dict[str, Any] = {
                "id": cid,
                "tenant_id": tenant_id,
                "name": display_name,
                "description": description.strip(),
                "server": conn["server"],
                "context": conn["context"],
                "default_namespace": conn["default_namespace"],
                "available_contexts": conn["available_contexts"],
                "auth_mode": conn["auth_mode"],
                "has_ca": bool(conn["ca_data"]),
                "insecure_skip_tls_verify": bool(conn["insecure_skip_tls_verify"]),
                "is_default": effective_default,
                "encrypted_credentials": encrypted,
                "status": probe_res["status"] if probe_res else "Registered (Unverified)",
                "k8s_version": probe_res.get("k8s_version") if probe_res else None,
                "node_count": probe_res.get("node_count", 0) if probe_res else 0,
                "gpu_count": probe_res.get("gpu_count", 0) if probe_res else 0,
                "node_names": probe_res.get("node_names", []) if probe_res else [],
                "latency_ms": probe_res.get("latency_ms") if probe_res else None,
                "last_error": probe_res.get("error") if probe_res else None,
                "last_checked_at": probe_res.get("checked_at") if probe_res else None,
                "created_at": _now_iso(),
                "created_by": owner_id,
            }
            self._store.put(_NS_CLUSTERS, cid, rec, tenant_id=tenant_id)
        return self._public_record(rec), probe_res

    def update_cluster(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        name: str | None = None,
        description: str | None = None,
        server: str | None = None,
        insecure_skip_tls_verify: bool | None = None,
        kubeconfig: str | None = None,
        context_name: str | None = None,
        set_default: bool | None = None,
        verify_connection: bool = True,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        """Update an existing cluster in-place (preserving cluster_id and all RBAC bindings)."""
        with self._lock:
            rec = self._store.get(_NS_CLUSTERS, cluster_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Cluster '{cluster_id}' not found")
            rec = dict(rec)
            secret_data = json.loads(
                decrypt_blob(self._master_key, str(rec["encrypted_credentials"]))
            )

        if kubeconfig is not None and str(kubeconfig).strip():
            new_conn = extract_kubeconfig_connection(kubeconfig, context_name=context_name)
            secret_data = {
                "server": new_conn["server"],
                "context": new_conn["context"],
                "default_namespace": new_conn["default_namespace"],
                "ca_data": new_conn["ca_data"],
                "insecure_skip_tls_verify": new_conn["insecure_skip_tls_verify"],
                "token": new_conn["token"],
                "client_cert_data": new_conn["client_cert_data"],
                "client_key_data": new_conn["client_key_data"],
                "username": new_conn["username"],
                "password": new_conn["password"],
            }
            rec["context"] = new_conn["context"]
            rec["default_namespace"] = new_conn["default_namespace"]
            rec["available_contexts"] = new_conn["available_contexts"]
            rec["auth_mode"] = new_conn["auth_mode"]
            rec["has_ca"] = bool(new_conn["ca_data"])

        if server is not None and str(server).strip():
            clean_srv = _validate_server_url(server)
            secret_data["server"] = clean_srv
            rec["server"] = clean_srv
        else:
            rec["server"] = str(secret_data.get("server") or rec["server"])

        if insecure_skip_tls_verify is not None:
            secret_data["insecure_skip_tls_verify"] = bool(insecure_skip_tls_verify)
            rec["insecure_skip_tls_verify"] = bool(insecure_skip_tls_verify)
        else:
            rec["insecure_skip_tls_verify"] = bool(
                secret_data.get("insecure_skip_tls_verify", False)
            )

        if name is not None and str(name).strip():
            rec["name"] = str(name).strip()
        if description is not None:
            rec["description"] = str(description).strip()

        conn_for_probe = {
            **secret_data,
            "id": rec["id"],
            "name": rec["name"],
            "available_contexts": rec.get("available_contexts", []),
            "auth_mode": rec.get("auth_mode", "none"),
        }
        probe_res: dict[str, Any] | None = None
        if verify_connection:
            probe_res = test_kubeconfig_connection(conn_for_probe)
            if not probe_res.get("ok") and (
                "127.0.0.1" in str(conn_for_probe.get("server") or "")
                or "localhost" in str(conn_for_probe.get("server") or "")
            ):
                probe_res["hint"] = _LOOPBACK_HINT
            rec["status"] = probe_res["status"]
            rec["k8s_version"] = probe_res.get("k8s_version", rec.get("k8s_version"))
            rec["node_count"] = probe_res.get("node_count", rec.get("node_count", 0))
            rec["gpu_count"] = probe_res.get("gpu_count", rec.get("gpu_count", 0))
            rec["node_names"] = probe_res.get("node_names", rec.get("node_names", []))
            rec["latency_ms"] = probe_res.get("latency_ms")
            rec["last_error"] = probe_res.get("error")
            rec["last_checked_at"] = probe_res.get("checked_at")

        rec["encrypted_credentials"] = encrypt_blob(
            self._master_key, json.dumps(secret_data, separators=(",", ":"))
        )

        with self._lock:
            if set_default is True:
                for prev in self._store.list(_NS_CLUSTERS, tenant_id=tenant_id):
                    if prev["id"] != cluster_id and prev.get("is_default"):
                        prev["is_default"] = False
                        self._store.put(_NS_CLUSTERS, prev["id"], prev, tenant_id=tenant_id)
                rec["is_default"] = True
            self._store.put(_NS_CLUSTERS, cluster_id, rec, tenant_id=tenant_id)
        return self._public_record(rec), probe_res

    def get_decrypted_connection(self, tenant_id: str, cluster_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_CLUSTERS, cluster_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        raw = decrypt_blob(self._master_key, str(rec["encrypted_credentials"]))
        data = json.loads(raw)
        return {
            **data,
            "id": rec["id"],
            "name": rec["name"],
            "available_contexts": rec.get("available_contexts", []),
            "auth_mode": rec.get("auth_mode", "none"),
        }

    def k8s_request(
        self,
        tenant_id: str,
        cluster_id: str,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        timeout: float = 8.0,
    ) -> tuple[int, dict[str, Any]]:
        """Execute a live Kubernetes API request against a registered cluster via its encrypted kubeconfig."""
        conn = self.get_decrypted_connection(tenant_id, cluster_id)
        if conn is None:
            raise KeyError(f"Cluster '{cluster_id}' not found")
        return kubeconfig_http_request(conn, method, path, payload, timeout=timeout)

    def test_saved_cluster(self, tenant_id: str, cluster_id: str) -> dict[str, Any]:
        conn = self.get_decrypted_connection(tenant_id, cluster_id)
        if conn is None:
            raise KeyError(f"Cluster '{cluster_id}' not found")
        probe = test_kubeconfig_connection(conn)
        if not probe.get("ok") and (
            "127.0.0.1" in str(conn.get("server") or "")
            or "localhost" in str(conn.get("server") or "")
        ):
            probe["hint"] = _LOOPBACK_HINT
        with self._lock:
            rec = self._store.get(_NS_CLUSTERS, cluster_id)
            if rec is not None and rec.get("tenant_id") == tenant_id:
                rec["status"] = probe["status"]
                rec["k8s_version"] = probe.get("k8s_version", rec.get("k8s_version"))
                rec["node_count"] = probe.get("node_count", rec.get("node_count", 0))
                rec["gpu_count"] = probe.get("gpu_count", rec.get("gpu_count", 0))
                rec["node_names"] = probe.get("node_names", rec.get("node_names", []))
                rec["latency_ms"] = probe.get("latency_ms")
                rec["last_error"] = probe.get("error")
                rec["last_checked_at"] = probe.get("checked_at")
                self._store.put(_NS_CLUSTERS, cluster_id, rec, tenant_id=tenant_id)
                pub = self._public_record(rec)
            else:
                pub = {"id": cluster_id}
        return {"ok": bool(probe.get("ok")), "cluster": pub, "probe": probe}

    def delete_cluster(self, tenant_id: str, cluster_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_CLUSTERS, cluster_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            was_default = bool(rec.get("is_default"))
            self._store.delete(_NS_CLUSTERS, cluster_id)
            if was_default:
                remaining = self._store.list(_NS_CLUSTERS, tenant_id=tenant_id)
                remaining.sort(key=lambda x: str(x.get("name", "")).lower())
                if remaining:
                    remaining[0]["is_default"] = True
                    self._store.put(
                        _NS_CLUSTERS, remaining[0]["id"], remaining[0], tenant_id=tenant_id
                    )
            return True


def register_cluster_registry_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    master_secret: str | None = None,
) -> ClusterRegistryManager:
    mgr = ClusterRegistryManager(state_store=state_store, master_secret=master_secret)
    app.state.cluster_registry = mgr

    @app.get("/api/v1/clusters", include_in_schema=False)
    def list_registered_clusters_route(authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_clusters(tid)
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "filter_allowed_clusters"):
            items = gr_mgr.filter_allowed_clusters(
                tenant_id=tid,
                owner_id=owner,
                clusters=items,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
        return JSONResponse({"items": items, "count": len(items)})

    @app.get("/api/v1/clusters/fleet-summary", include_in_schema=False)
    def clusters_fleet_summary_route(authorization: str | None = Header(default=None)):
        """Unified multi-cluster Fleet Overview summary (RBAC-filtered, zero-hang on Unreachable)."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_clusters(tid)
        cm = getattr(app.state, "cluster_monitor_manager", None)
        # Include any explicitly ingested non-empty telemetry snapshot clusters ONLY for non-builtin IDs
        # (never resurrect legacy 'in-cluster-local' when Admin manages clusters via kubeconfig!)
        known_ids = {str(c.get("id") or "") for c in items}
        if cm is not None and hasattr(cm, "list_ingested_cluster_ids"):
            for cid in cm.list_ingested_cluster_ids(tid):
                if cid == BUILTIN_CLUSTER_ID and items:
                    continue
                if cid and cid not in known_ids:
                    raw_nodes = list(cm.get_raw_state(tid, cluster_id=cid).get("nodes") or [])
                    if not raw_nodes:
                        continue
                    items.append(
                        {
                            "id": cid,
                            "name": cid,
                            "status": "Connected",
                            "is_default": False,
                            "is_builtin": False,
                            "server": "snapshot://ingested",
                            "context": cid,
                        }
                    )
                    known_ids.add(cid)

        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "filter_allowed_clusters"):
            items = gr_mgr.filter_allowed_clusters(
                tenant_id=tid,
                owner_id=owner,
                clusters=items,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )

        sched_eng = getattr(app.state, "scheduler_engine", None)
        alloc_mgr = getattr(app.state, "smart_gpu_allocator_manager", None)
        all_jobs = sched_eng.list_jobs(tid) if sched_eng is not None else []
        all_allocs = (
            alloc_mgr.list_allocations(tid, status="Active") if alloc_mgr is not None else []
        )

        fleet: list[dict[str, Any]] = []
        tot_gpus_all = 0
        free_gpus_all = 0
        queued_all = 0
        paused_all = 0
        unreachable_count = 0

        for c in items:
            cid = str(c.get("id") or "in-cluster-local")
            st = str(c.get("status") or "Connected")
            if st == "Unreachable":
                unreachable_count += 1
            nodes = (
                list(cm.get_raw_state(tid, cluster_id=cid).get("nodes") or [])
                if cm is not None
                else []
            )
            c_gpus = 0
            c_alloc = 0
            c_vram_tot = 0.0
            c_vram_used = 0.0
            c_dp = 0
            skus: set[str] = set()
            for n in nodes:
                if bool(n.get("disk_pressure", False)):
                    c_dp += 1
                for g in list(n.get("gpus") or []):
                    c_gpus += 1
                    if bool(g.get("allocated", False)):
                        c_alloc += 1
                    c_vram_tot += float(g.get("vram_total_gib", 0.0) or 0.0)
                    c_vram_used += float(g.get("vram_used_gib", 0.0) or 0.0)
                    if g.get("gpu_sku"):
                        skus.add(str(g["gpu_sku"]))
            if c_gpus == 0 and int(c.get("gpu_count", 0) or 0) > 0:
                c_gpus = int(c.get("gpu_count", 0))
            c_free = max(0, c_gpus - c_alloc)
            c_jobs = [j for j in all_jobs if str(j.get("cluster_id") or "in-cluster-local") == cid]
            c_queued = sum(1 for j in c_jobs if j.get("state") == "Queued")
            c_running = sum(1 for j in c_jobs if j.get("state") == "Running")
            c_paused = sum(1 for j in c_jobs if j.get("state") == "PausedByPreemption")
            c_active_allocs = sum(
                1 for a in all_allocs if str(a.get("cluster_id") or "in-cluster-local") == cid
            )
            tot_gpus_all += c_gpus
            free_gpus_all += c_free
            queued_all += c_queued
            paused_all += c_paused
            fleet.append(
                {
                    "id": cid,
                    "name": str(c.get("name") or cid),
                    "server": str(c.get("server") or ""),
                    "context": str(c.get("context") or ""),
                    "k8s_version": c.get("k8s_version"),
                    "latency_ms": c.get("latency_ms"),
                    "last_error": c.get("last_error"),
                    "status": st,
                    "is_default": bool(c.get("is_default", False)),
                    "effective_role": str(c.get("effective_role") or "Researcher"),
                    "nodes_count": len(nodes) or int(c.get("node_count", 0) or 0),
                    "total_gpus": c_gpus,
                    "allocated_gpus": c_alloc,
                    "free_gpus": c_free,
                    "total_vram_gib": round(c_vram_tot, 1),
                    "used_vram_gib": round(c_vram_used, 1),
                    "disk_pressure_nodes": c_dp,
                    "queued_jobs": c_queued,
                    "running_jobs": c_running,
                    "paused_jobs": c_paused,
                    "active_allocations": c_active_allocs,
                    "gpu_skus": sorted(skus),
                }
            )
        return JSONResponse(
            {
                "clusters": fleet,
                "summary": {
                    "total_clusters": len(fleet),
                    "healthy_clusters": len(fleet) - unreachable_count,
                    "unreachable_clusters": unreachable_count,
                    "total_gpus": tot_gpus_all,
                    "free_gpus": free_gpus_all,
                    "queued_jobs": queued_all,
                    "paused_jobs": paused_all,
                },
            }
        )

    @app.post("/api/v1/clusters/test", include_in_schema=False)
    async def test_kubeconfig_route(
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
            conn = extract_kubeconfig_connection(
                str(body.get("kubeconfig", "")),
                context_name=body.get("context"),
            )
            if body.get("server_override") and str(body.get("server_override")).strip():
                conn["server"] = _validate_server_url(str(body["server_override"]))
            if body.get("insecure_skip_tls_verify") is not None:
                conn["insecure_skip_tls_verify"] = bool(body["insecure_skip_tls_verify"])
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"ok": False, "error": {"code": "InvalidKubeconfig", "message": str(exc)}},
                status_code=422,
            )
        probe = test_kubeconfig_connection(conn)
        if not probe.get("ok") and ("127.0.0.1" in conn["server"] or "localhost" in conn["server"]):
            probe["hint"] = _LOOPBACK_HINT
        return JSONResponse(probe, status_code=200)

    @app.post("/api/v1/clusters", include_in_schema=False)
    async def register_cluster_kubeconfig_route(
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
            rec, probe = mgr.register_cluster(
                tenant_id=tid,
                owner_id=owner,
                kubeconfig=str(body.get("kubeconfig", "")),
                name=body.get("name"),
                context_name=body.get("context"),
                description=str(body.get("description", "")),
                server_override=body.get("server_override") or body.get("server"),
                insecure_skip_tls_verify=(
                    bool(body["insecure_skip_tls_verify"])
                    if body.get("insecure_skip_tls_verify") is not None
                    else None
                ),
                set_default=bool(body.get("set_default", False)),
                verify_connection=bool(body.get("verify_connection", True)),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidKubeconfig", "message": str(exc)}},
                status_code=422,
            )
        return JSONResponse({"cluster": rec, "probe": probe}, status_code=201)

    @app.patch("/api/v1/clusters/{cluster_id}", include_in_schema=False)
    async def update_cluster_route(
        cluster_id: str,
        request: Request,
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
        try:
            body = await request.json()
            rec, probe = mgr.update_cluster(
                tenant_id=tid,
                cluster_id=cluster_id,
                name=body.get("name"),
                description=body.get("description"),
                server=body.get("server") or body.get("server_override"),
                insecure_skip_tls_verify=(
                    bool(body["insecure_skip_tls_verify"])
                    if body.get("insecure_skip_tls_verify") is not None
                    else None
                ),
                kubeconfig=body.get("kubeconfig"),
                context_name=body.get("context"),
                set_default=(
                    bool(body["set_default"]) if body.get("set_default") is not None else None
                ),
                verify_connection=bool(body.get("verify_connection", True)),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "ClusterNotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidClusterUpdate", "message": str(exc)}}, status_code=422
            )
        return JSONResponse({"cluster": rec, "probe": probe}, status_code=200)

    @app.post("/api/v1/clusters/{cluster_id}/test", include_in_schema=False)
    def test_saved_cluster_route(cluster_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            res = mgr.test_saved_cluster(tid, cluster_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "ClusterNotFound", "message": str(exc)}}, status_code=404
            )
        return JSONResponse(res)

    @app.post("/api/v1/clusters/{cluster_id}/default", include_in_schema=False)
    def set_default_cluster_route(
        cluster_id: str, authorization: str | None = Header(default=None)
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
            rec = mgr.set_default_cluster(tid, cluster_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "ClusterNotFound", "message": str(exc)}}, status_code=404
            )
        return JSONResponse({"cluster": rec})

    @app.delete("/api/v1/clusters/{cluster_id}", include_in_schema=False)
    def delete_cluster_route(cluster_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            deleted = mgr.delete_cluster(tid, cluster_id)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidOperation", "message": str(exc)}}, status_code=400
            )
        if not deleted:
            return JSONResponse(
                {
                    "error": {
                        "code": "ClusterNotFound",
                        "message": f"Cluster '{cluster_id}' not found",
                    }
                },
                status_code=404,
            )
        return JSONResponse({"deleted": True, "cluster_id": cluster_id})

    return mgr
