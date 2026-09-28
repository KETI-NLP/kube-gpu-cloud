import hashlib
import json
import ssl
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from gpu_platform.adapters.oidc import OidcConfig, OidcVerifier
from gpu_platform.application.request_credential import request_credential
from gpu_platform.domain.models import Problem

ISSUER = "https://identity.example.test/realm/gpu"
AUDIENCE = "gpu-platform-api"


@pytest.fixture(scope="module")
def signing_keys():
    return [rsa.generate_private_key(public_exponent=65537, key_size=2048) for _ in range(2)]


def jwk(key, kid="key-1"):
    return {
        **json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),
        "kid": kid,
        "alg": "RS256",
        "use": "sig",
    }


def access_token(key, *, overrides=None, headers=None):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "sub": "external-alice",
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 300,
        "jti": "unique-token-id",
        "client_id": "test-cli",
    }
    claims.update(overrides or {})
    return jwt.encode(
        claims, key, algorithm="RS256", headers={"kid": "key-1", "typ": "at+jwt", **(headers or {})}
    )


def verifier(keys, handler=None, clock=None):
    transport = httpx.MockTransport(handler or (lambda r: httpx.Response(200, json={"keys": keys})))
    args = {"monotonic": clock} if clock else {}
    return OidcVerifier(OidcConfig(ISSUER, AUDIENCE, ISSUER + "/keys"), transport=transport, **args)


def test_signature_and_request_binding(signing_keys):
    v = verifier([jwk(signing_keys[0])])
    raw = access_token(signing_keys[0])
    assert v.verify(raw) == (ISSUER, "external-alice")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    with pytest.raises(Problem):
        v.resolve(digest)
    state = request_credential.set(raw)
    try:
        assert v.resolve(digest) == (ISSUER, "external-alice")
        with pytest.raises(Problem):
            v.resolve("0" * 64)
    finally:
        request_credential.reset(state)


@pytest.mark.parametrize(
    "change",
    [
        {"iss": "https://other.test"},
        {"aud": "agent"},
        {"sub": ""},
        {"sub": 42},
        {"exp": 1},
        {"iat": 9999999999},
        {"client_id": None},
        {"jti": ""},
        {"iat": True},
        {"exp": "9999999999"},
        {"nbf": "9999999999"},
        {"exp": int(time.time()) + 86400},
        {"aud": None},
    ],
)
def test_rejects_invalid_claims(signing_keys, change):
    with pytest.raises(Problem) as error:
        verifier([jwk(signing_keys[0])]).verify(access_token(signing_keys[0], overrides=change))
    assert error.value.status == 401


@pytest.mark.parametrize("headers", [{"typ": "JWT"}, {"kid": "missing"}, {"crit": ["custom"]}])
def test_rejects_id_token_unknown_key_and_extensions(signing_keys, headers):
    with pytest.raises(Problem) as error:
        verifier([jwk(signing_keys[0])]).verify(access_token(signing_keys[0], headers=headers))
    assert error.value.status == 401


def test_bad_signature_and_symmetric_confusion(signing_keys):
    v = verifier([jwk(signing_keys[0])])
    for raw in (
        access_token(signing_keys[1]),
        jwt.encode(
            {"sub": "x"}, "a" * 32, algorithm="HS256", headers={"kid": "key-1", "typ": "at+jwt"}
        ),
        "opaque-local-token",
    ):
        with pytest.raises(Problem) as error:
            v.verify(raw)
        assert error.value.status == 401


def test_rotation_cache_and_outage_fail_closed(signing_keys):
    clock = [100.0]
    keys = [jwk(signing_keys[0])]
    calls = []
    outage = [False]

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(503) if outage[0] else httpx.Response(200, json={"keys": keys})

    v = verifier(keys, handler, lambda: clock[0])
    first = access_token(signing_keys[0])
    second = access_token(signing_keys[1], headers={"kid": "key-2", "jku": "https://evil.test"})
    v.verify(first)
    keys[:] = [jwk(signing_keys[1], "key-2")]
    for _ in range(3):
        with pytest.raises(Problem):
            v.verify(second)
    assert len(calls) == 1
    clock[0] += 5
    v.verify(second)
    with pytest.raises(Problem):
        v.verify(first)
    outage[0] = True
    v.verify(second)  # trusted key remains valid only through its bounded cache TTL
    clock[0] += 61
    with pytest.raises(Problem) as error:
        v.verify(second)
    assert error.value.status == 503
    assert set(calls) == {ISSUER + "/keys"}


@pytest.mark.parametrize("mode", ["redirect", "large", "duplicate", "private", "empty", "invalid"])
def test_bad_jwks(signing_keys, mode):
    key = jwk(signing_keys[0])
    response = {
        "redirect": httpx.Response(302, headers={"Location": "https://evil.test/keys"}),
        "large": httpx.Response(200, content=b" " * 65537),
        "duplicate": httpx.Response(200, json={"keys": [key, key]}),
        "private": httpx.Response(200, json={"keys": [{**key, "d": "private"}]}),
        "empty": httpx.Response(200, json={"keys": []}),
        "invalid": httpx.Response(200, json=[1, 2]),
    }[mode]
    with pytest.raises(Problem) as error:
        verifier([], lambda _: response).verify(access_token(signing_keys[0]))
    assert error.value.status == 503


@pytest.mark.parametrize(
    "url",
    [
        "http://id.test",
        "https://user:pass@id.test",
        "https://id.test/#x",
        "https://id.test/?x=1",
        "https://id.test:abc",
        "https://id.test:65536",
        "https://id.test:0",
        "https://id.test/\nkeys",
    ],
)
def test_insecure_config(url):
    with pytest.raises(ValueError):
        OidcConfig(url, AUDIENCE, ISSUER + "/keys")


def test_private_ca_is_pinned_and_rechecked_for_actual_jwks_tls(signing_keys, tmp_path):
    ca = tmp_path / "oidc-ca.pem"
    key = tmp_path / "oidc.key"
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
            "/CN=127.0.0.1",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
            "-keyout",
            str(key),
            "-out",
            str(ca),
        ],
        capture_output=True,
        check=True,
        timeout=15,
    )
    ca.chmod(0o644)
    key.chmod(0o600)
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            calls.append(self.path)
            raw = json.dumps({"keys": [jwk(signing_keys[0])]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(ca, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    issuer = f"https://127.0.0.1:{server.server_port}"
    digest = hashlib.sha256(ca.read_bytes()).hexdigest()
    try:
        config = OidcConfig(
            issuer,
            AUDIENCE,
            issuer + "/keys",
            ca_file=str(ca),
            ca_sha256=digest,
        )
        token = access_token(signing_keys[0], overrides={"iss": issuer})
        assert OidcVerifier(config).verify(token) == (issuer, "external-alice")
        assert calls == ["/keys"]
        ca.write_text("changed")
        with pytest.raises(Problem) as error:
            OidcVerifier(config).verify(token)
        assert error.value.status == 503 and calls == ["/keys"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(3)


@pytest.mark.parametrize(
    "values",
    [
        {"ca_file": "/missing"},
        {"ca_sha256": "0" * 64},
        {"ca_file": "relative.pem", "ca_sha256": "0" * 64},
    ],
)
def test_private_ca_configuration_fails_closed(values):
    with pytest.raises(ValueError):
        OidcConfig(ISSUER, AUDIENCE, ISSUER + "/keys", **values)
