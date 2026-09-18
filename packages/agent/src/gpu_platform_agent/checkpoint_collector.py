"""Collect both fixed-template commit receipts from pinned terminal Pods."""

import argparse
import json
import sqlite3
from pathlib import Path
from urllib.error import URLError
from uuid import UUID

from gpu_platform_sdk.checkpoint_v1 import MARKER, digest, validate_manifest

from gpu_platform_agent import training_sources
from gpu_platform_agent.checkpoint_jobs import binding, verify_storage
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS
from gpu_platform_agent.main import Transport
from gpu_platform_agent.pod_reports import expected_container, validate_pod_source


def receipt(text):
    if len(text.encode()) >= 262144 or text.count(MARKER) != 1:
        raise ProtocolError("one complete checkpoint receipt required")
    value, _ = json.JSONDecoder().raw_decode(text.split(MARKER, 1)[1])
    if set(value) != {"rank", "pod_uid", "manifest", "manifest_digest"}:
        raise ProtocolError("invalid checkpoint receipt")
    validate_manifest(value["manifest"])
    if digest(value["manifest"]) != value["manifest_digest"]:
        raise ProtocolError("checkpoint manifest hash mismatch")
    return value


def collect(directory, config, api, attempt):
    UUID(attempt)
    directory = Path(directory).resolve()
    with sqlite3.connect((directory / "journal.sqlite3").as_uri() + "?mode=ro", uri=True) as c:
        bound = c.execute("SELECT value FROM meta WHERE key='cpu_config'").fetchone()
        if not bound or bound[0] != digest(config.values):
            raise ProtocolError("execution config mismatch")
        row = c.execute("SELECT state FROM executions WHERE attempt_id=?", (attempt,)).fetchone()
    if not row:
        raise ProtocolError("unknown checkpoint attempt")
    state = json.loads(row[0])
    if (
        not state.get("release_verified")
        or state.get("outcome") != "Succeeded"
        or state.get("manifest", {}).get("checkpoint") != {"mode": "save"}
    ):
        raise ProtocolError("successful all-rank checkpoint stage required")
    backend = training_sources.backend(api, config)
    training_sources.preflight(backend)
    training_sources.validate_group(backend, state)
    verify_storage(api, config)
    receipts, manifest = [], None
    for rank, part in enumerate(state["ranks"]):
        if len(part["pod_uids"]) != 1:
            raise ProtocolError("one pinned Pod per checkpoint rank required")
        uid = part["pod_uids"][0]
        pod = next(
            (p for p in backend.ranks[rank].list_pods() if p["metadata"]["uid"] == uid), None
        )
        if not pod:
            raise ProtocolError("retained checkpoint Pod missing")
        path = f"/api/v1/namespaces/{config['namespace']}/pods/{pod['metadata']['name']}"
        before = api.request("GET", path)
        validate_pod_source(backend, before, part, rank, uid)
        result = receipt(
            api.logs(config["namespace"], pod["metadata"]["name"], expected_container(part))
        )
        after = api.request("GET", path)
        validate_pod_source(backend, after, part, rank, uid)
        if (
            before.get("status", {}).get("phase") != "Succeeded"
            or after.get("status", {}).get("phase") != "Succeeded"
        ):
            raise ProtocolError("terminal success proof required")
        if (
            result["rank"] != rank
            or result["pod_uid"] != uid
            or result["manifest"]["source_attempt"] != attempt
            or result["manifest"]["binding_digest"] != binding(config)
            or result["manifest"]["shards"][rank]["pod_uid"] != uid
        ):
            raise ProtocolError("checkpoint source mismatch")
        if manifest is not None and manifest != result["manifest"]:
            raise ProtocolError("ranks committed different manifests")
        manifest = result.pop("manifest")
        receipts.append(result)
    training_sources.validate_group(backend, state)
    if len(receipts) != 2:
        raise ProtocolError("complete two-rank proof required")
    return {"manifest": manifest, "receipts": receipts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubernetes-config", type=Path, required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    try:
        cfg = training_sources.configuration(
            args.directory, json.loads(args.kubernetes_config.read_text())
        )
        body = collect(args.directory, cfg, KubernetesHTTPS(cfg), args.attempt)
        token = args.directory / "agent.token"
        if token.stat().st_mode & 0o077:
            raise ProtocolError("private agent credential required")
        identity = json.loads((args.directory / "identity.json").read_text())
        result = Transport(args.url, identity["agent_id"], token.read_text().strip()).request(
            "/checkpoints/" + args.attempt + ":commit", body
        )
        print(json.dumps(result))
    except (
        OSError,
        URLError,
        sqlite3.Error,
        ProtocolError,
        KubernetesError,
        ValueError,
        KeyError,
        TypeError,
    ):
        parser.exit(2, "Checkpoint not verified; retain source Pods and volumes.\n")


if __name__ == "__main__":
    main()
