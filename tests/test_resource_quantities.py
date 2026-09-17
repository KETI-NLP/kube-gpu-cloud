from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_jobs import subset
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.quantities import quantity, same_resources
from test_cpu_jobs import cpu  # noqa: F401
from test_gpu_jobs import gpu, gpu_cmd  # noqa: F401


@pytest.mark.parametrize(
    "left,right",
    [
        ("1000m", "1"),
        ("2048Mi", "2Gi"),
        ("1Gi", "1073741824"),
        ("1e3", "1k"),
        ("1000000n", "1m"),
        ("0.5", "500m"),
    ],
)
def test_quantity_equivalence(left, right):
    assert quantity(left) == quantity(right)


@pytest.mark.parametrize("value", ["-1", "NaN", "inf", "1e999999", "1.2.3", True, 1, "1" * 81])
def test_quantity_invalid(value):
    with pytest.raises(ValueError):
        quantity(value)


def test_envelope_normalization_does_not_ignore_added_devices_or_security_fields():
    assert same_resources({"cpu": "1000m", "memory": "2048Mi"}, {"cpu": "1", "memory": "2Gi"})
    assert not same_resources({"cpu": "1000m"}, {"cpu": "1", "nvidia.com/gpu": "1"})
    assert not same_resources({"memory": "2Gi"}, {"memory": "2G"})
    assert not subset({"name": "1000m"}, {"name": "1"})
    assert not subset(
        {"securityContext": {"runAsUser": 65532}}, {"securityContext": {"runAsUser": 0}}
    )


def test_gpu_normalized_live_resource_response_and_overallocation(gpu):  # noqa: F811
    directory, _, _, now, api, backend = gpu
    attempt = uuid4()
    with CpuJournal(directory, backend, clock=lambda: now[0]) as journal:
        journal.apply(gpu_cmd(gpu, attempt))
        journal.apply(gpu_cmd(gpu, attempt, "Authorize"))
        for container in [
            api.job["spec"]["template"]["spec"]["containers"][0],
            api.pods[0]["spec"]["containers"][0],
        ]:
            for field in ("requests", "limits"):
                container["resources"][field].update(cpu="1", memory="2Gi")
        api.finish()
        now[0] += 2000
        assert journal.reconcile(str(attempt))["result"]["release_verified"]
        state = deepcopy(api.job)
        api.job["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"][
            "nvidia.com/gpu"
        ] = "2"
        # Reconcile directly to revalidate remote proof rather than replay a saved final journal.
        import json

        saved = json.loads(journal.c.execute("SELECT state FROM executions").fetchone()[0])
        with pytest.raises(ProtocolError, match="conflict"):
            backend.reconcile(saved, now[0])
        api.job = state


@pytest.mark.parametrize("hold", [-1, 1, 21, True, "20", None])
def test_smoke_hold_is_strict_and_bounded(gpu, hold):  # noqa: F811
    from gpu_platform_agent.kubernetes_http import CpuConfig

    cfg = gpu[2]
    with pytest.raises(ProtocolError):
        CpuConfig({**cfg.values, "gpu_smoke_hold_seconds": hold})


def test_smoke_hold_changes_hash_and_pins_observer_and_journal(gpu):  # noqa: F811
    from gpu_platform_agent.cpu_jobs import CpuJobs
    from gpu_platform_agent.gpu_jobs import GpuJobs
    from gpu_platform_agent.kubernetes_http import CpuConfig
    from test_gpu_jobs import GPU

    directory, _, cfg, _, api, backend = gpu
    controlled = CpuConfig({**cfg.values, "gpu_smoke_hold_seconds": 20})
    controlled_backend = GpuJobs(api, controlled)
    original = backend.manifest(str(uuid4()), GPU, 60)
    held = controlled_backend.manifest(original["metadata"]["name"][3:], GPU, 60)
    assert held["metadata"]["annotations"] != original["metadata"]["annotations"]
    assert held["spec"]["template"]["spec"]["containers"][0]["command"][-1].endswith(
        "time.sleep(20)"
    )
    assert held["spec"]["activeDeadlineSeconds"] == 60
    with pytest.raises(ProtocolError):
        CpuJobs(api, controlled)
    with CpuJournal(directory, backend):
        pass
    with pytest.raises(ProtocolError, match="configuration changed"):
        CpuJournal(directory, controlled_backend)
