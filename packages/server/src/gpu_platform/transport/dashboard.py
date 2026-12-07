"""Plug-and-play interactive zero-dependency Web Console served directly from gpu-platform-api at GET /ui."""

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
  main { max-width: 1280px; margin: 0 auto; padding: 20px 24px 56px; }
  .connect { display: grid; grid-template-columns: 1fr 1fr auto; gap: 10px; background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; margin-bottom: 14px; }
  .row-form { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
  input, select, button { font: inherit; border-radius: 7px; border: 1px solid var(--border); padding: 8px 11px; }
  input, select { background: #0d1428; color: var(--text); }
  button { background: var(--accent); color: #fff; font-weight: 600; cursor: pointer; border: none; }
  button.secondary { background: #1d2a4d; color: var(--text); border: 1px solid var(--border); }
  button.danger { background: rgba(255,92,119,0.18); color: var(--bad); border: 1px solid rgba(255,92,119,0.45); padding: 4px 9px; font-size: 12px; }
  button.okbtn { background: rgba(46,204,113,0.18); color: var(--ok); border: 1px solid rgba(46,204,113,0.45); padding: 4px 9px; font-size: 12px; }
  button:hover { opacity: 0.92; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 18px; }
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
  .logbox { background: #090e1c; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; max-height: 170px; overflow-y: auto; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #b7c8eb; white-space: pre-wrap; }
</style>
</head>
<body>
<header>
  <h1>GPU Platform Console</h1>
  <div style="display:flex;gap:8px;align-items:center;">
    <span class="badge" id="sseBadge">SSE: idle</span>
    <span class="badge" id="healthBadge">Checking /health/ready...</span>
  </div>
</header>
<main>
  <div class="connect">
    <input id="tokenInput" type="password" placeholder="Bearer OIDC Token (memory only — obtain via gpuctl login)" autocomplete="off" />
    <input id="projectInput" type="text" placeholder="Project UUID (auto-filled on connect)" />
    <div style="display:flex;gap:8px;">
      <button id="connectBtn">Connect &amp; Load</button>
      <button id="sseToggleBtn" class="secondary">Start Live SSE</button>
      <button id="refreshMetricsBtn" class="secondary">Refresh Metrics</button>
    </div>
  </div>
  <div class="status" id="statusLine">Read-only Prometheus metrics load automatically. Connect with a Bearer token to submit/cancel workloads, manage AccessLeases, inspect credit ledgers, or stream live SSE events.</div>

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
    <h2><span>Workloads (Submit &amp; Cancel)</span><span class="mono" id="workloadsCount">0 items</span></h2>
    <div class="row-form">
      <button id="submitWorkloadBtn">Submit 1-GPU Workload</button>
      <span class="mono" style="color:var(--muted);" id="workloadActionMsg">Uses POST /api/v1/workloads with auto Idempotency-Key</span>
    </div>
    <table>
      <thead><tr><th>Workload ID</th><th>Phase / Desired</th><th>Outcome / Wait</th><th>Created At</th><th>Action</th></tr></thead>
      <tbody id="workloadsBody"><tr><td colspan="5" style="color:var(--muted);">Connect with Bearer token and Project UUID to manage workloads.</td></tr></tbody>
    </table>
  </section>

  <section>
    <h2><span>Cluster Access Leases (Request / Approve / Revoke)</span><span class="mono" id="leasesCount">0 items</span></h2>
    <div class="row-form">
      <select id="leaseProfile">
        <option value="workload-observer">workload-observer</option>
        <option value="project-observer">project-observer</option>
      </select>
      <input id="leaseTtl" type="number" min="60" max="3600" value="300" style="width:110px;" />
      <input id="leaseReason" type="text" value="interactive-console-inspection" placeholder="Reason" style="flex:1;min-width:180px;" />
      <button id="requestLeaseBtn">Request Lease</button>
    </div>
    <table>
      <thead><tr><th>Lease ID</th><th>Profile</th><th>State</th><th>Expires At</th><th>Actions</th></tr></thead>
      <tbody id="leasesBody"><tr><td colspan="5" style="color:var(--muted);">Connect with Bearer token and Project UUID to view AccessLeases.</td></tr></tbody>
    </table>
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

  <section>
    <h2><span>Live Event Stream (SSE /api/v1/events/stream)</span><span class="mono" id="sseCount">0 events</span></h2>
    <div class="logbox" id="sseLog">Click "Start Live SSE" after connecting to stream live cluster KPI snapshots without polling.</div>
  </section>
</main>
<script>
const $ = (id) => document.getElementById(id);
let sseAbort = null;
let sseEvents = 0;

function parseProm(text) {
  const out = {};
  for (const line of text.split("\\n")) {
    if (!line || line.startsWith("#")) continue;
    const parts = line.trim().split(/\\s+/);
    if (parts.length >= 2) out[parts[0]] = Number(parts[1]);
  }
  return out;
}

function makeKey(prefix) {
  const rnd = (crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + "-" + Math.random().toString(16).slice(2);
  return `${prefix}-${rnd}`.slice(0, 120);
}

async function loadPublicStatus() {
  try {
    const hr = await fetch("/health/ready");
    const h = await hr.json();
    $("healthBadge").textContent = hr.ok ? `Ready (${h.profile || "ok"})` : `HTTP ${hr.status}`;
  } catch (_) {
    $("healthBadge").textContent = "Unreachable";
  }
  try {
    const mr = await fetch("/metrics");
    if (mr.ok) {
      const m = parseProm(await mr.text());
      updateKpis({
        active_reservations: m["gpu_platform_reservations_active"],
        settled_groups: m["gpu_platform_serving_groups_settled_total"],
        charged_microcredits: m["gpu_platform_credit_charged_microcredits_total"],
        unknown_holds: m["gpu_platform_credit_holds_unknown"],
        unknown_hold_microcredits: m["gpu_platform_credit_holds_unknown_microcredits"],
      });
    }
  } catch (_) {}
}

function updateKpis(k) {
  $("mActive").textContent = k.active_reservations ?? "-";
  $("mSettled").textContent = k.settled_groups ?? "-";
  $("mCharged").textContent = Number(k.charged_microcredits ?? 0).toLocaleString();
  $("mUnknown").textContent = k.unknown_holds ?? "-";
  $("mUnknownSub").textContent = `${Number(k.unknown_hold_microcredits ?? 0).toLocaleString()} uC held`;
}

async function apiReq(method, path, tok, bodyObj, idempPrefix) {
  const headers = { Authorization: "Bearer " + tok };
  if (bodyObj !== undefined) headers["Content-Type"] = "application/json";
  if (idempPrefix) headers["Idempotency-Key"] = makeKey(idempPrefix);
  const res = await fetch(path, {
    method,
    headers,
    body: bodyObj !== undefined ? JSON.stringify(bodyObj) : undefined,
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`${res.status} ${body?.error?.code || "Error"}: ${body?.error?.message || ""}`);
  return body;
}

function pillClass(val) {
  if (["Settled", "Succeeded", "Grant", "Approved", "Ready", "Running", "Active"].includes(val)) return "ok";
  if (["Charge", "Unknown", "Held", "IncidentDisposition", "Pending", "Queued", "Preparing", "Requested"].includes(val)) return "warn";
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
    const me = await apiReq("GET", "/api/v1/me", tok);
    $("whoamiText").textContent = `${me.subject || me.id} (${(me.roles || []).join(", ") || "member"})`;
    let projectId = $("projectInput").value.trim();
    if (!projectId && Array.isArray(me.projects) && me.projects.length > 0) {
      projectId = me.projects[0].project_id || me.projects[0].id || "";
      $("projectInput").value = projectId;
    }
    if (!projectId) {
      $("statusLine").textContent = "Connected! Enter a Project UUID to load project resources.";
      return;
    }
    const q = `project_id=${encodeURIComponent(projectId)}`;
    const [bal, usage, workloads, leases, entries, deps] = await Promise.all([
      apiReq("GET", `/api/v1/credit/balances?${q}`, tok).catch(() => ({})),
      apiReq("GET", `/api/v1/usage?${q}`, tok).catch(() => ({})),
      apiReq("GET", `/api/v1/workloads?${q}&limit=20`, tok).catch(() => ({ items: [] })),
      apiReq("GET", `/api/v1/access-leases?${q}&limit=20`, tok).catch(() => ({ items: [] })),
      apiReq("GET", `/api/v1/credit/entries?${q}&limit=25`, tok).catch(() => ({ items: [] })),
      apiReq("GET", `/api/v1/serving-deployments?${q}&limit=25`, tok).catch(() => ({ items: [] })),
    ]);

    $("bAvail").textContent = Number(bal.available_microcredits || 0).toLocaleString();
    $("bCharged").textContent = Number(bal.charged_microcredits || 0).toLocaleString();
    $("bHeld").textContent = Number(bal.held_microcredits || 0).toLocaleString();
    $("bGpu").textContent = usage.reserved_gpu_units ?? "-";

    const wItems = workloads.items || [];
    $("workloadsCount").textContent = `${wItems.length} items`;
    $("workloadsBody").innerHTML = wItems.length
      ? wItems.map((w) => `<tr>
          <td class="mono">${esc(w.id)}</td>
          <td><span class="pill ${pillClass(w.phase)}">${esc(w.phase)}</span> <span class="mono">${esc(w.desired || "")}</span></td>
          <td class="mono">${esc(w.outcome || w.wait_reason || "-")}</td>
          <td class="mono">${esc(w.created_at)}</td>
          <td>${w.phase !== "Finished" ? `<button class="danger" data-cancel-workload="${esc(w.id)}">Cancel</button>` : "-"}</td>
        </tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No workloads found.</td></tr>';

    const lItems = leases.items || [];
    $("leasesCount").textContent = `${lItems.length} items`;
    $("leasesBody").innerHTML = lItems.length
      ? lItems.map((l) => `<tr>
          <td class="mono">${esc(l.id)}</td>
          <td>${esc(l.profile)}</td>
          <td><span class="pill ${pillClass(l.state)}">${esc(l.state)}</span></td>
          <td class="mono">${esc(l.expires_at || "-")}</td>
          <td style="display:flex;gap:6px;">
            ${l.state === "Requested" ? `<button class="okbtn" data-approve-lease="${esc(l.id)}">Approve</button>` : ""}
            ${["Requested", "Approved"].includes(l.state) ? `<button class="danger" data-revoke-lease="${esc(l.id)}">Revoke</button>` : "-"}
          </td>
        </tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No access leases found.</td></tr>';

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

async function submitWorkload() {
  const tok = $("tokenInput").value.trim();
  const projectId = $("projectInput").value.trim();
  if (!tok || !projectId) { $("statusLine").textContent = "Connect with token and Project UUID first."; return; }
  try {
    const res = await apiReq("POST", "/api/v1/workloads", tok, { project_id: projectId }, "ui-submit");
    $("workloadActionMsg").textContent = `Submitted workload ${res.workload_id || res.id || "ok"}`;
    await connectAndLoad();
  } catch (err) {
    $("workloadActionMsg").textContent = `Submit error: ${err.message}`;
  }
}

async function requestLease() {
  const tok = $("tokenInput").value.trim();
  const projectId = $("projectInput").value.trim();
  if (!tok || !projectId) { $("statusLine").textContent = "Connect with token and Project UUID first."; return; }
  try {
    await apiReq(
      "POST",
      "/api/v1/access-leases",
      tok,
      {
        project_id: projectId,
        profile: $("leaseProfile").value,
        ttl_seconds: Number($("leaseTtl").value || 300),
        reason: $("leaseReason").value.trim() || "ui-request",
      },
      "ui-lease-req",
    );
    await connectAndLoad();
  } catch (err) {
    $("statusLine").textContent = `Lease request error: ${err.message}`;
  }
}

document.addEventListener("click", async (ev) => {
  const btn = ev.target.closest("button");
  if (!btn) return;
  const tok = $("tokenInput").value.trim();
  if (!tok) return;
  try {
    if (btn.dataset.cancelWorkload) {
      await apiReq("POST", `/api/v1/workloads/${encodeURIComponent(btn.dataset.cancelWorkload)}/cancel`, tok, { reason: "cancelled-from-ui" }, "ui-cancel");
      await connectAndLoad();
    } else if (btn.dataset.approveLease) {
      await apiReq("POST", `/api/v1/access-leases/${encodeURIComponent(btn.dataset.approveLease)}/approve`, tok, { reason: "approved-from-ui" }, "ui-approve");
      await connectAndLoad();
    } else if (btn.dataset.revokeLease) {
      await apiReq("POST", `/api/v1/access-leases/${encodeURIComponent(btn.dataset.revokeLease)}/revoke`, tok, { reason: "revoked-from-ui" }, "ui-revoke");
      await connectAndLoad();
    }
  } catch (err) {
    $("statusLine").textContent = `Action error: ${err.message}`;
  }
});

async function toggleSse() {
  if (sseAbort) {
    sseAbort.abort();
    sseAbort = null;
    $("sseToggleBtn").textContent = "Start Live SSE";
    $("sseBadge").textContent = "SSE: stopped";
    return;
  }
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("statusLine").textContent = "Enter Bearer token before starting SSE."; return; }
  const projectId = $("projectInput").value.trim();
  const url = `/api/v1/events/stream?interval_s=3&max_events=100` + (projectId ? `&project_id=${encodeURIComponent(projectId)}` : "");
  sseAbort = new AbortController();
  $("sseToggleBtn").textContent = "Stop Live SSE";
  $("sseBadge").textContent = "SSE: streaming";
  $("sseLog").textContent = "";
  try {
    const res = await fetch(url, { headers: { Authorization: "Bearer " + tok }, signal: sseAbort.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const frames = buf.split("\\n\\n");
      buf = frames.pop() || "";
      for (const frame of frames) {
        const dataLine = frame.split("\\n").find((l) => l.startsWith("data: "));
        if (!dataLine) continue;
        const ev = JSON.parse(dataLine.slice(6));
        sseEvents += 1;
        $("sseCount").textContent = `${sseEvents} events`;
        if (ev.metrics) updateKpis(ev.metrics);
        $("sseLog").textContent = `[#${ev.seq}] ${new Date(ev.timestamp * 1000).toLocaleTimeString()} active_gpu=${ev.metrics?.active_reservations} charged=${ev.metrics?.charged_microcredits} unknown_holds=${ev.metrics?.unknown_holds}\\n` + $("sseLog").textContent;
      }
    }
  } catch (err) {
    if (err.name !== "AbortError") $("statusLine").textContent = `SSE error: ${err.message}`;
  } finally {
    sseAbort = null;
    $("sseToggleBtn").textContent = "Start Live SSE";
    $("sseBadge").textContent = "SSE: idle";
  }
}

$("connectBtn").addEventListener("click", connectAndLoad);
$("refreshMetricsBtn").addEventListener("click", loadPublicStatus);
$("submitWorkloadBtn").addEventListener("click", submitWorkload);
$("requestLeaseBtn").addEventListener("click", requestLease);
$("sseToggleBtn").addEventListener("click", toggleSse);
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
