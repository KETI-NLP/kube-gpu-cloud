"""Two existing GET-only policies on durable storage; TEST owner/cluster + fresh PG."""

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from test_infrastructure_read_scope import catalog_env as catalog_env  # noqa: F401
from test_infrastructure_read_scope import member_env as member_env  # noqa: F401
from test_infrastructure_read_scope import ready as ready  # noqa: F401
from test_infrastructure_read_scope import values
from test_scope_worker_access import scope_snapshot

from scripts import cleanup_release_pilot_route_rbac as route
from scripts import render_release_pilot_route_rbac as renderer
from scripts import serving_catalog_scope_access as access


def bundle_args(parent):
    args = values(parent)
    args.output_directory = str(parent / "bundle")
    args.runtime_class = "gpu-platform-scoped=" + str(uuid4())
    args.executor_read_bundle = True
    return args


def files(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_two_existing_reconstructible_GET_policies_exact_identity_and_no_new_authority(tmp_path):
    args = bundle_args(tmp_path)
    original = copy.deepcopy(vars(args))
    result = renderer.render(args)
    root = Path(args.output_directory)
    assert vars(args) == original and result["objects"] == 8
    assert result["actual_apply_performed"] is False
    assert result["current_authorization_verified"] is False
    assert result["execution_or_release_or_accounting_authority"] is False
    assert (
        result["receipt_sha256"]
        == hashlib.sha256((root / "executor-read-plans.json").read_bytes()).hexdigest()
    )
    assert [p["contract"].rsplit("/", 1)[1] for p in result["plans"]] == ["v3", "v4"]
    for pin in result["plans"]:
        child = root / pin["directory"]
        assert (
            hashlib.sha256((child / "receipt.json").read_bytes()).hexdigest()
            == pin["receipt_sha256"]
        )
        target, bodies = route._rendered(child)  # Existing downstream canonical verifier.
        assert target["manifest_sha256"] == pin["manifest_sha256"]
        assert len(bodies) == 4 and target["member_graph_only"]
        assert target["execution_namespace_uid"] == args.execution_namespace_uid
        assert target["route_service_account_uid"] == args.route_service_account_uid
        for body in bodies:
            for rule in body.get("rules", []):
                assert rule["verbs"] == ["get"]
                if rule["resources"] == ["statefulsets"]:
                    assert body["kind"] == "Role"
                    assert body["metadata"]["namespace"] == args.execution_namespace
                    assert rule == dict(
                        apiGroups=["apps"], resources=["statefulsets"], verbs=["get"]
                    )
                else:
                    assert rule["resourceNames"]
                assert not set(rule["resources"]) & {"secrets", "pods/exec", "leaderworkersets"}
            for subject in body.get("subjects", []):
                assert subject == dict(
                    kind="ServiceAccount",
                    name="agent-execution",
                    namespace=args.execution_namespace,
                )
    assert root.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in root.rglob("*.json"))


def test_both_plans_use_one_input_snapshot_even_if_caller_mutates_between_children(
    tmp_path, monkeypatch
):
    args = bundle_args(tmp_path)
    account = args.route_service_account_uid
    original = renderer._member_reads

    def render(values):
        result = original(values)
        args.route_service_account_uid = str(uuid4())
        return result

    monkeypatch.setattr(renderer, "_member_reads", render)
    result = renderer.render(args)
    assert result["service_account_uid"] == account
    for part in ("members", "infrastructure"):
        target = json.loads((Path(args.output_directory) / part / "receipt.json").read_bytes())
        assert target["route_service_account_uid"] == account


@pytest.mark.parametrize(
    "fault",
    [
        "flag",
        "member",
        "runtime-missing",
        "infrastructure-missing",
        "account",
        "namespace",
        "budget",
        "node",
        "wildcard",
        "foreign-pod",
    ],
)
def test_invalid_or_privilege_expanding_input_never_gets_a_complete_bundle(tmp_path, fault):
    args = bundle_args(tmp_path)
    if fault == "flag":
        args.executor_read_bundle = 1
    elif fault == "member":
        args.member_graph_only = False
    elif fault == "runtime-missing":
        args.runtime_class = None
    elif fault == "infrastructure-missing":
        args.infrastructure_namespace = None
    elif fault == "account":
        args.route_service_account = "other"
    elif fault == "namespace":
        args.product_namespace_uid = str(uuid4())
    elif fault == "budget":
        args.resource_budget_reads = True
    elif fault == "node":
        args.node = ["node=" + str(uuid4())]
    elif fault == "wildcard":
        args.infrastructure_pod = ["gpu-operator/*=" + str(uuid4())]
    else:
        args.infrastructure_pod = ["foreign/pod=" + str(uuid4())]
    with pytest.raises(ValueError):
        renderer.render(args)
    assert not (Path(args.output_directory) / "executor-read-plans.json").exists()


@pytest.mark.parametrize("fault", ["second-child", "marker-write", "directory-fsync"])
def test_partial_failure_preserves_originals_and_forbids_retry_in_same_directory(
    tmp_path, monkeypatch, fault
):
    args = bundle_args(tmp_path)
    member = renderer._member_reads
    write = renderer.write_new
    sync = renderer.os.fsync
    calls = []

    def render(values):
        calls.append(True)
        if fault == "second-child" and len(calls) == 2:
            raise OSError("TEST second failure")
        return member(values)

    def save(path, raw):
        if fault == "marker-write" and path.name == "executor-read-plans.json":
            raise OSError("TEST no marker")
        return write(path, raw)

    def fsync(fd):
        # Root final sync only, after original complete-marker bytes exist.
        if (
            fault == "directory-fsync"
            and (Path(args.output_directory) / "executor-read-plans.json").exists()
        ):
            raise OSError("TEST uncertain fsync")
        return sync(fd)

    monkeypatch.setattr(renderer, "_member_reads", render)
    monkeypatch.setattr(renderer, "write_new", save)
    monkeypatch.setattr(renderer.os, "fsync", fsync)
    with pytest.raises(OSError):
        renderer.render(args)
    originals = files(Path(args.output_directory))
    assert originals
    with pytest.raises(FileExistsError):
        renderer.render(args)
    assert files(Path(args.output_directory)) == originals
    # A marker left after fsync failure is NOT success/installation authority.
    if fault != "directory-fsync":
        assert "executor-read-plans.json" not in originals


def test_concurrent_render_has_one_original_winner_and_no_adoption(tmp_path):
    args = bundle_args(tmp_path)

    def run():
        try:
            return renderer.render(args)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert sum(r is not None for r in results) == 1
    assert len(files(Path(args.output_directory))) == 7


def test_non_tmp_durable_parent_and_original_downstream_verifier():
    with tempfile.TemporaryDirectory(
        prefix=".executor-read-test-", dir=Path(__file__).resolve().parents[1]
    ) as directory:
        root = Path(directory)
        assert not root.is_relative_to("/tmp")
        args = bundle_args(root)
        renderer.render(args)
        for part in ("members", "infrastructure"):
            assert len(route._rendered(Path(args.output_directory) / part)[1]) == 4


@pytest.mark.parametrize("fault", ["public-parent", "symlink-parent", "relative", "dotdot"])
def test_durable_output_rejects_nonprivate_or_noncanonical_parent_without_repair(tmp_path, fault):
    args = bundle_args(tmp_path)
    if fault == "public-parent":
        tmp_path.chmod(0o755)
    elif fault == "symlink-parent":
        alias = tmp_path / "alias"
        alias.symlink_to(tmp_path, target_is_directory=True)
        args.output_directory = str(alias / "bundle")
    elif fault == "relative":
        args.output_directory = "TEST-relative-bundle"
    else:
        args.output_directory = str(tmp_path / ".." / tmp_path.name / "bundle")
    with pytest.raises(ValueError):
        renderer.render(args)
    assert not (tmp_path / "bundle").exists()


def test_official_standalone_CLI_renders_both_plans_without_cluster_or_DB(tmp_path):
    args = bundle_args(tmp_path)
    argv = [
        sys.executable,
        "-I",
        "-B",
        str(Path(renderer.__file__).resolve()),
        "--member-graph-only",
        "--executor-read-bundle",
    ]
    for key, value in vars(args).items():
        if key in {"member_graph_only", "executor_read_bundle"}:
            continue
        if value is None:
            continue
        for item in value if isinstance(value, list) else [value]:
            argv += ["--" + key.replace("_", "-"), str(item)]
    result = subprocess.run(
        argv,
        capture_output=True,
        timeout=10,
        env={**os.environ, "KUBECONFIG": "/tmp/TEST-no-cluster"},
    )
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout)["objects"] == 8


def test_two_plans_install_and_reopen_through_existing_owner_without_accounting(h, member_env):
    env = member_env
    args = copy.deepcopy(env.render_values)
    args.executor_read_bundle = True
    args.output_directory = str(env.args.directory.parent / "executor-bundle")
    infra = values(env.args.directory.parent)
    for field in ("infrastructure_namespace", "infrastructure_pod", "infrastructure_daemonset"):
        setattr(args, field, getattr(infra, field))
    renderer.render(args)
    before = scope_snapshot(h, env.ready)
    for part in ("members", "infrastructure"):
        child = Path(args.output_directory) / part
        target, _ = route._rendered(child)
        for pin in access.dependency_pins(target):
            env.runtime.objects[pin["path"]] = {"metadata": {"uid": pin["uid"]}}
        install = copy.deepcopy(env.args)
        install.route_directory = child
        install.directory = env.args.directory.parent / ("executor-install-" + part)
        assert access.prepare(install)["cluster_mutation_performed"] is False
        result = access.execute(install)
        assert result["POST"] == 4 and result["DELETE"] == 0
        assert result["execution_or_release_or_accounting_authority"] is False
        originals = files(install.directory)
        assert access.execute(install)["POST"] == 0
        assert access.verify(install)["current_authorization_verified"] is False
        assert files(install.directory) == originals
    assert scope_snapshot(h, env.ready) == before
