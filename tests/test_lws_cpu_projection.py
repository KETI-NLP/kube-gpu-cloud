"""API quantity correspondence only; no real allocation/fence or accounting."""

import copy

import pytest
from gpu_platform.adapters.lws_runtime import projected, projected_lws, projected_resources


def manifest(cpu="1000m"):
    return {
        "metadata": {"annotations": {"original-hash": "unchanged"}},
        "spec": {
            "leaderWorkerTemplate": {
                role: {
                    "spec": {
                        "containers": [
                            {
                                "name": "engine",
                                "command": ["program", "1000m"],
                                "resources": {
                                    field: {"cpu": cpu, "memory": "1024", "nvidia.com/gpu": "1"}
                                    for field in ("requests", "limits")
                                },
                            }
                        ],
                        "hostPID": False,
                    }
                }
                for role in ("leaderTemplate", "workerTemplate")
            }
        },
    }


@pytest.mark.parametrize("cpu", ["1", "1.0", "1e0", "1000m"])
def test_equal_CPU_serialization_keeps_manifest_hash_and_both_inputs_immutable(cpu):
    expected = manifest()
    actual = copy.deepcopy(expected)
    for role in ("leaderTemplate", "workerTemplate"):
        for field in ("requests", "limits"):
            actual["spec"]["leaderWorkerTemplate"][role]["spec"]["containers"][0]["resources"][
                field
            ]["cpu"] = cpu
    before = copy.deepcopy((expected, actual))
    assert projected_lws(expected, actual)
    assert (expected, actual) == before
    assert projected(expected, actual) is (cpu == "1000m")  # Generic strings stay exact.


@pytest.mark.parametrize(
    "cpu",
    [
        "999m",
        "1001m",
        "1.0000000000000000000000000001",
        "0.9999999999999999999999999999",
        "2",
        "NaN",
        "Infinity",
        "1e99",
        "-1",
        "",
        "x",
        True,
        1,
        None,
    ],
)
@pytest.mark.parametrize("field", ["requests", "limits"])
def test_changed_or_invalid_cpu_remains_rejected(cpu, field):
    expected = manifest()
    actual = copy.deepcopy(expected)
    actual["spec"]["leaderWorkerTemplate"]["workerTemplate"]["spec"]["containers"][0]["resources"][
        field
    ]["cpu"] = cpu
    assert not projected_lws(expected, actual)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-cpu",
        "missing-role",
        "sidecar",
        "memory",
        "GPU",
        "command",
        "hostPID",
        "hash",
        "CPU-list",
    ],
)
def test_quantity_equivalence_does_not_relax_other_manifest_contracts(fault):
    expected = manifest()
    actual = copy.deepcopy(expected)
    spec = actual["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"]
    engine = spec["containers"][0]
    if fault == "missing-cpu":
        engine["resources"]["requests"].pop("cpu")
    elif fault == "missing-role":
        actual["spec"]["leaderWorkerTemplate"].pop("workerTemplate")
    elif fault == "sidecar":
        spec["containers"].append(copy.deepcopy(engine))
    elif fault in {"memory", "GPU"}:
        engine["resources"]["requests"]["memory" if fault == "memory" else "nvidia.com/gpu"] = "2"
    elif fault == "command":
        engine["command"][1] = "1"  # A resource spelling rule is NOT command equivalence.
    elif fault == "hostPID":
        spec["hostPID"] = True
    elif fault == "hash":
        actual["metadata"]["annotations"]["original-hash"] = "different"
    else:
        engine["resources"]["limits"]["cpu"] = ["1"]
    assert not projected_lws(expected, actual)


def test_explicit_engine_resources_context_only_normalizes_cpu():
    wanted = dict(requests=dict(cpu="1000m", memory="1024"), limits=dict(cpu="1000m"))
    actual = copy.deepcopy(wanted)
    actual["requests"]["cpu"] = actual["limits"]["cpu"] = "1"
    assert projected_resources(wanted, actual) and not projected(wanted, actual)
    actual["requests"]["memory"] = "1Ki"
    assert not projected_resources(wanted, actual)  # CPU-only verified correction.
