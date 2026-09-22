"""Synthetic Docker responses test exact offline probe contract, not CVE safety."""

import copy
import json
from types import SimpleNamespace

import pytest

from scripts import probe_nri_s1_runtime_imports as audit

IMAGE = "sha256:" + "a" * 64
ENTRY = {
    "phase": "entrypoint_module",
    "sqlite_imported": True,
    "ssl_imported": False,
    "libraries": [
        "/usr/lib/x86_64-linux-gnu/libc.so.6",
        "/usr/lib/x86_64-linux-gnu/libcrypto.so.3",
        "/usr/lib/x86_64-linux-gnu/libsqlite3.so.0.8.6",
    ],
}
IDENTITY = {
    "phase": "identity_port_import",
    "sqlite_imported": True,
    "ssl_imported": True,
    "libraries": [*ENTRY["libraries"], "/usr/lib/x86_64-linux-gnu/libssl.so.3"],
}


def fake_runner(*, mutation=None):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        assert kwargs == {"capture_output": True, "text": True, "timeout": 30, "check": False}
        if args[:3] == ["docker", "image", "inspect"]:
            data = [{"Id": IMAGE, "Architecture": "amd64", "Os": "linux", "RepoDigests": []}]
            if mutation == "image":
                data[0]["Id"] = "sha256:" + "b" * 64
            elif mutation == "inspect_shape":
                data = ["invalid"]
        else:
            data = copy.deepcopy(ENTRY if len(calls) == 2 else IDENTITY)
            if mutation == "ssl" and len(calls) == 3:
                data["ssl_imported"] = False
            elif mutation == "library" and len(calls) == 2:
                data["libraries"] = []
            elif mutation == "path" and len(calls) == 2:
                data["libraries"][0] = "/host/libc.so.6"
            elif mutation == "phase" and len(calls) == 3:
                data["phase"] = "entrypoint_module"
        return SimpleNamespace(returncode=0, stdout=json.dumps(data), stderr="")

    return run, calls


def test_exact_offline_run_contract_and_no_approval():
    runner, calls = fake_runner()
    result = audit.probe(IMAGE, runner=runner)
    assert len(calls) == 3
    for args in calls[1:]:
        assert args[:6] == ["docker", "run", "--rm", "--pull=never", "--network", "none"]
        assert "--read-only" in args
        assert args[args.index("--cap-drop") + 1] == "ALL"
        assert args[args.index("--security-opt") + 1] == "no-new-privileges"
        assert args[args.index("--user") + 1] == "10001:10001"
        assert args[args.index("--entrypoint") + 1] == "/usr/local/bin/python3.12"
        assert args[args.index("--entrypoint") + 2] == IMAGE
        assert "-v" not in args and "--mount" not in args
    assert result["phases"] == [ENTRY, IDENTITY]
    assert result["vulnerable_function_reachability_proven"] is False
    assert result["vulnerability_acceptance"] is False
    assert result["install_authorized"] is False


@pytest.mark.parametrize(
    "mutation,error",
    [
        ("image", "S1RuntimeImageInspectInvalid"),
        ("inspect_shape", "S1RuntimeImageInspectInvalid"),
        ("ssl", "S1RuntimeProbeOutputInvalid"),
        ("library", "S1RuntimeProbeOutputInvalid"),
        ("path", "S1RuntimeProbeOutputInvalid"),
        ("phase", "S1RuntimeProbeOutputInvalid"),
    ],
)
def test_changed_image_or_probe_output_fails_closed(mutation, error):
    runner, _ = fake_runner(mutation=mutation)
    with pytest.raises(ValueError, match=error):
        audit.probe(IMAGE, runner=runner)


def test_invalid_image_id_is_not_sent_to_docker():
    runner, calls = fake_runner()
    with pytest.raises(ValueError, match="S1RuntimeImageIDInvalid"):
        audit.probe("latest", runner=runner)
    assert calls == []
