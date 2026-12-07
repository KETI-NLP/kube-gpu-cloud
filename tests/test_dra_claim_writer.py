import copy
import json
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import dra_claim_writer as writer
from gpu_platform_evidence import digest
from gpu_platform_evidence.dra_allocator_transition import writer_transition
from gpu_platform_evidence.dra_claim import checkpoint_proof, verify_prepared


class Server:
    def __init__(self, objects):
        self.objects = objects
        self.writes = 0
        self.lose_response = False

    def request(self, method, path, body=None, *, patch=False):
        value = self.objects[path]
        if method == "PATCH":
            for op in body:
                keys = op["path"].split("/")[1:]
                holder = value["metadata"] if len(keys) == 2 else value
                if op["op"] == "test":
                    assert holder[keys[-1]] == op["value"]
                else:
                    holder[keys[-1]] = op["value"]
            self.advance(value)
        return copy.deepcopy(value)

    @staticmethod
    def advance(value):
        value["metadata"]["resourceVersion"] = str(int(value["metadata"]["resourceVersion"]) + 1)

    def put_status(self, path, body):
        current = self.objects[path.removesuffix("/status")]
        assert current["metadata"]["resourceVersion"] == body["metadata"]["resourceVersion"]
        current["status"] = copy.deepcopy(body["status"])
        self.advance(current)
        self.writes += 1
        if self.lose_response:
            raise TimeoutError()
        return 200, copy.deepcopy(current)


def setup_claim():
    raw = json.loads((Path(__file__).parent / "fixtures/dra/driver-v0.5.1.json").read_bytes())
    who = raw["identity"]
    uid = lambda: str(uuid4())  # noqa: E731
    plan = dict(
        action="initialize",
        namespace="work",
        namespace_uid=uid(),
        actor="test-writer",
        deployment_id=uid(),
        scope_id=uid(),
        lws_uid=uid(),
        claim_name="gpu-claim",
        pod_name="engine",
        identity=who,
        driver_public_key=raw["publicKey"],
        system_namespace="system",
        template_uid=uid(),
        policy_name="scoped",
        policy_uid=uid(),
        binding_uid=uid(),
        sliceName="slice",
        output_uid=uid(),
    )
    plan["nodes"] = {
        who["pool"]: dict(
            boot_id=who["bootID"],
            gpu_uuid=who["deviceUUID"],
            driver_public_key=raw["publicKey"],
            slice_uid=uid(),
        )
    }
    policy = {"failurePolicy": "Fail"}
    plan["policy_sha256"] = digest(policy)
    owner = dict(controller=True, apiVersion="v1", kind="Pod", uid=who["podUID"], name="engine")
    meta = dict(
        uid=who["claimUID"],
        name=plan["claim_name"],
        namespace="work",
        resourceVersion="31",
        ownerReferences=[owner],
        annotations={"gpu-platform.io/claim-lifecycle": "v1"},
    )
    # The real kubelet consumes the same Pod-owned request template.
    spec = {"devices": {"requests": [{"name": "gpu"}]}}
    objects = {
        "/apis/authentication.k8s.io/v1/selfsubjectreviews": {
            "status": {"userInfo": {"username": plan["actor"], "uid": uid()}}
        },
        "/api/v1/namespaces/work": {"metadata": {"uid": plan["namespace_uid"]}},
        writer.API + "/namespaces/work/resourceclaims/gpu-claim": {
            "apiVersion": "resource.k8s.io/v1",
            "kind": "ResourceClaim",
            "metadata": meta,
            "spec": spec,
        },
        writer.API + "/namespaces/work/resourceclaimtemplates/user-serving-full-gpu": {
            "metadata": {"uid": plan["template_uid"]},
            "spec": {"spec": spec},
        },
        "/api/v1/namespaces/work/pods/engine": {
            "metadata": {
                "uid": who["podUID"],
                "ownerReferences": [
                    dict(
                        apiVersion="leaderworkerset.x-k8s.io/v1",
                        controller=True,
                        kind="LeaderWorkerSet",
                        name="lws",
                        uid=plan["lws_uid"],
                    )
                ],
            },
            "spec": {
                "nodeSelector": {"kubernetes.io/hostname": who["pool"]},
                "resourceClaims": [
                    {"name": "gpu", "resourceClaimTemplateName": "user-serving-full-gpu"}
                ],
            },
            "status": {
                "resourceClaimStatuses": [{"name": "gpu", "resourceClaimName": plan["claim_name"]}]
            },
        },
        "/apis/leaderworkerset.x-k8s.io/v1/namespaces/work/leaderworkersets/lws": {
            "metadata": {"uid": plan["lws_uid"]}
        },
        writer.API + "/resourceslices/slice": {
            "metadata": {"uid": plan["nodes"][who["pool"]]["slice_uid"]},
            "spec": {
                "pool": {"name": who["pool"]},
                "nodeName": who["pool"],
                "driver": "gpu.nvidia.com",
                "devices": [
                    {
                        "name": "gpu-0",
                        "attributes": {
                            "type": {"string": "gpu"},
                            "uuid": {"string": who["deviceUUID"]},
                        },
                    }
                ],
            },
        },
        "/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies/scoped": {
            "metadata": {"uid": plan["policy_uid"], "generation": 1},
            "spec": policy,
            "status": {"observedGeneration": 1, "typeChecking": {}},
        },
        "/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicybindings/scoped": {
            "metadata": {"uid": plan["binding_uid"]},
            "spec": {"policyName": "scoped", "validationActions": ["Deny"]},
        },
    }
    for phase in ("grant", "return"):
        objects["/api/v1/namespaces/system/configmaps/gp-dra-" + phase + "-" + who["claimUID"]] = {
            "metadata": {"uid": plan["output_uid"], "resourceVersion": "1"}
        }
    return Server(objects), plan, raw


@pytest.mark.parametrize("lost", [False, True])
def test_first_party_response_and_replay(lost, tmp_path, monkeypatch):
    kube, plan, raw = setup_claim()
    pins = writer.run(kube, plan, tmp_path)
    who = raw["identity"]
    plan.update(action="grant", writer_public_key=pins["writer_public_key"])
    monkeypatch.setattr(writer, "now", lambda: "2023-11-14T22:13:20.001000+00:00")
    kube.lose_response = lost
    if lost:
        with pytest.raises(TimeoutError):
            writer.run(kube, plan, tmp_path)
        with pytest.raises(ValueError):
            writer.run(kube, plan, tmp_path)
        assert not (tmp_path / (who["claimUID"] + ".grant.json")).exists() and kube.writes == 1
        return
    op = verify_prepared(raw["opened"], who, raw["publicKey"])
    for closed in (False, True):
        phase = "return" if closed else "grant"
        proof = checkpoint_proof(
            raw["checkpoint" if closed else "opened"],
            who,
            raw["publicKey"],
            prepared_signature_sha=op["preparedSignatureSHA"] if closed else None,
        )
        if closed:
            plan.update(action=phase, driver_return=proof)
            monkeypatch.setattr(writer, "now", lambda: "2023-11-14T22:13:25.001000+00:00")
            with pytest.raises(ValueError):
                writer.run(kube, plan | {"driver_public_key": "00" * 32}, tmp_path)
            original_request = kube.request

            def competing_finalizer_removal(
                method, path, body=None, *, patch=False, _orig=original_request
            ):
                if method == "PATCH" and body[-1]["path"] == "/metadata/finalizers":
                    from gpu_platform_agent.kubernetes_http import KubernetesError

                    kube.advance(kube.objects[path])
                    kube.request = _orig
                    raise KubernetesError(422)
                return _orig(method, path, body, patch=patch)

            kube.request = competing_finalizer_removal
        result = writer.run(kube, plan, tmp_path)
        assert writer.run(kube, plan, tmp_path) == result
        record = writer.replay(tmp_path / f"{who['claimUID']}.{phase}.json")
        authority = pins | dict(lws_uid=plan["lws_uid"], claim_name=plan["claim_name"])
        transition = writer_transition(
            record["receipt"],
            record["before"],
            authority,
            proof,
            who,
            raw["publicKey"],
            closed=closed,
        )
        assert transition["acknowledged_at"] == writer.now()
        assert kube.writes == (2 if closed else 1)


@pytest.mark.parametrize("unrestricted_alternative", [False, True])
def test_lws_required_node_affinity(unrestricted_alternative, tmp_path):
    kube, plan, raw = setup_claim()
    pin = writer.run(kube, plan, tmp_path)
    plan.update(action="grant", writer_public_key=pin["writer_public_key"])
    spec = kube.objects["/api/v1/namespaces/work/pods/engine"]["spec"]
    spec["nodeSelector"] = {"kubernetes.io/os": "linux"}
    term = {
        "matchFields": [
            {"key": "metadata.name", "operator": "In", "values": [raw["identity"]["pool"]]}
        ]
    }
    terms = (
        [term, {"matchExpressions": [{"key": "kubernetes.io/os", "operator": "Exists"}]}]
        if unrestricted_alternative
        else [term]
    )
    spec["affinity"] = {
        "nodeAffinity": {
            "requiredDuringSchedulingIgnoredDuringExecution": {"nodeSelectorTerms": terms}
        }
    }
    if unrestricted_alternative:
        with pytest.raises(ValueError):
            writer.run(kube, plan, tmp_path)
        assert kube.writes == 0
    else:
        assert writer.run(kube, plan, tmp_path)["action"] == "grant"
        assert kube.writes == 1


def test_grant_retries_after_precommit_422_rejection(tmp_path):
    from gpu_platform_agent.kubernetes_http import KubernetesError

    kube, plan, raw = setup_claim()
    pins = writer.run(kube, plan, tmp_path)
    plan.update(action="grant", writer_public_key=pins["writer_public_key"])
    real_put = kube.put_status

    def reject_422(path, body):
        kube.put_status = real_put
        raise KubernetesError(422)

    kube.put_status = reject_422
    with pytest.raises(KubernetesError):
        writer.run(kube, plan, tmp_path)
    assert kube.writes == 0
    # Retrying identical grant plan succeeds when ResourceClaim status remained empty.
    result = writer.run(kube, plan, tmp_path)
    assert result["action"] == "grant" and kube.writes == 1


@pytest.mark.parametrize("absent", [False, True])
def test_cancel_unallocated_removes_finalizer_or_records_absence(absent, tmp_path):
    from gpu_platform.application.serving_incident_claim_cancel import verify_unallocated_cancel
    from gpu_platform_agent.kubernetes_http import KubernetesError

    kube, plan, raw = setup_claim()
    pins = writer.run(kube, plan, tmp_path)
    who = raw["identity"]
    claim_path = writer.API + "/namespaces/work/resourceclaims/gpu-claim"
    slot_path = f"/api/v1/namespaces/system/configmaps/gp-dra-cancel-{who['claimUID']}"
    kube.objects[slot_path] = {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": {
            "uid": plan["output_uid"],
            "name": f"gp-dra-cancel-{who['claimUID']}",
            "resourceVersion": "1",
        },
    }
    if absent:
        del kube.objects[claim_path]
        orig_req = kube.request

        def req_404(method, path, body=None, *, patch=False):
            if path == claim_path:
                raise KubernetesError(404)
            return orig_req(method, path, body, patch=patch)

        kube.request = req_404
    else:
        claim = kube.objects[claim_path]
        claim["metadata"]["deletionTimestamp"] = "2026-12-06T12:00:00Z"
        claim["metadata"]["finalizers"] = [writer.FINALIZER]

    iid = str(uuid4())
    cancel_plan = dict(
        plan,
        action="cancel",
        unallocated=True,
        incident_id=iid,
        writer_public_key=pins["writer_public_key"],
    )
    res = writer.run(kube, cancel_plan, tmp_path)
    assert res["action"] == "cancel"
    record = writer.replay(tmp_path / f"{who['claimUID']}.cancel.json")
    body = verify_unallocated_cancel(record, pins, plan["claim_name"], who, plan["lws_uid"], iid)
    if absent:
        assert body["action"] == "cancel-unallocated-absent" and body["http_status"] == 404
    else:
        assert body["action"] == "cancel-unallocated" and body["finalizer_removed"] is True
        assert writer.FINALIZER not in kube.objects[claim_path]["metadata"]["finalizers"]
