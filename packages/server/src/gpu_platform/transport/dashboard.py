"""Plug-and-play zero-dependency Web Dashboard served directly from gpu-platform-api at GET /ui."""

from __future__ import annotations

from fastapi.responses import HTMLResponse

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>GPU Platform Console</title>
<style>
  :root {
    --bg: #0b1020; --panel: #131b31; --border: #233056; --text: #e6ecf8;
    --muted: #8fa1c7; --accent: #5b8cff; --ok: #2ecc71; --warn: #f5a623; --bad: #ff5c77;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); }
  header { display: flex; justify-content: space-between; align-items: center; padding: 14px 24px; background: var(--panel); border-bottom: 1px solid var(--border); }
  header h1 { margin: 0; font-size: 18px; letter-spacing: -0.02em; }
  .badge { font-size: 12px; padding: 3px 9px; border-radius: 999px; background: #1d2a4d; color: var(--accent); border: 1px solid var(--border); }
  main { max-width: 1240px; margin: 0 auto; padding: 20px 24px 48px; }
  .connect { display: grid; grid-template-columns: 1fr 1fr auto; gap: 10px; background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; margin-bottom: 18px; }
  input, button { font: inherit; border-radius: 7px; border: 1px solid var(--border); padding: 9px 12px; }
  input { background: #0d1428; color: var(--text); }
  button { background: var(--accent); color: #fff; font-weight: 600; cursor: pointer; border: none; }
  button.secondary { background: #1d2a4d; color: var(--text); border: 1px solid var(--border); }
  button:hover { opacity: 0.92; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }
  .card .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
  .card .value { font-size: 24px; font-weight: 700; }
  .card .sub { color: var(--muted); font-size: 12px; margin-top: 4px; }
  section { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 18px; }
  section h2 { margin: 0 0 12px; font-size: 15px; display: flex; justify-content: space-between; align-items: center; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  .pill { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
  .pill.ok { background: rgba(46,204,113,0.16); color: var(--ok); }
  .pill.warn { background: rgba(245,166,35,0.16); color: var(--warn); }
  .pill.bad { background: rgba(255,92,119,0.16); color: var(--bad); }
  .status { font-size: 13px; color: var(--muted); margin-bottom: 14px; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
</style>
</head>
<body>
<header>
  <h1>GPU Platform Console</h1>
  <span class="badge" id="healthBadge">Checking /health/ready...</span>
</header>
<main>
  <div class="connect">
    <input id="tokenInput" type="password" placeholder="Bearer OIDC Token (kept in memory only, never stored)" autocomplete="off" />
    <input id="projectInput" type="text" placeholder="Project UUID (optional — auto-filled if blank)" />
    <div style="display:flex;gap:8px;">
      <button id="connectBtn">Connect &amp; Load</button>
      <button id="refreshMetricsBtn" class="secondary">Refresh Metrics</button>
    </div>
  </div>
  <div class="status" id="statusLine">Read-only Prometheus metrics load automatically. Paste a short-lived Bearer token to inspect project balance, ledger, quotas, and deployments.</div>

  <div class="grid">
    <div class="card"><div class="label">Active GPU Reservations</div><div class="value" id="mActive">-</div><div class="sub">Held / Bound</div></div>
    <div class="card"><div class="label">Settled Serving Groups</div><div class="value" id="mSettled">-</div><div class="sub">Verified DRA return</div></div>
    <div class="card"><div class="label">Total Charged Credits</div><div class="value" id="mCharged">-</div><div class="sub">microcredits (append-only)</div></div>
    <div class="card"><div class="label">Unknown Incident Holds</div><div class="value" id="mUnknown">-</div><div class="sub" id="mUnknownSub">-</div></div>
  </div>

  <section>
    <h2><span>Identity &amp; Project Credit Balance</span><span class="mono" id="whoamiText">Not connected</span></h2>
    <div class="grid" style="margin-bottom:0;">
      <div class="card"><div class="label">Available Microcredits</div><div class="value" id="bAvail">-</div></div>
      <div class="card"><div class="label">Charged Microcredits</div><div class="value" id="bCharged">-</div></div>
      <div class="card"><div class="label">Held Microcredits</div><div class="value" id="bHeld">-</div></div>
      <div class="card"><div class="label">Reserved GPU Units</div><div class="value" id="bGpu">-</div></div>
    </div>
  </section>

  <section>
    <h2><span>Recent Credit Ledger Entries</span><span class="mono" id="entriesCount">0 items</span></h2>
    <table>
      <thead><tr><th>Kind</th><th>Amount (uC)</th><th>Created At</th><th>Workload / Entry ID</th><th>Reason</th></tr></thead>
      <tbody id="entriesBody"><tr><td colspan="5" style="color:var(--muted);">Connect with Bearer token and Project UUID to view ledger entries.</td></tr></tbody>
    </table>
  </section>

  <section>
    <h2><span>Serving Deployments</span><span class="mono" id="depsCount">0 items</span></h2>
    <table>
      <thead><tr><th>Deployment ID</th><th>State</th><th>Replicas / GPUs</th><th>Created At</th></tr></thead>
      <tbody id="depsBody"><tr><td colspan="4" style="color:var(--muted);">Connect with Bearer token and Project UUID to view serving deployments.</td></tr></tbody>
    </table>
  </section>
</main>
<script>
const $ = (id) => document.getElementById(id);

function parseProm(text) {
  const out = {};
  for (const line of text.split("\\n")) {
    if (!line || line.startsWith("#")) continue;
    const parts = line.trim().split(/\\s+/);
    if (parts.length >= 2) out[parts[0]] = Number(parts[1]);
  }
  return out;
}

async function loadPublicStatus() {
  try {
    const hr = await fetch("/health/ready");
    const h = await hr.json();
    $("healthBadge").textContent = hr.ok ? `Ready (${h.profile || "ok"})` : `HTTP ${hr.status}`;
  } catch (e) {
    $("healthBadge").textContent = "Unreachable";
  }
  try {
    const mr = await fetch("/metrics");
    if (mr.ok) {
      const m = parseProm(await mr.text());
      $("mActive").textContent = m["gpu_platform_reservations_active"] ?? "-";
      $("mSettled").textContent = m["gpu_platform_serving_groups_settled_total"] ?? "-";
      $("mCharged").textContent = (m["gpu_platform_credit_charged_microcredits_total"] ?? 0).toLocaleString();
      $("mUnknown").textContent = m["gpu_platform_credit_holds_unknown"] ?? "-";
      $("mUnknownSub").textContent = `${(m["gpu_platform_credit_holds_unknown_microcredits"] ?? 0).toLocaleString()} uC held`;
    }
  } catch (_) {}
}

async function apiGet(path, tok) {
  const res = await fetch(path, { headers: { Authorization: "Bearer " + tok } });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`${res.status} ${body?.error?.code || "Error"}: ${body?.error?.message || ""}`);
  return body;
}

function pillClass(val) {
  if (["Settled", "Succeeded", "Grant", "Approved", "Ready"].includes(val)) return "ok";
  if (["Charge", "Unknown", "Held", "IncidentDisposition", "Pending"].includes(val)) return "warn";
  return "bad";
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
}

async function connectAndLoad() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("statusLine").textContent = "Please enter a Bearer token."; return; }
  $("statusLine").textContent = "Loading...";
  try {
    const me = await apiGet("/api/v1/me", tok);
    $("whoamiText").textContent = `${me.subject || me.id} (${(me.roles || []).join(", ") || "member"})`;
    let projectId = $("projectInput").value.trim();
    if (!projectId && Array.isArray(me.projects) && me.projects.length > 0) {
      projectId = me.projects[0].project_id || me.projects[0].id || "";
      $("projectInput").value = projectId;
    }
    if (!projectId) {
      $("statusLine").textContent = "Connected! Enter a Project UUID to load credit balance, ledger, and deployments.";
      return;
    }
    const [bal, usage, entries, deps] = await Promise.all([
      apiGet(`/api/v1/credit/balances?project_id=${encodeURIComponent(projectId)}`, tok),
      apiGet(`/api/v1/usage?project_id=${encodeURIComponent(projectId)}`, tok).catch(() => ({})),
      apiGet(`/api/v1/credit/entries?project_id=${encodeURIComponent(projectId)}&limit=25`, tok),
      apiGet(`/api/v1/serving-deployments?project_id=${encodeURIComponent(projectId)}&limit=25`, tok).catch(() => ({ items: [] })),
    ]);
    $("bAvail").textContent = Number(bal.available_microcredits || 0).toLocaleString();
    $("bCharged").textContent = Number(bal.charged_microcredits || 0).toLocaleString();
    $("bHeld").textContent = Number(bal.held_microcredits || 0).toLocaleString();
    $("bGpu").textContent = usage.reserved_gpu_units ?? "-";

    const eItems = entries.items || [];
    $("entriesCount").textContent = `${eItems.length} items`;
    $("entriesBody").innerHTML = eItems.length
      ? eItems.map((e) => `<tr><td><span class="pill ${pillClass(e.kind)}">${esc(e.kind)}</span></td><td class="mono">${esc(e.amount_microcredits)}</td><td class="mono">${esc(e.created_at)}</td><td class="mono">${esc(e.workload_id || e.id)}</td><td>${esc(e.reason || "")}</td></tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No ledger entries.</td></tr>';

    const dItems = deps.items || [];
    $("depsCount").textContent = `${dItems.length} items`;
    $("depsBody").innerHTML = dItems.length
      ? dItems.map((d) => `<tr><td class="mono">${esc(d.id)}</td><td><span class="pill ${pillClass(d.state)}">${esc(d.state)}</span></td><td>${esc(d.plan?.replicas ?? "-")} / ${esc(d.plan?.gpus_per_replica ?? "-")}</td><td class="mono">${esc(d.created_at)}</td></tr>`).join("")
      : '<tr><td colspan="4" style="color:var(--muted);">No serving deployments.</td></tr>';

    $("statusLine").textContent = "Connected and synced with live API.";
    await loadPublicStatus();
  } catch (err) {
    $("statusLine").textContent = `Error: ${err.message}`;
  }
}

$("connectBtn").addEventListener("click", connectAndLoad);
$("refreshMetricsBtn").addEventListener("click", loadPublicStatus);
loadPublicStatus();
</script>
</body>
</html>
"""

DASHBOARD_CSP = (
    "default-src 'self'; "
    "script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)


def register_dashboard_route(app) -> None:
    @app.get("/ui", include_in_schema=False)
    async def dashboard_ui():
        return HTMLResponse(
            DASHBOARD_HTML,
            headers={
                "Content-Security-Policy": DASHBOARD_CSP,
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-store",
            },
        )
