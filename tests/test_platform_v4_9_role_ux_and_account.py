"""End-to-end tests for v4.9.0 Role-Aware Admin/User Lifecycle UX, Self-Service Password Change & Welcome Invites.

Verifies:
1) `POST /api/v1/auth/change-password` rejects wrong current password (401), weak/same password (422),
   succeeds for a regular Researcher user (200), and subsequent login requires the new password.
2) Non-admin Researcher can rotate and revoke their own personal MCP key without Admin access.
3) `/ui` serves all v4.9.0 Role-Aware UI, My Account Modal, Welcome Invite, Gen PW, My Keys table & KO/EN i18n markers.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v49_self_service_password_change_and_researcher_lifecycle(h):
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v49-lifecycle-ux-secret-32bytes!", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    # 1) Admin bootstrap + creates Researcher with temporary password
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v49", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    created = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "bob_researcher",
            "display_name": "Bob Kim",
            "password": "TempPassword123!",
            "role": "Researcher",
            "team_id": "vision-lab",
        },
    )
    assert created.status_code == 201

    # 2) Researcher logs in with temporary password
    login1 = client.post(
        "/api/v1/auth/login",
        json={"username": "bob_researcher", "password": "TempPassword123!"},
    )
    assert login1.status_code == 200
    bob_hdr = {"Authorization": f"Bearer {login1.json()['access_token']}"}

    # Wrong current password -> 401
    bad_pw = client.post(
        "/api/v1/auth/change-password",
        headers=bob_hdr,
        json={"current_password": "WrongPassword99!", "new_password": "BobNewPassword99!"},
    )
    assert bad_pw.status_code == 401

    # Same password or too short -> 422
    same_pw = client.post(
        "/api/v1/auth/change-password",
        headers=bob_hdr,
        json={"current_password": "TempPassword123!", "new_password": "TempPassword123!"},
    )
    assert same_pw.status_code == 422
    short_pw = client.post(
        "/api/v1/auth/change-password",
        headers=bob_hdr,
        json={"current_password": "TempPassword123!", "new_password": "short"},
    )
    assert short_pw.status_code == 422

    # Valid self-service password update -> 200
    chg = client.post(
        "/api/v1/auth/change-password",
        headers=bob_hdr,
        json={"current_password": "TempPassword123!", "new_password": "BobNewPassword99!"},
    )
    assert chg.status_code == 200
    assert chg.json()["changed"] is True

    # Old temp password no longer works; new password works!
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"username": "bob_researcher", "password": "TempPassword123!"},
        ).status_code
        == 401
    )
    login2 = client.post(
        "/api/v1/auth/login",
        json={"username": "bob_researcher", "password": "BobNewPassword99!"},
    )
    assert login2.status_code == 200
    bob_hdr2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    # 3) Researcher generates, rotates, and revokes their own personal MCP key
    k1 = client.post(
        "/api/v1/api-keys",
        headers=bob_hdr2,
        json={"name": "bob-antigravity-mcp"},
    )
    assert k1.status_code == 201
    kid = k1.json()["id"]
    rot = client.post(f"/api/v1/api-keys/{kid}/rotate", headers=bob_hdr2)
    assert rot.status_code == 200
    assert rot.json()["api_key"].startswith("gp_sk_")
    assert client.post(f"/api/v1/api-keys/{kid}/revoke", headers=bob_hdr2).status_code == 200

    # 4) Verify /ui v4.9.0 UX markers
    ui = client.get("/ui").text
    for marker in [
        "openAccountModalBtn",
        "personaBanner",
        "applyRoleAwareUi",
        "accountModal",
        "chgCurPw",
        "chgNewPw",
        "changePwSubmitBtn",
        "genUserPwBtn",
        "userWelcomeInviteCard",
        "myMcpKeysSection",
        "myMcpKeysBody",
        "loadMyMcpKeys",
        "nav_clusters",
        "nav_connect",
    ]:
        assert marker in ui, f"Missing v4.9.0 UI marker: {marker}"
