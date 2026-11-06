"""TEST Kubernetes namespace CAS; no real admission or physical authority."""

import copy
import json
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest

from scripts import prepare_serving_webhook_namespace as module

LABEL = "gpu-platform.dev/serving-test"


@pytest.fixture
def case(tmp_path):
    scope = str(uuid4())
    runtime = dict(
        namespace=dict(name="gpu-platform-p-test-scope", uid=str(uuid4())), scope_id=scope
    )
    ns = dict(
        apiVersion="v1",
        kind="Namespace",
        metadata=dict(
            **runtime["namespace"],
            resourceVersion="10",
            labels={
                "gpu-platform.dev/serving-scope": scope,
                "pod-security.kubernetes.io/enforce": "restricted",
            },
            annotations={"gpu-platform.dev/provisioning-owner": "TEST-original"},
        ),
        status=dict(phase="Active"),
    )
    rows = {"/api/v1/namespaces/" + runtime["namespace"]["name"]: ns}
    pins = dict(lws_webhooks=[])
    for kind, plural in (
        ("MutatingWebhookConfiguration", "mutatingwebhookconfigurations"),
        ("ValidatingWebhookConfiguration", "validatingwebhookconfigurations"),
    ):
        webhooks = [
            dict(
                name="TEST-" + resource,
                failurePolicy="Fail",
                namespaceSelector=dict(matchLabels={LABEL: "true"}),
                rules=[
                    dict(
                        apiGroups=[group],
                        apiVersions=["v1"],
                        operations=["CREATE"],
                        resources=[resource],
                        scope="Namespaced",
                    )
                ],
            )
            for group, resource in (("leaderworkerset.x-k8s.io", "leaderworkersets"), ("", "pods"))
        ]
        row = dict(
            apiVersion="admissionregistration.k8s.io/v1",
            kind=kind,
            metadata=dict(name="TEST-" + kind, uid=str(uuid4())),
            webhooks=webhooks,
        )
        rows["/apis/admissionregistration.k8s.io/v1/" + plural + "/" + row["metadata"]["name"]] = (
            row
        )
        pins["lws_webhooks"].append(
            dict(
                kind=kind,
                object=dict(name=row["metadata"]["name"], uid=row["metadata"]["uid"]),
                webhooks_sha256=digest(webhooks),
            )
        )

    class API:
        lost = False
        calls = []

        def request(self, method, path, **kwargs):
            self.calls.append((method, path))
            if method == "PATCH":
                assert kwargs["headers"] == {"Content-Type": "application/json-patch+json"}
                patch = kwargs["json"]
                assert [v["op"] for v in patch] == ["test", "test", "test", "add"]
                assert [v["value"] for v in patch[:3]] == [
                    ns["metadata"]["uid"],
                    ns["metadata"]["resourceVersion"],
                    ns["metadata"]["labels"],
                ]
                ns["metadata"]["labels"] = copy.deepcopy(patch[3]["value"])
                ns["metadata"]["resourceVersion"] = "11"
                if self.lost:
                    raise OSError("TEST committed PATCH response loss")
            return copy.deepcopy(rows[path])

    return API(), runtime, pins, ns, rows, tmp_path / "preparation"


def prepare(case, labels=None, authorize=lambda: True):
    api, runtime, pins, _, _, output = case
    return module.prepare(
        api, runtime, pins, {LABEL: "true"} if labels is None else labels, output, authorize
    )


def test_actual_readback_preserves_owner_psa_and_no_admission(case):
    api, _, _, ns, _, output = case
    before = copy.deepcopy(ns)
    answer = prepare(case)
    assert answer["current_namespace_webhook_coverage"] is True
    assert answer["admission_or_physical_or_accounting_authority"] is False
    assert ns["metadata"]["annotations"] == before["metadata"]["annotations"]
    assert ns["metadata"]["labels"] == {**before["metadata"]["labels"], LABEL: "true"}
    assert len([c for c in api.calls if c[0] == "PATCH"]) == 1
    assert json.loads((output / "patch-intent.json").read_bytes())["automatic_retry"] is False
    with pytest.raises(FileExistsError):
        prepare(case)


def test_already_selected_no_patch(case):
    api, _, _, ns, _, _ = case
    ns["metadata"]["labels"][LABEL] = "true"
    prepare(case)
    assert not any(c[0] == "PATCH" for c in api.calls)


def test_private_durable_output_without_precreated_local_directory(case):
    api, runtime, pins, _, _, _ = case
    with tempfile.TemporaryDirectory(
        prefix=".webhook-directory-test-", dir=Path(__file__).resolve().parents[1]
    ) as directory:
        output = Path(directory) / "first"
        assert module.prepare(api, runtime, pins, {LABEL: "true"}, output, lambda: True)[
            "current_namespace_webhook_coverage"
        ]
        assert (output / "patch-intent.json").is_file()
        before = list(api.calls)
        with pytest.raises(FileExistsError):
            module.prepare(api, runtime, pins, {LABEL: "true"}, output, lambda: True)
        assert api.calls == before


def test_output_replaced_during_authorization_cannot_patch(case):
    api, _, _, _, _, output = case

    def replaced():
        output.rename(output.parent / "original-preserved")
        output.mkdir(mode=0o700)
        return True

    with pytest.raises(ValueError):
        prepare(case, authorize=replaced)
    assert not any(c[0] == "PATCH" for c in api.calls)
    assert not list(output.iterdir())


def test_response_lost_original_plan_get_only_recovery(case):
    api, _, _, _, _, output = case
    api.lost = True
    with pytest.raises(OSError):
        prepare(case)
    before = len([c for c in api.calls if c[0] == "PATCH"])
    assert module.observe(api, output)["current_namespace_webhook_coverage"]
    assert module.observe(api, output)["current_namespace_webhook_coverage"]
    assert len([c for c in api.calls if c[0] == "PATCH"]) == before == 1


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "deleting",
        "inactive",
        "scope",
        "foreign-label",
        "webhook-uid",
        "webhook-hash",
        "selector",
        "rules",
        "ignore",
    ],
)
def test_current_selection_defects_never_patch(case, fault):
    api, _, pins, ns, rows, _ = case
    w = next(v for v in rows.values() if "webhooks" in v)
    if fault == "uid":
        ns["metadata"]["uid"] = str(uuid4())
    elif fault == "deleting":
        ns["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "inactive":
        ns["status"]["phase"] = "Terminating"
    elif fault == "scope":
        ns["metadata"]["labels"]["gpu-platform.dev/serving-scope"] = str(uuid4())
    elif fault == "foreign-label":
        ns["metadata"]["labels"][LABEL] = "false"
    elif fault == "webhook-uid":
        w["metadata"]["uid"] = str(uuid4())
    elif fault == "webhook-hash":
        w["webhooks"][0]["name"] = "changed"
    else:
        if fault == "selector":
            w["webhooks"][0]["namespaceSelector"]["matchLabels"]["other.test/required"] = "true"
        elif fault == "rules":
            w["webhooks"][0]["rules"][0]["operations"] = ["UPDATE"]
        else:
            w["webhooks"][0]["failurePolicy"] = "Ignore"
        pins["lws_webhooks"][0]["webhooks_sha256"] = digest(w["webhooks"])
    with pytest.raises(ValueError):
        prepare(case)
    assert not any(c[0] == "PATCH" for c in api.calls)


@pytest.mark.parametrize(
    "key",
    [
        "pod-security.kubernetes.io/enforce",
        "kubernetes.io/metadata.name",
        "gpu-platform.dev/serving-scope",
        "other.test/not-in-selectors",
        "invalid-key",
    ],
)
def test_no_unapproved_psa_owner_or_unrelated_labels(case, key):
    api = case[0]
    with pytest.raises(ValueError):
        prepare(case, {key: "true"})
    assert not any(c[0] == "PATCH" for c in api.calls)


@pytest.mark.parametrize("fault", ["denial", "UID", "RV", "labels"])
def test_current_authorization_and_namespace_cas_race(case, fault):
    api, _, _, ns, _, _ = case

    def authorize():
        if fault == "UID":
            ns["metadata"]["uid"] = str(uuid4())
        elif fault == "RV":
            ns["metadata"]["resourceVersion"] = "12"
        elif fault == "labels":
            ns["metadata"]["labels"]["other.test/race"] = "true"
        return fault != "denial"

    with pytest.raises(ValueError):
        prepare(case, authorize=authorize)
    assert not any(c[0] == "PATCH" for c in api.calls)


def test_recovery_rejects_replacement_or_owner_change(case):
    _, _, _, ns, _, output = case
    prepare(case)
    ns["metadata"]["annotations"]["gpu-platform.dev/provisioning-owner"] = "foreign"
    with pytest.raises(ValueError):
        module.observe(case[0], output)
