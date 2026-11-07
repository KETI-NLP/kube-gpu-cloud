"""Prepare a source-only bounded CPU publisher; no cluster/host/DB effects.

The original canary must have initialized its outbox before this Pod is created.
The caller applies/cleans exact objects using current namespace/node/boot/UID
checks and original UID/RV conditions. This plan is never allocation authority.
"""

import base64
import copy
import hashlib
import inspect
import re
from uuid import UUID

from gpu_platform_evidence import canonical
from gpu_platform_evidence.observation import registration

from scripts import publish_live_observation as runner
from scripts.prepare_observation_node_relay import LABEL, NAME, SHA


def check(value):
    if not value:
        raise ValueError("LivePublisherPlanRejected")


def _resources():
    return dict(requests=dict(cpu="100m", memory="128Mi"), limits=dict(cpu="500m", memory="256Mi"))


def capacity_spec():
    """No source/secret/Group placeholder; bound to actual rendered resources."""
    from scripts.runtime_support_capacity import projection

    return projection(
        dict(
            initContainers=[dict(name="private-input", resources=_resources())],
            containers=[dict(name="publisher", resources=_resources())],
        )
    )


def render(
    target, registered, token, ca, ca_sha256, attempt_id, image_ref, *, duration_seconds=120
):
    target, registered = copy.deepcopy((target, registered))
    registration(registered)
    check(
        type(target) is dict
        and set(target)
        == {
            "cluster_uid",
            "node_uid",
            "boot_id",
            "node",
            "api_namespace",
            "api_namespace_uid",
            "api_selector",
            "relay_namespace",
            "relay_namespace_uid",
        }
    )
    for key in ("cluster_uid", "node_uid", "boot_id", "api_namespace_uid", "relay_namespace_uid"):
        check(type(target[key]) is str and str(UUID(target[key])) == target[key])
    check(
        all(
            target[key] == registered["registration"]["scope"][key]
            for key in ("cluster_uid", "node_uid", "boot_id")
        )
    )
    for key in ("node", "api_namespace", "relay_namespace"):
        check(type(target[key]) is str and NAME.fullmatch(target[key]))
    check(
        target["api_namespace"] != target["relay_namespace"]
        and target["api_namespace_uid"] != target["relay_namespace_uid"]
    )
    selector = target["api_selector"]
    check(
        type(selector) is dict
        and 0 < len(selector) <= 8
        and selector.get("app.kubernetes.io/component") == "api"
    )
    check(
        all(
            type(k) is str
            and type(v) is str
            and len(k) <= 253
            and k.count("/") <= 1
            and ("/" not in k or all(NAME.fullmatch(part) for part in k.split("/")[0].split(".")))
            and LABEL.fullmatch(k.rsplit("/", 1)[-1])
            and LABEL.fullmatch(v)
            for k, v in selector.items()
        )
    )
    check(type(attempt_id) is str and str(UUID(attempt_id)) == attempt_id)
    check(type(image_ref) is str and re.fullmatch(r"[a-z0-9./_-]+:[A-Za-z0-9._-]+", image_ref))
    check(type(duration_seconds) is int and 1 <= duration_seconds <= 600)
    check(
        type(token) is str
        and 0 < len(token) <= 16384
        and all(0x21 <= ord(c) <= 0x7E for c in token)
    )
    check(
        type(ca) is bytes
        and 0 < len(ca) <= 32768
        and type(ca_sha256) is str
        and SHA.fullmatch(ca_sha256)
        and hashlib.sha256(ca).hexdigest() == ca_sha256
    )
    prefix = "observation-live-" + UUID(attempt_id).hex[:16]
    labels = {"gpu-platform.dev/observation-live-publisher": UUID(attempt_id).hex}
    ns, api_ns = target["relay_namespace"], target["api_namespace"]

    def obj(kind, suffix, namespace=ns, **value):
        return dict(
            apiVersion="networking.k8s.io/v1" if kind == "NetworkPolicy" else "v1",
            kind=kind,
            metadata=dict(name=prefix + suffix, namespace=namespace, labels=labels.copy()),
            **value,
        )

    values = {
        "registration.json": canonical(registered),
        "source.token": token.encode(),
        "api-ca.pem": ca,
    }
    hashes = {name: hashlib.sha256(raw).hexdigest() for name, raw in values.items()}
    secret = obj(
        "Secret",
        "-input",
        type="Opaque",
        immutable=True,
        data={name: base64.b64encode(raw).decode() for name, raw in values.items()},
    )
    dns = dict(
        namespaceSelector=dict(matchLabels={"kubernetes.io/metadata.name": "kube-system"}),
        podSelector=dict(matchLabels={"k8s-app": "kube-dns"}),
    )
    api = dict(
        namespaceSelector=dict(matchLabels={"kubernetes.io/metadata.name": api_ns}),
        podSelector=dict(matchLabels=selector),
    )
    egress = obj(
        "NetworkPolicy",
        "-egress",
        spec=dict(
            podSelector=dict(matchLabels=labels),
            policyTypes=["Ingress", "Egress"],
            ingress=[],
            egress=[
                dict(to=[dns], ports=[dict(protocol=p, port=53) for p in ("UDP", "TCP")]),
                dict(to=[api], ports=[dict(protocol="TCP", port=8443)]),
            ],
        ),
    )
    ingress = obj(
        "NetworkPolicy",
        "-api",
        namespace=api_ns,
        spec=dict(
            podSelector=dict(matchLabels=selector),
            policyTypes=["Ingress"],
            ingress=[
                dict(
                    **{
                        "from": [
                            dict(
                                namespaceSelector=dict(
                                    matchLabels={"kubernetes.io/metadata.name": ns}
                                ),
                                podSelector=dict(matchLabels=labels),
                            )
                        ]
                    },
                    ports=[dict(protocol="TCP", port=8443)],
                )
            ],
        ),
    )
    # Same projected-input/private regular-file pattern, no invented closed head.
    bootstrap = """import hashlib,os
expected=HASHES
for name,sha in expected.items():
 with open('/input/'+name,'rb') as f:raw=f.read(32769)
 if not raw or len(raw)>32768 or hashlib.sha256(raw).hexdigest()!=sha:raise SystemExit('LivePublisherPrivateInputRejected')
 fd=os.open('/private/'+name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:
  offset=0
  while offset<len(raw):
   written=os.write(fd,raw[offset:])
   if written<=0:raise OSError('LivePublisherPrivateInputRejected')
   offset+=written
  os.fsync(fd)
 finally:os.close(fd)
""".replace("HASHES", repr(hashes))
    code = inspect.getsource(runner)
    invoke = (
        "namespace={'__name__':'live_publisher','__package__':'embedded'};exec(compile("
        + repr(code)
        + ",'<official-live-publisher>','exec'),namespace);namespace['main']()"
    )
    security = dict(
        privileged=False,
        allowPrivilegeEscalation=False,
        readOnlyRootFilesystem=True,
        capabilities=dict(drop=["ALL"]),
        runAsNonRoot=True,
        runAsUser=10001,
    )
    base = dict(
        image=image_ref,
        imagePullPolicy="Never",
        securityContext=security,
        resources=_resources(),
    )
    private = dict(name="private", mountPath="/private")
    source_id = registered["registration"]["source_id"]
    pod = obj(
        "Pod",
        "-publisher",
        spec=dict(
            nodeName=target["node"],
            restartPolicy="Never",
            activeDeadlineSeconds=duration_seconds + 20,
            automountServiceAccountToken=False,
            hostNetwork=False,
            hostPID=False,
            hostIPC=False,
            securityContext=dict(
                runAsNonRoot=True,
                runAsUser=10001,
                fsGroup=10001,
                seccompProfile=dict(type="RuntimeDefault"),
            ),
            initContainers=[
                dict(
                    **copy.deepcopy(base),
                    name="private-input",
                    command=["python", "-I", "-B", "-c", bootstrap],
                    volumeMounts=[private, dict(name="input", mountPath="/input", readOnly=True)],
                )
            ],
            containers=[
                dict(
                    **copy.deepcopy(base),
                    name="publisher",
                    command=[
                        "python",
                        "-I",
                        "-B",
                        "-c",
                        invoke,
                        "--directory",
                        "/outbox",
                        "--registration",
                        "/private/registration.json",
                        "--token-file",
                        "/private/source.token",
                        "--url",
                        "https://gpu-platform-api." + api_ns + ".svc.cluster.local:8443",
                        "--ca-file",
                        "/private/api-ca.pem",
                        "--ca-sha256",
                        ca_sha256,
                        "--duration-seconds",
                        str(duration_seconds),
                    ],
                    volumeMounts=[
                        private,
                        dict(name="outbox", mountPath="/outbox", readOnly=False),
                    ],
                )
            ],
            volumes=[
                dict(name="private", emptyDir=dict(medium="Memory", sizeLimit="1Mi")),
                dict(
                    name="input",
                    secret=dict(secretName=secret["metadata"]["name"], defaultMode=0o400),
                ),
                dict(
                    name="outbox",
                    hostPath=dict(
                        path="/var/lib/gpu-platform/boundary-observer/" + source_id + "/outbox",
                        type="Directory",
                    ),
                ),
            ],
        ),
    )
    from scripts.runtime_support_capacity import projection

    check(projection(pod["spec"]) == capacity_spec())
    return dict(
        contract="gpu-platform-live-observation-publisher-plan/v1",
        target=target,
        source_id=source_id,
        epoch=registered["registration"]["epoch"],
        duration_seconds=duration_seconds,
        objects=[secret, egress, ingress, pod],
        existing_outbox_required=True,
        new_RBAC=False,
        host_PID_or_root_mount=False,
        source_private_key_mounted=False,
        cluster_mutation_performed=False,
        allocation_or_fence_authority=False,
        accounting_or_credit_authority=False,
    )
