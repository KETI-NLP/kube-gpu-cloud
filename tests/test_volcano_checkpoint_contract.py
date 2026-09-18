"""Offline compiler/capability/storage-dispatch invariants for Volcano template3."""

# ruff: noqa: F811
import json
from uuid import uuid4

import pytest
from gpu_platform_agent.checkpoint_jobs import binding
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.ddp_jobs import DdpConfig
from gpu_platform_agent.journal import ProtocolError, digest, initialize
from gpu_platform_agent.training_volcano import compile_plan
from gpu_platform_agent.volcano_jobs import VolcanoConfig, VolcanoJobs
from gpu_platform_sdk.checkpoint_v1 import FORMAT
from test_checkpoints import StorageAPI
from test_cpu_jobs import cpu  # noqa: F401
from test_ddp_jobs import DDP, ddp, ddp_cmd  # noqa: F401
from test_training_volcano import setup  # noqa: F401
from test_volcano_jobs import VolcanoAPI, posts


def storage():
    return {
        "profile": "rank-pvc-v1",
        "ranks": [
            {
                "claim_name": f"cp-{i}",
                "claim_uid": str(uuid4()),
                "volume_name": f"pv-{i}",
                "volume_uid": str(uuid4()),
            }
            for i in (0, 1)
        ],
    }


def context(cfg, mode):
    return {
        "mode": mode,
        **(
            {
                "restore": {
                    "format": FORMAT,
                    "source_attempt": str(uuid4()),
                    "binding_digest": binding(cfg),
                    "step": 2,
                    "world_size": 2,
                    "shards": [
                        {
                            "rank": i,
                            "pod_uid": str(uuid4()),
                            "file": f"rank-{i}.bin",
                            "size": 123,
                            "sha256": str(i + 1) * 64,
                        }
                        for i in (0, 1)
                    ],
                }
            }
            if mode == "restore"
            else {}
        ),
    }


@pytest.mark.parametrize("mode", ["baseline", "save", "restore"])
def test_offline_profile_roundtrip_is_byte_stable(setup, mode):
    old, queue, attempt = setup
    cfg = DdpConfig({**old.values, "checkpoint_storage": storage()})
    cp = context(cfg, mode)
    first = compile_plan(cfg, attempt, queue, checkpoint=cp)
    again = compile_plan(cfg, attempt, queue, checkpoint=json.loads(json.dumps(cp, sort_keys=True)))
    assert first.raw == again.raw
    assert first.body["profile"] == "ddp-volcano-checkpoint-plan-v1"
    assert first.body["service"]["spec"]["type"] == "ClusterIP"
    for job in first.body["jobs"]:
        assert job["spec"]["activeDeadlineSeconds"] == 60
        pod = job["spec"]["template"]["spec"]
        assert pod["schedulerName"] == "volcano"
        assert bool(pod["volumes"][-1]["persistentVolumeClaim"].get("readOnly")) == (
            mode == "restore"
        )
        compile(pod["containers"][0]["command"][-1], "checkpoint", "exec")
    with pytest.raises(ProtocolError):
        compile_plan(cfg, attempt, queue, checkpoint=cp, fault_probe_profile="gpu-ready-delay-v1")


@pytest.mark.parametrize(
    "backend", ["local-simulated", "kubernetes-ddp-experimental", "kubernetes-gpu-experimental"]
)
def test_checkpoint_opt_in_is_runtime_specific(tmp_path, backend):
    with pytest.raises(ProtocolError):
        initialize(tmp_path / "bad", backend, volcano_checkpoint_profile="rank-pvc-report-v1")
    assert not (tmp_path / "bad").exists()


@pytest.fixture
def prepared(ddp):
    old, _, cfg, now, _, _ = ddp
    config = VolcanoConfig(
        {
            **cfg.values,
            "checkpoint_storage": storage(),
            "volcano_queue": {"name": "training", "uid": str(uuid4())},
        }
    )
    directory = old.parent / "volcano-cp"
    identity = initialize(
        directory, VolcanoJobs.runtime, volcano_checkpoint_profile="rank-pvc-report-v1"
    )
    base = VolcanoAPI(config, now[0])
    api = StorageAPI(base, config)
    return directory, identity, config, now, api, VolcanoJobs(api, config)


def start(v, journal, attempt):
    journal.apply(ddp_cmd(v, attempt))
    grant = ddp_cmd(v, attempt, "Authorize")
    grant["body"]["payload"].update(
        volcano_checkpoint_profile="rank-pvc-report-v1",
        report_profile="pod-log-v2",
        rendezvous_profile="cluster-ip-v1",
        checkpoint={"mode": "save"},
    )
    grant["body_hash"] = digest(grant["body"])
    return journal.apply(grant)


@pytest.mark.parametrize("fault", ["changed-pvc", "deleting-pv", "expired-during-storage-read"])
def test_storage_rechecked_between_root_and_children(prepared, fault):
    directory, _, cfg, now, api, backend = prepared

    def change():
        if fault == "changed-pvc":
            key = next(k for k in api.objects if "persistentvolumeclaims" in k)
            api.objects[key]["metadata"]["uid"] = str(uuid4())
        elif fault == "deleting-pv":
            key = next(k for k in api.objects if "persistentvolumes" in k)
            api.objects[key]["metadata"]["deletionTimestamp"] = "now"
        else:
            # The next storage read consumes the remainder of the original start window.
            old = api.request

            def slow(method, path, body=None, *, patch=False):
                result = old(method, path, body, patch=patch)
                if "persistentvolumeclaims" in path:
                    now[0] += 31000
                return result

            api.request = slow

    api.api.after_group = change
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        with pytest.raises(ProtocolError):
            start(prepared, journal, str(uuid4()))
    assert len(posts(api.api, "/podgroups")) == 1
    assert not posts(api.api, "/jobs") and not posts(api.api, "/services")


@pytest.mark.parametrize(
    "missing", ["volcano_checkpoint_profile", "checkpoint", "reporting", "rendezvous_profile"]
)
def test_partial_checkpoint_grants_rejected_without_effect(prepared, missing):
    args = {
        "volcano_checkpoint_profile": "rank-pvc-report-v1",
        "checkpoint": {"mode": "save"},
        "reporting": "pod-log-v2",
        "rendezvous_profile": "cluster-ip-v1",
    }
    args.pop(missing)
    with pytest.raises(ProtocolError):
        prepared[-1].manifest(str(uuid4()), DDP, 60, **args)
    assert not posts(prepared[4].api, "/jobs")
