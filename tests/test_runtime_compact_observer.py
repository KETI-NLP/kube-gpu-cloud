import hashlib
from decimal import Decimal
from uuid import uuid4

import pytest
from test_nri_node_scoped_identity import pair
from test_nri_s1_live_session_lifecycle import create_to_stage, observe_stage, stage_terminal

from scripts.runtime_compact_observer import compact_plan, helm_session_values
from scripts.runtime_support_capacity import pod_usage


def test_two_compact_observers_fit_quota_and_partition_private_mounts(tmp_path):
    ca = tmp_path / "ca"
    ca.write_bytes(b"TEST-CA")
    ca.chmod(0o600)
    token = tmp_path / "token"
    token.write_bytes(b"TEST-source-only")
    token.chmod(0o600)
    destination = dict(
        namespace="api",
        namespace_uid=str(uuid4()),
        api_selector={"app.kubernetes.io/component": "api"},
        ca_file=ca,
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        token_file=token,
    )
    rows = pair(tmp_path)
    seen = set()
    try:
        for _, options, _, _, journal, api, _ in rows:
            objects = compact_plan(options, destination)
            pod = objects[-1]
            assert sum(o["kind"] == "Pod" for o in objects) == 1
            assert [o for o in objects if o["kind"] == "Job"] == [journal.plan[-2]]
            assert objects[:6] == journal.plan[:6]
            assert not seen.intersection((o["kind"], o["metadata"]["name"]) for o in objects)
            seen.update((o["kind"], o["metadata"]["name"]) for o in objects)
            spec = pod["spec"]
            observer, publisher = spec["containers"]
            assert spec["restartPolicy"] == "Never" and not spec["automountServiceAccountToken"]
            assert publisher["volumeMounts"] == [
                dict(name="private", mountPath="/private", readOnly=True),
                dict(name="journal", mountPath="/outbox", subPath="outbox"),
            ]
            assert not {"input", "private"}.intersection(
                m["name"] for m in observer["volumeMounts"]
            )
            assert "--drain-terminal" in publisher["command"]
            assert pod_usage(spec)["limits.cpu"] == Decimal(1)
            assert pod_usage(spec)["limits.memory"] == 768 * 1024**2
            create_to_stage(api, journal)
            with pytest.raises(ValueError, match="CompactStageIncomplete"):
                helm_session_values(journal, objects)
            original = stage_terminal(api, journal)
            assert observe_stage(api, journal)["stage_accepted"]
            values = helm_session_values(journal, objects)
            assert values["stage"]["podUID"] == original["metadata"]["uid"]
            assert values["session"] == pod
    finally:
        for row in rows:
            row[4].close()


def test_capacity_reserves_collector_and_rejects_resident_prep():
    import copy

    from test_runtime_support_capacity import resources

    from scripts.runtime_compact_observer import assess_capacity

    pods = {
        n: dict(
            nodeName=n,
            restartPolicy="Never",
            containers=[dict(name="report", resources=resources(limit_memory="896Mi"))],
        )
        for n in ("spark", "worker")
    }
    collect = dict(
        containers=[dict(name="export", resources=resources("10m", "32Mi", "250m", "128Mi"))]
    )
    hard = {
        "pods": "7",
        "limits.cpu": "5250m",
        "limits.memory": "3584Mi",
        "requests.cpu": "1",
        "requests.memory": "1Gi",
    }
    used = {
        "pods": "4",
        "limits.cpu": "2800m",
        "limits.memory": "1216Mi",
        "requests.cpu": "140m",
        "requests.memory": "256Mi",
    }
    quota = dict(
        apiVersion="v1",
        kind="ResourceQuota",
        metadata={},
        spec=dict(hard=hard),
        status=dict(hard=hard.copy(), used=used),
    )
    result = assess_capacity(pods, collect, quota)
    assert (
        result["fits"]
        and result["required"]["pods"] == "7"
        and result["required"]["limits.cpu"] == "5.05"
    )
    full = copy.deepcopy(quota)
    full["status"]["used"]["pods"] = "5"
    assert assess_capacity(pods, collect, full)["exceeded"] == ["pods"]
    pods["spark"]["containers"][0]["env"] = [dict(name="GP_RETAIN_PREPARATION", value="1")]
    with pytest.raises(ValueError, match="TerminalPreparationRequired"):
        assess_capacity(pods, collect, quota)
