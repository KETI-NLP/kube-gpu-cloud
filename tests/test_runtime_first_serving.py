"""TEST ports/cluster/admission only; sequencing is NOT native/GPU authority."""

import copy
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from test_admit_user_serving import admission_case as admission_case
from test_admit_user_serving import journey as journey
from test_admit_user_serving import posts
from test_quota_accounting import query
from test_runtime_submitted_members import submitted as submitted
from test_user_serving import draft
from test_user_submissions import policy

from scripts import runtime_first_serving as module
from scripts.admit_user_serving import LATE


@pytest.fixture
def scenario(submitted, tmp_path, monkeypatch, request):
    group, pods, boots = submitted
    now = datetime.now(UTC)
    deployment = str(uuid4())
    group.update(deployment_id=deployment, deadline=(now + timedelta(seconds=60)).isoformat())
    events, failures = [], set()

    def event(name, node=None):
        events.append((name, node))
        if name in failures or (name, node) in failures:
            raise OSError("fixture-secret-must-not-be-logged")

    class Node:
        def __init__(self, uid):
            self.uid, self.closed = uid, False

        def current(self):
            assert not self.closed
            event("current", self.uid)

        def bind(self, member):
            assert member["member_selector"]["node_uid"] == self.uid
            event("bind", self.uid)

        def activate(self):
            event("activate", self.uid)

        def observe_activation(self):
            event("observe-activation", self.uid)

        def start(self):
            event("start", self.uid)

        def stop(self):
            event("stop", self.uid)

        def restore(self):
            event("restore", self.uid)

        def restored_ready(self):
            event("restore-ready", self.uid)

        def close(self):
            event("close", self.uid)
            self.closed = True

    class Observer:
        available = False

        def preflight(self):
            event("observer-preflight")

        def prepare(self, observed, observed_pods, observed_boots):
            assert observed == group and observed_pods == pods and observed_boots == boots
            event("observer-prepare")

        def ready(self, observed, observed_pods, observed_boots):
            assert observed == group and observed_pods == pods and observed_boots == boots
            event("observer-ready")
            return self.available

    observer = Observer()
    originals = {uid: Node(uid) for uid in boots}

    def admit(*args, **kw):
        event("admit")
        return dict(
            deployment_id=deployment,
            group_id=group["id"],
            start_requested=True,
            dispatch_confirmed=False,
        )

    monkeypatch.setattr(module, "admit", admit)
    path = tmp_path / "one-original"
    time = SimpleNamespace(now=now)
    sequence = module.OriginalServingSequence(
        originals,
        observer,
        boots,
        path,
        clock=lambda: time.now,
        frontend_ready=(lambda uid: event("frontend-ready", uid) or True)
        if getattr(request, "param", False)
        else None,
    )
    owner = SimpleNamespace(serving_group=lambda _: (event("group-read"), copy.deepcopy(group))[1])

    def read_pods(namespace):
        assert namespace == group["binding"]["namespace"]
        event("pods-read")
        return copy.deepcopy(pods)

    def admission():
        return sequence.request_admission(
            owner,
            object(),
            deployment,
            str(uuid4()),
            1,
            {},
            {},
            {},
            {},
            network=object(),
            policy_hashes={},
        )

    return SimpleNamespace(
        group=group,
        pods=pods,
        boots=boots,
        sequence=sequence,
        originals=originals,
        observer=observer,
        owner=owner,
        read_pods=read_pods,
        admission=admission,
        events=events,
        failures=failures,
        path=path,
        now=now,
        time=time,
    )


def ready(s):
    s.admission()
    assert s.sequence.observe_members_once(s.owner, s.read_pods)


def names(s):
    return [event[0] for event in s.events]


def test_new_effects_check_readiness_and_start_continues_same_activation(scenario):
    s = scenario
    ready(s)
    s.observer.available = True
    s.events.clear()
    assert s.sequence.launch_once()
    since_effect = []
    activated = None
    for name, node in s.events:
        since_effect.append(name)
        if name in {"bind", "activate", "start"}:
            if name == "start":
                assert node == activated and "observe-activation" in since_effect
                assert "observer-ready" not in since_effect
            else:
                assert since_effect.count("observer-ready") == 1
            if name == "activate":
                activated = node
            assert "current" in since_effect
            since_effect.clear()
    assert names(s).count("observer-ready") == 4


def test_ready_revocation_after_first_bind_blocks_second_without_replay(scenario, monkeypatch):
    s = scenario
    ready(s)
    s.observer.available = True
    first = next(iter(s.originals.values()))
    bind = first.bind

    def revoke(member):
        bind(member)
        s.observer.available = False

    monkeypatch.setattr(first, "bind", revoke)
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    assert names(s).count("bind") == 1
    assert not ({"activate", "start"} & set(names(s)))
    assert s.sequence.phase == "uncertain"
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    assert names(s).count("bind") == 1


def test_original_rejection_records_only_validated_deny_metadata(scenario, monkeypatch):
    from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected
    from scripts.runtime_original_native_frame import FAILURE_PROFILE

    s = scenario
    ready(s)
    s.observer.available = True
    info = dict(profile=FAILURE_PROFILE, error_type="ValueError", locations=[], authority=False)

    def reject(member):
        raise OriginalInstallerOperationRejected("bind", info)

    monkeypatch.setattr(next(iter(s.originals.values())), "bind", reject)
    with pytest.raises(OriginalInstallerOperationRejected):
        s.sequence.launch_once()
    record = next(s.path.glob("*-stopped.json"))
    value = json.loads(record.read_bytes())
    assert value["failed_operation"] == "bind" and value["failure_diagnostic"] == info
    assert not value["authority"] and not value["automatic_retry"]
    assert s.sequence.phase == "uncertain" and not s.sequence.activated


def test_originals_and_observer_preflight_before_admission_then_all_ready_before_effects(scenario):
    s = scenario
    ready(s)
    assert names(s).index("observer-preflight") < names(s).index("admit")
    assert not s.sequence.launch_once()
    assert "bind" not in names(s) and "activate" not in names(s) and "start" not in names(s)
    s.observer.available = True
    assert s.sequence.launch_once()
    for operation in ("bind", "activate", "start"):
        positions = [i for i, (name, _) in enumerate(s.events) if name == operation]
        assert len(positions) == 2
        for i in positions:
            assert "observer-ready" in names(s)[:i]
    assert max(i for i, e in enumerate(s.events) if e[0] == "bind") < names(s).index("activate")
    assert [name for name in names(s) if name in {"activate", "start"}] == [
        "activate",
        "start",
        "activate",
        "start",
    ]
    assert s.sequence.phase == "frontend-started"
    with pytest.raises(ValueError):
        s.sequence.close()
    s.failures.add("observer-ready")
    s.failures.add("current")  # expiry/Ready loss must NOT block minimal original rollback
    s.sequence.rollback()
    assert names(s).count("restore") == 2
    s.sequence.close()
    record = next(s.path.glob("*-frontend-returned.json"))
    assert json.loads(record.read_bytes())["GPU_verified"] is False


@pytest.mark.parametrize("failure", ["current", "observer-preflight", "admit"])
def test_pre_admission_loss_keeps_originals_and_never_reissues(scenario, failure):
    s = scenario
    s.failures.add(failure)
    with pytest.raises(OSError):
        s.admission()
    assert "observer-prepare" not in names(s) and "activate" not in names(s)
    with pytest.raises(ValueError):
        s.admission()
    assert not any(port.closed for port in s.originals.values())
    assert "fixture-secret" not in "".join(p.read_text() for p in s.path.glob("*.json"))
    s.failures.clear()
    s.sequence.close()


def test_integrated_admission_rechecks_same_originals_after_preflight_reads(scenario, monkeypatch):
    s = scenario

    def lose_after_reads(*args, **kwargs):
        # Simulated original loss during a slow dependency GET, before reserve.
        s.failures.add("current")
        kwargs["before_effect"]()
        pytest.fail("lost originals must not reach reserve")

    monkeypatch.setattr(module, "admit", lose_after_reads)
    with pytest.raises(OSError):
        s.admission()
    assert s.sequence.phase == "uncertain"
    assert not any(port.closed for port in s.originals.values())
    assert "activate" not in names(s) and "start" not in names(s)
    with pytest.raises(ValueError):
        s.admission()


def test_read_timeout_is_not_terminal_and_same_object_repolls_without_reserve(scenario):
    s = scenario
    s.admission()
    s.failures.add("group-read")
    with pytest.raises(OSError):
        s.sequence.observe_members_once(s.owner, s.read_pods)
    assert s.sequence.phase == "awaiting-members"
    s.failures.clear()
    assert s.sequence.observe_members_once(s.owner, s.read_pods)
    assert names(s).count("admit") == 1


@pytest.mark.parametrize("pending", ["group", "missing-pod", "unscheduled"])
def test_observation_pending_never_starts_native_or_reprepares(scenario, pending):
    s = scenario
    s.admission()
    original = copy.deepcopy((s.group, s.pods))
    if pending == "group":
        s.group["state"] = "Pending"
    elif pending == "missing-pod":
        s.pods.pop()
    else:
        s.pods[0]["spec"].pop("nodeName")
    assert s.sequence.observe_members_once(s.owner, s.read_pods) is False
    assert "observer-prepare" not in names(s) and "bind" not in names(s)
    s.group.clear()
    s.group.update(original[0])
    s.pods[:] = original[1]
    assert s.sequence.observe_members_once(s.owner, s.read_pods)
    assert names(s).count("admit") == names(s).count("observer-prepare") == 1


@pytest.mark.parametrize("fault", ["unknown", "foreign-group", "namespace", "duplicate", "expired"])
def test_actual_member_inconsistency_refuses_before_observer_and_native(scenario, fault):
    s = scenario
    s.admission()
    if fault == "unknown":
        s.group["state"] = "Unknown"
    elif fault == "foreign-group":
        s.group["id"] = str(uuid4())
    elif fault == "namespace":
        s.pods[0]["metadata"]["namespace"] = "foreign"
    elif fault == "duplicate":
        s.pods[1] = copy.deepcopy(s.pods[0])
    else:
        s.group["deadline"] = (s.now - timedelta(seconds=1)).isoformat()
    with pytest.raises(ValueError):
        s.sequence.observe_members_once(s.owner, s.read_pods)
    assert "observer-prepare" not in names(s) and "activate" not in names(s)


def test_observer_prepare_response_loss_never_resends_or_closes_originals(scenario):
    s = scenario
    s.admission()
    s.failures.add("observer-prepare")
    with pytest.raises(OSError):
        s.sequence.observe_members_once(s.owner, s.read_pods)
    with pytest.raises(ValueError):
        s.sequence.observe_members_once(s.owner, s.read_pods)
    assert names(s).count("observer-prepare") == 1
    assert not any(port.closed for port in s.originals.values())


def test_observer_read_loss_can_reobserve_same_originals_without_prepare_resend(scenario):
    s = scenario
    ready(s)
    s.failures.add("observer-ready")
    with pytest.raises(OSError):
        s.sequence.launch_once()
    assert s.sequence.phase == "awaiting-observer"
    s.failures.clear()
    s.observer.available = True
    assert s.sequence.launch_once()
    assert names(s).count("observer-prepare") == 1


@pytest.mark.parametrize(
    "operation,node_index",
    [(op, n) for op in ("bind", "activate", "observe-activation", "start") for n in (0, 1)],
)
def test_effect_response_loss_retains_originals_no_restart_and_explicit_reverse_rollback(
    scenario, operation, node_index
):
    s = scenario
    ready(s)
    s.observer.available = True
    node = list(s.originals)[node_index]
    s.failures.add((operation, node))
    with pytest.raises(OSError):
        s.sequence.launch_once()
    before = list(s.events)
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    assert s.events == before and not any(port.closed for port in s.originals.values())
    s.failures.clear()
    s.failures.add("observer-ready")
    s.failures.add("current")
    s.sequence.rollback()
    s.sequence.close()
    restored = [node for event, node in s.events if event == "restore"]
    assert restored == [
        node for node in reversed(list(s.originals)) if node in s.sequence.activated
    ]


@pytest.mark.parametrize("failure", ["stop", "restore", "restore-ready"])
def test_rollback_failure_keeps_originals_and_close_refuses(scenario, failure):
    s = scenario
    ready(s)
    s.observer.available = True
    s.sequence.launch_once()
    s.failures.add(failure)
    with pytest.raises(OSError):
        s.sequence.rollback()
    with pytest.raises(ValueError):
        s.sequence.close()
    assert not any(port.closed for port in s.originals.values())
    before = list(s.events)
    s.failures.clear()
    with pytest.raises(ValueError):
        s.sequence.rollback()  # reconcile original journal, never repeat signals
    assert s.events == before


def test_rollback_continues_for_the_other_original_after_one_stop_fails(scenario):
    s = scenario
    ready(s)
    s.observer.available = True
    assert s.sequence.launch_once()
    remaining, unresolved = tuple(s.originals)
    s.failures.add(("stop", unresolved))
    with pytest.raises(OSError):
        s.sequence.rollback()
    assert s.sequence.restored == {remaining}
    assert [node for command, node in s.events if command == "stop"] == [unresolved, remaining]
    assert [node for command, node in s.events if command == "restore"] == [remaining]
    with pytest.raises(ValueError):
        s.sequence.close()


@pytest.mark.parametrize("scenario", [True], indirect=True)
def test_wait_for_first_runtime_before_switching_second_node(scenario):
    s = scenario
    ready(s)
    s.observer.available = True
    first, second = tuple(s.originals)
    s.failures.add(("frontend-ready", first))
    with pytest.raises(OSError):
        s.sequence.launch_once()
    assert ("start", first) in s.events
    assert ("activate", second) not in s.events
    s.sequence.rollback()
    assert s.sequence.restored == {first}


@pytest.mark.parametrize("index", [0, 1])
def test_close_response_loss_never_recloses_already_closed_frame(scenario, index):
    s = scenario
    s.failures.add(("close", list(s.originals)[index]))
    with pytest.raises(OSError):
        s.sequence.close()
    before = list(s.events)
    s.failures.clear()
    with pytest.raises(ValueError):
        s.sequence.close()
    assert s.events == before


@pytest.mark.parametrize("index", [0, 1])
def test_late_close_reply_finishes_same_pair_after_rollback(scenario, monkeypatch, index):
    s = scenario
    ready(s)
    s.observer.available = True
    assert s.sequence.launch_once()
    s.sequence.rollback()

    nodes = list(s.originals)
    port = s.originals[nodes[index]]
    reads = []

    def close_late():
        s.events.append(("close", port.uid))
        assert port.pending is None and not port.closed
        port.pending = "close"
        raise TimeoutError

    def receive_pending():
        assert port.pending == "close"
        reads.append(port.uid)
        if len(reads) == 1:
            raise TimeoutError
        port.pending = None
        port.closed = True

    port.pending = None
    monkeypatch.setattr(port, "close", close_late)
    monkeypatch.setattr(port, "receive_pending", receive_pending, raising=False)
    for _ in range(2):
        with pytest.raises(TimeoutError):
            s.sequence.close()
        assert not s.sequence.closed
        assert [node for command, node in s.events if command == "close"] == nodes[: index + 1]

    s.sequence.close()
    assert reads == [port.uid, port.uid]
    assert [node for command, node in s.events if command == "close"] == nodes
    assert s.sequence.closed and all(p.closed for p in s.originals.values())
    with pytest.raises(ValueError):
        s.sequence.close()


@pytest.mark.parametrize("pending", ["poll", "activate", "close"])
def test_any_original_pending_reply_blocks_pair_close_before_first_effect(scenario, pending):
    s = scenario
    first, second = s.originals.values()
    second.pending = pending
    original = second.close

    def close():
        if second.pending is not None:
            raise ValueError("TEST original response still pending")
        original()

    second.close = close
    before = list(s.events)
    with pytest.raises(ValueError):
        s.sequence.close()
    assert not s.sequence.close_attempted and not first.closed and not second.closed
    assert s.events == before and second.pending == pending
    second.pending = None  # TEST-only stand-in for SAME original reply reconciliation.
    s.sequence.close()
    assert s.sequence.closed and first.closed and second.closed


def test_ready_loss_between_nodes_prevents_second_activation_and_keeps_minimal_rollback(scenario):
    s = scenario
    ready(s)
    s.observer.available = True
    first = next(iter(s.originals.values()))
    original = first.observe_activation

    def lose():
        original()
        s.observer.available = False

    first.observe_activation = lose
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    assert names(s).count("activate") == 1 and names(s).count("start") == 1
    s.sequence.rollback()
    s.sequence.close()
    assert names(s).count("restore") == 1


def test_callback_cannot_mutate_retained_member_graph_or_boot_policy(scenario):
    s = scenario

    def prepare(group, pods, boots):
        group["id"] = str(uuid4())
        pods.clear()
        boots.clear()

    s.observer.prepare = prepare
    ready(s)
    assert s.sequence.group == s.group and s.sequence.pods == s.pods
    assert s.sequence.boot_ids == s.boots


def test_deadline_reached_before_native_effect_does_not_extend_or_restart(scenario):
    s = scenario
    ready(s)
    s.time.now = datetime.fromisoformat(s.group["deadline"])
    s.observer.available = True
    with pytest.raises(ValueError):
        s.sequence.launch_once()
    assert "bind" not in names(s) and names(s).count("admit") == 1


def test_restart_refuses_existing_private_transcript_before_remote_actions(scenario):
    s = scenario
    before = list(s.events)
    with pytest.raises(FileExistsError):
        module.OriginalServingSequence(s.originals, s.observer, s.boots, s.path)
    assert before == s.events


@pytest.mark.parametrize("change", ["node", "observer", "boot", "pid", "thread", "clock"])
def test_original_adapter_or_owner_replacement_refuses_without_admission(
    scenario, change, monkeypatch
):
    s = scenario
    if change == "node":
        s.sequence.originals[next(iter(s.originals))] = list(s.originals.values())[1]
    elif change == "observer":
        s.sequence.observer = object()
    elif change == "boot":
        s.sequence.boot_ids[next(iter(s.boots))] = str(uuid4())
    elif change == "pid":
        monkeypatch.setattr(module.os, "getpid", lambda: s.sequence.pid + 1)
    elif change == "thread":
        monkeypatch.setattr(module.threading, "get_native_id", lambda: s.sequence.tid + 1)
    else:
        s.sequence.clock = lambda: s.now + timedelta(hours=1)
    with pytest.raises(ValueError):
        s.admission()
    assert "admit" not in names(s)


@pytest.mark.parametrize("lost_start_response", [False, True])
def test_existing_postgresql_api_worker_admission_reused_without_second_accounting_path(
    h, journey, tmp_path, lost_start_response
):
    """Real fresh DB/API/worker; all Kubernetes/NRI/native positives remain TEST."""
    row, profile, api, route, worker, _, _ = journey.case
    events, pods = [], []
    boots = {node["uid"]: str(uuid4()) for node in profile["runtime"]["nodes"]}

    class Node:
        def current(self):
            events.append("original-current")

        def bind(self, member):
            assert member["member_selector"]["pod_uid"] in {p["metadata"]["uid"] for p in pods}
            events.append("bind")

        def activate(self):
            events.append("activate")

        def observe_activation(self):
            events.append("activation-observed")

        def start(self):
            events.append("start")

        def stop(self):
            events.append("stop")

        def restore(self):
            events.append("restore")

        def restored_ready(self):
            events.append("restore-ready")

        def close(self):
            events.append("close")

    class Observer:
        def preflight(self):
            assert not posts(journey)
            events.append("preflight")

        def prepare(self, group, observed_pods, observed_boots):
            assert group["state"] == "Submitted" and group["lws_uid"]
            assert observed_pods == pods and observed_boots == boots
            events.append("observer-prepare")

        def ready(self, group, observed_pods, observed_boots):
            assert journey.owner.serving_group(row["id"])["id"] == group["id"]
            assert observed_pods == pods and observed_boots == boots
            events.append("observer-ready")
            return True

    sequence = module.OriginalServingSequence(
        {uid: Node() for uid in boots}, Observer(), boots, tmp_path / "integrated"
    )
    hashes = {
        "network_policy": module.digest(
            api.objects["/apis/networking.k8s.io/v1/namespaces/gp-serving-fixture/networkpolicies"][
                "items"
            ][0]["spec"]
        )
    }
    sequence.request_admission(
        journey.owner,
        journey.operator,
        row["id"],
        profile["profile_id"],
        row["revision"],
        {k: "integrated-" + k for k in ("reserve", "prepare", "route", "start")},
        draft(h),
        policy(h)["policy"],
        {k: v for k, v in route.items() if k not in LATE},
        network=journey.network,
        policy_hashes=hashes,
    )
    assert not sequence.observe_members_once(journey.owner, lambda _: pods)
    assert worker.once() and not worker.once()
    group = journey.owner.serving_group(row["id"])
    for rank, node in enumerate(profile["runtime"]["nodes"]):
        pods.append(
            dict(
                apiVersion="v1",
                kind="Pod",
                metadata=dict(
                    name="TEST-scheduled-" + str(rank),
                    uid=str(uuid4()),
                    namespace=group["binding"]["namespace"],
                    labels={
                        "gpu-platform.dev/group-attempt": group["id"],
                        "gpu-platform.dev/role": "leader" if rank == 0 else "worker",
                    },
                ),
                spec=dict(nodeName=node["name"]),
                status=dict(phase="Pending"),
            )
        )
    assert sequence.observe_members_once(journey.owner, lambda _: copy.deepcopy(pods))
    first_node = next(iter(sequence.originals.values()))
    if lost_start_response:

        def lost():
            events.append("start-response-lost")
            raise OSError("TEST native response lost")

        first_node.start = lost
        with pytest.raises(OSError):
            sequence.launch_once()
    else:
        assert sequence.launch_once()
    sequence.rollback()
    sequence.close()
    assert len(posts(journey)) == 4
    assert events.count("observer-prepare") == 1
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    assert journey.owner.serving_group(row["id"])["state"] == "Submitted"
    assert not query(h, "SELECT * FROM control.usage_intervals")
    assert not query(h, "SELECT * FROM control.serving_settlements")
