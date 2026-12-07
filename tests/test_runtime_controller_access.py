import base64
import hashlib
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts.runtime_controller_access import verify


@pytest.fixture
def access(tmp_path):
    uid = str(uuid4())
    request = {"deployment_id": str(uuid4()), "scope_id": str(uuid4())}
    accounts = {role: {"name": role, "uid": str(uuid4())} for role in ("management", "observer")}
    pins = {
        "secret_uid": uid,
        "request": request,
        "accounts": accounts,
        "request_uid": str(uuid4()),
        "expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
        "namespace": "control",
    }
    ca = b"fixture CA"
    config = {
        "users": [{"user": {"token": "test-management"}}],
        "clusters": [
            {
                "cluster": {
                    "server": "https://kubernetes.default.svc:443",
                    "certificate-authority-data": base64.b64encode(ca).decode(),
                }
            }
        ],
    }
    (tmp_path / "access.json").write_text(json.dumps(pins))
    (tmp_path / "management.kubeconfig").write_text(json.dumps(config))
    (tmp_path / "observer.token").write_text("test-observer")
    return tmp_path, pins, hashlib.sha256(ca).hexdigest()


@pytest.mark.parametrize(
    "failure", [None, "expired", "wrong-request", "replaced", "swapped", "same-token"]
)
def test_access_requires_current_request_and_distinct_live_subjects(access, failure):
    path, pins, digest = access
    request = pins["request"]
    if failure == "expired":
        pins["expires_at"] = datetime.now(UTC).isoformat()
        (path / "access.json").write_text(json.dumps(pins))
    if failure == "same-token":
        (path / "observer.token").write_text("test-management")
    seen = []

    def query(cmd, *, input, capture_output, timeout):
        token = json.loads(input)["users"][0]["user"]["token"]
        role = token.removeprefix("test-")
        seen.append(role)
        if "whoami" in cmd:
            role = "observer" if failure == "swapped" else role
            data = {
                "status": {
                    "userInfo": {
                        "username": "system:serviceaccount:control:" + role,
                        "uid": pins["accounts"][role]["uid"],
                    }
                }
            }
        else:
            assert "gp-s1-" + request["deployment_id"] in cmd
            data = {
                "metadata": {"uid": str(uuid4()) if failure == "replaced" else pins["request_uid"]},
                "data": {"request.json": json.dumps({} if failure == "wrong-request" else request)},
            }
        return SimpleNamespace(returncode=0, stdout=json.dumps(data).encode())

    def check():
        return verify(path, pins["secret_uid"], request, digest, kubectl="kubectl", query=query)

    if failure:
        with pytest.raises(ValueError):
            check()
        if failure in ("expired", "same-token"):
            assert not seen
    else:
        assert check() == pins["accounts"]
        assert seen == ["management", "management", "observer", "observer"]


def test_sealed_retry_never_issues_another_token():
    from scripts.issue_runtime_controller_access import issue

    now = datetime.now(UTC)
    args = SimpleNamespace(
        namespace="control",
        workload_namespace="work",
        generation=uuid4(),
        deployment=uuid4(),
        scope=uuid4(),
        request_uid=uuid4(),
        release="access",
        expires_at=now + timedelta(hours=2),
    )
    target = dict(
        deployment_id=str(args.deployment),
        scope_id=str(args.scope),
        namespace_uid=str(uuid4()),
        cluster_uid=str(uuid4()),
    )
    account_uids = {}
    issued = []
    state = {}

    def run(cmd, body=None):
        action, kind = cmd[:2]
        if kind == "serviceaccount":
            name = cmd[2]
            return {
                "metadata": {
                    "uid": account_uids.setdefault(name, str(uuid4())),
                    "namespace": "control",
                    "annotations": {"meta.helm.sh/release-name": "access"},
                }
            }
        if kind == "configmap":
            if cmd[2] == "kube-root-ca.crt":
                return {"data": {"ca.crt": "fixture"}}
            return {
                "metadata": {"uid": str(args.request_uid)},
                "data": {"request.json": json.dumps(target)},
            }
        if kind == "namespace":
            uid = target["cluster_uid" if cmd[2] == "kube-system" else "namespace_uid"]
            return {"metadata": {"uid": uid}}
        if (action, kind) == ("get", "secret"):
            return state.get("secret")
        if (action, kind) == ("create", "-f"):
            assert "data" not in body
            body["metadata"].update(uid=str(uuid4()), resourceVersion="1")
            state["secret"] = body
            return body
        if kind == "--raw":
            secret = state["secret"]
            assert body["spec"]["boundObjectRef"]["uid"] == secret["metadata"]["uid"]
            issued.append(cmd[2])
            return dict(
                body,
                status=dict(
                    token=str(uuid4()),
                    expirationTimestamp=(now + timedelta(minutes=30)).isoformat(),
                ),
            )
        assert (action, kind) == ("patch", "secret")
        assert [v["value"] for v in body[:2]] == [state["secret"]["metadata"]["uid"], "1"]
        state["secret"].update(data=body[2]["value"], immutable=True)
        return state["secret"]

    first = issue(args, run, lambda: now)
    assert first == issue(args, run, lambda: now)
    assert len(set(issued)) == len(issued) == 2
    assert set(first) == {"name", "uid", "expires_at", "accounts"}
    with pytest.raises(ValueError, match="stale"):
        issue(args, run, lambda: now + timedelta(hours=1))
    assert len(issued) == 2


def test_management_plan_preserves_execution_rows_and_rejects_changed_boot():
    from copy import deepcopy

    from scripts.prepare_runtime_management_plan import management_plan
    from scripts.runtime_s1_publication import request

    def uid():
        return str(uuid4())

    scope = {"name": "work", "uid": uid()}
    runtime = {"namespace": scope, "cluster_uid": uid(), "scope_id": uid(), "nodes": []}
    placement = {"runtime": runtime, "deployment_id": uid()}
    nodes, boots, attempts, rows = {}, {}, {}, []
    for name in ("spark", "workstation"):
        node, boot, attempt = uid(), uid(), uid()
        boots[node], attempts[node] = boot, attempt
        runtime["nodes"].append({"uid": node})
        nodes[name] = {
            "target": {"node_uid": node, "boot_id": boot},
            "attempt_id": attempt,
            "expected_subject": "starter",
            "placement": placement,
        }
        rows.append(
            {
                "name": name,
                "plan": {
                    "boot_id": boot,
                    "attempt_id": attempt,
                    "host": "192.0.2.2",
                    "prefix": "/var/lib/gpu-platform/runtime-pilot-" + "7" * 32,
                    "manifest_sha256": "1" * 64,
                },
                "expected": {
                    "node_uid": node,
                    "cluster_uid": runtime["cluster_uid"],
                    "namespace": scope["name"],
                    "namespace_uid": scope["uid"],
                    "executor_subject": "executor",
                    "attempt_id": attempt,
                    "boot_id": boot,
                },
            }
        )
    original = deepcopy(rows)
    declaration = {"rows": rows, "nodes": nodes}
    pins = {
        "request": request(placement, boots, attempts),
        "namespace": "control",
        "accounts": {"management": {"name": "reader"}},
    }
    check = management_plan(declaration, pins, "e" * 64)
    assert rows == original
    assert all(
        r["expected"]["executor_subject"] == "system:serviceaccount:control:reader"
        for r in check["nodes"]
    )
    rows[0]["expected"]["boot_id"] = uid()
    with pytest.raises(ValueError, match="ScopeMismatch"):
        management_plan(declaration, pins, "e" * 64)
