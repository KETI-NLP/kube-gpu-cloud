import json
import subprocess
from uuid import uuid4

import pytest

from scripts import prepare_runtime_controller_input as inputs


@pytest.mark.parametrize("lost_reply", [False, True])
def test_publish_reads_back_committed_input_without_replacing_it(monkeypatch, tmp_path, lost_reply):
    namespace = "control"
    request = {"deployment_id": str(uuid4())}
    request_uid = str(uuid4())
    config = {
        "s1_request_uid": request_uid,
        "declaration": {"request": request},
        "node_identity_release": {
            "release": "original-start",
            "start_accounts": {"node-a": {}, "node-b": {}},
        },
    }
    secret = {
        "metadata": {"name": "input", "namespace": namespace},
        "type": "Opaque",
        "immutable": True,
        "data": {"controller.json": "e30="},
    }
    monkeypatch.setattr(inputs, "input_secret", lambda *_: (config, secret, "digest"))
    current = {
        "kind": "ConfigMap",
        "metadata": {
            "name": "gp-s1-" + request["deployment_id"],
            "namespace": namespace,
            "uid": request_uid,
        },
        "data": {"request.json": json.dumps(request)},
    }
    created = []
    release = "preparation"

    def run(args, body=None):
        if "--raw" in args:
            if "/jobs?" in args[-1]:
                assert args[-1].endswith(
                    "gpu-platform.dev%2Foriginal-start%3D" + request["deployment_id"]
                )
                return json.dumps(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "namespace": namespace,
                                    "annotations": {
                                        "meta.helm.sh/release-namespace": namespace,
                                        "meta.helm.sh/release-name": release,
                                    },
                                },
                                "spec": {
                                    "template": {
                                        "spec": {"nodeSelector": {"kubernetes.io/hostname": node}}
                                    }
                                },
                            }
                            for node in ("node-a", "node-b")
                        ]
                    }
                ).encode()
            return json.dumps(current).encode()
        if "create" in args:
            assert not created
            obj = json.loads(body)
            obj["metadata"]["uid"] = str(uuid4())
            created.append(obj)
            if lost_reply:
                raise subprocess.CalledProcessError(1, args)
            return b"secret/input"
        assert "get" in args and "secret" in args
        return json.dumps(created[0]).encode() if created else b""

    with pytest.raises(ValueError, match="OriginalStartReporterReleaseChanged"):
        inputs.publish(tmp_path, namespace, run)
    assert not created
    release = "original-start"
    first = inputs.publish(tmp_path, namespace, run)
    assert inputs.publish(tmp_path, namespace, run) == first
    assert first["uid"] == created[0]["metadata"]["uid"]
    created[0]["data"]["controller.json"] = "changed"
    with pytest.raises(ValueError):
        inputs.publish(tmp_path, namespace, run)
    current["data"]["result.json"] = "{}"
    with pytest.raises(ValueError):
        inputs.publish(tmp_path, namespace, run)


@pytest.mark.parametrize("denied", [None, "gateway-client"])
def test_route_preflight_uses_issued_manager_for_each_pinned_policy(denied):
    from base64 import b64encode
    from datetime import UTC, datetime, timedelta

    request = {"deployment_id": "dep", "scope_id": "scope", "namespace_uid": "work-uid"}
    account = {"name": "manager", "uid": "manager-uid"}
    access = {"name": "issued", "uid": "issued-uid", "accounts": {"management": account}}
    spaces = {"network": "work", "engine": "work", "gateway-client": "gateway"}
    pins = {
        role: {"name": name, "uid": name + "-uid"}
        for role, name in zip(
            ("network_policy", "gateway_policy", "client_policy"), spaces, strict=True
        )
    }
    config = dict(
        declaration={"request": request},
        admission={"route_pins": pins},
        access_secret_uid=access["uid"],
        s1_request_uid="request-uid",
    )
    placement = dict(
        deployment_id="dep",
        runtime=dict(
            scope_id="scope",
            namespace={"name": "work", "uid": "work-uid"},
            runtime_class={"handler": "nvidia"},
        ),
        gateway={"namespace": {"name": "gateway"}},
    )
    reviewed = []
    review_uid = str(uuid4())

    def run(args, body=None):
        if args[:2] == ["get", "secret"]:
            assert args[2] == "issued" and args[-1] == 'go-template={{index .data "access.json"}}'
            receipt = dict(
                secret_uid=access["uid"],
                accounts=access["accounts"],
                namespace="system",
                request=request,
                request_uid="request-uid",
                expires_at=(datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
            )
            return b64encode(json.dumps(receipt).encode())
        if args[:2] == ["get", "serviceaccount"]:
            assert args[2:5] == ["manager", "-n", "system"]
            return json.dumps({"metadata": account})
        if args[:2] == ["get", "configmap"]:
            assert args[2] == "gp-installer-review-" + config["s1_request_uid"]
            return json.dumps(
                {
                    "metadata": {"name": args[2], "uid": review_uid, "namespace": "system"},
                    "data": {
                        "request.json": json.dumps(
                            {"s1_uid": config["s1_request_uid"], "controller_uid": account["uid"]}
                        )
                    },
                }
            )
        if args[:2] == ["get", "networkpolicy"]:
            assert args[4] == spaces[args[2]]
            return json.dumps({"metadata": {"uid": args[2] + "-uid"}})
        assert args == ["create", "-f", "-", "-o", "json"]
        review = json.loads(body)
        spec = review["spec"]
        assert (spec["user"], spec["uid"]) == (
            "system:serviceaccount:system:manager",
            "manager-uid",
        )
        target = spec["resourceAttributes"]
        assert (target["group"], target["resource"], target["verb"], target["namespace"]) == (
            "networking.k8s.io",
            "networkpolicies",
            "patch",
            spaces[target["name"]],
        )
        reviewed.append(target["name"])
        return json.dumps(dict(review, status={"allowed": target["name"] != denied}))

    if denied:
        with pytest.raises(
            ValueError, match="ControllerRoutePatchUnavailable gateway/gateway-client"
        ):
            inputs.verify_route_permissions(config, "system", access, placement, run)
    else:
        inputs.verify_route_permissions(config, "system", access, placement, run)
    assert reviewed == list(spaces)
    if not denied:
        placement["runtime"]["scope_resource_budget"] = {"claim_template": "pair"}
        with pytest.raises(ValueError, match="MeterInstallerReviewUIDRequired"):
            inputs.verify_route_permissions(config, "system", access, placement, run)
        config["admission"]["installer_review_uid"] = str(uuid4())
        with pytest.raises(ValueError, match="S1PublicationMismatch"):
            inputs.verify_route_permissions(config, "system", access, placement, run)
        config["admission"]["installer_review_uid"] = review_uid
        inputs.verify_route_permissions(config, "system", access, placement, run)
