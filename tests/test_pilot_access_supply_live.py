"""Native-shape simulator; live preparation does not imply cluster acceptance."""

import copy
import json
from types import SimpleNamespace

import pytest
from test_pilot_access_supply import Native, private
from test_pilot_access_supply import case as case
from test_pilot_serving_access_inputs import prepared as prepared
from test_pilot_serving_access_inputs import serving_inputs as serving_inputs

from scripts import run_pilot_access_supply as supply


def inputs(case, tmp_path):
    return SimpleNamespace(
        action="prepare-live",
        target=private(tmp_path / "target.json", case.target),
        access_inputs=case.path,
        kubeconfig=case.kube,
        directory=tmp_path / "live-plan",
    )


def test_two_current_reads_same_plan_no_exported_original_secret(case, tmp_path):
    native = Native(case)
    native.readonly = True
    args = inputs(case, tmp_path)
    value = supply.run(args, runner=native)
    assert value["plan_sha256"] == case.plan["plan_sha256"]
    assert json.loads((args.directory / "plan.private.json").read_bytes()) == case.plan
    assert {p.name for p in args.directory.iterdir()} == {"plan.private.json"}
    for key in ("migration.dsn", "api.dsn", "bootstrap.json", "api.key", "cursor.secret"):
        assert case.source["data"][key] not in (args.directory / "plan.private.json").read_text()
    assert native.creates == native.replaces == 0
    assert native.source == case.source


@pytest.mark.parametrize("change", ["source", "worker", "api", "target", "access", "privilege"])
def test_drift_between_reads_publishes_nothing(case, tmp_path, change):
    args = inputs(case, tmp_path)
    native = Native(case)
    reads = 0

    def runner(argv, **kwargs):
        nonlocal reads
        if "--raw" in argv and argv[-1].endswith("/secrets/" + supply.runtime.SECRET):
            reads += 1
            if reads == 2:
                if change == "source":
                    native.source["data"]["cursor.secret"] = "VEVTVC1jaGFuZ2Vk"
                elif change in {"worker", "api"}:
                    name = supply.API if change == "api" else "gpu-platform-worker"
                    native.deployments[name]["spec"]["template"]["metadata"]["labels"]["TEST"] = (
                        "drift"
                    )
                elif change == "target":
                    private(args.target, dict(case.target, expected_subject="TEST-changed"))
                elif change == "access":
                    private(case.path, {"TEST": "invalid"})
                else:
                    native.allowed = False
        return native(argv, **kwargs)

    with pytest.raises(ValueError):
        supply.run(args, runner=runner)
    assert not args.directory.exists()
    assert native.creates == native.replaces == 0


def test_status_only_resource_versions_are_not_false_drift(case):
    native = Native(case)

    def runner(argv, **kwargs):
        for dep in native.deployments.values():
            dep["metadata"]["resourceVersion"] = str(int(dep["metadata"]["resourceVersion"]) + 1)
        native.source["metadata"]["resourceVersion"] = str(
            int(native.source["metadata"]["resourceVersion"]) + 1
        )
        return native(argv, **kwargs)

    assert supply.prepare_live(case.kube, case.target, case.path, runner=runner) == case.plan


@pytest.mark.parametrize("change", ["extra", "namespace", "image", "uid"])
def test_invalid_target_rejected_before_any_network_read(case, change):
    target = copy.deepcopy(case.target)
    target[
        {
            "extra": "unknown",
            "namespace": "namespace",
            "image": "runtime_image_id",
            "uid": "cluster_uid",
        }[change]
    ] = "TEST-invalid"

    def forbidden(*args, **kwargs):
        pytest.fail("invalid scope contacted external service")

    with pytest.raises(ValueError):
        supply.prepare_live(case.kube, target, case.path, runner=forbidden)


def test_failed_read_never_creates_output_or_reissues_request(case, tmp_path):
    args = inputs(case, tmp_path)
    calls = 0

    def runner(argv, **kwargs):
        nonlocal calls
        calls += 1
        return SimpleNamespace(returncode=1, stdout=b"TEST-sensitive", stderr=b"TEST-secret")

    with pytest.raises(ValueError):
        supply.run(args, runner=runner)
    assert calls == 1 and not args.directory.exists()


def test_existing_output_is_preserved_without_overwrite(case, tmp_path):
    args = inputs(case, tmp_path)
    args.directory.mkdir(mode=0o700)
    marker = private(args.directory / "original", b"TEST-preserve")
    with pytest.raises((ValueError, FileExistsError)):
        supply.run(args, runner=Native(case))
    assert marker.read_bytes() == b"TEST-preserve"
    assert {p.name for p in args.directory.iterdir()} == {"original"}


def test_live_prepare_CLI_requires_target_not_secret_snapshot(case, tmp_path, monkeypatch, capsys):
    args = inputs(case, tmp_path)
    native = Native(case)
    original = supply.prepare_live
    monkeypatch.setattr(
        supply,
        "prepare_live",
        lambda k, t, a, **kwargs: original(k, t, a, runner=native),
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "run_pilot_access_supply.py",
            "prepare-live",
            "--access-inputs",
            str(args.access_inputs),
            "--target",
            str(args.target),
            "--directory",
            str(args.directory),
            "--kubeconfig",
            str(args.kubeconfig),
        ],
    )
    supply.main()
    output = capsys.readouterr()
    assert not output.err
    assert json.loads(output.out)["cluster_mutation_performed"] is False
    assert native.creates == native.replaces == 0
