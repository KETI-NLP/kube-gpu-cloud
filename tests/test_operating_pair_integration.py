"""Same two original S1 -> REAL local HTTP/PG settlement -> original claim CAS.

Two native owners are separate processes. GPU/root/kernel/systemd and NRI
observations remain explicit TEST fixtures, never real cluster/GPU acceptance.
No replacement history provider, central receipt, accountant or SQL mutation.
"""

# ruff: noqa: F811

import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from datetime import UTC, datetime
from multiprocessing.connection import Listener
from pathlib import Path

import httpx
import pytest
import test_serving_usage_candidate_adapter as usage_f
import test_user_serving as user_f
import test_user_serving_metering as metering_f
import test_user_serving_observations as observation_f
import uvicorn
from gpu_platform.adapters.postgres.allocation_authority import PostgresAllocationSnapshotProvider
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.release_authority import PostgresReleaseFactProvider
from gpu_platform.application.credits import public
from gpu_platform.application.serving_release_candidates import ServingReleaseCandidateAdapter
from gpu_platform.application.serving_usage_candidates import ServingUsageCandidateAdapter
from gpu_platform.transport.api import create_app
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.operational_release import BASIS
from gpu_platform_evidence.serving import sign
from test_credit_corrections import approver
from test_quota_accounting import query
from test_runtime_image import make_archive
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_release_candidate_adapter import PROFILES
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import observed  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def product_imports():
    """Pin the parent's actual product files, not a guessed source checkout."""
    result = {}
    for name in (
        "gpu_platform",
        "gpu_platform_agent",
        "gpu_platform_client",
        "gpu_platform_contracts",
        "gpu_platform_evidence",
    ):
        spec = importlib.util.find_spec(name)
        assert spec is not None and spec.origin is not None
        path = Path(spec.origin).resolve()
        result[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return result


def child_environment():
    # The isolated installed Python intentionally has no pytest dependency.
    # Inherit the SAME effective parent import order, including its explicitly
    # appended test dependency path. Do not prepend a development product root.
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        dict.fromkeys(str(Path(p or ROOT).resolve()) for p in sys.path)
    )
    return env


@pytest.mark.parametrize("inherited", ["", "TEST-wrong-inherited-path"])
def test_CPU_child_uses_parent_product_files_and_pytest_without_environment_mutation(
    monkeypatch, inherited
):
    monkeypatch.setenv("PYTHONPATH", inherited)
    before = dict(os.environ)
    env = child_environment()
    assert dict(os.environ) == before
    code = (
        "import json,pytest;from test_operating_pair_integration import product_imports;"
        "print(json.dumps(product_imports(),sort_keys=True))"
    )
    child = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=ROOT,
        env=env,
        capture_output=True,
        timeout=20,
        check=True,
    )
    assert json.loads(child.stdout) == product_imports()


def retained_json(rows):
    """Export TEST evidence without changing the canonical database bytea."""
    result = []
    for row in rows:
        raw = bytes(row["body"])
        body = json.loads(raw)
        assert canonical(body) == raw
        result.append({**row, "body": body})
    return result


class API:
    def __init__(self, h):
        self.h, self.port = h, None
        self.start()

    def start(self):
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", self.port or 0))
        self.port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}"
        usage = ServingUsageCandidateAdapter(
            PostgresAllocationSnapshotProvider(self.h.db.uow),
            frozenset({"allocation-authority-v1"}),
        )
        release = ServingReleaseCandidateAdapter(
            usage, PostgresReleaseFactProvider(self.h.db.uow), PROFILES
        )
        app = create_app(
            self.h.service,
            self.h.db.run,
            "TEST-only-pair-cursor-secret-over32bytes",
            serving_usage_candidates=usage,
            serving_release_candidates=release,
        )
        self.server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        self.thread = threading.Thread(
            target=self.server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        self.thread.start()
        for _ in range(200):
            if self.server.started:
                return
            time.sleep(0.02)
        raise AssertionError("TEST local API did not start")

    def close(self):
        self.server.should_exit = True
        self.thread.join(10)
        assert not self.thread.is_alive()

    def restart(self):
        self.close()
        self.start()

    def post(self, token, path, body, revision, key, expected=200):
        response = httpx.post(
            self.url + path,
            json=body,
            timeout=30,
            headers={
                "Authorization": "Bearer " + token,
                "If-Match": f'"{revision}"',
                "Idempotency-Key": key,
            },
        )
        assert response.status_code == expected, response.text
        return response.json()


@contextmanager
def actor(api, f, draft, rank, directory, evidence):
    context = directory / f"actor-{rank}.json"
    socket_path = directory / f"{rank}.sock"
    value = dict(
        TEST_only=True,
        product_imports=product_imports(),
        url=api.url,
        operator=api.h.operator,
        project_id=api.h.project,
        group=public(f["group"]),
        draft=draft,
        rank=rank,
        pod_uid=f["pods"][rank],
        container_id=f["body"]["ranks"][rank]["container_id"].removeprefix("containerd://"),
        socket=str(socket_path),
        return_journal=str(evidence / f"actor-{rank}-return.json"),
        final_journal=str(evidence / f"actor-{rank}-final.json"),
    )
    context.write_bytes(canonical(value))
    context.chmod(0o600)
    log_path = directory / f"actor-{rank}.log"
    with Listener(
        str(socket_path), family="AF_UNIX", authkey=b"TEST-only-operating-pair"
    ) as listener:
        listener._listener._socket.settimeout(1)  # TEST observation only; no release authority.
        env = child_environment()
        env["GPU_PLATFORM_TEST_OPERATING_ACTOR"] = str(context)
        args = [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-q",
            "--tb=long",
            "-p",
            "no:cacheprovider",
            "--basetemp",
            str(directory / f"pytest-{rank}"),
            "--junitxml",
            str(evidence / f"actor-{rank}-junit.xml"),
            str(ROOT / "tests/operating_pair_actor.py") + "::test_actor",
        ]
        with log_path.open("wb") as log:
            process = subprocess.Popen(
                args, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT
            )
            wire = None
            try:
                end = time.monotonic() + 90
                while wire is None:
                    try:
                        wire = listener.accept()
                    except TimeoutError:
                        assert process.poll() is None, log_path.read_text()[-10000:]
                        assert time.monotonic() < end, "TEST actor readiness deadline"
                assert wire.poll(90), "TEST actor readiness expired"
                ready = wire.recv()
                assert ready["ok"], ready
                transcript = [dict(operation="ready", metadata=ready["metadata"])]

                def command(operation, **kwargs):
                    wire.send(dict(operation=operation, **kwargs))
                    assert wire.poll(90), log_path.read_text()[-6000:]
                    result = wire.recv()
                    assert result["ok"], result
                    transcript.append(dict(operation=operation, **result))
                    (evidence / f"actor-{rank}-transcript.json").write_bytes(canonical(transcript))
                    return result.get("metadata")

                yield ready["metadata"], command
                command("quit")
                assert process.wait(timeout=20) == 0, log_path.read_text()[-6000:]
            except BaseException:
                if process.poll() is None:
                    process.terminate()  # Our TEST CPU actor only, never a workload release.
                    process.wait(timeout=20)
                raise AssertionError(log_path.read_text()[-10000:]) from None
            finally:
                if wire is not None:
                    wire.close()
                shutil.copyfile(log_path, evidence / f"actor-{rank}.log")


@pytest.fixture
def pair(h, tmp_path, monkeypatch, request):
    image_dir = tmp_path / "image"
    image_dir.mkdir()
    reference = "ghcr.io/example/preprocess@" + make_archive(image_dir)[1].split("@")[1]
    original_draft = user_f.draft

    def draft(h):
        value = original_draft(h)
        value["spec"]["images"][0]["reference"] = reference
        return value

    monkeypatch.setattr(user_f, "draft", draft)
    monkeypatch.setattr(metering_f, "draft", draft)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    original_registration = observation_f.registration

    def registration():
        key, registered = original_registration()
        registered["registration"]["scope"]["boot_id"] = boot
        return key, registered

    monkeypatch.setattr(observation_f, "registration", registration)
    monkeypatch.setattr(usage_f, "registration", registration)
    observed = request.getfixturevalue("observed")
    f, _ = usage_f.candidate_case(h, observed)
    monkeypatch.setattr(CreditManagement, "now", lambda _: datetime.now(UTC))
    api = API(h)
    response = h.client.get(
        f"/api/v1/serving-deployments/{f['row']['id']}/user-spec", headers=h.headers
    )
    assert response.status_code == 200, response.text
    admitted_draft = response.json()["draft"]
    evidence = tmp_path / "original-pair-evidence"
    evidence.mkdir(mode=0o700)
    try:
        with tempfile.TemporaryDirectory(prefix="gpopair-") as short, ExitStack() as stack:
            directory = Path(short)
            # Separate native owner/process per rank, both alive through final CAS.
            a0 = stack.enter_context(actor(api, f, admitted_draft, 0, directory, evidence))
            a1 = stack.enter_context(actor(api, f, admitted_draft, 1, directory, evidence))
            yield api, f, [a0, a1]
    finally:
        api.close()


def report(api, f, actors, *, previous=None):
    body = deepcopy(f["body"])
    body.update(
        sequence=2 if previous else 1,
        previous_hash=digest(previous) if previous else "0" * 64,
        observed_at=datetime.now(UTC).isoformat(),
    )
    for row, (metadata, _) in zip(body["ranks"], actors, strict=True):
        allocation = metadata["allocation"]
        for key in ("started_at", "ended_at"):
            row[key] = allocation[key]
    api.post(
        f["credential"],
        f"/api/v1/serving-deployments/{f['row']['id']}/usage-reports",
        dict(body=body, signature=sign(f["key"], "usage", body), reason="original pair usage"),
        body["sequence"] - 1,
        f"pair-report-{body['sequence']}",
    )
    return body


@pytest.mark.parametrize("mode", ["normal", "lost-replies-restart", "source-revoked"])
def test_two_original_owners_REAL_central_pin_raw_review_settlement_and_claim(
    h, pair, mode, tmp_path
):
    api, f, actors = pair
    path = f"/api/v1/serving-deployments/{f['row']['id']}"
    assert len(query(h, "SELECT * FROM control.runtime_operating_pins")) == 2
    opened = report(api, f, actors)
    actors[:] = [(command("close"), command) for _, command in actors]
    closed = report(api, f, actors, previous=opened)
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once() and group_row(h, f["row"])["state"] == "ApiAbsent"
    challenge = api.post(
        h.operator,
        path + "/settlements",
        dict(reason="original pair independent review"),
        6,
        "pair-challenge",
    )
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
    assert ledger and query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")
    actors[:] = [
        (command("return-loss" if mode == "lost-replies-restart" else "return"), command)
        for _, command in actors
    ]
    if mode == "lost-replies-restart":
        api.restart()
        actors[:] = [(command("return"), command) for _, command in actors]
    retained = query(h, "SELECT * FROM control.runtime_operating_returns ORDER BY rank")
    assert len(retained) == 2 and all(m["claimed"] for m, _ in actors)
    ranks = [deepcopy(m["release_rank"]) for m, _ in actors]
    for rank, row in enumerate(ranks):
        row["container_id"] = closed["ranks"][rank]["container_id"]
    stamp = datetime.now(UTC).isoformat()
    body = dict(
        schema_version=1,
        kind="serving-operating-release",
        basis=BASIS,
        physical_backing_verified=False,
        challenge_hash=challenge["body_hash"],
        source_id=f["release"]["id"],
        source_revision=1,
        observed_at=stamp,
        ranks=ranks,
        controller=dict(
            cluster_uid=f["binding"]["cluster_uid"],
            namespace_uid=f["binding"]["namespace_uid"],
            lws_uid=str(f["group"]["lws_uid"]),
            api_absent=True,
            checked_at=stamp,
            snapshot_sha256="a" * 64,
        ),
    )
    result = api.post(
        f["release_credential"],
        path + f"/settlements/{challenge['id']}/evidence",
        dict(
            body=body,
            signature=sign(f["release_key"], "release", body),
            reason="same original signed pair",
        ),
        1,
        "pair-attest",
    )
    assert result["state"] == "EvidenceReady"
    for _, command in actors:
        assert command("claim-rejected", settlement_id=challenge["id"])["claimed"]
    approver(h)
    if mode == "source-revoked":
        registered = actors[1][0]["release_source"]["registration"]
        api.post(
            h.operator,
            f"/api/v1/release-authority-sources/{registered['source_id']}:revoke",
            dict(project_id=h.project, reason="current source revoked"),
            1,
            "pair-revoke",
        )

    def decide(_):
        return api.post(
            h.bob,
            path + f"/settlements/{challenge['id']}:decide",
            dict(decision="Approved", reason="independent pair reviewer"),
            2,
            "pair-decide",
            expected=409 if mode == "source-revoked" else 200,
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        decisions = list(pool.map(decide, range(4)))
    if mode == "source-revoked":
        assert all(d["error"]["code"] == "ServingReleaseCandidateIneligible" for d in decisions)
        assert not query(h, "SELECT * FROM control.serving_settlement_decisions")
        assert query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")
        for _, command in actors:
            assert command("claim-rejected", settlement_id=challenge["id"])["claimed"]
    else:
        assert all(d["state"] == "Approved" for d in decisions)
        assert len(query(h, "SELECT * FROM control.serving_settlement_decisions")) == 1
        holds = query(
            h, "SELECT * FROM control.credit_holds WHERE attempt_id=%s", (f["group"]["attempt_id"],)
        )
        assert len(holds) == 1
        assert all(r["state"] == "Released" and r["finalized_microcredits"] > 0 for r in holds)
        actors[:] = [
            (
                command(
                    "claim",
                    settlement_id=challenge["id"],
                    lose_result=mode == "lost-replies-restart",
                ),
                command,
            )
            for _, command in actors
        ]
        assert all(not m["claimed"] for m, _ in actors)
        assert query(h, "SELECT * FROM control.runtime_operating_returns ORDER BY rank") == retained
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
    (tmp_path / "original-pair-evidence/central.json").write_bytes(
        canonical(
            public(
                dict(
                    TEST_only=True,
                    actual_GPU_or_cluster=False,
                    mode=mode,
                    original_attempt_id=f["group"]["attempt_id"],
                    pins=retained_json(
                        query(h, "SELECT * FROM control.runtime_operating_pins ORDER BY rank")
                    ),
                    returns=retained_json(retained),
                    decisions=query(h, "SELECT * FROM control.serving_settlement_decisions"),
                    holds=query(
                        h,
                        "SELECT * FROM control.credit_holds WHERE attempt_id=%s",
                        (f["group"]["attempt_id"],),
                    ),
                    ledger_unchanged=True,
                )
            )
        )
    )
