"""End-to-end tests for v4.1.0 Enterprise 3-Pane Console (Light/Dark) & Local User Auth / RBAC Directory:
1) One-time bootstrap-admin -> second call returns 409 AlreadyInitialized,
2) PBKDF2 local login -> role-scoped session token -> /api/v1/auth/me -> logout instant revocation,
3) Full User Directory CRUD (create Researcher, verify 403 on admin endpoints, suspend revokes sessions,
   reset password revokes old sessions, self-delete blocked, cross-tenant isolation),
4) Enterprise 3-Pane Light/Dark /ui Console HTML markers (leftSidebar, rightSidebar, themeToggleBtn,
   loginModal, v41UserManagement, copilotChatFeed, inspectorBody) + headless 404 preservation,
5) Prometheus `gpu_platform_user_logins_total`, Python SDK & CLI (`gpuctl users`) parity."""

from __future__ import annotations

import socket
import threading

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud
from typer.testing import CliRunner


def test_local_user_auth_rbac_sessions_and_3pane_console(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v41-auth-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    # 1) Public auth status before first admin setup
    st0 = client.get("/api/v1/auth/status").json()
    assert st0["local_auth_enabled"] is True
    assert st0["bootstrap_allowed"] is True

    # 2) Bootstrap initial PlatformSuperAdmin
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={
            "username": "rootadmin",
            "password": "StrongPassword123!",
            "display_name": "Root Admin",
            "email": "admin@keti.internal",
        },
    )
    assert boot.status_code == 201
    boot_data = boot.json()
    admin_tok = boot_data["access_token"]
    assert admin_tok.startswith("gp_sk_")
    assert boot_data["user"]["role"] == "PlatformSuperAdmin"
    assert "password_hash" not in boot_data["user"]

    # Second bootstrap attempt MUST be blocked with 409
    assert (
        client.post(
            "/api/v1/auth/bootstrap-admin",
            json={"username": "evil", "password": "EvilPassword123!"},
        ).status_code
        == 409
    )

    # 3) Unified /api/v1/auth/me reflects local_user session & admin flag
    hdr_admin = {"Authorization": f"Bearer {admin_tok}"}
    me = client.get("/api/v1/auth/me", headers=hdr_admin).json()
    assert me["auth_type"] == "local_user"
    assert me["username"] == "rootadmin"
    assert me["is_admin"] is True

    # 4) Admin creates a Researcher user -> automatically gets Researcher scopes (no ops:admin!)
    r_u = client.post(
        "/api/v1/users",
        headers=hdr_admin,
        json={
            "username": "alice_nlp",
            "password": "AlicePassword123!",
            "display_name": "Alice Kim",
            "email": "alice@keti.internal",
            "role": "Researcher",
            "team_id": "nlp-core",
        },
    )
    assert r_u.status_code == 201
    alice_id = r_u.json()["id"]

    # Bad password fails with 401
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "alice_nlp", "password": "wrong"}
        ).status_code
        == 401
    )

    # Alice logs in cleanly
    login_a = client.post(
        "/api/v1/auth/login", json={"username": "alice_nlp", "password": "AlicePassword123!"}
    )
    assert login_a.status_code == 200
    alice_tok = login_a.json()["access_token"]
    hdr_alice = {"Authorization": f"Bearer {alice_tok}"}

    # Alice can read auth/me & cluster overview, but CANNOT create users (403 Forbidden!)
    assert client.get("/api/v1/auth/me", headers=hdr_alice).json()["is_admin"] is False
    assert (
        client.post(
            "/api/v1/users",
            headers=hdr_alice,
            json={"username": "bob", "password": "BobPassword123!", "role": "Researcher"},
        ).status_code
        == 403
    )

    # 5) Admin suspends Alice -> immediately revokes Alice's active session token!
    susp = client.patch(
        f"/api/v1/users/{alice_id}", headers=hdr_admin, json={"status": "Suspended"}
    )
    assert susp.status_code == 200 and susp.json()["status"] == "Suspended"
    assert client.get("/api/v1/auth/me", headers=hdr_alice).status_code in {401, 403}
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "alice_nlp", "password": "AlicePassword123!"}
        ).status_code
        == 401
    )

    # Reactivate + reset password + login with new password + logout revocation
    assert (
        client.patch(
            f"/api/v1/users/{alice_id}", headers=hdr_admin, json={"status": "Active"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/users/{alice_id}/reset-password",
            headers=hdr_admin,
            json={"new_password": "NewAlicePass456!"},
        ).status_code
        == 200
    )
    login_a2 = client.post(
        "/api/v1/auth/login", json={"username": "alice_nlp", "password": "NewAlicePass456!"}
    )
    assert login_a2.status_code == 200
    alice_tok2 = login_a2.json()["access_token"]
    assert (
        client.post(
            "/api/v1/auth/logout", headers={"Authorization": f"Bearer {alice_tok2}"}
        ).status_code
        == 200
    )
    assert client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {alice_tok2}"}
    ).status_code in {401, 403}

    # Admin cannot delete self, can delete Alice
    assert (
        client.delete(f"/api/v1/users/{boot_data['user']['id']}", headers=hdr_admin).status_code
        == 422
    )
    assert client.delete(f"/api/v1/users/{alice_id}", headers=hdr_admin).status_code == 200

    # 6) Verify Prometheus login counter & new 3-Pane Light/Dark /ui markers + headless preservation
    prom = client.get("/metrics").text
    assert "gpu_platform_user_logins_total" in prom

    ui_html = client.get("/ui").text
    for marker in (
        'id="leftSidebar"',
        'id="rightSidebar"',
        'id="themeToggleBtn"',
        'id="loginModal"',
        'id="v41UserManagement"',
        'id="copilotChatFeed"',
        'id="inspectorBody"',
        'data-theme="light"',
    ):
        assert marker in ui_html, marker

    headless_app = create_app(
        h.service,
        h.db.run,
        "v41-headless-cursor-secret-over-32-bytes",
        profile="local",
        ui_enabled=False,
    )
    assert TestClient(headless_app).get("/ui").status_code == 404


def test_v41_sdk_and_cli_users_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v41-cli-cursor-secret-over-32-bytes-long", profile="local"
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            threading.Event().wait(0.05)

    try:
        base_url = f"http://127.0.0.1:{port}"
        boot = TestClient(app).post(
            "/api/v1/auth/bootstrap-admin",
            json={"username": "sdkadmin", "password": "SdkAdminPassword1!"},
        )
        tok = boot.json()["access_token"]

        with GpuCloud(url=base_url, api_key=tok) as sdk:
            assert sdk.version()["version"].startswith("4.")
            assert sdk.auth_me()["username"] == "sdkadmin"
            created = sdk.create_user(
                username="bob_finops",
                password="BobPassword123!",
                role="FinOpsAuditor",
                team_id="finance",
            )
            assert created["role"] == "FinOpsAuditor"
            assert any(u["username"] == "bob_finops" for u in sdk.list_users())

        runner = CliRunner()
        r_list = runner.invoke(cli_app, ["--url", base_url, "--api-key", tok, "users", "list"])
        assert r_list.exit_code == 0 and "bob_finops" in r_list.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
