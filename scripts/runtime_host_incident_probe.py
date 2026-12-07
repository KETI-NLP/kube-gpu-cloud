"""Build the fixed plan/run operations of a temporary, incident-bound host worker."""

import base64
import inspect
import json
import tempfile
import zlib
from pathlib import Path

from gpu_platform_evidence import digest

from scripts.package_runtime_recovery_chart import package


def run_incident_probe(config, archive, plan_only):
    """Executed by the enrolled service. Only the operation is supplied on the socket."""
    import base64
    import hashlib
    import json
    import os
    import re
    import runpy
    import sys
    import tempfile
    import zlib
    from pathlib import Path

    from gpu_platform_agent.runtime_kubelet_route import read_at
    from gpu_platform_agent.scoped_runc import opened
    from gpu_platform_evidence.node_observation import require

    target = config["target"]
    require(Path("/etc/hostname").read_text().strip() == target["node"])
    require(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == target["bootID"])
    prefix = Path(target["prefix"])
    with opened(str(prefix), directory=True) as fd:
        require(
            hashlib.sha256(read_at(fd, "manifest.json")[0]).hexdigest() == target["manifestSHA"]
        )
    session = prefix / "state" / ("service-control-" + target["nativeAttemptID"].replace("-", ""))
    with opened(str(session), directory=True) as fd:
        replies = [name for name in os.listdir(fd) if re.fullmatch(r"reply-[0-9]{5}\.json", name)]
        require(0 < len(replies) <= 128)
        matches = []
        for name in replies:
            data, _ = read_at(fd, name)
            if hashlib.sha256(data).hexdigest() == target["bootstrapSHA"]:
                matches.append(data)
    (raw,) = matches
    # Every module in the archive comes from the release build, never the caller.
    with tempfile.TemporaryDirectory(dir="/run", prefix="gpu-platform-device-check-") as directory:
        folder = Path(directory)
        for name, source in json.loads(zlib.decompress(base64.b64decode(archive))).items():
            require(Path(name).name == name and name.endswith(".py"))
            (folder / name).write_text(source)
        runpy.run_path(str(folder / "load_recovery.py"))
        probe = runpy.run_path(str(folder / "probe_original.py"))["probe_original"]
        result = probe(
            target["probeOriginal"],
            json.loads(raw),
            raw,
            plan_only=plan_only,
            expected_scope_sha256=config["scope_sha256"],
        )
    sys.stdout.buffer.write(json.dumps(result, separators=(",", ":")).encode() + b"\n")
    sys.stdout.buffer.flush()
    return 0


def packaged_probe(probe, installation):
    target, scope = probe["target"], probe["scope"]
    original = scope["original"]
    expected = (
        (target["prefix"], installation["prefix"]),
        (target["manifestSHA"], installation["manifest_sha256"]),
        (target["incidentID"], scope["incident_id"]),
        (target["probeOriginal"]["incidentId"], scope["incident_id"]),
        (target["nativeAttemptID"], original["native_attempt_id"]),
        (target["bootstrapSHA"], original["bootstrap_ready_sha256"]),
        (target["bootID"], scope["boot_id"]),
        (target["node"], original["node"]["name"]),
        (installation["node_uid"], scope["node_uid"]),
        (installation["cluster_uid"], scope["cluster_uid"]),
    )
    if not all(left == right for left, right in expected):
        raise ValueError("IncidentProbeInstallationMismatch")
    with tempfile.TemporaryDirectory() as tmp:
        chart = Path(tmp) / "chart"
        package(chart)
        paths = sorted((chart / "modules").glob("*.py"))
        paths.extend(chart / "files" / name for name in ("load_recovery.py", "probe_original.py"))
        files = {path.name: path.read_text() for path in paths}
    archive = base64.b64encode(zlib.compress(json.dumps(files).encode(), level=9)).decode()
    config = {"target": target, "scope_sha256": digest(scope)}
    definitions = "\n" + inspect.getsource(run_incident_probe)
    definitions += "\nPROBE_CONFIG = " + repr(config) + "\nPROBE_ARCHIVE = " + repr(archive) + "\n"
    dispatch = """
    if request[0] in ("probe-plan", "probe-run"):
        require(request == [request[0], PROBE_CONFIG["target"]["incidentID"]])
        try:
            return run_incident_probe(PROBE_CONFIG, PROBE_ARCHIVE, request[0] == "probe-plan")
        except Exception as exc:
            import traceback
            frames = traceback.extract_tb(exc.__traceback__)[-5:]
            print(json.dumps({"probe_error": type(exc).__name__,
                              "frames": [[Path(f.filename).name, f.name, f.lineno] for f in frames]}),
                  flush=True)
            return 1
"""
    return definitions, dispatch
