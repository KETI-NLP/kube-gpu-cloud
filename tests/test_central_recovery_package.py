import json
import re
from pathlib import Path

from scripts.package_central_recovery_chart import package


def test_group_reconciliation_ships_its_postgres_journal(tmp_path):
    baseline = tmp_path / "deployment.json"
    baseline.write_text(
        json.dumps(
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {
                    "uid": "example-uid",
                    "name": "gpu-platform-api",
                    "namespace": "pilot",
                },
                "spec": {"template": {"spec": {"containers": [{"name": "product"}]}}},
            }
        )
    )
    chart = tmp_path / "chart"
    package(baseline, chart)
    module_guard = re.search(
        r"ne \(len \$files\) (\d+)", (chart / "templates/api.yaml").read_text()
    )
    assert module_guard and int(module_guard[1]) == len(list((chart / "modules").glob("*.py")))
    entries = json.loads((chart / "dra-module-paths.json").read_bytes())
    source = Path(__file__).resolve().parents[1] / "packages/server/src"
    for path in (
        "gpu_platform/application/serving_incident_claim_cancel.py",
        "gpu_platform/application/serving_groups.py",
        "gpu_platform/adapters/postgres/serving_groups.py",
    ):
        (entry,) = [entry for entry in entries if entry["path"] == path]
        assert (chart / "modules" / entry["filename"]).read_bytes() == (source / path).read_bytes()


def test_package_strips_both_module_and_incident_review_volumes_on_current_release(tmp_path):
    current = tmp_path / "current.json"
    current.write_text(
        json.dumps(
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {
                    "uid": "example-uid",
                    "name": "gpu-platform-api",
                    "namespace": "pilot",
                    "annotations": {"meta.helm.sh/release-name": "gp-central-host-only-recovery"},
                },
                "spec": {
                    "template": {
                        "spec": {
                            "volumes": [
                                {"name": "config", "secret": {"secretName": "cfg"}},
                                {
                                    "name": "host-only-incident-verifier",
                                    "configMap": {"name": "gp-central-recovery-0123456789abcdef"},
                                },
                                {
                                    "name": "incident-review-bundles",
                                    "configMap": {"name": "gp-central-reviews-fedcba9876543210"},
                                },
                            ],
                            "containers": [
                                {
                                    "name": "product",
                                    "volumeMounts": [
                                        {"name": "config", "mountPath": "/etc/config"},
                                        {
                                            "name": "host-only-incident-verifier",
                                            "mountPath": "/usr/local/lib/python3.12/site-packages/a.py",
                                            "subPath": "a.py",
                                        },
                                        {
                                            "name": "incident-review-bundles",
                                            "mountPath": "/etc/gpu-platform/incident-review/x.json",
                                            "subPath": "x.json",
                                        },
                                    ],
                                }
                            ],
                        }
                    }
                },
            }
        )
    )
    chart = tmp_path / "chart"
    package(current, chart, current_release=True)
    baseline = json.loads((chart / "baseline.json").read_bytes())
    pod = baseline["spec"]["template"]["spec"]
    assert [v["name"] for v in pod["volumes"]] == ["config"]
    assert [m["name"] for m in pod["containers"][0]["volumeMounts"]] == ["config"]
    tpl = (chart / "templates/api.yaml").read_text()
    assert "gp-central-reviews-" in tpl and "incident-review-bundles" in tpl
