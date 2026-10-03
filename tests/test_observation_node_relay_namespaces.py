"""Split relay/API identity and lifecycle; fixtures are not native PSA/host authority."""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_evidence import canonical, digest
from test_observation_archive import archived  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_observation_node_relay_capture_check import API as CaptureAPI
from test_observation_node_relay_capture_check import captured  # noqa: F401
from test_observation_node_relay_lifecycle import (
    API,
    accepted,
    call,
    first_ready,
    head,
    native_client,
    terminal,
)
from test_observation_node_relay_source_check import Remote
from test_prepare_observation_node_relay import local, private_file, ready, retained  # noqa: F401

from scripts import check_observation_node_relay_capture as capture
from scripts import check_observation_node_relay_source as source
from scripts import prepare_observation_node_relay as prepare
from scripts import run_observation_node_relay as lifecycle


def split(local):
    _, reg, target = copy.deepcopy(local)
    target.update(
        relay_namespace="gpu-platform-pilot-system-v0201", relay_namespace_uid=str(uuid4())
    )
    ca = b"fixture CA, not native TLS"
    return prepare.render(
        target, reg, "fixture-namespace-token", ca, hashlib.sha256(ca).hexdigest(), str(uuid4())
    )


@pytest.fixture
def split_prepared(local, tmp_path):
    plan = split(local)
    directory = tmp_path / "split-plan"
    directory.mkdir(mode=0o700)
    private_file(directory / prepare.PLAN, canonical(plan))
    return directory, plan


def journal(prepared):
    return lifecycle.RelayJournal(prepared[0], prepared[1]["plan_sha256"])


def test_split_plan_pins_both_namespaces_and_only_exact_cross_namespace_peers(local):
    plan = split(local)
    assert plan["contract"] == prepare.SPLIT_CONTRACT
    assert prepare.validate(json.loads(canonical(plan)), plan["plan_sha256"]) == plan
    secret, egress, ingress, first, second = plan["objects"]
    api_ns, relay_ns = plan["target"]["namespace"], plan["target"]["relay_namespace"]
    assert [item["metadata"]["namespace"] for item in plan["objects"]] == [
        relay_ns,
        relay_ns,
        api_ns,
        relay_ns,
        relay_ns,
    ]
    peer = egress["spec"]["egress"][1]["to"][0]
    assert peer == {
        "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": api_ns}},
        "podSelector": {"matchLabels": plan["target"]["api_selector"]},
    }
    peer = ingress["spec"]["ingress"][0]["from"][0]
    assert peer == {
        "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": relay_ns}},
        "podSelector": egress["spec"]["podSelector"],
    }
    for pod in (first, second):
        spec = pod["spec"]
        assert spec["volumes"][1]["secret"]["secretName"] == secret["metadata"]["name"]
        assert spec["volumes"][-1]["hostPath"]["path"] == plan["host_outbox_path"]
        assert not spec["automountServiceAccountToken"]
        assert not spec["containers"][0]["securityContext"]["privileged"]
        assert "nvidia.com/gpu" not in spec["containers"][0]["resources"]["limits"]
        command = spec["containers"][0]["command"][4]
        assert 'target["namespace"]' in command and 'target["relay_namespace"]' not in command
        assert "fixture-namespace-token" not in command
        compile(command, "split-relay", "exec")


@pytest.mark.parametrize(
    "fault",
    [
        "missing-name",
        "missing-uid",
        "unsafe-name",
        "same-name",
        "same-uid",
        "cluster-uid",
        "invalid-uid",
        "bool-uid",
        "extra",
    ],
)
def test_incomplete_or_aliased_namespace_identity_rejected(local, fault):
    plan = split(local)
    target = plan["target"]
    registered = json.loads(base64.b64decode(plan["objects"][0]["data"]["registration.json"]))
    if fault.startswith("missing-"):
        target.pop("relay_namespace" if fault == "missing-name" else "relay_namespace_uid")
    elif fault == "unsafe-name":
        target["relay_namespace"] = "../other"
    elif fault == "same-name":
        target["relay_namespace"] = target["namespace"]
    elif fault == "same-uid":
        target["relay_namespace_uid"] = target["namespace_uid"]
    elif fault == "cluster-uid":
        target["relay_namespace_uid"] = target["cluster_uid"]
    elif fault == "invalid-uid":
        target["relay_namespace_uid"] = "invalid"
    elif fault == "bool-uid":
        target["relay_namespace_uid"] = True
    else:
        target["foreign_namespace_uid"] = str(uuid4())
    with pytest.raises(ValueError):
        prepare.validate_target(target, registered)


@pytest.mark.parametrize(
    "fault",
    [
        "secret",
        "pod",
        "ingress",
        "egress-peer",
        "ingress-peer",
        "wildcard",
        "privileged",
        "contract",
    ],
)
def test_rehashed_plan_cannot_move_credentials_or_widen_policy(local, fault):
    plan = split(local)
    api_ns, relay_ns = plan["target"]["namespace"], plan["target"]["relay_namespace"]
    if fault in {"secret", "pod", "ingress"}:
        index = {"secret": 0, "pod": 3, "ingress": 2}[fault]
        plan["objects"][index]["metadata"]["namespace"] = relay_ns if index == 2 else api_ns
    elif fault == "egress-peer":
        plan["objects"][1]["spec"]["egress"][1]["to"][0]["namespaceSelector"]["matchLabels"][
            "kubernetes.io/metadata.name"
        ] = relay_ns
    elif fault == "ingress-peer":
        plan["objects"][2]["spec"]["ingress"][0]["from"][0]["namespaceSelector"]["matchLabels"][
            "kubernetes.io/metadata.name"
        ] = api_ns
    elif fault == "wildcard":
        plan["objects"][2]["spec"]["ingress"][0]["from"][0]["podSelector"] = {}
    elif fault == "privileged":
        plan["objects"][3]["spec"]["containers"][0]["securityContext"]["privileged"] = True
    else:
        plan["contract"] = prepare.CONTRACT
    plan["plan_sha256"] = digest({k: v for k, v in plan.items() if k != "plan_sha256"})
    with pytest.raises(ValueError):
        prepare.validate(plan, plan["plan_sha256"])


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("verb", ["create", "get", "delete"])
def test_native_permission_uses_object_namespace_and_creation_binds_both(
    split_prepared, index, verb
):
    plan = split_prepared[1]
    target, item = plan["target"], plan["objects"][index]
    client, calls = native_client(target)
    client.current(target, item, verb, creation=verb == "create")
    review = next(json.loads(body) for args, body in calls if args[0] == "create")
    attr = review["spec"]["resourceAttributes"]
    assert attr["namespace"] == item["metadata"]["namespace"]
    assert attr["group"] == ("networking.k8s.io" if index in (1, 2) else "")
    assert (
        attr["resource"]
        == {0: "secrets", 1: "networkpolicies", 2: "networkpolicies", 3: "pods", 4: "pods"}[index]
    )
    read = {args[-1].rsplit("/", 1)[-1] for args, _ in calls if args[0] == "get"}
    expected = {"kube-system", item["metadata"]["namespace"]}
    if verb == "create":
        expected.update({target["namespace"], target["relay_namespace"], target["node"]})
    assert read == expected


@pytest.mark.parametrize(
    "fault", ["namespace", "namespace-deleting", "relay-namespace", "relay-namespace-deleting"]
)
def test_either_namespace_changed_blocks_creation_before_any_intent(split_prepared, fault):
    j = journal(split_prepared)
    api, _ = native_client(j.plan["target"], fault)
    try:
        with pytest.raises(ValueError, match="TargetChanged"):
            call(lifecycle.dry_run, api, j)
        assert head(j) == lifecycle.ZERO
        assert not any(s["intent"] for s in j.snapshot()["objects"])
    finally:
        j.close()


@pytest.mark.parametrize("index,fault", [(3, "namespace"), (2, "relay-namespace")])
def test_cleanup_does_not_require_the_other_namespace(split_prepared, index, fault):
    target = split_prepared[1]["target"]
    api, calls = native_client(target, fault)
    api.current(target, split_prepared[1]["objects"][index], "delete")
    assert not any(args[-1] == "/api/v1/nodes/" + target["node"] for args, _ in calls)


def test_foreign_namespace_rejected_before_subject_or_permission_request(split_prepared):
    target = split_prepared[1]["target"]
    item = copy.deepcopy(split_prepared[1]["objects"][3])
    item["metadata"]["namespace"] = "unapproved-third-namespace"
    api, calls = native_client(target)
    with pytest.raises(ValueError, match="TargetChanged"):
        api.current(target, item, "create", creation=True)
    assert not calls


def test_split_lifecycle_restart_and_reverse_uid_cleanup_preserve_private_input(split_prepared):
    j, api = journal(split_prepared), API()
    plan_bytes = (split_prepared[0] / prepare.PLAN).read_bytes()
    try:
        accepted(api, j)
        assert j.snapshot()["relay_restart_accepted"]
        j.close()
        j = journal(split_prepared)
        for _ in range(5):
            call(lifecycle.delete_next, api, j)
        assert j.snapshot()["cleanup_api_absence_verified"]
        assert not j.snapshot()["physical_release_verified"]
        assert [x[1] for x in api.calls if x[0] == "delete"] == [
            lifecycle.path(item) for item in reversed(j.items)
        ]
        assert not api.objects
        assert (split_prepared[0] / prepare.PLAN).read_bytes() == plan_bytes
        assert (
            b"fixture-namespace-token" not in (split_prepared[0] / lifecycle.JOURNAL).read_bytes()
        )
    finally:
        j.close()


@pytest.mark.parametrize("index", [0, 2, 3])
def test_lost_create_response_in_either_namespace_is_unknown_without_repost(split_prepared, index):
    j, api = journal(split_prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        for _ in range(index):
            call(lifecycle.create_next, api, j)
        api.fail_create = True
        with pytest.raises(OSError):
            call(lifecycle.create_next, api, j)
        created = sum(c[0] == "create" for c in api.calls)
        j.close()
        j = journal(split_prepared)
        for function in (lifecycle.create_next, lifecycle.delete_next):
            with pytest.raises(ValueError, match="UnknownCreateOutcome"):
                call(function, api, j)
        assert sum(c[0] == "create" for c in api.calls) == created
        assert not any(c[0] == "delete" for c in api.calls)
    finally:
        j.close()


def test_split_competing_operators_commit_one_intent_and_one_create(split_prepared):
    api, j = API(), journal(split_prepared)
    call(lifecycle.dry_run, api, j)
    expected = head(j)
    j.close()

    def create(_):
        own = journal(split_prepared)
        try:
            try:
                lifecycle.create_next(api, own, expected)
                return True
            except ValueError:
                return False
        finally:
            own.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(create, range(8)))
    assert sum(results) == sum(c[0] == "create" for c in api.calls) == 1


@pytest.mark.parametrize("action", ["dry-run", "create-next"])
def test_split_cli_requires_destination_flag_before_kubernetes(
    split_prepared, monkeypatch, capsys, action
):
    j = journal(split_prepared)
    try:
        if action == "create-next":
            call(lifecycle.dry_run, API(), j)
        expected = head(j)
    finally:
        j.close()
    monkeypatch.setattr(
        lifecycle, "RelayKubernetes", lambda *a, **k: pytest.fail("API before destination approval")
    )
    options = [
        "--directory",
        str(split_prepared[0]),
        "--plan-sha256",
        split_prepared[1]["plan_sha256"],
        "--expected-head",
        expected,
        "--kubeconfig",
        "unused-private-kubeconfig",
        "--approve-node-outbox-ack-writes-and-source-token-delivery",
    ]
    assert lifecycle.main([action, *options]) == 1
    output = capsys.readouterr()
    assert not output.out and "fixture-namespace-token" not in output.err
    assert json.loads(output.err) == {"error": "NodeRelayLifecycleFailed"}
    api = API()
    api.close = lambda: None
    monkeypatch.setattr(lifecycle, "RelayKubernetes", lambda *a, **k: api)
    assert (
        lifecycle.main([action, *options, "--approve-cross-namespace-source-token-delivery"]) == 0
    )
    output = capsys.readouterr()
    assert not output.err and "fixture-namespace-token" not in output.out


def test_source_cli_keeps_API_origin_and_signed_snapshot(
    local, split_prepared, monkeypatch, capsys
):
    remote = Remote(local)

    def factory(origin, token, **kwargs):
        assert (
            origin
            == "https://gpu-platform-api." + local[2]["namespace"] + ".svc.cluster.local:8443"
        )
        assert token == "fixture-namespace-token"
        assert kwargs["ca_sha256"] == split_prepared[1]["input_sha256"]["api-ca.pem"]
        return remote

    monkeypatch.setattr(source, "ObservationRemote", factory)
    assert (
        source.main(
            [
                "--directory",
                str(split_prepared[0]),
                "--plan-sha256",
                split_prepared[1]["plan_sha256"],
                "--ca-file",
                "fixture-only-ca",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["source_snapshot_verified"] and report["source_get_requests"] == len(remote.calls)
    assert not report["accounting_eligible"] and report["submitted"] == 0


def test_capture_scope_remains_historical_system_namespace(captured):
    _, receipt, _, target, plan, *_ = captured
    registered = json.loads(base64.b64decode(plan["objects"][0]["data"]["registration.json"]))
    pins = {
        **plan["target"],
        "relay_namespace": "gpu-platform-relay-fixture",
        "relay_namespace_uid": str(uuid4()),
    }
    ca = base64.b64decode(plan["objects"][0]["data"]["api-ca.pem"])
    split_plan = prepare.render(
        pins,
        registered,
        "fixture-namespace-token",
        ca,
        hashlib.sha256(ca).hexdigest(),
        str(uuid4()),
    )
    scope, _ = capture.bind(split_plan, receipt, target)
    assert not prepare.RELAY_KEYS.intersection(scope)
    assert scope["namespace"] == target["system_namespace"]
    assert scope["namespace_uid"] == target["system_namespace_uid"]
    api = CaptureAPI()
    report = capture.inspect(api, split_plan, receipt, target)
    assert report["managed_capture_api_scope_clear"]
    assert not report["write_authorization_granted"]


def test_prepare_reports_split_contract_without_exporting_credentials(local, tmp_path):
    plan = split(local)
    inputs = source.inputs(plan)
    target = private_file(tmp_path / "target.json", canonical(plan["target"]))
    paths = {name: private_file(tmp_path / name, raw) for name, raw in inputs.items()}
    result = prepare.prepare(
        target,
        paths["registration.json"],
        paths["source.token"],
        paths["api-ca.pem"],
        plan["input_sha256"]["api-ca.pem"],
        tmp_path / "output",
        plan["attempt_id"],
    )
    assert result["contract"] == prepare.SPLIT_CONTRACT
    assert result["plan_sha256"] == plan["plan_sha256"]
    assert not result["cluster_mutated"]
    assert "fixture-namespace-token" not in canonical(result).decode()


def test_split_original_fixture_ACK_restart_uses_same_API_and_preserves_central_accounting(
    h, ready
):
    directory, private, target, _, remote = ready
    target.update(
        relay_namespace="gpu-platform-pilot-system-v0201", relay_namespace_uid=str(uuid4())
    )
    original = retained(directory)
    tables = ("ledger", "usage_intervals", "credit_holds", "reservations", "quota_buckets")
    before = {table: query(h, f"SELECT * FROM control.{table}") for table in tables}
    calls = []

    def factory(origin, *args, **kwargs):
        assert (
            origin == "https://gpu-platform-api." + target["namespace"] + ".svc.cluster.local:8443"
        )
        calls.append(origin)
        return remote

    first = prepare.relay_existing(
        directory, private, target, 1, "0" * 64, expected_uid=os.geteuid(), remote_factory=factory
    )
    second = prepare.relay_existing(
        directory, private, target, 2, "0" * 64, expected_uid=os.geteuid(), remote_factory=factory
    )
    assert first["delivered"] == first["acknowledged"] == first["archive_witnesses"] == 3
    assert first["submitted"] == second["submitted"] == second["delivered"] == 0
    assert (
        first["after_database_sha256"]
        == second["before_database_sha256"]
        == second["after_database_sha256"]
    )
    assert len(calls) == 2 and original == retained(directory)
    assert before == {table: query(h, f"SELECT * FROM control.{table}") for table in tables}


@pytest.mark.parametrize("action", ["observe", "delete-next"])
def test_existing_split_objects_observation_and_cleanup_need_no_new_delivery_flag(
    split_prepared, monkeypatch, capsys, action
):
    j, api = journal(split_prepared), API()
    try:
        if action == "observe":
            first_ready(api, j)
            terminal(api, j, 3)
        else:
            accepted(api, j)
        expected = head(j)
    finally:
        j.close()
    api.close = lambda: None
    monkeypatch.setattr(lifecycle, "RelayKubernetes", lambda *a, **k: api)
    assert (
        lifecycle.main(
            [
                action,
                "--directory",
                str(split_prepared[0]),
                "--plan-sha256",
                split_prepared[1]["plan_sha256"],
                "--expected-head",
                expected,
                "--kubeconfig",
                "fixture-only-config",
                "--approve-node-outbox-ack-writes-and-source-token-delivery",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert not report["physical_release_verified"]


def test_relay_namespace_changed_in_private_plan_cannot_rebind_existing_history(split_prepared):
    j, api = journal(split_prepared), API()
    try:
        call(lifecycle.dry_run, api, j)
        initial = head(j)
        plan = copy.deepcopy(j.plan)
        plan["target"]["relay_namespace_uid"] = str(uuid4())
        private_file(split_prepared[0] / prepare.PLAN, canonical(plan))
        with pytest.raises(ValueError):
            lifecycle.create_next(api, j, initial)
        assert head(j) == initial and not api.objects
        assert not any(s["intent"] for s in j.snapshot()["objects"])
    finally:
        j.close()


@pytest.mark.parametrize("field", ["current_registration", "head_hash", "source_id"])
def test_split_source_snapshot_still_rejects_revocation_and_identity_drift(local, field):
    plan, remote = split(local), Remote(local)
    remote.session[field] = False if field == "current_registration" else "wrong-current-identity"
    with pytest.raises(ValueError):
        source.inspect(remote, plan)


def test_split_native_log_permission_uses_relay_namespace_and_both_current_UIDs(split_prepared):
    plan = split_prepared[1]
    api, calls = native_client(plan["target"])
    api.current(plan["target"], plan["objects"][3], "get", logs=True, creation=True)
    review = next(json.loads(body) for args, body in calls if args[0] == "create")
    assert review["spec"]["resourceAttributes"] == {
        "namespace": plan["target"]["relay_namespace"],
        "resource": "pods",
        "group": "",
        "verb": "get",
        "subresource": "log",
    }
