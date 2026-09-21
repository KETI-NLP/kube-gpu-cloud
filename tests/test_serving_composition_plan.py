"""Bootstrap Pod limits and remote programs before any real cluster acceptance."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[1]


def module():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location(
            "composition_plan", ROOT / "scripts/validate_serving_composition_live.py"
        )
        result = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result
    finally:
        sys.path.pop(0)


@pytest.mark.parametrize(
    "name,rank,cpu,memory",
    [
        ("gateway", 0, "500m", "768Mi"),
        ("frontend", 1, "50m", "128Mi"),
        ("negative", 1, "50m", "128Mi"),
    ],
)
def test_only_owned_bounded_tokenless_cpu_pods(name, rank, cpu, memory):
    m = module()
    run = m.Composition.__new__(m.Composition)
    run.args = SimpleNamespace(kubeconfig=Path("/unused/config"))
    bodies = []

    def create(path, body):
        body["metadata"]["uid"] = str(uuid4())
        body["status"] = {"phase": "Running", "podIP": "10.42.0.9"}
        bodies.append(body)
        return body

    run.create = create
    run.scope = SimpleNamespace(call=lambda *_: bodies[-1])
    pod, _ = run.pod(
        "owned",
        name,
        m.RANKS[rank],
        m.SUPERVISOR if name == "gateway" else "import time;time.sleep(890)",
    )
    s = pod["spec"]
    c = s["containers"][0]
    assert s["activeDeadlineSeconds"] == 900 and s["restartPolicy"] == "Never"
    assert s["automountServiceAccountToken"] is False and s["securityContext"]["runAsNonRoot"]
    assert c["imagePullPolicy"] == "Never" and "@sha256:" in c["image"]
    assert c["resources"]["requests"] == c["resources"]["limits"] == {"cpu": cpu, "memory": memory}
    assert c["securityContext"]["readOnlyRootFilesystem"] and c["securityContext"][
        "capabilities"
    ] == {"drop": ["ALL"]}
    assert s["volumes"] == [{"name": "tmp", "emptyDir": {"sizeLimit": "512Mi"}}]
    assert not any(s.get(k) for k in ("hostNetwork", "hostPID", "hostIPC", "initContainers"))
    assert all("secret" not in v and "hostPath" not in v for v in s["volumes"])


def test_remote_programs_compile_without_execution():
    m = module()
    from serving_composition_tools import FRONTEND

    compile(m.SUPERVISOR, "supervisor", "exec")
    compile(FRONTEND, "frontend", "exec")
    compile(m.ENGINE, "engine", "exec")
    assert (
        "proxy_headers=False"
        in (ROOT / "packages/server/src/gpu_platform/entrypoints/main.py").read_text()
    )


def test_live_credit_bootstrap_obeys_real_api_preconditions(h):
    import json

    m = module()
    run = m.Composition.__new__(m.Composition)
    run.runtime = {}
    run.policy = json.loads((ROOT / "examples/user-workloads/policy.json").read_text())
    run.policy.update(project_id=h.project, pool_id=m.POOL)

    def request(method, path, body=None, *, admin=False, revision=None, key=None, allow=(200, 201)):
        headers = {"Authorization": "Bearer " + (h.operator if admin else h.token)}
        if key is not None:
            headers["Idempotency-Key"] = key
        if revision is not None:
            headers["If-Match"] = f'"{revision}"'
        result = h.client.request(method, "/api/v1/" + path, json=body, headers=headers)
        assert result.status_code in allow, result.text
        return result.json()

    run.request = request
    run.credit_policy()
    assert len(run.runtime["policy_sha256"]) == 64


def test_only_engine_namespace_opts_into_pinned_lws_webhooks():
    m = module()
    run = m.Composition.__new__(m.Composition)
    run.ns, run.scope_id = "owned-engine", str(uuid4())
    run.create = lambda path, body: body
    for name in (run.ns, "owned-gateway", "owned-frontend"):
        labels = run.ns_create(name)["metadata"]["labels"]
        assert (labels.get("gpu-platform.dev/serving-test") == "true") == (name == run.ns)
        assert labels["pod-security.kubernetes.io/enforce"] == "restricted"
