"""TEST Kubernetes/native graphs and replies; real lifecycle validation only.

The separate outbox/API suite covers durable PostgreSQL publication; these
fixtures cannot grant allocation, fence, GPU return or accounting authority.
"""

# ruff: noqa: F811

import copy
import hashlib
import json
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_agent.nri_s1_socket_lease_session import _registered_identity
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import digest
from test_nri_node_scoped_identity import pair
from test_nri_s1_live_session_lifecycle import (
    create_session,
    create_to_stage,
    observe_stage,
    session_running,
    stage_terminal,
)
from test_observation_ingest import admin, batches
from test_observation_outbox import Remote, put
from test_runtime_original_installer_port import factory as pipe_factory  # noqa: F401
from test_workload_compiler import fixture

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import runtime_first_serving as sequence_module
from scripts import runtime_serving_observation_barrier as module


@pytest.fixture
def scenario(tmp_path):
    rows = pair(tmp_path)
    sources, receipts, plans, prefixes = {}, {}, {}, {}
    try:
        for target, options, _, _, journal, api, _ in rows:
            create_to_stage(api, journal)
            stage_terminal(api, journal)
            observe_stage(api, journal)
            create_session(api, journal)
            pod = session_running(api, journal)
            source = options["source_directory"]
            registered = json.loads((source / "registration.json").read_bytes())
            binding = json.loads((source / "binding.json").read_bytes())
            identity = _registered_identity(registered)
            now = datetime.now(UTC)
            receipt = dict(
                contract="gpu-platform-nri-s1-runtime-ready/v1",
                **identity,
                session_id=str(uuid4()),
                sequence=2,
                head="a" * 64,
                ready_at=now.isoformat(),
                state="Observing",
                socket_connection_established=True,
                runtime_synchronized=True,
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
            plan = dict(
                **identity,
                contract="gpu-platform-nri-s1-socket-lease-session-plan/v1",
                attempt_id=journal.header["attempt_id"],
                socket_path="/run/nri/nri.sock",
                original_socket=dict(
                    device=26, inode=123, uid=0, gid=0, mode=0o755, ctime_ns=1000000000
                ),
                policy=dict(
                    original_uid=0,
                    original_gid=0,
                    original_mode=0o755,
                    leased_gid=10001,
                    leased_mode=0o770,
                ),
                ready_file=lifecycle.JOURNAL_ROOT
                + "/"
                + identity["source_id"]
                + "/nri-runtime-ready.json",
                timeout_seconds=5,
                runtime_authority=False,
                allocation_or_fence_authority=False,
                gpu_released=False,
                accounting_touched=False,
                issued_at=(now - timedelta(seconds=1)).isoformat(),
                deadline=(now + timedelta(seconds=4)).isoformat(),
            )
            key = (target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
            report = json.loads(api.logs[key])
            report["ready_receipt_sha256"] = digest(receipt)
            report["plan_sha256"] = digest(plan)
            report["receipt_sha256"] = digest(
                {k: v for k, v in report.items() if k != "receipt_sha256"}
            )
            api.logs[key] = json.dumps(report) + "\n"
            uid = target["node_uid"]
            receipts[uid], plans[uid] = receipt, plan
            prefixes[uid] = dict(
                synchronized_prefix_current=True,
                source_id=identity["source_id"],
                epoch=identity["epoch"],
                session_id=receipt["session_id"],
                sequence=2,
                head_hash=receipt["head"],
                central_head_sequence=2,
                uploaded=0,
                local_ACK_writes=0,
                accounting_eligible=False,
                execution_enabled=False,
            )

            def read_ready(uid=uid):
                return copy.deepcopy((receipts[uid], plans[uid]))

            def prefix(sid, seq, head, uid=uid):
                assert (sid, seq, head) == (
                    receipts[uid]["session_id"],
                    receipts[uid]["sequence"],
                    receipts[uid]["head"],
                )
                return copy.deepcopy(prefixes[uid])

            sources[uid] = module.LiveObservationReads(
                binding, registered, api, journal, read_ready, prefix
            )

        binding = next(iter(sources.values())).binding
        runtime = fixture(training=True)[2]
        runtime.update(
            cluster_uid=binding["cluster_uid"],
            namespace=binding["namespace"],
            attempt_id=binding["group"]["attempt_id"],
        )
        runtime["nodes"] = [
            dict(
                rank=i,
                name=row[0]["node"],
                uid=row[0]["node_uid"],
                architecture=row[0]["architecture"],
            )
            for i, row in enumerate(rows)
        ]
        runtime = WorkloadBinding.model_validate(runtime).model_dump(mode="json")
        group = dict(
            id=binding["group"]["group_id"],
            deployment_id=str(uuid4()),
            attempt_id=binding["group"]["attempt_id"],
            state="Submitted",
            lws_uid=binding["group"]["lws_uid"],
            deadline=(datetime.now(UTC) + timedelta(seconds=60)).isoformat(),
            binding=dict(
                cluster_uid=runtime["cluster_uid"],
                namespace=runtime["namespace"]["name"],
                namespace_uid=runtime["namespace"]["uid"],
                user_runtime=runtime,
                ranks=[
                    dict(node_name=n["name"], node_uid=n["uid"], architecture=n["architecture"])
                    for n in runtime["nodes"]
                ],
            ),
        )
        pods = [
            dict(
                apiVersion="v1",
                kind="Pod",
                metadata=dict(
                    name=p["name"],
                    uid=p["uid"],
                    namespace=runtime["namespace"]["name"],
                    labels={
                        "gpu-platform.dev/group-attempt": group["id"],
                        "gpu-platform.dev/role": "leader" if p["rank"] == 0 else "worker",
                        "leaderworkerset.sigs.k8s.io/name": binding["group"]["lws_name"],
                        "leaderworkerset.sigs.k8s.io/worker-index": str(p["rank"]),
                    },
                ),
                spec=dict(nodeName=p["node"]),
                status=dict(phase="Pending"),
            )
            for p in binding["pods"]
        ]
        live = copy.deepcopy((group, pods))
        lws = dict(
            apiVersion="leaderworkerset.x-k8s.io/v1",
            kind="LeaderWorkerSet",
            metadata=dict(
                name=binding["group"]["lws_name"],
                uid=group["lws_uid"],
                namespace=runtime["namespace"]["name"],
                annotations={
                    "gpu-platform.dev/group-attempt": group["id"],
                    "gpu-platform.dev/manifest-sha256": binding["manifest_sha256"],
                },
            ),
        )
        boots = {row[0]["node_uid"]: row[0]["boot_id"] for row in rows}
        owner = SimpleNamespace(serving_group=lambda _: copy.deepcopy(live[0]))

        def read_pods(_):
            return copy.deepcopy(live[1])

        def read_lws(*_):
            return copy.deepcopy(lws)

        def ready():
            return module.serving_observation_ready(
                owner, read_pods, read_lws, group, pods, boots, sources
            )

        yield SimpleNamespace(
            rows=rows,
            sources=sources,
            receipts=receipts,
            plans=plans,
            prefixes=prefixes,
            group=group,
            pods=pods,
            boots=boots,
            owner=owner,
            read_pods=read_pods,
            read_lws=read_lws,
            live=live,
            lws=lws,
            ready=ready,
        )
    finally:
        for row in rows:
            row[4].close()


def test_paired_live_operational_barrier_is_read_only_not_native_authority(scenario):
    s = scenario
    before = [row[4].snapshot() for row in s.rows]
    calls = [len(row[5].calls) for row in s.rows]
    assert s.ready() is True
    assert [row[4].snapshot() for row in s.rows] == before
    for row, index in zip(s.rows, calls, strict=True):
        assert all(
            method in {"GET", "LOG"} or path.endswith("reviews")
            for method, path in row[5].calls[index:]
        )


@pytest.mark.parametrize(
    "fault",
    [
        "group",
        "attempt",
        "lws",
        "state",
        "deadline",
        "pod-uid",
        "pod-name",
        "pod-node",
        "pod-label",
        "pod-deleting",
        "pod-terminal",
        "lws-replaced",
        "lws-deleting",
        "lws-manifest",
        "source-binding",
        "source-pods",
        "source-scope",
        "source-boot",
        "source-principal",
        "legacy-profile",
        "target-node",
        "plan-attempt",
        "plan-policy",
        "plan-authority",
        "plan-ready-file",
        "plan-digest",
        "ready-source",
        "ready-hash",
        "ready-time",
        "prefix-source",
        "prefix-session",
        "prefix-authority",
        "prefix-upload",
        "prefix-bool-int",
    ],
)
def test_scope_receipt_or_current_graph_drift_never_passes(scenario, fault):
    s = scenario
    uid = next(iter(s.sources))
    src = s.sources[uid]
    if fault in {"group", "attempt", "lws", "state", "deadline"}:
        key = dict(
            group="id", attempt="attempt_id", lws="lws_uid", state="state", deadline="deadline"
        )[fault]
        s.live[0][key] = (
            "Unknown"
            if fault == "state"
            else (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
            if fault == "deadline"
            else str(uuid4())
        )
    elif fault.startswith("pod-"):
        pod = s.live[1][0]
        if fault in {"pod-uid", "pod-name", "pod-deleting"}:
            pod["metadata"][
                dict(**{"pod-uid": "uid", "pod-name": "name", "pod-deleting": "deletionTimestamp"})[
                    fault
                ]
            ] = str(uuid4())
        elif fault == "pod-node":
            pod["spec"]["nodeName"] = "other"
        elif fault == "pod-label":
            pod["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] = "1"
        else:
            pod["status"]["phase"] = "Succeeded"
    elif fault.startswith("lws-"):
        if fault == "lws-manifest":
            s.lws["metadata"]["annotations"]["gpu-platform.dev/manifest-sha256"] = "b" * 64
        else:
            s.lws["metadata"]["uid" if fault == "lws-replaced" else "deletionTimestamp"] = str(
                uuid4()
            )
    elif fault == "source-binding":
        src.registered["registration"]["authority_binding"] = "b" * 64
    elif fault == "source-pods":
        src.registered["pod_uids"][0] = str(uuid4())
    elif fault == "source-scope":
        src.registered["registration"]["scope"]["cluster_uid"] = str(uuid4())
    elif fault == "source-boot":
        src.binding["node"]["boot_id"] = str(uuid4())
    elif fault == "source-principal":
        src.registered["registration"]["principal"] = "system:serviceaccount:other:observer"
    elif fault == "legacy-profile":
        src.journal.options["identity_profile"] = "shared-observer-v1"
    elif fault == "target-node":
        src.journal.target["node"] = "other"
    elif fault.startswith("plan-"):
        plan = s.plans[uid]
        if fault == "plan-attempt":
            plan["attempt_id"] = str(uuid4())
        elif fault == "plan-policy":
            plan["policy"]["leased_mode"] = 0o777
        elif fault == "plan-authority":
            plan["runtime_authority"] = True
        elif fault == "plan-digest":
            plan["original_socket"]["inode"] += 1
        else:
            plan["ready_file"] = "/other/nri-runtime-ready.json"
    elif fault.startswith("ready-"):
        receipt = s.receipts[uid]
        receipt[
            dict(**{"ready-source": "source_id", "ready-hash": "head", "ready-time": "ready_at"})[
                fault
            ]
        ] = (
            "b" * 64
            if fault == "ready-hash"
            else (datetime.now(UTC) + timedelta(seconds=60)).isoformat()
            if fault == "ready-time"
            else str(uuid4())
        )
    else:
        s.prefixes[uid][
            dict(
                **{
                    "prefix-source": "source_id",
                    "prefix-session": "session_id",
                    "prefix-authority": "accounting_eligible",
                    "prefix-upload": "uploaded",
                    "prefix-bool-int": "sequence",
                }
            )[fault]
        ] = (
            True
            if fault in {"prefix-authority", "prefix-bool-int"}
            else 1
            if fault == "prefix-upload"
            else str(uuid4())
        )
    with pytest.raises(ValueError):
        s.ready()


@pytest.mark.parametrize(
    "fault",
    ["observer-pending", "observer-gap-close", "prefix-no-ack", "prefix-gap", "prefix-revoked"],
)
def test_unavailable_live_observer_or_published_prefix_is_pending_not_authority(scenario, fault):
    s = scenario
    uid = next(iter(s.sources))
    if fault.startswith("observer-"):
        journal, api = s.rows[0][4:6]
        pod = api.objects[lifecycle._path(journal.plan[6])]
        pod["status"]["phase"] = "Pending" if fault == "observer-pending" else "Succeeded"
    else:
        s.prefixes[uid]["synchronized_prefix_current"] = False
    assert s.ready() is False


@pytest.mark.parametrize("race", ["revoke", "pod-replace", "ready-replace", "source-replace"])
def test_other_node_read_races_are_rechecked_without_new_session_or_ack(scenario, race):
    s = scenario
    first, second = s.sources
    original = s.sources[second].read_published_prefix
    calls = []

    def racing(*args):
        calls.append(args)
        if len(calls) == 1:
            if race == "revoke":
                s.prefixes[first]["synchronized_prefix_current"] = False
            elif race == "pod-replace":
                s.live[1][0]["metadata"]["uid"] = str(uuid4())
            elif race == "ready-replace":
                s.receipts[first]["session_id"] = str(uuid4())
            else:
                s.sources[first].registered["registration"]["revision"] += 1
        return original(*args)

    s.sources[second] = replace(s.sources[second], read_published_prefix=racing)
    if race == "revoke":
        assert s.ready() is False
    else:
        with pytest.raises(ValueError):
            s.ready()


@pytest.mark.parametrize("reader", ["read_runtime_ready", "read_published_prefix"])
@pytest.mark.parametrize("round_number", [1, 2])
def test_original_exit_during_nested_read_is_false_without_skipping_other_node(
    scenario, reader, round_number
):
    s = scenario
    first, second = s.sources
    original = getattr(s.sources[first], reader)
    other = s.sources[second].read_published_prefix
    calls, other_calls = [], []
    heads = {uid: r.journal.snapshot()["event_head"] for uid, r in s.sources.items()}

    def exiting(*args):
        calls.append(args)
        if len(calls) == round_number:
            raise lifecycle.ObserverExitedBeforeReady(str(uuid4()), "Succeeded", 0)
        return original(*args)

    def still_check_other(*args):
        other_calls.append(args)
        return other(*args)

    s.sources[first] = replace(s.sources[first], **{reader: exiting})
    s.sources[second] = replace(s.sources[second], read_published_prefix=still_check_other)
    assert s.ready() is False and len(other_calls) == 2
    assert {uid: r.journal.snapshot()["event_head"] for uid, r in s.sources.items()} == heads


@pytest.mark.parametrize("reader", ["read_runtime_ready", "read_published_prefix"])
@pytest.mark.parametrize("fault", ["permission", "transport", "registration", "member"])
def test_nested_exit_does_not_hide_unrelated_failure_or_current_identity_drift(
    scenario, reader, fault
):
    s = scenario
    first = next(iter(s.sources))

    def rejected(*_):
        if fault == "permission":
            raise PermissionError("TEST current permission lost")
        if fault == "transport":
            raise OSError("TEST read uncertain")
        if fault == "registration":
            s.sources[first].registered["registration"]["revision"] += 1
        if fault == "member":
            s.live[1][0]["metadata"]["uid"] = str(uuid4())
        raise lifecycle.ObserverExitedBeforeReady(str(uuid4()), "Succeeded", 0)

    s.sources[first] = replace(s.sources[first], **{reader: rejected})
    with pytest.raises(
        {"permission": PermissionError, "transport": OSError}.get(fault, ValueError)
    ):
        s.ready()


def test_same_member_running_and_status_churn_do_not_force_new_source(scenario):
    s = scenario
    for pod in s.live[1]:
        pod["status"].update(
            phase="Running", containerStatuses=[dict(containerID="containerd://" + "a" * 64)]
        )
        pod["metadata"]["resourceVersion"] = "new-heartbeat"
    s.live[0]["last_worker_observed_at"] = datetime.now(UTC).isoformat()
    assert s.ready() is True


@pytest.mark.parametrize("late_activation_reply", [False, True])
def test_existing_sequence_borrows_original_pipes_and_pairs_live_published_barrier(
    scenario, pipe_factory, tmp_path, monkeypatch, late_activation_reply
):
    """Real local pipes/lifecycle, TEST node/LWS/publisher and admission replies."""
    s = scenario
    attempts = []

    def admit(*_args, **_options):
        attempts.append("admit")
        return dict(
            deployment_id=s.group["deployment_id"],
            group_id=s.group["id"],
            start_requested=True,
            dispatch_confirmed=False,
        )

    monkeypatch.setattr(sequence_module, "admit", admit)

    class Observer:
        def preflight(self):
            assert not attempts

        def prepare(self, group, pods, boots):
            assert (group, pods, boots) == (s.group, s.pods, s.boots)

        def ready(self, group, pods, boots):
            return module.serving_observation_ready(
                s.owner, s.read_pods, s.read_lws, group, pods, boots, s.sources
            )

    pairs = [
        pipe_factory(
            "delay-activate" if late_activation_reply and index == 0 else "normal",
            timeout=0.03 if late_activation_reply and index == 0 else 2,
        )
        for index in range(2)
    ]
    originals = {uid: pair[0] for uid, pair in zip(s.boots, pairs, strict=True)}
    sequence = sequence_module.OriginalServingSequence(
        originals, Observer(), s.boots, tmp_path / "sequence"
    )
    sequence.request_admission(
        s.owner,
        object(),
        s.group["deployment_id"],
        str(uuid4()),
        1,
        {},
        {},
        {},
        {},
        network=object(),
        policy_hashes={},
    )
    assert sequence.observe_members_once(s.owner, s.read_pods)
    first = next(iter(s.prefixes))
    s.prefixes[first]["synchronized_prefix_current"] = False
    assert not sequence.launch_once()
    assert not any(port.effects for port in originals.values())
    s.prefixes[first]["synchronized_prefix_current"] = True
    if late_activation_reply:
        with pytest.raises(TimeoutError):
            sequence.launch_once()
        assert (
            sequence.phase == "uncertain" and len(sequence.activated) == 1 and not sequence.started
        )
        port = pairs[0][0]
        assert port.pending == "activate" and not any(
            child.poll() is not None for _, child in pairs
        )
        time.sleep(0.2)
        assert port.receive_pending()["exit_code"] == 0
        port.observe_activation()  # SAME reply/history/owner, no activation replay
    else:
        assert sequence.launch_once()
    sequence.rollback()
    sequence.close()
    for port, child in pairs:
        assert port.closed and not child.stdin.closed and not child.stdout.closed
        child.wait(timeout=5)
        assert port.observe_closed()["terminal_exit_code"] == 0
    assert attempts == ["admit"]
    for path in sequence.root.glob("*-frontend-returned.json"):
        assert json.loads(path.read_bytes())["GPU_verified"] is False


@pytest.mark.parametrize("lost_ACK", [False, True])
def test_real_fresh_postgresql_publication_restarts_and_pairs_without_accounting(
    scenario, h, tmp_path, lost_ACK
):
    """Real /tmp PostgreSQL/API/outbox; Kubernetes/native/GPU are still TEST."""
    s = scenario
    boxes = []
    accounting = ("ledger", "credit_holds", "reservations", "usage_intervals")
    before = {table: query(h, "SELECT * FROM control." + table) for table in accounting}
    posts = []
    try:
        for index, (uid, reads) in enumerate(tuple(s.sources.items())):
            token = "TEST-observer-" + uuid4().hex
            registered = reads.registered
            values = dict(
                project_id=h.project,
                registration=registered,
                token_hash=hashlib.sha256(token.encode()).hexdigest(),
                reason="TEST paired publication with original lifecycle barrier",
            )
            response = h.client.post(
                "/api/v1/observation-sources",
                json=values,
                headers=admin(h, key="paired-source-" + str(index)),
            )
            assert response.status_code == 200, response.text
            key = (s.rows[index][1]["source_directory"] / "private.key").read_text().strip()
            remote = Remote(h, (key, registered, token, values))
            box = ObservationOutbox(tmp_path / ("outbox-" + str(index)), registered, key)
            boxes.append(box)
            projected = batches(registered)[:2]
            for body in projected:
                put(box, body)
            append = remote.append_batch

            def tracked(envelope, append=append, index=index):
                sequence = envelope["body"]["batch"]["sequence"]
                posts.append((index, sequence))
                result = append(envelope)
                if lost_ACK and posts.count((index, 1)) == 1 and sequence == 1:
                    raise OSError("TEST committed ACK response lost")
                return result

            remote.append_batch = tracked
            if lost_ACK:
                with pytest.raises(OSError):
                    box.flush(remote)
            box.close()
            box = ObservationOutbox(tmp_path / ("outbox-" + str(index)), registered)
            boxes[-1] = box
            assert box.flush(remote)["acknowledged"] == 2
            # Reopen again; Ready must use durable retained ACKs, not flush return metadata.
            box.close()
            box = ObservationOutbox(tmp_path / ("outbox-" + str(index)), registered)
            boxes[-1] = box
            receipt = s.receipts[uid]
            receipt.update(session_id=projected[0]["session_id"], head=digest(projected[1]))
            target, _, _, _, journal, api, _ = s.rows[index]
            pod = api.objects[lifecycle._path(journal.plan[6])]
            logkey = (target["system_namespace"], pod["metadata"]["name"], "socket-coordinator")
            report = json.loads(api.logs[logkey])
            report["ready_receipt_sha256"] = digest(receipt)
            report["receipt_sha256"] = digest(
                {k: v for k, v in report.items() if k != "receipt_sha256"}
            )
            api.logs[logkey] = json.dumps(report) + "\n"
            s.sources[uid] = replace(
                reads,
                read_published_prefix=lambda sid, seq, head, box=box, remote=remote: (
                    box.synchronized_prefix_current(remote, sid, seq, head)
                ),
            )
        retained = [box.c.total_changes for box in boxes]
        assert s.ready() is True
        assert [box.c.total_changes for box in boxes] == retained
        assert sorted(posts) == [(0, 1), (0, 2), (1, 1), (1, 2)]
        assert {table: query(h, "SELECT * FROM control." + table) for table in accounting} == before
    finally:
        for box in boxes:
            box.close()
