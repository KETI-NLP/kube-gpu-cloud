"""Real local file/rename/link/process loss tests, never node activation."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_evidence import canonical, digest


@pytest.fixture
def env(tmp_path):
    tmp_path.chmod(0o700)
    host = tmp_path / "kubelet.conf.d"
    host.mkdir(mode=0o700)
    defaults = host / route.DEFAULT
    defaults.write_bytes(b"containerRuntimeEndpoint: unix:///original.sock\n")
    defaults.chmod(0o600)
    own = tmp_path / "operation"
    expected = route.snapshot(host)
    args = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    route.prepare(own, host, expected, "unix:///var/lib/gpu-platform/TEST/kubelet.sock", **args)
    return host, own, expected, args


def test_publish_reopen_retire_preserves_defaults_and_bytes(env):
    host, own, expected, _ = env
    stage = (own / "body").stat().st_ino
    assert route.publish(own)["published_original_inode"]
    assert (host / route.LEAF).stat().st_ino == stage
    assert json.loads((host / route.LEAF).read_bytes())["kind"] == "KubeletConfiguration"
    assert route.publish(own)["runtime_or_GPU_or_accounting_authority"] is False
    assert route.retire(own)["route_leaf_absent"]
    assert (own / "retained").stat().st_ino == stage
    assert not (host / route.LEAF).exists()
    assert route.retire(own)["original_bytes_retained"]
    assert route.snapshot(host) == expected
    assert route.verify(own)["historical_retired"]
    with pytest.raises(ValueError):
        route.publish(own)


@pytest.mark.parametrize(
    "endpoint",
    [
        "unix:///tmp/a",
        "unix:///var/lib/gpu-platform/../a",
        "unix:///var/lib/gpu-platform/a//b",
        "unix:///var/lib/gpu-platform/" + "x" * 108,
        True,
    ],
)
def test_bad_endpoint(endpoint):
    with pytest.raises(ValueError):
        route.body(endpoint)


@pytest.mark.parametrize("change", ["symlink", "mode", "bytes", "replacement", "bool_pin"])
def test_prepare_denies_changed_defaults_or_pin(env, change):
    host, own, expected, args = env
    leaf = host / route.DEFAULT
    if change == "symlink":
        leaf.rename(host / "saved")
        leaf.symlink_to(host / "saved")
    elif change == "mode":
        leaf.chmod(0o644)
    elif change == "bytes":
        leaf.write_bytes(b"changed\n")
    elif change == "replacement":
        leaf.rename(host / "saved")
        leaf.write_bytes(b"new\n")
        leaf.chmod(0o600)
    else:
        expected["directory"]["owner"] = False
    with pytest.raises((ValueError, OSError)):
        route.prepare(
            own.parent / "second", host, expected, "unix:///var/lib/gpu-platform/test.sock", **args
        )
    assert not (host / route.LEAF).exists()


def test_lost_link_reply_reopens_exact_original(env, monkeypatch):
    host, own, _, _ = env
    original = route.os.link

    def lost(*a, **kw):
        original(*a, **kw)
        raise OSError("TEST reply loss")

    monkeypatch.setattr(route.os, "link", lost)
    with pytest.raises(OSError):
        route.publish(own)
    monkeypatch.setattr(route.os, "link", original)
    assert route.publish(own)["published_original_inode"]
    assert (host / route.LEAF).stat().st_ino == (own / "body").stat().st_ino


def test_uncertain_missing_never_recreated(env, monkeypatch):
    host, own, _, _ = env

    def lost(*a, **kw):
        raise OSError("TEST before link")

    monkeypatch.setattr(route.os, "link", lost)
    with pytest.raises(OSError):
        route.publish(own)
    with pytest.raises(ValueError):
        route.publish(own)
    with pytest.raises(ValueError):
        route.retire(own)
    assert not (host / route.LEAF).exists()


def test_published_original_disappearance_denies_recreate(env):
    host, own, _, _ = env
    route.publish(own)
    (host / route.LEAF).unlink()
    with pytest.raises(ValueError):
        route.publish(own)
    assert not (host / route.LEAF).exists()


@pytest.mark.parametrize("action", [route.publish, route.retire])
def test_foreign_identical_inode_not_adopted_or_removed(env, action):
    host, own, _, _ = env
    route.publish(own)
    (host / route.LEAF).rename(host / "saved")
    foreign = host / route.LEAF
    foreign.write_bytes((own / "body").read_bytes())
    foreign.chmod(0o600)
    inode = foreign.stat().st_ino
    with pytest.raises(ValueError):
        action(own)
    assert foreign.stat().st_ino == inode


def test_rollback_survives_defaults_change_and_boot_loss(env, monkeypatch):
    host, own, _, _ = env
    route.publish(own)
    (host / route.DEFAULT).write_bytes(b"changed defaults\n")
    original = Path.read_text

    def boot(path, *a, **kw):
        return (
            str(uuid4())
            if str(path) == "/proc/sys/kernel/random/boot_id"
            else original(path, *a, **kw)
        )

    monkeypatch.setattr(Path, "read_text", boot)
    with pytest.raises(ValueError):
        route.publish(own)
    assert route.retire(own)["route_leaf_absent"]
    assert (host / route.DEFAULT).read_bytes() == b"changed defaults\n"


def test_lost_rename_reply_reopens_retained_original(env, monkeypatch):
    host, own, _, _ = env
    route.publish(own)
    original = route.move

    def lost(*a, **kw):
        original(*a, **kw)
        raise OSError("TEST reply loss")

    monkeypatch.setattr(route, "move", lost)
    with pytest.raises(OSError):
        route.retire(own)
    monkeypatch.setattr(route, "move", original)
    assert route.retire(own)["route_leaf_absent"]


@pytest.mark.parametrize("occupied", [False, True])
def test_noncooperating_replace_during_rename_preserves_foreign(env, monkeypatch, occupied):
    host, own, _, _ = env
    route.publish(own)
    original = route.move
    foreign = b"foreign route\n"
    new = b"new occupant\n"
    counter = 0

    def race(*a, **kw):
        nonlocal counter
        if counter == 0:
            counter += 1
            (host / route.LEAF).rename(host / "saved-original")
            (host / route.LEAF).write_bytes(foreign)
            (host / route.LEAF).chmod(0o600)
            original(*a, **kw)
            if occupied:
                (host / route.LEAF).write_bytes(new)
                (host / route.LEAF).chmod(0o600)
        else:
            original(*a, **kw)

    monkeypatch.setattr(route, "move", race)
    with pytest.raises(ValueError):
        route.retire(own)
    assert (host / route.LEAF).read_bytes() == (new if occupied else foreign)
    if occupied:
        assert (own / "retained").read_bytes() == foreign
    assert (host / "saved-original").read_bytes() == (own / "body").read_bytes()
    assert not (own / "retired.json").exists()


def test_concurrent_publication_one_original_inode(env):
    host, own, _, _ = env
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: route.publish(own), range(32)))
    assert all(r["published_original_inode"] for r in results)
    assert (host / route.LEAF).stat().st_ino == (own / "body").stat().st_ino


def test_different_plans_compete_without_overwrite(env):
    host, own, expected, args = env
    other = own.parent / "other"
    route.prepare(other, host, expected, "unix:///var/lib/gpu-platform/other.sock", **args)
    route.publish(own)
    with pytest.raises(ValueError):
        route.publish(other)
    assert (host / route.LEAF).stat().st_ino == (own / "body").stat().st_ino


def test_process_exit_after_link_reopens_without_republish(env):
    host, own, _, _ = env
    code = "from gpu_platform_agent import runtime_kubelet_route as r;from pathlib import Path;import os;old=r.os.link\ndef lost(*a,**kw):old(*a,**kw);os._exit(79)\nr.os.link=lost;r.publish(Path(os.environ['TEST_ROUTE_DIRECTORY']))"
    answer = subprocess.run(
        [sys.executable, "-B", "-c", code],
        env={**os.environ, "TEST_ROUTE_DIRECTORY": str(own)},
        capture_output=True,
    )
    assert answer.returncode == 79
    inode = (host / route.LEAF).stat().st_ino
    assert (
        route.publish(own)["published_original_inode"]
        and (host / route.LEAF).stat().st_ino == inode
    )


def test_verify_is_readonly_historical_without_host(env):
    host, own, _, _ = env
    route.publish(own)
    host.rename(host.parent / "gone")
    before = {p.name: p.read_bytes() for p in own.iterdir()}
    assert route.verify(own)["current_route_verified"] is False
    assert before == {p.name: p.read_bytes() for p in own.iterdir()}


def test_plan_tamper_rejects(env):
    host, own, _, _ = env
    path = own / "plan.json"
    value = json.loads(path.read_bytes())
    value["extra"] = True
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    path.write_bytes(canonical(value))
    with pytest.raises(ValueError):
        route.publish(own)
    assert not (host / route.LEAF).exists()


@pytest.mark.parametrize(
    "name", ["publish-intent.json", "published.json", "retire-intent.json", "retired.json"]
)
def test_corrupt_retained_record_denies_without_mutation(env, name):
    host, own, _, _ = env
    route.publish(own)
    if name.startswith("retir"):
        route.retire(own)
    path = own / name
    if name in {"published.json", "retired.json"}:
        value = json.loads(path.read_bytes())
        value["runtime_or_GPU_or_accounting_authority"] = (
            0  # bool/int equality is not exact custody.
        )
        path.write_bytes(canonical(value))
    else:
        path.write_bytes(b'{"plan_sha256":"TEST-foreign"}\n')
    before = {p.name: p.read_bytes() for p in own.iterdir()}
    for action in (route.publish, route.retire, route.verify):
        with pytest.raises(ValueError):
            action(own)
    assert before == {p.name: p.read_bytes() for p in own.iterdir()}


def test_retired_original_disappearance_denies_success(env):
    host, own, _, _ = env
    route.publish(own)
    route.retire(own)
    (own / "retained").rename(own / "saved-retained")
    with pytest.raises(OSError):
        route.retire(own)
    assert not (host / route.LEAF).exists()


def test_external_hardlink_without_publish_intent_not_retired(env):
    host, own, _, _ = env
    os.link(own / "body", host / route.LEAF)
    inode = (host / route.LEAF).stat().st_ino
    with pytest.raises(ValueError):
        route.retire(own)
    assert (host / route.LEAF).stat().st_ino == inode
    assert not (own / "retired.json").exists()


def test_prepared_only_retirement_has_no_host_effect(env):
    host, own, expected, _ = env
    assert route.retire(own)["original_bytes_retained"]
    assert not (own / "retained").exists()
    assert route.snapshot(host) == expected
    assert route.retire(own)["route_leaf_absent"]
    with pytest.raises(ValueError):
        route.publish(own)


def test_read_at_allows_read_induced_atime_only(env, monkeypatch):
    host, own, _, _ = env
    original = route.os.fstat
    count = 0

    def access(fd):
        nonlocal count
        fields = list(original(fd))
        fields[7] = 1000 + count
        count += 1
        return os.stat_result(fields)

    with route.opened(str(own), directory=True) as fd:
        monkeypatch.setattr(route.os, "fstat", access)
        assert route.read_at(fd, "body")[0] == (own / "body").read_bytes()


def test_process_exit_after_rename_recovers_retirement(env):
    host, own, _, _ = env
    route.publish(own)
    inode = (host / route.LEAF).stat().st_ino
    code = "from gpu_platform_agent import runtime_kubelet_route as r;from pathlib import Path;import os;old=r.move\ndef lost(*a,**kw):old(*a,**kw);os._exit(80)\nr.move=lost;r.retire(Path(os.environ['TEST_ROUTE_DIRECTORY']))"
    answer = subprocess.run(
        [sys.executable, "-B", "-c", code],
        env={**os.environ, "TEST_ROUTE_DIRECTORY": str(own)},
        capture_output=True,
    )
    assert answer.returncode == 80
    assert not (own / "retired.json").exists()
    assert route.retire(own)["route_leaf_absent"]
    assert (own / "retained").stat().st_ino == inode


@pytest.mark.parametrize("action", [route.publish, route.retire])
def test_fsync_reply_loss_reopens_original(env, monkeypatch, action):
    host, own, _, _ = env
    if action is route.retire:
        route.publish(own)
    original = route.os.fsync

    def lost(fd):
        original(fd)
        effect = (
            (host / route.LEAF).exists() if action is route.publish else (own / "retained").exists()
        )
        if effect:
            raise OSError("TEST fsync reply loss")

    monkeypatch.setattr(route.os, "fsync", lost)
    with pytest.raises(OSError):
        action(own)
    monkeypatch.setattr(route.os, "fsync", original)
    assert action(own)["runtime_or_GPU_or_accounting_authority"] is False


@pytest.mark.parametrize("replace", ["host", "operation", "host_symlink"])
def test_replaced_directory_not_adopted(env, replace):
    host, own, _, _ = env
    if replace == "operation":
        saved = own.with_name("saved-operation")
        own.rename(saved)
        own.mkdir(mode=0o700)
        for path in saved.iterdir():
            target = own / path.name
            target.write_bytes(path.read_bytes())
            target.chmod(0o600)
    else:
        saved = host.with_name("saved-host")
        host.rename(saved)
        if replace == "host_symlink":
            host.symlink_to(saved, target_is_directory=True)
        else:
            host.mkdir(mode=0o700)
            target = host / route.DEFAULT
            target.write_bytes((saved / route.DEFAULT).read_bytes())
            target.chmod(0o600)
    with pytest.raises((ValueError, OSError)):
        route.publish(own)
    assert not (host / route.LEAF).exists()


@pytest.mark.parametrize("action", [route.publish, route.retire])
def test_competing_publish_and_retire_never_resurrect(env, action):
    host, own, _, _ = env
    route.publish(own)

    def invoke(index):
        try:
            return (action if index % 2 else route.retire)(own)
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        answers = list(pool.map(invoke, range(32)))
    assert any(a and a.get("route_leaf_absent") for a in answers)
    assert not (host / route.LEAF).exists()
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
