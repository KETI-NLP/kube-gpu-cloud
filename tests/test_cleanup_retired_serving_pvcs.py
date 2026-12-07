"""Unit tests for retired serving cache PVC cleanup and dynamic installer API egress."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

import yaml

from scripts.cleanup_retired_serving_pvcs import parse_cache_pvc, select_reclaimable_pvcs

REPO = Path(__file__).resolve().parents[1]


def test_parse_cache_pvc_accepts_only_exact_archive_and_prep_names():
    dep_id = str(uuid4())
    assert parse_cache_pvc(f"gp-node-archives-{dep_id}-e5668526") == (
        "archives",
        dep_id,
        "e5668526",
    )
    assert parse_cache_pvc(f"gp-node-prep-{dep_id}-a64457c9") == ("prep", dep_id, "a64457c9")
    assert parse_cache_pvc("postgres-data-0") is None
    assert parse_cache_pvc(f"gp-node-other-{dep_id}-e5668526") is None
    assert parse_cache_pvc("gp-node-prep-not-a-uuid-e5668526") is None


def test_select_reclaimable_pvcs_guards_mounted_active_lws_and_unsettled():
    settled_dep = str(uuid4())
    unknown_dep = str(uuid4())
    live_lws_dep = str(uuid4())
    mounted_dep = str(uuid4())

    pvcs = [
        {"metadata": {"name": f"gp-node-archives-{settled_dep}-e5668526", "uid": "u1"}},
        {"metadata": {"name": f"gp-node-prep-{settled_dep}-a64457c9", "uid": "u2"}},
        {"metadata": {"name": f"gp-node-archives-{unknown_dep}-e5668526", "uid": "u3"}},
        {"metadata": {"name": f"gp-node-prep-{live_lws_dep}-a64457c9", "uid": "u4"}},
        {"metadata": {"name": f"gp-node-archives-{mounted_dep}-e5668526", "uid": "u5"}},
        {"metadata": {"name": "unrelated-data-pvc", "uid": "u6"}},
    ]
    pods = [
        {
            "spec": {
                "volumes": [
                    {
                        "name": "cache",
                        "persistentVolumeClaim": {
                            "claimName": f"gp-node-archives-{mounted_dep}-e5668526"
                        },
                    }
                ]
            }
        }
    ]
    lws = [{"metadata": {"labels": {"gpu-platform.dev/deployment-id": live_lws_dep}}}]
    states = {
        settled_dep: "Settled",
        unknown_dep: "Unknown",
        live_lws_dep: "Settled",
        mounted_dep: "Settled",
    }

    reclaimable, skipped = select_reclaimable_pvcs(pvcs, pods, lws, states)
    assert [item["pvc"] for item in reclaimable] == [
        f"gp-node-archives-{settled_dep}-e5668526",
        f"gp-node-prep-{settled_dep}-a64457c9",
    ]
    reasons = {item["pvc"]: item["reason"] for item in skipped}
    assert reasons == {
        f"gp-node-archives-{unknown_dep}-e5668526": "DeploymentNotTerminal:Unknown",
        f"gp-node-prep-{live_lws_dep}-a64457c9": "ActiveLeaderWorkerSet",
        f"gp-node-archives-{mounted_dep}-e5668526": "MountedByPod",
    }


def test_installer_network_renders_dynamic_api_endpoints_without_hardcoded_ip(tmp_path):
    helm = shutil.which("helm")
    if helm is None:
        candidate = (
            REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
        )
        helm = str(candidate) if candidate.exists() else None
    if helm is None:
        return
    values = tmp_path / "values.yaml"
    values.write_text(
        yaml.safe_dump(
            {
                "installerAccess": {
                    "requestUID": "req-dynamic-01",
                    "requestName": "gp-s1-req-dynamic-01",
                    "releaseSources": {
                        "node-a": "11111111-2222-3333-4444-555555555555",
                        "node-b": "66666666-7777-8888-9999-aaaaaaaaaaaa",
                    },
                    "apiEndpoints": [
                        {"ip": "10.99.42.7", "port": 6443},
                        {"ip": "fd00::12", "port": 6443},
                    ],
                }
            }
        )
    )
    chart = tmp_path / "chart"
    (chart / "templates").mkdir(parents=True)
    shutil.copyfile(REPO / "deploy/runtime-observer-installer/Chart.yaml", chart / "Chart.yaml")
    shutil.copyfile(
        REPO / "deploy/runtime-observer-installer/templates/installer-network.yaml",
        chart / "templates/installer-network.yaml",
    )
    rendered = subprocess.check_output(
        [
            helm,
            "template",
            "gp-meter-test",
            str(chart),
            "-f",
            str(values),
        ],
        text=True,
    )
    docs = [doc for doc in yaml.safe_load_all(rendered) if doc]
    assert len(docs) == 2
    for doc in docs:
        assert doc["kind"] == "NetworkPolicy"
        assert doc["spec"]["egress"] == [
            {
                "to": [{"ipBlock": {"cidr": "10.99.42.7/32"}}],
                "ports": [{"port": 6443, "protocol": "TCP"}],
            },
            {
                "to": [{"ipBlock": {"cidr": "fd00::12/128"}}],
                "ports": [{"port": 6443, "protocol": "TCP"}],
            },
        ]
