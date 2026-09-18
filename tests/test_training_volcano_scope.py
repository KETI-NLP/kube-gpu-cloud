import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.volcano_rbac import render_scope

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import training_volcano_scope as scope  # noqa: E402


@pytest.mark.parametrize("tag", ["", "../outside", "01234567890", "ABCDEF0123", "0" * 9])
def test_reject_scope_name_injection(tag):
    with pytest.raises(ValueError):
        scope.manifests(tag)


@pytest.mark.parametrize("namespace,queue", [("default", "q"), ("gpu-platform-dev-p-x", "../q")])
def test_rbac_scope_validation(namespace, queue):
    with pytest.raises(ProtocolError):
        render_scope(namespace, queue)


def test_bootstrap_is_bounded_and_reproducible():
    bodies = scope.manifests("0123456789")
    assert len(bodies) == 15
    assert scope.manifest_hash(bodies) == scope.manifest_hash(scope.manifests("0123456789"))
    assert [b["kind"] for b in bodies[:4]] == [
        "Namespace",
        "ResourceQuota",
        "LimitRange",
        "NetworkPolicy",
    ]
    ns = bodies[0]["metadata"]["name"]
    assert {
        s["namespace"] for b in bodies if b["kind"].endswith("Binding") for s in b["subjects"]
    } == {ns}
    assert {s["name"] for b in bodies if b["kind"].endswith("Binding") for s in b["subjects"]} == {
        "agent-execution"
    }
    for body in bodies:
        assert scope.collection(body).startswith("/api")
        assert body["metadata"].get("namespace", ns) == ns
        for rule in body.get("rules", []):
            assert "*" not in str(rule)
            assert "secrets" not in rule["resources"]
            if "queues" in rule["resources"]:
                assert rule["verbs"] == ["get"] and rule["resourceNames"] == [
                    "gp-voltrain-0123456789"
                ]


def grants(bodies, attrs):
    for body in bodies:
        if body["kind"] not in {"Role", "ClusterRole"}:
            continue
        if body["kind"] == "Role" and body["metadata"]["namespace"] != attrs.get("namespace"):
            continue
        resource = attrs["resource"] + (
            "/" + attrs["subresource"] if "subresource" in attrs else ""
        )
        for rule in body["rules"]:
            if (
                attrs["verb"] in rule["verbs"]
                and attrs["group"] in rule["apiGroups"]
                and resource in rule["resources"]
                and ("resourceNames" not in rule or attrs.get("name") in rule["resourceNames"])
            ):
                return True
    return False


@pytest.mark.parametrize(
    "case",
    scope.permission_cases("gpu-platform-dev-p-voltrain-0123456789", "gp-voltrain-0123456789"),
)
def test_scope_policy_matrix(case):
    assert grants(scope.manifests("0123456789"), case["attributes"]) is case["expected_allowed"]


def test_cleanup_keeps_unknown_job_evidence():
    trial = object.__new__(scope.TrainingScope)
    trial.namespace = "gpu-platform-dev-p-test"
    trial.record = {
        "created": [{"kind": "Namespace", "path": "/api/v1/namespaces/test", "uid": "known"}]
    }
    trial.admin = SimpleNamespace(
        get=lambda path: SimpleNamespace(
            status_code=200, json=lambda: {"items": [{"metadata": {"uid": "unknown-job"}}]}
        )
    )
    with pytest.raises(ValueError, match="Job/Pod evidence"):
        trial.cleanup()


def test_collision_blocks_all_creates(tmp_path):
    trial = object.__new__(scope.TrainingScope)
    trial.here = tmp_path
    trial.bodies = scope.manifests("0123456789")
    trial.admin = SimpleNamespace(get=lambda path: SimpleNamespace(status_code=200))
    with pytest.raises(ValueError, match="existing or unreadable"):
        trial.prepare()


def test_fresh_cli_rejects_existing_scope_before_credentials(tmp_path, monkeypatch):
    import validate_volcano_agent_live as live

    directory = tmp_path / "trial"
    base = ["live", "plan", "--directory", str(directory), "--tag", "0123456789"]
    monkeypatch.setattr(sys, "argv", base)
    live.main()
    (directory / "scope.json").write_text("retained evidence")
    monkeypatch.setattr(
        sys,
        "argv",
        ["live", "permissions", *base[2:], "--kubeconfig", "unused", "--stack-record", "unused"],
    )
    monkeypatch.setattr(live, "TrainingScope", lambda *args: pytest.fail("credentials accessed"))
    with pytest.raises(ValueError, match="fresh scope"):
        live.main()
    assert (directory / "scope.json").read_text() == "retained evidence"


def test_failed_resume_identity_check_never_overwrites_or_cleans_scope(tmp_path, monkeypatch):
    import validate_volcano_agent_live as live

    directory = tmp_path / "trial"
    base = ["live", "plan", "--directory", str(directory), "--tag", "0123456789"]
    monkeypatch.setattr(sys, "argv", base)
    live.main()
    retained = directory / "scope.json"
    retained.write_text("retained evidence")

    def restore():
        raise ValueError("retained identity changed")

    fake = SimpleNamespace(
        restore=restore,
        admin=SimpleNamespace(close=lambda: None),
        save=lambda: pytest.fail("overwrote evidence"),
        cleanup=lambda: pytest.fail("deleted retained scope"),
    )
    monkeypatch.setattr(live, "TrainingScope", lambda *args: fake)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "live",
            "resume-cancel",
            *base[2:],
            "--retry-key",
            "repair",
            "--kubeconfig",
            "unused",
            "--stack-record",
            "unused",
        ],
    )
    with pytest.raises(ValueError, match="retained identity changed"):
        live.main()
    assert retained.read_text() == "retained evidence"
