"""Actual local SQLite CAS/reopen; TEST Kubernetes/outbox, no native/GPU authority."""

import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from test_observation_node_relay_lifecycle import API
from test_publish_live_observation import render_case

from scripts import live_observation_publisher_lifecycle as module
from scripts import run_observation_node_relay as relay


@pytest.fixture
def prepared(tmp_path):
    target, registered, token, ca, ca_sha, attempt, image = render_case()
    root = tmp_path / "publisher"
    value = module.prepare(
        root,
        target,
        registered,
        token,
        ca,
        ca_sha,
        attempt,
        image,
        "sha256:" + "a" * 64,
        "TEST-operator",
    )
    return root, value


def journal(prepared, **kw):
    return module.PublisherJournal(prepared[0], prepared[1]["plan_sha256"], **kw)


def head(j):
    return j.snapshot()["event_head"]


def create_all(j, api):
    module.dry_run(api, j, head(j))
    for _ in range(4):
        module.create_next(api, j, head(j), initialized_outbox_current=lambda _: True)


def live(api, j):
    item = j.items[-1]
    api.objects[relay.path(item)]["status"] = dict(
        phase="Running",
        initContainerStatuses=[
            dict(
                name="private-input",
                imageID=j.plan["image_id"],
                restartCount=0,
                state=dict(terminated=dict(exitCode=0)),
            )
        ],
        containerStatuses=[
            dict(
                name="publisher",
                imageID=j.plan["image_id"],
                restartCount=0,
                ready=True,
                state=dict(running=dict(startedAt="TEST-time")),
            )
        ],
    )


def test_four_objects_and_running_never_claim_prefix_or_native_authority(prepared):
    api = API()
    with_j = journal(prepared)
    try:
        create_all(with_j, api)
        before = head(with_j)
        assert not module.running(api, with_j, before)
        live(api, with_j)
        assert module.running(api, with_j, before)
        value = with_j.snapshot()
        assert value["publisher_objects_current"] and not value["published_prefix_verified"]
        assert not value["allocation_or_fence_authority"] and not value["accounting_eligible"]
        assert head(with_j) == before and len([c for c in api.calls if c[0] == "create"]) == 4
    finally:
        with_j.close()


@pytest.mark.parametrize("fault", ["restart", "image", "init", "not-ready"])
def test_transport_not_running_after_status_drift(prepared, fault):
    api, j = API(), journal(prepared)
    try:
        create_all(j, api)
        live(api, j)
        row = api.objects[relay.path(j.items[-1])]
        if fault == "restart":
            row["status"]["containerStatuses"][0]["restartCount"] = 1
        if fault == "image":
            row["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "b" * 64
        if fault == "init":
            row["status"]["initContainerStatuses"][0]["state"]["terminated"]["exitCode"] = 1
        if fault == "not-ready":
            row["status"]["containerStatuses"][0]["ready"] = False
        assert not module.running(api, j, head(j))
    finally:
        j.close()


def test_missing_original_initialized_outbox_and_stale_head_reject_before_IO(prepared):
    api, j = API(), journal(prepared)
    try:
        old = head(j)
        module.dry_run(api, j, old)
        api.calls.clear()
        with pytest.raises(ValueError):
            module.create_next(
                api,
                j,
                old,
                initialized_outbox_current=lambda _: pytest.fail("stale BEFORE callback"),
            )
        with pytest.raises(ValueError):
            module.create_next(api, j, head(j), initialized_outbox_current=lambda _: False)
        assert api.calls == [] and not any(s["intent"] for s in j.snapshot()["objects"])
    finally:
        j.close()


def test_response_loss_reopens_original_readback_without_POST_or_unknown_cleanup(prepared):
    api, j = API(), journal(prepared)
    module.dry_run(api, j, head(j))
    api.fail_create = True
    with pytest.raises(OSError):
        module.create_next(api, j, head(j), initialized_outbox_current=lambda _: True)
    j.close()
    j = journal(prepared)
    try:
        with pytest.raises(ValueError, match="UnknownCreateOutcome"):
            module.delete_next(api, j, head(j))
        api.fail_create = False
        module.recover_creation(api, j, head(j))
        assert len([c for c in api.calls if c[0] == "create"]) == 1
        assert j.snapshot()["objects"][0]["current"]
    finally:
        j.close()


@pytest.mark.parametrize("fault", ["absent", "owner", "permission"])
def test_unknown_create_never_adopts_missing_foreign_or_revoked_readback(prepared, fault):
    api, j = API(), journal(prepared)
    try:
        module.dry_run(api, j, head(j))
        api.fail_create = True
        with pytest.raises(OSError):
            module.create_next(api, j, head(j), initialized_outbox_current=lambda _: True)
        item = j.items[0]
        if fault == "absent":
            api.objects.clear()
        if fault == "owner":
            api.objects[relay.path(item)]["metadata"]["annotations"][
                "gpu-platform.dev/live-publisher-owner"
            ] = "foreign"
        if fault == "permission":
            api.permission = False
        with pytest.raises(ValueError):
            module.recover_creation(api, j, head(j))
        assert j.snapshot()["objects"][0]["response"] is None
        assert len([c for c in api.calls if c[0] == "create"]) == 1
    finally:
        j.close()


def test_current_checks_before_creation_and_cleanup_without_healthy_node(prepared):
    api, j = API(), journal(prepared)
    try:
        create_all(j, api)
        api.node_current = False
        api.fail_delete = True
        with pytest.raises(OSError):
            module.delete_next(api, j, head(j))
        j.close()
        j = journal(prepared)
        api.fail_delete = False
        for _ in range(4):
            module.delete_next(api, j, head(j))
        assert j.snapshot()["cleanup_api_absence_verified"]
        assert len([c for c in api.calls if c[0] == "delete"]) == 4
        assert not j.snapshot()["physical_release_verified"]
    finally:
        j.close()


def test_same_plan_create_competition_has_one_intent_and_POST(prepared):
    j, api = journal(prepared), API()
    module.dry_run(api, j, head(j))
    expected = head(j)
    j.close()
    barrier = Barrier(2)
    current = api.current

    def synchronized(target, item, verb, **kw):
        result = current(target, item, verb, **kw)
        if verb == "create":
            barrier.wait(timeout=5)
        return result

    api.current = synchronized

    def run(_):
        local = journal(prepared)
        try:
            module.create_next(api, local, expected, initialized_outbox_current=lambda _: True)
            return True
        except ValueError:
            return False
        finally:
            local.close()

    with ThreadPoolExecutor(2) as workers:
        results = list(workers.map(run, range(2)))
    assert sorted(results) == [False, True]
    assert len([c for c in api.calls if c[0] == "create"]) == 1


def test_plan_tamper_and_journal_updates_rejected_without_cluster_IO(prepared):
    j = journal(prepared)
    j.close()
    changed = copy.deepcopy(prepared[1])
    changed["objects"][-1]["spec"]["hostPID"] = True
    changed["plan_sha256"] = digest({k: v for k, v in changed.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        module.validate(changed, changed["plan_sha256"])
    j = journal(prepared)
    try:
        module.dry_run(API(), j, head(j))
        original = head(j)
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            j.c.execute("UPDATE events SET event_hash=?", ("f" * 64,))
        with pytest.raises(sqlite3.IntegrityError, match="retained"):
            j.c.execute("DELETE FROM events")
        j.c.rollback()
        assert head(j) == original
    finally:
        j.close()


@pytest.mark.parametrize("fault", ["permission", "node"])
def test_current_authority_loss_prevents_original_create_intent(prepared, fault):
    api, j = API(), journal(prepared)
    try:
        module.dry_run(api, j, head(j))
        if fault == "permission":
            api.permission = False
        else:
            api.node_current = False
        with pytest.raises(ValueError):
            module.create_next(api, j, head(j), initialized_outbox_current=lambda _: True)
        assert not any(s["intent"] for s in j.snapshot()["objects"])
        assert not any(c[0] == "create" for c in api.calls)
    finally:
        j.close()


@pytest.mark.parametrize("replacement", [False, True])
def test_transport_cleanup_uses_both_original_UID_and_fresh_RV(prepared, replacement):
    item = copy.deepcopy(prepared[1]["objects"][0])
    uid = str(uuid4())
    actual = copy.deepcopy(item)
    actual["metadata"].update(uid=str(uuid4()) if replacement else uid, resourceVersion="123")
    api = module.PublisherKubernetes.__new__(module.PublisherKubernetes)
    api.optional = lambda _: actual
    calls = []

    def run(args, *, body):
        calls.append((args, json.loads(body)))
        return json.dumps(dict(apiVersion="v1", kind="Status", status="Success")).encode()

    api._run = run
    if replacement:
        with pytest.raises(ValueError):
            api.delete(item, uid)
        assert calls == []
    else:
        api.delete(item, uid)
        assert calls[0][1]["preconditions"] == dict(uid=uid, resourceVersion="123")


@pytest.mark.parametrize("fault", [None, "replacement", "permission", "transport", "head"])
def test_pre_delete_absence_race_records_only_actual_absence_without_fake_reply(prepared, fault):
    api, j = API(), journal(prepared)
    try:
        create_all(j, api)
        item = j.items[-1]
        path = relay.path(item)
        original_row = copy.deepcopy(api.objects[path])
        optional = api.optional
        calls = 0

        def racing(selected):
            nonlocal calls
            calls += 1
            if calls == 2:
                api.objects.pop(path)
                return None
            if calls == 3:
                if fault == "replacement":
                    row = copy.deepcopy(original_row)
                    row["metadata"]["uid"] = str(uuid4())
                    api.objects[path] = row
                elif fault == "transport":
                    raise TimeoutError("TEST GET lost, not absence")
                elif fault == "head":
                    # Real competing SQLite CAS record; never let stale head win.
                    j.record(j.event("Absent", 3, uid=original_row["metadata"]["uid"]), head(j))
            return optional(selected)

        api.optional = racing

        def delete(selected, uid):
            try:
                return module.PublisherKubernetes.delete(api, selected, uid)
            finally:
                if fault == "permission":
                    api.permission = False

        api.delete = delete
        api._run = lambda *_args, **_kw: pytest.fail("No DELETE was sent before absence")
        before = head(j)
        if fault is None:
            module.delete_next(api, j, before)
            state = j.snapshot()["objects"][-1]
            assert state["absent"] and state["delete_intent"] and not state["delete_reply"]
            assert not j.snapshot()["allocation_or_fence_authority"]
        else:
            with pytest.raises((ValueError, TimeoutError)):
                module.delete_next(api, j, before)
            assert not j.snapshot()["objects"][-1]["delete_reply"]
        # Persisted original outcome survives reopen; not another DELETE effect.
        final = j.snapshot()
        j.close()
        j = journal(prepared)
        assert j.snapshot() == final
    finally:
        j.close()


def test_transport_pre_delete_absence_is_typed_and_never_calls_DELETE(prepared):
    api = module.PublisherKubernetes.__new__(module.PublisherKubernetes)
    api.optional = lambda _: None
    api._run = lambda *_args, **_kw: pytest.fail("No DELETE on absent object")
    with pytest.raises(module.PublisherAbsentBeforeDelete):
        api.delete(prepared[1]["objects"][0], str(uuid4()))
