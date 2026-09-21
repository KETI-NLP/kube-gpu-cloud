"""Opt-in CPU gateway network/TLS probe; no platform admission/settlement claim."""

import base64
import copy
import hashlib
import json
import subprocess
import time
from uuid import uuid4

from gpu_platform.adapters.serving_gateway_network import policies
from gpu_platform.adapters.user_lws_runtime import digest
from gpu_platform.domain.serving_execution import group_name
from gpu_platform_contracts.serving_gateway import GATEWAY_LABEL
from validate_lws_live import RANKS

ENGINE = r"""import json,os,socket,ssl,sys,threading,time
from http.server import BaseHTTPRequestHandler,HTTPServer
rank=int(os.environ["LWS_WORKER_INDEX"]);variant=sys.argv[1]
def calc(values): return sum(values) if variant=="sum" else sum(v*v for v in values)
if rank==1:
    end=time.monotonic()+80
    while True:
        try:
            peer=socket.create_connection((os.environ["LWS_LEADER_ADDRESS"],8081),timeout=3)
            break
        except OSError:
            if time.monotonic()>end: raise
            time.sleep(1)
    peer.settimeout(120);stream=peer.makefile("rwb")
    while True:
        line=stream.readline()
        if not line: break
        values=json.loads(line);value=calc(values)
        stream.write(json.dumps({"value":value}).encode()+b"\n");stream.flush()
        print(json.dumps({"user_lws_probe":variant,"rank":1,"result":value*2}),flush=True)
else:
    ready=threading.Event();peers=[]
    def accept():
        listener=socket.socket();listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.bind(("0.0.0.0",8081));listener.listen(2)
        peer,_=listener.accept();peer.settimeout(15);peers.append(peer.makefile("rwb"));ready.set()
    threading.Thread(target=accept,daemon=True).start()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            if self.path!="/custom/infer" or not ready.wait(30): self.send_error(503);return
            if self.headers.get("Authorization") or self.headers.get("Cookie"): self.send_error(400);return
            values=json.loads(self.rfile.read(int(self.headers["Content-Length"])))['values']
            stream=peers[0];stream.write(json.dumps(values).encode()+b"\n");stream.flush()
            value=calc(values)+json.loads(stream.readline())["value"]
            result={"user_lws_probe":variant,"rank":0,"result":value}
            raw=json.dumps(result).encode();self.send_response(200);self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
            print(json.dumps(result),flush=True)
    server=HTTPServer(("0.0.0.0",8080),Handler)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(os.environ['GPU_PLATFORM_TLS_CERT'],os.environ['GPU_PLATFORM_TLS_KEY'])
    server.socket=ctx.wrap_socket(server.socket,server_side=True);server.serve_forever()
"""

CLIENT = r"""import json,socket,ssl,sys,time
cfg=json.loads(sys.argv[1]);end=time.monotonic()+110
context=ssl.create_default_context(cadata=cfg['ca'])
time.sleep(12 if cfg['mode']!='allowed' else 0)
attempts=0;success=False;resolved=False;tls_rejected=False;connect_timeouts=0;connected=False
while time.monotonic()<end:
    try:
        ip=socket.gethostbyname(cfg['host']);resolved=True
        try:
            raw=socket.create_connection((ip,8080),timeout=3)
            connected=True
        except TimeoutError:
            connect_timeouts+=1
            if cfg['mode']!='allowed' and connect_timeouts>=4: break
            raise
        # The selected IP and TLS name are independent; no DNS-selected URL or credentials.
        with context.wrap_socket(raw,server_hostname=cfg['server_name']) as peer:
            payload=b'{"values":[1,2,3,4]}'
            peer.sendall(b'POST /custom/infer HTTP/1.1\r\nHost: engine\r\nContent-Type: application/json\r\nContent-Length: '+str(len(payload)).encode()+b'\r\nConnection: close\r\n\r\n'+payload)
            data=b''
            while True:
                part=peer.recv(4096)
                if not part: break
                data+=part
                if len(data)>8192: raise ValueError('large response')
        header,body=data.split(b'\r\n\r\n',1)
        if b' 200 ' not in header.split(b'\r\n',1)[0]: raise OSError('not ready')
        result=json.loads(body)
        if result['result']!=cfg['expected']: raise ValueError('wrong result')
        success=True;break
    except ssl.SSLCertVerificationError:
        tls_rejected=True;break
    except OSError:
        attempts+=1
        time.sleep(1)
print(json.dumps({'gateway_probe':cfg['mode'],'success':success,'resolved':resolved,'attempts':attempts,'tls_rejected':tls_rejected,'connect_timeouts':connect_timeouts,'connected':connected}),flush=True)
time.sleep(220)
"""


def prepare(create, get, directory, group, runtime, dns, variant):
    ns = group["binding"]["namespace"]
    gateway_ns, other_ns = ns + "-gw", ns + "-deny"
    name = "engine." + ns + ".internal"
    cert, key = directory / "engine.pem", directory / "engine.key"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=" + name,
            "-addext",
            "subjectAltName=DNS:" + name,
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        capture_output=True,
        timeout=15,
    )
    key.chmod(0o600)
    ca = cert.read_text()
    secret = create(
        "/api/v1/namespaces/" + ns + "/secrets",
        {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {"name": "engine-tls", "namespace": ns},
            "immutable": True,
            "type": "kubernetes.io/tls",
            "data": {
                k: base64.b64encode(v).decode()
                for k, v in {
                    "tls.crt": cert.read_bytes(),
                    "tls.key": key.read_bytes(),
                    "ca.crt": cert.read_bytes(),
                }.items()
            },
        },
    )

    def ref(o):
        return {k: o["metadata"][k] for k in ("name", "uid")}

    refs = {}
    for space in (gateway_ns, other_ns):
        n = create(
            "/api/v1/namespaces",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": space,
                    "labels": {
                        "pod-security.kubernetes.io/enforce": "restricted",
                        "pod-security.kubernetes.io/enforce-version": "v1.34",
                    },
                },
            },
        )
        sa = create(
            "/api/v1/namespaces/" + space + "/serviceaccounts",
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": {"name": "caller", "namespace": space},
                "automountServiceAccountToken": False,
            },
        )
        refs[space] = ref(n), ref(sa)
    b = {
        "contract": "user-serving-gateway-binding-v1",
        "gateway_id": str(uuid4()),
        "namespace": refs[gateway_ns][0],
        "service_account": refs[gateway_ns][1],
        "pod": {"name": "allowed", "uid": str(uuid4())},
        "pod_spec_sha256": "0" * 64,
        "tls_secret": ref(secret),
        "tls_resource_version": secret["metadata"]["resourceVersion"],
        "tls_server_name": name,
        "ca_sha256": hashlib.sha256(cert.read_bytes()).hexdigest(),
        "port": 8080,
    }
    group["binding"].update(user_runtime=runtime, user_gateway=b)
    ingress, egress = policies(
        group,
        b,
        gateway_name="gateway-ingress",
        client_name="client-isolation",
        dns_pod_labels=dns["spec"]["selector"],
    )
    engine_policy = create(
        "/apis/networking.k8s.io/v1/namespaces/" + ns + "/networkpolicies", ingress
    )
    client_policy = create(
        "/apis/networking.k8s.io/v1/namespaces/" + gateway_ns + "/networkpolicies", egress
    )
    deny = copy.deepcopy(egress)
    deny["metadata"]["namespace"] = other_ns
    create("/apis/networking.k8s.io/v1/namespaces/" + other_ns + "/networkpolicies", deny)
    pods = []
    for mode, space in (
        ("allowed", gateway_ns),
        ("wrong-label", gateway_ns),
        ("wrong-namespace", other_ns),
    ):
        cfg = {
            "host": group_name(group["id"]) + "-0." + group_name(group["id"]) + "." + ns + ".svc",
            "server_name": name,
            "ca": ca,
            "mode": mode,
            "expected": 20 if variant == "sum" else 60,
        }
        labels = (
            {GATEWAY_LABEL: b["gateway_id"]}
            if mode != "wrong-label"
            else {GATEWAY_LABEL: "not-authorized"}
        )
        pod = create(
            "/api/v1/namespaces/" + space + "/pods",
            {
                "apiVersion": "v1",
                "kind": "Pod",
                "metadata": {"name": mode, "namespace": space, "labels": labels},
                "spec": {
                    "serviceAccountName": "caller",
                    "automountServiceAccountToken": False,
                    "enableServiceLinks": False,
                    "restartPolicy": "Never",
                    "activeDeadlineSeconds": 220,
                    "terminationGracePeriodSeconds": 1,
                    "nodeSelector": {"kubernetes.io/hostname": RANKS[1]["node_name"]},
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 65532,
                        "runAsGroup": 65532,
                        "seccompProfile": {"type": "RuntimeDefault"},
                    },
                    "containers": [
                        {
                            "name": "caller",
                            "image": RANKS[1]["probe_image"],
                            "imagePullPolicy": "Never",
                            "command": ["python3", "-u", "-c", CLIENT],
                            "args": [json.dumps(cfg)],
                            "resources": {
                                "requests": {"cpu": "25m", "memory": "96Mi"},
                                "limits": {"cpu": "25m", "memory": "96Mi"},
                            },
                            "securityContext": {
                                "allowPrivilegeEscalation": False,
                                "readOnlyRootFilesystem": True,
                                "capabilities": {"drop": ["ALL"]},
                            },
                        }
                    ],
                },
            },
        )
        pods.append({"namespace": space, "name": mode, "uid": pod["metadata"]["uid"]})
    end = time.monotonic() + 25
    while time.monotonic() < end:
        pod = get("/api/v1/namespaces/" + gateway_ns + "/pods/allowed")
        if pod.get("status", {}).get("phase") == "Running" and all(
            s.get("ready") for s in pod["status"].get("containerStatuses", [{}])
        ):
            break
        time.sleep(0.5)
    else:
        raise TimeoutError("gateway caller startup")
    b.update(pod=ref(pod), pod_spec_sha256=digest(pod["spec"]))
    return b, {"gateway_policy": ref(engine_policy), "client_policy": ref(client_policy)}, pods


def collect(scope, pods):
    reports = []
    for pod in pods:
        end = time.monotonic() + 120
        while time.monotonic() < end:
            path = (
                "/api/v1/namespaces/"
                + pod["namespace"]
                + "/pods/"
                + pod["name"]
                + "/log?container=caller&limitBytes=4096"
            )
            response = scope.admin.get(path.lstrip("/"))
            records = (
                [
                    json.loads(line)
                    for line in response.text.splitlines()
                    if line.startswith('{"gateway_probe"')
                ]
                if response.status_code == 200
                else []
            )
            if records:
                value = records[-1]
                if (
                    not value["resolved"]
                    or value["success"] != (pod["name"] == "allowed")
                    or pod["name"] != "allowed"
                    and (
                        value.get("connect_timeouts", 0) < 4
                        or value.get("connected")
                        or value.get("tls_rejected")
                    )
                ):
                    raise ValueError("gateway network acceptance failed")
                reports.append({**pod, **value})
                break
            time.sleep(1)
        else:
            raise TimeoutError("gateway evidence missing")
    return reports
