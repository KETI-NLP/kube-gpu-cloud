"""All-in-One zero-dependency Web Console with browser OIDC PKCE SSO, Workspaces, Fair-Share,
Chargeback CSV, MIG Estimator, Scoped API Keys, Blueprints, SLO, Audit Chain, and SSE at GET /ui."""

from __future__ import annotations

import os
import urllib.parse

from fastapi.responses import HTMLResponse, JSONResponse

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%235b8cff'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-size='16' font-weight='700' fill='white'%3EG%3C/text%3E%3C/svg%3E" />
<title>Kube GPU Cloud Console</title>
<style>
  :root {
    --bg: #0b1020; --panel: #131b31; --border: #233056; --text: #e6ecf8;
    --muted: #8fa1c7; --accent: #5b8cff; --ok: #2ecc71; --warn: #f5a623; --bad: #ff5c77;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background: var(--bg); color: var(--text); overflow-x: hidden; }
  header { display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; align-items: center; padding: 14px 24px; background: var(--panel); border-bottom: 1px solid var(--border); }
  header h1 { margin: 0; font-size: 18px; letter-spacing: -0.02em; }
  .badge { font-size: 12px; padding: 3px 9px; border-radius: 999px; background: #1d2a4d; color: var(--accent); border: 1px solid var(--border); }
  main { max-width: 1320px; margin: 0 auto; padding: 20px 24px 64px; }
  .connect { display: grid; grid-template-columns: 1fr 1fr auto; gap: 10px; background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; margin-bottom: 14px; }
  .connect-actions { display: flex; flex-wrap: wrap; gap: 8px; }
  .row-form { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
  input, select, button { font: inherit; border-radius: 7px; border: 1px solid var(--border); padding: 8px 11px; max-width: 100%; }
  input, select { background: #0d1428; color: var(--text); }
  button { background: var(--accent); color: #fff; font-weight: 600; cursor: pointer; border: none; }
  button.secondary { background: #1d2a4d; color: var(--text); border: 1px solid var(--border); }
  button.danger { background: rgba(255,92,119,0.18); color: var(--bad); border: 1px solid rgba(255,92,119,0.45); padding: 4px 9px; font-size: 12px; }
  button.okbtn { background: rgba(46,204,113,0.18); color: var(--ok); border: 1px solid rgba(46,204,113,0.45); padding: 4px 9px; font-size: 12px; }
  .row-form button.okbtn { padding: 8px 11px; font-size: inherit; }
  button:hover { opacity: 0.92; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; min-width: 0; }
  .card .label { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
  .card .value { font-size: 23px; font-weight: 700; }
  .card .sub { color: var(--muted); font-size: 12px; margin-top: 4px; }
  section { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 18px; overflow-x: auto; }
  section h2 { margin: 0 0 12px; font-size: 15px; display: flex; flex-wrap: wrap; gap: 6px; justify-content: space-between; align-items: center; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  .pill { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
  .pill.ok { background: rgba(46,204,113,0.16); color: var(--ok); }
  .pill.warn { background: rgba(245,166,35,0.16); color: var(--warn); }
  .pill.bad { background: rgba(255,92,119,0.16); color: var(--bad); }
  .status { font-size: 13px; color: var(--muted); margin-bottom: 14px; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
  .logbox { background: #090e1c; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; max-height: 170px; overflow-y: auto; overflow-x: auto; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #b7c8eb; white-space: pre-wrap; word-break: break-word; }
  .tabbar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .tabbtn { background: #131b31; color: var(--muted); border: 1px solid var(--border); padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer; }
  .tabbtn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  #v34SparklineSvg { max-width: 100%; height: auto; }
  #cmdPaletteOverlay { display: none; position: fixed; inset: 0; background: rgba(6,10,22,0.75); z-index: 999; align-items: flex-start; justify-content: center; padding-top: 90px; }
  #cmdPaletteBox { width: min(620px, 92vw); background: var(--panel); border: 1px solid var(--accent); border-radius: 12px; padding: 14px; box-shadow: 0 20px 60px rgba(0,0,0,0.6); }
  #cmdPaletteList { margin-top: 10px; max-height: 280px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
  .pal-item { padding: 8px 10px; border-radius: 7px; background: #0d1428; border: 1px solid var(--border); cursor: pointer; font-size: 13px; display: flex; justify-content: space-between; }
  .pal-item:hover { border-color: var(--accent); }
  @media (max-width: 768px) {
    header { padding: 12px 14px; }
    main { padding: 14px 12px 48px; }
    .connect { grid-template-columns: 1fr; padding: 12px; }
    .connect-actions button { flex: 1 1 auto; }
    .grid { grid-template-columns: 1fr; }
    section { padding: 12px; }
    table { display: block; overflow-x: auto; white-space: nowrap; }
    .row-form input, .row-form select { min-width: 0 !important; flex: 1 1 140px; }
  }
</style>
</head>
<body>
<header>
  <h1 id="consoleTitle">Kube GPU Cloud Console</h1>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <button id="openPaletteBtn" class="secondary" style="font-size:12px;padding:5px 10px;">⌘K / Ctrl+K Quick Jump</button>
    <button id="langToggleBtn" class="secondary" style="font-size:12px;padding:5px 10px;">한국어 / EN</button>
    <button id="oidcLoginBtn" class="okbtn" style="display:none;">Sign in with OIDC SSO</button>
    <span class="badge" id="sloBadge">SLO: -</span>
    <span class="badge" id="sseBadge">SSE: idle</span>
    <span class="badge" id="healthBadge">Checking /health/ready...</span>
  </div>
</header>
<main>
  <div class="connect">
    <input id="tokenInput" type="password" placeholder="Bearer OIDC Token (memory only — use OIDC SSO or gpuctl login)" autocomplete="off" />
    <input id="projectInput" type="text" placeholder="Project UUID (auto-filled on connect)" />
    <div class="connect-actions">
      <button id="connectBtn">Connect &amp; Load</button>
      <button id="sseToggleBtn" class="secondary">Start Live SSE</button>
      <button id="refreshMetricsBtn" class="secondary">Refresh Metrics</button>
    </div>
  </div>
  <div class="status" id="statusLine">All-in-One GPU Console: Role Tabs, Ctrl+K Palette, Air-Gapped Copilot, Live NOC, Workspaces, LLMOps &amp; FinOps.</div>
  <nav class="tabbar" id="roleTabBar">
    <button class="tabbtn active" data-tab="all">All Panels</button>
    <button class="tabbtn" data-tab="noc">Live NOC &amp; Auto-Reaper</button>
    <button class="tabbtn" data-tab="researcher">Researcher Studio</button>
    <button class="tabbtn" data-tab="llm">LLM &amp; Eval Lab</button>
    <button class="tabbtn" data-tab="finops">Scheduler &amp; FinOps</button>
    <button class="tabbtn" data-tab="admin">Admin &amp; Security</button>
  </nav>

  <div class="grid">
    <div class="card"><div class="label">Active GPU Reservations</div><div class="value" id="mActive">-</div><div class="sub">Held / Bound</div></div>
    <div class="card"><div class="label">Settled Serving Groups</div><div class="value" id="mSettled">-</div><div class="sub">Verified DRA return</div></div>
    <div class="card"><div class="label">Total Charged Credits</div><div class="value" id="mCharged">-</div><div class="sub">microcredits (append-only)</div></div>
    <div class="card"><div class="label">Unknown Incident Holds</div><div class="value" id="mUnknown">-</div><div class="sub" id="mUnknownSub">-</div></div>
    <div class="card"><div class="label">Borrowable Cluster GPUs</div><div class="value" id="mBorrowable">-</div><div class="sub" id="mAutopilotSub">Fair-Share &amp; Autopilot</div></div>
  </div>

  <section>
    <h2><span>Identity, Credit Balance &amp; Monthly Chargeback</span><span class="mono" id="whoamiText">Not connected</span></h2>
    <div class="grid" style="margin-bottom:12px;">
      <div class="card"><div class="label">Available Microcredits</div><div class="value" id="bAvail">-</div></div>
      <div class="card"><div class="label">Charged Microcredits</div><div class="value" id="bCharged">-</div></div>
      <div class="card"><div class="label">Held Microcredits</div><div class="value" id="bHeld">-</div></div>
      <div class="card"><div class="label">Reserved GPU Units</div><div class="value" id="bGpu">-</div></div>
    </div>
    <div class="row-form" style="margin-bottom:0;">
      <input id="chargebackMonth" type="text" placeholder="YYYY-MM (blank = current)" style="width:180px;" />
      <button id="downloadCsvBtn" class="secondary">Download Chargeback CSV</button>
      <span class="mono" style="color:var(--muted);" id="chargebackMsg">Uses GET /api/v1/billing/report?fmt=csv</span>
    </div>
  </section>

  <section>
    <h2><span>One-Click GPU Workspaces (JupyterLab / VS Code + Idle Reclaim)</span><span class="mono" id="wsCount">0 active</span></h2>
    <div class="row-form">
      <select id="wsIde"><option value="jupyterlab">JupyterLab</option><option value="vscode">VS Code Web</option></select>
      <input id="wsGpus" type="number" min="1" max="8" value="1" style="width:80px;" />
      <input id="wsIdle" type="number" min="5" max="1440" value="30" style="width:110px;" title="Idle timeout (min)" />
      <button id="launchWsBtn">Launch GPU Workspace</button>
      <span class="mono" style="color:var(--muted);" id="wsActionMsg">Auto-snapshots &amp; reclaims GPU after idle timeout</span>
    </div>
    <table>
      <thead><tr><th>Workspace ID</th><th>IDE</th><th>GPUs</th><th>State</th><th>Proxy / Snapshot</th><th>Action</th></tr></thead>
      <tbody id="wsBody"><tr><td colspan="6" style="color:var(--muted);">Connect to launch or inspect GPU workspaces.</td></tr></tbody>
    </table>
  </section>

  <section>
    <h2><span>Workloads &amp; Verified Blueprints (App Store)</span><span class="mono" id="workloadsCount">0 items</span></h2>
    <div class="row-form">
      <button id="submitWorkloadBtn">Submit 1-GPU Workload</button>
      <select id="bpSelect"></select>
      <button id="previewBpBtn" class="secondary">Simulate Blueprint Cost</button>
      <span class="mono" style="color:var(--muted);" id="workloadActionMsg">Peak vs Off-Peak/Spot estimator + W3C traceparent</span>
    </div>
    <table>
      <thead><tr><th>Workload ID</th><th>Phase / Desired</th><th>Outcome / Wait</th><th>Created At</th><th>Action</th></tr></thead>
      <tbody id="workloadsBody"><tr><td colspan="5" style="color:var(--muted);">Connect with Bearer token and Project UUID to manage workloads.</td></tr></tbody>
    </table>
  </section>

  <section>
    <h2><span>MIG / Fractional GPU Slice Estimator &amp; Scoped API Keys</span><span class="mono" id="keysCount">0 keys</span></h2>
    <div class="row-form">
      <select id="migSku"><option value="NVIDIA-H100-80GB">NVIDIA-H100-80GB</option><option value="NVIDIA-A100-80GB">NVIDIA-A100-80GB</option><option value="NVIDIA-TITAN-RTX">NVIDIA-TITAN-RTX</option></select>
      <select id="migProfile"><option value="1g.10gb">MIG 1g.10gb (1/7)</option><option value="2g.20gb">MIG 2g.20gb (2/7)</option><option value="3g.40gb">MIG 3g.40gb (3/7)</option><option value="frac:0.25">Fractional 0.25 GPU</option><option value="frac:0.5">Fractional 0.50 GPU</option></select>
      <button id="quoteMigBtn" class="secondary">Quote 1hr Slice</button>
      <span class="mono" style="color:var(--muted);" id="migQuoteMsg">-</span>
    </div>
    <div class="row-form">
      <input id="apiKeyName" type="text" placeholder="API Key name (e.g. llm-app)" style="width:200px;" />
      <select id="apiKeyScope"><option value="inference:only">inference:only</option><option value="workloads:submit">workloads:submit</option><option value="workspaces:launch">workspaces:launch</option><option value="*">all (*)</option></select>
      <button id="createKeyBtn">Create Scoped API Key</button>
      <span class="mono" style="color:var(--ok);" id="newKeyOut"></span>
    </div>
    <table>
      <thead><tr><th>Name</th><th>Prefix</th><th>Scopes</th><th>Expires At</th><th>State</th><th>Action</th></tr></thead>
      <tbody id="keysBody"><tr><td colspan="6" style="color:var(--muted);">Connect to manage scoped API keys.</td></tr></tbody>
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
    <h2><span>GPU Calendar Reservations &amp; Shared Model/Dataset Registry</span><span class="mono" id="v2SummaryText">v2.0 Enterprise</span></h2>
    <div class="row-form">
      <input id="calTitle" type="text" placeholder="Reservation title (e.g. Llama3-70B-run)" style="width:210px;" />
      <select id="calSku"><option value="NVIDIA-H100-80GB">H100-80GB</option><option value="NVIDIA-A100-80GB">A100-80GB</option><option value="NVIDIA-GB10">GB10</option></select>
      <input id="calGpus" type="number" min="1" max="16" value="2" style="width:72px;" />
      <button id="bookCalBtn">Reserve 2h Slot</button>
      <button id="refreshArtifactsBtn" class="secondary">Load Model/Dataset Registry</button>
      <button id="scanAnomaliesBtn" class="secondary">Scan Cost &amp; Zombie Anomalies</button>
    </div>
    <div class="logbox" id="v2PanelLog">Book future GPU calendar slots, inspect SHA-256 verified models/datasets, or scan live telemetry anomalies &amp; logs.</div>
  </section>

  <section id="v3ControlCenter">
    <h2><span>v3.0 AI Operating System Control Center (Scheduler · 3D/GRPO · Hybrid IAM · Federation)</span><span class="mono" id="v3Badge">v3.0.0</span></h2>
    <div class="row-form">
      <input id="v3ParamsB" type="number" min="1" max="1000" value="70" style="width:76px;" title="Model Parameters (B)" />
      <input id="v3Nodes" type="number" min="1" max="64" value="2" style="width:64px;" title="Nodes" />
      <select id="v3Sku"><option value="NVIDIA-H100-80GB">H100-80GB</option><option value="NVIDIA-H200-141GB">H200-141GB</option><option value="NVIDIA-A100-80GB">A100-80GB</option></select>
      <button id="plan3dBtn">Plan 3D Parallel</button>
      <button id="planGrpoBtn" class="secondary">Plan GRPO Colocation</button>
      <button id="simSchedBtn" class="secondary">Run Scheduler What-If</button>
      <button id="loadPartitionsBtn" class="secondary">GPU Heatmap &amp; Partitions</button>
    </div>
    <div class="row-form" style="margin-top:8px;">
      <input id="iamPrincipal" type="text" value="user:alice" placeholder="Principal (user:alice)" style="width:150px;" />
      <select id="iamRole"><option value="researcher">researcher</option><option value="team_lead">team_lead</option><option value="org_admin">org_admin</option><option value="ai_agent_mcp">ai_agent_mcp</option><option value="auditor_finops">auditor_finops</option><option value="platform_admin">platform_admin</option></select>
      <input id="iamAction" type="text" value="jobs:submit" placeholder="Action (jobs:submit)" style="width:150px;" />
      <button id="evalIamBtn">Dry-Run IAM Check</button>
      <input id="approveJobId" type="text" placeholder="Pending job_id" style="width:160px;" />
      <button id="approveJobBtn" class="secondary">Approve (4-Eyes)</button>
    </div>
    <div id="v3GpuHeatmap" style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;"></div>
    <div class="logbox" id="v3ControlLog">Use the v3.0 Control Center to compute 3D Parallelism/GRPO plans, simulate 10 scheduling algorithms, inspect GPU partitions, run Hybrid IAM dry-runs, or approve queued jobs.</div>
  </section>

  <section id="v31Playground">
    <h2><span>v3.1 Commercial DX: LLM Playground · 1-Click HF Deploy · Failure Diagnoser</span><a href="/api/v1/extensions/docs" target="_blank" style="color:#60a5fa;font-size:13px;">Extensions API Docs ↗</a></h2>
    <div class="row-form">
      <input id="hfDeployRef" type="text" value="hf://Qwen/Qwen2.5-72B-Instruct" style="width:260px;" />
      <button id="hfDeployBtn">1-Click HF Deploy</button>
      <input id="pgModel" type="text" value="qwen2.5-72b-instruct" placeholder="Model ID" style="width:180px;" />
      <input id="pgPrompt" type="text" value="Summarize our H100 cluster utilization." style="width:260px;" />
      <button id="pgAnthropicBtn" class="secondary">Test /v1/messages (Anthropic)</button>
      <button id="pgRerankBtn" class="secondary">Test /v1/rerank</button>
      <button id="diagOomBtn" class="secondary">Diagnose Sample Failure</button>
    </div>
    <div class="logbox" id="v31DxLog">Deploy any hf:// model with auto-quantization &amp; TP sizing, test Anthropic /v1/messages or RAG /v1/rerank directly, or diagnose failed workload logs.</div>
  </section>

  <section id="v32Governance">
    <h2><span>v3.2 LLMOps Flywheel · Agent Tool Guardrails · Capacity ROI</span><a href="/status" target="_blank" style="color:#60a5fa;font-size:13px;">Public /status ↗</a></h2>
    <div class="row-form">
      <input id="roiGpus" type="number" value="8" min="1" style="width:80px;" />
      <input id="roiUtil" type="number" value="75" min="1" max="100" style="width:90px;" />
      <button id="calcRoiBtn">Calculate Buy-vs-Burst ROI</button>
      <input id="toolCheckName" type="text" value="deploy_production" style="width:170px;" />
      <button id="evalToolBtn" class="secondary">Test Tool Guardrail</button>
      <button id="exportDrBtn" class="secondary">Export Signed DR Bundle</button>
    </div>
    <div class="logbox" id="v32GovLog">Compare On-Prem Buy vs Cloud Burst Break-Even ROI, test Agent Tool-Call HITL/Deny guardrails, or export a signed tenant DR snapshot.</div>
  </section>

  <section id="v34ClusterMonitor">
    <h2><span>v3.4 Live Cluster Monitor · Node &amp; GPU Heatmap · Idle-GPU Radar · Alert Center</span><span class="mono" id="v34ClusterKpi">No snapshot yet</span></h2>
    <div class="row-form">
      <button id="refreshClusterMonBtn">Refresh Live Monitor</button>
      <button id="sampleClusterMonBtn" class="secondary">Ingest Sample Telemetry</button>
      <button id="loadIdleRadarBtn" class="secondary">Scan Idle-GPU Radar</button>
      <button id="loadAlertsBtn" class="secondary">Load Active Alerts</button>
      <button id="nocLiveToggleBtn" class="secondary">Start Live NOC Auto-Refresh</button>
    </div>
    <div id="v34GpuGrid" style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;"></div>
    <svg id="v34SparklineSvg" viewBox="0 0 360 56" width="360" height="56" style="background:#0f172a;border:1px solid #334155;border-radius:8px;margin-bottom:8px;display:block;"></svg>
    <div class="logbox" id="v34MonitorLog">Click "Refresh Live Monitor" or "Ingest Sample Telemetry" to inspect per-GPU temperature, power, SM utilization, allocated-but-idle zombie pods, and cluster alerts.</div>
  </section>

  <section id="v35OpsMigration">
    <h2><span>v3.5 Auto-Reaper · Daily Digest · Slurm 1-Click Migration · Model A/B Eval Harness</span><span class="mono">Autonomous Ops</span></h2>
    <div class="row-form">
      <button id="reapIdleBtn">Run Idle-GPU Auto-Reaper (Dry-Run)</button>
      <button id="dailyDigestBtn" class="secondary">Generate Daily Ops Digest</button>
      <button id="migrateSlurmBtn" class="secondary">Convert Sample Slurm sbatch</button>
      <button id="runEvalAbBtn" class="secondary">Run A/B Model Eval Harness</button>
    </div>
    <div class="logbox" id="v35OpsLog">Simulate Idle-GPU Auto-Reaper, generate a Slack/Markdown Daily Cluster Ops Digest, convert Slurm #SBATCH scripts to Volcano/QuickRun specs, or benchmark two models side-by-side.</div>
  </section>

  <section id="v36EverydayUx">
    <h2><span>v3.6 Everyday UX · Air-Gapped Copilot · Smart Submit Advisor · Team Onboarding · Checkpoints &amp; IDE</span><span class="mono">Zero-Friction DX</span></h2>
    <div class="row-form">
      <input id="copilotQueryInput" type="text" value="좀비 GPU 찾아줘" placeholder="Ask in KO/EN (e.g. H100 4장 8시간 비용, 좀비 GPU)" style="flex:1;min-width:220px;" />
      <button id="askCopilotBtn">Ask Copilot</button>
      <button id="estimatePlanBtn" class="secondary">Smart Submit Advisor</button>
      <button id="bootstrapTeamBtn" class="secondary">1-Click Team Bootstrap</button>
      <button id="listCkptsBtn" class="secondary">Checkpoint Catalog</button>
      <button id="genIdeConnectBtn" class="secondary">IDE Connect Profile</button>
    </div>
    <div class="logbox" id="v36UxLog">Ask the air-gapped KO/EN Copilot, compare Fastest vs Off-Peak vs Spot costs, bootstrap a new team in 1 click, browse/prune checkpoints, or generate a Zero-SSH VS Code/Cursor connect profile.</div>
  </section>

  <section id="v37FreedomSuite">
    <h2><span>v3.7 Freedom &amp; Versatility · IF-THEN Rules · AI App Hosting · VRAM Bin-Packing · Smart Slots · Invoices</span><span class="mono">Extensible Platform</span></h2>
    <div class="row-form">
      <button id="v37PackBtn">Pack Multi-Model VRAM</button>
      <button id="v37SlotsBtn" class="secondary">Find Smart Free Slots</button>
      <button id="v37DeployAppBtn" class="secondary">Deploy Gradio Demo App</button>
      <button id="v37InvoiceBtn" class="secondary">Generate Official Invoice</button>
      <button id="v37EvalAutoBtn" class="secondary">Evaluate IF-THEN Rules</button>
    </div>
    <div class="logbox" id="v37Log">Bin-pack LLM + Embedding + Reranker + Whisper onto minimal GPUs, find conflict-free off-peak calendar slots, deploy an in-house Gradio/Streamlit demo app, generate a SHA-256 invoice, or test IF-THEN automation rules.</div>
  </section>

  <section id="v40SmartAllocator">
    <h2><span>v4.0 Intelligent Auto-GPU Allocator &amp; Real Execution Engine · K8s Actuator · Upstream Proxy · Storage GC</span><span class="mono">Smart Allocator</span></h2>
    <div class="row-form">
      <select id="v40WorkloadType">
        <option value="finetuning_lora">LoRA Fine-Tuning</option>
        <option value="training">Full Training</option>
        <option value="inference">LLM Inference</option>
        <option value="embedding">Embedding</option>
      </select>
      <input id="v40ParamsB" type="number" value="14" step="1" style="width:90px;" title="Model Params (B)" />
      <select id="v40Objective">
        <option value="balanced">Balanced</option>
        <option value="min_cost">Min Cost</option>
        <option value="max_performance">Max Performance</option>
        <option value="min_fragmentation">Min Fragmentation</option>
      </select>
      <button id="v40MatchGpuBtn">Auto-Match Best GPU</button>
      <button id="v40AllocGpuBtn" class="okbtn">Allocate Live GPU</button>
      <button id="v40K8sJournalBtn" class="secondary">K8s Execution Journal</button>
      <button id="v40StorageStatsBtn" class="secondary">Storage Stats &amp; GC</button>
    </div>
    <div class="logbox" id="v40Log">Automatically calculate VRAM &amp; TFLOPS from model/workload physics, match and atomically allocate the best live cluster GPU (including MIG slices &amp; NVLink gangs), or inspect the Zero-SSH K8s actuator journal and extension storage GC stats.</div>
  </section>

  <section>
    <h2><span>Operator Tamper-Evident Audit Chain (/api/v1/audit/export)</span><span class="mono" id="auditHeadText">Operator only</span></h2>
    <div class="row-form">
      <button id="loadAuditBtn" class="secondary">Verify &amp; Load Audit Chain</button>
      <span class="mono" style="color:var(--muted);" id="auditCountText">-</span>
    </div>
    <table>
      <thead><tr><th>Action</th><th>Actor</th><th>Target</th><th>Created At</th><th>Event SHA-256</th></tr></thead>
      <tbody id="auditBody"><tr><td colspan="5" style="color:var(--muted);">Click "Verify &amp; Load Audit Chain" with an operator Bearer token.</td></tr></tbody>
    </table>
  </section>

  <section>
    <h2><span>Live Event Stream (SSE /api/v1/events/stream)</span><span class="mono" id="sseCount">0 events</span></h2>
    <div class="logbox" id="sseLog">Click "Start Live SSE" after connecting to stream live cluster KPI snapshots without polling.</div>
  </section>
</main>
<div id="cmdPaletteOverlay">
  <div id="cmdPaletteBox">
    <div class="row-form" style="margin-bottom:0;">
      <input id="cmdPaletteInput" type="text" placeholder="Type to jump to any panel or press Enter to ask Air-Gapped Copilot..." style="flex:1;" />
      <button id="closePaletteBtn" class="secondary">Esc</button>
    </div>
    <div id="cmdPaletteList"></div>
  </div>
</div>
<script>
const $ = (id) => document.getElementById(id);
let sseAbort = null;
let sseEvents = 0;
let oidcCfg = null;

function b64url(bytes) {
  let str = "";
  for (const b of bytes) str += String.fromCharCode(b);
  return btoa(str).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
}

async function initOidcSso() {
  try {
    const res = await fetch("/ui/auth/config");
    if (!res.ok) return;
    oidcCfg = await res.json();
    if (!oidcCfg || !oidcCfg.enabled) return;
    $("oidcLoginBtn").style.display = "inline-block";
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code");
    const state = params.get("state");
    if (code && state && state === sessionStorage.getItem("gp_pkce_state")) {
      const verifier = sessionStorage.getItem("gp_pkce_verifier") || "";
      sessionStorage.removeItem("gp_pkce_state");
      sessionStorage.removeItem("gp_pkce_verifier");
      window.history.replaceState({}, document.title, window.location.pathname);
      const disc = await (await fetch(oidcCfg.issuer.replace(/\\/$/, "") + "/.well-known/openid-configuration")).json();
      const form = new URLSearchParams({
        grant_type: "authorization_code",
        client_id: oidcCfg.client_id,
        code,
        redirect_uri: window.location.origin + window.location.pathname,
        code_verifier: verifier,
      });
      const tokRes = await fetch(disc.token_endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: form.toString(),
      });
      const tok = await tokRes.json();
      if (tok.access_token) {
        $("tokenInput").value = tok.access_token;
        $("statusLine").textContent = "Authenticated via browser OIDC PKCE SSO.";
        await connectAndLoad();
      }
    }
  } catch (err) {
    $("statusLine").textContent = `OIDC SSO init error: ${err.message}`;
  }
}

async function startOidcLogin() {
  if (!oidcCfg || !oidcCfg.enabled) return;
  const disc = await (await fetch(oidcCfg.issuer.replace(/\\/$/, "") + "/.well-known/openid-configuration")).json();
  const rnd = new Uint8Array(32);
  crypto.getRandomValues(rnd);
  const verifier = b64url(rnd);
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const challenge = b64url(new Uint8Array(digest));
  const state = b64url(crypto.getRandomValues(new Uint8Array(16)));
  sessionStorage.setItem("gp_pkce_verifier", verifier);
  sessionStorage.setItem("gp_pkce_state", state);
  const q = new URLSearchParams({
    response_type: "code",
    client_id: oidcCfg.client_id,
    redirect_uri: window.location.origin + window.location.pathname,
    scope: oidcCfg.scope || "openid profile email",
    state,
    code_challenge: challenge,
    code_challenge_method: "S256",
  });
  window.location.assign(`${disc.authorization_endpoint}?${q.toString()}`);
}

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
    const [hr, vr] = await Promise.all([fetch("/health/ready"), fetch("/version").catch(() => null)]);
    const h = await hr.json();
    const v = vr && vr.ok ? await vr.json().catch(() => ({})) : {};
    const ver = v.version ? ` v${v.version}` : "";
    $("healthBadge").textContent = hr.ok ? `Ready${ver} (${h.profile || "ok"})` : `HTTP ${hr.status}`;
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
    $("whoamiText").textContent = `${me.subject || me.id} (${me.auth_mode || "oidc"})`;
    let projectId = $("projectInput").value.trim();
    if (!projectId) {
      const projList = await apiReq("GET", "/api/v1/projects", tok).catch(() => ({ items: [] }));
      if (Array.isArray(projList.items) && projList.items.length > 0) {
        projectId = projList.items[0].id || projList.items[0].project_id || "";
        $("projectInput").value = projectId;
      }
    }
    const [fs, slo, bps, keys, wsData] = await Promise.all([
      apiReq("GET", "/api/v1/fair-share", tok).catch(() => ({})),
      apiReq("GET", "/api/v1/monitoring/slo", tok).catch(() => ({})),
      apiReq("GET", "/api/v1/blueprints", tok).catch(() => ({ items: [] })),
      apiReq("GET", "/api/v1/api-keys", tok).catch(() => ({ items: [] })),
      apiReq("GET", "/api/v1/workspaces", tok).catch(() => ({ items: [], stats: {} })),
    ]);
    $("mBorrowable").textContent = fs.cluster_borrowable_gpus ?? "-";
    if (slo.availability_observed !== undefined) {
      $("sloBadge").textContent = `SLO: ${(slo.availability_observed * 100).toFixed(2)}% (budget ${slo.error_budget_remaining_pct}%)`;
    }
    const bpItems = bps.items || [];
    if (bpItems.length) {
      $("bpSelect").innerHTML = bpItems.map((b) => `<option value="${esc(b.id)}">${esc(b.title)}</option>`).join("");
    }
    const wsItems = wsData.items || [];
    $("wsCount").textContent = `${wsData.stats?.active_workspaces ?? 0} active / ${wsItems.length} total`;
    $("wsBody").innerHTML = wsItems.length
      ? wsItems.map((w) => `<tr>
          <td class="mono">${esc(w.id)}</td><td>${esc(w.ide)}</td><td>${esc(w.gpus)}</td>
          <td><span class="pill ${pillClass(w.state)}">${esc(w.state)}</span></td>
          <td class="mono">${esc(w.snapshot_uri || w.proxy_url)}</td>
          <td>${w.state === "Running" ? `<button class="danger" data-stop-ws="${esc(w.id)}">Stop</button>` : "-"}</td>
        </tr>`).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No workspaces launched yet.</td></tr>';

    const keyItems = keys.items || [];
    $("keysCount").textContent = `${keyItems.length} keys`;
    $("keysBody").innerHTML = keyItems.length
      ? keyItems.map((k) => `<tr>
          <td>${esc(k.name)}</td><td class="mono">${esc(k.prefix)}...</td><td class="mono">${esc((k.scopes || []).join(","))}</td>
          <td class="mono">${esc(k.expires_at)}</td><td><span class="pill ${k.revoked ? "bad" : "ok"}">${k.revoked ? "Revoked" : "Active"}</span></td>
          <td>${!k.revoked ? `<button class="danger" data-revoke-key="${esc(k.id)}">Revoke</button>` : "-"}</td>
        </tr>`).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No scoped API keys created.</td></tr>';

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
          <td class="mono">${esc(l.id)}</td><td>${esc(l.profile)}</td>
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

async function launchWorkspace() {
  const tok = $("tokenInput").value.trim();
  const projectId = $("projectInput").value.trim();
  if (!tok || !projectId) { $("wsActionMsg").textContent = "Connect with token and Project UUID first."; return; }
  try {
    const ws = await apiReq("POST", "/api/v1/workspaces", tok, {
      project_id: projectId,
      ide: $("wsIde").value,
      gpus: Number($("wsGpus").value || 1),
      idle_timeout_minutes: Number($("wsIdle").value || 30),
    });
    $("wsActionMsg").textContent = `Launched ${ws.ide} (${ws.proxy_url})`;
    await connectAndLoad();
  } catch (err) {
    $("wsActionMsg").textContent = `Error: ${err.message}`;
  }
}

async function downloadChargebackCsv() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("chargebackMsg").textContent = "Enter Bearer token first."; return; }
  const month = $("chargebackMonth").value.trim();
  const url = "/api/v1/billing/report?fmt=csv" + (month ? `&month=${encodeURIComponent(month)}` : "");
  try {
    const res = await fetch(url, { headers: { Authorization: "Bearer " + tok } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = new Blob([await res.text()], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `gpu-platform-chargeback-${month || "current"}.csv`;
    a.click();
    $("chargebackMsg").textContent = "CSV downloaded.";
  } catch (err) {
    $("chargebackMsg").textContent = `Error: ${err.message}`;
  }
}

async function quoteMig() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("migQuoteMsg").textContent = "Enter Bearer token first."; return; }
  const raw = $("migProfile").value;
  const payload = { gpu_sku: $("migSku").value, duration_seconds: 3600 };
  if (raw.startsWith("frac:")) payload.fractional_share = Number(raw.slice(5));
  else payload.mig_profile = raw;
  try {
    const q = await apiReq("POST", "/api/v1/gpu/quote-slice", tok, payload);
    $("migQuoteMsg").textContent = `1hr estimate: ${q.estimated_microcredits.toLocaleString()} uC (full GPU: ${q.full_gpu_microcredits.toLocaleString()} uC)`;
  } catch (err) {
    $("migQuoteMsg").textContent = `Error: ${err.message}`;
  }
}

async function createScopedKey() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("newKeyOut").textContent = "Enter Bearer token or ops:admin API key first."; return; }
  try {
    const res = await apiReq("POST", "/api/v1/api-keys", tok, {
      name: $("apiKeyName").value.trim() || "console-key",
      scopes: [$("apiKeyScope").value],
      project_id: $("projectInput").value.trim() || null,
    });
    $("newKeyOut").textContent = `Copy once: ${res.api_key}`;
    const keys = await apiReq("GET", "/api/v1/api-keys", tok).catch(() => ({ items: [] }));
    const keyItems = keys.items || [];
    $("keysCount").textContent = `${keyItems.length} keys`;
    $("keysBody").innerHTML = keyItems.length
      ? keyItems.map((k) => `<tr>
          <td>${esc(k.name)}</td><td class="mono">${esc(k.prefix)}...</td><td class="mono">${esc((k.scopes || []).join(","))}</td>
          <td class="mono">${esc(k.expires_at)}</td><td><span class="pill ${k.revoked ? "bad" : "ok"}">${k.revoked ? "Revoked" : "Active"}</span></td>
          <td>${!k.revoked ? `<button class="danger" data-revoke-key="${esc(k.id)}">Revoke</button>` : "-"}</td>
        </tr>`).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No scoped API keys created.</td></tr>';
  } catch (err) {
    $("newKeyOut").textContent = `Error: ${err.message}`;
  }
}

async function previewBlueprint() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("workloadActionMsg").textContent = "Enter Bearer token first."; return; }
  try {
    let bpId = $("bpSelect").value;
    if (!bpId) {
      const bps = await apiReq("GET", "/api/v1/blueprints", tok);
      const bpItems = bps.items || [];
      if (!bpItems.length) { $("workloadActionMsg").textContent = "No blueprints available."; return; }
      $("bpSelect").innerHTML = bpItems.map((b) => `<option value="${esc(b.id)}">${esc(b.title)}</option>`).join("");
      bpId = $("bpSelect").value;
    }
    const p = await apiReq("POST", `/api/v1/blueprints/${encodeURIComponent(bpId)}/preview`, tok, {});
    const c = p.cost_comparison;
    $("workloadActionMsg").textContent = `${p.blueprint.title}: Peak ${c.weekday_peak_microcredits.toLocaleString()} uC vs Off-Peak/Spot ${c.off_peak_spot_microcredits.toLocaleString()} uC (save ${c.savings_pct}%)`;
  } catch (err) {
    $("workloadActionMsg").textContent = `Error: ${err.message}`;
  }
}

async function loadAuditChain() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("statusLine").textContent = "Enter operator Bearer token first."; return; }
  try {
    const audit = await apiReq("GET", "/api/v1/audit/export?limit=25", tok);
    $("auditHeadText").textContent = `head=${String(audit.chain_head_sha256 || "").slice(0, 16)}...`;
    $("auditCountText").textContent = `${audit.count} hash-chained records verified`;
    const recs = (audit.records || []).slice(-25).reverse();
    $("auditBody").innerHTML = recs.length
      ? recs.map((r) => `<tr><td><span class="pill ok">${esc(r.event.action)}</span></td><td class="mono">${esc(r.event.actor_id)}</td><td class="mono">${esc(r.event.target_id)}</td><td class="mono">${esc(r.event.created_at)}</td><td class="mono">${esc(r.event_hash.slice(0, 16))}...</td></tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No audit records yet.</td></tr>';
  } catch (err) {
    $("auditCountText").textContent = `Error: ${err.message}`;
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
    } else if (btn.dataset.stopWs) {
      await apiReq("POST", `/api/v1/workspaces/${encodeURIComponent(btn.dataset.stopWs)}/stop`, tok);
      await connectAndLoad();
    } else if (btn.dataset.revokeKey) {
      await apiReq("POST", `/api/v1/api-keys/${encodeURIComponent(btn.dataset.revokeKey)}/revoke`, tok);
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

async function bookCalendarSlot() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v2PanelLog").textContent = "Connect with Bearer token first."; return; }
  const start = new Date(Date.now() + 3600000).toISOString();
  const end = new Date(Date.now() + 10800000).toISOString();
  const res = await fetch("/api/v1/reservations/calendar", {
    method: "POST",
    headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
    body: JSON.stringify({
      title: $("calTitle").value.trim() || "Scheduled GPU Run",
      gpu_sku: $("calSku").value,
      gpu_count: parseInt($("calGpus").value || "2", 10),
      start_at: start,
      end_at: end,
      project_id: $("projectInput").value.trim() || "default",
    }),
  });
  const data = await res.json();
  $("v2PanelLog").textContent = JSON.stringify(data, null, 2);
}

async function loadArtifactRegistry() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v2PanelLog").textContent = "Connect with Bearer token first."; return; }
  const res = await fetch("/api/v1/artifacts", { headers: { Authorization: "Bearer " + tok } });
  const data = await res.json();
  $("v2PanelLog").textContent = JSON.stringify(data, null, 2);
}

async function scanAnomalies() {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v2PanelLog").textContent = "Connect with Bearer token first."; return; }
  const res = await fetch("/api/v1/telemetry/evaluate-anomalies", {
    method: "POST",
    headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  const data = await res.json();
  $("v2PanelLog").textContent = JSON.stringify(data, null, 2);
}

async function v3ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v3ControlLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v3ControlLog").textContent = JSON.stringify(data, null, 2);
  return data;
}

async function runPlan3d() {
  await v3ApiCall("/api/v1/training/plan-3d-parallel", "POST", {
    model_params_b: parseFloat($("v3ParamsB").value || "70"),
    nodes: parseInt($("v3Nodes").value || "2", 10),
    gpus_per_node: 8,
    gpu_sku: $("v3Sku").value,
  });
}

async function runPlanGrpo() {
  await v3ApiCall("/api/v1/ai-workloads/grpo-plan", "POST", {
    actor_params_b: parseFloat($("v3ParamsB").value || "70"),
    total_gpus: parseInt($("v3Nodes").value || "2", 10) * 8,
    gpu_sku: $("v3Sku").value,
    colocated_sleep_wake: true,
  });
}

async function runSimSched() {
  await v3ApiCall("/api/v1/scheduler/simulate", "POST", {
    algorithms: ["fifo", "priority", "easy_backfill", "tiresias_las", "deadline_edf", "heterogeneity_affinity"],
    cluster_nodes: [{ node: "gpu-node-01", total_gpus: 8, free_gpus: 4 }],
  });
}

async function loadPartitionsHeatmap() {
  const data = await v3ApiCall("/api/v1/scheduler/partitions", "GET");
  if (!data || !data.items) return;
  const box = $("v3GpuHeatmap");
  box.innerHTML = "";
  for (const p of data.items) {
    const card = document.createElement("div");
    card.style.cssText = "padding:8px 12px;border:1px solid #334155;border-radius:8px;background:#0f172a;font-size:12px;";
    card.textContent = `${p.name} · alg=${p.algorithm} · max=${p.max_gpus}GPU · scope=${p.preemption_scope}`;
    box.appendChild(card);
  }
}

async function runEvalIam() {
  await v3ApiCall("/api/v1/iam/evaluate", "POST", {
    principals: [$("iamPrincipal").value.trim() || "user:alice"],
    extra_roles: [$("iamRole").value],
    action: $("iamAction").value.trim() || "jobs:submit",
    resource: "*",
    context: { gpus: 2, priority_tier: "normal" },
  });
}

async function runApproveJob() {
  const jid = $("approveJobId").value.trim();
  if (!jid) { $("v3ControlLog").textContent = "Enter a PendingApproval job_id first."; return; }
  await v3ApiCall(`/api/v1/scheduler/jobs/${encodeURIComponent(jid)}/approval`, "POST", { approved: true, note: "Approved via v3.0 /ui Inbox" });
}

async function v31ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v31DxLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v31DxLog").textContent = JSON.stringify(data, null, 2);
  return data;
}

async function runHfDeploy() {
  await v31ApiCall("/api/v1/quick/deploy-model", "POST", {
    model_ref: $("hfDeployRef").value.trim() || "hf://Qwen/Qwen2.5-72B-Instruct",
    gpu_sku: $("v3Sku").value,
  });
}

async function runPgAnthropic() {
  await v31ApiCall("/v1/messages", "POST", {
    model: $("pgModel").value.trim() || "qwen2.5-72b-instruct",
    max_tokens: 128,
    messages: [{ role: "user", content: $("pgPrompt").value.trim() || "Hello" }],
  });
}

async function runPgRerank() {
  await v31ApiCall("/v1/rerank", "POST", {
    model: "bge-reranker-v2-m3",
    query: $("pgPrompt").value.trim() || "H100 utilization",
    documents: ["H100 cluster average GPU utilization is 87%.", "Cafeteria menu for Friday."],
    top_n: 2,
  });
}

async function runDiagSample() {
  await v31ApiCall("/api/v1/diagnostics/analyze-failure", "POST", {
    job_id: "sample-train-job",
    exit_code: 137,
    log_lines: ["RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB"],
  });
}

async function v32ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v32GovLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v32GovLog").textContent = JSON.stringify(data, null, 2);
  return data;
}

async function runCalcRoi() {
  await v32ApiCall("/api/v1/capacity/roi-plan", "POST", {
    gpu_sku: $("v3Sku").value,
    gpu_count: parseInt($("roiGpus").value || "8", 10),
    expected_utilization_pct: parseFloat($("roiUtil").value || "75"),
  });
}

async function runEvalTool() {
  await v32ApiCall("/api/v1/guardrails/tools/evaluate", "POST", {
    tool_name: $("toolCheckName").value.trim() || "deploy_production",
    arguments: { target: "prod-cluster" },
  });
}

async function runExportDr() {
  await v32ApiCall("/api/v1/dr/export", "POST", {});
}

async function v34ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v34MonitorLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v34MonitorLog").textContent = JSON.stringify(data, null, 2);
  return data;
}

function renderV34Heatmap(gpus) {
  const grid = $("v34GpuGrid");
  grid.innerHTML = "";
  const colors = { Healthy: "#064e3b", IdleWarning: "#78350f", ThermalWarning: "#7c2d12", CriticalFault: "#7f1d1d", IdleFree: "#1e293b" };
  for (const g of gpus || []) {
    const card = document.createElement("div");
    const bg = colors[g.health_state] || "#1e293b";
    card.style.cssText = `padding:8px 10px;border:1px solid #334155;border-radius:8px;background:${bg};font-size:12px;`;
    card.textContent = `${g.node}/gpu-${g.gpu_index} [${g.health_state}] SM:${g.sm_util_pct}% ${g.temp_c}C ${g.power_w}W`;
    grid.appendChild(card);
  }
}

function renderV34Sparkline(points) {
  const svg = $("v34SparklineSvg");
  if (!svg || !points || points.length === 0) return;
  const coords = points.map((pt, i) => {
    const x = points.length === 1 ? 180 : Math.round((i / (points.length - 1)) * 340) + 10;
    const y = Math.round(50 - (Math.min(100, Math.max(0, Number(pt.avg_sm_util_pct || 0))) / 100) * 44);
    return `${x},${y}`;
  }).join(" ");
  svg.innerHTML = `<polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${coords}" />`;
}

async function refreshClusterMonitor() {
  const ov = await v34ApiCall("/api/v1/cluster-monitor/overview", "GET");
  if (!ov) return;
  $("v34ClusterKpi").textContent = `Nodes:${ov.ready_nodes}/${ov.total_nodes} · GPUs:${ov.allocated_gpus}/${ov.total_gpus} · SM:${ov.avg_sm_util_pct}% · ${ov.total_power_kw}kW · Alerts:${ov.active_alerts_count}`;
  const gpus = await v34ApiCall("/api/v1/cluster-monitor/gpus", "GET");
  if (gpus && gpus.items) renderV34Heatmap(gpus.items);
  const hist = await v34ApiCall("/api/v1/cluster-monitor/history", "GET");
  if (hist && hist.points) renderV34Sparkline(hist.points);
}

async function ingestSampleClusterMon() {
  await v34ApiCall("/api/v1/cluster-monitor/ingest", "POST", {
    pending_queue_depth: 2,
    nodes: [
      {
        node: "gpu-h100-01", ready: true, cpu_util_pct: 52, ram_util_pct: 64,
        gpus: [
          { gpu_index: 0, gpu_sku: "NVIDIA-H100-80GB", temp_c: 64, power_w: 480, sm_util_pct: 91, vram_used_gib: 68, allocated: true, pod_name: "train-70b-0", team: "nlp" },
          { gpu_index: 1, gpu_sku: "NVIDIA-H100-80GB", temp_c: 41, power_w: 85, sm_util_pct: 1.5, vram_used_gib: 24, allocated: true, idle_minutes: 45, pod_name: "jupyter-zombie", team: "vision" },
          { gpu_index: 2, gpu_sku: "NVIDIA-H100-80GB", temp_c: 34, power_w: 65, sm_util_pct: 0, vram_used_gib: 0, allocated: false },
        ],
      },
    ],
  });
  await refreshClusterMonitor();
}

async function loadIdleRadar() { await v34ApiCall("/api/v1/cluster-monitor/idle-radar", "GET"); }
async function loadClusterAlerts() { await v34ApiCall("/api/v1/cluster-monitor/alerts", "GET"); }

let nocTimer = null;
function toggleNocLive() {
  if (nocTimer) {
    clearInterval(nocTimer);
    nocTimer = null;
    $("nocLiveToggleBtn").textContent = "Start Live NOC Auto-Refresh";
    return;
  }
  $("nocLiveToggleBtn").textContent = "Stop Live NOC Auto-Refresh (5s)";
  refreshClusterMonitor();
  nocTimer = setInterval(refreshClusterMonitor, 5000);
}

async function v35ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v35OpsLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v35OpsLog").textContent = JSON.stringify(data, null, 2);
  return data;
}

async function runIdleReaper() { await v35ApiCall("/api/v1/cluster-monitor/reap-idle", "POST", { force: true, dry_run: true }); }
async function runDailyDigest() { await v35ApiCall("/api/v1/cluster-monitor/daily-digest", "POST", { dispatch: false }); }
async function runMigrateSlurm() {
  await v35ApiCall("/api/v1/migrate/slurm", "POST", {
    script_text: "#!/bin/bash\\n#SBATCH --job-name=llama3-sft\\n#SBATCH --partition=gpu\\n#SBATCH --nodes=2\\n#SBATCH --gres=gpu:h100:4\\n#SBATCH --time=06:00:00\\nsrun torchrun train.py --epochs 3",
  });
}
async function runEvalAb() {
  await v35ApiCall("/api/v1/evals/runs", "POST", {
    name: "ui-ab-eval",
    candidates: [
      { name: "base-8b", model: "llama-3-8b", cost_per_1k_microcredits: 60 },
      { name: "ft-72b", model: "qwen2.5-72b-instruct:lora", cost_per_1k_microcredits: 180 },
    ],
    cases: [
      { id: "c1", prompt: "Return GPU status JSON", expected: "ok", expect_json: true },
      { id: "c2", prompt: "Explain DRA scheduling", expected: "DRA scheduling", required_keywords: ["dra"] },
    ],
  });
}

$("oidcLoginBtn").addEventListener("click", startOidcLogin);
$("connectBtn").addEventListener("click", connectAndLoad);
$("refreshMetricsBtn").addEventListener("click", loadPublicStatus);
$("launchWsBtn").addEventListener("click", launchWorkspace);
$("downloadCsvBtn").addEventListener("click", downloadChargebackCsv);
$("quoteMigBtn").addEventListener("click", quoteMig);
$("createKeyBtn").addEventListener("click", createScopedKey);
$("previewBpBtn").addEventListener("click", previewBlueprint);
$("bookCalBtn").addEventListener("click", bookCalendarSlot);
$("refreshArtifactsBtn").addEventListener("click", loadArtifactRegistry);
$("scanAnomaliesBtn").addEventListener("click", scanAnomalies);
$("plan3dBtn").addEventListener("click", runPlan3d);
$("planGrpoBtn").addEventListener("click", runPlanGrpo);
$("simSchedBtn").addEventListener("click", runSimSched);
$("loadPartitionsBtn").addEventListener("click", loadPartitionsHeatmap);
$("evalIamBtn").addEventListener("click", runEvalIam);
$("approveJobBtn").addEventListener("click", runApproveJob);
$("hfDeployBtn").addEventListener("click", runHfDeploy);
$("pgAnthropicBtn").addEventListener("click", runPgAnthropic);
$("pgRerankBtn").addEventListener("click", runPgRerank);
$("diagOomBtn").addEventListener("click", runDiagSample);
$("calcRoiBtn").addEventListener("click", runCalcRoi);
$("evalToolBtn").addEventListener("click", runEvalTool);
$("exportDrBtn").addEventListener("click", runExportDr);
$("refreshClusterMonBtn").addEventListener("click", refreshClusterMonitor);
$("sampleClusterMonBtn").addEventListener("click", ingestSampleClusterMon);
$("loadIdleRadarBtn").addEventListener("click", loadIdleRadar);
$("loadAlertsBtn").addEventListener("click", loadClusterAlerts);
$("nocLiveToggleBtn").addEventListener("click", toggleNocLive);
$("reapIdleBtn").addEventListener("click", runIdleReaper);
$("dailyDigestBtn").addEventListener("click", runDailyDigest);
$("migrateSlurmBtn").addEventListener("click", runMigrateSlurm);
$("runEvalAbBtn").addEventListener("click", runEvalAb);

// --- v3.6 Everyday UX: Role Tabs, Ctrl+K Command Palette, KO/EN Toggle & Copilot/Advisor/Onboarding ---
const I18N = {
  en: {
    title: "Kube GPU Cloud Console",
    status: "All-in-One GPU Console: Role Tabs, Ctrl+K Palette, Air-Gapped Copilot, Live NOC, Workspaces, LLMOps & FinOps.",
    tabs: { all: "All Panels", noc: "Live NOC & Auto-Reaper", researcher: "Researcher Studio", llm: "LLM & Eval Lab", finops: "Scheduler & FinOps", admin: "Admin & Security" },
  },
  ko: {
    title: "Kube GPU Cloud 통합 콘솔",
    status: "올인원 GPU 클라우드 콘솔: 역할별 탭 · Ctrl+K 빠른 검색 · 폐쇄망 코파일럿 · 실시간 NOC 관제 · 연구자/LLMOps/FinOps",
    tabs: { all: "전체 보기", noc: "실시간 NOC 관제", researcher: "연구자 스튜디오", llm: "LLM & Eval 랩", finops: "스케줄러 & FinOps", admin: "운영 & 보안" },
  },
};
let curLang = "en";
function toggleLanguage() {
  curLang = curLang === "en" ? "ko" : "en";
  const t = I18N[curLang];
  $("consoleTitle").textContent = t.title;
  $("statusLine").textContent = t.status;
  document.querySelectorAll("#roleTabBar .tabbtn").forEach((btn) => {
    const k = btn.getAttribute("data-tab");
    if (k && t.tabs[k]) btn.textContent = t.tabs[k];
  });
}

function sectionTabs(sec) {
  const id = sec.id || "";
  const txt = (sec.querySelector("h2")?.textContent || "").toLowerCase();
  if (id === "v35OpsMigration") return ["noc", "researcher"];
  if (id === "v34ClusterMonitor" || txt.includes("sse")) return ["noc"];
  if (id === "v36EverydayUx" || id === "v40SmartAllocator" || txt.includes("workspace") || txt.includes("blueprint") || txt.includes("calendar") || txt.includes("artifact")) return ["researcher"];
  if (id === "v31Playground" || txt.includes("openai") || txt.includes("eval")) return ["llm"];
  if (id === "v3ControlCenter" || txt.includes("credit") || txt.includes("mig") || txt.includes("roi")) return ["finops"];
  return ["admin"];
}

function applyRoleTab(tab) {
  document.querySelectorAll("#roleTabBar .tabbtn").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-tab") === tab);
  });
  document.querySelectorAll("main > section").forEach((sec) => {
    sec.style.display = (tab === "all" || sectionTabs(sec).includes(tab)) ? "" : "none";
  });
}

function renderPaletteItems(filterText) {
  const list = $("cmdPaletteList");
  list.innerHTML = "";
  const q = (filterText || "").trim().toLowerCase();
  const sections = Array.from(document.querySelectorAll("main > section"));
  for (const sec of sections) {
    const label = (sec.querySelector("h2 span")?.textContent || sec.id || "Section").trim();
    if (!q || label.toLowerCase().includes(q)) {
      const item = document.createElement("div");
      item.className = "pal-item";
      item.innerHTML = `<span>${label}</span><span class="mono" style="color:var(--muted);">Jump</span>`;
      item.addEventListener("click", () => {
        applyRoleTab("all");
        closePalette();
        sec.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      list.appendChild(item);
    }
  }
  if (q) {
    const askItem = document.createElement("div");
    askItem.className = "pal-item";
    askItem.innerHTML = `<span>Ask Air-Gapped Copilot: "${filterText}"</span><span class="mono" style="color:var(--ok);">Enter</span>`;
    askItem.addEventListener("click", () => {
      $("copilotQueryInput").value = filterText;
      closePalette();
      runAskCopilot();
    });
    list.appendChild(askItem);
  }
}

function openPalette() {
  $("cmdPaletteOverlay").style.display = "flex";
  $("cmdPaletteInput").value = "";
  renderPaletteItems("");
  $("cmdPaletteInput").focus();
}
function closePalette() { $("cmdPaletteOverlay").style.display = "none"; }

async function v36ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v36UxLog").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v36UxLog").textContent = JSON.stringify(data, null, 2);
  return data;
}
async function runAskCopilot() { await v36ApiCall("/api/v1/copilot/query", "POST", { query: $("copilotQueryInput").value || "클러스터 상태" }); }
async function runEstimatePlan() { await v36ApiCall("/api/v1/advisor/submit-plan", "POST", { gpu_sku: "NVIDIA-H100-80GB", gpus: 4, duration_hours: 6 }); }
async function runBootstrapTeam() { await v36ApiCall("/api/v1/onboarding/bootstrap-team", "POST", { team_name: "demo-lab-" + Date.now().toString().slice(-4), monthly_budget_microcredits: 250000, volume_size_gib: 100 }); }
async function runListCkpts() { await v36ApiCall("/api/v1/checkpoints/catalog", "GET"); }
async function runGenIdeConnect() { await v36ApiCall("/api/v1/workspaces/ws-demo-01/connect-profile", "POST", { ide: "vscode", local_port: 8888 }); }

document.querySelectorAll("#roleTabBar .tabbtn").forEach((b) => {
  b.addEventListener("click", () => applyRoleTab(b.getAttribute("data-tab") || "all"));
});
$("langToggleBtn").addEventListener("click", toggleLanguage);
$("openPaletteBtn").addEventListener("click", openPalette);
$("closePaletteBtn").addEventListener("click", closePalette);
$("cmdPaletteInput").addEventListener("input", (e) => renderPaletteItems(e.target.value));
$("cmdPaletteInput").addEventListener("keydown", (e) => {
  if (e.key === "Escape") closePalette();
  if (e.key === "Enter" && e.target.value.trim()) {
    $("copilotQueryInput").value = e.target.value.trim();
    closePalette();
    runAskCopilot();
  }
});
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); }
  if (e.key === "Escape") closePalette();
});
$("askCopilotBtn").addEventListener("click", runAskCopilot);
$("estimatePlanBtn").addEventListener("click", runEstimatePlan);
$("bootstrapTeamBtn").addEventListener("click", runBootstrapTeam);
$("listCkptsBtn").addEventListener("click", runListCkpts);
$("genIdeConnectBtn").addEventListener("click", runGenIdeConnect);

async function v37ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v37Log").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v37Log").textContent = JSON.stringify(data, null, 2);
  return data;
}
$("v37PackBtn").addEventListener("click", () => v37ApiCall("/api/v1/serving-fleet/pack", "POST", {
  gpu_sku: "NVIDIA-H100-80GB",
  models: [
    { name: "llama3-8b", kind: "llm", vram_gib: 16, kv_cache_gib: 12 },
    { name: "bge-m3", kind: "embedding", vram_gib: 4, kv_cache_gib: 2 },
    { name: "bge-reranker", kind: "reranker", vram_gib: 4, kv_cache_gib: 1 },
    { name: "whisper-v3-turbo", kind: "audio", vram_gib: 6, kv_cache_gib: 2 },
  ],
}));
$("v37SlotsBtn").addEventListener("click", () => v37ApiCall("/api/v1/reservations/calendar/find-slots", "POST", { gpu_sku: "NVIDIA-H100-80GB", gpu_count: 4, duration_hours: 4 }));
$("v37DeployAppBtn").addEventListener("click", () => v37ApiCall("/api/v1/apps", "POST", { name: "ui-gradio-demo", framework: "gradio", gpu_count: 1, scale_to_zero_idle_min: 15 }));
$("v37InvoiceBtn").addEventListener("click", () => v37ApiCall("/api/v1/billing/invoices/generate", "POST", { team_id: "nlp-core", cost_center: "CC-2026-AI", grant_code: "KETI-RND-01", line_items: [{ description: "H100 Training", gpu_sku: "NVIDIA-H100-80GB", gpu_hours: 48, unit_microcredits: 3100 }] }));
$("v37EvalAutoBtn").addEventListener("click", () => v37ApiCall("/api/v1/automations/evaluate", "POST", { event_type: "gpu.telemetry", metrics: { gpu_temp_c: 86 }, dry_run: true }));

async function v40ApiCall(path, method, payload) {
  const tok = $("tokenInput").value.trim();
  if (!tok) { $("v40Log").textContent = "Connect with Bearer token first."; return null; }
  const opts = { method, headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" } };
  if (payload !== undefined) opts.body = JSON.stringify(payload);
  const res = await fetch(path, opts);
  const data = await res.json();
  $("v40Log").textContent = JSON.stringify(data, null, 2);
  return data;
}
$("v40MatchGpuBtn").addEventListener("click", () => v40ApiCall("/api/v1/allocator/match", "POST", {
  workload_type: $("v40WorkloadType").value,
  model_params_b: parseFloat($("v40ParamsB").value || "14"),
  objective: $("v40Objective").value,
}));
$("v40AllocGpuBtn").addEventListener("click", () => v40ApiCall("/api/v1/allocator/allocate", "POST", {
  workload_name: "ui-smart-alloc",
  workload_type: $("v40WorkloadType").value,
  model_params_b: parseFloat($("v40ParamsB").value || "14"),
  objective: $("v40Objective").value,
}));
$("v40K8sJournalBtn").addEventListener("click", () => v40ApiCall("/api/v1/execution/k8s/journal", "GET"));
$("v40StorageStatsBtn").addEventListener("click", () => v40ApiCall("/api/v1/ops/storage/stats", "GET"));
$("submitWorkloadBtn").addEventListener("click", submitWorkload);
$("requestLeaseBtn").addEventListener("click", requestLease);
$("loadAuditBtn").addEventListener("click", loadAuditChain);
$("sseToggleBtn").addEventListener("click", toggleSse);
loadPublicStatus();
initOidcSso();
</script>
</body>
</html>
"""


def _ui_oidc_config() -> dict[str, object]:
    issuer = os.environ.get("GPU_PLATFORM_UI_OIDC_ISSUER", "").strip()
    client_id = os.environ.get("GPU_PLATFORM_UI_OIDC_CLIENT_ID", "").strip()
    scope = os.environ.get("GPU_PLATFORM_UI_OIDC_SCOPE", "openid profile email").strip()
    if issuer and client_id:
        return {"enabled": True, "issuer": issuer, "client_id": client_id, "scope": scope}
    return {"enabled": False}


def _dashboard_csp() -> str:
    cfg = _ui_oidc_config()
    connect = "'self'"
    if cfg.get("enabled"):
        parsed = urllib.parse.urlparse(str(cfg["issuer"]))
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            connect = f"'self' {parsed.scheme}://{parsed.netloc}"
    return (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "script-src 'unsafe-inline'; "
        "style-src 'unsafe-inline'; "
        f"connect-src {connect}; "
        "frame-ancestors 'none'"
    )


def is_ui_enabled(explicit: bool | None = None) -> bool:
    """Return whether the browser Web Console (/ui) is enabled (set GPU_PLATFORM_UI_ENABLED=false for headless API/CLI mode)."""
    if explicit is not None:
        return bool(explicit)
    raw = os.environ.get("GPU_PLATFORM_UI_ENABLED", "true").strip().lower()
    return raw not in {"false", "0", "no", "off"}


def register_dashboard_route(app, *, enabled: bool | None = None) -> bool:
    active = is_ui_enabled(enabled)
    app.state.ui_enabled = active
    if not active:
        return False

    @app.get("/ui/auth/config", include_in_schema=False)
    async def dashboard_auth_config():
        return JSONResponse(_ui_oidc_config(), headers={"Cache-Control": "no-store"})

    @app.get("/ui", include_in_schema=False)
    async def dashboard_ui():
        return HTMLResponse(
            DASHBOARD_HTML,
            headers={
                "Content-Security-Policy": _dashboard_csp(),
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-store",
            },
        )

    return True
