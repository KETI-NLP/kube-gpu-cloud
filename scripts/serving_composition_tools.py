"""Private offline runtime bundle and owned-Pod bootstrap for bounded CPU acceptance."""

import hashlib
import importlib.metadata as metadata
import json
import subprocess
import tarfile
import time
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]

SUPERVISOR = r"""import json,os,subprocess,sys,time
print(json.dumps({'python':sys.version_info[:3],'bootstrap':'waiting'}),flush=True)
children=[];seen=None
try:
 while True:
  try: version=open('/tmp/revision').read()
  except FileNotFoundError: version=None
  if version is not None and version!=seen:
   for child in children: child.terminate()
   for child in children:
    try: child.wait(timeout=5)
    except subprocess.TimeoutExpired: child.kill();child.wait()
   children=[]
   if version!='stop':
    if sys.version_info[:2]!=(3,12): raise RuntimeError('Python 3.12 required')
    env={**os.environ,'PYTHONPATH':'/tmp/product'}
    for role in ['api','user-serving-worker']:
     children.append(subprocess.Popen([sys.executable,'-m','gpu_platform.entrypoints.main',role,'--config','/tmp/config.json'],env=env))
   seen=version
   with open('/tmp/active-revision','w') as f: f.write(version)
  time.sleep(.2)
finally:
 for child in children: child.terminate()
"""

FRONTEND = r"""import http.client,json,socket,ssl,sys
v=json.load(sys.stdin)
ctx=ssl.create_default_context(cadata=v['ca'])
raw=socket.create_connection((v['ip'],v['port']),timeout=10)
conn=http.client.HTTPConnection(v['ip'],v['port'],timeout=40)
conn.sock=ctx.wrap_socket(raw,server_hostname=v['name'])
conn.sock.settimeout(40)
body=json.dumps(v['body']).encode() if v.get('body') is not None else None
headers={'Content-Type':'application/json',**v.get('headers',{})}
conn.request(v['method'],v['path'],body=body,headers=headers)
r=conn.getresponse();data=r.read(262145)
if len(data)>262144: raise ValueError('response bound')
print(json.dumps({'status':r.status,'body':json.loads(data)}))
conn.close()
"""


def bundle(path):
    names = [
        "fastapi",
        "uvicorn",
        "httpx",
        "psycopg",
        "psycopg-binary",
        "psycopg-pool",
        "pydantic",
        "PyJWT",
        "cryptography",
    ]
    distributions = {}
    while names:
        d = metadata.distribution(names.pop())
        key = d.metadata["Name"]
        if key in distributions:
            continue
        distributions[key] = d
        for req in d.requires or []:
            r = Requirement(req)
            if r.marker is None or r.marker.evaluate({"extra": ""}):
                names.append(r.name)
    sources = {}
    for d in distributions.values():
        for item in d.files or []:
            if ".." in item.parts or item.suffix == ".pyc":
                continue
            source = Path(str(d.locate_file(item)))
            if source.is_file():
                sources[str(item)] = source
    for package in ["server", "contracts", "evidence", "training-sdk"]:
        base = ROOT / "packages" / package / "src"
        for source in base.rglob("*"):
            if source.is_file() and "__pycache__" not in source.parts:
                sources[str(source.relative_to(base))] = source
    with tarfile.open(path, "w:gz") as archive:
        for name, source in sorted(sources.items()):
            archive.add(source, arcname=name, recursive=False)
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "files": len(sources),
        "distributions": {n: d.version for n, d in sorted(distributions.items())},
    }


def certificate(directory, label, name):
    cert, key = directory / (label + ".pem"), directory / (label + ".key")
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
    return cert, key


def wait(fn, predicate, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = fn()
        if predicate(value):
            return value
        time.sleep(0.5)
    raise TimeoutError("bounded serving composition wait")


class OwnedPod:
    def __init__(self, scope, kubeconfig, namespace, pod):
        self.scope = scope
        self.namespace = namespace
        self.pod = pod
        self.base = [
            "kubectl",
            "--kubeconfig",
            str(kubeconfig),
            "--context",
            "local",
            "--request-timeout=20s",
            "exec",
            "-i",
            "-n",
            namespace,
            pod["metadata"]["name"],
            "--",
        ]

    def run(self, args, data=b"", timeout=60):
        current = self.scope.call(
            "GET", "/api/v1/namespaces/" + self.namespace + "/pods/" + self.pod["metadata"]["name"]
        )
        if current["metadata"]["uid"] != self.pod["metadata"]["uid"]:
            raise ValueError("owned Pod UID changed")
        r = subprocess.run(self.base + args, input=data, capture_output=True, timeout=timeout)
        if r.returncode:
            raise RuntimeError("owned Pod command failed: " + r.stderr.decode()[-1000:])
        return r.stdout

    def files(self, values):
        code = """import base64,json,os,sys
for name,value in json.load(sys.stdin).items():
 if not name.startswith('/tmp/') or '..' in name.split('/'): raise ValueError('private tmp file only')
 tmp=name+'.tmp'
 fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'wb') as f: f.write(base64.b64decode(value,validate=True))
 os.replace(tmp,name)
"""
        import base64

        self.run(
            ["python3", "-c", code],
            json.dumps({k: base64.b64encode(v).decode() for k, v in values.items()}).encode(),
        )

    def install(self, path, expected):
        code = """import hashlib,io,sys,tarfile
raw=sys.stdin.buffer.read(100000001)
if hashlib.sha256(raw).hexdigest()!=sys.argv[1]: raise ValueError('bundle hash')
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t: t.extractall('/tmp/product',filter='data')
print('bundle verified')
"""
        return self.run(["python3", "-c", code, expected], path.read_bytes(), timeout=90)

    def request(self, values):
        return json.loads(
            self.run(["python3", "-c", FRONTEND], json.dumps(values).encode(), timeout=60)
        )
