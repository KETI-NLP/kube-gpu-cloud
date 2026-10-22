"""Real client process exit/restart against a durable SYNTHETIC API store, not Kubernetes."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from gpu_platform_evidence import canonical, digest
from test_serving_reader_supply import Cluster, fixture

from scripts.install_release_pilot_bundle import Installer, object_key
from scripts.supply_release_pilot_serving_reader import apply, load


class StoredCluster(Cluster):
    def __init__(self, bodies, path, crash):
        super().__init__(bodies)
        self.path, self.crash = Path(path), crash
        if not self.path.exists():
            self.save()

    def save(self):
        staged = self.path.with_suffix(".staged")
        raw = canonical(
            {
                "TEST_only": True,
                "posts": self.model.posts,
                "objects": list(self.model.objects.values()),
            }
        )
        descriptor = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        staged.replace(self.path)
        descriptor = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def call(self, args, body=None):
        saved = json.loads(self.path.read_bytes())
        self.model.posts = saved["posts"]
        self.model.objects = {tuple(object_key(value)): value for value in saved["objects"]}
        mutation = args[0] == "create" and "--dry-run=server" not in args
        if mutation and self.crash == "before":
            os._exit(73)  # Abrupt process exit: no Python finally or explicit lock close.
        value = super().call(args, body)
        self.save()
        if mutation and self.crash == "after":
            os._exit(73)
        return value


def worker(bundle, receipt_sha256, history, state, crash):
    receipt, bodies = load(bundle, receipt_sha256)
    remote = StoredCluster(bodies, state, crash)
    try:
        result = apply(receipt, bodies, remote, history, {}, "TEST-operator")
    except Exception as error:
        print(json.dumps({"error": type(error).__name__, "code": str(error)}))
        raise SystemExit(1) from None
    print(json.dumps(result))


def command(tmp_path, receipt, crash):
    code = "import sys;from test_serving_reader_supply_restart import worker;worker(*sys.argv[1:])"
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            code,
            str(tmp_path / "bundle"),
            digest(receipt),
            str(tmp_path / "history"),
            str(tmp_path / "API-state.json"),
            crash,
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )


@pytest.mark.parametrize("crash", ["before", "after"])
def test_process_exit_and_restart_never_reissue_uncertain_create(tmp_path, crash):
    receipt, _, _, _ = fixture(tmp_path)
    first = command(tmp_path, receipt, crash)
    assert first.returncode == 73 and not first.stdout and not first.stderr
    state = json.loads((tmp_path / "API-state.json").read_bytes())
    second = command(tmp_path, receipt, "none")
    if crash == "before":
        assert second.returncode == 1
        assert json.loads(second.stdout)["code"] == "FreshInstallCreateOutcomeUnknown"
        assert json.loads((tmp_path / "API-state.json").read_bytes())["posts"] == 0
    else:
        assert state["posts"] == 1
        original_uid = state["objects"][0]["metadata"]["uid"]
        assert second.returncode == 0, second.stderr
        result = json.loads(second.stdout)
        assert result["objects"][0]["uid"] == original_uid
        assert json.loads((tmp_path / "API-state.json").read_bytes())["posts"] == 5
        third = command(tmp_path, receipt, "none")
        assert third.returncode == 0
        replay = json.loads(third.stdout)
        assert replay["event_head"] == result["event_head"] and not replay["actual_grants_created"]
        assert json.loads((tmp_path / "API-state.json").read_bytes())["posts"] == 5


def test_other_process_cannot_bypass_held_history_lock(tmp_path):
    receipt, _, _, history = fixture(tmp_path)
    header = {
        "contract": "gpu-platform-serving-reader-supply/v1",
        "receipt_sha256": digest(receipt),
        "target_sha256": digest({}),
        "expected_subject": "TEST-operator",
    }
    holder = Installer(history, header)
    try:
        result = command(tmp_path, receipt, "none")
        assert result.returncode == 1
        assert json.loads(result.stdout)["error"] == "BlockingIOError"
        assert json.loads((tmp_path / "API-state.json").read_bytes())["posts"] == 0
    finally:
        holder.close()
