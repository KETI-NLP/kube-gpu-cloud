"""UID-checked checkpoint receipt collection and durable replay without loading artifacts."""

import argparse
import json
import os
import sqlite3
from pathlib import Path
from urllib.error import URLError
from uuid import UUID, uuid4

from gpu_platform_sdk.user_checkpoint import canonical, digest, receipt, validate_pair

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS
from gpu_platform_agent.main import Transport
from gpu_platform_agent.user_training_collector import UserTrainingCollector
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.workload_compile import read_json, write_private


def collect(directory, config, api, attempt):
    UUID(attempt)
    if config.values.get("checkpoint_profile") != "user-checkpoint-v1":
        raise ProtocolError("checkpoint capability required")
    with sqlite3.connect(
        (Path(directory) / "journal.sqlite3").as_uri() + "?mode=ro", uri=True
    ) as db:
        bound = db.execute("SELECT value FROM meta WHERE key='cpu_config'").fetchone()
        row = db.execute("SELECT state FROM executions WHERE attempt_id=?", (attempt,)).fetchone()
    if not bound or bound[0] != digest(config.values) or not row:
        raise ProtocolError("checkpoint source configuration missing")
    state = json.loads(row[0])
    if (
        state.get("binding", {}).get("checkpoint_profile") != "user-checkpoint-v1"
        or not state.get("release_verified")
        or state.get("outcome") != "Succeeded"
        or len(state.get("ranks", [])) != 2
    ):
        raise ProtocolError("successful released two-node source required")
    manifests = []
    with UserTrainingCollector(directory, config, api) as collector:
        for rank, part in enumerate(state["ranks"]):
            if len(part["pod_uids"]) != 1:
                raise ProtocolError("one retained source Pod required")
            kernel = collector.backend.ranks[rank]
            kernel.expected, kernel.job_uid = part["manifest"], part["job_uid"]
            pod = next(
                (p for p in kernel.list_pods() if p["metadata"]["uid"] == part["pod_uids"][0]), None
            )
            if pod is None:
                raise ProtocolError("retained source missing")
            path = f"/api/v1/namespaces/{config['namespace']}/pods/{pod['metadata']['name']}"
            collector.backend.dependencies(state)
            before = api.request("GET", path)
            collector.validate_source(state, rank, before)
            manifest = receipt(api.logs(config["namespace"], pod["metadata"]["name"], "workload"))
            after = api.request("GET", path)
            collector.validate_source(state, rank, after)
            collector.backend.dependencies(state)
            if (
                before.get("status", {}).get("phase") != "Succeeded"
                or after.get("status", {}).get("phase") != "Succeeded"
                or manifest["attempt_id"] != attempt
                or manifest["rank"] != rank
                or manifest["pod_uid"] != part["pod_uids"][0]
                or manifest["storage_id"] != state["user_spec"]["checkpoint"]["storage_id"]
            ):
                raise ProtocolError("checkpoint terminal/source identity mismatch")
            manifests.append(manifest)
    return validate_pair(manifests)


def submit(directory, config, api, control, attempt):
    if str(UUID(attempt)) != attempt:
        raise ProtocolError("canonical attempt required")
    directory = Path(directory)
    root = directory / "user-checkpoints"
    root.mkdir(mode=0o700, exist_ok=True)
    if root.is_symlink() or root.stat().st_mode & 0o077:
        raise ProtocolError("private checkpoint journal required")
    target = root / (attempt + ".json")
    if not target.exists():
        manifests = collect(directory, config, api, attempt)
        request = {
            "configuration_sha256": digest(config.values),
            "attempt_id": attempt,
            "manifests": manifests,
        }
        temporary = root / ("staging-" + uuid4().hex)
        try:
            write_private(temporary, canonical(request))
            try:
                os.link(temporary, target)
            except FileExistsError:
                pass
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            temporary.unlink(missing_ok=True)
    if target.is_symlink() or target.stat().st_mode & 0o077:
        raise ProtocolError("private retained receipt required")
    request = read_json(target, 32768)
    if (
        set(request) != {"configuration_sha256", "attempt_id", "manifests"}
        or request["attempt_id"] != attempt
        or request["configuration_sha256"] != digest(config.values)
    ):
        raise ProtocolError("retained checkpoint identity changed")
    manifests = validate_pair(request["manifests"])
    results = []
    for manifest in manifests:
        if manifest["attempt_id"] != attempt:
            raise ProtocolError("retained checkpoint attempt changed")
        ack = control.request(f"/user-checkpoints/{attempt}:commit", {"manifest": manifest})
        if (
            ack.get("attempt_id") != attempt
            or ack.get("rank") != manifest["rank"]
            or ack.get("manifest_sha256") != digest(manifest)
            or ack.get("state") not in ("Preparing", "Restorable")
        ):
            raise ProtocolError("checkpoint acknowledgement mismatch")
        results.append(ack)
    return {"attempt_id": attempt, "receipts": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--kubernetes-config", type=Path, required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    try:
        directory = args.directory.resolve()
        config = UserTrainingConfig(read_json(args.kubernetes_config, 262144))
        who = json.loads((directory / "identity.json").read_text())
        if who.get("runtime") != "kubernetes-user-training-experimental":
            raise ProtocolError("user training agent required")
        token = directory / "agent.token"
        if token.stat().st_mode & 0o077:
            raise ProtocolError("private credential required")
        control = Transport(args.url, who["agent_id"], token.read_text().strip())
        print(json.dumps(submit(directory, config, KubernetesHTTPS(config), control, args.attempt)))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ProtocolError,
        KubernetesError,
        URLError,
        sqlite3.Error,
    ):
        parser.exit(2, "Checkpoint not confirmed; retain source artifacts and durable receipts.\n")


if __name__ == "__main__":
    main()
