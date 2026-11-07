"""Two-node TEST graphs/identities, never native allocation/fence authority."""

import copy
import json

import pytest
from gpu_platform_agent.nri_prospective_registration import prepare_prospective_registration
from gpu_platform_evidence import canonical, digest
from test_nri_live_registration import kubernetes_snapshot
from test_nri_s1_live_session_lifecycle import (
    API,
    SUBJECT,
    create_session,
    create_to_stage,
    delete_all,
    observe_stage,
    reopen,
    session_terminal,
    stage_terminal,
)
from test_render_nri_s1_live_session import fixture

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import render_nri_s1_live_session as render


def pair(tmp_path, profile=render.NODE_SCOPED_IDENTITY, capture_budget_seconds=None):
    result = []
    shared = None
    for arch, name in (("amd64", "workstation1"), ("arm64", "spark-6bd6")):
        root = tmp_path / arch
        root.mkdir(mode=0o700)
        target, values, options = fixture(root)
        target.update(contract="gpu-platform-nri-s1-pilot-target/v3", architecture=arch, node=name)
        values["node"]["name"] = name
        if shared is None:
            shared = copy.deepcopy((target, values))
        else:
            for field in ("cluster_uid", "system_namespace_uid", "trial_namespace_uid"):
                target[field] = shared[0][field]
            values["cluster_uid"] = target["cluster_uid"]
            for field in ("namespace", "group", "pods", "manifest_sha256"):
                values[field] = copy.deepcopy(shared[1][field])
        options["target_file"].write_bytes(canonical(target))
        impact = json.loads(options["host_impact_file"].read_bytes())
        impact.update(
            target_digest=digest(target),
            cluster_uid=target["cluster_uid"],
            system_namespace_uid=target["system_namespace_uid"],
            trial_namespace_uid=target["trial_namespace_uid"],
        )
        impact["helper"]["node"] = name
        options["host_impact_file"].write_bytes(canonical(impact))
        snapshot = kubernetes_snapshot(values)
        snapshot.update(cluster_uid=values["cluster_uid"], group_state="Submitted")
        snapshot["expected_pods"] = [
            {k: p[k] for k in ("rank", "name", "uid", "node")} for p in values["pods"]
        ]
        snapshot["lws"]["status"] = {"conditions": [{"type": "Available", "status": "False"}]}
        for pod in snapshot["pods"]:
            pod["status"] = {"phase": "Pending"}
        directory = root / "prospective"
        principal = f"system:serviceaccount:{target['system_namespace']}:{render.observer_service_account(target, profile)}"
        prepare_prospective_registration(
            directory, build_digest=values["build_digest"], principal=principal, **snapshot
        )
        options.update(source_directory=directory, identity_profile=profile)
        if capture_budget_seconds is not None:
            options["capture_budget_seconds"] = capture_budget_seconds
        plan = root / "plan"
        receipt = render.render_plan(plan, **options)
        journal_directory = root / "journal"
        journal_directory.mkdir(mode=0o700)
        journal = lifecycle.LiveSessionLifecycleJournal(journal_directory, plan, options, SUBJECT)
        api = API(target)
        api.node["status"]["nodeInfo"]["architecture"] = arch
        result.append((target, options, plan, journal_directory, journal, api, receipt))
    objects = {}
    for row in result:
        row[5].objects = objects
    return result


def test_legacy_two_nodes_collide_before_second_create_intent(tmp_path):
    first, second = pair(tmp_path, render.LEGACY_IDENTITY)
    try:
        assert (
            first[4].plan[0]["metadata"]["name"]
            == second[4].plan[0]["metadata"]["name"]
            == "boundary-observer1"
        )
        lifecycle.create_next_object(first[5], first[4], expected_subject=SUBJECT)
        with pytest.raises(ValueError, match="LiveSessionLifecycleNameConflict"):
            lifecycle.create_next_object(second[5], second[4], expected_subject=SUBJECT)
        assert second[4].snapshot()["created_count"] == 0
        assert not any(m == "POST" for m, _ in second[5].calls)
        delete_all(first[5], first[4])
    finally:
        first[4].close()
        second[4].close()


def test_node_scoped_two_sources_are_disjoint_without_broader_RBAC(tmp_path):
    first, second = pair(tmp_path)
    try:
        identities = [
            {lifecycle._identity(item) for item in row[4].plan} for row in (first, second)
        ]
        assert identities[0].isdisjoint(identities[1])
        assert first[0]["system_namespace_uid"] == second[0]["system_namespace_uid"]
        assert first[6]["contract"] == second[6]["contract"] == render.NODE_SCOPED_RECEIPT_CONTRACT
        for row in (first, second):
            target, options, _, _, journal, _, receipt = row
            name = render.observer_service_account(target, render.NODE_SCOPED_IDENTITY)
            assert (
                receipt["observer_service_account"] == name
                and journal.plan[0]["metadata"]["name"] == name
            )
            role = journal.plan[2]
            assert role["rules"][0] == {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": [target["node"]],
                "verbs": ["get"],
            }
            assert journal.plan[3]["subjects"] == [
                {"kind": "ServiceAccount", "name": name, "namespace": target["system_namespace"]}
            ]
            assert journal.plan[-1]["spec"]["serviceAccountName"] == name
            assert journal.plan[-2]["spec"]["activeDeadlineSeconds"] == 60
            assert (
                journal.plan[-1]["spec"]["activeDeadlineSeconds"]
                == render.NODE_SCOPED_POD_DEADLINE_SECONDS
                == 150
            )
            args = journal.plan[-1]["spec"]["containers"][0]["args"]
            assert args[args.index("--duration-seconds") + 1] == "100"
            assert receipt["observation_duration_seconds"] == 100
            binding = json.loads((options["source_directory"] / "binding.json").read_bytes())
            assert binding["historical_coverage"] is False and all(
                "container_id" not in p for p in binding["pods"]
            )
            assert (
                render.verify_directory(row[2], **options)["receipt_sha256"]
                == receipt["receipt_sha256"]
            )
    finally:
        first[4].close()
        second[4].close()


@pytest.mark.parametrize("kind", ["bounded", "legacy-duration", "legacy-closed", "unplanned-gap"])
def test_node_profile_capture_window_preserves_gap_without_legacy_relabel(tmp_path, kind):
    first, second = pair(tmp_path)
    try:
        target, _, _, _, journal, api, _ = first
        create_to_stage(api, journal)
        stage_terminal(api, journal)
        observe_stage(api, journal)
        create_session(api, journal)
        session_terminal(api, journal)
        key = (target["system_namespace"], journal.plan[-1]["metadata"]["name"], "observer")
        report = json.loads(api.logs[key])
        if kind != "legacy-closed":
            report.update(
                state="Gap",
                gap_reason="LocalClose",
                sequence=3,
                observation_end="DurationElapsed",
                duration_seconds=100,
            )
        if kind == "legacy-duration":
            report["duration_seconds"] = 30
        if kind == "unplanned-gap":
            report["gap_reason"] = "TransportClosed"
        api.logs[key] = json.dumps(report) + "\n"
        result = lifecycle.observe_session(api, journal, expected_subject=SUBJECT)
        assert result["session_api_terminal_success"] is (kind == "bounded")
        assert journal.snapshot()["physical_or_gpu_release_verified"] is False
        assert journal.snapshot()["accounting_or_credit_authority"] is False
        assert report["state"] == ("Closed" if kind == "legacy-closed" else "Gap")
    finally:
        first[4].close()
        second[4].close()


@pytest.mark.parametrize("budget", [1, 360, 480, 600])
def test_explicit_capture_budget_is_pinned_across_render_reopen_and_terminal(tmp_path, budget):
    first, second = pair(tmp_path, capture_budget_seconds=budget)
    try:
        target, options, plan, directory, journal, api, receipt = first
        assert receipt["observation_duration_seconds"] == budget
        assert receipt["pod_deadline_seconds"] == budget + 50
        args = journal.plan[-1]["spec"]["containers"][0]["args"]
        assert args[args.index("--duration-seconds") + 1] == str(budget)
        # No broader identity/RBAC/host destination or reconstructible native authority.
        assert journal.plan[2]["rules"][0]["resourceNames"] == [target["node"]]
        assert not receipt["allocation_or_fence_authority"]
        journal.close()
        journal = reopen(options, plan, directory)
        first = (*first[:4], journal, *first[5:])
        assert (
            render.verify_directory(plan, **options)["receipt_sha256"] == receipt["receipt_sha256"]
        )
        for bad in (None, budget - 1, budget + 1):
            changed = dict(options)
            if bad is None:
                changed.pop("capture_budget_seconds")
            else:
                changed["capture_budget_seconds"] = bad
            with pytest.raises(ValueError):
                render.verify_directory(plan, **changed)
        create_to_stage(api, journal)
        stage_terminal(api, journal)
        observe_stage(api, journal)
        create_session(api, journal)
        session_terminal(api, journal)
        key = (target["system_namespace"], journal.plan[-1]["metadata"]["name"], "observer")
        report = json.loads(api.logs[key])
        report.update(
            state="Gap",
            gap_reason="LocalClose",
            sequence=3,
            observation_end="DurationElapsed",
            duration_seconds=budget,
        )
        api.logs[key] = json.dumps(report) + "\n"
        assert lifecycle.observe_session(api, journal, expected_subject=SUBJECT)[
            "session_api_terminal_success"
        ]
        assert not journal.snapshot()["physical_or_gpu_release_verified"]
    finally:
        first[4].close()
        second[4].close()


@pytest.mark.parametrize("budget", [0, -1, 601, True, 1.0, "360"])
def test_capture_budget_rejects_invalid_or_legacy_override_before_source_io(tmp_path, budget):
    with pytest.raises(ValueError, match="LiveSessionCaptureBudgetInvalid"):
        render.observation_duration(render.NODE_SCOPED_IDENTITY, budget)
    assert not list(tmp_path.iterdir())


def test_legacy_capture_budget_and_cli_options_do_not_rewrite_old_history():
    from argparse import Namespace

    assert render.observation_duration() == 30
    assert render.observation_duration(render.NODE_SCOPED_IDENTITY) == 100
    with pytest.raises(ValueError, match="LiveSessionCaptureBudgetInvalid"):
        render.observation_duration(render.LEGACY_IDENTITY, 360)
    args = Namespace(
        **dict.fromkeys(
            (
                "source_directory",
                "target",
                "host_impact",
                "attempt_id",
                "image_ref",
                "image_id",
                "api_server",
                "api_ca_sha256",
                "identity_profile",
                "capture_budget_seconds",
            )
        )
    )
    assert "capture_budget_seconds" not in render._options(args)
    assert "capture_budget_seconds" not in lifecycle._journal_options(args)
    args.capture_budget_seconds = 480
    assert render._options(args)["capture_budget_seconds"] == 480
    assert lifecycle._journal_options(args)["capture_budget_seconds"] == 480


def test_two_node_current_loss_restart_cleanup_never_deletes_other_source(tmp_path):
    first, second = pair(tmp_path)
    try:
        for row in (first, second):
            target, options, plan, directory, journal, api, _ = row
            api.get_response_loss = "ServiceAccount"
            with pytest.raises(OSError):
                lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
            journal.close()
            row_list = list(row)
            journal = row_list[4] = reopen(options, plan, directory)
            if row is first:
                first = tuple(row_list)
            else:
                second = tuple(row_list)
            lifecycle.reconcile_create_response(api, journal, expected_subject=SUBJECT)
            while journal.snapshot()["created_count"] <= lifecycle.STAGE_INDEX:
                lifecycle.create_next_object(api, journal, expected_subject=SUBJECT)
            stage_terminal(api, journal)
            observe_stage(api, journal)
            create_session(api, journal)
            session_terminal(api, journal)
            key = (target["system_namespace"], journal.plan[-1]["metadata"]["name"], "observer")
            report = json.loads(api.logs[key])
            report.update(
                state="Gap",
                gap_reason="LocalClose",
                sequence=3,
                observation_end="DurationElapsed",
                duration_seconds=render.NODE_SCOPED_DURATION_SECONDS,
            )
            api.logs[key] = json.dumps(report) + "\n"
            lifecycle.observe_session(api, journal, expected_subject=SUBJECT)
        other = {
            lifecycle._path(item): copy.deepcopy(second[5].objects[lifecycle._path(item)])
            for item in second[4].plan
        }
        delete_all(first[5], first[4])
        assert first[4].snapshot()["api_objects_cleanup_complete"]
        assert {path: second[5].objects[path] for path in other} == other
        assert second[4].snapshot()["accounting_or_credit_authority"] is False
        delete_all(second[5], second[4])
        assert second[5].objects == {}
    finally:
        first[4].close()
        second[4].close()


@pytest.mark.parametrize("profile", [None, True, [], "arbitrary-sa", "node-observer-v3"])
def test_identity_profile_is_closed_without_effects(profile):
    with pytest.raises(ValueError, match="LiveSessionIdentityProfileInvalid"):
        render.observer_service_account({"node_uid": "ignored"}, profile)


@pytest.mark.parametrize("kind", ["principal", "subject", "receipt", "profile", "legacy-timeout"])
def test_node_profile_mismatch_or_relabel_refuses_without_adoption(tmp_path, kind):
    first, second = pair(tmp_path)
    try:
        target, options, plan, directory, journal, _, _ = first
        before = (directory / "live-session-lifecycle.sqlite").read_bytes()
        if kind == "principal":
            options = {**options, "identity_profile": render.LEGACY_IDENTITY}
            with pytest.raises(ValueError):
                render.verify_directory(plan, **options)
        elif kind in {"subject", "legacy-timeout"}:
            values = render._inputs(**options)
            items = copy.deepcopy(journal.plan)
            if kind == "subject":
                items[3]["subjects"][0]["name"] = "boundary-observer1"
            else:
                items = render._build(values, gate_timeout_seconds=1)
            with pytest.raises(ValueError, match="LiveSessionPlanInvalid"):
                render.validate_plan(items, values)
        else:
            receipt = json.loads((plan / "receipt.json").read_bytes())
            if kind == "receipt":
                receipt["observer_service_account"] = "boundary-observer1"
            else:
                receipt["contract"] = render.RECEIPT_CONTRACT
            (plan / "receipt.json").write_bytes(canonical(receipt))
            with pytest.raises(ValueError, match="LiveSessionReceiptInvalid"):
                render.verify_directory(plan, **options)
        assert (directory / "live-session-lifecycle.sqlite").read_bytes() == before
    finally:
        first[4].close()
        second[4].close()
