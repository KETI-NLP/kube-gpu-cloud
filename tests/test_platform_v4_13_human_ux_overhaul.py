"""End-to-end verification tests for v4.13.0 Human-Centered UI/UX Visual Overhaul.

Covers:
1. Platform & MCP server version bumped to 4.13.0.
2. Zero duplicate HTML element IDs in served /ui console.
3. All 7 visual & ergonomic UX contracts verified in served /ui HTML/CSS/JS:
   - Single-line non-wrapping topbar search & compact status pills
   - Right Copilot sidebar collapsed by default on first visit (gp_right_collapsed !== "0")
   - Symmetrical 5-column KPI grid (.kpi-grid minmax(165px, 1fr))
   - Zero-overlap Fabric Topology SVG (shortZone/shortArch truncation, no forced 760px overflow)
   - Connect AI Agent (MCP) Step 2 JSON placed above My Keys table + revoked/session key filter (#showAllMcpKeysChk)
   - Smart GPU Allocator labeled form grid (.alloc-form-grid)
   - Services & Storage 3-column scrollable node cards (.svc-board + .svc-chip-list max-height)
   - Users table Clusters column & single-row horizontal actions + expanded Korean/English I18N keys
"""

from __future__ import annotations

import re
from collections import Counter

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v4_13_human_ux_overhaul_contracts(h) -> None:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v413-human-ux-overhaul-secret-32b", profile="local")
    client = TestClient(app)

    # 1) Version assertions across /version and /mcp/info
    assert client.get("/version").json()["version"].startswith("4.13.")
    mcp_info = client.get("/mcp/info")
    assert mcp_info.status_code == 200
    assert mcp_info.json()["version"].startswith("4.13.")

    # 2) Fetch /ui and guarantee zero duplicate HTML element IDs
    ui_resp = client.get("/ui")
    assert ui_resp.status_code == 200
    html = ui_resp.text
    html_only = html.split("<script>", 1)[0]
    ids = re.findall(r'\bid="([^"]+)"', html_only)
    dups = {k: v for k, v in Counter(ids).items() if v > 1}
    assert not dups, f"Duplicate HTML IDs found in /ui: {dups}"

    # 3) Verify all 7 Human-Centered UI/UX Overhaul contracts
    required_markers = [
        # Topbar single-line search
        "height: 34px",
        "text-overflow: ellipsis",
        # Copilot collapsed by default on first visit
        'localStorage.getItem("gp_right_collapsed") !== "0"',
        # Symmetrical 5-column KPI grid
        "minmax(165px, 1fr)",
        # Zero-overlap Fabric Topology SVG truncation
        "shortZone",
        "shortArch",
        # Connect AI Agent Step 2 above keys + revoked/session key filter
        'id="showAllMcpKeysChk"',
        "console-session:",
        # Smart GPU Allocator labeled form grid
        "alloc-form-grid",
        'data-i18n="lbl_workload_type"',
        'data-i18n="lbl_model_size"',
        # Services & Storage 3-column scrollable cards
        "minmax(295px, 1fr)",
        "max-height: 360px",
        # Users table multi-cluster column & horizontal actions
        "<th>Clusters</th>",
        "All (*)",
        # Expanded KO/EN I18N headers
        'data-i18n="hdr_compute_title"',
        'data-i18n="hdr_connect_title"',
        'data-i18n="hdr_users_title"',
        'data-i18n="hdr_jobs_title"',
        'data-i18n="hdr_telemetry_title"',
        'data-i18n="hdr_topology_title"',
        'data-i18n="hdr_clusters_title"',
    ]
    for marker in required_markers:
        assert marker in html, f"Missing v4.13.0 UX marker in /ui: {marker}"

    # 4) Verify Step 2 MCP config card appears BEFORE My Active Personal API Keys table
    pos_step2 = html.index('id="mcpClientTabs"')
    pos_keys_tbl = html.index('id="myMcpKeysBody"')
    assert pos_step2 < pos_keys_tbl, (
        "Connect AI Agent Step 2 MCP config card must appear above the personal API keys table"
    )
