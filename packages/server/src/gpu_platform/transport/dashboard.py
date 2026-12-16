"""Kube GPU Cloud v4.2.0 Enterprise 3-Pane Web Console (GCP/Azure/Notion-inspired UX).

Features:
- Light & Dark themes (persisted in localStorage, zero external CDN dependencies).
- Auto-Onboarding First-Time Admin Setup & Login Gate: detects `has_users: false` on boot and
  immediately presents the PlatformSuperAdmin setup wizard (with password confirmation), or
  prompts clean Sign In when unauthenticated.
- Interactive Cluster Topology Map (`Cluster -> Zone/Rack -> Node -> GPU / NVLink / MIG / Pod`)
  and Real-Time 4-Chart Multi-Metric Monitoring Hub (SM%, VRAM, Thermal/Power, Allocation/Health)
  with live K8s sync and configurable auto-refresh intervals.
- 3-Pane Application Shell: Slim Top Bar, Left Domain Navigation Sidebar (8 views, zero version clutter),
  Spacious Central Dashboard with structured cards/tables/progress bars, and Collapsible Right Utility Sidebar
  (AI Copilot Chat, Live SSE Feed, and API JSON Inspector).
- Dedicated Login & Session Management: Local ID/Password (+ first-time admin setup), OIDC PKCE SSO,
  and Scoped API Key (gp_sk_...) login, plus full Users, Teams & Hybrid IAM Administration Hub.
- Strict CSP (`frame-ancestors 'none'`, `img-src 'self' data:`) and 100% optional headless mode
  (`GPU_PLATFORM_UI_ENABLED=false` returns 404).
"""

from __future__ import annotations

import os
import urllib.parse
from pathlib import Path

from fastapi.responses import HTMLResponse, JSONResponse, Response

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%236366f1'/%3E%3Cstop offset='1' stop-color='%238b5cf6'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='32' height='32' rx='9' fill='url(%23g)'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-size='16' font-weight='800' fill='white'%3EG%3C/text%3E%3C/svg%3E" />
<title>Kube GPU Cloud Console</title>
<style>
  :root, [data-theme="light"] {
    --bg: #f8f9fb;
    --surface: #ffffff;
    --surface-2: #f3f4f6;
    --surface2: #f3f4f6;
    --sidebar: #fbfbfc;
    --surface-hover: #f1f3f7;
    --border: rgba(15, 23, 42, 0.08);
    --border-strong: rgba(15, 23, 42, 0.14);
    --text: #09090b;
    --muted: #6b7280;
    --accent: #6366f1;
    --accent2: #8b5cf6;
    --primary: #6366f1;
    --accent-hover: #4f46e5;
    --accent-soft: rgba(99, 102, 241, 0.09);
    --btn-primary-bg: #09090b;
    --btn-primary-fg: #fafafa;
    --btn-primary-hover: #27272a;
    --grad-accent: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
    --grad-ok: linear-gradient(90deg, #10b981 0%, #34d399 100%);
    --grad-warn: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%);
    --grad-bad: linear-gradient(90deg, #ef4444 0%, #f43f5e 100%);
    --ok: #059669;
    --ok-soft: rgba(16, 185, 129, 0.10);
    --warn: #d97706;
    --warn-soft: rgba(245, 158, 11, 0.11);
    --bad: #e11d48;
    --bad-soft: rgba(225, 29, 72, 0.10);
    --code-bg: #0b0c10;
    --code-text: #e4e4e7;
    --topbar-bg: rgba(255, 255, 255, 0.84);
    --card-sheen: inset 0 1px 0 rgba(255, 255, 255, 0.9);
    --dot-grid: radial-gradient(rgba(15, 23, 42, 0.055) 1px, transparent 1px);
    --ambient: radial-gradient(ellipse 68% 36% at 50% -14%, rgba(99, 102, 241, 0.08), transparent 68%), radial-gradient(ellipse 40% 28% at 85% 0%, rgba(139, 92, 246, 0.05), transparent 65%);
    --shadow: 0 1px 2px rgba(9,9,11,0.04), 0 6px 20px rgba(9,9,11,0.03);
    --shadow-lg: 0 24px 60px rgba(9,9,11,0.14);
  }
  [data-theme="dark"] {
    --bg: #070709;
    --surface: #0e0f13;
    --surface-2: #16171d;
    --surface2: #16171d;
    --sidebar: #09090c;
    --surface-hover: rgba(255, 255, 255, 0.048);
    --border: rgba(255, 255, 255, 0.075);
    --border-strong: rgba(255, 255, 255, 0.14);
    --text: #fafafa;
    --muted: #9ca3af;
    --accent: #818cf8;
    --accent2: #a78bfa;
    --primary: #818cf8;
    --accent-hover: #6366f1;
    --accent-soft: rgba(129, 140, 248, 0.12);
    --btn-primary-bg: #fafafa;
    --btn-primary-fg: #09090b;
    --btn-primary-hover: #e4e4e7;
    --grad-accent: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
    --grad-ok: linear-gradient(90deg, #10b981 0%, #34d399 100%);
    --grad-warn: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%);
    --grad-bad: linear-gradient(90deg, #f43f5e 0%, #fb7185 100%);
    --ok: #34d399;
    --ok-soft: rgba(52, 211, 153, 0.12);
    --warn: #fbbf24;
    --warn-soft: rgba(251, 191, 36, 0.12);
    --bad: #fb7185;
    --bad-soft: rgba(251, 113, 133, 0.12);
    --code-bg: #08090c;
    --code-text: #e4e4e7;
    --topbar-bg: rgba(9, 9, 12, 0.80);
    --card-sheen: inset 0 1px 0 rgba(255, 255, 255, 0.055);
    --dot-grid: radial-gradient(rgba(255, 255, 255, 0.04) 1px, transparent 1px);
    --ambient: radial-gradient(ellipse 68% 36% at 50% -14%, rgba(99, 102, 241, 0.16), transparent 68%), radial-gradient(ellipse 42% 28% at 86% -4%, rgba(139, 92, 246, 0.10), transparent 64%);
    --shadow: 0 1px 2px rgba(0,0,0,0.45), 0 10px 30px rgba(0,0,0,0.28);
    --shadow-lg: 0 28px 72px rgba(0,0,0,0.78);
  }

  * { box-sizing: border-box; }
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 999px; }
  ::-webkit-scrollbar-thumb:hover { background: var(--muted); }
  html, body { height: 100%; margin: 0; }
  body {
    font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
    background: var(--bg);
    color: var(--text);
    font-size: 13.5px;
    line-height: 1.5;
    overflow: hidden;
    -webkit-font-smoothing: antialiased;
    font-feature-settings: "cv02", "cv03", "cv04", "cv11";
  }
  .ico { width: 15px; height: 15px; flex-shrink: 0; display: inline-block; vertical-align: -2px; stroke-width: 1.75; }
  .ico-sm { width: 13px; height: 13px; flex-shrink: 0; display: inline-block; vertical-align: -2px; stroke-width: 1.8; }

  /* --- Top Bar (Commercial Linear / Vercel / OpenRouter Chrome) --- */
  .topbar {
    height: 52px;
    background: var(--topbar-bg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 16px;
    gap: 12px;
    position: relative;
    z-index: 40;
  }
  .topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; letter-spacing: -0.025em; white-space: nowrap; }
  .brand-mark {
    width: 24px; height: 24px; border-radius: 7px;
    background: var(--btn-primary-bg); color: var(--btn-primary-fg);
    display: grid; place-items: center; flex-shrink: 0;
  }
  .breadcrumb { color: var(--muted); font-size: 13px; border-left: 1px solid var(--border); padding-left: 10px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 500; }
  .search-trigger {
    flex: 1; max-width: 340px; min-width: 150px; height: 32px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--surface-2); color: var(--muted);
    border: 1px solid var(--border); border-radius: 8px;
    padding: 0 10px; font-size: 12.5px; font-weight: 400; cursor: pointer;
    box-shadow: none;
    transition: border-color 0.14s, background 0.14s, color 0.14s; white-space: nowrap; overflow: hidden;
  }
  .search-trigger > span:first-child { display: inline-flex; align-items: center; gap: 7px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
  .search-trigger:hover { border-color: var(--border-strong); color: var(--text); background: var(--surface); box-shadow: none; }
  .kbd { flex-shrink: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 10.5px; padding: 1px 5px; border-radius: 4px; background: var(--surface); border: 1px solid var(--border); color: var(--muted); }
  .topbar-right { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
  .icon-btn {
    height: 30px; min-width: 30px; padding: 0 8px; border-radius: 7px;
    background: transparent; color: var(--muted); border: 1px solid transparent;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    font-size: 12px; font-weight: 500; box-shadow: none; cursor: pointer;
  }
  .icon-btn:hover { background: var(--surface-hover); color: var(--text); border-color: var(--border); box-shadow: none; opacity: 1; }
  .status-pill {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 11.5px; font-weight: 500; padding: 4px 9px; border-radius: 999px;
    background: var(--surface-2); color: var(--muted); border: 1px solid var(--border);
    white-space: nowrap;
  }
  .status-pill.ok { color: var(--text); }
  .status-pill::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--muted); flex-shrink: 0; }
  .status-pill.ok::before { background: var(--ok); box-shadow: 0 0 0 2px var(--ok-soft); }
  .status-pill.warn::before { background: var(--warn); }
  .status-pill.bad::before { background: var(--bad); }

  /* --- 3-Pane Shell --- */
  .shell { display: flex; height: calc(100vh - 52px); width: 100%; overflow: hidden; position: relative; }

  /* Left Navigation Sidebar */
  .left-sidebar {
    width: 232px; flex-shrink: 0;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
    display: flex; flex-direction: column;
    overflow-y: auto;
    transition: transform 0.2s ease;
  }
  .nav-group { padding: 10px 10px 2px; }
  .nav-group-toggle {
    width: 100%; background: transparent; border: none; color: var(--muted);
    font-size: 10.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em;
    padding: 5px 8px; border-radius: 6px; cursor: pointer; box-shadow: none;
    display: flex; align-items: center; justify-content: space-between;
  }
  .nav-group-toggle:hover { background: transparent; color: var(--text); box-shadow: none; }
  .nav-chevron { transition: transform 0.16s ease; font-size: 10px; opacity: 0.65; }
  .nav-group.collapsed .nav-chevron { transform: rotate(-90deg); }
  .nav-group-items { display: flex; flex-direction: column; gap: 1px; padding-top: 2px; }
  .nav-group.collapsed .nav-group-items { display: none; }
  .nav-item.sub { padding-left: 10px; font-size: 13px; }
  .cluster-select {
    background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
    border-radius: 7px; padding: 4px 9px; font-size: 12px; font-weight: 500;
    max-width: 210px; cursor: pointer; height: 30px;
  }
  .cluster-select:focus { outline: none; border-color: var(--border-strong); box-shadow: none; }
  .nav-item {
    width: 100%; text-align: left; justify-content: flex-start; background: transparent; color: var(--muted);
    border: none; border-radius: 7px; padding: 6.5px 9px; margin-bottom: 1px;
    display: flex; align-items: center; gap: 9px; font-size: 13px; font-weight: 500;
    cursor: pointer; box-shadow: none; transition: background 0.12s, color 0.12s;
  }
  .nav-item:hover { background: var(--surface-hover); color: var(--text); box-shadow: none; opacity: 1; }
  .nav-item.active {
    background: var(--surface-2); color: var(--text); font-weight: 600;
    box-shadow: inset 2px 0 0 var(--accent);
  }
  .nav-item.active .nav-ico { color: var(--accent); opacity: 1; }
  .nav-ico { width: 16px; height: 16px; display: inline-flex; align-items: center; justify-content: center; opacity: 0.72; flex-shrink: 0; }
  .nav-pill { margin-left: auto; font-size: 10px; font-weight: 600; padding: 1px 6px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); }

  .sidebar-footer {
    margin-top: auto; padding: 10px;
    border-top: 1px solid var(--border);
    background: var(--sidebar);
  }
  .user-box {
    display: flex; align-items: center; gap: 9px;
    padding: 6px 8px; border-radius: 8px;
    background: transparent; border: 1px solid transparent;
  }
  .user-box:hover { background: var(--surface-hover); border-color: var(--border); }
  .avatar {
    width: 28px; height: 28px; border-radius: 50%;
    background: var(--surface-2); color: var(--text); border: 1px solid var(--border-strong);
    display: grid; place-items: center; font-weight: 600; font-size: 12px; flex-shrink: 0;
  }
  .user-meta { min-width: 0; flex: 1; }
  .user-name { font-size: 12.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .user-role { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* Center Workspace */
  .workspace {
    flex: 1; min-width: 0;
    overflow-y: auto;
    padding: 26px 34px 80px;
    background-color: var(--bg);
    background-image: var(--ambient), var(--dot-grid);
    background-size: 100% 100%, 24px 24px;
    background-attachment: local;
  }
  .workspace-inner { max-width: 1220px; margin: 0 auto; }
  .page-view { display: none; }
  .page-view.active { display: block; animation: fadeIn 0.16s ease; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }

  .page-header { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 14px; margin-bottom: 20px; }
  .page-header h2 { margin: 0; font-size: 23px; font-weight: 680; letter-spacing: -0.03em; line-height: 1.2; }
  .page-sub { color: var(--muted); font-size: 13px; margin-top: 4px; }

  /* Right Utility Sidebar */
  .right-sidebar {
    width: 348px; flex-shrink: 0;
    background: var(--surface);
    border-left: 1px solid var(--border);
    display: flex; flex-direction: column;
    overflow: hidden;
    transition: width 0.18s ease;
  }
  .right-sidebar.collapsed { width: 0; border-left: none; }
  .right-tabs { display: flex; border-bottom: 1px solid var(--border); padding: 8px 10px 0; gap: 4px; background: var(--sidebar); }
  .rtab {
    flex: 1; background: transparent; color: var(--muted); box-shadow: none;
    border: none; border-bottom: 2px solid transparent; border-radius: 6px 6px 0 0;
    padding: 7px 6px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .rtab.active { color: var(--text); border-bottom-color: var(--accent); background: var(--surface); }
  .right-pane { display: none; flex: 1; overflow-y: auto; padding: 14px; flex-direction: column; gap: 10px; }
  .right-pane.active { display: flex; }

  /* Copilot Chat */
  .chat-feed { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; padding-right: 2px; }
  .chat-msg { padding: 10px 12px; border-radius: 10px; font-size: 13px; line-height: 1.45; }
  .chat-msg.user { background: var(--btn-primary-bg); color: var(--btn-primary-fg); align-self: flex-end; max-width: 90%; }
  .chat-msg.bot { background: var(--bg); border: 1px solid var(--border); color: var(--text); align-self: flex-start; width: 100%; }
  .chat-cli { margin-top: 6px; padding: 6px 8px; border-radius: 6px; background: var(--surface); border: 1px solid var(--border); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: var(--accent); word-break: break-all; }
  .chat-input-bar { display: flex; gap: 6px; border-top: 1px solid var(--border); padding-top: 10px; }

  /* Cards, Grids, Forms, Tables */
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 14px; margin-bottom: 18px; }
  .alloc-form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .alloc-form-grid .field { margin-bottom: 0; }
  /* Multi-Cluster Fleet Overview Grid (Commercial Luminous Hardware Cards) */
  .fleet-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
  .fleet-card {
    border: 1px solid var(--border); border-radius: 13px; padding: 16px 18px;
    background: var(--surface); box-shadow: var(--card-sheen), var(--shadow);
    transition: border-color .16s ease, box-shadow .16s ease, transform .16s ease;
    display: flex; flex-direction: column; gap: 11px; position: relative; overflow: hidden;
  }
  .fleet-card:hover { border-color: var(--border-strong); transform: translateY(-1px); }
  .fleet-card.active-cls {
    border-color: rgba(129, 140, 248, 0.42);
    box-shadow: var(--card-sheen), 0 0 0 1px var(--accent-soft), var(--shadow);
  }
  .fleet-card.active-cls::before {
    content: ""; position: absolute; top: 0; left: 16px; right: 16px; height: 1.5px;
    background: linear-gradient(90deg, transparent, var(--accent), var(--accent2), transparent);
  }
  .fleet-card.unreachable { border-color: rgba(225,29,72,.38); background: rgba(225,29,72,.03); }
  .fleet-card-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .fleet-card-title { font-weight: 620; font-size: 14px; letter-spacing: -0.015em; display: flex; align-items: center; gap: 7px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .fleet-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; font-size: 11.5px; }
  .fleet-metric-box { background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; }
  .fleet-metric-lbl { font-size: 10.5px; color: var(--muted); }
  .fleet-metric-val { font-weight: 650; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; margin-top: 2px; font-variant-numeric: tabular-nums; }
  .fleet-sku-row { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
  .sku-chip { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 10.5px; padding: 2px 7px; border-radius: 6px; background: var(--surface-2); border: 1px solid var(--border); color: var(--muted); }
  .fleet-card-foot { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-top: auto; padding-top: 9px; border-top: 1px solid var(--border); font-size: 11.5px; color: var(--muted); }
  .kpi-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 13px;
    padding: 18px 20px; min-width: 0; box-shadow: var(--card-sheen), var(--shadow);
    position: relative; overflow: hidden;
    transition: border-color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease;
  }
  .kpi-card::before {
    content: ""; position: absolute; top: 0; left: 20px; right: 20px; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(129, 140, 248, 0.28), transparent);
    opacity: 0; transition: opacity 0.18s ease;
  }
  .kpi-card:hover { border-color: var(--border-strong); transform: translateY(-1px); }
  .kpi-card:hover::before { opacity: 1; }
  .kpi-label { font-size: 12px; font-weight: 500; color: var(--muted); margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .kpi-label > span:first-child { display: inline-flex; align-items: center; gap: 6px; }
  .kpi-value { font-size: 27px; font-weight: 680; letter-spacing: -0.035em; font-variant-numeric: tabular-nums; line-height: 1.1; }
  .kpi-sub { font-size: 11.5px; color: var(--muted); margin-top: 7px; font-variant-numeric: tabular-nums; }

  .panel {
    background: var(--surface); border: 1px solid var(--border); border-radius: 13px;
    padding: 20px 22px; margin-bottom: 16px; overflow-x: auto;
    box-shadow: var(--card-sheen), var(--shadow);
  }
  .panel-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 16px; }
  .panel-head h3 { margin: 0; font-size: 14.5px; font-weight: 620; letter-spacing: -0.018em; display: inline-flex; align-items: center; gap: 7px; }
  .panel-desc { font-size: 12px; color: var(--muted); margin-top: 2px; }
  .split-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; }
  .split-2-1 { display: grid; grid-template-columns: minmax(0, 1.9fr) minmax(290px, 1fr); gap: 16px; margin-bottom: 18px; }
  @media (max-width: 980px) { .split-2-1 { grid-template-columns: 1fr; } }

  /* Commercial Linear / OpenRouter Segmented Controls, Gauges & Terminal (v4.33.0) */
  .or-pill-group { display: inline-flex; background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 2px; gap: 2px; }
  .or-pill-btn { background: transparent; color: var(--muted); border: none; border-radius: 6px; padding: 4px 10px; font-size: 12px; font-weight: 500; cursor: pointer; box-shadow: none; transition: all 0.12s ease; }
  .or-pill-btn:hover { color: var(--text); background: transparent; box-shadow: none; }
  .or-pill-btn.active { background: var(--surface); color: var(--text); font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,0.08); }
  .or-gauge-track { height: 5px; border-radius: 999px; background: var(--surface-2); overflow: hidden; margin-top: 10px; }
  .or-gauge-fill { height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.35s cubic-bezier(.22,1,.36,1); }
  .or-gauge-fill.ok { background: var(--ok); }
  .or-gauge-fill.warn { background: var(--warn); }
  .or-gauge-fill.bad { background: var(--bad); }
  .or-spark { width: 58px; height: 20px; display: block; flex-shrink: 0; }
  .or-chart-wrap { position: relative; width: 100%; min-height: 220px; }
  .or-donut-layout { display: flex; align-items: center; justify-content: space-between; gap: 18px; flex-wrap: wrap; }
  .or-donut-legend { flex: 1; min-width: 145px; display: flex; flex-direction: column; gap: 2px; }
  .or-legend-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px; padding: 6px 4px; border-bottom: 1px solid var(--border); }
  .or-legend-row:last-child { border-bottom: none; }
  .or-legend-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .or-limit-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 0; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
  .or-limit-chip { background: transparent; border-right: 1px solid var(--border); border-bottom: 1px solid var(--border); padding: 12px 14px; }
  .or-limit-lbl { font-size: 11px; color: var(--muted); font-weight: 500; }
  .or-limit-val { font-size: 13.5px; font-weight: 600; margin-top: 3px; font-variant-numeric: tabular-nums; }
  .or-terminal {
    background: #0a0b0f; color: #e4e4e7; border: 1px solid var(--border);
    border-radius: 10px; overflow: hidden;
  }
  .or-term-head {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
    padding: 8px 13px; background: #111217; border-bottom: 1px solid rgba(255,255,255,0.07);
    font-size: 12px;
  }
  .or-term-head button.secondary { background: #18181b; color: #e4e4e7; border-color: rgba(255,255,255,0.14); }
  .or-term-head button.secondary:hover { background: #27272a; }
  .or-term-head .or-pill-btn { color: #a1a1aa; }
  .or-term-head .or-pill-btn.active { background: #27272a; color: #fafafa; }
  .or-term-dots { display: inline-flex; gap: 5px; margin-right: 6px; }
  .or-term-dots span { width: 9px; height: 9px; border-radius: 50%; display: inline-block; opacity: 0.78; }
  .or-term-body {
    max-height: 290px; overflow: auto; padding: 10px 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 11.5px; line-height: 1.6;
  }
  .or-log-line { display: flex; gap: 12px; padding: 1px 4px; border-radius: 4px; }
  .or-log-line:hover { background: rgba(255,255,255,0.04); }
  .or-log-ln { color: #52525b; user-select: none; min-width: 26px; text-align: right; flex-shrink: 0; }
  .or-log-txt { white-space: pre-wrap; word-break: break-word; flex: 1; }
  .or-log-err { color: #fda4af; background: rgba(244,63,94,0.10); }
  .or-log-warn { color: #fcd34d; background: rgba(245,158,11,0.09); }
  .or-log-ok { color: #6ee7b7; }
  .cost-preview-strip {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    padding: 9px 13px; border-radius: 8px; margin-bottom: 12px;
    background: var(--surface-2); border: 1px solid var(--border);
    font-size: 12px; color: var(--muted);
  }
  .cost-preview-strip strong { color: var(--text); font-weight: 600; font-variant-numeric: tabular-nums; }
  .cost-preview-strip.warn { border-color: rgba(245,158,11,0.45); background: var(--warn-soft); color: var(--warn); }
  .cost-preview-strip.bad { border-color: rgba(225,29,72,0.45); background: var(--bad-soft); color: var(--bad); }
  .loss-card {
    margin-top: 14px; padding: 16px 18px; border-radius: 10px;
    background: var(--bg); border: 1px solid var(--border);
  }
  .ws-preset-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 10px; margin-bottom: 14px; }
  .ws-preset-card {
    text-align: left; align-items: flex-start; justify-content: flex-start; padding: 12px 14px; border-radius: 10px;
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    cursor: pointer; box-shadow: none; display: flex; flex-direction: column; gap: 3px;
  }
  .ws-preset-card:hover { border-color: var(--border-strong); background: var(--surface-2); box-shadow: none; }
  .ws-preset-card.active { border-color: var(--accent); background: var(--accent-soft); }
  .ws-preset-card strong { font-size: 13px; font-weight: 600; }
  .ws-preset-card span { font-size: 11.5px; color: var(--muted); font-weight: 400; }
  .notif-wrap { position: relative; }
  .notif-badge {
    position: absolute; top: 1px; right: 1px; min-width: 14px; height: 14px; padding: 0 3px;
    border-radius: 999px; background: var(--bad); color: #fff; font-size: 9.5px; font-weight: 700;
    display: none; align-items: center; justify-content: center;
  }
  .notif-popover {
    position: absolute; top: 38px; right: 0; width: 330px; max-width: 92vw;
    background: var(--surface); border: 1px solid var(--border-strong); border-radius: 12px;
    box-shadow: var(--shadow-lg); padding: 12px; z-index: 95; display: none;
  }
  .notif-popover.open { display: block; animation: fadeIn 0.14s ease; }
  .notif-item { padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg); margin-bottom: 6px; font-size: 12px; cursor: pointer; transition: border-color 0.14s; }
  .notif-item:hover { border-color: var(--border-strong); }

  .row-form { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
  input, select, textarea {
    font: inherit; font-size: 13px; border-radius: 8px;
    border: 1px solid var(--border-strong); padding: 6px 10px;
    background: var(--surface); color: var(--text); max-width: 100%;
    transition: border-color 0.14s;
  }
  input:focus, select:focus, textarea:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }

  button {
    font: inherit; font-size: 12.5px; font-weight: 500; border-radius: 8px;
    padding: 6.5px 13px; cursor: pointer; border: 1px solid transparent;
    background: var(--btn-primary-bg); color: var(--btn-primary-fg);
    box-shadow: 0 1px 2px rgba(0,0,0,0.06);
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    transition: background 0.12s, border-color 0.12s, color 0.12s, opacity 0.12s;
  }
  button:hover { background: var(--btn-primary-hover); }
  button.secondary { background: var(--surface); color: var(--text); border-color: var(--border-strong); box-shadow: none; }
  button.secondary:hover { background: var(--surface-hover); border-color: var(--border-strong); }
  button.ghost { background: transparent; color: var(--muted); border-color: transparent; padding: 5px 8px; box-shadow: none; }
  button.ghost:hover { background: var(--surface-hover); color: var(--text); box-shadow: none; }
  button.danger { background: transparent; color: var(--bad); border-color: rgba(225,29,72,0.28); padding: 4px 9px; font-size: 12px; box-shadow: none; }
  button.danger:hover { background: var(--bad-soft); }
  button.okbtn { background: var(--ok-soft); color: var(--ok); border-color: rgba(16,185,129,0.3); padding: 4px 10px; font-size: 12px; box-shadow: none; }
  button.okbtn:hover { background: rgba(16,185,129,0.18); }
  .row-form button.okbtn { padding: 6.5px 13px; font-size: 12.5px; }

  .badge {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 11.5px; font-weight: 500; padding: 2px 8px; border-radius: 999px;
    background: var(--surface-2); color: var(--muted); border: 1px solid var(--border);
    white-space: nowrap;
  }
  .badge.ok { background: var(--ok-soft); color: var(--ok); border-color: transparent; }
  .badge.warn { background: var(--warn-soft); color: var(--warn); border-color: transparent; }
  .badge.bad { background: var(--bad-soft); color: var(--bad); border-color: transparent; }

  .pill {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 500;
    background: var(--surface-2); color: var(--muted); border: 1px solid var(--border);
  }
  .pill::before { content: ""; width: 5.5px; height: 5.5px; border-radius: 50%; background: currentColor; flex-shrink: 0; }
  .pill.ok { background: var(--ok-soft); color: var(--ok); border-color: transparent; }
  .pill.warn { background: var(--warn-soft); color: var(--warn); border-color: transparent; }
  .pill.bad { background: var(--bad-soft); color: var(--bad); border-color: transparent; }

  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 500; font-size: 11.5px; background: transparent; letter-spacing: 0.01em; }
  tr:hover td { background: var(--surface-hover); }

  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
  .logbox {
    background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px;
    padding: 10px 12px; max-height: 220px; overflow: auto;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px;
    color: var(--code-text); white-space: pre-wrap; word-break: break-word;
  }

  /* Visual Allocator Score Bars & GPU Cards */
  .score-card {
    border: 1px solid var(--border); border-radius: 10px; padding: 14px;
    background: var(--bg); margin-bottom: 12px;
  }
  .score-bars { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-top: 10px; }
  .bar-track { height: 7px; border-radius: 999px; background: var(--border); overflow: hidden; margin-top: 4px; }
  .bar-fill { height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.25s ease; }
  .gpu-heatmap { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; margin: 10px 0; }
  .gpu-tile {
    padding: 10px 12px; border-radius: 9px; border: 1px solid var(--border);
    background: var(--bg); font-size: 12px;
  }
  .gpu-tile.Healthy { border-left: 4px solid var(--ok); }
  .gpu-tile.IdleWarning { border-left: 4px solid var(--warn); }
  .gpu-tile.ThermalWarning { border-left: 4px solid #ea580c; }
  .gpu-tile.CriticalFault { border-left: 4px solid var(--bad); }
  .gpu-tile.IdleFree { border-left: 4px solid var(--muted); }
  #v34SparklineSvg { max-width: 100%; height: auto; background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; display: block; margin-bottom: 10px; }

  /* v4.2.0 Interactive Cluster Topology Map & Real-Time 4-Chart Monitoring */
  .topo-banner {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; padding: 12px 14px; border-radius: 10px;
    background: var(--bg); border: 1px solid var(--border); margin-bottom: 14px;
  }
  .topo-stats { display: flex; flex-wrap: wrap; gap: 14px; font-size: 12px; color: var(--muted); }
  .topo-stats strong { color: var(--text); font-size: 13px; }
  .topo-zones { display: flex; flex-direction: column; gap: 14px; }
  .topo-zone {
    border: 1px dashed var(--border-strong); border-radius: 12px;
    padding: 12px 14px; background: var(--bg);
  }
  .topo-zone-head {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 8px; margin-bottom: 10px; font-size: 12px; font-weight: 700; color: var(--muted);
    text-transform: uppercase; letter-spacing: 0.04em;
  }
  .topo-nodes { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 12px; }
  .topo-node {
    background: var(--surface); border: 1px solid var(--border); border-radius: 11px;
    padding: 12px 14px; box-shadow: var(--shadow); cursor: pointer;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .topo-node:hover, .topo-node.selected { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }
  .topo-node-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }
  .topo-node-title { font-weight: 700; font-size: 14px; display: flex; align-items: center; gap: 7px; }
  .status-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .status-dot.Ready { background: var(--ok); }
  .status-dot.Cordoned { background: var(--warn); }
  .status-dot.Quarantined, .status-dot.NotReady { background: var(--bad); }
  .topo-node-meta { font-size: 11px; color: var(--muted); display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
  .fabric-bar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 4px 9px; border-radius: 7px; margin-bottom: 9px;
    background: var(--accent-soft); color: var(--accent);
    font-size: 11px; font-weight: 600;
  }
  .topo-gpu-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(145px, 1fr)); gap: 8px; }
  .topo-gpu {
    border: 1px solid var(--border); border-radius: 9px; padding: 8px 9px;
    background: var(--bg); font-size: 11px; cursor: pointer;
    border-top: 3px solid var(--muted); transition: transform 0.12s, border-color 0.12s;
  }
  .topo-gpu:hover { transform: translateY(-1px); border-color: var(--accent); }
  .topo-gpu.selected { box-shadow: 0 0 0 2px var(--accent); }
  .topo-gpu.Healthy { border-top-color: var(--ok); }
  .topo-gpu.IdleWarning { border-top-color: var(--warn); }
  .topo-gpu.ThermalWarning { border-top-color: #ea580c; }
  .topo-gpu.CriticalFault { border-top-color: var(--bad); }
  .topo-gpu.IdleFree { border-top-color: var(--border-strong); }
  .mini-bar { height: 5px; border-radius: 999px; background: var(--border); overflow: hidden; margin: 3px 0 5px; }
  .mini-bar-fill { height: 100%; border-radius: 999px; background: var(--accent); }
  .mini-bar-fill.vram { background: #8b5cf6; }
  .mini-bar-fill.warn { background: var(--warn); }
  .mini-bar-fill.bad { background: var(--bad); }
  .mig-chip {
    display: inline-block; padding: 1px 6px; border-radius: 5px;
    background: rgba(139,92,246,0.14); color: #7c3aed; font-size: 10px; font-weight: 700; margin-top: 3px;
  }
  [data-theme="dark"] .mig-chip { color: #c4b5fd; }
  .pod-strip { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 9px; padding-top: 8px; border-top: 1px solid var(--border); }
  .pod-chip {
    font-size: 10px; padding: 2px 7px; border-radius: 999px;
    background: var(--bg); border: 1px solid var(--border); color: var(--muted);
  }
  .topo-inspector {
    margin-top: 12px; padding: 12px 14px; border-radius: 10px;
    background: var(--bg); border: 1px solid var(--border-strong);
    display: none;
  }
  .topo-inspector.open { display: block; }

  .chart-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-bottom: 14px; }
  @media (max-width: 920px) { .chart-grid { grid-template-columns: 1fr; } }
  .chart-card {
    background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px;
  }
  .chart-card.wide { grid-column: 1 / -1; }
  .chart-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; gap: 8px; }
  .chart-title { font-size: 13px; font-weight: 600; }
  .chart-val { font-size: 14px; font-weight: 700; color: var(--accent); }
  .chart-svg { width: 100%; height: 158px; display: block; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; }
  .chart-legend { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 6px; font-size: 11px; color: var(--muted); }
  .legend-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
  .time-pills { display: inline-flex; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 2px; gap: 2px; }
  .time-pill {
    background: transparent; border: none; color: var(--muted); font-size: 11px; font-weight: 600;
    padding: 4px 9px; border-radius: 6px; cursor: pointer;
  }
  .time-pill.active { background: var(--surface); color: var(--accent); box-shadow: var(--shadow); }
  .topo-view-tabs { display: inline-flex; background: var(--bg); border: 1px solid var(--border); border-radius: 9px; padding: 3px; gap: 3px; }
  .topo-view-btn {
    background: transparent; border: none; color: var(--muted); font-size: 12px; font-weight: 600;
    padding: 5px 11px; border-radius: 7px; cursor: pointer;
  }
  .topo-view-btn.active { background: var(--surface); color: var(--accent); box-shadow: var(--shadow); }
  .fabric-svg-wrap {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px; overflow-x: auto;
  }
  .fabric-svg { width: 100%; height: auto; display: block; }
  .fabric-clickable { cursor: pointer; transition: opacity 0.12s; }
  .fabric-clickable:hover { opacity: 0.88; }
  .matrix-table { width: auto; min-width: 420px; border-collapse: separate; border-spacing: 4px; }
  .matrix-table th, .matrix-table td { text-align: center; padding: 8px 12px; border-radius: 7px; border: none; font-size: 12px; font-weight: 700; }
  .matrix-cell.X { background: var(--bg); color: var(--muted); }
  .matrix-cell.NV18 { background: rgba(124,58,237,0.18); color: #6d28d9; border: 1px solid rgba(124,58,237,0.35); }
  .matrix-cell.NV4 { background: rgba(37,99,235,0.16); color: #1d4ed8; border: 1px solid rgba(37,99,235,0.32); }
  .matrix-cell.PIX { background: var(--ok-soft); color: var(--ok); border: 1px solid rgba(22,163,74,0.3); }
  .matrix-cell.PXB { background: var(--warn-soft); color: var(--warn); border: 1px solid rgba(217,119,6,0.3); }
  .matrix-cell.SYS { background: var(--surface-hover); color: var(--muted); border: 1px solid var(--border); }
  [data-theme="dark"] .matrix-cell.NV18 { color: #c4b5fd; }
  [data-theme="dark"] .matrix-cell.NV4 { color: #93c5fd; }
  .fabric-legend { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; font-size: 11px; color: var(--muted); align-items: center; }
  .legend-line { display: inline-block; width: 22px; height: 3px; vertical-align: middle; margin-right: 5px; border-radius: 2px; }

  /* v4.4.0 Commercial UX: Hover Chart Tooltip, Visual Cards, Presets, Verdict Banners, Checklist, Password Toggle */
  #chartTooltip {
    position: fixed; pointer-events: none; z-index: 250; display: none;
    background: var(--surface); color: var(--text);
    border: 1px solid var(--border-strong); border-radius: 9px;
    padding: 8px 11px; font-size: 12px; box-shadow: var(--shadow-lg);
    min-width: 165px; line-height: 1.45;
  }
  .preset-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
  .preset-chip {
    background: var(--bg); color: var(--text); border: 1px solid var(--border-strong);
    border-radius: 999px; padding: 4px 11px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .preset-chip:hover { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
  .visual-area { margin: 10px 0; }
  .verdict-banner {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;
    padding: 12px 14px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--bg); margin-bottom: 10px;
  }
  .verdict-banner.allow { background: var(--ok-soft); border-color: rgba(22,163,74,0.35); color: var(--ok); }
  .verdict-banner.deny { background: var(--bad-soft); border-color: rgba(220,38,38,0.35); color: var(--bad); }
  .verdict-banner.warn { background: var(--warn-soft); border-color: rgba(217,119,6,0.35); color: var(--warn); }
  details.raw-json { margin-top: 10px; }
  details.raw-json > summary {
    cursor: pointer; font-size: 12px; font-weight: 600; color: var(--muted);
    user-select: none; padding: 4px 0;
  }
  details.raw-json > summary:hover { color: var(--text); }
  .pw-wrap { position: relative; display: flex; align-items: center; width: 100%; }
  .pw-wrap input { width: 100%; padding-right: 34px; }
  .pw-eye {
    position: absolute; right: 6px; background: transparent; border: none;
    color: var(--muted); padding: 3px 5px; font-size: 13px; cursor: pointer;
  }
  .pw-eye:hover { color: var(--text); }
  .checklist-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 8px; }
  .check-item {
    display: flex; align-items: center; justify-content: flex-start; gap: 8px; padding: 9px 11px;
    border-radius: 9px; border: 1px solid var(--border); background: var(--bg);
    font-size: 12px; font-weight: 600; cursor: pointer; text-align: left; color: var(--text);
  }
  .check-item:hover { border-color: var(--accent); }
  .check-item.done { background: var(--ok-soft); border-color: rgba(22,163,74,0.3); color: var(--ok); }
  .pal-item.selected { border-color: var(--accent); background: var(--accent-soft); }
  .sim-banner {
    display: none; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;
    padding: 8px 12px; border-radius: 9px; margin-bottom: 12px;
    background: var(--warn-soft); border: 1px solid rgba(217,119,6,0.35); color: var(--warn);
    font-size: 12px; font-weight: 600;
  }
  .sim-banner.open { display: flex; }
  .live-pulse {
    display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600;
    padding: 4px 10px; border-radius: 999px; border: 1px solid var(--border);
    background: var(--surface); color: var(--muted);
  }
  .live-pulse.on { background: var(--ok-soft); color: var(--ok); border-color: rgba(22,163,74,0.35); }
  .live-pulse-dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
  .overview-mini-nodes { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; margin-top: 10px; }
  .mini-node-card {
    padding: 10px 12px; border-radius: 9px; background: var(--bg); border: 1px solid var(--border);
    font-size: 12px; cursor: pointer;
  }
  .mini-node-card:hover { border-color: var(--accent); }
  .mini-gpu-dots { display: flex; gap: 4px; margin-top: 6px; flex-wrap: wrap; }
  .mini-gpu-dot { width: 14px; height: 14px; border-radius: 4px; border: 1px solid var(--border); display: inline-block; }
  .mini-gpu-dot.Healthy { background: var(--ok); border-color: var(--ok); }
  .mini-gpu-dot.IdleWarning { background: var(--warn); border-color: var(--warn); }
  .mini-gpu-dot.ThermalWarning { background: #ea580c; border-color: #ea580c; }
  .mini-gpu-dot.CriticalFault { background: var(--bad); border-color: var(--bad); }
  .mini-gpu-dot.IdleFree { background: var(--surface); }
  .guest-link {
    background: none; border: none; color: var(--muted); font-size: 12px;
    font-weight: 500; text-decoration: underline; cursor: pointer; padding: 4px;
  }
  .guest-link:hover { color: var(--text); }

  /* v4.5.0 Per-Server Compact Cards & Click-to-Drill-Down Grafana Panel */
  .server-cards-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 12px; }
  .server-card {
    background: var(--bg); border: 1px solid var(--border); border-radius: 11px;
    padding: 12px 14px; transition: border-color .15s, box-shadow .15s; cursor: pointer;
  }
  .server-card:hover { border-color: var(--accent); }
  .server-card.selected { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft); }
  .server-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 8px; }
  .server-gpu-list { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
  .server-gpu-btn {
    width: 100%; text-align: left; align-items: stretch; justify-content: flex-start; background: var(--surface); color: var(--text);
    border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
    cursor: pointer; font-size: 12px; display: flex; flex-direction: column; gap: 4px;
    transition: border-color .15s, background .15s;
  }
  .server-gpu-btn:hover { border-color: var(--accent); background: var(--surface-hover); }
  .server-gpu-btn.selected { border-color: var(--accent); background: var(--accent-soft); }
  .drilldown-panel {
    display: none; margin-top: 14px; padding: 14px 16px; border-radius: 12px;
    background: var(--surface); border: 1px solid var(--accent); box-shadow: var(--shadow);
  }
  .drilldown-panel.open { display: block; }
  .drilldown-specs {
    display: flex; flex-wrap: wrap; gap: 10px 16px; padding: 8px 12px; margin: 10px 0 12px;
    border-radius: 8px; background: var(--bg); border: 1px solid var(--border); font-size: 12px;
  }

  /* v4.6.0 Cluster Services Placement Board & Real Storage / DiskPressure Cards */
  .svc-board { display: grid; grid-template-columns: repeat(auto-fit, minmax(295px, 1fr)); gap: 12px; }
  .svc-node-col {
    background: var(--bg); border: 1px solid var(--border); border-radius: 11px;
    padding: 12px 14px; display: flex; flex-direction: column; gap: 8px;
  }
  .svc-chip-list { display: flex; flex-direction: column; gap: 5px; max-height: 360px; overflow-y: auto; padding-right: 4px; }
  .svc-chip {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    padding: 6px 9px; border-radius: 7px; background: var(--surface);
    border: 1px solid var(--border); border-left: 3px solid var(--accent);
    font-size: 11.5px; cursor: pointer; text-align: left; width: 100%; color: var(--text);
  }
  .svc-chip:hover { border-color: var(--accent); background: var(--surface-hover); }
  .svc-chip.cat-monitoring { border-left-color: #2563eb; }
  .svc-chip.cat-registry { border-left-color: #7c3aed; }
  .svc-chip.cat-storage_db { border-left-color: #059669; }
  .svc-chip.cat-gpu_scheduler { border-left-color: #d97706; }
  .svc-chip.cat-network_control { border-left-color: #64748b; }
  .svc-chip.cat-workloads { border-left-color: #db2777; }
  .disk-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 10px; }
  .disk-card {
    background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
    padding: 11px 13px; font-size: 12px;
  }
  .disk-card.pressure { border-color: rgba(220,38,38,0.55); background: var(--bad-soft); }

  /* v4.7.0 Live Infrastructure Telemetry Ticker */
  .infra-strip {
    display: flex; flex-wrap: nowrap; gap: 10px; margin-bottom: 16px;
    padding: 8px 14px; border-radius: 11px; overflow-x: auto;
    background: var(--surface); border: 1px solid var(--border); box-shadow: var(--card-sheen);
    align-items: center; justify-content: space-between;
  }
  .infra-pills { display: flex; flex-wrap: nowrap; gap: 6px; align-items: center; }
  .infra-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; white-space: nowrap;
    border-radius: 7px; background: var(--surface-2); border: 1px solid var(--border);
    font-size: 12px; font-weight: 500; color: var(--muted); cursor: pointer; box-shadow: none;
    transition: border-color .14s, color .14s, background .14s;
  }
  .infra-pill strong { color: var(--text); font-weight: 600; font-variant-numeric: tabular-nums; }
  .infra-pill:hover { border-color: var(--border-strong); color: var(--text); background: var(--surface-hover); box-shadow: none; }
  .infra-pill.warn { border-color: rgba(225,29,72,0.35); background: var(--bad-soft); color: var(--bad); }
  .infra-pill.warn strong { color: var(--bad); }
  .persona-ribbon {
    display: none; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;
    padding: 10px 16px; border-radius: 11px; margin-bottom: 16px;
    background: var(--surface); border: 1px solid var(--border); border-left: 2.5px solid var(--accent);
    box-shadow: var(--card-sheen);
  }
  .cal-toolbar {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    justify-content: space-between; margin-bottom: 12px;
  }
  .cal-week-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; background: var(--bg); }
  .cal-week-grid {
    display: grid; grid-template-columns: 62px repeat(7, minmax(112px, 1fr));
    min-width: 840px; font-size: 11.5px;
  }
  .cal-day-head {
    padding: 8px 6px; text-align: center; font-weight: 700;
    border-bottom: 1px solid var(--border); border-left: 1px solid var(--border);
    background: var(--surface); position: sticky; top: 0; z-index: 2;
  }
  .cal-day-head.today { color: var(--accent); background: var(--accent-soft); }
  .cal-hour-label {
    padding: 6px 8px; font-family: ui-monospace, monospace; font-size: 10.5px;
    color: var(--muted); border-bottom: 1px solid var(--border);
    background: var(--surface); display: flex; align-items: flex-start; justify-content: flex-end;
  }
  .cal-slot-cell {
    min-height: 40px; padding: 3px 4px; border-bottom: 1px solid var(--border);
    border-left: 1px solid var(--border); cursor: pointer; position: relative;
    transition: background .12s;
  }
  .cal-slot-cell.offpeak { background: rgba(16, 185, 129, 0.06); }
  .cal-slot-cell:hover { background: var(--accent-soft); }
  .cal-event-pill {
    display: block; padding: 3px 6px; border-radius: 6px; margin-bottom: 2px;
    background: var(--accent); color: #fff; font-size: 10.5px; font-weight: 600;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .cal-event-pill.cancelled { background: var(--muted); text-decoration: line-through; opacity: .65; }
  .cal-month-grid {
    display: grid; grid-template-columns: repeat(7, minmax(0, 1fr));
    border: 1px solid var(--border); border-radius: 10px; overflow: hidden; background: var(--bg);
  }
  .cal-month-head {
    padding: 7px 6px; text-align: center; font-size: 11px; font-weight: 700;
    color: var(--muted); background: var(--surface); border-bottom: 1px solid var(--border);
  }
  .cal-day-cell {
    min-height: 82px; padding: 6px; border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border); cursor: pointer; font-size: 11.5px;
  }
  .cal-day-cell:hover { background: var(--accent-soft); }
  .cal-day-cell.muted { opacity: .45; }
  .cal-day-cell.today { background: var(--accent-soft); }
  .cal-smart-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 10px; margin-bottom: 12px; }
  .cal-smart-card {
    padding: 10px 12px; border-radius: 9px; background: var(--bg);
    border: 1px solid var(--border); font-size: 12px; display: flex; flex-direction: column; gap: 6px;
  }
  .cal-smart-card.offpeak { border-color: rgba(16,185,129,0.55); background: rgba(16,185,129,0.06); }
  .modal-card.wide { width: min(880px, 96vw); max-height: 88vh; display: flex; flex-direction: column; }
  .log-viewer-pre {
    flex: 1; min-height: 280px; max-height: 60vh; overflow: auto;
    margin: 0; padding: 12px 14px; border-radius: 9px;
    background: #0b1120; color: #e2e8f0; border: 1px solid var(--border);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11.5px;
    line-height: 1.5; white-space: pre-wrap; word-break: break-all;
  }

  /* Role Quick Tabs (preserved for compatibility + quick filtering) */
  .tabbar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .tabbtn { background: var(--surface); color: var(--muted); border: 1px solid var(--border); padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer; }
  .tabbtn.active { background: var(--accent); color: #fff; border-color: var(--accent); }

  /* Modals (Login & Command Palette — Glassmorphism) */
  .modal-overlay {
    display: none; position: fixed; inset: 0;
    background: rgba(5, 6, 10, 0.62); backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    z-index: 100; align-items: center; justify-content: center; padding: 16px;
  }
  .modal-overlay.open { display: flex; }
  .modal-card {
    width: min(460px, 95vw); background: var(--surface);
    border: 1px solid var(--border-strong); border-radius: 16px;
    padding: 24px; box-shadow: var(--card-sheen), var(--shadow-lg);
  }
  .modal-tabs { display: flex; gap: 4px; margin: 12px 0 16px; background: var(--surface-2); padding: 3px; border-radius: 9px; border: 1px solid var(--border); }
  .modal-tab { flex: 1; background: transparent; color: var(--muted); border: none; box-shadow: none; padding: 6.5px; border-radius: 7px; font-size: 12px; font-weight: 500; cursor: pointer; }
  .modal-tab.active { background: var(--surface); color: var(--text); font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,0.08); }
  .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
  .field label { font-size: 12px; font-weight: 500; color: var(--muted); }

  #cmdPaletteOverlay { display: none; position: fixed; inset: 0; background: rgba(5, 6, 10, 0.62); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); z-index: 120; align-items: flex-start; justify-content: center; padding-top: 84px; }
  #cmdPaletteBox { width: min(580px, 94vw); background: var(--surface); border: 1px solid var(--border-strong); border-radius: 14px; padding: 14px; box-shadow: var(--card-sheen), var(--shadow-lg); }
  #cmdPaletteList { margin-top: 10px; max-height: 320px; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; }
  .pal-item { padding: 9px 12px; border-radius: 8px; background: transparent; border: 1px solid transparent; cursor: pointer; font-size: 13px; display: flex; justify-content: space-between; align-items: center; }
  .pal-item:hover { border-color: var(--border); background: var(--surface-hover); }

  /* Toast Stack & Busy Spinners (v4.12.0) */
  #toastContainer { position: fixed; top: 66px; right: 18px; z-index: 999; display: flex; flex-direction: column; gap: 8px; pointer-events: none; max-width: 390px; }
  .toast {
    pointer-events: auto; background: var(--surface); color: var(--text);
    border: 1px solid var(--border-strong); border-left: 4px solid var(--accent);
    border-radius: 10px; padding: 11px 14px; font-size: 13px; box-shadow: var(--shadow-lg);
    display: flex; align-items: flex-start; justify-content: space-between; gap: 10px;
    animation: gpToastIn 0.2s ease-out;
  }
  .toast.ok { border-left-color: var(--ok); }
  .toast.warn { border-left-color: var(--warn); }
  .toast.bad { border-left-color: var(--bad); }
  .toast-body { display: flex; align-items: flex-start; gap: 8px; line-height: 1.4; word-break: break-word; }
  .toast-close { background: transparent; border: none; color: var(--muted); cursor: pointer; padding: 0 2px; font-size: 14px; line-height: 1; }
  .toast-close:hover { color: var(--text); background: transparent; }
  @keyframes gpToastIn { from { opacity: 0; transform: translateX(18px); } to { opacity: 1; transform: translateX(0); } }
  @keyframes gpSpin { to { transform: rotate(360deg); } }
  .gp-spinner {
    display: inline-block; width: 13px; height: 13px; border-radius: 50%;
    border: 2px solid currentColor; border-top-color: transparent;
    animation: gpSpin 0.7s linear infinite; vertical-align: -2px; flex-shrink: 0;
  }
  button.btn-busy { opacity: 0.78; cursor: wait; pointer-events: none; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
  .cluster-perm-box {
    border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
    background: var(--bg); max-height: 150px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
  }
  .cluster-perm-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px;
  }
  .cluster-perm-row select { padding: 3px 6px; font-size: 11.5px; width: auto; min-width: 126px; }

  /* Multi-Cluster Switcher Strip (Refined Glass Pill Bar) */
  .mc-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    background: var(--surface); border: 1px solid var(--border); border-radius: 11px;
    padding: 7px 12px; margin-bottom: 16px; box-shadow: var(--card-sheen);
  }
  .mc-bar-pills { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; flex: 1; min-width: 0; }
  .mc-bar-label { font-size: 11px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; margin-right: 4px; }
  .mc-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 4.5px 10px; border-radius: 8px;
    border: 1px solid var(--border); background: transparent; color: var(--muted); box-shadow: none;
    font-size: 12px; font-weight: 500; cursor: pointer; transition: all 0.14s ease;
  }
  .mc-pill:hover { border-color: var(--border-strong); background: var(--surface-hover); color: var(--text); box-shadow: none; }
  .mc-pill.active {
    border-color: rgba(129, 140, 248, 0.48); background: var(--accent-soft); color: var(--text); font-weight: 600;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.08);
  }
  .mc-pill.active .mc-pill-meta { color: var(--accent); }
  .mc-pill.unreach { border-color: rgba(225, 29, 72, 0.38); }
  .mc-pill-meta { font-size: 11px; font-weight: 500; color: var(--muted); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  .mc-dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; flex-shrink: 0; background: var(--ok); box-shadow: 0 0 0 2px var(--ok-soft); }
  .mc-dot.warn { background: var(--warn); box-shadow: none; }
  .mc-dot.err { background: var(--bad); box-shadow: none; }
  .mc-bar-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .mc-empty-card {
    grid-column: 1 / -1; width: 100%;
    padding: 24px 18px; text-align: center; border: 1.5px dashed var(--border-strong);
    border-radius: 12px; background: var(--bg); color: var(--muted);
  }
  .mc-empty-card h4 { margin: 0 0 6px; color: var(--text); font-size: 14.5px; }

  .mobile-only { display: none; }
  @media (max-width: 1024px) {
    .right-sidebar { position: fixed; right: 0; top: 56px; bottom: 0; z-index: 60; box-shadow: var(--shadow-lg); }
    .right-sidebar.collapsed { transform: translateX(100%); width: 320px; }
  }
  @media (max-width: 768px) {
    .mobile-only { display: inline-flex; }
    .breadcrumb, #sloBadge, #sseBadge { display: none; }
    .left-sidebar { position: fixed; left: 0; top: 56px; bottom: 0; z-index: 70; transform: translateX(-100%); box-shadow: var(--shadow-lg); }
    .left-sidebar.mobile-open { transform: translateX(0); }
    .workspace { padding: 14px 12px 56px; }
    .split-2 { grid-template-columns: 1fr; }
    .kpi-grid { grid-template-columns: 1fr 1fr; }
    table { display: block; overflow-x: auto; white-space: nowrap; }
    .row-form input, .row-form select { min-width: 0 !important; flex: 1 1 130px; }
  }
</style>
</head>
<body>

<!-- Top Navigation Bar (Linear / Vercel / OpenRouter Chrome) -->
<header class="topbar">
  <div class="topbar-left">
    <button id="mobileMenuBtn" class="icon-btn mobile-only" title="Menu" aria-label="Menu"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/></svg></button>
    <div class="brand">
      <div class="brand-mark"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg></div>
      <span id="consoleTitle">Kube GPU Cloud</span>
    </div>
    <select id="globalClusterSelect" class="cluster-select" title="Active GPU Cluster">
      <option value="">No Cluster Registered</option>
    </select>
    <span class="breadcrumb" id="pageBreadcrumb">Overview</span>
  </div>

  <button id="openPaletteBtn" class="search-trigger" type="button">
    <span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg><span id="searchPlaceholder">Search or jump to…</span></span>
    <span class="kbd">⌘K</span>
  </button>

  <div class="topbar-right">
    <span class="badge" id="sloBadge" style="display:none;">SLO: -</span>
    <span class="badge" id="sseBadge" style="display:none;">SSE: idle</span>
    <span class="status-pill ok" id="healthBadge">Checking…</span>
    <div class="notif-wrap">
      <button id="notifBellBtn" class="icon-btn" title="Notifications &amp; Alerts" aria-label="Notifications"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg></button>
      <span id="notifBadge" class="notif-badge">0</span>
      <div id="notifPopover" class="notif-popover">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <strong style="font-size:12.5px;">Notifications &amp; Alerts</strong>
          <button type="button" id="notifRefreshBtn" class="ghost" style="padding:2px 6px;font-size:11px;">↻</button>
        </div>
        <div id="notifList"><div style="color:var(--muted);font-size:12px;">All clear — no active warnings.</div></div>
      </div>
    </div>
    <button id="themeToggleBtn" class="icon-btn" title="Toggle Light / Dark Theme" aria-label="Toggle Theme"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg></button>
    <button id="langToggleBtn" class="icon-btn" style="font-size:11.5px;font-weight:600;" title="Current: English · Click to switch to 한국어"><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg><span>EN</span></button>
    <button id="rightDrawerBtn" class="icon-btn" title="AI Copilot &amp; Inspector"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg><span>Copilot</span></button>
    <button id="authOpenBtn" style="height:30px;padding:0 12px;font-size:12px;">Sign In</button>
  </div>
</header>

<!-- 3-Pane Application Shell -->
<div class="shell">

  <!-- Left Collapsible Grouped Navigation Sidebar (Monochrome Lucide SVGs) -->
  <aside class="left-sidebar" id="leftSidebar">
    <nav id="leftNav">
      <div class="nav-group" style="padding-bottom:4px;">
        <button class="nav-item active" data-page="overview" title="Fleet-wide GPU availability, cluster health &amp; quickstart overview"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg></span><span data-i18n="nav_overview">Overview</span></button>
        <button class="nav-item" data-page="activity" title="Personal &amp; team GPU/CPU/RAM usage, loss curves, and Zero-SSH job logs"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg></span><span data-i18n="nav_activity">My Usage &amp; Logs</span><span class="nav-pill" id="navActivityBadge">Live</span></button>
        <button class="nav-item" data-page="connect" title="Generate personal API keys &amp; copy ready-to-paste MCP config for AI agents"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg></span><span data-i18n="nav_connect">Connect AI Agent (MCP)</span></button>
      </div>

      <div class="nav-group" data-group="observability">
        <button type="button" class="nav-group-toggle" data-toggle-group="observability">
          <span data-i18n="grp_obs">Observability</span><span class="nav-chevron">▾</span>
        </button>
        <div class="nav-group-items">
          <button class="nav-item sub" data-page="telemetry" title="Real-time SM%, VRAM, temperature &amp; power charts per server and GPU"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg></span><span data-i18n="nav_telemetry">Live Telemetry</span></button>
          <button class="nav-item sub" data-page="topology" title="Visual cluster network fabric, NVLink/PCIe GPU interconnect &amp; node map"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><line x1="12" y1="7.5" x2="6.3" y2="16.8"/><line x1="12" y1="7.5" x2="17.7" y2="16.8"/><line x1="7.5" y1="19" x2="16.5" y2="19"/></svg></span><span data-i18n="nav_topology">Fabric Topology</span></button>
          <button class="nav-item sub" data-page="services" data-admin-only="1" title="Where Registry, Monitoring, Longhorn PVCs &amp; Managed Volumes run across nodes"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg></span><span data-i18n="nav_services">Services &amp; Storage</span></button>
          <button class="nav-item sub" data-page="noc" data-admin-only="1" title="Autonomous Reconciler, Approval Inbox, Node Maintenance, XID Self-Heal &amp; Zombie Reaper"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></span><span data-i18n="nav_noc">Alerts &amp; Ops</span></button>
        </div>
      </div>

      <div class="nav-group" data-group="compute">
        <button type="button" class="nav-group-toggle" data-toggle-group="compute">
          <span data-i18n="grp_compute">Compute &amp; AI</span><span class="nav-chevron">▾</span>
        </button>
        <div class="nav-group-items">
          <button class="nav-item sub" data-page="compute" title="Auto-match &amp; claim the optimal GPU node for your model size and workload"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg></span><span data-i18n="nav_compute">Smart GPU Allocator</span></button>
          <button class="nav-item sub" data-page="jobs" title="Quick runs, blueprints, checkpoints, workflows &amp; Slurm script converter"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"/></svg></span><span data-i18n="nav_jobs">Workloads &amp; Jobs</span></button>
          <button class="nav-item sub" data-page="workspaces" title="1-click JupyterLab / VS Code / TensorBoard GPU pods with Git auto-clone"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg></span><span data-i18n="nav_workspaces">Workspaces &amp; Apps</span></button>
          <button class="nav-item sub" data-page="llm" title="OpenAI-compatible LLM playground, Hugging Face 1-click deploy &amp; evals"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"/><path d="M6 10v1a6 6 0 0 0 12 0v-1"/><line x1="12" y1="17" x2="12" y2="22"/><line x1="8" y1="22" x2="16" y2="22"/></svg></span><span data-i18n="nav_llm">LLM &amp; Eval Lab</span></button>
        </div>
      </div>

      <div class="nav-group" data-group="scheduling">
        <button type="button" class="nav-group-toggle" data-toggle-group="scheduling">
          <span id="navSchedGrpLbl" data-i18n="grp_sched">Scheduling &amp; FinOps</span><span class="nav-chevron">▾</span>
        </button>
        <div class="nav-group-items">
          <button class="nav-item sub" data-page="scheduler" title="APEX v5 priority queue, GPU calendar reservations &amp; multi-node distributed jobs"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg></span><span data-i18n="nav_scheduler">Scheduler &amp; Calendar</span></button>
          <button class="nav-item sub" data-page="equipment" title="Node custom tags, Research Grants (과제) &amp; i-Tube 22-column equipment logs (.xlsx)"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="M9 14l2 2 4-4"/></svg></span><span data-i18n="nav_equipment">Equipment Logs &amp; Tags</span></button>
          <button class="nav-item sub" data-page="finops" data-admin-only="1" title="Chargeback billing ledger, team budgets, cost anomalies &amp; invoices"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="1" y="4" width="22" height="16" rx="2"/><line x1="1" y1="10" x2="23" y2="10"/></svg></span><span data-i18n="nav_finops">FinOps &amp; Billing</span></button>
        </div>
      </div>

      <div class="nav-group" data-group="admin" data-admin-only="1">
        <button type="button" class="nav-group-toggle" data-toggle-group="admin">
          <span data-i18n="grp_admin">Administration</span><span class="nav-chevron">▾</span>
        </button>
        <div class="nav-group-items">
          <button class="nav-item sub" data-page="clusters" title="Register &amp; manage Kubernetes GPU cluster kubeconfigs + cert expiry monitor"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg></span><span data-i18n="nav_clusters">Clusters (Kubeconfig)</span></button>
          <button class="nav-item sub" data-page="users" title="Manage users, teams, monthly GPU quotas, guardrails &amp; K8s namespace isolation"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></span><span data-i18n="nav_users">Users &amp; Directory</span></button>
          <button class="nav-item sub" data-page="iam" title="Hybrid IAM policies, scoped API keys, secrets vault &amp; security audit trail"><span class="nav-ico"><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg></span><span data-i18n="nav_iam">IAM, Keys &amp; Audit</span></button>
        </div>
      </div>
    </nav>

    <div class="sidebar-footer">
      <div class="user-box" id="openAccountModalBtn" style="cursor:pointer;" title="My Account &amp; Change Password">
        <div class="avatar" id="userAvatar">?</div>
        <div class="user-meta">
          <div class="user-name" id="sidebarUserName">Not Signed In</div>
          <div class="user-role" id="sidebarUserRole">Guest (Read-Only)</div>
        </div>
        <svg class="ico-sm" style="color:var(--muted);" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
      </div>
      <div style="display:flex;gap:6px;margin-top:6px;">
        <button id="sidebarLoginBtn" class="secondary" style="flex:1;padding:5px 8px;font-size:12px;">Sign In</button>
        <button id="sidebarLogoutBtn" class="danger" style="display:none;flex:1;padding:5px 8px;font-size:12px;">Sign Out</button>
      </div>
    </div>
  </aside>

  <!-- Central Workspace -->
  <main class="workspace" id="mainWorkspace">
    <div class="workspace-inner">
      <!-- v4.15.0 Persistent Multi-Cluster Switcher Bar (All Admin-Registered Clusters) -->
      <div id="multiClusterBar" class="mc-bar" style="display:none;"></div>

      <!-- ==================== PAGE 1B: OPENROUTER-STYLE MY USAGE, ACTIVITY & UNIFIED LOG CENTER (v4.33.0) ==================== -->
      <div class="page-view" id="page-activity">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_activity">My Usage, Quotas &amp; Activity Logs</h2>
            <div class="page-sub" id="activitySubtitle">Personal &amp; team GPU/CPU/RAM/Storage consumption, budget gauges, loss curves, and live Zero-SSH job logs.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <div class="or-pill-group" id="actScopeGroup">
              <button type="button" class="or-pill-btn active" data-act-scope="me">My Usage</button>
              <button type="button" class="or-pill-btn" data-act-scope="team">My Team</button>
              <button type="button" class="or-pill-btn" data-act-scope="all" id="actScopeAllBtn" style="display:none;">All Platform</button>
            </div>
            <div class="or-pill-group" id="actDaysGroup">
              <button type="button" class="or-pill-btn" data-act-days="7">7D</button>
              <button type="button" class="or-pill-btn active" data-act-days="14">14D</button>
              <button type="button" class="or-pill-btn" data-act-days="30">30D</button>
            </div>
            <button type="button" class="secondary" id="actExportCsvBtn">Export CSV</button>
            <button type="button" class="secondary" id="actRefreshBtn">Refresh</button>
          </div>
        </div>

        <!-- Row 1: 5 Commercial KPI Cards with Inline Sparklines & Gauges -->
        <div class="kpi-grid" style="grid-template-columns:repeat(auto-fit,minmax(205px,1fr));">
          <div class="kpi-card">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>GPU Compute</span><svg class="or-spark" id="actSparkGpu" viewBox="0 0 64 22"></svg></div>
            <div class="kpi-value" id="actKpiGpuHrs">0.0 h</div>
            <div class="kpi-sub" id="actKpiGpuSub">0 active GPUs · 0 allocs</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/></svg>CPU &amp; RAM Compute</span><svg class="or-spark" id="actSparkCpu" viewBox="0 0 64 22"></svg></div>
            <div class="kpi-value" id="actKpiCpuHrs">0.0 ch</div>
            <div class="kpi-sub" id="actKpiRamSub">0.0 GiB-h RAM · 0 CPU-only jobs</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>Storage Usage</span><span class="pill" id="actStoragePctPill">0%</span></div>
            <div class="kpi-value" id="actKpiStorageGib">0 GiB</div>
            <div class="or-gauge-track"><div class="or-gauge-fill" id="actStorageGauge" style="width:0%;"></div></div>
            <div class="kpi-sub" id="actKpiStorageSub">0 volumes · 0 GiB NVMe scratch</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="1" y="4" width="22" height="16" rx="2"/><line x1="1" y1="10" x2="23" y2="10"/></svg>Monthly Budget</span><span class="pill ok" id="actBudgetPctPill">0%</span></div>
            <div class="kpi-value" id="actKpiSpend">0 µC</div>
            <div class="or-gauge-track"><div class="or-gauge-fill ok" id="actBudgetGauge" style="width:0%;"></div></div>
            <div class="kpi-sub" id="actKpiBudgetSub">Limit: Unlimited</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>Workloads &amp; Success</span><svg class="or-spark" id="actSparkJobs" viewBox="0 0 64 22"></svg></div>
            <div class="kpi-value" id="actKpiJobs">0</div>
            <div class="kpi-sub" id="actKpiJobsSub">0 running · 100% success</div>
          </div>
        </div>

        <!-- Row 2: Interactive Daily Trend (Bar / Smooth Area) + Multi-Segment Donut Breakdown -->
        <div class="split-2-1">
          <section class="panel" style="margin-bottom:0;">
            <div class="panel-head">
              <div>
                <h3>Daily Compute &amp; Consumption Trend</h3>
                <div class="panel-desc" id="actTrendDesc">Hover bars or curves for exact daily GPU, CPU, RAM &amp; credit metrics</div>
              </div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                <div class="or-pill-group" id="actMetricGroup">
                  <button type="button" class="or-pill-btn active" data-act-metric="gpu_hours">GPU hrs</button>
                  <button type="button" class="or-pill-btn" data-act-metric="cpu_core_hours">CPU ch</button>
                  <button type="button" class="or-pill-btn" data-act-metric="jobs_count">Jobs</button>
                  <button type="button" class="or-pill-btn" data-act-metric="spend_microcredits">Spend</button>
                </div>
                <div class="or-pill-group" id="actChartTypeGroup">
                  <button type="button" class="or-pill-btn active" data-act-ctype="bar" title="Bar Chart">Bar</button>
                  <button type="button" class="or-pill-btn" data-act-ctype="area" title="Smooth Area Chart">Area</button>
                </div>
              </div>
            </div>
            <div class="or-chart-wrap">
              <svg id="actMainChartSvg" viewBox="0 0 680 225" style="width:100%;height:225px;display:block;"></svg>
            </div>
          </section>

          <section class="panel" style="margin-bottom:0;">
            <div class="panel-head">
              <div>
                <h3>Resource Breakdown</h3>
                <div class="panel-desc">Distribution across hardware &amp; states</div>
              </div>
              <div class="or-pill-group" id="actDonutModeGroup">
                <button type="button" class="or-pill-btn active" data-act-donut="sku">SKU</button>
                <button type="button" class="or-pill-btn" data-act-donut="cluster">Cluster</button>
                <button type="button" class="or-pill-btn" data-act-donut="state">State</button>
              </div>
            </div>
            <div class="or-donut-layout">
              <svg id="actDonutSvg" viewBox="0 0 160 160" style="width:152px;height:152px;flex-shrink:0;"></svg>
              <div class="or-donut-legend" id="actDonutLegend">
                <div style="color:var(--muted);font-size:12px;">No usage data yet.</div>
              </div>
            </div>
          </section>
        </div>

        <!-- Row 3: My Active Guardrail & Quota Limits -->
        <section class="panel">
          <div class="panel-head">
            <div>
              <h3>My Guardrail &amp; Quota Limits <span class="badge" id="actGuardrailBadge" style="margin-left:6px;">Standard</span></h3>
              <div class="panel-desc">Live effective limits enforced across Web UI, REST API &amp; AI Agent MCP calls</div>
            </div>
            <button type="button" class="secondary" id="actRequestQuotaBtn" style="font-size:12px;">+ Request Limit Increase</button>
          </div>
          <div class="or-limit-grid" id="actGuardrailGrid">
            <div class="or-limit-chip"><div class="or-limit-lbl">Max GPUs / Job</div><div class="or-limit-val">-</div></div>
          </div>
        </section>

        <!-- Row 4: Unified Jobs, Built-In Loss Curve Tracker & Live Terminal Pod Logs + Activity Timeline -->
        <section class="panel">
          <div class="panel-head">
            <div class="or-pill-group" id="actFeedTabs">
              <button type="button" class="or-pill-btn active" data-act-tab="jobs">Jobs, Logs &amp; Loss Curves</button>
              <button type="button" class="or-pill-btn" data-act-tab="timeline">Full Activity Timeline</button>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
              <input id="actSearchInput" type="text" placeholder="Search job, cluster, SKU, volume…" style="width:220px;" />
              <select id="actKindFilter" style="width:135px;display:none;">
                <option value="all">All Events</option>
                <option value="jobs">Jobs Only</option>
                <option value="allocations">GPU Allocs</option>
                <option value="volumes">Volumes</option>
              </select>
            </div>
          </div>

          <div id="actTab-jobs">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
              <span style="font-size:12px;color:var(--muted);">Select 2+ runs to overlay their training loss curves side-by-side.</span>
              <div style="display:flex;gap:6px;align-items:center;">
                <select id="actCompareMetric" style="width:120px;font-size:12px;">
                  <option value="loss">Loss</option>
                  <option value="eval_loss">Eval Loss</option>
                  <option value="accuracy">Accuracy</option>
                  <option value="lr">Learning Rate</option>
                </select>
                <button type="button" class="secondary" id="actCompareSelectedBtn" style="padding:4px 10px;font-size:11.5px;">Compare Selected Runs</button>
              </div>
            </div>
            <table>
              <thead><tr><th style="width:28px;"></th><th>Job / Cluster</th><th>Compute &amp; Storage</th><th>Status</th><th>Duration</th><th>Actions</th></tr></thead>
              <tbody id="actJobsBody"><tr><td colspan="6" style="color:var(--muted);">Loading your jobs…</td></tr></tbody>
            </table>

            <!-- Multi-Run Experiment Loss Comparison Panel (v4.35.0) -->
            <div class="loss-card" id="actComparePanel" style="display:none;margin-bottom:12px;">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
                <div>
                  <strong style="font-size:13px;">Multi-Run Experiment Comparison</strong>
                  <span class="badge" id="actCompareBadge" style="margin-left:6px;">0 runs</span>
                </div>
                <div id="actCompareLegend" style="display:flex;gap:10px;flex-wrap:wrap;font-size:11.5px;"></div>
              </div>
              <svg id="actCompareChartSvg" viewBox="0 0 680 185" style="width:100%;height:185px;display:block;"></svg>
            </div>

            <!-- Built-In Air-Gapped Training Metrics & Loss Curve Tracker (v4.33.0) -->
            <div class="loss-card" id="actLossPanel">
              <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;">
                <div>
                  <strong style="font-size:13px;" id="actLossTitle">Training Loss Curve Tracker</strong>
                  <span class="badge" id="actLossSummaryBadge" style="margin-left:6px;">Select a job</span>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                  <button type="button" class="secondary" id="actLossParseLogsBtn" style="padding:3px 9px;font-size:11.5px;">Parse From Terminal Logs</button>
                  <button type="button" class="secondary" id="actLossSampleBtn" style="padding:3px 9px;font-size:11.5px;">Plot Sample Curve</button>
                </div>
              </div>
              <div id="actLossAlertBanner" style="display:none;margin-bottom:8px;"></div>
              <svg id="actLossChartSvg" viewBox="0 0 680 175" style="width:100%;height:175px;display:block;"></svg>
            </div>

            <!-- Embedded Terminal Pod Log Viewer -->
            <div class="or-terminal" style="margin-top:14px;">
              <div class="or-term-head">
                <div style="display:flex;align-items:center;gap:6px;min-width:0;">
                  <span class="or-term-dots"><span style="background:#ef4444;"></span><span style="background:#f59e0b;"></span><span style="background:#10b981;"></span></span>
                  <strong id="actTermTitle" style="color:#f4f4f5;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">Terminal Log Viewer — Click "Logs" on any job row above</strong>
                </div>
                <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
                  <input id="actLogSearch" type="text" placeholder="Filter logs…" style="background:#18181b;border-color:rgba(255,255,255,0.12);color:#e4e4e7;padding:4px 8px;font-size:11.5px;width:140px;" />
                  <div class="or-pill-group" id="actLogLevelGroup" style="background:#18181b;border-color:rgba(255,255,255,0.1);">
                    <button type="button" class="or-pill-btn active" data-log-lvl="all" style="padding:3px 7px;font-size:11px;">ALL</button>
                    <button type="button" class="or-pill-btn" data-log-lvl="error" style="padding:3px 7px;font-size:11px;">ERROR</button>
                    <button type="button" class="or-pill-btn" data-log-lvl="warn" style="padding:3px 7px;font-size:11px;">WARN</button>
                  </div>
                  <button type="button" class="secondary" id="actLogDiagnoseBtn" style="padding:3px 9px;font-size:11px;display:none;">Auto-Diagnose</button>
                  <button type="button" class="secondary" id="actLogDownloadBtn" style="padding:3px 9px;font-size:11px;display:none;">Download .log</button>
                </div>
              </div>
              <div class="or-term-body" id="actTermBody">
                <div class="or-log-line"><span class="or-log-ln">1</span><span class="or-log-txt" style="color:#71717a;">Ready. Click "Logs" on any job row above to inspect live Kubernetes Pod stdout/stderr or scheduler journal.</span></div>
              </div>
            </div>
          </div>

          <div id="actTab-timeline" style="display:none;">
            <table>
              <thead><tr><th>Time (UTC)</th><th>Type</th><th>Resource / Owner</th><th>Cluster</th><th>Detail</th><th>Status</th></tr></thead>
              <tbody id="actTimelineBody"><tr><td colspan="6" style="color:var(--muted);">Loading activity timeline…</td></tr></tbody>
            </table>
          </div>
        </section>
      </div>

      <!-- ==================== PAGE 1: OVERVIEW ==================== -->
      <div class="page-view active" id="page-overview">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_overview">Cluster Overview</h2>
            <div class="page-sub" id="statusLine">Real-time GPU capacity, ledger accounting, smart allocation &amp; multi-tenant governance.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button id="refreshMetricsBtn" class="secondary">Refresh</button>
            <button id="sseToggleBtn" class="secondary">Live SSE</button>
            <button data-jump="compute">Auto-Allocate GPU</button>
          </div>
        </div>

        <!-- Quick Role Jump Bar (kept in DOM for backward test compatibility; left sidebar is primary nav) -->
        <nav class="tabbar" id="roleTabBar" style="display:none;">
          <button class="tabbtn active" data-tab="all" data-jump="overview">Overview</button>
          <button class="tabbtn" data-tab="noc" data-jump="noc">Live NOC &amp; Auto-Reaper</button>
          <button class="tabbtn" data-tab="researcher" data-jump="compute">Researcher Studio</button>
          <button class="tabbtn" data-tab="llm" data-jump="llm">LLM &amp; Eval Lab</button>
          <button class="tabbtn" data-tab="finops" data-jump="finops">Scheduler &amp; FinOps</button>
          <button class="tabbtn" data-tab="admin" data-jump="iam">Users &amp; IAM Admin</button>
        </nav>

        <!-- Live Infrastructure Telemetry Ticker (Single-Line) -->
        <div class="infra-strip" id="ovInfraStrip">
          <div class="infra-pills">
            <button type="button" class="infra-pill" data-jump="topology">Nodes &amp; GPUs <strong id="ovInfGpus">-</strong></button>
            <button type="button" class="infra-pill" data-jump="services">Storage Free <strong id="ovInfStorage">-</strong></button>
            <button type="button" class="infra-pill" id="ovInfPressurePill" data-jump="services">DiskPressure <strong id="ovInfPressure">-</strong></button>
            <button type="button" class="infra-pill" data-jump="services">Services <strong id="ovInfServices">-</strong></button>
            <button type="button" class="infra-pill" data-jump="topology">Fabric <strong id="ovInfNet">-</strong></button>
          </div>
          <span class="mono" style="font-size:11px;color:var(--muted);white-space:nowrap;flex-shrink:0;" id="ovInfSource">Live K8s</span>
        </div>

        <!-- Executive Hero KPI Row (Immediately Above the Fold) -->
        <div class="kpi-grid">
          <div class="kpi-card" title="GPUs currently allocated or reserved by active workloads across the platform">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/></svg><span data-i18n="kpi_active_gpus">Active GPU Reservations</span></span></div>
            <div class="kpi-value" id="mActive">-</div>
            <div class="kpi-sub">Held / Bound GPUs</div>
          </div>
          <div class="kpi-card" title="Completed GPU sessions whose hardware claims were cleanly returned and settled">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg><span data-i18n="kpi_completed_sessions">Completed GPU Sessions</span></span></div>
            <div class="kpi-value" id="mSettled">-</div>
            <div class="kpi-sub">Verified GPU releases</div>
          </div>
          <div class="kpi-card" title="Cumulative compute spend recorded in the append-only credit ledger">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="1" y="4" width="22" height="16" rx="2"/><line x1="1" y1="10" x2="23" y2="10"/></svg><span data-i18n="kpi_charged_credits">Total Charged Credits</span></span></div>
            <div class="kpi-value" id="mCharged">-</div>
            <div class="kpi-sub">microcredits (append-only)</div>
          </div>
          <div class="kpi-card" title="Temporary credit holds awaiting final workload completion or settlement reconciliation">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg><span data-i18n="kpi_pending_holds">Pending Credit Holds</span></span></div>
            <div class="kpi-value" id="mUnknown">-</div>
            <div class="kpi-sub" id="mUnknownSub">-</div>
          </div>
          <div class="kpi-card" title="Idle GPUs currently borrowable across teams via Fair-Share &amp; Autopilot">
            <div class="kpi-label"><span><svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg><span data-i18n="kpi_borrowable_gpus">Borrowable Cluster GPUs</span></span></div>
            <div class="kpi-value" id="mBorrowable">-</div>
            <div class="kpi-sub" id="mAutopilotSub">Fair-Share &amp; Autopilot</div>
          </div>
        </div>

        <!-- Multi-Cluster Fleet Overview Board -->
        <section class="panel" id="fleetOverviewPanel">
          <div class="panel-head" style="margin-bottom:14px;">
            <div>
              <h3 data-i18n="hdr_fleet_overview">Multi-Cluster Fleet Overview</h3>
              <div class="panel-desc" id="fleetOverviewSummary">Compare live GPU availability, VRAM capacity, queues &amp; your effective role across every cluster</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <button type="button" id="refreshFleetBtn" class="secondary" style="padding:4px 10px;font-size:12px;">Refresh Fleet</button>
              <button type="button" data-jump="clusters" data-admin-only="1" class="secondary" style="padding:4px 10px;font-size:12px;">+ Manage Clusters</button>
            </div>
          </div>
          <div id="fleetOverviewGrid" class="fleet-grid">
            <div style="color:var(--muted);font-size:12px;">Sign in to inspect multi-cluster fleet status.</div>
          </div>
        </section>

        <!-- Sleek Role-Aware Control Ribbon -->
        <div id="personaBanner" class="persona-ribbon">
          <div style="min-width:0;">
            <strong id="personaBannerTitle" style="font-size:13px;font-weight:600;">Welcome to Kube GPU Cloud</strong>
            <div id="personaBannerSub" style="font-size:12px;color:var(--muted);margin-top:2px;">Role-tailored workspace ready.</div>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;" id="personaBannerActions"></div>
        </div>

        <!-- Collapsible Quickstart Onboarding Checklist -->
        <section class="panel" id="onboardingChecklist" style="padding:12px 18px;">
          <div class="panel-head" style="margin-bottom:0;" id="onboardingHeadRow">
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <h3 data-i18n="onboard_title" style="font-size:13.5px;">Quickstart Guide</h3>
              <span class="panel-desc" id="onboardProgress" style="margin:0;">Complete these steps to get the most out of your GPU cluster</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center;">
              <button type="button" id="toggleChecklistBtn" class="ghost" style="font-size:11.5px;">Expand</button>
              <button id="dismissChecklistBtn" class="ghost" style="font-size:11.5px;">Dismiss</button>
            </div>
          </div>
          <div class="checklist-grid" id="onboardingChecklistBody" style="margin-top:12px;">
            <button type="button" class="check-item" id="chkAuth" data-jump="users"><span>○</span><span data-i18n="chk_auth">1. Sign in / Admin Setup</span></button>
            <button type="button" class="check-item" id="chkStream" data-jump="clusters"><span>○</span><span data-i18n="chk_stream">2. Register Cluster (Kubeconfig)</span></button>
            <button type="button" class="check-item" id="chkTopo" data-jump="users"><span>○</span><span data-i18n="chk_topo">3. Create Users &amp; Roles</span></button>
            <button type="button" class="check-item" id="chkTeam" data-jump="connect"><span>○</span><span data-i18n="chk_team">4. Connect AI Agent (Key &amp; MCP)</span></button>
            <button type="button" class="check-item" id="chkAlloc" data-jump="compute"><span>○</span><span data-i18n="chk_alloc">5. Match or Allocate a GPU</span></button>
          </div>
        </section>

        <div class="split-2">
          <div class="panel">
            <div class="panel-head">
              <h3>Quick Actions</h3>
              <span class="panel-desc">Jump to daily workflows</span>
            </div>
            <div class="row-form" style="margin-bottom:0;">
              <button data-jump="clusters" data-admin-only="1">Register Cluster</button>
              <button data-jump="connect" class="secondary">Connect AI Agent (MCP)</button>
              <button data-jump="workspaces" class="secondary">Launch GPU Workspace</button>
              <button data-jump="activity" class="secondary">My Usage &amp; Logs</button>
              <button data-jump="telemetry" class="secondary">Live Telemetry</button>
              <button data-jump="topology" class="secondary">Fabric Topology</button>
              <button data-jump="services" data-admin-only="1" class="secondary">Services &amp; Storage</button>
              <a href="/status" target="_blank" style="text-decoration:none;"><button type="button" class="secondary">Public /status ↗</button></a>
            </div>
          </div>

          <div class="panel">
            <div class="panel-head">
              <h3>Active Session &amp; Identity</h3>
              <span class="mono" id="whoamiText">Not connected</span>
            </div>
            <div class="kpi-grid" style="margin-bottom:0;grid-template-columns:repeat(2,1fr);">
              <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Available µC</div><div class="kpi-value" style="font-size:18px;" id="bAvail">-</div></div>
              <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Reserved GPUs</div><div class="kpi-value" style="font-size:18px;" id="bGpu">-</div></div>
            </div>
          </div>
        </div>

        <!-- v4.2.0 Live Cluster Topology & Health Summary on Overview -->
        <section class="panel" id="overviewTopologySummary">
          <div class="panel-head">
            <div>
              <h3>Live Cluster Topology &amp; Hardware Summary</h3>
              <div class="panel-desc" id="ovTopoMeta">Real-time node fabric, GPU slot occupancy, VRAM &amp; thermal health</div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button id="ovSyncK8sBtn" class="secondary" style="padding:5px 10px;font-size:12px;">Sync Live Cluster</button>
              <button id="ovLoadDemoBtn" class="secondary" style="padding:5px 10px;font-size:12px;">Demo Sandbox</button>
              <button data-jump="topology" class="secondary" style="padding:5px 10px;font-size:12px;">Fabric Graph</button>
              <button data-jump="telemetry" style="padding:5px 10px;font-size:12px;">Live Telemetry →</button>
            </div>
          </div>
          <div class="kpi-grid" style="margin-bottom:10px;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));">
            <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Nodes Ready</div><div class="kpi-value" style="font-size:18px;" id="ovTopoNodes">-</div></div>
            <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">GPUs Allocated</div><div class="kpi-value" style="font-size:18px;" id="ovTopoGpus">-</div></div>
            <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Avg SM Util</div><div class="kpi-value" style="font-size:18px;" id="ovTopoSm">-</div></div>
            <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Cluster VRAM</div><div class="kpi-value" style="font-size:18px;" id="ovTopoVram">-</div></div>
            <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Temp / Power</div><div class="kpi-value" style="font-size:18px;" id="ovTopoTherm">-</div></div>
          </div>
          <div id="ovMiniNodes" class="overview-mini-nodes">
            <div class="mini-node-card" style="color:var(--muted);">Sign in and click <strong>Sync K8s</strong> or <strong>Demo Topology</strong> to visualize live cluster nodes &amp; GPU slots.</div>
          </div>
        </section>
      </div>

      <!-- ==================== PAGE 2A: SMART GPU ALLOCATOR ==================== -->
      <div class="page-view" id="page-compute">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_compute_title">Smart GPU Allocator</h2>
            <div class="page-sub" data-i18n="sub_compute">Workload physics VRAM/TFLOPS/HBM matching, 5-dimension scoring &amp; atomic GPU/MIG/NVLink claiming.</div>
          </div>
          <button data-jump="jobs" class="secondary" data-i18n="btn_view_jobs">View Workloads &amp; Jobs →</button>
        </div>

        <section class="panel" id="v40SmartAllocator">
          <div class="panel-head">
            <h3 data-i18n="hdr_smart_alloc">Intelligent Workload-Aware Auto-GPU Allocator</h3>
            <span class="badge">Live Cluster Best-Fit</span>
          </div>
          <div class="preset-chips" id="v40PresetChips">
            <button type="button" class="preset-chip" data-preset="training:70:max_performance">Llama-3 70B Full Train</button>
            <button type="button" class="preset-chip" data-preset="finetuning_lora:14:balanced">Qwen 14B LoRA</button>
            <button type="button" class="preset-chip" data-preset="inference:32:balanced">DeepSeek-R1 32B Serving</button>
            <button type="button" class="preset-chip" data-preset="embedding:1:min_cost">BGE-M3 Embedding</button>
            <button type="button" class="preset-chip" data-preset="batch_vision:7:min_cost">Vision Batch</button>
          </div>
          <div class="alloc-form-grid">
            <div class="field">
              <label data-i18n="lbl_workload_type">Workload Type</label>
              <select id="v40WorkloadType">
                <option value="finetuning_lora">LoRA Fine-Tuning</option>
                <option value="training">Full Training</option>
                <option value="inference">LLM Inference</option>
                <option value="embedding">Embedding</option>
                <option value="batch_vision">Batch Vision</option>
              </select>
            </div>
            <div class="field">
              <label data-i18n="lbl_model_size">Model Size (Billion Params)</label>
              <input id="v40ParamsB" type="number" value="14" step="1" min="0.5" title="Model Params (B)" placeholder="e.g. 14 or 32" />
            </div>
            <div class="field">
              <label data-i18n="lbl_req_storage">Required Storage (GiB, optional)</label>
              <input id="v40StorageGib" type="number" min="0" step="10" title="Required Storage (GiB, optional — auto-estimated if blank)" placeholder="Auto (e.g. 200)" />
            </div>
            <div class="field">
              <label data-i18n="lbl_target_cluster">Target Cluster</label>
              <select id="v40TargetCluster">
                <option value="auto">Auto — Best Eligible Cluster</option>
              </select>
            </div>
            <div class="field">
              <label data-i18n="lbl_objective">Optimization Objective</label>
              <select id="v40Objective">
                <option value="apex_throughput_flow" selected>Apex Throughput Flow v5 · Mixed CPU+GPU + Stability (Default)</option>
                <option value="max_performance">Max Performance</option>
                <option value="min_cost">Min Cost</option>
                <option value="min_fragmentation">Min Fragmentation (MIG Pack)</option>
              </select>
            </div>
            <div class="field">
              <label>Est. Runtime (min, optional)</label>
              <input id="v40EstMinutes" type="number" min="1" step="5" title="Expected runtime in minutes for Right-Sizing" placeholder="Auto (e.g. 15 or 360)" />
            </div>
            <div class="field">
              <label>Expected SM Util % (optional)</label>
              <input id="v40ExpectedUtil" type="number" min="5" max="100" step="5" title="Expected GPU compute utilization % (Amdahl Right-Sizing)" placeholder="Auto (e.g. 25 or 88)" />
            </div>
            <div class="field">
              <label>Required Node Tags (optional)</label>
              <input id="v40RequiredTags" type="text" placeholder="e.g. benchmark, v100-lab" title="Pin GPU match/allocation to nodes carrying ALL listed tags" />
            </div>
          </div>
          <div class="row-form" style="margin-bottom:8px;">
            <button id="v40MatchGpuBtn" data-i18n="btn_match_gpu">Auto-Match Best GPU</button>
            <button id="v40AllocGpuBtn" class="okbtn" data-i18n="btn_alloc_gpu">Allocate Live GPU</button>
            <button id="v40ListAllocsBtn" class="secondary" data-i18n="btn_refresh_allocs">↻ Refresh Allocations</button>
          </div>
          <div id="v40VisualCard" class="score-card" style="display:none;"></div>
          <div id="v40CandidatesWrap" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Allocator JSON</summary>
            <div class="logbox" id="v40Log">Select a workload preset or parameters above to compute VRAM/TFLOPS and match the optimal healthy GPU.</div>
          </details>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Active Live GPU Allocations</h3>
            <span class="mono" id="v40AllocsCount">0 active</span>
          </div>
          <table>
            <thead><tr><th>Allocation ID</th><th>Workload</th><th>Placement (Node / GPU)</th><th>SKU / Mode</th><th>Score / Cost</th><th>Status</th><th>Action</th></tr></thead>
            <tbody id="v40AllocsBody"><tr><td colspan="7" style="color:var(--muted);">No live smart GPU allocations yet. Click "Allocate Live GPU" above.</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 2B: WORKLOADS & JOBS ==================== -->
      <div class="page-view" id="page-jobs">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_jobs_title">Workloads, Blueprints, Checkpoints &amp; Slurm Migration</h2>
            <div class="page-sub">Submit &amp; manage GPU workloads, simulate peak vs spot blueprint costs, manage checkpoints &amp; convert Slurm #SBATCH scripts.</div>
          </div>
        </div>

        <section class="panel">
          <div class="panel-head">
            <h3>GPU Workloads &amp; Blueprint Cost Simulator</h3>
            <span class="mono" id="workloadsCount">0 items</span>
          </div>
          <div class="row-form">
            <select id="bpSelect" style="min-width:210px;"></select>
            <button id="previewBpBtn" class="secondary">Simulate Blueprint Cost</button>
            <button id="submitWorkloadBtn">Submit Workload</button>
            <span class="mono" style="color:var(--muted);" id="workloadActionMsg">Peak vs Off-Peak/Spot estimator</span>
          </div>
          <table>
            <thead><tr><th>Workload ID</th><th>Phase / Desired</th><th>Outcome / Wait</th><th>Created</th><th>Action</th></tr></thead>
            <tbody id="workloadsBody"><tr><td colspan="5" style="color:var(--muted);">Sign in and select a Project UUID to inspect workloads.</td></tr></tbody>
          </table>
        </section>

        <section class="panel" id="v36EverydayUx">
          <div class="panel-head">
            <h3>Smart Submit Advisor, Checkpoints &amp; Slurm Migration</h3>
            <span class="panel-desc">Cost/Carbon advisor, checkpoint retention &amp; Slurm #SBATCH converter</span>
          </div>
          <div class="row-form">
            <input id="copilotQueryInput" type="text" value="Qwen 14B LoRA 학습할 가장 적절한 GPU 할당해줘" placeholder="Ask Copilot in KO/EN…" style="flex:1;min-width:200px;" />
            <button id="askCopilotBtn">Ask Copilot</button>
            <button id="estimatePlanBtn" class="secondary">Smart Submit Advisor</button>
            <button id="listCkptsBtn" class="secondary">Checkpoint Catalog</button>
            <button id="migrateSlurmBtn" class="secondary">Convert Slurm sbatch</button>
          </div>
          <div id="v36VisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Advisor / Slurm JSON</summary>
            <div class="logbox" id="v36UxLog">Use Smart Submit Advisor to compare Fastest vs Off-Peak (30% off) vs Spot (40% off), browse checkpoints, or convert Slurm scripts.</div>
          </details>
        </section>
      </div>

      <!-- ==================== PAGE 3: WORKSPACES & APPS ==================== -->
      <div class="page-view" id="page-workspaces">
        <div class="page-header">
          <div>
            <h2>Workspaces, Zero-SSH IDE &amp; AI Demo Apps</h2>
            <div class="page-sub">Launch JupyterLab / VS Code GPU pods, generate Zero-SSH IDE profiles, and host Gradio/Streamlit apps with Scale-to-Zero.</div>
          </div>
        </div>

        <section class="panel" id="liveWorkspacesPanel">
          <div class="panel-head">
            <div>
              <h3>One-Click Live Interactive GPU Workspaces</h3>
              <div class="panel-desc">Real Kubernetes Pods with auto DRA v1 / legacy GPU allocation, optional Longhorn PVC mount &amp; idle auto-reclaim</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="mono" id="wsCount">0 active</span>
              <button type="button" id="refreshLiveWsBtn" class="secondary" style="padding:4px 9px;font-size:12px;">Refresh</button>
            </div>
          </div>
          <div class="ws-preset-row" id="wsPresetCards">
            <button type="button" class="ws-preset-card active" data-ws-preset="jupyterlab">
              <strong>JupyterLab GPU</strong>
              <span>PyTorch + CUDA notebook on port 8888</span>
            </button>
            <button type="button" class="ws-preset-card" data-ws-preset="vscode">
              <strong>VS Code Web</strong>
              <span>Browser IDE + integrated GPU terminal on 8080</span>
            </button>
            <button type="button" class="ws-preset-card" data-ws-preset="tensorboard">
              <strong>TensorBoard</strong>
              <span>Live training curves from mounted PVC on 6006</span>
            </button>
          </div>
          <div class="row-form">
            <select id="wsTargetCluster" title="Target Cluster" style="min-width:168px;"><option value="">Active Cluster</option></select>
            <select id="wsIde"><option value="jupyterlab">JupyterLab</option><option value="vscode">VS Code Web</option><option value="tensorboard">TensorBoard</option></select>
            <input id="wsNameInput" type="text" placeholder="Workspace name (optional)" style="width:170px;" />
            <input id="wsGpus" type="number" value="1" min="0" max="8" style="width:72px;" title="GPUs (0 = CPU-only)" />
            <select id="wsVolumeSelect" title="Attach Managed PVC Volume (optional)" style="min-width:160px;"><option value="">No PVC Mount</option></select>
            <input id="wsIdle" type="number" value="30" min="5" max="1440" style="width:86px;" title="Idle timeout (min)" />
            <input id="wsGitRepo" type="text" placeholder="Git repo URL (auto-clone into /workspace)" style="width:230px;" title="Optional Git repo URL cloned via initContainer" />
            <input id="wsGrantCode" type="text" placeholder="Grant code (과제번호)" style="width:140px;" title="Optional Research Grant code" />
            <label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;cursor:pointer;white-space:nowrap;" title="Mount shared pip/HuggingFace cache at /root/.cache"><input id="wsSharedCache" type="checkbox" checked /> Shared HF/Pip Cache</label>
            <button id="launchLiveWsBtn">Launch Live Pod</button>
            <button id="previewLiveWsBtn" class="secondary">Preview Manifest</button>
            <button id="launchWsBtn" class="secondary" style="display:none;">Launch Workspace</button>
            <button id="genIdeConnectBtn" class="secondary">Zero-SSH IDE Profile</button>
          </div>
          <div class="mono" style="color:var(--muted);font-size:11.5px;margin-bottom:10px;" id="wsActionMsg">DRA v1 auto-detected per cluster · Guardrail &amp; RBAC enforced</div>
          <table>
            <thead><tr><th>Workspace / Cluster</th><th>Preset</th><th>GPUs / PVC</th><th>Status</th><th>Connect / Port-Forward</th><th>Action</th></tr></thead>
            <tbody id="wsBody"><tr><td colspan="6" style="color:var(--muted);">No live workspaces launched yet. Select a preset above and click "Launch Live Pod" or "Preview Manifest".</td></tr></tbody>
          </table>
          <details class="raw-json" id="liveWsManifestBox" style="display:none;">
            <summary>Generated Kubernetes Deployment + Service + DRA ResourceClaimTemplate Manifest</summary>
            <div class="logbox" id="liveWsManifestLog"></div>
          </details>
        </section>

        <section class="panel" id="v37FreedomSuite">
          <div class="panel-head">
            <h3>AI Demo App Hosting &amp; Freedom Suite</h3>
            <span class="panel-desc">Gradio/Streamlit hosting, multi-model VRAM packing, smart slots, official invoices &amp; IF-THEN rules</span>
          </div>
          <div class="row-form">
            <button id="v37DeployAppBtn">Deploy Gradio Demo App</button>
            <button id="v37PackBtn" class="secondary">Pack Multi-Model VRAM</button>
            <button id="v37SlotsBtn" class="secondary">Find Smart Free Slots</button>
            <button id="v37InvoiceBtn" class="secondary">Generate Official Invoice</button>
            <button id="v37EvalAutoBtn" class="secondary">Evaluate IF-THEN Rules</button>
          </div>
          <div id="v37VisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Suite JSON</summary>
            <div class="logbox" id="v37Log">Deploy in-house Gradio/Streamlit apps with Scale-to-Zero, pack multiple serving models onto minimal GPUs, or evaluate IF-THEN automation rules.</div>
          </details>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Shared Model &amp; Dataset Artifact Registry</h3>
            <span class="mono" id="artMsg">SHA-256 verified artifacts</span>
          </div>
          <div class="row-form">
            <button id="refreshArtifactsBtn" class="secondary">Load Artifact Registry</button>
          </div>
          <table>
            <thead><tr><th>Name</th><th>Kind</th><th>Version</th><th>Size (GB)</th><th>SHA-256</th></tr></thead>
            <tbody id="artBody"><tr><td colspan="5" style="color:var(--muted);">Click "Load Artifact Registry" to inspect shared models &amp; datasets.</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 3B: NODE TAGS & EQUIPMENT USAGE LOGS (v4.34.0) ==================== -->
      <div class="page-view" id="page-equipment">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_equipment">Node Tags &amp; Equipment Usage Logs (장비일지)</h2>
            <div class="page-sub">Assign custom server tags for targeted experiments, enforce per-equipment usage log templates (i-Tube 22-column standard / Basic R&amp;D), and auto-record usage hours.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="secondary" id="refreshEquipPageBtn">Refresh</button>
            <button type="button" class="secondary" id="exportItubeXlsxBtn">Export i-Tube .xlsx</button>
            <button type="button" class="secondary" id="exportItubeCsvBtn">Export CSV</button>
            <button type="button" id="openNewEquipLogBtn">+ Write Equipment Log</button>
          </div>
        </div>

        <!-- Section 1: My Equipment Log Default Profile (v4.35.0) -->
        <section class="panel" id="equipDefaultsPanel">
          <div class="panel-head">
            <div>
              <h3>My Equipment Log Default Profile (자동입력 기본값)</h3>
              <div class="panel-desc">Save your affiliation, researcher name, default usage purpose, and grant code once — all future jobs &amp; workspaces auto-fill i-Tube logs automatically.</div>
            </div>
            <button type="button" id="saveEquipDefaultsBtn">Save Defaults</button>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <input id="eqDefUserName" type="text" placeholder="Researcher Name (사용자명)" style="width:155px;" />
            <select id="eqDefUsagePurpose" style="width:140px;" title="사용목적 (i-Tube)">
              <option value="시험">시험 (Test)</option>
              <option value="분석">분석 (Analysis)</option>
              <option value="계측">계측 (Measure)</option>
              <option value="생산">생산 (Prod)</option>
              <option value="교육">교육 (Edu)</option>
              <option value="기타">기타 (Other)</option>
            </select>
            <select id="eqDefUsageType" style="width:145px;" title="활용유형 (i-Tube)">
              <option value="내부">내부 (Internal)</option>
              <option value="내부 타부서">내부 타부서</option>
              <option value="외부">외부 (External)</option>
              <option value="간접지원">간접지원</option>
            </select>
            <select id="eqDefDisclosure" style="width:130px;" title="세부지원공개여부">
              <option value="Y">공개 (Y)</option>
              <option value="N">비공개 (N)</option>
            </select>
            <input id="eqDefGrantCode" type="text" placeholder="Default Grant Code (기본 과제번호)" style="width:190px;" />
          </div>
        </section>

        <!-- Section 1B: Research Grants / Projects (과제) Registry & Compliance Reports (v4.35.0) -->
        <section class="panel" id="grantsPanel">
          <div class="panel-head">
            <div>
              <h3>Research Grants &amp; Projects (과제 관리 · 정산 리포트)</h3>
              <div class="panel-desc">Tag GPU jobs, workspaces, and equipment logs with a Grant Code (과제번호) to aggregate GPU-hrs, spend, and export compliance reports (.xlsx / .csv).</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="mono" id="grantsCount">0 grants</span>
              <button type="button" class="secondary" id="openNewGrantModalBtn">+ Register Grant</button>
            </div>
          </div>
          <table>
            <thead><tr><th>Grant Code / Title</th><th>Agency / PI</th><th>Budget &amp; GPU Quota</th><th>Period</th><th>Compliance Report</th></tr></thead>
            <tbody id="grantsBody"><tr><td colspan="5" style="color:var(--muted);">No research grants registered yet. Click "+ Register Grant" to track GPU-hrs and compliance logs per project.</td></tr></tbody>
          </table>
        </section>

        <!-- Section 2: Cluster Node Tags & Per-Equipment Log Policy -->
        <section class="panel" id="nodeGovPanel">
          <div class="panel-head">
            <div>
              <h3>Cluster Nodes — Custom Tags &amp; Equipment Log Policy</h3>
              <div class="panel-desc">Pin experiments to tagged nodes (e.g. <code>benchmark</code>, <code>itube-tracked</code>) and bind required equipment log templates per server.</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="mono" id="nodeGovCount">0 nodes</span>
              <button type="button" class="secondary" id="openAddNodeGovBtn" data-admin-only="1" style="padding:4px 10px;font-size:12px;">+ Configure Node Tag / Policy</button>
            </div>
          </div>
          <div id="distinctTagsBar" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;"></div>
          <table>
            <thead><tr><th>Node / Cluster</th><th>Custom Tags</th><th>Equipment Profile (장비명 · 번호)</th><th>Log Policy &amp; Template</th><th data-admin-only="1">Action</th></tr></thead>
            <tbody id="nodeGovBody"><tr><td colspan="5" style="color:var(--muted);">Loading cluster nodes &amp; tag policies…</td></tr></tbody>
          </table>
        </section>

        <!-- Section 2: Equipment Usage Logs Table -->
        <section class="panel" id="equipLogsPanel">
          <div class="panel-head">
            <div>
              <h3>Equipment Usage Logs (장비일지 내역)</h3>
              <div class="panel-desc">Auto-drafted on job/GPU start and auto-finalized with exact end date &amp; usage hours upon completion.</div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
              <div class="or-pill-group" id="equipLogScopeGroup">
                <button type="button" class="or-pill-btn active" data-elog-scope="me">My Logs</button>
                <button type="button" class="or-pill-btn" data-elog-scope="all" id="elogScopeAllBtn" style="display:none;">All Users</button>
              </div>
              <select id="equipLogTemplateFilter" style="width:190px;">
                <option value="">All Templates</option>
              </select>
            </div>
          </div>
          <table>
            <thead><tr><th>Period / Hours</th><th>Equipment / Node</th><th>Purpose &amp; Type</th><th>Detail Summary</th><th>Linked Ref</th><th>Status</th><th>Action</th></tr></thead>
            <tbody id="equipLogsBody"><tr><td colspan="7" style="color:var(--muted);">No equipment usage logs recorded yet.</td></tr></tbody>
          </table>
        </section>

        <!-- Section 3: Available Equipment Log Templates -->
        <section class="panel" id="equipTemplatesPanel">
          <div class="panel-head">
            <div>
              <h3>Equipment Log Templates</h3>
              <div class="panel-desc">Select which template each server requires (official 22-column i-Tube standard, Basic R&amp;D, or custom admin templates).</div>
            </div>
            <span class="mono" id="equipTemplatesCount">2 templates</span>
          </div>
          <div id="equipTemplatesGrid" class="fleet-grid"></div>
        </section>
      </div>

      <!-- ==================== PAGE 4: LLM & EVAL LAB ==================== -->
      <div class="page-view" id="page-llm">
        <div class="page-header">
          <div>
            <h2>LLM Gateway, HF 1-Click Deploy &amp; Eval Lab</h2>
            <div class="page-sub">Deploy Hugging Face models, test Anthropic /v1/messages &amp; RAG /v1/rerank, benchmark models A/B, and diagnose failures.</div>
          </div>
        </div>

        <section class="panel" id="v31Playground">
          <div class="panel-head">
            <h3>1-Click HF Deploy &amp; Interactive LLM / Rerank Playground</h3>
            <span class="badge">OpenAI + Anthropic + Rerank</span>
          </div>
          <div class="row-form">
            <input id="hfDeployRef" type="text" value="hf://Qwen/Qwen2.5-72B-Instruct" style="min-width:250px;flex:1;" />
            <button id="hfDeployBtn">1-Click Deploy HF Model</button>
          </div>
          <div class="row-form">
            <input id="pgModel" type="text" value="qwen2.5-72b-instruct" style="width:190px;" />
            <input id="pgPrompt" type="text" value="Explain H100 MIG slicing in 1 sentence." style="flex:1;min-width:220px;" />
            <button id="pgAnthropicBtn">Send /v1/messages</button>
            <button id="pgRerankBtn" class="secondary">Test /v1/rerank</button>
            <button id="diagOomBtn" class="secondary">Diagnose Sample OOM</button>
            <button id="runEvalAbBtn" class="secondary">Run A/B Model Eval</button>
          </div>
          <div id="v31VisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw API JSON</summary>
            <div class="logbox" id="v31DxLog">Deploy a Hugging Face model or invoke /v1/messages and /v1/rerank directly.</div>
          </details>
        </section>
      </div>

      <!-- ==================== PAGE 5: SCHEDULER & CALENDAR ==================== -->
      <div class="page-view" id="page-scheduler">
        <div class="page-header">
          <div>
            <h2>Scheduler Policies, Parallelism Planners &amp; GPU Calendar</h2>
            <div class="page-sub">3D parallelism (TP×PP×DP+ZeRO), GRPO/RLHF colocation, What-If algorithm simulation, partitions &amp; advance reservations.</div>
          </div>
        </div>

        <section class="panel" id="v3ControlCenter">
          <div class="panel-head">
            <h3>Scheduler &amp; Parallelism Control Center</h3>
            <span class="badge">4 Core Algorithms + Partitions</span>
          </div>
          <div class="row-form">
            <input id="v3ParamsB" type="number" value="70" min="1" max="1000" style="width:88px;" title="Model Params (B)" />
            <input id="v3Nodes" type="number" value="2" min="1" max="128" style="width:74px;" title="Nodes" />
            <select id="v3Sku">
              <option value="NVIDIA-H100-80GB">NVIDIA-H100-80GB</option>
              <option value="NVIDIA-H200-141GB">NVIDIA-H200-141GB</option>
              <option value="NVIDIA-A100-80GB">NVIDIA-A100-80GB</option>
              <option value="NVIDIA-L40S-48GB">NVIDIA-L40S-48GB</option>
            </select>
            <button id="plan3dBtn">Plan 3D Parallelism</button>
            <button id="planGrpoBtn" class="secondary">Plan GRPO/RLHF</button>
            <button id="simSchedBtn" class="secondary">What-If Simulator</button>
            <button id="loadPartitionsBtn" class="secondary">Load Partitions</button>
          </div>
          <div class="row-form" data-admin-only="1">
            <input id="approveJobId" type="text" placeholder="PendingApproval job_id" style="width:200px;" />
            <button id="approveJobBtn" class="okbtn">4-Eyes Approve Job</button>
          </div>
          <div id="schedVisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Scheduler JSON</summary>
            <div class="logbox" id="v3ControlLog">Simulate scheduling policies, inspect Slurm-style partitions, or calculate optimal 3D parallelism &amp; GRPO plans.</div>
          </details>
        </section>

        <section class="panel" id="gpuCalendarPanel">
          <div class="panel-head">
            <div>
              <h3>Visual GPU Reservation Calendar</h3>
              <div class="panel-desc">Click any empty time slot or day to pre-fill booking · Green night bands = Off-Peak 30% discount</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <span class="mono" id="calMsg">Sweep-line conflict validation</span>
              <div class="topo-view-tabs" id="calViewTabs">
                <button type="button" class="topo-view-btn active" data-cview="week">Week Timeline</button>
                <button type="button" class="topo-view-btn" data-cview="month">Month Grid</button>
                <button type="button" class="topo-view-btn" data-cview="list">List View</button>
              </div>
              <button id="refreshCalBtn" class="secondary" style="padding:4px 9px;font-size:12px;">↻ Refresh</button>
            </div>
          </div>

          <div class="row-form">
            <input id="calTitle" type="text" value="Distributed Training Window" style="width:200px;" placeholder="Reservation title" />
            <input id="calStartInput" type="datetime-local" style="width:190px;" title="Start Date &amp; Time" />
            <select id="calDurationHrs" title="Duration" style="width:94px;">
              <option value="1">1 hour</option>
              <option value="2" selected>2 hours</option>
              <option value="4">4 hours</option>
              <option value="8">8 hours</option>
              <option value="24">24 hours</option>
            </select>
            <input id="calGpus" type="number" value="1" min="1" max="64" style="width:68px;" title="GPU Count" />
            <select id="calSku" style="min-width:155px;" title="GPU SKU">
              <option value="NVIDIA-GB10">NVIDIA-GB10</option>
              <option value="NVIDIA-TITAN-RTX">NVIDIA-TITAN-RTX</option>
              <option value="NVIDIA-H100-80GB">NVIDIA-H100-80GB</option>
              <option value="NVIDIA-A100-80GB">NVIDIA-A100-80GB</option>
            </select>
            <button id="bookCalBtn">Reserve Slot</button>
            <button id="calFindSlotsBtn" class="secondary">Find Smart Free Slots</button>
          </div>

          <div id="calSmartSlotsArea"></div>

          <div class="cal-toolbar" id="calNavBar">
            <div style="display:flex;gap:6px;align-items:center;">
              <button type="button" id="calPrevBtn" class="secondary" style="padding:4px 10px;font-size:12px;">◀ Prev</button>
              <button type="button" id="calTodayBtn" class="secondary" style="padding:4px 10px;font-size:12px;">Today</button>
              <button type="button" id="calNextBtn" class="secondary" style="padding:4px 10px;font-size:12px;">Next ▶</button>
            </div>
            <strong id="calRangeLabel" class="mono" style="font-size:12.5px;">This Week</strong>
            <span class="mono" style="font-size:11px;color:var(--ok);">● Shaded 00:00–06:00 UTC = Off-Peak (-30%)</span>
          </div>

          <div id="calView-week">
            <div class="cal-week-wrap"><div class="cal-week-grid" id="calWeekGrid"></div></div>
          </div>

          <div id="calView-month" style="display:none;">
            <div class="cal-month-grid" id="calMonthGrid"></div>
          </div>

          <div id="calView-list" style="display:none;">
            <table>
              <thead><tr><th>Title</th><th>GPUs</th><th>Window</th><th>Status</th><th>Action</th></tr></thead>
              <tbody id="calTableBody"><tr><td colspan="5" style="color:var(--muted);">No upcoming calendar reservations.</td></tr></tbody>
            </table>
          </div>
        </section>

        <section class="panel" id="schedQueuePanel">
          <div class="panel-head">
            <div>
              <h3>Live Scheduler Queue &amp; 1-Click Approval Board</h3>
              <div class="panel-desc">Submit prioritized jobs, expedite urgent runs to the front of the queue, or approve PendingApproval jobs in 1 click.</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="mono" id="schedQueueCount">0 jobs</span>
              <button id="refreshQueueBtn" class="secondary" style="padding:4px 9px;font-size:12px;">↻ Refresh Queue</button>
            </div>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <select id="schedJobCluster" title="Target Cluster" style="min-width:168px;"><option value="">Active Cluster</option></select>
            <input id="schedJobName" type="text" value="qwen-lora-run" placeholder="Job name" style="width:165px;" />
            <input id="schedJobGpus" type="number" value="1" min="0" max="64" style="width:72px;" title="GPUs (0 = CPU-only)" />
            <input id="schedJobStorageGib" type="number" value="0" min="0" max="10240" style="width:92px;" title="Tier-1 Ephemeral NVMe (GiB)" placeholder="NVMe GiB" />
            <input id="schedJobVolumes" type="text" placeholder="Volumes (e.g. team-data:/data:ro)" style="width:210px;" title="Optional comma-separated Tier-2/3 volume mounts (vol:/path:ro|rw)" />
            <input id="schedJobNodeTags" type="text" placeholder="Node tags (e.g. benchmark)" style="width:170px;" title="Optional comma-separated required node tags" />
            <input id="schedJobGitRepo" type="text" placeholder="Git repo URL (optional)" style="width:200px;" title="Optional Git repo URL auto-cloned via initContainer" />
            <input id="schedJobGrantCode" type="text" placeholder="Grant code (과제번호)" style="width:140px;" title="Optional Research Grant code" />
            <input id="schedJobImage" type="text" placeholder="Container image (optional)" style="width:200px;" title="Optional container image URI (checked against registered registries)" />
            <select id="schedJobPriority" style="width:130px;">
              <option value="normal">Normal</option>
              <option value="urgent">Urgent (High)</option>
              <option value="preemptible">Preemptible (Spot)</option>
            </select>
            <button id="submitSchedJobBtn">+ Enqueue Scheduler Job</button>
          </div>
          <!-- Pre-Submit Cost & Wait-Time Preview Strip (v4.33.0) -->
          <div class="cost-preview-strip" id="schedCostPreview">
            <span>Pre-Submit Estimate: <strong id="schedEstCostVal">Calculating…</strong></span>
            <span id="schedEstMeta">Budget impact &amp; queue wait-time preview</span>
          </div>
          <table>
            <thead><tr><th>Pos / Job</th><th>Priority</th><th>GPUs / Est</th><th>Score / State</th><th>1-Click Actions</th></tr></thead>
            <tbody id="schedQueueBody"><tr><td colspan="5" style="color:var(--muted);">No queued or pending-approval scheduler jobs.</td></tr></tbody>
          </table>
        </section>

        <!-- Multi-Node Distributed Training Launcher (v4.36.0 — PyTorchJob / Volcano / Native IndexedJob) -->
        <section class="panel" id="distTrainingPanel">
          <div class="panel-head">
            <div>
              <h3>Multi-Node Distributed Training Orchestrator (PyTorchJob · Volcano · Elastic)</h3>
              <div class="panel-desc">Generate or launch Gang-Scheduled multi-node torchrun / DeepSpeed ZeRO-3 jobs with NCCL IB/Ethernet auto-tuning &amp; Elastic checkpoint recovery.</div>
            </div>
            <button type="button" id="launchDistJobBtn">Generate / Launch Distributed Job</button>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <input id="distJobNameInput" type="text" value="llama3-70b-fsdp" placeholder="Distributed job name" style="width:170px;" />
            <select id="distBackendSelect" style="width:155px;">
              <option value="pytorchjob">Kubeflow PyTorchJob</option>
              <option value="volcano">Volcano Gang Job</option>
              <option value="indexed_job">K8s Native IndexedJob</option>
            </select>
            <select id="distFrameworkSelect" style="width:155px;">
              <option value="torchrun_fsdp">PyTorch FSDP / DDP</option>
              <option value="deepspeed_zero3">DeepSpeed ZeRO-3</option>
              <option value="megatron_3d">Megatron-LM 3D</option>
              <option value="grpo_rlhf">GRPO / RLHF</option>
            </select>
            <input id="distNodesInput" type="number" value="2" min="1" max="256" style="width:72px;" title="Number of Nodes" />
            <input id="distGpusPerNodeInput" type="number" value="4" min="1" max="16" style="width:72px;" title="GPUs per Node" />
            <select id="distInterconnectSelect" style="width:130px;">
              <option value="ethernet">Ethernet</option>
              <option value="infiniband">InfiniBand / RDMA</option>
              <option value="roce">RoCE v2</option>
            </select>
            <input id="distEntrypointInput" type="text" value="train.py --epochs 3" placeholder="Entrypoint command" style="flex:1;min-width:170px;" />
          </div>
          <table>
            <thead><tr><th>Distributed Job / Backend</th><th>Scale</th><th>Fabric / Elastic Restarts</th><th>Status</th><th>K8s Apply</th></tr></thead>
            <tbody id="distJobsBody"><tr><td colspan="5" style="color:var(--muted);">No multi-node distributed jobs launched yet.</td></tr></tbody>
          </table>
          <details class="raw-json" id="distManifestBox" style="display:none;">
            <summary>Generated Multi-Node PyTorchJob / Volcano / Headless Service Manifests</summary>
            <div class="logbox" id="distManifestPre"></div>
          </details>
        </section>
      </div>

      <!-- ==================== PAGE 6A: LIVE TELEMETRY STREAMING (GRAFANA STYLE) ==================== -->
      <div class="page-view" id="page-telemetry">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_telemetry_title">Live Cluster Telemetry &amp; Metrics Stream</h2>
            <div class="page-sub">Auto-streaming Prometheus/Grafana-style GPU compute, VRAM, thermal/power &amp; InfiniBand/NVLink throughput dashboard.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <span class="live-pulse" id="nocLiveDot"><span class="live-pulse-dot"></span><span id="nocLiveLabel">Connecting…</span></span>
            <div class="time-pills" id="telemetryWindowPills">
              <button type="button" class="time-pill" data-win="15m">15m</button>
              <button type="button" class="time-pill active" data-win="1h">1h</button>
              <button type="button" class="time-pill" data-win="6h">6h</button>
              <button type="button" class="time-pill" data-win="24h">24h</button>
            </div>
            <select id="nocRefreshInterval" title="Prometheus/Grafana refresh cadence" style="padding:5px 9px;font-size:12px;">
              <option value="0">Manual (Off)</option>
              <option value="15">Refresh: 15s</option>
              <option value="30" selected>Refresh: 30s</option>
              <option value="60">Refresh: 1m</option>
              <option value="300">Refresh: 5m</option>
              <option value="3">Live SSE: 3s</option>
            </select>
            <button id="refreshClusterMonBtn" class="secondary">↻ Refresh Now</button>
            <button id="nocLiveToggleBtn" class="secondary" style="display:none;">Start Live NOC Auto-Refresh</button>
          </div>
        </div>

        <!-- v4.5.0 Per-Server GPU Status Cards + Click-to-Drill-Down Grafana Panel -->
        <section class="panel" id="v45ServerDrilldownSection">
          <div class="panel-head">
            <div>
              <h3 data-i18n="hdr_server_gpus">Servers &amp; Per-GPU Status (Click any Server or GPU for Recent Util &amp; VRAM)</h3>
              <div class="panel-desc">Compact Prometheus/Grafana overview per node — click any GPU slot to inspect its recent SM Util%, VRAM GiB, Temp, Power &amp; scheduler hardware profile</div>
            </div>
            <span class="mono" id="v45ServerCount">-</span>
          </div>
          <div class="server-cards-grid" id="serverCardsGrid">
            <div style="color:var(--muted);font-size:12px;padding:12px;">Loading server GPU inventory…</div>
          </div>
          <div class="drilldown-panel" id="gpuDrilldownPanel">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
              <div>
                <strong id="drillTitle" style="font-size:14px;">GPU Drill-Down</strong>
                <span class="badge" id="drillBadge" style="margin-left:6px;">-</span>
              </div>
              <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
                <div id="drillGpuTabs" class="time-pills"></div>
                <button type="button" id="closeDrilldownBtn" class="ghost" style="font-size:12px;">Close ✕</button>
              </div>
            </div>
            <div class="drilldown-specs" id="drillSpecs"></div>
            <div class="chart-grid">
              <div class="chart-card">
                <div class="chart-head"><span class="chart-title" id="drillUtilTitle">GPU Compute (SM %) &amp; VRAM Usage (%)</span><span class="chart-val" id="drillUtilVal">-</span></div>
                <svg class="chart-svg" id="drillUtilSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
                <div class="chart-legend" id="drillUtilLegend"><span><span class="legend-dot" style="background:var(--accent);"></span>SM Util %</span><span><span class="legend-dot" style="background:#8b5cf6;"></span>VRAM Util %</span></div>
              </div>
              <div class="chart-card">
                <div class="chart-head"><span class="chart-title" id="drillThermTitle">Temperature (°C) &amp; Power Draw (W)</span><span class="chart-val" id="drillThermVal">-</span></div>
                <svg class="chart-svg" id="drillThermSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
                <div class="chart-legend" id="drillThermLegend"><span><span class="legend-dot" style="background:#ea580c;"></span>Temp (°C)</span><span><span class="legend-dot" style="background:#10b981;"></span>Power (W ÷ 4)</span></div>
              </div>
            </div>
          </div>
        </section>

        <section class="panel" id="v42MonitoringCharts">
          <div class="panel-head">
            <div>
              <h3>Cluster Aggregate Telemetry History</h3>
              <div class="panel-desc">Recent cluster-wide trends (Prometheus/Grafana cadence) — hover any chart for exact timestamp values</div>
            </div>
            <span class="mono" id="v42ChartSamples">0 samples</span>
          </div>
          <div class="chart-grid">
            <div class="chart-card">
              <div class="chart-head"><span class="chart-title">GPU Compute Utilization (SM %)</span><span class="chart-val" id="chSmVal">-</span></div>
              <svg class="chart-svg" id="chartSmSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
              <div class="chart-legend"><span><span class="legend-dot" style="background:var(--accent);"></span>Avg SM %</span><span><span class="legend-dot" style="background:var(--ok);"></span>80% High Load</span><span><span class="legend-dot" style="background:var(--warn);"></span>5% Zombie Threshold</span></div>
            </div>
            <div class="chart-card">
              <div class="chart-head"><span class="chart-title">Cluster VRAM Usage (GiB / %)</span><span class="chart-val" id="chVramVal">-</span></div>
              <svg class="chart-svg" id="chartVramSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
              <div class="chart-legend"><span><span class="legend-dot" style="background:#8b5cf6;"></span>VRAM Utilization %</span></div>
            </div>
            <div class="chart-card">
              <div class="chart-head"><span class="chart-title">Thermal (°C) &amp; Power Draw (kW)</span><span class="chart-val" id="chThermVal">-</span></div>
              <svg class="chart-svg" id="chartThermalSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
              <div class="chart-legend"><span><span class="legend-dot" style="background:#ea580c;"></span>Avg Temp (°C)</span><span><span class="legend-dot" style="background:var(--accent);"></span>Power (kW ×10)</span><span><span class="legend-dot" style="background:var(--bad);"></span>82°C Thermal Warn</span></div>
            </div>
            <div class="chart-card">
              <div class="chart-head"><span class="chart-title">GPU Allocation, Warnings &amp; Queue</span><span class="chart-val" id="chAllocVal">-</span></div>
              <svg class="chart-svg" id="chartAllocSvg" viewBox="0 0 380 158" preserveAspectRatio="none"></svg>
              <div class="chart-legend"><span><span class="legend-dot" style="background:var(--ok);"></span>Allocated GPUs</span><span><span class="legend-dot" style="background:var(--warn);"></span>Warnings/Faults</span><span><span class="legend-dot" style="background:var(--muted);"></span>Queue Depth</span></div>
            </div>
            <div class="chart-card wide">
              <div class="chart-head"><span class="chart-title">Inter-Node InfiniBand / Ethernet &amp; Intra-Node NVLink Throughput</span><span class="chart-val" id="chNetVal">-</span></div>
              <svg class="chart-svg" id="chartNetSvg" viewBox="0 0 760 145" preserveAspectRatio="none"></svg>
              <div class="chart-legend"><span><span class="legend-dot" style="background:#7c3aed;"></span>IB NDR TX (Gbps)</span><span><span class="legend-dot" style="background:#0ea5e9;"></span>IB NDR RX (Gbps)</span><span><span class="legend-dot" style="background:#10b981;"></span>NVLink Agg (GB/s ÷ 5)</span></div>
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Live Per-Node Telemetry Breakdown</h3>
            <span class="panel-desc">Updated continuously from active telemetry stream</span>
          </div>
          <table>
            <thead><tr><th>Node</th><th>Inter-Node Fabric</th><th>Intra-Node GPU Bus</th><th>GPUs</th><th>Avg SM</th><th>Temp / Power</th><th>Status</th></tr></thead>
            <tbody id="telemetryNodesBody"><tr><td colspan="7" style="color:var(--muted);">Connecting to live telemetry stream…</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 6B: FABRIC TOPOLOGY GRAPH ==================== -->
      <div class="page-view" id="page-topology">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_topology_title">Cluster Fabric &amp; GPU Interconnect Topology</h2>
            <div class="page-sub">Visual Inter-Node InfiniBand NDR / Ethernet switch wiring, bandwidth links, Intra-Node NVSwitch / Pairwise NVLink / PCIe graph &amp; nvidia-smi topo -m matrix.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <div class="topo-view-tabs" id="topoViewTabs">
              <button type="button" class="topo-view-btn active" data-tview="graph">Visual Fabric Graph</button>
              <button type="button" class="topo-view-btn" data-tview="cards">Node &amp; GPU Cards</button>
              <button type="button" class="topo-view-btn" data-tview="matrix">▦ topo -m Matrix</button>
            </div>
            <button id="syncK8sTopoBtn" class="okbtn" style="padding:7px 12px;font-size:12px;">Live Cluster</button>
            <button id="syncDemoTopoBtn" class="secondary" style="padding:7px 11px;font-size:12px;">✦ Demo Sandbox</button>
          </div>
        </div>

        <div class="sim-banner" id="simModeBanner">
          <span>Simulated Multi-Rack Sandbox Mode — Showing synthetic H100/L40S demo nodes (not real cluster hardware).</span>
          <button type="button" id="switchRealClusterBtn" class="okbtn" style="padding:4px 10px;font-size:12px;">Switch to Real K8s Cluster</button>
        </div>

        <section class="panel" id="v42TopologyPanel">
          <div class="topo-banner" id="topoClusterBanner">
            <div>
              <strong id="topoClusterName">No Cluster Selected</strong>
              <span class="badge" id="topoSourceBadge" style="margin-left:6px;">waiting</span>
            </div>
            <div class="topo-stats">
              <span>Nodes: <strong id="topoStatNodes">-</strong></span>
              <span>GPUs: <strong id="topoStatGpus">-</strong></span>
              <span>SM Util: <strong id="topoStatSm">-</strong></span>
              <span>VRAM: <strong id="topoStatVram">-</strong></span>
              <span>Power: <strong id="topoStatPower">-</strong></span>
              <span>Avg Temp: <strong id="topoStatTemp">-</strong></span>
              <span>IB RDMA: <strong id="topoStatIb">-</strong></span>
              <span>Smart Allocs: <strong id="topoStatAllocs">-</strong></span>
            </div>
          </div>

          <!-- View 1: Visual Architectural SVG Fabric Graph (Inter-Node IB/Eth + Intra-Node NVSwitch/NVLink/PCIe) -->
          <div id="topoView-graph">
            <div class="fabric-svg-wrap" id="fabricSvgWrap">
              <div style="padding:24px;text-align:center;color:var(--muted);">Loading visual cluster fabric graph…</div>
            </div>
            <div class="fabric-legend">
              <span><span class="legend-line" style="background:#7c3aed;height:4px;"></span>InfiniBand NDR 400 Gbps (RDMA)</span>
              <span><span class="legend-line" style="border-top:2px dashed #0d9488;background:transparent;"></span>Ethernet 100 Gbps</span>
              <span><span class="legend-line" style="background:#2563eb;height:3px;"></span>NVSwitch / NVLink (600–900 GB/s)</span>
              <span><span class="legend-line" style="background:#64748b;height:2px;"></span>PCIe Gen5 x16 (64 GB/s)</span>
              <span><span class="legend-dot" style="background:var(--ok);"></span>Healthy</span>
              <span><span class="legend-dot" style="background:var(--warn);"></span>Idle/Thermal Warn</span>
              <span><span class="legend-dot" style="background:var(--border-strong);"></span>Free GPU</span>
            </div>
          </div>

          <!-- View 2: Filterable Node & GPU Cards -->
          <div id="topoView-cards" style="display:none;">
            <div class="row-form" style="margin-bottom:10px;">
              <select id="topoStatusFilter" style="padding:5px 9px;font-size:12px;">
                <option value="all">Filter: All GPUs</option>
                <option value="allocated">Allocated Only</option>
                <option value="free">Free Only</option>
                <option value="warn">Warnings &amp; Faults</option>
              </select>
              <select id="topoSkuFilter" style="padding:5px 9px;font-size:12px;">
                <option value="all">All SKUs</option>
              </select>
            </div>
            <div id="topoDiagram" class="topo-zones"></div>
          </div>

          <!-- View 3: nvidia-smi topo -m Affinity Matrix -->
          <div id="topoView-matrix" style="display:none;">
            <div class="row-form">
              <label style="font-size:12px;font-weight:600;color:var(--muted);">Select Node:</label>
              <select id="topoMatrixNodeSelect"></select>
              <span class="mono" id="topoMatrixMeta" style="color:var(--muted);"></span>
            </div>
            <div id="topoMatrixWrap" style="overflow-x:auto;"></div>
          </div>

          <div id="topoInspector" class="topo-inspector"></div>
        </section>
      </div>

      <!-- ==================== PAGE 6D: CLUSTER SERVICES PLACEMENT & REAL STORAGE (v4.6.0) ==================== -->
      <div class="page-view" id="page-services">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_services">Cluster Services Placement &amp; Storage</h2>
            <div class="page-sub">Live Kubernetes service placement across physical nodes (Registry, Storage, Monitoring, GPU Runtime, Control Plane) plus real Longhorn physical disks, DiskPressure &amp; PVCs.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <div class="topo-view-tabs" id="svcViewTabs">
              <button type="button" class="topo-view-btn active" data-sview="nodes">Node Placement Map</button>
              <button type="button" class="topo-view-btn" data-sview="list">Service Directory</button>
              <button type="button" class="topo-view-btn" data-sview="storage">Storage, Disks &amp; PVCs</button>
              <button type="button" class="topo-view-btn" data-sview="registries">Container Registries</button>
            </div>
            <button id="refreshServicesBtn" class="secondary">↻ Refresh Live</button>
          </div>
        </div>

        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-label">Active Services / Workloads</div><div class="kpi-value" id="svcKpiTotal">-</div><div class="kpi-sub" id="svcKpiHealth">Healthy / Degraded</div></div>
          <div class="kpi-card"><div class="kpi-label">Schedulable Storage Free</div><div class="kpi-value" id="svcKpiStorFree">-</div><div class="kpi-sub" id="svcKpiStorTot">Real physical disks</div></div>
          <div class="kpi-card"><div class="kpi-label">DiskPressure Warnings</div><div class="kpi-value" id="svcKpiPressure">-</div><div class="kpi-sub">Unschedulable disks</div></div>
          <div class="kpi-card"><div class="kpi-label">Bound PVCs</div><div class="kpi-value" id="svcKpiPvcs">-</div><div class="kpi-sub" id="svcKpiPvcGib">Total claimed GiB</div></div>
          <div class="kpi-card"><div class="kpi-label">Released / Orphan PVs</div><div class="kpi-value" id="svcKpiOrphan">-</div><div class="kpi-sub" id="svcKpiOrphanGib">Reclaimable capacity</div></div>
        </div>

        <!-- View 1: Physical Node Service Placement Board + Node Disks -->
        <section class="panel" id="svcView-nodes">
          <div class="panel-head">
            <div>
              <h3>Physical Node Service Placement &amp; Disk Health</h3>
              <div class="panel-desc">Shows every active Registry, Storage, Monitoring, GPU Scheduler, and Control service running on each server — click any service to inspect Pods, Images &amp; Ports</div>
            </div>
            <span class="mono" id="svcSourceBadge">loading…</span>
          </div>
          <div class="svc-board" id="svcPlacementBoard">
            <div style="color:var(--muted);padding:12px;">Loading live Kubernetes service placement…</div>
          </div>
          <div id="svcInspector" class="topo-inspector"></div>
        </section>

        <!-- View 2: Filterable Cluster Service Directory -->
        <section class="panel" id="svcView-list" style="display:none;">
          <div class="panel-head">
            <h3>Cluster Service &amp; Workload Directory</h3>
            <span class="mono" id="svcListCount">0 items</span>
          </div>
          <div class="preset-chips" id="svcCategoryChips">
            <button type="button" class="preset-chip active" data-svccat="all">All</button>
            <button type="button" class="preset-chip" data-svccat="monitoring">Monitoring</button>
            <button type="button" class="preset-chip" data-svccat="registry">Registry</button>
            <button type="button" class="preset-chip" data-svccat="storage_db">Storage &amp; DB</button>
            <button type="button" class="preset-chip" data-svccat="gpu_scheduler">GPU &amp; Scheduler</button>
            <button type="button" class="preset-chip" data-svccat="network_control">Network &amp; Control</button>
            <button type="button" class="preset-chip" data-svccat="workloads">Workloads</button>
          </div>
          <div class="row-form">
            <select id="svcNodeFilter"><option value="all">All Nodes</option></select>
            <input id="svcSearchInput" type="text" placeholder="Filter by service name, namespace, or image…" style="flex:1;min-width:220px;" />
          </div>
          <table>
            <thead><tr><th>Service / Workload</th><th>Category</th><th>Namespace</th><th>Placed Node(s)</th><th>Endpoint / Ports</th><th>Pods</th><th>Status</th></tr></thead>
            <tbody id="svcTableBody"><tr><td colspan="7" style="color:var(--muted);">Loading services…</td></tr></tbody>
          </table>
          <div id="svcListInspector" class="topo-inspector"></div>
        </section>

        <!-- View 3: Real Storage Disks, StorageClasses, PVC Usage & Released Orphan PVs -->
        <div id="svcView-storage" style="display:none;">
          <section class="panel" style="margin-bottom:14px;">
            <div class="panel-head">
              <div>
                <h3>3-Tier Managed Volumes &amp; DataSources (K8s PVC · S3/MinIO · NFS)</h3>
                <div class="panel-desc">Provision real cluster PVCs, adopt existing PVCs, or register multi-cluster S3/NFS datasources for automatic Pod mounting &amp; quota tracking</div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                <span class="badge" id="volQuotaSummaryBadge">0 volumes · 0 GiB persistent</span>
                <button type="button" class="btn" id="btnGcExpiredVols" title="Dry-run and clean up TTL-expired unused volumes">GC Expired</button>
                <button type="button" class="btn primary" id="btnToggleCreateVol">+ Create / Adopt Volume</button>
              </div>
            </div>
            <div id="volCreateBox" style="display:none;margin-bottom:12px;padding:12px;border:1px solid var(--border);border-radius:10px;background:var(--surface2);">
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;">
                <div><label>Volume Name</label><input id="volNameInput" type="text" placeholder="e.g. team-datasets" /></div>
                <div>
                  <label>Storage Tier</label>
                  <select id="volTierSelect">
                    <option value="pvc_managed">Tier 2 · Managed K8s PVC (Provision)</option>
                    <option value="pvc_existing">Tier 2 · Adopt Existing K8s PVC</option>
                    <option value="object_s3">Tier 3 · Object Storage (S3 / MinIO / GCS)</option>
                    <option value="nfs">Tier 3 · Shared NFS Export</option>
                  </select>
                </div>
                <div><label>Size (GiB)</label><input id="volSizeInput" type="number" min="1" max="102400" value="100" /></div>
                <div>
                  <label>Access Mode</label>
                  <select id="volAccessSelect">
                    <option value="RWX">RWX (ReadWriteMany)</option>
                    <option value="RWO">RWO (ReadWriteOnce)</option>
                    <option value="ROX">ROX (ReadOnlyMany)</option>
                  </select>
                </div>
                <div><label>Default Mount Path</label><input id="volMountInput" type="text" value="/mnt/shared" /></div>
                <div><label>TTL (Days, 0=Never)</label><input id="volTtlInput" type="number" min="0" max="3650" value="0" placeholder="0 (no expiry)" /></div>
                <div class="vol-field-pvc"><label>K8s Namespace</label><input id="volNsInput" type="text" value="default" /></div>
                <div class="vol-field-pvc"><label>StorageClass</label><input id="volScInput" type="text" list="volScDatalist" placeholder="longhorn" /><datalist id="volScDatalist"></datalist></div>
                <div class="vol-field-existing" style="display:none;"><label>Existing PVC Name</label><input id="volExistingPvcInput" type="text" placeholder="existing-pvc-name" /></div>
                <div class="vol-field-s3" style="display:none;"><label>Bucket URI</label><input id="volBucketInput" type="text" placeholder="s3://my-bucket/datasets" /></div>
                <div class="vol-field-s3" style="display:none;"><label>Endpoint URL (MinIO/R2)</label><input id="volEndpointInput" type="text" placeholder="https://minio.local:9000" /></div>
                <div class="vol-field-s3" style="display:none;"><label>Vault Secret Name</label><input id="volSecretInput" type="text" placeholder="S3_CREDENTIALS" /></div>
                <div class="vol-field-nfs" style="display:none;"><label>NFS Server</label><input id="volNfsServerInput" type="text" placeholder="10.0.0.50" /></div>
                <div class="vol-field-nfs" style="display:none;"><label>NFS Export Path</label><input id="volNfsPathInput" type="text" placeholder="/exports/ml-data" /></div>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px;gap:10px;flex-wrap:wrap;">
                <label class="vol-field-pvc" style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
                  <input id="volProvisionLiveChk" type="checkbox" />
                  <span>Provision / Verify live Kubernetes PVC on selected cluster immediately</span>
                </label>
                <div style="display:flex;gap:8px;">
                  <button type="button" class="btn" id="btnCancelCreateVol">Cancel</button>
                  <button type="button" class="btn primary" id="btnSubmitCreateVol">Save Volume</button>
                </div>
              </div>
            </div>
            <table>
              <thead><tr><th>Name</th><th>Tier</th><th>Cluster</th><th>StorageClass / Source</th><th>Size</th><th>Access</th><th>Mount Path</th><th>K8s Status</th><th>Actions</th></tr></thead>
              <tbody id="managedVolumesBody"><tr><td colspan="9" style="color:var(--muted);">No managed volumes registered yet.</td></tr></tbody>
            </table>
          </section>

          <section class="panel">
            <div class="panel-head">
              <div>
                <h3>Per-Node Physical Disks &amp; DiskPressure Status (Longhorn / Kubelet)</h3>
                <div class="panel-desc">Real disk capacity directly consumed by Smart GPU Allocator when checking job storage requirements</div>
              </div>
              <div id="storageClassesStrip" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
            </div>
            <div class="disk-grid" id="storageDisksGrid">
              <div style="color:var(--muted);padding:12px;">Loading storage disks…</div>
            </div>
          </section>

          <div class="split-2">
            <section class="panel">
              <div class="panel-head">
                <h3>PVC Storage Usage by Namespace</h3>
                <span class="mono" id="pvcNsCount">0 namespaces</span>
              </div>
              <table>
                <thead><tr><th>Namespace</th><th>PVCs</th><th>Claimed (GiB)</th><th>StorageClasses</th></tr></thead>
                <tbody id="pvcNsBody"><tr><td colspan="4" style="color:var(--muted);">No PVCs found.</td></tr></tbody>
              </table>
            </section>

            <section class="panel">
              <div class="panel-head">
                <h3>Released / Orphan PersistentVolumes</h3>
                <span class="mono" id="orphanPvCount">0 volumes</span>
              </div>
              <table>
                <thead><tr><th>PV Name</th><th>Phase</th><th>Size</th><th>StorageClass</th><th>Former Claim</th></tr></thead>
                <tbody id="orphanPvBody"><tr><td colspan="5" style="color:var(--ok);">✓ No Released/Orphan PVs detected.</td></tr></tbody>
              </table>
            </section>
          </div>
        </div>

        <!-- View 4: Universal Container Registry Hub (External Cloud/Private + In-Cluster OCI Provisioning) -->
        <div id="svcView-registries" style="display:none;">
          <section class="panel" style="margin-bottom:14px;">
            <div class="panel-head">
              <div>
                <h3>Universal Container Registry Hub (AWS ECR · GCP GAR · Docker Hub · GHCR · NGC · Harbor · In-Cluster OCI)</h3>
                <div class="panel-desc">Register existing cloud/private registries with encrypted credentials, sync Kubernetes imagePullSecrets across clusters, or provision an In-Cluster OCI Registry with Pull-Through Cache</div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                <span class="badge" id="regCountBadge">0 registries</span>
                <button type="button" class="btn primary" id="btnToggleRegExt">+ Register External / Cloud</button>
                <button type="button" class="btn" id="btnToggleRegInCluster">Provision In-Cluster Registry</button>
              </div>
            </div>

            <!-- External / Cloud Registry Form -->
            <div id="regExtBox" style="display:none;margin-bottom:12px;padding:12px;border:1px solid var(--border);border-radius:10px;background:var(--surface2);">
              <div style="font-weight:600;margin-bottom:8px;">Register Existing / Cloud Container Registry</div>
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;">
                <div><label>Registry Name</label><input id="regExtName" type="text" placeholder="e.g. prod-ecr, gcp-ml" /></div>
                <div>
                  <label>Provider</label>
                  <select id="regExtProvider">
                    <option value="aws_ecr">AWS ECR (SigV4 Auto-Token)</option>
                    <option value="gcp_gar">GCP Artifact Registry</option>
                    <option value="dockerhub">Docker Hub</option>
                    <option value="ghcr">GitHub Container Registry (GHCR)</option>
                    <option value="ngc">NVIDIA NGC (nvcr.io)</option>
                    <option value="harbor">Harbor / Private OCI</option>
                    <option value="custom_oci">Custom OCI v2 Registry</option>
                  </select>
                </div>
                <div><label>Endpoint Host (optional for Cloud)</label><input id="regExtEndpoint" type="text" placeholder="harbor.corp.internal" /></div>
                <div><label>Repo Prefix (optional)</label><input id="regExtPrefix" type="text" placeholder="my-org/ml" /></div>
                <div class="reg-f-aws"><label>AWS Account ID</label><input id="regAwsAcct" type="text" placeholder="123456789012" /></div>
                <div class="reg-f-aws"><label>AWS Region</label><input id="regAwsRegion" type="text" value="ap-northeast-2" /></div>
                <div class="reg-f-aws"><label>AWS Access Key ID</label><input id="regAwsKey" type="text" placeholder="AKIA..." /></div>
                <div class="reg-f-aws"><label>AWS Secret Access Key</label><input id="regAwsSecret" type="password" placeholder="••••••••" /></div>
                <div class="reg-f-gcp" style="display:none;"><label>GCP Location</label><input id="regGcpLoc" type="text" value="asia-northeast3" /></div>
                <div class="reg-f-gcp" style="display:none;grid-column:span 2;"><label>GCP Service Account JSON</label><input id="regGcpSaJson" type="password" placeholder='{"type":"service_account","client_email":"..."}' /></div>
                <div class="reg-f-basic" style="display:none;"><label>Username</label><input id="regBasicUser" type="text" placeholder="username or $oauthtoken" /></div>
                <div class="reg-f-basic" style="display:none;"><label>Password / Token / API Key</label><input id="regBasicPass" type="password" placeholder="••••••••" /></div>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px;gap:10px;flex-wrap:wrap;">
                <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
                  <input id="regExtTestChk" type="checkbox" checked />
                  <span>Test live /v2/ connectivity &amp; auth on save</span>
                </label>
                <div style="display:flex;gap:8px;">
                  <button type="button" class="btn" id="btnCancelRegExt">Cancel</button>
                  <button type="button" class="btn primary" id="btnSubmitRegExt">Save Registry</button>
                </div>
              </div>
            </div>

            <!-- In-Cluster Registry Provisioning Form -->
            <div id="regInClusterBox" style="display:none;margin-bottom:12px;padding:12px;border:1px solid var(--border);border-radius:10px;background:var(--surface2);">
              <div style="font-weight:600;margin-bottom:8px;">Provision In-Cluster OCI Registry (PVC + Deployment + Service)</div>
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;">
                <div><label>Registry Name</label><input id="regIcName" type="text" value="local-oci" /></div>
                <div>
                  <label>OCI Engine</label>
                  <select id="regIcEngine">
                    <option value="registry2">OCI Distribution (registry:2.8.3)</option>
                    <option value="zot">Zot OCI Native (zot v2.1)</option>
                  </select>
                </div>
                <div><label>K8s Namespace</label><input id="regIcNs" type="text" value="gpu-platform-registry" /></div>
                <div><label>StorageClass</label><input id="regIcSc" type="text" list="volScDatalist" value="longhorn" /></div>
                <div><label>PVC Storage (GiB)</label><input id="regIcSize" type="number" min="10" max="51200" value="200" /></div>
                <div>
                  <label>Service Type</label>
                  <select id="regIcSvcType">
                    <option value="NodePort">NodePort (Node-Local Pull)</option>
                    <option value="ClusterIP">ClusterIP (Internal)</option>
                  </select>
                </div>
                <div><label>NodePort (30000-32767)</label><input id="regIcPort" type="number" min="30000" max="32767" value="31550" /></div>
                <div><label>Pull-Through Cache Upstream (optional)</label><input id="regIcProxy" type="text" placeholder="https://registry-1.docker.io" /></div>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px;gap:10px;flex-wrap:wrap;">
                <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
                  <input id="regIcLiveChk" type="checkbox" />
                  <span>Deploy PVC + Deployment + Service live to selected cluster now</span>
                </label>
                <div style="display:flex;gap:8px;">
                  <button type="button" class="btn" id="btnCancelRegIc">Cancel</button>
                  <button type="button" class="btn primary" id="btnSubmitRegIc">Provision Registry</button>
                </div>
              </div>
            </div>

            <table>
              <thead><tr><th>Name</th><th>Provider</th><th>Endpoint / Image Prefix</th><th>PullSecret</th><th>Synced Clusters</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody id="registriesTableBody"><tr><td colspan="7" style="color:var(--muted);">Loading container registries…</td></tr></tbody>
            </table>
          </section>
        </div>
      </div>

      <!-- ==================== PAGE 6C: ALERTS, ZOMBIE RADAR & AUTONOMOUS OPS ==================== -->
      <div class="page-view" id="page-noc">
        <div class="page-header">
          <div>
            <h2>Health Alerts, Zombie GPU Radar &amp; Autonomous Ops</h2>
            <div class="page-sub">Per-GPU health heatmap, active cluster alerts, idle-GPU auto-reaper, Zero-SSH K8s execution journal &amp; PostgreSQL storage GC.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button id="loadAlertsBtn" class="secondary">↻ Refresh Alerts</button>
            <button id="loadIdleRadarBtn" class="secondary">Zombie GPU Radar</button>
            <button id="scanAnomaliesBtn" class="secondary">Scan Anomalies</button>
            <button id="sampleClusterMonBtn" class="secondary">Ingest Sample Telemetry</button>
          </div>
        </div>

        <!-- Autonomous Background Reconciler & Backup Snapshot (v4.36.0) -->
        <section class="panel" id="reconcilerPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>Autonomous Background Reconciler Loop &amp; DR Backup</h3>
              <div class="panel-desc">Hands-free daemon running Zombie GPU Auto-Reaper, Volume TTL GC, Cert Expiry alerts &amp; K8s Job / Equipment Log sync automatically.</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="pill ok" id="reconcilerStateBadge">Daemon Running</span>
              <button type="button" class="secondary" id="reconcilerRunTickBtn" style="padding:4px 9px;font-size:12px;">Run Tick Now</button>
              <button type="button" class="secondary" id="downloadBackupSnapBtn" style="padding:4px 9px;font-size:12px;">Export Backup Snapshot</button>
            </div>
          </div>
          <div class="mono" id="reconcilerMetaSummary" style="font-size:11.5px;color:var(--muted);margin-bottom:8px;">Loading reconciler daemon telemetry…</div>
          <table>
            <thead><tr><th>Executed (UTC)</th><th>Trigger</th><th>Autonomous Actions</th><th>Latency</th></tr></thead>
            <tbody id="reconcilerTicksBody"><tr><td colspan="4" style="color:var(--muted);">No reconciler ticks recorded yet.</td></tr></tbody>
          </table>
        </section>

        <!-- Outbound Alert Channels: Slack / Discord / Webhook (v4.36.0) -->
        <section class="panel" id="alertChannelsPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>Outbound Alert Channels (Slack · Discord · Signed Webhooks)</h3>
              <div class="panel-desc">Deliver real-time alerts for fatal XID faults, D-30/D-7 cert expiries, and zombie GPU reclaims with HMAC-SHA256 signatures.</div>
            </div>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <input id="achNameInput" type="text" placeholder="Channel name (e.g. #gpu-ops-alerts)" style="width:190px;" />
            <select id="achTypeSelect" style="width:130px;">
              <option value="slack">Slack</option>
              <option value="discord">Discord</option>
              <option value="webhook">Generic Webhook</option>
            </select>
            <input id="achUrlInput" type="text" placeholder="https://hooks.slack.com/services/..." style="flex:1;min-width:220px;" />
            <button type="button" id="addAlertChannelBtn">+ Add Channel</button>
          </div>
          <table>
            <thead><tr><th>Channel</th><th>Type</th><th>Webhook Endpoint</th><th>Events</th><th>Actions</th></tr></thead>
            <tbody id="alertChannelsBody"><tr><td colspan="5" style="color:var(--muted);">No outbound alert channels configured yet.</td></tr></tbody>
          </table>
        </section>

        <!-- DCGM XID Hardware Self-Healing Feed (v4.36.0) -->
        <section class="panel" id="xidSelfHealPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>DCGM XID Hardware Self-Healing Pipeline</h3>
              <div class="panel-desc">Fatal GPU XID faults (48 DBE, 64 Row Remap, 74 NVLink, 79 Off-Bus) automatically cordon &amp; drain the node and re-queue jobs onto healthy servers.</div>
            </div>
          </div>
          <table>
            <thead><tr><th>Time (UTC)</th><th>Node / GPU</th><th>XID Code / Severity</th><th>Hardware Diagnosis</th><th>Autonomous Remediation</th></tr></thead>
            <tbody id="xidEventsBody"><tr><td colspan="5" style="color:var(--muted);">No DCGM XID hardware faults detected — all GPUs healthy.</td></tr></tbody>
          </table>
        </section>

        <!-- Unified Admin Approval Inbox (v4.35.0) -->
        <section class="panel" id="adminInboxPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>Unified Admin Approval Inbox</h3>
              <div class="panel-desc">Single queue for 4-Eyes PendingApproval jobs, GPU quota boosts, and team credit top-up requests</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="badge" id="adminInboxBadge">0 pending</span>
              <button type="button" class="secondary" id="refreshAdminInboxBtn" style="padding:4px 9px;font-size:12px;">Refresh Inbox</button>
            </div>
          </div>
          <table>
            <thead><tr><th>Type</th><th>Request / Title</th><th>Requester</th><th>Summary</th><th>Created</th><th>Decision</th></tr></thead>
            <tbody id="adminInboxBody"><tr><td colspan="6" style="color:var(--muted);">No pending approvals — inbox clear.</td></tr></tbody>
          </table>
        </section>

        <!-- Node Maintenance Workflow: Cordon / Safe Drain / Uncordon (v4.35.0) -->
        <section class="panel" id="nodeMaintPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>Node Maintenance Workflow (Cordon · Safe Drain · Uncordon)</h3>
              <div class="panel-desc">Safely isolate a GPU server for hardware maintenance — Safe Drain checkpoints running jobs and finalizes open equipment logs automatically.</div>
            </div>
            <span class="mono" id="nodeMaintStatusMsg">Ready</span>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <input id="maintClusterInput" type="text" placeholder="Cluster ID (blank = active)" style="width:170px;" />
            <input id="maintNodeInput" type="text" placeholder="Node Name (e.g. workstation2)" style="width:190px;" />
            <input id="maintReasonInput" type="text" placeholder="Maintenance reason (e.g. Driver upgrade)" style="flex:1;min-width:190px;" />
            <button type="button" class="secondary" id="maintCordonBtn">Cordon</button>
            <button type="button" class="danger" id="maintDrainBtn">Safe Drain</button>
            <button type="button" class="okbtn" id="maintUncordonBtn">Uncordon</button>
          </div>
          <table>
            <thead><tr><th>Node / Cluster</th><th>Status</th><th>K8s Sync</th><th>Evacuated Jobs</th><th>Reason / Updated</th></tr></thead>
            <tbody id="nodeMaintBody"><tr><td colspan="5" style="color:var(--muted);">All cluster nodes are currently schedulable.</td></tr></tbody>
          </table>
        </section>

        <!-- 2-Stage Zombie GPU Auto-Reaper Policy & Controls (v4.35.0) -->
        <section class="panel" id="zombieReaperPolicyPanel" data-admin-only="1">
          <div class="panel-head">
            <div>
              <h3>2-Stage Zombie GPU Auto-Reaper Policy</h3>
              <div class="panel-desc">Stage 1 warns idle GPU owners -> Stage 2 auto-checkpoints, reclaims GPUs &amp; closes equipment logs (exempts tagged keep-alive runs).</div>
            </div>
            <div style="display:flex;gap:8px;">
              <button type="button" class="secondary" id="saveZombiePolicyBtn">Save Policy</button>
              <button type="button" class="secondary" id="runZombieDryBtn">Run Dry-Run</button>
              <button type="button" id="runZombieApplyBtn">Execute Reclaim</button>
            </div>
          </div>
          <div class="row-form" style="flex-wrap:wrap;">
            <label style="font-size:12px;color:var(--muted);">Stage 1 Warn (min): <input id="zreapWarnMin" type="number" value="30" min="1" style="width:68px;margin-left:4px;" /></label>
            <label style="font-size:12px;color:var(--muted);">Stage 2 Reclaim (min): <input id="zreapReclaimMin" type="number" value="60" min="2" style="width:68px;margin-left:4px;" /></label>
            <label style="font-size:12px;color:var(--muted);">Idle SM &lt;= (%): <input id="zreapSmPct" type="number" value="5" min="0" max="100" style="width:64px;margin-left:4px;" /></label>
            <input id="zreapExemptTags" type="text" value="keep-alive, interactive-debug" placeholder="Exempt tags (comma-separated)" style="width:230px;" />
          </div>
          <div class="mono" id="zreapRunSummary" style="font-size:11.5px;color:var(--muted);">Policy loaded — idle GPUs tagged keep-alive are never reclaimed.</div>
        </section>

        <section class="panel" id="v34ClusterMonitor">
          <div class="panel-head">
            <h3>Active Cluster Alerts</h3>
            <span class="mono" id="v34ClusterKpi">Nodes: - · GPUs: - · SM: -%</span>
          </div>
          <table>
            <thead><tr><th>Severity</th><th>Target</th><th>Rule</th><th>Message</th><th>Status</th><th>Action</th></tr></thead>
            <tbody id="alertsTableBody"><tr><td colspan="6" style="color:var(--muted);">No active cluster alerts — all nodes healthy.</td></tr></tbody>
          </table>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Idle-GPU Zombie Radar &amp; Waste Estimator</h3>
            <span class="mono" id="idleRadarSummary">0 zombie GPUs</span>
          </div>
          <table>
            <thead><tr><th>Node / GPU</th><th>SKU</th><th>Pod / Workload</th><th>Owner / Team</th><th>Idle / SM</th><th>Est. Waste</th></tr></thead>
            <tbody id="idleRadarBody"><tr><td colspan="6" style="color:var(--muted);">No idle allocated zombie GPUs detected.</td></tr></tbody>
          </table>
          <div id="v34GpuGrid" class="gpu-heatmap" style="margin-top:14px;"></div>
          <svg id="v34SparklineSvg" viewBox="0 0 360 56" width="360" height="56" style="display:none;"></svg>
          <details class="raw-json">
            <summary>Raw Telemetry &amp; Alerts JSON</summary>
            <div class="logbox" id="v34MonitorLog">Select an action above to inspect Active Alerts, Idle-GPU Zombie Radar, or Cost Anomalies.</div>
          </details>
        </section>

        <section class="panel" id="v35OpsMigration">
          <div class="panel-head">
            <h3>Autonomous Ops, K8s Execution Actuator &amp; Storage GC</h3>
            <span class="panel-desc">Idle-GPU Auto-Reaper, Daily Digest, Zero-SSH K8s Journal &amp; platform_ext GC</span>
          </div>
          <div class="row-form">
            <button id="reapIdleBtn">Run Idle-GPU Auto-Reaper (Dry-Run)</button>
            <button id="dailyDigestBtn" class="secondary">Generate Daily Ops Digest</button>
            <button id="v40K8sJournalBtn" class="secondary">K8s Execution Journal</button>
            <button id="v40StorageStatsBtn" class="secondary">Storage Stats &amp; GC</button>
          </div>
          <div id="v35VisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Ops &amp; Storage JSON</summary>
            <div class="logbox" id="v35OpsLog">Evaluate Idle-GPU Auto-Reaper policies, inspect the K8s actuator audit journal, or check PostgreSQL extension storage stats.</div>
          </details>
        </section>
      </div>

      <!-- ==================== PAGE 7: FINOPS & BILLING ==================== -->
      <div class="page-view" id="page-finops">
        <div class="page-header">
          <div>
            <h2>FinOps, Credit Accounting &amp; Capacity ROI</h2>
            <div class="page-sub">Append-only credit balances, monthly chargeback CSV, MIG fractional quotes, Buy-vs-Burst ROI &amp; DR snapshots.</div>
          </div>
        </div>

        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-label">Charged Microcredits</div><div class="kpi-value" id="bCharged">-</div></div>
          <div class="kpi-card"><div class="kpi-label">Held Microcredits</div><div class="kpi-value" id="bHeld">-</div></div>
        </div>

        <div class="split-2">
          <section class="panel">
            <div class="panel-head">
              <h3>Monthly Chargeback Export</h3>
              <span class="mono" id="chargebackMsg">GET /api/v1/billing/report</span>
            </div>
            <div class="row-form">
              <input id="chargebackMonth" type="text" placeholder="YYYY-MM (blank = current)" style="width:190px;" />
              <button id="downloadCsvBtn">Download Chargeback CSV</button>
              <button id="finopsInvoiceBtn" class="secondary">Generate Official Invoice</button>
            </div>
          </section>

          <section class="panel">
            <div class="panel-head">
              <h3>MIG &amp; Fractional GPU Estimator</h3>
              <span class="mono" id="migQuoteMsg">Hourly slice estimator</span>
            </div>
            <div class="row-form">
              <select id="migSku"><option value="NVIDIA-H100-80GB">H100-80GB</option><option value="NVIDIA-A100-80GB">A100-80GB</option><option value="NVIDIA-L40S-48GB">L40S-48GB</option></select>
              <select id="migProfile"><option value="1g.10gb">MIG 1g.10gb</option><option value="2g.20gb">MIG 2g.20gb</option><option value="3g.40gb">MIG 3g.40gb</option><option value="frac:0.25">MPS 25%</option></select>
              <button id="quoteMigBtn">Quote 1hr Slice</button>
            </div>
          </section>
        </div>

        <section class="panel" id="v32Governance">
          <div class="panel-head">
            <h3>Capacity ROI Planner, Tool Guardrails &amp; Signed DR Backup</h3>
            <span class="panel-desc">Buy-On-Prem vs Cloud-Burst break-even &amp; HMAC-signed DR export</span>
          </div>
          <div class="row-form">
            <input id="roiGpus" type="number" value="8" min="1" max="512" style="width:82px;" title="GPUs" />
            <input id="roiUtil" type="number" value="75" min="5" max="100" style="width:82px;" title="Util %" />
            <button id="calcRoiBtn">Plan Buy vs Burst ROI</button>
            <input id="toolCheckName" type="text" value="deploy_production" style="width:170px;" />
            <button id="evalToolBtn" class="secondary">Test Tool Guardrail</button>
            <button id="exportDrBtn" class="secondary">Export Signed DR</button>
          </div>
          <div id="finopsVisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw Governance JSON</summary>
            <div class="logbox" id="v32GovLog">Calculate 3-year Buy-vs-Burst ROI, test AI agent tool-call guardrails, or export an HMAC-signed tenant DR bundle.</div>
          </details>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Credit Ledger Entries (Append-Only)</h3>
            <span class="mono" id="entriesCount">0 items</span>
          </div>
          <table>
            <thead><tr><th>Kind</th><th>Amount (µC)</th><th>Created</th><th>Reference</th><th>Reason</th></tr></thead>
            <tbody id="entriesBody"><tr><td colspan="5" style="color:var(--muted);">No ledger entries loaded.</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 8A: USERS, TEAMS & GUARDRAILS HUB (v4.10.0) ==================== -->
      <div class="page-view" id="page-users">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_users_title">Users, Teams &amp; Guardrails</h2>
            <div class="page-sub" data-i18n="sub_users">Simple 3-layer governance: assign each user a Role, Team (monthly budget), Cluster Access &amp; reusable OpenRouter-style Guardrail.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button id="refreshUsersBtn" class="secondary">↻ Refresh</button>
            <button id="bootstrapTeamBtn" class="secondary">1-Click Team Bootstrap</button>
            <button id="openCreateUserModalBtn" data-i18n="btn_create_user">+ Create User</button>
          </div>
        </div>

        <div class="topo-view-tabs" id="utgTabs" style="margin-bottom:14px;">
          <button type="button" class="topo-view-btn active" data-utg="users">Users &amp; Roles</button>
          <button type="button" class="topo-view-btn" data-utg="teams">Teams &amp; Budgets</button>
          <button type="button" class="topo-view-btn" data-utg="guardrails">Guardrails (OpenRouter Style)</button>
        </div>

        <div id="userWelcomeInviteCard" class="visual-area" style="margin-bottom:12px;"></div>

        <!-- TAB 1: USERS -->
        <div id="utgView-users">
          <section class="panel" id="v41UserManagement">
            <div class="panel-head">
              <div>
                <h3>User Accounts &amp; Assigned Guardrails</h3>
                <div class="panel-desc">Click "+ Create User" to invite a teammate via modal, or "Edit" on any row to update role, team, guardrail, or personal budget.</div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;">
                <input id="userSearchInput" type="text" placeholder="Filter users by name, role, team…" style="width:210px;padding:5px 9px;font-size:12px;" />
                <span class="mono" id="usersCount">0 users</span>
              </div>
            </div>
            <table>
              <thead><tr><th>User</th><th>Role</th><th>Team</th><th>Clusters</th><th>Guardrail</th><th>Budget Cap</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody id="usersBody"><tr><td colspan="8" style="color:var(--muted);">Sign in as an admin to manage users, teams &amp; guardrails.</td></tr></tbody>
            </table>
          </section>
        </div>

        <!-- TAB 2: TEAMS & BUDGETS -->
        <div id="utgView-teams" style="display:none;">
          <section class="panel">
            <div class="panel-head">
              <div>
                <h3>Teams &amp; Monthly Budget Caps</h3>
                <div class="panel-desc">Group users into teams with a shared monthly credit ceiling (Block 402 or Downgrade to Spot) and default Guardrail.</div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;">
                <span class="mono" id="teamsGovCount">0 teams</span>
                <button type="button" id="openTeamModalBtn">+ Create / Edit Team</button>
              </div>
            </div>
            <table>
              <thead><tr><th>Team</th><th>Members</th><th>Default Guardrail</th><th>Monthly Budget / Spend</th><th>Exceed Policy</th><th>Actions</th></tr></thead>
              <tbody id="teamsGovBody"><tr><td colspan="6" style="color:var(--muted);">No teams configured yet. Click "+ Create / Edit Team" to set team budgets.</td></tr></tbody>
            </table>
          </section>

          <!-- Hard Multi-Tenancy K8s Isolation Provisioner (v4.36.0) -->
          <section class="panel" id="teamIsoPanel" data-admin-only="1">
            <div class="panel-head">
              <div>
                <h3>Hard Multi-Tenancy K8s Isolation (Namespace · NetworkPolicy · ResourceQuota)</h3>
                <div class="panel-desc">Generate a 4-object Kubernetes isolation bundle blocking cross-team Pod traffic while preserving intra-team NCCL and enforcing hard GPU/CPU/storage quotas.</div>
              </div>
              <button type="button" id="provisionTeamIsoBtn">Generate Isolation Bundle</button>
            </div>
            <div class="row-form" style="flex-wrap:wrap;">
              <input id="isoTeamIdInput" type="text" placeholder="Team ID (e.g. keti-nlp)" style="width:170px;" />
              <input id="isoMaxGpusInput" type="number" value="8" min="0" style="width:82px;" title="Max GPUs" />
              <input id="isoMaxCpuInput" type="number" value="64" min="1" style="width:82px;" title="Max CPU Cores" />
              <input id="isoMaxStorageInput" type="number" value="2000" min="1" style="width:96px;" title="Max Storage GiB" />
              <select id="isoPssSelect" style="width:140px;">
                <option value="baseline">PSS: baseline</option>
                <option value="restricted">PSS: restricted</option>
              </select>
            </div>
            <div class="logbox" id="isoManifestOut" style="display:none;max-height:220px;overflow:auto;"></div>
          </section>
        </div>

        <!-- TAB 3: GUARDRAILS (OPENROUTER STYLE) -->
        <div id="utgView-guardrails" style="display:none;">
          <section class="panel">
            <div class="panel-head">
              <div>
                <h3>Reusable Guardrail Profiles (OpenRouter Style)</h3>
                <div class="panel-desc">Define once, attach to any Team or User — automatically enforced across Smart GPU Allocator, Scheduler Queue, and Remote MCP API keys.</div>
              </div>
              <div style="display:flex;gap:8px;align-items:center;">
                <span class="mono" id="guardrailsCount">3 presets</span>
                <button type="button" id="openGuardrailModalBtn">+ New Guardrail</button>
              </div>
            </div>
            <div id="guardrailsCardsGrid" class="disk-grid"></div>
          </section>
        </div>
      </div>

      <!-- ==================== PAGE 8B: IAM, API KEYS & SECURITY AUDIT ==================== -->
      <div class="page-view" id="page-iam">
        <div class="page-header">
          <div>
            <h2>Hybrid IAM Policies, API Keys &amp; Security Audit</h2>
            <div class="page-sub">Simulate AWS-style IAM policies, issue scoped API keys (gp_sk_…), manage access leases &amp; verify SIEM audit hash chains.</div>
          </div>
          <button data-jump="users" class="secondary">Users &amp; Directory →</button>
        </div>

        <!-- Hybrid IAM Policy Simulator & Preset Roles -->
        <section class="panel">
          <div class="panel-head">
            <h3>Hybrid IAM Roles &amp; Live Permission Simulator</h3>
            <span class="badge">7 Preset Roles + AWS-Style Policies</span>
          </div>
          <div class="row-form">
            <input id="iamPrincipal" type="text" value="user:alice" style="width:145px;" />
            <select id="iamRole">
              <option value="researcher">researcher</option>
              <option value="senior_researcher">senior_researcher</option>
              <option value="team_lead">team_lead</option>
              <option value="inference_app_dev">inference_app_dev</option>
              <option value="cluster_ops_admin">cluster_ops_admin</option>
              <option value="finops_auditor">finops_auditor</option>
              <option value="platform_super_admin">platform_super_admin</option>
            </select>
            <input id="iamAction" type="text" value="jobs:submit" style="width:145px;" />
            <button id="evalIamBtn">Evaluate IAM Policy</button>
            <button id="loadIamRolesBtn" class="secondary">List 7 Preset Roles</button>
          </div>
          <div id="iamVisualArea" class="visual-area"></div>
          <details class="raw-json">
            <summary>Raw IAM Evaluation JSON</summary>
            <div class="logbox" id="iamSimLog">Dry-run evaluate Explicit Deny &gt; Allow &gt; Default Deny rules for any principal and action.</div>
          </details>
        </section>

        <!-- Scoped API Keys -->
        <section class="panel">
          <div class="panel-head">
            <h3>Scoped API Keys (gp_sk_…)</h3>
            <span class="mono" id="keysCount">0 keys</span>
          </div>
          <div class="row-form">
            <input id="apiKeyName" type="text" value="ci-inference-key" placeholder="Key name" style="width:170px;" />
            <select id="apiKeyScope">
              <option value="inference:only">inference:only</option>
              <option value="workloads:submit">workloads:submit</option>
              <option value="workspaces:launch">workspaces:launch</option>
              <option value="monitoring:read">monitoring:read</option>
              <option value="billing:read">billing:read</option>
              <option value="ops:admin">ops:admin</option>
              <option value="*">* (Full Tenant)</option>
            </select>
            <button id="createKeyBtn">Create Scoped Key</button>
            <span class="mono" style="color:var(--ok);" id="newKeyOut"></span>
            <button type="button" id="copyKeyBtn" class="secondary" style="display:none;padding:4px 9px;font-size:12px;">Copy Key</button>
          </div>
          <table>
            <thead><tr><th>Name</th><th>Prefix</th><th>Scopes</th><th>Expires</th><th>Status</th><th>Action</th></tr></thead>
            <tbody id="keysBody"><tr><td colspan="6" style="color:var(--muted);">No scoped API keys loaded.</td></tr></tbody>
          </table>
        </section>

        <!-- Access Leases & Serving Deployments -->
        <div class="split-2">
          <section class="panel">
            <div class="panel-head">
              <h3>Short-Lived Access Leases</h3>
              <span class="mono" id="leasesCount">0 items</span>
            </div>
            <div class="row-form">
              <button id="requestLeaseBtn" class="secondary">Request Lease</button>
            </div>
            <table>
              <thead><tr><th>Lease ID</th><th>Profile</th><th>State</th><th>Expires</th><th>Actions</th></tr></thead>
              <tbody id="leasesBody"><tr><td colspan="5" style="color:var(--muted);">No access leases found.</td></tr></tbody>
            </table>
          </section>

          <section class="panel">
            <div class="panel-head">
              <h3>Serving Deployments</h3>
              <span class="mono" id="depsCount">0 items</span>
            </div>
            <table>
              <thead><tr><th>Deployment ID</th><th>State</th><th>Replicas / GPUs</th><th>Created</th></tr></thead>
              <tbody id="depsBody"><tr><td colspan="4" style="color:var(--muted);">No serving deployments.</td></tr></tbody>
            </table>
          </section>
        </div>

        <!-- Tamper-Evident Audit Chain -->
        <section class="panel">
          <div class="panel-head">
            <h3>Tamper-Evident SIEM Audit Chain (/api/v1/audit/export)</h3>
            <span class="mono" id="auditHeadText">Operator only</span>
          </div>
          <div class="row-form">
            <button id="loadAuditBtn" class="secondary">Verify &amp; Load Audit Chain</button>
            <span class="mono" style="color:var(--muted);" id="auditCountText">-</span>
          </div>
          <table>
            <thead><tr><th>Action</th><th>Actor</th><th>Target</th><th>Created At</th><th>Event SHA-256</th></tr></thead>
            <tbody id="auditBody"><tr><td colspan="5" style="color:var(--muted);">Click "Verify &amp; Load Audit Chain" with an operator token.</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 8C: CLUSTERS & KUBECONFIG MANAGEMENT (v4.8.0) ==================== -->
      <div class="page-view" id="page-clusters">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_clusters_title">Kubernetes Clusters &amp; Kubeconfig Registration</h2>
            <div class="page-sub">Upload or paste a kubeconfig YAML/JSON to connect external or additional Kubernetes GPU clusters. Credentials are encrypted at rest (HKDF + HMAC-SHA256) and never re-exposed.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button id="refreshClustersBtn" class="secondary">↻ Refresh Clusters</button>
            <button data-jump="users" class="secondary">Next: Create Users →</button>
          </div>
        </div>

        <section class="panel" id="kubeconfigRegisterPanel">
          <div class="panel-head">
            <div>
              <h3>Register Cluster via Kubeconfig</h3>
              <div class="panel-desc">Supports standard kubectl, RKE2, k3s, kubeadm, EKS, GKE, and AKS kubeconfig files (client-cert or bearer-token).</div>
            </div>
            <span class="badge ok">Encrypted at Rest</span>
          </div>
          <div class="row-form">
            <input id="clusterNameInput" type="text" placeholder="Cluster Display Name (e.g. prod-h100-seoul)" style="width:240px;" />
            <input id="clusterContextInput" type="text" placeholder="Context (blank = current-context)" style="width:220px;" />
            <input id="clusterDescInput" type="text" placeholder="Description / Rack / Location (optional)" style="flex:1;min-width:180px;" />
          </div>
          <div class="row-form" style="align-items:center;">
            <label style="font-size:12px;font-weight:600;color:var(--muted);">Upload kubeconfig file:</label>
            <input id="kubeconfigFileInput" type="file" accept=".yaml,.yml,.conf,.kubeconfig,.json,.txt" style="max-width:280px;" />
            <label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;cursor:pointer;"><input id="clusterVerifyChk" type="checkbox" checked /> Verify live K8s API on save</label>
            <label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;cursor:pointer;"><input id="clusterDefaultChk" type="checkbox" /> Set as default</label>
          </div>
          <div class="row-form" style="align-items:center;">
            <input id="clusterServerOverrideInput" type="text" placeholder="API Server URL Override (auto-detected from kubeconfig; edit for router port-forwarding e.g. https://<router-ip>:16443)" style="flex:1;min-width:280px;font-family:ui-monospace,monospace;font-size:12px;" />
            <label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;cursor:pointer;white-space:nowrap;" title="Use when router port-forwarding or NAT IP is not listed in K8s API certificate SAN"><input id="clusterInsecureTlsChk" type="checkbox" /> Skip TLS Verify (NAT / Port-Forward)</label>
          </div>
          <div class="field" style="margin-bottom:10px;">
            <label>Kubeconfig YAML / JSON Content</label>
            <textarea id="kubeconfigInput" rows="7" placeholder="apiVersion: v1&#10;kind: Config&#10;clusters:&#10;- name: my-gpu-cluster&#10;  cluster:&#10;    server: https://10.0.0.10:6443&#10;    certificate-authority-data: ...&#10;contexts: ...&#10;users: ..." style="width:100%;font-family:ui-monospace,monospace;font-size:11.5px;padding:10px;border-radius:9px;border:1px solid var(--border);background:var(--bg);color:var(--text);"></textarea>
          </div>
          <div class="row-form" style="margin-bottom:8px;">
            <button id="testKubeconfigBtn" class="secondary">Test Connection First</button>
            <button id="registerClusterBtn">+ Register Cluster</button>
          </div>
          <div id="clusterTestResult" class="visual-area"></div>
        </section>

        <!-- Kubeconfig X.509 Client Certificate Expiry Monitor (v4.35.0) -->
        <section class="panel" id="certExpiryPanel">
          <div class="panel-head">
            <div>
              <h3>Kubeconfig Client Certificate Expiry Monitor</h3>
              <div class="panel-desc">Inspects X.509 client-certificate-data inside stored cluster kubeconfigs and alerts on D-30 (Warning) / D-7 (Critical).</div>
            </div>
            <button type="button" class="secondary" id="refreshCertExpiryBtn" style="padding:4px 9px;font-size:12px;">Check Certificates</button>
          </div>
          <div id="certExpiryStrip" style="display:flex;flex-wrap:wrap;gap:8px;font-size:12px;color:var(--muted);">Checking registered cluster certificates…</div>
        </section>

        <section class="panel">
          <div class="panel-head">
            <h3>Registered Kubernetes Clusters</h3>
            <span class="mono" id="clustersCount">1 cluster</span>
          </div>
          <table>
            <thead><tr><th>Cluster</th><th>API Server / Context</th><th>Auth</th><th>K8s / Nodes / GPUs</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody id="clustersTableBody"><tr><td colspan="6" style="color:var(--muted);">Loading registered clusters…</td></tr></tbody>
          </table>
        </section>
      </div>

      <!-- ==================== PAGE 9: CONNECT AI AGENT (MCP URL, KEY & CLI) (v4.8.0) ==================== -->
      <div class="page-view" id="page-connect">
        <div class="page-header">
          <div>
            <h2 data-i18n="hdr_connect_title">Connect AI Agent — Remote MCP URL, Personal API Key &amp; CLI</h2>
            <div class="page-sub" data-i18n="sub_connect">Generate a personal role-scoped API key (self-service for every user) and copy/download ready-to-paste MCP config for Antigravity, Cursor, Claude Desktop, Gemini CLI, or gpuctl.</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button id="testLiveMcpBtn" class="secondary">▶ Test Live POST /mcp</button>
            <button data-jump="compute">Smart GPU Allocator →</button>
          </div>
        </div>

        <section class="panel" id="mcpKeySection">
          <div class="panel-head">
            <div>
              <h3 data-i18n="hdr_mcp_step1">Step 1 — Generate Your Personal AI Agent API Key</h3>
              <div class="panel-desc" id="mcpUserRoleSummary">Every logged-in user can issue personal keys strictly within their own role permissions (zero privilege escalation).</div>
            </div>
            <span class="badge ok" id="mcpAuthRoleBadge">Self-Service</span>
          </div>
          <div class="row-form">
            <input id="mcpKeyName" type="text" value="my-ai-agent-mcp" placeholder="Key label (e.g. cursor-agent)" style="width:200px;" />
            <select id="mcpKeyScopeSelect" style="min-width:260px;">
              <option value="__role_all__">All Scopes Allowed by My Role (Recommended)</option>
              <option value="inference:only">Inference Only (LLM Gateway)</option>
              <option value="monitoring:read">Read-Only Cluster Monitoring</option>
            </select>
            <input id="mcpKeyTtlDays" type="number" value="90" min="1" max="365" style="width:88px;" title="TTL (days)" />
            <button id="createMcpKeyBtn" data-i18n="btn_gen_mcp_key">Generate Agent API Key</button>
          </div>
          <div id="mcpIssuedKeyBanner" class="visual-area"></div>
        </section>

        <section class="panel" id="mcpConfigSection">
          <div class="panel-head">
            <div>
              <h3 data-i18n="hdr_mcp_step2">Step 2 — Copy or Download AI Agent MCP Configuration</h3>
              <div class="panel-desc">Remote Streamable HTTP MCP works out-of-the-box with URL + Bearer API Key (no local CLI install required).</div>
            </div>
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
              <span class="mono" style="font-size:12px;color:var(--accent);" id="mcpRemoteUrlText">/mcp</span>
              <button type="button" id="copyMcpUrlBtn" class="secondary" style="padding:4px 9px;font-size:11.5px;">Copy MCP URL</button>
            </div>
          </div>

          <div class="topo-view-tabs" id="mcpClientTabs" style="margin-bottom:10px;">
            <button type="button" class="topo-view-btn active" data-mcpclient="cursor">Antigravity / Cursor / Windsurf</button>
            <button type="button" class="topo-view-btn" data-mcpclient="claude">Claude Desktop (Remote)</button>
            <button type="button" class="topo-view-btn" data-mcpclient="gemini">Gemini CLI / Claude Code</button>
            <button type="button" class="topo-view-btn" data-mcpclient="stdio">Local gpuctl (stdio)</button>
            <button type="button" class="topo-view-btn" data-mcpclient="curl">cURL / Python SDK</button>
          </div>

          <pre id="mcpConfigCode" class="log-viewer-pre" style="min-height:175px;max-height:290px;"></pre>
          <div class="row-form" style="margin-top:10px;margin-bottom:0;">
            <button type="button" id="copyMcpConfigBtn">Copy Config</button>
            <button type="button" id="downloadMcpConfigBtn" class="secondary">⬇ Download mcp_config.json</button>
            <span class="mono" style="font-size:11.5px;color:var(--muted);" id="mcpLiveTestMsg">Click "Test Live POST /mcp" above to verify JSON-RPC 2.0 handshake</span>
          </div>
        </section>

        <section class="panel" id="myMcpKeysSection">
          <div class="panel-head">
            <div>
              <h3 data-i18n="hdr_my_keys">My Active Personal API Keys</h3>
              <div class="panel-desc">Shows your active personal agent keys (revoked keys &amp; internal browser sessions are hidden by default).</div>
            </div>
            <div style="display:flex;gap:10px;align-items:center;">
              <label style="display:inline-flex;align-items:center;gap:5px;font-size:11.5px;color:var(--muted);cursor:pointer;margin:0;">
                <input type="checkbox" id="showAllMcpKeysChk" /> Show revoked / sessions
              </label>
              <button type="button" id="refreshMyKeysBtn" class="secondary" style="padding:3px 9px;font-size:11.5px;">↻ Refresh</button>
            </div>
          </div>
          <table>
            <thead><tr><th>Name</th><th>Prefix</th><th>Scopes</th><th>Expires</th><th>Status</th><th>Action</th></tr></thead>
            <tbody id="myMcpKeysBody"><tr><td colspan="6" style="color:var(--muted);">Sign in to view and manage your personal AI Agent API keys.</td></tr></tbody>
          </table>
        </section>

        <section class="panel">
          <div class="panel-head">
            <div>
              <h3>Step 3 — Available MCP Tools &amp; Autonomous Agent Workflow</h3>
              <div class="panel-desc">Every tool includes rich workflow descriptions so AI agents discover clusters, check storage, match/allocate GPUs, read pod logs, and release claims autonomously.</div>
            </div>
            <span class="mono" id="mcpToolsCount">0 tools</span>
          </div>
          <div class="row-form">
            <input id="mcpToolSearch" type="text" placeholder="Search MCP tools (e.g. allocate, topology, storage, logs, calendar)…" style="flex:1;min-width:220px;" />
          </div>
          <table>
            <thead><tr><th>MCP Tool Name</th><th>Agent Description &amp; Recommended Workflow</th></tr></thead>
            <tbody id="mcpToolsTableBody"><tr><td colspan="2" style="color:var(--muted);">Loading MCP tool catalog from /mcp/info…</td></tr></tbody>
          </table>
        </section>
      </div>

    </div>
  </main>

  <!-- Right Collapsible Utility Sidebar (Copilot Chat + Live Feed + JSON Inspector) -->
  <aside class="right-sidebar" id="rightSidebar">
    <div class="right-tabs">
      <button class="rtab active" data-rtab="copilot">Copilot</button>
      <button class="rtab" data-rtab="feed">Live Feed</button>
      <button class="rtab" data-rtab="inspector">Inspector</button>
    </div>

    <div class="right-pane active" id="rtab-copilot">
      <div class="chat-feed" id="copilotChatFeed">
        <div class="chat-msg bot">
          <strong>Air-Gapped GPU Copilot</strong><br/>
          Ask in Korean or English — e.g. <em>"Qwen 14B LoRA 학습할 가장 적절한 GPU 할당해줘"</em>, <em>"좀비 GPU 찾아줘"</em>, or <em>"H100 4장 8시간 비용"</em>.
        </div>
      </div>
      <div class="chat-input-bar">
        <input id="rightCopilotInput" type="text" placeholder="Ask Copilot (KO/EN)…" style="flex:1;" />
        <button id="rightCopilotSendBtn">Send</button>
      </div>
    </div>

    <div class="right-pane" id="rtab-feed">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-size:13px;">Live Event Stream (SSE)</strong>
        <span class="mono" id="sseCount">0 events</span>
      </div>
      <div class="logbox" id="sseLog" style="flex:1;max-height:none;">Click "Live SSE" on Overview after connecting to stream live cluster KPI snapshots without polling.</div>
    </div>

    <div class="right-pane" id="rtab-inspector">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span class="mono" id="inspectorMeta">Last API Response</span>
        <button id="copyInspectorBtn" class="secondary" style="padding:4px 8px;font-size:11px;">Copy JSON</button>
      </div>
      <div class="logbox" id="inspectorBody" style="flex:1;max-height:none;">Run any action in the console to inspect its structured JSON response here.</div>
    </div>
  </aside>

</div>

<!-- Create User Modal (v4.10.0) -->
<div class="modal-overlay" id="createUserModal">
  <div class="modal-card" style="width:min(540px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div class="brand"><div class="brand-mark">+</div><span>Create New User &amp; Assign Guardrail</span></div>
      <button id="closeCreateUserModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Username *</label><input id="newUserUsername" type="text" placeholder="e.g. alice" /></div>
      <div class="field"><label>Display Name</label><input id="newUserDisplayName" type="text" placeholder="Alice Kim" /></div>
    </div>
    <div class="field"><label>Email</label><input id="newUserEmail" type="email" placeholder="alice@org.internal" /></div>
    <div class="field">
      <label>Temporary Password (>= 8 chars) *</label>
      <div style="display:flex;gap:6px;">
        <div class="pw-wrap" style="flex:1;"><input id="newUserPassword" type="password" placeholder="Temporary password" /><button type="button" class="pw-eye" data-toggle-pw="newUserPassword" title="Show/Hide"></button></div>
        <button type="button" id="genUserPwBtn" class="secondary">Gen PW</button>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field">
        <label>Role (Permissions)</label>
        <select id="newUserRole">
          <option value="Researcher">Researcher</option>
          <option value="SeniorResearcher">SeniorResearcher</option>
          <option value="TeamLead">TeamLead</option>
          <option value="InferenceAppDev">InferenceAppDev</option>
          <option value="FinOpsAuditor">FinOpsAuditor</option>
          <option value="ClusterOpsAdmin">ClusterOpsAdmin</option>
          <option value="PlatformSuperAdmin">PlatformSuperAdmin</option>
        </select>
      </div>
      <div class="field">
        <label>Team</label>
        <input id="newUserTeam" type="text" value="nlp-core" list="knownTeamsDatalist" placeholder="Team ID (e.g. nlp-core)" />
        <datalist id="knownTeamsDatalist"><option value="nlp-core"></option><option value="vision-lab"></option><option value="default"></option></datalist>
      </div>
    </div>
    <div id="createUserRolePreview" style="padding:7px 10px;border-radius:7px;background:var(--bg);border:1px solid var(--border);font-size:11.5px;color:var(--muted);margin-bottom:10px;"></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field">
        <label>Guardrail Profile</label>
        <select id="newUserGuardrail">
          <option value="">Inherit from Team Default</option>
          <option value="gr-standard-researcher">Standard Researcher</option>
          <option value="gr-intern-sandbox">Intern / Sandbox (Strict)</option>
          <option value="gr-heavy-training">Heavy Training / Team Lead</option>
        </select>
      </div>
      <div class="field">
        <label>Personal Budget Override (µC, 0=Team)</label>
        <input id="newUserBudget" type="number" value="0" min="0" step="10000" />
      </div>
    </div>
    <div class="field">
      <label>Multi-Cluster Access &amp; Per-Cluster Role (blank = All Clusters / Inherit Guardrail)</label>
      <div id="createUserClustersBox" class="cluster-perm-box"></div>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:8px;">
      <button type="button" id="cancelCreateUserBtn" class="secondary">Cancel</button>
      <button type="button" id="createUserBtn">+ Create User &amp; Generate Invite</button>
    </div>
  </div>
</div>

<!-- Edit Cluster Modal (v4.16.0 — Preserve cluster_id & RBAC while editing API URL / TLS / Name) -->
<div class="modal-overlay" id="editClusterModal">
  <div class="modal-card" style="width:min(540px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div class="brand"><div class="brand-mark"></div><span id="editClusterModalTitle">Edit Cluster Connection</span></div>
      <button id="closeEditClusterModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <input type="hidden" id="editClusterId" />
    <div style="font-size:12px;color:var(--muted);margin-bottom:10px;">Update API Server URL (e.g. router port-forwarding), TLS verification, or display name in-place without changing the Cluster ID or breaking User/Team RBAC mappings.</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Display Name *</label><input id="editClusterName" type="text" placeholder="Cluster name" /></div>
      <div class="field"><label>Description</label><input id="editClusterDesc" type="text" placeholder="Optional note / rack / location" /></div>
    </div>
    <div class="field">
      <label>API Server URL (https://host:port) *</label>
      <input id="editClusterServer" type="text" placeholder="https://203.0.113.10:16443" style="font-family:ui-monospace,monospace;font-size:12px;" />
    </div>
    <div class="row-form" style="margin-bottom:10px;">
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px;cursor:pointer;"><input id="editClusterInsecureTls" type="checkbox" /> Skip TLS Verify (NAT / Port-Forwarding SAN mismatch)</label>
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px;cursor:pointer;"><input id="editClusterDefault" type="checkbox" /> Set as Default Cluster</label>
    </div>
    <details style="margin-bottom:12px;border:1px solid var(--border);border-radius:8px;padding:8px 10px;background:var(--bg);">
      <summary style="cursor:pointer;font-size:12px;font-weight:600;color:var(--muted);">Optional: Replace Kubeconfig Credentials (Cert / Token Rotation)</summary>
      <textarea id="editClusterKubeconfig" rows="4" placeholder="Leave blank to keep existing encrypted credentials…" style="width:100%;margin-top:8px;font-family:ui-monospace,monospace;font-size:11px;padding:8px;border-radius:7px;border:1px solid var(--border);background:var(--surface);color:var(--text);"></textarea>
    </details>
    <div id="editClusterProbeBox" class="visual-area" style="margin-bottom:8px;"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;">
      <button type="button" id="cancelEditClusterBtn" class="secondary">Cancel</button>
      <button type="button" id="saveEditClusterBtn">Test &amp; Save Cluster</button>
    </div>
  </div>
</div>

<!-- Edit User Modal (v4.10.0) -->
<div class="modal-overlay" id="editUserModal">
  <div class="modal-card" style="width:min(500px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div class="brand"><div class="brand-mark">✎</div><span id="editUserModalTitle">Edit User</span></div>
      <button id="closeEditUserModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <input type="hidden" id="editUserId" />
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field">
        <label>Role</label>
        <select id="editUserRole">
          <option value="Researcher">Researcher</option>
          <option value="SeniorResearcher">SeniorResearcher</option>
          <option value="TeamLead">TeamLead</option>
          <option value="InferenceAppDev">InferenceAppDev</option>
          <option value="FinOpsAuditor">FinOpsAuditor</option>
          <option value="ClusterOpsAdmin">ClusterOpsAdmin</option>
          <option value="PlatformSuperAdmin">PlatformSuperAdmin</option>
        </select>
      </div>
      <div class="field"><label>Team</label><input id="editUserTeam" type="text" list="knownTeamsDatalist" /></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Guardrail Profile</label><select id="editUserGuardrail"><option value="">Inherit from Team Default</option></select></div>
      <div class="field"><label>Personal Budget (µC, 0=Team)</label><input id="editUserBudget" type="number" value="0" min="0" step="10000" /></div>
    </div>
    <div class="field">
      <label>Account Status</label>
      <select id="editUserStatus"><option value="Active">Active</option><option value="Suspended">Suspended</option></select>
    </div>
    <div class="field">
      <label>Multi-Cluster Access &amp; Per-Cluster Role</label>
      <div id="editUserClustersBox" class="cluster-perm-box"></div>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:10px;">
      <button type="button" id="cancelEditUserBtn" class="secondary">Cancel</button>
      <button type="button" id="saveEditUserBtn">Save Changes</button>
    </div>
  </div>
</div>

<!-- Team & Budget Modal (v4.10.0) -->
<div class="modal-overlay" id="teamModal">
  <div class="modal-card" style="width:min(480px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div class="brand"><div class="brand-mark"></div><span>Create / Configure Team &amp; Budget</span></div>
      <button id="closeTeamModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Team ID (slug) *</label><input id="teamIdInput" type="text" placeholder="e.g. nlp-core" /></div>
      <div class="field"><label>Display Name</label><input id="teamNameInput" type="text" placeholder="NLP Core Research" /></div>
    </div>
    <div class="field"><label>Description</label><input id="teamDescInput" type="text" placeholder="LLM pretraining &amp; fine-tuning team" /></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Monthly Budget Cap (µC, 0=Unlimited)</label><input id="teamBudgetInput" type="number" value="250000" min="0" step="10000" /></div>
      <div class="field"><label>Team Max Concurrent GPUs (0=Unlimited)</label><input id="teamMaxConcurrentGpusInput" type="number" value="0" min="0" max="512" step="1" /></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field">
        <label>When Budget Exceeded</label>
        <select id="teamExceedInput">
          <option value="block">Hard Block (HTTP 402)</option>
          <option value="downgrade_to_spot">Downgrade to Spot (-40%)</option>
          <option value="warn_only">Warn Only</option>
        </select>
      </div>
      <div class="field"><label>Default Team Guardrail</label><select id="teamDefaultGuardrail"></select></div>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:10px;">
      <button type="button" id="cancelTeamModalBtn" class="secondary">Cancel</button>
      <button type="button" id="saveTeamBtn">Save Team</button>
    </div>
  </div>
</div>

<!-- Node Tags & Equipment Policy Modal (v4.34.0) -->
<div class="modal-overlay" id="nodeGovModal">
  <div class="modal-card" style="width:min(520px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <strong style="font-size:15px;">Configure Node Tags &amp; Equipment Log Policy</strong>
      <button id="closeNodeGovModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Cluster ID *</label><input id="ngClusterId" type="text" placeholder="e.g. cls-blackwell6000-e696e3" /></div>
      <div class="field"><label>Node Name *</label><input id="ngNodeName" type="text" placeholder="e.g. workstation2 or dgx-v1" /></div>
    </div>
    <div class="field"><label>Custom Node Tags (comma-separated, lowercase)</label><input id="ngTagsInput" type="text" placeholder="e.g. benchmark, blackwell-lab, itube-tracked" /></div>
    <div style="display:grid;grid-template-columns:1.3fr 1fr 0.8fr;gap:10px;">
      <div class="field"><label>Equipment Name (장비명)</label><input id="ngEquipName" type="text" placeholder="AI 초거대 GPU 서버" /></div>
      <div class="field"><label>Equipment No. (장비번호)</label><input id="ngEquipNumber" type="text" placeholder="NFEC-2026-001" /></div>
      <div class="field">
        <label>Type (장비구분)</label>
        <select id="ngEquipType"><option value="주장비">주장비</option><option value="부장비">부장비</option></select>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:end;">
      <div class="field"><label>Equipment Log Template</label><select id="ngTemplateSelect"></select></div>
      <div class="field">
        <label style="display:flex;align-items:center;gap:7px;cursor:pointer;color:var(--text);">
          <input id="ngRequireLogChk" type="checkbox" style="width:auto;" />
          <span>Require Equipment Log on Use</span>
        </label>
        <label style="display:flex;align-items:center;gap:7px;cursor:pointer;color:var(--muted);margin-top:4px;">
          <input id="ngSyncK8sChk" type="checkbox" style="width:auto;" />
          <span>Sync Tags to K8s Node Labels</span>
        </label>
      </div>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:12px;">
      <button type="button" id="cancelNodeGovModalBtn" class="secondary">Cancel</button>
      <button type="button" id="saveNodeGovBtn">Save Node Policy</button>
    </div>
  </div>
</div>

<!-- Equipment Usage Log Submission Modal (v4.34.0 — i-Tube 22-Column & Custom Templates) -->
<div class="modal-overlay" id="equipLogModal">
  <div class="modal-card" style="width:min(660px,96vw);max-height:88vh;overflow-y:auto;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <strong style="font-size:15px;">Submit Equipment Usage Log (장비일지 작성)</strong>
      <button id="closeEquipLogModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
      <div class="field"><label>Template *</label><select id="elTemplateSelect"></select></div>
      <div class="field"><label>Node / Equipment</label><input id="elNodeInput" type="text" placeholder="e.g. dgx-v1" /></div>
      <div class="field">
        <label>Status</label>
        <select id="elStatusSelect"><option value="Completed">Completed (완료)</option><option value="InProgress">InProgress (사용 중)</option></select>
      </div>
    </div>
    <div id="elDynamicFields" style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:6px;"></div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px;">
      <button type="button" id="cancelEquipLogModalBtn" class="secondary">Cancel</button>
      <button type="button" id="submitEquipLogBtn">Submit Equipment Log</button>
    </div>
  </div>
</div>

<!-- Zero-SSH Managed Volume File Browser Modal (v4.35.0) -->
<div class="modal-overlay" id="volFilesModal">
  <div class="modal-card" style="width:min(680px,96vw);max-height:88vh;overflow-y:auto;">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <strong style="font-size:15px;" id="volFilesModalTitle">Volume File Browser</strong>
      <button id="closeVolFilesModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <input type="hidden" id="volFilesCurrentId" />
    <div class="row-form" style="margin-bottom:10px;">
      <input id="volFilePathInput" type="text" placeholder="Relative path (e.g. configs/train.yaml or train.py)" style="flex:1;" />
      <button type="button" id="uploadVolFileBtn">Upload / Save File</button>
      <button type="button" class="secondary" id="genVolPresignedBtn">Presigned S3 / Gateway</button>
    </div>
    <div class="mono" id="volPresignedOut" style="display:none;font-size:11px;color:var(--ok);margin-bottom:8px;word-break:break-all;"></div>
    <div class="field" style="margin-bottom:10px;">
      <label>File Content (UTF-8 Script / YAML / JSON)</label>
      <textarea id="volFileContentInput" rows="5" placeholder="# Paste training script, config YAML, or dataset list..." style="width:100%;font-family:ui-monospace,monospace;font-size:12px;"></textarea>
    </div>
    <table>
      <thead><tr><th>Path</th><th>Size</th><th>Updated</th><th>Actions</th></tr></thead>
      <tbody id="volFilesTableBody"><tr><td colspan="4" style="color:var(--muted);">No files uploaded to this volume yet.</td></tr></tbody>
    </table>
  </div>
</div>

<!-- Register Research Grant Modal (v4.35.0) -->
<div class="modal-overlay" id="grantModal">
  <div class="modal-card" style="width:min(540px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <strong style="font-size:15px;">Register Research Grant / Project (과제 등록)</strong>
      <button id="closeGrantModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Grant Code (과제번호) *</label><input id="grCodeInput" type="text" placeholder="e.g. IITP-2026-001" /></div>
      <div class="field"><label>Funding Agency (지원기관)</label><input id="grAgencyInput" type="text" value="IITP" placeholder="IITP / NRF / MSIT" /></div>
    </div>
    <div class="field"><label>Project Title (과제명) *</label><input id="grTitleInput" type="text" placeholder="e.g. Sovereign Multimodal LLM Training" /></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>PI Name (과제책임자)</label><input id="grPiInput" type="text" placeholder="e.g. Dr. Kim" /></div>
      <div class="field"><label>GPU-Hours Quota</label><input id="grGpuQuotaInput" type="number" value="500" min="0" /></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
      <div class="field"><label>Budget (uC)</label><input id="grBudgetInput" type="number" value="5000000" min="0" /></div>
      <div class="field"><label>Start Date</label><input id="grStartInput" type="date" /></div>
      <div class="field"><label>End Date</label><input id="grEndInput" type="date" /></div>
    </div>
    <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:12px;">
      <button type="button" id="cancelGrantModalBtn" class="secondary">Cancel</button>
      <button type="button" id="saveGrantModalBtn">Register Grant</button>
    </div>
  </div>
</div>

<!-- OpenRouter-Style Guardrail Modal (v4.10.0) -->
<div class="modal-overlay" id="guardrailModal">
  <div class="modal-card" style="width:min(540px,95vw);">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div class="brand"><div class="brand-mark"></div><span id="guardrailModalTitle">Create Guardrail Profile</span></div>
      <button id="closeGuardrailModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <input type="hidden" id="grEditId" />
    <div style="display:grid;grid-template-columns:2fr 1fr;gap:10px;">
      <div class="field"><label>Guardrail Name *</label><input id="grNameInput" type="text" placeholder="e.g. Intern TITAN-RTX Only" /></div>
      <div class="field"><label>Badge</label><input id="grBadgeInput" type="text" value="Custom" /></div>
    </div>
    <div class="field"><label>Description</label><input id="grDescInput" type="text" placeholder="Limits interns to 1 GPU, 4h max, blocks k8s ops" /></div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
      <div class="field"><label>Max GPUs / Job</label><input id="grMaxGpusJob" type="number" value="1" min="1" max="64" /></div>
      <div class="field"><label>Max Concurrent GPUs</label><input id="grMaxConcurrent" type="number" value="2" min="1" max="128" /></div>
      <div class="field"><label>Max Duration (hrs)</label><input id="grMaxHours" type="number" value="12" min="1" max="720" /></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="field"><label>Monthly Budget (µC)</label><input id="grMonthlyBudget" type="number" value="100000" min="0" step="10000" /></div>
      <div class="field"><label>Allowed SKUs (comma, blank=Any)</label><input id="grAllowedSkus" type="text" placeholder="NVIDIA-GB10, NVIDIA-TITAN-RTX" /></div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
      <div class="field"><label>User Persistent GiB (0=∞)</label><input id="grMaxPersistStorage" type="number" value="0" min="0" step="50" /></div>
      <div class="field"><label>Team Persistent GiB (0=∞)</label><input id="grMaxTeamPersistStorage" type="number" value="0" min="0" step="100" /></div>
      <div class="field"><label>Ephemeral GiB / Job (0=∞)</label><input id="grMaxEphemeralStorage" type="number" value="0" min="0" step="10" /></div>
    </div>
    <div class="field">
      <label>Allowed Clusters (leave all unchecked = Any Cluster)</label>
      <div id="grAllowedClustersBox" class="cluster-perm-box"></div>
    </div>
    <div class="field">
      <label>Blocked MCP / High-Risk Tools (comma-separated)</label>
      <input id="grBlockedTools" type="text" value="gpu_k8s_apply_manifest, gpu_reap_idle_gpus, gpu_bootstrap_team" />
    </div>
    <label style="display:inline-flex;align-items:center;gap:6px;font-size:12px;margin-bottom:10px;cursor:pointer;">
      <input id="grAllowUrgent" type="checkbox" /> Allow Urgent Priority / Queue Expedite
    </label>
    <div style="display:flex;gap:8px;justify-content:flex-end;">
      <button type="button" id="cancelGuardrailModalBtn" class="secondary">Cancel</button>
      <button type="button" id="saveGuardrailBtn">Save Guardrail</button>
    </div>
  </div>
</div>

<!-- My Account, Role Scopes & Self-Service Password Change Modal (v4.9.0) -->
<div class="modal-overlay" id="accountModal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <div class="brand"><div class="brand-mark"></div><span>My Account &amp; Security</span></div>
      <button id="closeAccountModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div id="accountProfileSummary" style="padding:10px 12px;border-radius:9px;background:var(--bg);border:1px solid var(--border);margin-bottom:12px;font-size:12.5px;">
      Sign in to inspect your account, role, and permitted scopes.
    </div>
    <div id="accountChangePwForm">
      <strong style="font-size:13px;display:block;margin-bottom:8px;">Change My Password</strong>
      <div class="field"><label>Current Password</label><div class="pw-wrap"><input id="chgCurPw" type="password" placeholder="Current password" autocomplete="current-password" /><button type="button" class="pw-eye" data-toggle-pw="chgCurPw" title="Show/Hide"></button></div></div>
      <div class="field"><label>New Password (min 8 chars)</label><div class="pw-wrap"><input id="chgNewPw" type="password" placeholder="New password" autocomplete="new-password" /><button type="button" class="pw-eye" data-toggle-pw="chgNewPw" title="Show/Hide"></button></div></div>
      <div class="field"><label>Confirm New Password</label><div class="pw-wrap"><input id="chgConfirmPw" type="password" placeholder="Re-enter new password" autocomplete="new-password" /><button type="button" class="pw-eye" data-toggle-pw="chgConfirmPw" title="Show/Hide"></button></div></div>
      <div style="display:flex;gap:8px;align-items:center;">
        <button type="button" id="changePwSubmitBtn" style="flex:1;">Update Password</button>
        <button type="button" id="accountJumpMcpBtn" class="secondary">My MCP Keys</button>
      </div>
      <div id="changePwMsg" class="mono" style="font-size:11.5px;margin-top:8px;"></div>
    </div>
  </div>
</div>

<!-- Zero-SSH Read-Only Pod Log Viewer Modal (v4.7.0) -->
<div class="modal-overlay" id="podLogModal">
  <div class="modal-card wide">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;">
      <div>
        <strong id="podLogTitle" style="font-size:15px;">Pod Logs</strong>
        <div class="mono" id="podLogMeta" style="font-size:11.5px;color:var(--muted);">Read-only Kubernetes pod log stream</div>
      </div>
      <button id="closePodLogBtn" class="ghost" title="Close">✕</button>
    </div>
    <div class="row-form" style="margin-bottom:10px;">
      <select id="podLogTail" style="width:120px;">
        <option value="50">Last 50 lines</option>
        <option value="120" selected>Last 120 lines</option>
        <option value="300">Last 300 lines</option>
        <option value="500">Last 500 lines</option>
      </select>
      <input id="podLogSearch" type="text" placeholder="Filter log lines (error, warn, timeout…)" style="flex:1;min-width:180px;" />
      <button id="refreshPodLogBtn" class="secondary">↻ Refresh</button>
      <button id="copyPodLogBtn" class="secondary">Copy</button>
    </div>
    <pre id="podLogPre" class="log-viewer-pre">Select a pod in Services &amp; Storage to stream logs…</pre>
  </div>
</div>

<!-- Dedicated Login & First-Time Admin Setup Modal -->
<div class="modal-overlay" id="loginModal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <div class="brand"><div class="brand-mark">G</div><span id="loginModalTitle">Sign in to Kube GPU Cloud</span></div>
      <button id="closeLoginModalBtn" class="ghost" title="Close">✕</button>
    </div>
    <div class="page-sub" id="loginModalSubtitle" style="margin-top:4px;">Choose Local Account, OIDC Enterprise SSO, or Scoped API Key.</div>

    <div class="modal-tabs" id="loginModalTabs">
      <button class="modal-tab active" data-ltab="local">Account (ID / PW)</button>
      <button class="modal-tab" data-ltab="token">API Key / Token</button>
    </div>

    <div id="ltab-local">
      <div id="bootstrapBanner" style="display:none;padding:10px 12px;border-radius:8px;background:var(--accent-soft);color:var(--accent);font-size:12px;margin-bottom:12px;line-height:1.45;">
        <strong>First-Time Setup Required</strong><br />
        No administrator account exists yet. Create your initial <strong>PlatformSuperAdmin</strong> ID &amp; password below to unlock the console.
      </div>
      <div class="field"><label>Username</label><input id="loginUsername" type="text" placeholder="admin" autocomplete="username" /></div>
      <div class="field"><label>Password <span id="pwHintText" style="font-weight:400;color:var(--muted);"></span></label><div class="pw-wrap"><input id="loginPassword" type="password" placeholder="••••••••" autocomplete="current-password" /><button type="button" class="pw-eye" data-toggle-pw="loginPassword" title="Show/Hide Password"></button></div></div>
      <div class="field" id="loginPasswordConfirmField" style="display:none;"><label>Confirm Password</label><div class="pw-wrap"><input id="loginPasswordConfirm" type="password" placeholder="Re-enter password (min 8 chars)" autocomplete="new-password" /><button type="button" class="pw-eye" data-toggle-pw="loginPasswordConfirm" title="Show/Hide Password"></button></div></div>
      <div class="field" id="loginEmailField" style="display:none;"><label>Email (Optional)</label><input id="loginEmail" type="email" placeholder="admin@org.internal" /></div>
      <div style="display:flex;gap:8px;margin-top:6px;">
        <button id="localLoginSubmitBtn" style="flex:1;">Sign In</button>
        <button id="bootstrapAdminBtn" class="okbtn" style="display:none;flex:1;padding:9px 12px;font-size:13px;">Create First Admin &amp; Sign In</button>
      </div>
      <div style="margin-top:10px;text-align:center;">
        <button id="oidcLoginBtn" class="secondary" style="display:none;width:100%;">Sign in with OIDC SSO</button>
      </div>
    </div>

    <div id="ltab-token" style="display:none;">
      <div class="field"><label>Bearer Token / Scoped API Key (gp_sk_…)</label><input id="tokenInput" type="password" placeholder="gp_sk_... or OIDC Bearer token" autocomplete="off" /></div>
      <div class="field"><label>Project UUID (Optional — auto-filled on OIDC connect)</label><input id="projectInput" type="text" placeholder="Auto-filled on connect" /></div>
      <button id="connectBtn" style="width:100%;">Connect &amp; Load</button>
    </div>

    <div class="mono" id="loginModalMsg" style="margin-top:10px;color:var(--bad);"></div>
    <div style="margin-top:10px;text-align:center;border-top:1px solid var(--border);padding-top:8px;">
      <button type="button" id="continueGuestBtn" class="guest-link">Continue in Read-Only Preview (without signing in)</button>
    </div>
  </div>
</div>

<!-- Command Palette Modal (Cmd/Ctrl+K) -->
<div id="cmdPaletteOverlay">
  <div id="cmdPaletteBox">
    <div class="row-form" style="margin-bottom:0;">
      <input id="cmdPaletteInput" type="text" placeholder="Type to jump to any page or press Enter to ask Air-Gapped Copilot…" style="flex:1;" />
      <button id="closePaletteBtn" class="secondary">Esc</button>
    </div>
    <div id="cmdPaletteList"></div>
  </div>
</div>

<div id="chartTooltip"></div>
<div id="toastContainer"></div>

<script>
const $ = (id) => document.getElementById(id);
let sseAbort = null;
let sseEvents = 0;
let oidcCfg = null;
let nocTimer = null;
let activePage = "overview";
let curLang = "en";

// --- Theme Management (Light / Dark) ---
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("gp_ui_theme", theme);
  const btn = $("themeToggleBtn");
  if (!btn) return;
  if (theme === "dark") {
    btn.innerHTML = '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
    btn.title = "Switch to Light Mode";
  } else {
    btn.innerHTML = '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
    btn.title = "Switch to Dark Mode";
  }
}
applyTheme(localStorage.getItem("gp_ui_theme") || "light");

// --- Toast, Busy Spinner & Multi-Cluster Access Helpers (v4.12.0) ---
let lastRegisteredClusters = [];
function showToast(msg, kind = "info", durationMs = 4500) {
  const host = $("toastContainer");
  if (!host) return null;
  const el = document.createElement("div");
  el.className = "toast " + kind;
  const icon = kind === "ok" ? "" : kind === "bad" ? "" : kind === "warn" ? "" : kind === "loading" ? '<span class="gp-spinner"></span>' : "ℹ";
  el.innerHTML = `<div class="toast-body"><span>${icon}</span><span>${esc(msg)}</span></div><button type="button" class="toast-close" title="Dismiss">✕</button>`;
  const closeBtn = el.querySelector(".toast-close");
  if (closeBtn) closeBtn.addEventListener("click", () => el.remove());
  host.appendChild(el);
  if (durationMs > 0) {
    setTimeout(() => { if (el.parentNode) el.remove(); }, durationMs);
  }
  return el;
}

async function withBusyButton(btnEl, busyText, fn) {
  if (!btnEl) return await fn();
  if (btnEl.classList.contains("btn-busy")) return null;
  const origHtml = btnEl.innerHTML;
  const origDisabled = btnEl.disabled;
  btnEl.disabled = true;
  btnEl.classList.add("btn-busy");
  btnEl.innerHTML = `<span class="gp-spinner"></span><span>${esc(busyText)}</span>`;
  try {
    return await fn();
  } finally {
    btnEl.disabled = origDisabled;
    btnEl.classList.remove("btn-busy");
    btnEl.innerHTML = origHtml;
  }
}

async function ensureClustersLoadedForPickers() {
  if (lastRegisteredClusters.length > 0) return lastRegisteredClusters;
  const tok = getToken();
  if (!tok) return [];
  try {
    const res = await apiReq("GET", "/api/v1/clusters", tok);
    lastRegisteredClusters = res.items || [];
  } catch (_) {}
  return lastRegisteredClusters;
}

function renderClusterAccessPicker(containerId, selectedClusters = [], clusterRoles = {}, showRoleSelect = true) {
  const box = $(containerId);
  if (!box) return;
  const clusters = lastRegisteredClusters || [];
  if (!clusters.length) {
    box.innerHTML = '<div style="font-size:12px;color:var(--muted);padding:4px 2px;">No clusters registered yet — register clusters in <strong>Clusters (Kubeconfig)</strong> first.</div>';
    return;
  }
  const selSet = new Set((selectedClusters || []).filter((x) => x && x !== "*"));
  const roleMap = clusterRoles || {};
  const roleOpts = ["", "Viewer", "Researcher", "SeniorResearcher", "TeamLead", "ClusterOpsAdmin", "Deny"];
  box.innerHTML = clusters.map((c) => {
    const cid = String(c.id || "");
    const checked = selSet.has(cid) || (cid in roleMap);
    const curRole = roleMap[cid] || "";
    const roleHtml = showRoleSelect
      ? `<select data-cluster-role="${esc(cid)}">${roleOpts.map((r) => `<option value="${esc(r)}" ${r === curRole ? "selected" : ""}>${r ? (r === "Deny" ? "Deny" : r) : "Default Role"}</option>`).join("")}</select>`
      : "";
    return `<div class="cluster-perm-row">
      <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer;margin:0;font-weight:500;">
        <input type="checkbox" data-cluster-allow="${esc(cid)}" ${checked ? "checked" : ""} />
        <span>${esc(c.name || cid)}</span>
        <span class="mono" style="font-size:10.5px;color:var(--muted);">(${esc(cid)})</span>
      </label>
      ${roleHtml}
    </div>`;
  }).join("");
}

function readClusterAccessPicker(containerId) {
  const box = $(containerId);
  if (!box) return { allowed_clusters: [], cluster_roles: {} };
  const allowed = [];
  const roles = {};
  box.querySelectorAll("input[data-cluster-allow]").forEach((cb) => {
    if (cb.checked) allowed.push(cb.getAttribute("data-cluster-allow"));
  });
  box.querySelectorAll("select[data-cluster-role]").forEach((sel) => {
    const cid = sel.getAttribute("data-cluster-role");
    const r = (sel.value || "").trim();
    if (cid && r) {
      roles[cid] = r;
      if (r !== "Deny" && !allowed.includes(cid)) allowed.push(cid);
    }
  });
  return { allowed_clusters: allowed, cluster_roles: roles };
}

function updateInspector(label, status, data) {
  $("inspectorMeta").textContent = `${label} · HTTP ${status}`;
  $("inspectorBody").textContent = typeof data === "string" ? data : JSON.stringify(data, null, 2);
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
}

function fmtNicBadge(ic) {
  const proto = ic?.protocol || "Ethernet";
  const spd = Number(ic?.link_speed_gbps || 0);
  const iface = ic?.interface ? ` ${ic.interface}` : "";
  return spd > 0 ? `${proto}${iface} ${spd}G` : `${proto}${iface}`;
}

function pillClass(val) {
  if (["Settled", "Succeeded", "Grant", "Approved", "Ready", "Running", "Active"].includes(val)) return "ok";
  if (["Charge", "Unknown", "Held", "IncidentDisposition", "Pending", "Queued", "Preparing", "Requested"].includes(val)) return "warn";
  return "bad";
}

function getToken() {
  return ($("tokenInput").value || sessionStorage.getItem("gp_access_token") || "").trim();
}

function setToken(tok) {
  const clean = (tok || "").trim();
  $("tokenInput").value = clean;
  if (clean) sessionStorage.setItem("gp_access_token", clean);
  else sessionStorage.removeItem("gp_access_token");
}

// --- Navigation (Left Sidebar & Breadcrumbs) ---
const PAGE_TITLES = {
  overview: { en: "Overview", ko: "개요 대시보드" },
  activity: { en: "My Usage & Logs", ko: "내 사용량 · 쿼터 · 로그" },
  telemetry: { en: "Live Telemetry", ko: "실시간 텔레메트리" },
  topology: { en: "Fabric Topology", ko: "패브릭 토폴로지 구성도" },
  services: { en: "Services & Storage", ko: "클러스터 서비스 · 스토리지" },
  noc: { en: "Alerts & Ops", ko: "경보 · 좀비 GPU · 운영" },
  compute: { en: "Smart GPU Allocator", ko: "스마트 GPU 자동 할당" },
  jobs: { en: "Workloads & Jobs", ko: "워크로드 & 작업 관리" },
  workspaces: { en: "Workspaces & Apps", ko: "워크스페이스 & 앱" },
  llm: { en: "LLM & Eval Lab", ko: "LLM & Eval 랩" },
  scheduler: { en: "Scheduler & Calendar", ko: "스케줄러 & 예약" },
  equipment: { en: "Equipment Logs & Tags", ko: "장비일지 · 노드 태그" },
  finops: { en: "FinOps & Billing", ko: "FinOps & 정산" },
  clusters: { en: "Clusters (Kubeconfig)", ko: "클러스터 등록 (Kubeconfig)" },
  users: { en: "Users & Directory", ko: "사용자 디렉터리" },
  iam: { en: "IAM, Keys & Audit", ko: "권한(IAM) · API 키 · 감사" },
  connect: { en: "Connect AI Agent (MCP)", ko: "AI 에이전트 연결 (MCP & 키)" },
};

const ADMIN_ONLY_PAGES = new Set(["clusters", "users", "iam", "noc", "services", "finops"]);
let currentUserIsAdmin = true;

function navigateTo(pageId) {
  if (!PAGE_TITLES[pageId]) pageId = "overview";
  if (!currentUserIsAdmin && ADMIN_ONLY_PAGES.has(pageId)) pageId = "overview";
  activePage = pageId;
  document.querySelectorAll(".page-view").forEach((el) => el.classList.toggle("active", el.id === "page-" + pageId));
  document.querySelectorAll("#leftNav .nav-item").forEach((btn) => {
    const isAct = btn.getAttribute("data-page") === pageId;
    btn.classList.toggle("active", isAct);
    if (isAct) btn.closest(".nav-group")?.classList.remove("collapsed");
  });
  $("pageBreadcrumb").textContent = PAGE_TITLES[pageId][curLang] || PAGE_TITLES[pageId].en;
  $("leftSidebar").classList.remove("mobile-open");
  if (["overview", "telemetry", "topology", "noc"].includes(pageId) && getToken()) {
    if (!telemetryAbort && Number($("nocRefreshInterval")?.value || "3") > 0) {
      startTelemetryStream();
    } else if (!lastTopologyData) {
      refreshClusterTopology(true);
    }
  }
  if (pageId === "topology") markChecklistStep("topo");
  if (getToken()) {
    if (pageId === "overview") { if (!lastServicesData || !lastStorageData) loadClusterServicesAndStorage(true); loadMyActivityNotifications(true); }
    if (pageId === "activity") { loadMyActivityDashboard(false); }
    if (pageId === "services") { loadClusterServicesAndStorage(true); }
    if (pageId === "noc") { loadAlertsTable(true); loadIdleRadarTable(true); if (currentUserIsAdmin) { loadAdminOpsPanels(true); window.v436OpsModule?.loadNocV436Panels(true); } }
    if (pageId === "compute") { loadSmartAllocations(true); }
    if (pageId === "workspaces") { loadLiveWorkspaces(true); }
    if (pageId === "scheduler") { loadCalendarTable(true); loadSchedulerQueue(true); refreshSchedulerCostPreview(); window.v436OpsModule?.loadDistributedJobsPanel(true); }
    if (pageId === "equipment") { loadEquipmentLogsPage(true); }
    if (pageId === "clusters") { loadRegisteredClusters(true); if (currentUserIsAdmin) loadClusterCertExpiry(true); }
    if (pageId === "users") { loadUsersDirectory(true); loadTeamsAndGuardrails(true); }
    if (pageId === "connect") { loadMcpConnectHub(true); }
  } else if (pageId === "connect") {
    loadMcpConnectHub(true);
  }
}

// Compatibility helper for v3.6/v4.0 tests
function sectionTabs(sec) {
  const id = sec.id || "";
  if (id === "v35OpsMigration") return ["noc", "researcher"];
  if (id === "v34ClusterMonitor") return ["noc"];
  if (id === "v36EverydayUx" || id === "v40SmartAllocator") return ["researcher"];
  if (id === "v31Playground") return ["llm"];
  if (id === "v3ControlCenter" || id === "v32Governance") return ["finops"];
  return ["admin"];
}

// --- Core HTTP Helper ---
function makeKey(prefix) {
  const rnd = (crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + "-" + Math.random().toString(16).slice(2);
  return `${prefix}-${rnd}`.slice(0, 120);
}

async function apiReq(method, path, token, bodyObj, idempPrefix) {
  const headers = { Accept: "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  if (bodyObj !== undefined) headers["Content-Type"] = "application/json";
  if (idempPrefix) headers["Idempotency-Key"] = makeKey(idempPrefix);
  const res = await fetch(path, {
    method,
    headers,
    body: bodyObj !== undefined ? JSON.stringify(bodyObj) : undefined,
  });
  const body = await res.json().catch(() => ({}));
  updateInspector(`${method} ${path}`, res.status, body);
  if (!res.ok) throw new Error(`${res.status} ${body?.error?.code || "Error"}: ${body?.error?.message || ""}`);
  return body;
}

async function callAndLog(path, method, payload, logElId) {
  const tok = getToken();
  if (!tok) {
    if (logElId && $(logElId)) $(logElId).textContent = "Please sign in first (click Sign In at top right).";
    showToast("Sign in first to execute this action.", "bad");
    openLoginModal();
    return null;
  }
  try {
    const data = await apiReq(method, path, tok, payload);
    if (logElId && $(logElId)) $(logElId).textContent = JSON.stringify(data, null, 2);
    return data;
  } catch (err) {
    if (logElId && $(logElId)) $(logElId).textContent = `Error: ${err.message}`;
    showToast(err.message, "bad");
    return null;
  }
}

// --- Public Status & Metrics ---
function parseProm(text) {
  const out = {};
  for (const line of text.split("\\n")) {
    if (!line || line.startsWith("#")) continue;
    const parts = line.trim().split(/\\s+/);
    if (parts.length >= 2) out[parts[0]] = Number(parts[1]);
  }
  return out;
}

function updateKpis(k) {
  $("mActive").textContent = k.active_reservations ?? "-";
  $("mSettled").textContent = k.settled_groups ?? "-";
  $("mCharged").textContent = Number(k.charged_microcredits ?? 0).toLocaleString();
  $("mUnknown").textContent = k.unknown_holds ?? "-";
  $("mUnknownSub").textContent = `${Number(k.unknown_hold_microcredits ?? 0).toLocaleString()} uC held`;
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

// --- Login Modal, Auto-Onboarding Gate, Local Auth, OIDC PKCE SSO & Session Profile ---
let isBootstrapMode = false;

function openLoginModal(tab = "local") {
  $("loginModal").classList.add("open");
  switchLoginTab(tab);
  checkAuthStatus().then(() => {
    if (tab === "local") setTimeout(() => $("loginUsername")?.focus(), 40);
  });
}
function closeLoginModal() { $("loginModal").classList.remove("open"); }

function switchLoginTab(tab) {
  document.querySelectorAll(".modal-tab").forEach((b) => b.classList.toggle("active", b.getAttribute("data-ltab") === tab));
  $("ltab-local").style.display = tab === "local" ? "" : "none";
  $("ltab-token").style.display = tab === "token" ? "" : "none";
}

async function checkAuthStatus() {
  try {
    const res = await fetch("/api/v1/auth/status");
    if (!res.ok) return null;
    const st = await res.json();
    const boot = !!st.bootstrap_allowed;
    isBootstrapMode = boot;
    $("bootstrapBanner").style.display = boot ? "block" : "none";
    $("bootstrapAdminBtn").style.display = boot ? "block" : "none";
    $("loginPasswordConfirmField").style.display = boot ? "flex" : "none";
    $("loginEmailField").style.display = boot ? "flex" : "none";
    $("localLoginSubmitBtn").style.display = boot ? "none" : "block";
    $("loginModalTitle").textContent = boot ? "Initial Setup — Create Admin" : "Sign in to Kube GPU Cloud";
    $("loginModalSubtitle").textContent = boot
      ? "First-time installation detected. Create your PlatformSuperAdmin account to begin."
      : "Choose Local Account, OIDC Enterprise SSO, or Scoped API Key.";
    $("pwHintText").textContent = boot ? "(minimum 8 characters)" : "";
    if (boot) switchLoginTab("local");
    return st;
  } catch (_) {
    return null;
  }
}

async function bootAuthGate() {
  const savedTok = sessionStorage.getItem("gp_access_token");
  if (savedTok) {
    $("tokenInput").value = savedTok;
    const ok = await syncAuthenticatedData();
    if (ok) return;
    setToken("");
  }
  const st = await checkAuthStatus();
  if (!st) return;
  if (st.bootstrap_allowed) {
    // No admin exists yet -> immediately guide the user to create PlatformSuperAdmin!
    openLoginModal("local");
  } else if (st.has_users && !sessionStorage.getItem("gp_guest_dismissed")) {
    // Admin exists & user is not signed in -> immediately show clean Sign In gate
    openLoginModal("local");
  }
}

let lastAuthMe = null;

function updateUserBadge(prof) {
  lastAuthMe = prof && prof.authenticated ? prof : null;
  if (typeof syncMcpScopeOptions === "function") syncMcpScopeOptions();
  if (typeof applyRoleAwareUi === "function") applyRoleAwareUi(lastAuthMe);
  if (!prof || !prof.authenticated) {
    $("userAvatar").textContent = "?";
    $("sidebarUserName").textContent = "Not Signed In";
    $("sidebarUserRole").textContent = "Guest (Read-Only)";
    $("whoamiText").textContent = "Not connected";
    $("sidebarLoginBtn").style.display = "";
    $("sidebarLogoutBtn").style.display = "none";
    $("authOpenBtn").textContent = "Sign In";
    return;
  }
  const name = prof.display_name || prof.username || "User";
  $("userAvatar").textContent = name.slice(0, 2).toUpperCase();
  $("sidebarUserName").textContent = name;
  $("sidebarUserRole").textContent = `${prof.role || "Member"} · ${prof.auth_type || "session"}`;
  $("whoamiText").textContent = `${prof.username || name} (${prof.role || prof.auth_type})`;
  $("sidebarLoginBtn").style.display = "none";
  $("sidebarLogoutBtn").style.display = "";
  $("authOpenBtn").textContent = name;
}

async function doLocalAuth(endpoint) {
  const username = $("loginUsername").value.trim();
  const password = $("loginPassword").value;
  if (!username || !password) { $("loginModalMsg").textContent = "Enter username and password."; return; }
  if (endpoint.includes("bootstrap")) {
    if (password.length < 8) { $("loginModalMsg").textContent = "Password must be at least 8 characters."; return; }
    const confirmPw = $("loginPasswordConfirm").value;
    if (password !== confirmPw) { $("loginModalMsg").textContent = "Passwords do not match."; return; }
  }
  $("loginModalMsg").style.color = "var(--muted)";
  $("loginModalMsg").textContent = endpoint.includes("bootstrap") ? "Creating initial PlatformSuperAdmin…" : "Signing in…";
  try {
    const payload = { username, password };
    if (endpoint.includes("bootstrap")) payload.email = $("loginEmail").value.trim();
    const res = await apiReq("POST", endpoint, null, payload);
    setToken(res.access_token);
    sessionStorage.removeItem("gp_guest_dismissed");
    $("loginPassword").value = "";
    $("loginPasswordConfirm").value = "";
    updateUserBadge({ authenticated: true, auth_type: "local_user", ...res.user });
    $("loginModalMsg").textContent = "";
    closeLoginModal();
    showToast(
      endpoint.includes("bootstrap")
        ? `Admin @${res.user.username} created & signed in!`
        : `Signed in as ${res.user.display_name} (${res.user.role})`,
      "ok"
    );
    await syncAuthenticatedData();
  } catch (err) {
    $("loginModalMsg").style.color = "var(--bad)";
    $("loginModalMsg").textContent = err.message;
  }
}

async function doLogout() {
  stopTelemetryStream();
  const tok = getToken();
  if (tok) await fetch("/api/v1/auth/logout", { method: "POST", headers: { Authorization: "Bearer " + tok } }).catch(() => {});
  setToken("");
  sessionStorage.removeItem("gp_guest_dismissed");
  updateUserBadge(null);
  showToast("Signed out cleanly.", "info");
  openLoginModal("local");
}

function b64url(bytes) {
  return btoa(String.fromCharCode(...bytes)).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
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
        grant_type: "authorization_code", client_id: oidcCfg.client_id, code,
        redirect_uri: window.location.origin + window.location.pathname, code_verifier: verifier,
      });
      const tokRes = await fetch(disc.token_endpoint, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: form.toString() });
      const tok = await tokRes.json();
      if (tok.access_token) {
        setToken(tok.access_token);
        showToast("Authenticated via OIDC PKCE SSO.", "ok");
        await syncAuthenticatedData();
      }
    }
  } catch (_) {}
}

async function startOidcLogin() {
  if (!oidcCfg || !oidcCfg.enabled) return;
  const disc = await (await fetch(oidcCfg.issuer.replace(/\\/$/, "") + "/.well-known/openid-configuration")).json();
  const rnd = new Uint8Array(32); crypto.getRandomValues(rnd);
  const verifier = b64url(rnd);
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const challenge = b64url(new Uint8Array(digest));
  const state = b64url(crypto.getRandomValues(new Uint8Array(16)));
  sessionStorage.setItem("gp_pkce_verifier", verifier);
  sessionStorage.setItem("gp_pkce_state", state);
  const q = new URLSearchParams({
    response_type: "code", client_id: oidcCfg.client_id,
    redirect_uri: window.location.origin + window.location.pathname,
    scope: oidcCfg.scope || "openid profile email", state,
    code_challenge: challenge, code_challenge_method: "S256",
  });
  window.location.assign(`${disc.authorization_endpoint}?${q.toString()}`);
}

// --- Sync Authenticated Console Data ---
async function syncAuthenticatedData() {
  const tok = getToken();
  if (!tok) return false;
  try {
    const authMe = await apiReq("GET", "/api/v1/auth/me", tok);
    updateUserBadge(authMe);
    closeLoginModal();
  } catch (err) {
    $("loginModalMsg").style.color = "var(--bad)";
    $("loginModalMsg").textContent = `Authentication failed: ${err.message}`;
    showToast(`Auth failed: ${err.message}`, "bad");
    return false;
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
    $("sloBadge").textContent = `SLO: ${(slo.availability_observed * 100).toFixed(2)}%`;
  }
  const bpItems = bps.items || [];
  if (bpItems.length) {
    $("bpSelect").innerHTML = bpItems.map((b) => `<option value="${esc(b.id)}">${esc(b.title)}</option>`).join("");
  }
  renderKeysTable(keys.items || []);
  renderWorkspacesTable(wsData);
  await loadUsersDirectory(true);
  loadClusterServicesAndStorage(true);

  let projectId = $("projectInput").value.trim();
  if (!projectId) {
    const projList = await apiReq("GET", "/api/v1/projects", tok).catch(() => ({ items: [] }));
    if (Array.isArray(projList.items) && projList.items.length > 0) {
      projectId = projList.items[0].id || projList.items[0].project_id || "";
      $("projectInput").value = projectId;
    }
  }
  if (projectId) {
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
    renderWorkloadsTable(workloads.items || []);
    renderLeasesTable(leases.items || []);
    renderEntriesTable(entries.items || []);
    renderDepsTable(deps.items || []);
  }
  await loadPublicStatus();
  await loadClusterList();
  markChecklistStep("auth");
  if ((keys.items || []).length > 0) markChecklistStep("team");
  updateOnboardingChecklist();
  startTelemetryStream();
  return true;
}

function renderWorkspacesTable(wsData) {
  const items = wsData.items || [];
  $("wsCount").textContent = `${wsData.stats?.active_workspaces ?? 0} active / ${items.length} total`;
  $("wsBody").innerHTML = items.length
    ? items.map((w) => `<tr>
        <td class="mono">${esc(w.id)}${w.cluster_id ? `<div><span class="badge">${esc(w.cluster_id)}</span></div>` : ""}</td><td>${esc(w.ide)}</td><td>${esc(w.gpus)}</td>
        <td><span class="pill ${pillClass(w.state)}">${esc(w.state)}</span></td>
        <td class="mono">${esc(w.snapshot_uri || w.proxy_url)}</td>
        <td>${w.state === "Running" ? `<button class="danger" data-stop-ws="${esc(w.id)}">Stop</button>` : "-"}</td>
      </tr>`).join("")
    : '<tr><td colspan="6" style="color:var(--muted);">No workspaces launched yet.</td></tr>';
}

function renderKeysTable(keyItems) {
  $("keysCount").textContent = `${keyItems.length} keys`;
  $("keysBody").innerHTML = keyItems.length
    ? keyItems.map((k) => `<tr>
        <td>${esc(k.name)}</td><td class="mono">${esc(k.prefix)}…</td><td class="mono">${esc((k.scopes || []).join(", "))}</td>
        <td class="mono">${esc(String(k.expires_at || "").slice(0, 10))}</td>
        <td><span class="pill ${k.revoked ? "bad" : "ok"}">${k.revoked ? "Revoked" : "Active"}</span></td>
        <td>${!k.revoked ? `<button class="danger" data-revoke-key="${esc(k.id)}">Revoke</button>` : "-"}</td>
      </tr>`).join("")
    : '<tr><td colspan="6" style="color:var(--muted);">No scoped API keys created.</td></tr>';
}

function renderWorkloadsTable(wItems) {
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
}

function renderLeasesTable(lItems) {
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
}

function renderEntriesTable(eItems) {
  $("entriesCount").textContent = `${eItems.length} items`;
  $("entriesBody").innerHTML = eItems.length
    ? eItems.map((e) => `<tr><td><span class="pill ${pillClass(e.kind)}">${esc(e.kind)}</span></td><td class="mono">${esc(e.amount_microcredits)}</td><td class="mono">${esc(e.created_at)}</td><td class="mono">${esc(e.workload_id || e.id)}</td><td>${esc(e.reason || "")}</td></tr>`).join("")
    : '<tr><td colspan="5" style="color:var(--muted);">No ledger entries.</td></tr>';
}

function renderDepsTable(dItems) {
  $("depsCount").textContent = `${dItems.length} items`;
  $("depsBody").innerHTML = dItems.length
    ? dItems.map((d) => `<tr><td class="mono">${esc(d.id)}</td><td><span class="pill ${pillClass(d.state)}">${esc(d.state)}</span></td><td>${esc(d.plan?.replicas ?? "-")} / ${esc(d.plan?.gpus_per_replica ?? "-")}</td><td class="mono">${esc(d.created_at)}</td></tr>`).join("")
    : '<tr><td colspan="4" style="color:var(--muted);">No serving deployments.</td></tr>';
}

// --- Users, Teams & OpenRouter-Style Guardrails Hub (v4.10.0) ---
let lastUsersList = [];
let lastTeamsGovList = [];
let lastGuardrailsList = [];

const ROLE_CAPABILITY_SUMMARY = {
  Researcher: "Can submit GPU jobs, launch workspaces, book calendar slots, use LLM Gateway & self-issue personal MCP keys. Cannot access Admin pages.",
  SeniorResearcher: "Same as Researcher + higher priority / multi-node parallelism planning & model evals. Cannot access Admin pages.",
  TeamLead: "Can manage team workloads, approve team requests & review FinOps chargeback. Cannot register clusters or manage global IAM.",
  InferenceAppDev: "Scoped to LLM Gateway (/v1/*), Demo App Hosting & read-only monitoring. Ideal for app/agent developers.",
  FinOpsAuditor: "Read-only access to billing, chargeback CSV, invoices, carbon reports & audit exports.",
  ClusterOpsAdmin: "Full cluster operations: register Kubeconfig clusters, manage alerts/reaper/storage & approve 4-eyes jobs.",
  PlatformSuperAdmin: "Unrestricted platform administrator: clusters, users, teams, guardrails, IAM policies & full cluster control.",
};

function updateCreateUserRolePreview() {
  const el = $("createUserRolePreview");
  const r = $("newUserRole")?.value || "Researcher";
  if (el) el.textContent = `Role Capabilities (${r}): ${ROLE_CAPABILITY_SUMMARY[r] || ""}`;
}

function renderUsersTable() {
  const tb = $("usersBody");
  if (!tb) return;
  const q = ($("userSearchInput")?.value || "").trim().toLowerCase();
  const grMap = Object.fromEntries(lastGuardrailsList.map((g) => [g.id, g]));
  const items = lastUsersList.filter((u) => {
    if (!q) return true;
    return [u.username, u.display_name, u.email, u.role, u.team_id, u.guardrail_id].join(" ").toLowerCase().includes(q);
  });
  if ($("usersCount")) $("usersCount").textContent = `${items.length} users`;
  tb.innerHTML = items.length
    ? items.map((u) => {
        const gr = u.guardrail_id ? grMap[u.guardrail_id] : null;
        const grLabel = gr ? `${gr.badge || ""} ${gr.name}` : (u.guardrail_id || "Team Default");
        const bud = Number(u.monthly_budget_microcredits || 0) > 0 ? `${Number(u.monthly_budget_microcredits).toLocaleString()} µC` : "Team Cap";
        const clsList = Array.isArray(u.allowed_clusters) && u.allowed_clusters.length ? u.allowed_clusters : ["*"];
        const cRoles = u.cluster_roles || {};
        const clsBadges = clsList[0] === "*" && Object.keys(cRoles).length === 0
          ? '<span class="badge">All (*)</span>'
          : clsList.map((cid) => `<span class="badge" style="margin:1px;">${esc(cid)}${cRoles[cid] ? `:${esc(cRoles[cid])}` : ""}</span>`).join("");
        return `<tr>
          <td><strong>${esc(u.display_name)}</strong><div class="mono" style="color:var(--muted);font-size:11px;">@${esc(u.username)}${u.email ? ` · ${esc(u.email)}` : ""}</div></td>
          <td><span class="badge">${esc(u.role)}</span></td>
          <td class="mono">${esc(u.team_id)}</td>
          <td>${clsBadges}</td>
          <td><span class="badge">${esc(grLabel)}</span></td>
          <td class="mono" style="font-size:11.5px;">${esc(bud)}</td>
          <td><span class="pill ${u.status === "Active" ? "ok" : "bad"}">${esc(u.status)}</span></td>
          <td style="white-space:nowrap;">
            <div style="display:inline-flex;gap:5px;flex-wrap:nowrap;">
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-edit-user="${esc(u.id)}">✎ Edit</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-toggle-user="${esc(u.id)}" data-cur-status="${esc(u.status)}">${u.status === "Active" ? "Suspend" : "Activate"}</button>
              <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" data-delete-user="${esc(u.id)}">Delete</button>
            </div>
          </td>
        </tr>`;
      }).join("")
    : '<tr><td colspan="8" style="color:var(--muted);">No users matched. Click "+ Create User" above to invite a teammate.</td></tr>';
}

async function loadUsersDirectory(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const data = await apiReq("GET", "/api/v1/users", tok);
    lastUsersList = data.items || [];
    renderUsersTable();
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

function syncGuardrailSelects() {
  const opts = lastGuardrailsList.map((g) => `<option value="${esc(g.id)}">${esc(g.badge || "")} ${esc(g.name)} (≤${esc(g.max_gpus_per_job)} GPU)</option>`).join("");
  ["newUserGuardrail", "editUserGuardrail"].forEach((id) => {
    const sel = $(id);
    if (!sel) return;
    const prev = sel.value;
    sel.innerHTML = '<option value="">Inherit from Team Default</option>' + opts;
    if (prev) sel.value = prev;
  });
  const tsel = $("teamDefaultGuardrail");
  if (tsel) {
    const prev = tsel.value;
    tsel.innerHTML = opts || '<option value="gr-standard-researcher">Standard Researcher</option>';
    if (prev) tsel.value = prev;
  }
  const dl = $("knownTeamsDatalist");
  if (dl && lastTeamsGovList.length) {
    dl.innerHTML = lastTeamsGovList.map((t) => `<option value="${esc(t.team_id)}"></option>`).join("");
  }
}

function renderTeamsGovTable() {
  const tb = $("teamsGovBody");
  if (!tb) return;
  if ($("teamsGovCount")) $("teamsGovCount").textContent = `${lastTeamsGovList.length} teams`;
  const grMap = Object.fromEntries(lastGuardrailsList.map((g) => [g.id, g]));
  tb.innerHTML = lastTeamsGovList.length
    ? lastTeamsGovList.map((t) => {
        const lim = Number(t.monthly_budget_microcredits || 0);
        const sp = Number(t.spent_microcredits || 0);
        const pct = Math.min(100, Number(t.utilization_pct || 0));
        const gr = grMap[t.default_guardrail_id];
        const maxConc = Number(t.max_concurrent_gpus || 0);
        const actG = Number(t.active_gpus || 0);
        const gpuQuotaTxt = maxConc > 0 ? `${actG} / ${maxConc} GPUs` : `${actG} active (Unlimited)`;
        return `<tr>
          <td><strong>${esc(t.display_name || t.team_id)}</strong><div class="mono" style="color:var(--muted);font-size:11px;">${esc(t.team_id)}${t.description ? ` · ${esc(t.description)}` : ""}</div></td>
          <td class="mono">${esc(t.member_count ?? 0)} users<div style="font-size:10.5px;color:var(--muted);">GPU Quota: ${esc(gpuQuotaTxt)}</div></td>
          <td><span class="badge">${esc(gr ? gr.name : (t.default_guardrail_id || "-"))}</span></td>
          <td>
            <div class="mono" style="font-size:11.5px;">${sp.toLocaleString()} / ${lim > 0 ? lim.toLocaleString() + " µC" : "Unlimited"} ${lim > 0 ? `(${pct}%)` : ""}</div>
            ${lim > 0 ? `<div class="mini-bar" style="margin-top:4px;"><div class="mini-bar-fill ${pct >= 90 ? "bad" : ""}" style="width:${pct}%"></div></div>` : ""}
          </td>
          <td><span class="pill ${t.exceed_action === "block" ? "warn" : "ok"}">${esc(t.exceed_action || "block")}</span></td>
          <td style="display:flex;gap:5px;">
            <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-edit-team="${esc(t.team_id)}">Edit</button>
            <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" data-delete-team="${esc(t.team_id)}">Delete</button>
          </td>
        </tr>`;
      }).join("")
    : '<tr><td colspan="6" style="color:var(--muted);">No teams configured yet. Click "+ Create / Edit Team".</td></tr>';
}

function renderGuardrailsCards() {
  const grid = $("guardrailsCardsGrid");
  if (!grid) return;
  if ($("guardrailsCount")) $("guardrailsCount").textContent = `${lastGuardrailsList.length} profiles`;
  grid.innerHTML = lastGuardrailsList.length
    ? lastGuardrailsList.map((g) => `<div class="disk-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
          <strong>${esc(g.badge || "")} ${esc(g.name)}</strong>
          ${g.is_preset ? '<span class="badge ok">Preset</span>' : '<span class="badge">Custom</span>'}
        </div>
        <div style="font-size:11.5px;color:var(--muted);margin-bottom:8px;">${esc(g.description || "Reusable GPU & MCP safety guardrail")}</div>
        <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:8px;">
          <span class="badge">Max ${esc(g.max_gpus_per_job)} GPU/job</span>
          <span class="badge">Max ${esc(g.max_duration_hours)}h</span>
          <span class="badge">${Number(g.monthly_budget_microcredits || 0) > 0 ? Number(g.monthly_budget_microcredits).toLocaleString() + " µC/mo" : "Unlimited µC"}</span>
          <span class="badge">${(g.allowed_skus || []).length ? "SKUs: " + esc(g.allowed_skus.join(", ")) : "All SKUs"}</span>
          <span class="badge ${g.allow_urgent_expedite ? "ok" : ""}">${g.allow_urgent_expedite ? "Urgent OK" : "No Urgent"}</span>
        </div>
        <div class="mono" style="font-size:10.5px;color:var(--muted);margin-bottom:8px;">Blocked MCP tools: ${(g.blocked_mcp_tools || []).length ? esc(g.blocked_mcp_tools.join(", ")) : "None"}</div>
        <div style="display:flex;gap:6px;justify-content:flex-end;">
          <button type="button" class="secondary" style="padding:3px 9px;font-size:11px;" data-edit-guardrail="${esc(g.id)}">✎ Edit</button>
          ${!g.is_preset ? `<button type="button" class="danger" style="padding:3px 9px;font-size:11px;" data-delete-guardrail="${esc(g.id)}">Delete</button>` : ""}
        </div>
      </div>`).join("")
    : '<div style="color:var(--muted);padding:12px;">Loading guardrail profiles…</div>';
}

async function loadTeamsAndGuardrails(silent = false) {
  const tok = getToken();
  if (!tok) return;
  try {
    const [grRes, tmRes] = await Promise.all([
      apiReq("GET", "/api/v1/guardrails/profiles", tok),
      apiReq("GET", "/api/v1/teams/governance", tok),
    ]);
    lastGuardrailsList = grRes.items || [];
    lastTeamsGovList = tmRes.items || [];
    syncGuardrailSelects();
    renderTeamsGovTable();
    renderGuardrailsCards();
    renderUsersTable();
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

function switchUtgTab(tab) {
  document.querySelectorAll("#utgTabs .topo-view-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-utg") === tab));
  ["users", "teams", "guardrails"].forEach((t) => {
    const el = $("utgView-" + t);
    if (el) el.style.display = t === tab ? "" : "none";
  });
}

async function createUserAccount() {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  await withBusyButton($("createUserBtn"), "Creating user…", async () => {
    try {
      const rawPw = $("newUserPassword").value;
      const uname = $("newUserUsername").value.trim();
      const roleVal = $("newUserRole").value;
      const teamVal = $("newUserTeam").value.trim() || "default";
      const grVal = $("newUserGuardrail")?.value || "";
      const budVal = Number($("newUserBudget")?.value || 0);
      const clsPerm = readClusterAccessPicker("createUserClustersBox");
      const res = await apiReq("POST", "/api/v1/users", tok, {
        username: uname,
        display_name: $("newUserDisplayName").value.trim(),
        email: $("newUserEmail").value.trim(),
        password: rawPw,
        role: roleVal,
        team_id: teamVal,
        guardrail_id: grVal || null,
        monthly_budget_microcredits: budVal,
        allowed_clusters: clsPerm.allowed_clusters,
        cluster_roles: clsPerm.cluster_roles,
      });
      $("newUserUsername").value = "";
      $("newUserDisplayName").value = "";
      $("newUserEmail").value = "";
      $("newUserPassword").value = "";
      if ($("newUserBudget")) $("newUserBudget").value = "0";
      $("createUserModal")?.classList.remove("open");
      showToast(`Created user @${res.username} (${res.role})`, "ok");
      const consoleUrl = window.location.origin + window.location.pathname;
      const mcpUrl = getMcpEndpointUrl();
      const inviteText = [
        `[Kube GPU Cloud Account Ready]`,
        `- Console URL: ${consoleUrl}`,
        `- Username: ${res.username}`,
        `- Temporary Password: ${rawPw}`,
        `- Role / Team: ${res.role} / ${teamVal}`,
        `- Guardrail: ${grVal || "Team Default"}`,
        `- Allowed Clusters: ${(res.allowed_clusters && res.allowed_clusters.length) ? res.allowed_clusters.join(", ") : "All (*)"}`,
        `- Remote MCP URL: ${mcpUrl}`,
        ``,
        `Quick Start:`,
        `1. Sign in at ${consoleUrl}`,
        `2. Click your profile (bottom-left) to change your temporary password`,
        `3. Open "Connect AI Agent (MCP)" to generate your personal API key & download mcp_config.json`,
      ].join("\\n");
      if ($("userWelcomeInviteCard")) {
        $("userWelcomeInviteCard").innerHTML = `<div class="verdict-banner allow">
          <div style="overflow:hidden;">
            <strong>✉ User Welcome Kit Ready for @${esc(res.username)} (${esc(res.role)})</strong>
            <div class="mono" style="font-size:11px;margin-top:4px;white-space:pre-wrap;word-break:break-all;">${esc(inviteText)}</div>
          </div>
          <button type="button" class="secondary" data-copy-text="${esc(inviteText)}">Copy Invite</button>
        </div>`;
      }
      await Promise.all([loadUsersDirectory(true), loadTeamsAndGuardrails(true)]);
    } catch (err) {
      showToast(err.message, "bad");
    }
  });
}

// --- Smart GPU Allocator Visual Renderer + Candidates Table + Active Allocations ---
function renderAllocatorCard(data) {
  const card = $("v40VisualCard");
  const candWrap = $("v40CandidatesWrap");
  if (!data) { card.style.display = "none"; if (candWrap) candWrap.innerHTML = ""; return; }
  const match = data.best_match || data.allocation;
  if (!match) {
    card.style.display = "block";
    card.innerHTML = `<strong>No Eligible GPU Found</strong><div class="page-sub">${esc(data.explanation_ko || data.explanation_en || "No healthy free GPU satisfies this requirement right now.")}</div>`;
    if (candWrap) candWrap.innerHTML = "";
    return;
  }
  const bd = match.score_breakdown || {};
  const dims = [
    ...(bd.rightsize_efficiency !== undefined ? [["Right-Size Efficiency", bd.rightsize_efficiency]] : []),
    ["VRAM Fit", bd.vram_fit ?? 0],
    ["Compute & HBM", bd.compute_bw ?? 0],
    ["NVLink / Topology", bd.topology ?? 0],
    ["Thermal & Health", bd.health_thermal ?? 0],
    ["Cost Efficiency", bd.cost_efficiency ?? 0],
  ];
  const te = match.topology_evidence || {};
  const rs = match.rightsize_analysis || {};
  const rsChip = rs && rs.time_on_target_min
    ? `<span class="badge ${rs.downshift_recommended ? "ok" : ""}" style="margin-left:6px;">${rs.downshift_recommended ? "Right-Sized" : "Flagship Justified"} · ~${esc(rs.time_on_target_min)}m (SM ${esc(rs.expected_sm_util_pct)}% · ${rs.time_saved_over_cheapest_min > 0 ? `saves ${esc(rs.time_saved_over_cheapest_min)}m` : `+${esc(rs.time_diff_vs_fastest_min)}m vs top`})</span>`
    : "";
  const topoChip = te.intra_link_code
    ? `<span class="badge" style="margin-left:6px;">${esc(te.intra_link_code)} · ${esc(te.interconnect_protocol || "PCIe")} ${esc(te.link_speed_gbps || "")}${te.link_speed_gbps ? "G" : ""} (${esc(te.discovery_source || "topology")})</span>`
    : "";
  card.style.display = "block";
  card.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
      <div>
        <strong>${esc(match.gpu_sku)}</strong> on <span class="mono">${esc(match.node)}</span>
        (GPU ${esc(JSON.stringify(match.gpu_indices || []))}${match.mig_profile ? ` · MIG ${esc(match.mig_profile)}` : ""})
        ${topoChip}${rsChip}
      </div>
      <span class="badge ok">Score ${esc(match.score)} / 100 · ${esc(match.estimated_hourly_microcredits)} µC/hr</span>
    </div>
    <div class="page-sub" style="margin-top:4px;">${esc(data.explanation_ko || match.explanation_ko || "")}</div>
    <div style="font-size:11px;color:var(--muted);margin-top:4px;" class="mono">
      Compute: ${esc(match.effective_tflops ?? "-")} TFLOPS · Mem BW: ${esc(match.effective_hbm_gbps ?? "-")} GB/s · VRAM: ${esc(match.total_vram_gib ?? "-")} GiB${te.required_storage_gib ? ` · Storage: ${esc(te.required_storage_gib)} GiB req` : ""}${te.node_schedulable_storage_gib !== undefined && te.node_schedulable_storage_gib !== null ? ` / ${esc(te.node_schedulable_storage_gib)} GiB free` : ""}
    </div>
    <div class="score-bars">
      ${dims.map(([k, v]) => `<div><div style="display:flex;justify-content:space-between;font-size:11px;"><span>${k}</span><strong>${v}</strong></div><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, Math.max(0, v))}%"></div></div></div>`).join("")}
    </div>
  `;
  const alts = [match, ...(data.alternatives || [])].slice(0, 4);
  if (candWrap && alts.length > 1) {
    candWrap.innerHTML = `<table>
      <thead><tr><th>Rank</th><th>Node</th><th>GPU / Mode</th><th>VRAM / Perf</th><th>Topology Link</th><th>Score</th><th>Est. Cost</th></tr></thead>
      <tbody>${alts.map((c, idx) => `<tr>
        <td><span class="pill ${idx === 0 ? "ok" : "warn"}">#${idx + 1}</span></td>
        <td class="mono">${esc(c.node)}</td>
        <td><strong>${esc(c.gpu_sku)}</strong> ${c.mig_profile ? `<span class="mig-chip">MIG ${esc(c.mig_profile)}</span>` : `×${esc(c.gpu_count || 1)}`}</td>
        <td class="mono">${esc(c.total_vram_gib)} GiB · ${esc(c.effective_tflops ?? "-")} TF</td>
        <td class="mono">${esc(c.topology_evidence?.intra_link_code || (c.nvlink_enabled ? "NVLink" : "PCIe"))}</td>
        <td><strong>${esc(c.score)}</strong>/100</td>
        <td class="mono">${esc(c.estimated_hourly_microcredits)} µC/hr</td>
      </tr>`).join("")}</tbody></table>`;
  } else if (candWrap) {
    candWrap.innerHTML = "";
  }
  markChecklistStep("alloc");
}

async function loadSmartAllocations(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const res = await apiReq("GET", "/api/v1/allocator/allocations", tok);
    const items = res.items || [];
    const activeCnt = items.filter((a) => a.status === "Active").length;
    if ($("v40AllocsCount")) $("v40AllocsCount").textContent = `${activeCnt} active / ${items.length} total`;
    if ($("v40AllocsBody")) {
      $("v40AllocsBody").innerHTML = items.length
        ? items.map((a) => `<tr>
            <td class="mono">${esc(a.id)}<div><span class="badge">${esc(a.cluster_id || "in-cluster-local")}</span></div></td>
            <td><strong>${esc(a.workload_name || "-")}</strong><div class="mono" style="color:var(--muted);">${esc(a.workload_type || "")}</div></td>
            <td class="mono">${esc(a.node)} / GPU ${esc(JSON.stringify(a.gpu_indices || []))}</td>
            <td>${esc(a.gpu_sku)}${a.mig_profile ? ` <span class="mig-chip">MIG ${esc(a.mig_profile)}</span>` : ""}</td>
            <td class="mono">${esc(a.score)}/100 · ${esc(a.estimated_hourly_microcredits)} µC/hr</td>
            <td><span class="pill ${a.status === "Active" ? "ok" : "warn"}">${esc(a.status)}</span></td>
            <td>${a.status === "Active" ? `<button class="danger" data-release-alloc="${esc(a.id)}">Release GPU</button>` : "-"}</td>
          </tr>`).join("")
        : '<tr><td colspan="7" style="color:var(--muted);">No live smart GPU allocations yet. Pick a preset above and click "Allocate Live GPU".</td></tr>';
    }
    if (activeCnt > 0) markChecklistStep("alloc");
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

async function loadAlertsTable(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const res = await apiReq("GET", "/api/v1/cluster-monitor/alerts", tok);
    const items = res.items || [];
    if ($("v34MonitorLog")) $("v34MonitorLog").textContent = JSON.stringify(res, null, 2);
    if ($("alertsTableBody")) {
      $("alertsTableBody").innerHTML = items.length
        ? items.map((a) => `<tr>
            <td><span class="pill ${a.severity === "critical" ? "bad" : "warn"}">${esc(a.severity)}</span></td>
            <td class="mono">${esc(a.target)}</td>
            <td><strong>${esc(a.rule)}</strong></td>
            <td>${esc(a.message)}</td>
            <td><span class="pill ${a.status === "Resolved" ? "ok" : (a.status === "Acknowledged" ? "warn" : "bad")}">${esc(a.status)}</span></td>
            <td style="display:flex;gap:5px;">
              ${a.status === "Active" ? `<button class="secondary" style="padding:3px 8px;font-size:11px;" data-ack-alert="${esc(a.id)}">Ack</button>` : ""}
              ${a.status !== "Resolved" ? `<button class="okbtn" data-resolve-alert="${esc(a.id)}">Resolve</button>` : "-"}
            </td>
          </tr>`).join("")
        : '<tr><td colspan="6" style="color:var(--ok);">✓ No active cluster alerts — all nodes &amp; GPUs healthy.</td></tr>';
    }
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

async function loadIdleRadarTable(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const res = await apiReq("GET", `/api/v1/cluster-monitor/idle-radar${getSelectedClusterParam("?")}`, tok);
    const items = res.items || [];
    if ($("v34MonitorLog")) $("v34MonitorLog").textContent = JSON.stringify(res, null, 2);
    if ($("idleRadarSummary")) {
      $("idleRadarSummary").textContent = `${items.length} zombie GPU(s) · Est. Waste ${Number(res.estimated_total_waste_microcredits_per_hr || 0).toLocaleString()} µC/hr`;
    }
    if ($("idleRadarBody")) {
      $("idleRadarBody").innerHTML = items.length
        ? items.map((g) => `<tr>
            <td class="mono">${esc(g.node)}/gpu-${esc(g.gpu_index)}</td>
            <td>${esc(g.gpu_sku)}</td>
            <td class="mono">${esc(g.pod_name || "-")}</td>
            <td>${esc(g.owner || "-")} <span class="mono" style="color:var(--muted);">(${esc(g.team || "-")})</span></td>
            <td class="mono"><span class="pill warn">${esc(g.idle_minutes)}m idle</span> · SM ${esc(g.sm_util_pct)}%</td>
            <td class="mono" style="color:var(--bad);font-weight:700;">${Number(g.estimated_waste_microcredits_per_hr || 0).toLocaleString()} µC/hr</td>
          </tr>`).join("")
        : '<tr><td colspan="6" style="color:var(--ok);">✓ Zero idle zombie GPUs detected right now.</td></tr>';
    }
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

let calViewMode = "week";
let calAnchorDate = new Date();
let lastCalendarItems = [];

function toLocalDatetimeValue(dt) {
  const d = new Date(dt.getTime() - dt.getTimezoneOffset() * 60000);
  return d.toISOString().slice(0, 16);
}

function initCalendarDefaults() {
  const inp = $("calStartInput");
  if (inp && !inp.value) {
    const nextHr = new Date(Date.now() + 3600000);
    nextHr.setMinutes(0, 0, 0);
    inp.value = toLocalDatetimeValue(nextHr);
  }
}

function switchCalView(view) {
  calViewMode = view || "week";
  document.querySelectorAll("#calViewTabs .topo-view-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-cview") === calViewMode));
  ["week", "month", "list"].forEach((v) => {
    const el = $("calView-" + v);
    if (el) el.style.display = v === calViewMode ? "" : "none";
  });
  if ($("calNavBar")) $("calNavBar").style.display = calViewMode === "list" ? "none" : "flex";
  renderVisualCalendar(lastCalendarItems);
}

function getMonday(d) {
  const x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const day = x.getDay();
  const diff = (day === 0 ? -6 : 1) - day;
  x.setDate(x.getDate() + diff);
  return x;
}

function renderCalendarWeek(items) {
  const grid = $("calWeekGrid");
  if (!grid) return;
  const mon = getMonday(calAnchorDate);
  const days = Array.from({ length: 7 }, (_, i) => new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + i));
  const todayStr = new Date().toDateString();
  const dayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  if ($("calRangeLabel")) {
    $("calRangeLabel").textContent = `${days[0].toISOString().slice(0, 10)} → ${days[6].toISOString().slice(0, 10)}`;
  }
  let html = '<div class="cal-day-head" style="border-left:none;">Time</div>';
  days.forEach((d, idx) => {
    const isToday = d.toDateString() === todayStr;
    html += `<div class="cal-day-head ${isToday ? "today" : ""}">${dayNames[idx]}<div class="mono" style="font-size:10px;font-weight:500;">${d.getMonth() + 1}/${d.getDate()}</div></div>`;
  });
  // 12 two-hour blocks across 24 hours
  for (let hr = 0; hr < 24; hr += 2) {
    html += `<div class="cal-hour-label">${String(hr).padStart(2, "0")}:00</div>`;
    for (const d of days) {
      const slotStart = new Date(d.getFullYear(), d.getMonth(), d.getDate(), hr, 0, 0);
      const slotEnd = new Date(d.getFullYear(), d.getMonth(), d.getDate(), hr + 2, 0, 0);
      const isOffpeak = slotStart.getUTCHours() < 6 || slotStart.getUTCDay() === 0 || slotStart.getUTCDay() === 6;
      const overlapping = items.filter((r) => {
        const rs = new Date(r.start_at);
        const re = new Date(r.end_at);
        return !isNaN(rs) && !isNaN(re) && rs < slotEnd && re > slotStart;
      });
      const pills = overlapping.map((r) => `<span class="cal-event-pill ${r.status === "Cancelled" ? "cancelled" : ""}" title="${esc(r.title)} · ${esc(r.gpu_count)} GPU (${esc(r.gpu_sku || "")})">${esc(r.title)} (${esc(r.gpu_count)}G)</span>`).join("");
      html += `<div class="cal-slot-cell ${isOffpeak ? "offpeak" : ""}" data-cal-slot="${esc(toLocalDatetimeValue(slotStart))}" title="Click to pre-fill ${esc(slotStart.toLocaleString())}">${pills}</div>`;
    }
  }
  grid.innerHTML = html;
}

function renderCalendarMonth(items) {
  const grid = $("calMonthGrid");
  if (!grid) return;
  const year = calAnchorDate.getFullYear();
  const month = calAnchorDate.getMonth();
  const first = new Date(year, month, 1);
  const startDay = (first.getDay() + 6) % 7; // Mon=0
  const startDate = new Date(year, month, 1 - startDay);
  const todayStr = new Date().toDateString();
  if ($("calRangeLabel")) {
    $("calRangeLabel").textContent = `${year}-${String(month + 1).padStart(2, "0")}`;
  }
  const heads = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  let html = heads.map((h) => `<div class="cal-month-head">${h}</div>`).join("");
  for (let i = 0; i < 42; i++) {
    const d = new Date(startDate.getFullYear(), startDate.getMonth(), startDate.getDate() + i);
    const dayStart = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 0, 0, 0);
    const dayEnd = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1, 0, 0, 0);
    const dayEvents = items.filter((r) => {
      const rs = new Date(r.start_at);
      const re = new Date(r.end_at);
      return !isNaN(rs) && !isNaN(re) && rs < dayEnd && re > dayStart;
    });
    const prefill = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 10, 0, 0);
    const pills = dayEvents.slice(0, 3).map((r) => `<span class="cal-event-pill ${r.status === "Cancelled" ? "cancelled" : ""}">${esc(r.title)} (${esc(r.gpu_count)}G)</span>`).join("");
    const more = dayEvents.length > 3 ? `<div class="mono" style="font-size:10px;color:var(--muted);">+${dayEvents.length - 3} more</div>` : "";
    html += `<div class="cal-day-cell ${d.getMonth() !== month ? "muted" : ""} ${d.toDateString() === todayStr ? "today" : ""}" data-cal-slot="${esc(toLocalDatetimeValue(prefill))}">
      <div style="font-weight:700;margin-bottom:4px;">${d.getDate()}</div>${pills}${more}
    </div>`;
  }
  grid.innerHTML = html;
}

function renderVisualCalendar(items) {
  initCalendarDefaults();
  if (calViewMode === "week") renderCalendarWeek(items || []);
  else if (calViewMode === "month") renderCalendarMonth(items || []);
}

function renderSmartSlotCards(res) {
  const box = $("calSmartSlotsArea");
  if (!box) return;
  const slots = res?.recommended_slots || [];
  if (!slots.length) {
    box.innerHTML = '<div style="margin-bottom:10px;font-size:12px;color:var(--muted);">No conflict-free slots matched the requested GPU count &amp; window.</div>';
    return;
  }
  box.innerHTML = `<div class="cal-smart-grid">${slots.map((s) => {
    const isOff = Number(s.off_peak_discount_pct || 0) > 0;
    const stLocal = toLocalDatetimeValue(new Date(s.start_at));
    return `<div class="cal-smart-card ${isOff ? "offpeak" : ""}">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>${isOff ? "Off-Peak (-30%)" : "Earliest Slot"}</strong>
        <span class="badge ${isOff ? "ok" : ""}">${esc(s.estimated_microcredits)} µC</span>
      </div>
      <div class="mono" style="font-size:11px;">${esc(String(s.start_at).slice(0, 16).replace("T", " "))} → ${esc(String(s.end_at).slice(11, 16))} UTC</div>
      <div style="font-size:11px;color:var(--muted);">Available: ${esc(s.available_gpus)} GPUs · ${esc(res.gpu_sku)}</div>
      <button type="button" class="secondary" style="padding:4px 8px;font-size:11.5px;" data-book-smart-start="${esc(s.start_at)}" data-book-smart-end="${esc(s.end_at)}" data-book-smart-local="${esc(stLocal)}">Book This Slot</button>
    </div>`;
  }).join("")}</div>`;
}

async function loadCalendarTable(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const res = await apiReq("GET", "/api/v1/reservations/calendar", tok);
    const items = res.items || [];
    lastCalendarItems = items;
    if ($("calMsg")) $("calMsg").textContent = `${items.filter((x) => x.status !== "Cancelled").length} active reservations`;
    renderVisualCalendar(items);
    if ($("calTableBody")) {
      $("calTableBody").innerHTML = items.length
        ? items.map((r) => `<tr>
            <td><strong>${esc(r.title)}</strong><div class="mono" style="color:var(--muted);">${esc(r.id)} · ${esc(r.gpu_sku || "")}</div></td>
            <td class="mono">${esc(r.gpu_count)} GPUs</td>
            <td class="mono">${esc(String(r.start_at || "").slice(0, 16).replace("T", " "))} → ${esc(String(r.end_at || "").slice(11, 16))}</td>
            <td><span class="pill ${r.status === "Cancelled" ? "bad" : "ok"}">${esc(r.status || "Scheduled")}</span></td>
            <td>${r.status !== "Cancelled" ? `<button class="danger" data-cancel-cal="${esc(r.id)}">Cancel</button>` : "-"}</td>
          </tr>`).join("")
        : '<tr><td colspan="5" style="color:var(--muted);">No upcoming GPU calendar reservations.</td></tr>';
    }
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

async function loadSchedulerQueue(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const activeCid = ($("globalClusterSelect")?.value || "").trim();
    const qs = activeCid && activeCid !== "all" ? `?cluster_id=${encodeURIComponent(activeCid)}` : "";
    const res = await apiReq("GET", `/api/v1/scheduler/queue${qs}`, tok);
    const pending = res.pending_approvals || [];
    const queued = res.queue || [];
    const total = pending.length + queued.length;
    if ($("schedQueueCount")) $("schedQueueCount").textContent = `${pending.length} pending approval · ${queued.length} queued (${activeCid || "all"})`;
    const tb = $("schedQueueBody");
    if (!tb) return;
    if (!total) {
      tb.innerHTML = '<tr><td colspan="5" style="color:var(--muted);">No queued or pending-approval scheduler jobs on this cluster. Submit one above to test queue scoring &amp; 1-click expedite/approval.</td></tr>';
      return;
    }
    const pendingRows = pending.map((j) => `<tr>
      <td><span class="pill warn">Approval</span> <strong>${esc(j.name)}</strong> <span class="badge">${esc(j.cluster_id || "in-cluster-local")}</span><div class="mono" style="color:var(--muted);">${esc(j.job_id)}</div></td>
      <td><span class="badge">${esc(j.priority_tier)}</span></td>
      <td class="mono">${esc(j.gpus)} GPU · ${esc(j.estimated_minutes)}m</td>
      <td><span class="pill warn">PendingApproval</span></td>
      <td style="display:flex;gap:6px;flex-wrap:wrap;">
        <button type="button" class="okbtn" data-approve-qjob="${esc(j.job_id)}">✓ Approve</button>
        <button type="button" class="danger" data-reject-qjob="${esc(j.job_id)}">✕ Reject</button>
      </td>
    </tr>`);
    const queuedRows = queued.map((j) => `<tr>
      <td><span class="badge">#${esc(j.position)}</span> <strong>${esc(j.name)}</strong> <span class="badge">${esc(j.cluster_id || "in-cluster-local")}</span><div class="mono" style="color:var(--muted);">${esc(j.job_id)}</div></td>
      <td><span class="badge ${j.expedited || j.priority_tier === "urgent" ? "ok" : ""}">${esc(j.priority_tier)}${j.expedited ? " " : ""}</span></td>
      <td class="mono">${esc(j.gpus)} GPU · ${esc(j.estimated_minutes)}m</td>
      <td class="mono"><strong>${esc(Number(j.score || 0).toFixed(2))}</strong> · ${j.state === "PausedByPreemption" ? '<span class="pill warn">Paused (Auto-Resume)</span>' : esc(j.state)}</td>
      <td>${!j.expedited ? `<button type="button" class="secondary" data-expedite-qjob="${esc(j.job_id)}">Expedite</button>` : '<span class="mono" style="color:var(--ok);">Expedited</span>'}</td>
    </tr>`);
    tb.innerHTML = [...pendingRows, ...queuedRows].join("");
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

function renderLlmVisual(kind, data) {
  const box = $("v31VisualArea");
  if (!box || !data) return;
  if (kind === "messages") {
    const reply = (data.content || []).map((c) => c.text || "").join("") || data.text || JSON.stringify(data);
    box.innerHTML = `<div class="chat-feed" style="max-height:220px;">
      <div class="chat-msg user">${esc($("pgPrompt").value)}</div>
      <div class="chat-msg bot"><strong>${esc(data.model || $("pgModel").value)}</strong> · <span class="mono" style="color:var(--muted);">${esc(data.usage?.input_tokens ?? "-")} in / ${esc(data.usage?.output_tokens ?? "-")} out tokens</span><div style="margin-top:5px;">${esc(reply)}</div></div>
    </div>`;
  } else if (kind === "rerank") {
    const rows = data.results || [];
    box.innerHTML = `<div class="score-card"><strong>RAG Rerank Relevance Scores</strong>
      <div class="score-bars" style="grid-template-columns:1fr;margin-top:8px;">
        ${rows.map((r, i) => `<div><div style="display:flex;justify-content:space-between;font-size:12px;"><span>#${i + 1} · ${esc(r.document?.text || ("Doc " + r.index))}</span><strong>${(Number(r.relevance_score || 0) * 100).toFixed(1)}%</strong></div><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, Math.round(Number(r.relevance_score || 0) * 100))}%"></div></div></div>`).join("")}
      </div></div>`;
  } else if (kind === "oom") {
    const rec = (data.recommendations || [])[0] || data.suggested_fix || "Reduce micro-batch size or enable ZeRO-3 / activation checkpointing.";
    box.innerHTML = `<div class="verdict-banner warn"><div><strong>Failure Diagnosis: ${esc(data.category || data.root_cause || "OOM Detected")}</strong><div style="font-size:12px;margin-top:2px;">${esc(data.summary || rec)}</div></div><span class="badge warn">Exit ${esc(data.exit_code ?? 137)}</span></div>
      ${data.suggested_command ? `<div class="chat-cli">${esc(data.suggested_command)}</div>` : ""}`;
  } else if (kind === "eval") {
    const cands = data.candidate_results || data.results || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>A/B Eval Winner: ${esc(data.winner || (cands[0]?.name || "Completed"))}</strong></div><span class="badge ok">${esc(data.status || "Completed")}</span></div>
      ${cands.length ? `<table><thead><tr><th>Candidate</th><th>Model</th><th>Pass Rate</th><th>Avg Latency</th><th>Cost</th></tr></thead><tbody>${cands.map((c) => `<tr><td><strong>${esc(c.name)}</strong></td><td class="mono">${esc(c.model)}</td><td class="mono">${esc(c.pass_rate_pct ?? c.score ?? "-")}%</td><td class="mono">${esc(c.avg_latency_ms ?? "-")} ms</td><td class="mono">${esc(c.estimated_cost_microcredits ?? "-")} µC</td></tr>`).join("")}</tbody></table>` : ""}`;
  } else if (kind === "deploy") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>HF Model Deployment Ready: ${esc(data.model_name || data.model_ref || "Deployed")}</strong><div style="font-size:12px;">Quant: ${esc(data.quantization || "auto")} · TP=${esc(data.tensor_parallel_size || 1)} · Est. VRAM ${esc(data.estimated_vram_gib || "-")} GiB</div></div><span class="badge ok">Registered /v1</span></div>`;
  }
}

function renderSchedVisual(kind, data) {
  const box = $("schedVisualArea");
  if (!box || !data) return;
  if (kind === "3d") {
    box.innerHTML = `<div class="kpi-grid" style="margin-bottom:0;">
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">3D Parallelism</div><div class="kpi-value" style="font-size:18px;">TP${esc(data.tp)} × PP${esc(data.pp)} × DP${esc(data.dp)}</div><div class="kpi-sub">ZeRO Stage ${esc(data.zero_stage ?? 2)}</div></div>
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">VRAM / GPU</div><div class="kpi-value" style="font-size:18px;">${esc(data.estimated_vram_per_gpu_gib ?? data.vram_per_gpu_gib ?? "-")} GiB</div><div class="kpi-sub">${esc(data.fits_in_vram === false ? "Exceeds VRAM" : "Fits cleanly")}</div></div>
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Est. MFU</div><div class="kpi-value" style="font-size:18px;">${esc(data.estimated_mfu_pct ?? "-")}%</div><div class="kpi-sub">${esc(data.gpu_sku || "")}</div></div>
    </div>`;
  } else if (kind === "sim") {
    const algos = data.comparisons || data.algorithms || [];
    const rows = Array.isArray(algos) ? algos : Object.entries(algos).map(([k, v]) => ({ algorithm: k, ...v }));
    box.innerHTML = rows.length ? `<table><thead><tr><th>Algorithm</th><th>Avg Wait (h)</th><th>Makespan (h)</th><th>Utilization</th></tr></thead><tbody>${rows.map((r) => `<tr><td><strong>${esc(r.algorithm || r.name)}</strong></td><td class="mono">${esc(r.avg_wait_hours ?? r.avg_wait_time ?? "-")}</td><td class="mono">${esc(r.makespan_hours ?? r.makespan ?? "-")}</td><td class="mono">${esc(r.gpu_utilization_pct ?? r.utilization_pct ?? "-")}%</td></tr>`).join("")}</tbody></table>` : "";
  } else if (kind === "partitions") {
    const parts = data.items || data.partitions || [];
    box.innerHTML = parts.length ? `<table><thead><tr><th>Partition</th><th>Algorithm</th><th>Max GPUs</th><th>Preemptible</th></tr></thead><tbody>${parts.map((p) => `<tr><td><strong>${esc(p.name)}</strong></td><td class="mono">${esc(p.algorithm || p.scheduler_algorithm)}</td><td class="mono">${esc(p.max_gpus_per_job ?? "-")}</td><td>${p.allow_preemption ? "Yes" : "No"}</td></tr>`).join("")}</tbody></table>` : "";
  } else if (kind === "grpo") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>GRPO / RLHF Colocation Plan</strong><div style="font-size:12px;">Actor/Rollout GPUs: ${esc(data.rollout_gpus ?? data.actor_gpus ?? "-")} · Ref/Critic GPUs: ${esc(data.ref_gpus ?? "-")} · Mode: ${esc(data.colocation_strategy || "hybrid")}</div></div><span class="badge ok">${esc(data.total_gpus ?? "-")} GPUs</span></div>`;
  }
}

function renderFinopsVisual(kind, data) {
  const box = $("finopsVisualArea");
  if (!box || !data) return;
  if (kind === "roi") {
    box.innerHTML = `<div class="kpi-grid" style="margin-bottom:0;">
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Recommendation</div><div class="kpi-value" style="font-size:18px;">${esc(data.recommendation || "Buy On-Prem")}</div></div>
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">Break-Even</div><div class="kpi-value" style="font-size:18px;">${esc(data.break_even_months ?? "-")} mo</div></div>
      <div class="kpi-card" style="padding:10px 12px;"><div class="kpi-label">3-Yr Savings</div><div class="kpi-value" style="font-size:18px;color:var(--ok);">${esc(data.savings_pct ?? "-")}%</div></div>
    </div>`;
  } else if (kind === "tool") {
    const decision = String(data.decision || (data.allowed ? "allow" : "deny")).toLowerCase();
    const cls = decision.includes("allow") ? "allow" : (decision.includes("hitl") || decision.includes("approv") ? "warn" : "deny");
    box.innerHTML = `<div class="verdict-banner ${cls}"><div><strong>Guardrail Decision: ${esc(decision.toUpperCase())}</strong><div style="font-size:12px;">${esc(data.reason || "Evaluated against tenant agent tool policy.")}</div></div><span class="badge">${esc(data.tool_name || "")}</span></div>`;
  } else if (kind === "dr") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Signed DR Snapshot Exported</strong><div class="mono" style="font-size:11px;">HMAC-SHA256: ${esc(String(data.signature || data.hmac_sha256 || "").slice(0, 28))}…</div></div><span class="badge ok">Verified</span></div>`;
  }
}

function renderIamVisual(kind, data) {
  const box = $("iamVisualArea");
  if (!box || !data) return;
  if (kind === "eval") {
    const ok = !!data.allowed;
    box.innerHTML = `<div class="verdict-banner ${ok ? "allow" : "deny"}"><div><strong>IAM Decision: ${ok ? "ALLOW ✓" : "DENY ✕"}</strong><div style="font-size:12px;">${esc(data.reason || (ok ? "Matched allow policy statement." : "Denied by explicit deny or default deny."))}</div></div><span class="mono">${esc(data.matched_rule || data.effect || "")}</span></div>`;
  } else if (kind === "roles") {
    const roles = data.roles || data.items || [];
    const list = Array.isArray(roles) ? roles : Object.entries(roles).map(([k, v]) => ({ name: k, ...(typeof v === "object" ? v : { description: v }) }));
    box.innerHTML = list.length ? `<table><thead><tr><th>Preset Role</th><th>Description / Permissions</th></tr></thead><tbody>${list.map((r) => `<tr><td><span class="badge">${esc(r.name || r.id)}</span></td><td style="font-size:12px;">${esc(r.description || (r.actions || r.scopes || []).join(", "))}</td></tr>`).join("")}</tbody></table>` : "";
  }
}

// --- Onboarding Quickstart Checklist State ---
const checklistState = { auth: false, stream: false, topo: false, alloc: false, team: false };
function markChecklistStep(key) {
  if (!key || !(key in checklistState)) return;
  checklistState[key] = true;
  updateOnboardingChecklist();
}
function updateOnboardingChecklist() {
  const card = $("onboardingChecklist");
  if (!card) return;
  if (localStorage.getItem("gp_checklist_dismissed") === "1") { card.style.display = "none"; return; }
  const map = { auth: "chkAuth", stream: "chkStream", topo: "chkTopo", alloc: "chkAlloc", team: "chkTeam" };
  let doneCount = 0;
  for (const [k, id] of Object.entries(map)) {
    const el = $(id);
    if (!el) continue;
    const isDone = !!checklistState[k];
    if (isDone) doneCount += 1;
    el.classList.toggle("done", isDone);
    const ico = el.querySelector("span");
    if (ico) ico.textContent = isDone ? "✓" : "○";
  }
  if ($("onboardProgress")) {
    $("onboardProgress").textContent = curLang === "ko"
      ? `${doneCount}/5 단계 완료`
      : `${doneCount}/5 steps completed`;
  }
  const body = $("onboardingChecklistBody");
  const tog = $("toggleChecklistBtn");
  if (body && tog && !body.dataset.userToggled) {
    const autoCollapse = doneCount >= 2;
    body.style.display = autoCollapse ? "none" : "grid";
    tog.textContent = autoCollapse ? "Expand" : "Collapse";
  }
}
$("toggleChecklistBtn")?.addEventListener("click", () => {
  const body = $("onboardingChecklistBody");
  const tog = $("toggleChecklistBtn");
  if (!body || !tog) return;
  body.dataset.userToggled = "1";
  const hidden = body.style.display === "none";
  body.style.display = hidden ? "grid" : "none";
  tog.textContent = hidden ? "Collapse" : "Expand";
});

// --- v4.5.0 Calm Prometheus/Grafana Telemetry Polling + Per-Server/GPU Drill-Down ---
let lastTopologyData = null;
let telemetryAbort = null;
let telemetryHistory = [];
let telemetryWindow = "1h";
let topoViewMode = "graph";
let selectedDrillNode = null;
let selectedDrillGpu = null;

function getWindowLimit() {
  if (telemetryWindow === "15m") return 30;
  if (telemetryWindow === "6h") return 180;
  if (telemetryWindow === "24h") return 240;
  return 90;
}

async function openServerGpuDrilldown(nodeName, gpuIndex = null) {
  const tok = getToken();
  if (!tok || !nodeName) return;
  selectedDrillNode = nodeName;
  selectedDrillGpu = gpuIndex;
  const panel = $("gpuDrilldownPanel");
  if (panel) panel.classList.add("open");
  // Highlight active server/GPU card
  document.querySelectorAll(".server-card").forEach((c) => c.classList.toggle("selected", c.dataset.serverCard === nodeName));
  document.querySelectorAll(".server-gpu-btn").forEach((b) => {
    const match = b.dataset.drillNode === nodeName && (gpuIndex === null ? b.dataset.drillGpu === "0" : Number(b.dataset.drillGpu) === Number(gpuIndex));
    b.classList.toggle("selected", match);
  });

  try {
    const data = await apiReq(
      "GET",
      `/api/v1/cluster-monitor/nodes/${encodeURIComponent(nodeName)}/history?window=${encodeURIComponent(telemetryWindow)}${getSelectedClusterParam("&")}`,
      tok
    );
    const curNode = data.current_node || (lastTopologyData?.zones || []).flatMap((z) => z.nodes || []).find((n) => n.node === nodeName) || {};
    const gpus = curNode.gpus || [];
    const gpuTabsEl = $("drillGpuTabs");
    if (gpuTabsEl) {
      gpuTabsEl.innerHTML = gpus.length
        ? gpus.map((g) => `<button type="button" class="time-pill ${Number(gpuIndex ?? 0) === Number(g.gpu_index) ? "active" : ""}" data-open-drill="${esc(nodeName)}" data-drill-gpu="${esc(g.gpu_index)}">GPU ${esc(g.gpu_index)}</button>`).join("")
        : `<span class="badge">CPU / Control Plane</span>`;
    }
    const ic = curNode.interconnect || {};
    const intra = curNode.intra_topology || {};
    if (gpus.length > 0) {
      const targetIdx = gpuIndex !== null ? Number(gpuIndex) : Number(gpus[0].gpu_index ?? 0);
      selectedDrillGpu = targetIdx;
      const gObj = gpus.find((g) => Number(g.gpu_index) === targetIdx) || gpus[0];
      const gSeries = (data.gpu_series && data.gpu_series[String(targetIdx)]) || [];
      $("drillTitle").textContent = `${nodeName} / GPU ${targetIdx} · ${gObj.gpu_sku || "GPU"}`;
      $("drillBadge").textContent = `${gObj.health_state || "IdleFree"} · ${gSeries.length} samples (${telemetryWindow})`;
      $("drillSpecs").innerHTML = `
        <span>Arch: <strong>${esc(gObj.architecture || "-")}</strong>${gObj.cuda_cc ? ` (CC ${esc(gObj.cuda_cc)})` : ""}</span>
        <span>VRAM: <strong>${esc(gObj.vram_used_gib ?? 0)} / ${esc(gObj.vram_total_gib ?? "-")} GiB</strong>${gObj.addressing_mode ? ` (${esc(gObj.addressing_mode)})` : ""}</span>
        <span>Compute: <strong>${esc(gObj.fp16_tflops ?? "-")} FP16 / ${esc(gObj.fp8_tflops ?? "-")} FP8 TFLOPS</strong></span>
        <span>Mem BW: <strong>${esc(gObj.mem_bw_gbps ?? "-")} GB/s</strong></span>
        <span>PCIe / NUMA: <strong class="mono">${esc(gObj.pcie_root || gObj.pci_bus_id || "-")}${gObj.numa_node !== undefined && gObj.numa_node !== null ? ` · NUMA ${gObj.numa_node}` : ""}</strong></span>
        <span>Fabric: <strong>${esc(fmtNicBadge(ic))}${ic.rdma_enabled ? " (RDMA)" : ""}${ic.observed ? " · ● Probed" : " · ○ Unprobed"}</strong></span>
        <span>Topology Source: <strong class="mono">${esc(intra.discovery_source || "k8s_dra_pcie_numa")}</strong></span>
        <span>Workload: <strong class="mono">${esc(gObj.pod_name || "Available for Scheduler")}</strong></span>
      `;
      const lastPt = gSeries[gSeries.length - 1] || gObj;
      $("drillUtilTitle").textContent = `GPU ${targetIdx} Compute (SM %) & VRAM Usage (%)`;
      $("drillUtilVal").textContent = `SM ${lastPt.sm_util_pct ?? 0}% · VRAM ${lastPt.vram_used_gib ?? 0}/${lastPt.vram_total_gib ?? gObj.vram_total_gib ?? "-"} GiB (${lastPt.vram_util_pct ?? 0}%)`;
      $("drillUtilLegend").innerHTML = `<span><span class="legend-dot" style="background:var(--accent);"></span>SM Util %</span><span><span class="legend-dot" style="background:#8b5cf6;"></span>VRAM Util %</span>`;
      renderSvgTimeSeries("drillUtilSvg", gSeries, [
        { key: "sm_util_pct", label: "SM Util", unit: "%", color: "var(--accent)", area: true },
        { key: "vram_util_pct", label: "VRAM", unit: "%", color: "#8b5cf6", area: false },
      ], { maxY: 100, unit: "%" });

      const maxW = Math.max(100, Number(gObj.tdp_w || 350));
      const pScale = 100 / maxW;
      $("drillThermTitle").textContent = `GPU ${targetIdx} Temperature (°C) & Power (W)`;
      $("drillThermVal").textContent = `${lastPt.temp_c ?? 0}°C · ${lastPt.power_w ?? 0}W / ${gObj.tdp_w ?? "-"}W`;
      $("drillThermLegend").innerHTML = `<span><span class="legend-dot" style="background:#ea580c;"></span>Temp (°C)</span><span><span class="legend-dot" style="background:#10b981;"></span>Power (W)</span>`;
      renderSvgTimeSeries("drillThermSvg", gSeries, [
        { key: "temp_c", label: "Temp", unit: "°C", color: "#ea580c", area: false },
        { key: "power_w", label: "Power", unit: "W", color: "#10b981", scale: pScale, area: true },
      ], { maxY: 100, unit: "", thresholds: [{ value: 82, color: "var(--bad)" }] });
    } else {
      const hSeries = data.host_series || [];
      const lastH = hSeries[hSeries.length - 1] || curNode;
      $("drillTitle").textContent = `${nodeName} · Host CPU & Memory (Control Plane / 0 GPU)`;
      $("drillBadge").textContent = `${curNode.status || "Ready"} · ${hSeries.length} samples (${telemetryWindow})`;
      $("drillSpecs").innerHTML = `
        <span>IP: <strong class="mono">${esc(curNode.internal_ip || "-")}</strong></span>
        <span>CPU: <strong>${esc(curNode.cpu_cores || "-")} cores (${esc(lastH.cpu_util_pct ?? 0)}%)</strong></span>
        <span>RAM: <strong>${esc(curNode.memory_gib || "-")} GiB (${esc(lastH.ram_util_pct ?? 0)}%)</strong></span>
        <span>Fabric: <strong>${esc(fmtNicBadge(ic))}${ic.observed ? " · ● Probed" : " · ○ Unprobed"}</strong></span>
      `;
      $("drillUtilTitle").textContent = `${nodeName} Host CPU & RAM Utilization (%)`;
      $("drillUtilVal").textContent = `CPU ${lastH.cpu_util_pct ?? 0}% · RAM ${lastH.ram_util_pct ?? 0}%`;
      $("drillUtilLegend").innerHTML = `<span><span class="legend-dot" style="background:var(--accent);"></span>CPU %</span><span><span class="legend-dot" style="background:#8b5cf6;"></span>RAM %</span>`;
      renderSvgTimeSeries("drillUtilSvg", hSeries, [
        { key: "cpu_util_pct", label: "CPU", unit: "%", color: "var(--accent)", area: true },
        { key: "ram_util_pct", label: "RAM", unit: "%", color: "#8b5cf6", area: false },
      ], { maxY: 100, unit: "%" });
      $("drillThermTitle").textContent = `GPU Accelerators`;
      $("drillThermVal").textContent = `0 GPUs (Control Plane)`;
      $("drillThermLegend").innerHTML = `<span>No GPUs installed on this control-plane host</span>`;
      $("drillThermSvg").innerHTML = `<text x="190" y="82" text-anchor="middle" fill="var(--muted)" font-size="11">Control Plane / CPU-only node (0 GPUs)</text>`;
    }
  } catch (err) {
    showToast(`Failed to load node history: ${err.message}`, "bad");
  }
}

function renderServerCardsGrid(allNodes) {
  const grid = $("serverCardsGrid");
  if (!grid) return;
  if ($("v45ServerCount")) $("v45ServerCount").textContent = `${allNodes.length} server(s)`;
  if (!allNodes.length) {
    grid.innerHTML = '<div style="color:var(--muted);font-size:12px;padding:12px;">No servers reporting telemetry yet.</div>';
    return;
  }
  grid.innerHTML = allNodes.map((n) => {
    const ic = n.interconnect || {};
    const gpus = n.gpus || [];
    const isSel = selectedDrillNode === n.node;
    const gpusHtml = gpus.length
      ? gpus.map((g) => {
          const gSel = isSel && Number(selectedDrillGpu ?? 0) === Number(g.gpu_index);
          const shortSku = String(g.gpu_sku || "GPU").replace("NVIDIA-", "");
          const vPct = g.vram_util_pct ?? (g.vram_total_gib > 0 ? Math.round((g.vram_used_gib / g.vram_total_gib) * 100) : 0);
          return `<button type="button" class="server-gpu-btn ${gSel ? "selected" : ""}" data-open-drill="${esc(n.node)}" data-drill-node="${esc(n.node)}" data-drill-gpu="${esc(g.gpu_index)}">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <span><strong class="mono">GPU ${esc(g.gpu_index)}</strong> · ${esc(shortSku)}</span>
              <span class="pill ${g.health_state === "Healthy" ? "ok" : (g.health_state === "CriticalFault" ? "bad" : "warn")}">${esc(g.allocated ? (g.pod_name || "Active") : "Free")}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--muted);">
              <span>SM <strong style="color:var(--text);">${esc(g.sm_util_pct)}%</strong> · VRAM <strong style="color:var(--text);">${esc(g.vram_used_gib)}/${esc(g.vram_total_gib)}G</strong></span>
              <span>${esc(g.temp_c)}°C · ${esc(g.power_w)}W</span>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">
              <div class="mini-bar"><div class="mini-bar-fill" style="width:${Math.min(100, Number(g.sm_util_pct || 0))}%"></div></div>
              <div class="mini-bar"><div class="mini-bar-fill vram" style="width:${Math.min(100, Number(vPct || 0))}%"></div></div>
            </div>
          </button>`;
        }).join("")
      : `<div class="mono" style="font-size:11px;color:var(--muted);padding:6px 0;">Control Plane / CPU-only (click to inspect CPU &amp; RAM history)</div>`;
    return `<div class="server-card ${isSel ? "selected" : ""}" data-server-card="${esc(n.node)}" data-open-drill="${esc(n.node)}">
      <div class="server-card-head">
        <div>
          <strong><span class="status-dot ${esc(n.status)}" style="margin-right:5px;"></span>${esc(n.node)}</strong>
          <div class="mono" style="font-size:10px;color:var(--muted);margin-top:2px;">${esc(n.internal_ip || "-")} · CPU ${esc(n.cpu_util_pct)}% · RAM ${esc(n.ram_util_pct)}%</div>
        </div>
        <span class="badge">${esc(fmtNicBadge(ic))}</span>
      </div>
      <div class="server-gpu-list">${gpusHtml}</div>
    </div>`;
  }).join("");
}

let lastFleetClusters = [];

function renderMultiClusterBar(clusters, activeCid) {
  const bar = $("multiClusterBar");
  if (!bar) return;
  if (!getToken()) {
    bar.style.display = "none";
    return;
  }
  bar.style.display = "flex";
  if (!clusters.length) {
    bar.innerHTML = `
      <div class="mc-bar-pills">
        <span class="mc-bar-label">Clusters</span>
        <span style="font-size:12.5px;color:var(--muted);">No Kubernetes clusters registered yet — register your first cluster via kubeconfig.</span>
      </div>
      <div class="mc-bar-actions">
        <button type="button" data-jump="clusters" style="padding:5px 11px;font-size:12px;">+ Register Cluster</button>
      </div>`;
    return;
  }
  const pillsHtml = clusters.map((c) => {
    const cid = String(c.id || "");
    const isAct = cid === activeCid;
    const stLow = String(c.status || "").toLowerCase();
    const isUnreach = stLow.includes("unreach") || stLow.includes("fail") || stLow.includes("error");
    const isConn = stLow.includes("connect") || stLow.includes("health") || stLow.includes("ready");
    const dotCls = isUnreach ? "err" : (isConn ? "" : "warn");
    const gpuMeta = isUnreach
      ? "Unreachable"
      : `${c.free_gpus ?? 0}/${c.total_gpus ?? 0} GPUs`;
    return `<button type="button" class="mc-pill ${isAct ? "active" : ""} ${isUnreach ? "unreach" : ""}" data-switch-fleet-cluster="${esc(cid)}" title="${esc(c.server || c.id)} (${esc(c.status || "Registered")})">
      <span class="mc-dot ${dotCls}"></span>
      <span>${esc(c.name || cid)}</span>
      <span class="mc-pill-meta">${esc(gpuMeta)}</span>
    </button>`;
  }).join("");
  bar.innerHTML = `
    <div class="mc-bar-pills">
      <span class="mc-bar-label">Clusters (${clusters.length})</span>
      ${pillsHtml}
    </div>
    <div class="mc-bar-actions">
      <button type="button" class="secondary" data-jump="overview" style="padding:4px 10px;font-size:11.5px;">Fleet</button>
      ${currentUserIsAdmin ? '<button type="button" class="secondary" data-jump="clusters" data-admin-only="1" style="padding:4px 10px;font-size:11.5px;">+ Add Cluster</button>' : ""}
    </div>`;
}

function syncClusterSelectControls(clusters, preferredCid = "") {
  const globalSel = $("globalClusterSelect");
  const prevGlobal = preferredCid || (globalSel?.value || "").trim();
  let chosenCid = "";
  if (clusters.length) {
    if (prevGlobal && clusters.some((c) => String(c.id) === prevGlobal)) {
      chosenCid = prevGlobal;
    } else {
      const def = clusters.find((c) => c.is_default) || clusters[0];
      chosenCid = String(def.id || "");
    }
    if (globalSel) {
      globalSel.innerHTML = clusters.map((c) => {
        const stTag = String(c.status || "").toLowerCase().includes("unreach") ? "Unreachable" : `${c.free_gpus ?? 0}/${c.total_gpus ?? 0} free`;
        return `<option value="${esc(c.id)}">${esc(c.name)} (${esc(stTag)})</option>`;
      }).join("");
      globalSel.value = chosenCid;
    }
  } else if (globalSel) {
    globalSel.innerHTML = '<option value="">No Cluster Registered</option>';
    globalSel.value = "";
  }

  if ($("v40TargetCluster")) {
    const prev = $("v40TargetCluster").value || "auto";
    const opts = ['<option value="auto">Auto — Best Eligible Cluster (Failover)</option>'].concat(
      clusters.map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (${esc(c.free_gpus ?? 0)}/${esc(c.total_gpus ?? 0)} free · ${esc(c.effective_role || "User")})</option>`)
    );
    $("v40TargetCluster").innerHTML = opts.join("");
    if ([...$("v40TargetCluster").options].some((o) => o.value === prev)) $("v40TargetCluster").value = prev;
  }

  ["schedJobCluster", "wsTargetCluster"].forEach((id) => {
    const el = $(id);
    if (!el) return;
    const prev = el.value || "";
    const opts = ['<option value="">Active Cluster</option>'].concat(
      clusters.map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (${esc(c.free_gpus ?? 0)}/${esc(c.total_gpus ?? 0)} free)</option>`)
    );
    el.innerHTML = opts.join("");
    if (prev && [...el.options].some((o) => o.value === prev)) el.value = prev;
  });

  renderMultiClusterBar(clusters, chosenCid);
  return chosenCid;
}

async function loadFleetOverview(silent = true) {
  const tok = getToken();
  const grid = $("fleetOverviewGrid");
  if (!tok || !grid) return;
  try {
    const res = await apiReq("GET", "/api/v1/clusters/fleet-summary", tok);
    const clusters = res.clusters || [];
    lastFleetClusters = clusters;
    const sum = res.summary || {};
    if ($("fleetOverviewSummary")) {
      $("fleetOverviewSummary").textContent = clusters.length
        ? `${sum.total_clusters || clusters.length} registered cluster(s) · ${sum.healthy_clusters ?? 0} reachable · ${sum.free_gpus ?? 0}/${sum.total_gpus ?? 0} GPUs free · ${sum.queued_jobs ?? 0} queued`
        : "No Kubernetes clusters registered yet. Register your first cluster via kubeconfig.";
    }
    const activeCid = syncClusterSelectControls(clusters);
    if (!clusters.length) {
      grid.innerHTML = `<div class="mc-empty-card" style="grid-column:1/-1;">
        <h4>No Clusters Registered Yet</h4>
        <div style="font-size:12.5px;margin-bottom:10px;">Register one or more Kubernetes clusters using kubeconfig to enable live telemetry, fabric topology, smart GPU allocation &amp; multi-cluster scheduling.</div>
        <button type="button" data-jump="clusters">+ Register First Cluster</button>
      </div>`;
      return;
    }
    grid.innerHTML = clusters.map((c) => {
      const stLow = String(c.status || "").toLowerCase();
      const isUnreach = stLow.includes("unreach") || stLow.includes("fail") || stLow.includes("error");
      const isActive = c.id === activeCid;
      const statusPill = isUnreach
        ? '<span class="pill bad">Unreachable</span>'
        : '<span class="pill ok">Connected</span>';
      const totalG = Number(c.total_gpus || 0);
      const freeG = Number(c.free_gpus || 0);
      const freePct = totalG > 0 ? Math.round((freeG / totalG) * 100) : 0;
      const skus = (c.gpu_skus && c.gpu_skus.length) ? c.gpu_skus : [isUnreach ? (c.last_error || "Network timeout") : (c.server || "Auto-probed")];
      const skuChips = skus.slice(0, 3).map((s) => `<span class="sku-chip" title="${esc(s)}">${esc(s)}</span>`).join("");
      return `<div class="fleet-card ${isActive ? "active-cls" : ""} ${isUnreach ? "unreachable" : ""}">
        <div class="fleet-card-head">
          <div class="fleet-card-title" title="${esc(c.server || c.id)}"><span class="mc-dot ${isUnreach ? "err" : ""}"></span><span>${esc(c.name)}</span> ${c.is_default ? '<span class="badge" style="font-size:10px;">Default</span>' : ""}</div>
          ${statusPill}
        </div>
        <div class="fleet-metrics">
          <div class="fleet-metric-box"><div class="fleet-metric-lbl">GPUs Free</div><div class="fleet-metric-val">${esc(freeG)} / ${esc(totalG)}</div></div>
          <div class="fleet-metric-box"><div class="fleet-metric-lbl">Total VRAM</div><div class="fleet-metric-val">${esc(c.total_vram_gib || 0)} GiB</div></div>
          <div class="fleet-metric-box"><div class="fleet-metric-lbl">Queue / Paused</div><div class="fleet-metric-val">${esc(c.queued_jobs || 0)} / ${esc(c.paused_jobs || 0)}</div></div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin-bottom:4px;"><span>GPU Availability</span><span class="mono">${freePct}% ready</span></div>
          <div class="or-gauge-track" style="margin-top:0;"><div class="or-gauge-fill ${isUnreach ? "bad" : (freePct >= 50 ? "ok" : "warn")}" style="width:${isUnreach ? 100 : freePct}%;"></div></div>
        </div>
        <div class="fleet-sku-row">
          ${skuChips}
          ${c.disk_pressure_nodes ? `<span class="badge bad" style="font-size:10px;">DiskPressure: ${esc(c.disk_pressure_nodes)}</span>` : ""}
        </div>
        <div class="fleet-card-foot">
          <span>Access: <strong style="color:var(--text);">${esc(c.effective_role)}</strong></span>
          <div style="display:flex;gap:6px;">
            <button type="button" class="secondary" style="padding:3.5px 10px;font-size:11.5px;" data-monitor-cluster="${esc(c.id)}">Telemetry</button>
            <button type="button" class="${isActive ? "secondary" : ""}" style="padding:3.5px 10px;font-size:11.5px;" data-switch-fleet-cluster="${esc(c.id)}">${isActive ? "Active" : "Select"}</button>
          </div>
        </div>
      </div>`;
    }).join("");
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

async function loadClusterList() {
  const tok = getToken();
  if (!tok) return;
  await loadFleetOverview(true);
}

function stopTelemetryStream() {
  if (telemetryAbort) {
    telemetryAbort.abort();
    telemetryAbort = null;
  }
  if (nocTimer) { clearInterval(nocTimer); nocTimer = null; }
  $("nocLiveDot")?.classList.remove("on");
  if ($("nocLiveLabel")) $("nocLiveLabel").textContent = "Paused";
}

async function startTelemetryStream() {
  const tok = getToken();
  if (!tok) return;
  const sec = Number($("nocRefreshInterval")?.value || "30");
  stopTelemetryStream();
  // Always load an immediate fresh snapshot on start
  await refreshClusterTopology(true);
  markChecklistStep("stream");
  if (selectedDrillNode) openServerGpuDrilldown(selectedDrillNode, selectedDrillGpu);
  if (sec <= 0) {
    if ($("nocLiveLabel")) $("nocLiveLabel").textContent = "Manual";
    return;
  }
  // Calm Grafana/Prometheus interval polling for 15s / 30s / 1m / 5m (low overhead!)
  if (sec >= 15) {
    $("nocLiveDot")?.classList.add("on");
    if ($("nocLiveLabel")) $("nocLiveLabel").textContent = `Auto · ${sec >= 60 ? (sec / 60) + "m" : sec + "s"}`;
    nocTimer = setInterval(async () => {
      if (!getToken()) { stopTelemetryStream(); return; }
      await refreshClusterTopology(true);
      if (selectedDrillNode && $("gpuDrilldownPanel")?.classList.contains("open")) {
        openServerGpuDrilldown(selectedDrillNode, selectedDrillGpu);
      }
    }, sec * 1000);
    return;
  }
  // Optional fast 3s Live SSE mode when explicitly selected
  telemetryAbort = new AbortController();
  const signal = telemetryAbort.signal;
  $("nocLiveDot")?.classList.add("on");
  if ($("nocLiveLabel")) $("nocLiveLabel").textContent = `Live SSE · ${sec}s`;

  const url = `/api/v1/cluster-monitor/stream/telemetry?interval_s=${encodeURIComponent(sec)}&max_events=240&auto_bootstrap=true&live_tick=true`;
  try {
    const res = await fetch(url, { headers: { Authorization: "Bearer " + tok }, signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const frames = buf.split("\\n\\n");
      buf = frames.pop() || "";
      for (const frame of frames) {
        const line = frame.split("\\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        const ev = JSON.parse(line.slice(6));
        if (Array.isArray(ev.history) && ev.history.length) {
          telemetryHistory = ev.history.slice(-240);
        } else if (ev.point) {
          telemetryHistory.push(ev.point);
          if (telemetryHistory.length > 240) telemetryHistory = telemetryHistory.slice(-240);
        }
        const merged = {
          cluster: ev.cluster,
          fabric_switches: ev.fabric_switches || [],
          inter_node_links: ev.inter_node_links || [],
          zones: ev.zones || [],
          history: telemetryHistory.slice(-getWindowLimit()),
        };
        if ($("nocLiveLabel")) $("nocLiveLabel").textContent = `Live SSE · ${sec}s · #${ev.seq}`;
        markChecklistStep("stream");
        renderClusterTopology(merged);
      }
    }
    if (!signal.aborted && Number($("nocRefreshInterval")?.value || "0") === 3 && getToken()) {
      setTimeout(() => startTelemetryStream(), 800);
    }
  } catch (err) {
    if (err.name === "AbortError") return;
    $("nocLiveDot")?.classList.remove("on");
    if ($("nocLiveLabel")) $("nocLiveLabel").textContent = "Reconnecting…";
    await refreshClusterTopology(true);
  }
}

const chartDataStore = {};

function bindChartHover(svgId) {
  const svg = $(svgId);
  if (!svg || svg.dataset.hoverBound) return;
  svg.dataset.hoverBound = "1";
  svg.addEventListener("mousemove", (ev) => {
    const st = chartDataStore[svgId];
    if (!st || !st.points || !st.points.length) return;
    const rect = svg.getBoundingClientRect();
    const relX = ((ev.clientX - rect.left) / Math.max(1, rect.width)) * st.W;
    const frac = Math.min(1, Math.max(0, (relX - st.padL) / Math.max(1, st.plotW)));
    const idx = st.points.length === 1 ? 0 : Math.round(frac * (st.points.length - 1));
    const pt = st.points[idx];
    const cx = st.points.length === 1 ? st.padL + st.plotW / 2 : st.padL + (idx / (st.points.length - 1)) * st.plotW;
    const ch = svg.querySelector(".hover-crosshair");
    if (ch) { ch.setAttribute("x1", cx.toFixed(1)); ch.setAttribute("x2", cx.toFixed(1)); ch.setAttribute("opacity", "0.85"); }
    const tip = $("chartTooltip");
    if (tip) {
      const ts = String(pt.ts || "").slice(11, 19);
      const rows = st.seriesList.map((s) => {
        const val = pt[s.key] ?? 0;
        return `<div style="display:flex;justify-content:space-between;gap:12px;"><span><span class="legend-dot" style="background:${s.color};"></span>${esc(s.label || s.key)}</span><strong>${esc(val)}${esc(s.unit ?? st.unit)}</strong></div>`;
      }).join("");
      tip.innerHTML = `<div class="mono" style="color:var(--muted);margin-bottom:4px;">${esc(ts)} UTC</div>${rows}`;
      tip.style.display = "block";
      tip.style.left = Math.min(window.innerWidth - 210, ev.clientX + 14) + "px";
      tip.style.top = Math.max(12, ev.clientY - 24) + "px";
    }
  });
  svg.addEventListener("mouseleave", () => {
    const ch = svg.querySelector(".hover-crosshair");
    if (ch) ch.setAttribute("opacity", "0");
    if ($("chartTooltip")) $("chartTooltip").style.display = "none";
  });
}

function renderSvgTimeSeries(svgId, points, seriesList, opts = {}) {
  const svg = $(svgId);
  if (!svg) return;
  const W = opts.width || 380, H = opts.height || 158, padL = 38, padR = 12, padT = 12, padB = 22;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const maxY = opts.maxY || 100;
  const unit = opts.unit || "";
  chartDataStore[svgId] = { points: points || [], seriesList, W, H, padL, plotW, unit };
  bindChartHover(svgId);
  if (!points || points.length === 0) {
    svg.innerHTML = `<text x="${W/2}" y="${H/2}" text-anchor="middle" fill="var(--muted)" font-size="11">Connecting to live telemetry stream…</text>`;
    return;
  }
  const gridLines = [0, 0.25, 0.5, 0.75, 1.0].map((frac) => {
    const y = (padT + plotH * (1 - frac)).toFixed(1);
    const val = Math.round(maxY * frac);
    return `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="var(--border)" stroke-width="1" stroke-dasharray="${frac === 0 ? "0" : "3 4"}" />`
      + `<text x="${padL - 6}" y="${Number(y) + 3}" text-anchor="end" fill="var(--muted)" font-size="9">${val}${unit}</text>`;
  }).join("");

  const threshLines = (opts.thresholds || []).map((th) => {
    const y = (padT + plotH * (1 - Math.min(1, Math.max(0, th.value / maxY)))).toFixed(1);
    return `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="${th.color}" stroke-width="1.2" stroke-dasharray="4 3" opacity="0.8" />`;
  }).join("");

  const n = points.length;
  const defsParts = [];
  const paths = seriesList.map((s, sIdx) => {
    const coords = points.map((pt, i) => {
      const x = n === 1 ? padL + plotW / 2 : padL + (i / (n - 1)) * plotW;
      const rawVal = Number(s.scale ? (pt[s.key] || 0) * s.scale : (pt[s.key] || 0));
      const y = padT + plotH * (1 - Math.min(1, Math.max(0, rawVal / maxY)));
      return [x, y];
    });
    const smoothPath = (pts) => {
      if (pts.length === 1) return `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
      let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[Math.max(0, i - 1)];
        const p1 = pts[i];
        const p2 = pts[i + 1];
        const p3 = pts[Math.min(pts.length - 1, i + 2)];
        const cp1x = p1[0] + (p2[0] - p0[0]) / 6;
        const cp1y = Math.max(padT, Math.min(padT + plotH, p1[1] + (p2[1] - p0[1]) / 6));
        const cp2x = p2[0] - (p3[0] - p1[0]) / 6;
        const cp2y = Math.max(padT, Math.min(padT + plotH, p2[1] - (p3[1] - p1[1]) / 6));
        d += ` C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
      }
      return d;
    };
    const lineD = smoothPath(coords);
    const gradId = `orGrad_${svgId}_${sIdx}`;
    let areaPath = "";
    if (s.area && coords.length > 1) {
      defsParts.push(`<linearGradient id="${gradId}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${s.color}" stop-opacity="0.32"/><stop offset="100%" stop-color="${s.color}" stop-opacity="0.01"/></linearGradient>`);
      areaPath = `<path fill="url(#${gradId})" d="${lineD} L ${coords[coords.length - 1][0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${coords[0][0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z" />`;
    }
    const lastPt = coords[coords.length - 1];
    const endDot = lastPt
      ? `<circle cx="${lastPt[0].toFixed(1)}" cy="${lastPt[1].toFixed(1)}" r="6" fill="${s.color}" opacity="0.22" /><circle cx="${lastPt[0].toFixed(1)}" cy="${lastPt[1].toFixed(1)}" r="3.2" fill="${s.color}" stroke="var(--surface)" stroke-width="1.3" />`
      : "";
    return `${areaPath}<path fill="none" stroke="${s.color}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" d="${lineD}" />${endDot}`;
  }).join("");

  const firstTs = String(points[0].ts || "").slice(11, 19);
  const midTs = String(points[Math.floor(n / 2)]?.ts || "").slice(11, 19);
  const lastTs = String(points[n - 1].ts || "").slice(11, 19);
  const xLabels = `<text x="${padL}" y="${H - 5}" fill="var(--muted)" font-size="9">${esc(firstTs)}</text>`
    + `<text x="${(padL + plotW/2).toFixed(1)}" y="${H - 5}" text-anchor="middle" fill="var(--muted)" font-size="9">${esc(midTs)}</text>`
    + `<text x="${W - padR}" y="${H - 5}" text-anchor="end" fill="var(--muted)" font-size="9">${esc(lastTs)}</text>`;
  const crosshair = `<line class="hover-crosshair" x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="var(--accent)" stroke-width="1.2" stroke-dasharray="3 3" opacity="0" />`;
  const defsXml = defsParts.length ? `<defs>${defsParts.join("")}</defs>` : "";
  svg.innerHTML = defsXml + gridLines + threshLines + paths + crosshair + xLabels;
}

function renderMonitoringCharts(points, cluster) {
  const pts = (points || []).slice(-getWindowLimit());
  $("v42ChartSamples").textContent = `${pts.length} samples · window ${telemetryWindow}`;
  const last = pts[pts.length - 1] || cluster || {};
  $("chSmVal").textContent = `${last.avg_sm_util_pct ?? 0}%`;
  $("chVramVal").textContent = `${last.used_vram_gib ?? 0} / ${last.total_vram_gib ?? 0} GiB (${last.vram_util_pct ?? 0}%)`;
  $("chThermVal").textContent = `${last.avg_temp_c ?? 0}°C · ${last.total_power_kw ?? 0} kW`;
  $("chAllocVal").textContent = `${last.allocated_gpus ?? 0} / ${last.total_gpus ?? 0} GPUs`;
  if ($("chNetVal")) {
    $("chNetVal").textContent = `IB ${last.ib_tx_gbps ?? 0}↑ / ${last.ib_rx_gbps ?? 0}↓ Gbps · NVLink ${last.nvlink_agg_gbps ?? 0} GB/s`;
  }

  renderSvgTimeSeries("chartSmSvg", pts, [
    { key: "avg_sm_util_pct", label: "Avg SM", unit: "%", color: "var(--accent)", area: true },
  ], { maxY: 100, unit: "%", thresholds: [{ value: 5, color: "var(--warn)" }, { value: 80, color: "var(--ok)" }] });

  renderSvgTimeSeries("chartVramSvg", pts, [
    { key: "vram_util_pct", label: "VRAM Util", unit: "%", color: "#8b5cf6", area: true },
  ], { maxY: 100, unit: "%" });

  renderSvgTimeSeries("chartThermalSvg", pts, [
    { key: "avg_temp_c", label: "Avg Temp", unit: "°C", color: "#ea580c", area: false },
    { key: "total_power_kw", label: "Power", unit: " kW", color: "var(--accent)", scale: 10, area: false },
  ], { maxY: 100, unit: "", thresholds: [{ value: 82, color: "var(--bad)" }] });

  const maxGpus = Math.max(4, Number(last.total_gpus || cluster?.total_gpus || 8));
  renderSvgTimeSeries("chartAllocSvg", pts, [
    { key: "allocated_gpus", label: "Allocated", unit: " GPU", color: "var(--ok)", area: true },
    { key: "warning_gpus", label: "Warnings", unit: "", color: "var(--warn)", area: false },
    { key: "pending_queue_depth", label: "Queue", unit: "", color: "var(--muted)", area: false },
  ], { maxY: maxGpus, unit: "" });

  const maxBw = Math.max(400, ...pts.map((p) => Math.max(Number(p.ib_tx_gbps || 0), Number(p.ib_rx_gbps || 0), Number(p.nvlink_agg_gbps || 0) / 5)));
  renderSvgTimeSeries("chartNetSvg", pts, [
    { key: "ib_tx_gbps", label: "IB TX", unit: " Gbps", color: "#7c3aed", area: true },
    { key: "ib_rx_gbps", label: "IB RX", unit: " Gbps", color: "#0ea5e9", area: false },
    { key: "nvlink_agg_gbps", label: "NVLink", unit: " GB/s", color: "#10b981", scale: 0.2, area: false },
  ], { width: 760, height: 145, maxY: Math.ceil(maxBw / 100) * 100, unit: "G" });
}

function renderTelemetryNodesTable(allNodes) {
  const tb = $("telemetryNodesBody");
  if (!tb) return;
  if (!allNodes.length) {
    tb.innerHTML = '<tr><td colspan="7" style="color:var(--muted);">No nodes reporting telemetry.</td></tr>';
    return;
  }
  tb.innerHTML = allNodes.map((n) => {
    const ic = n.interconnect || {};
    const isIb = ic.rdma_enabled || String(ic.protocol || "").toUpperCase().includes("INFINIBAND");
    return `<tr style="cursor:pointer;" data-open-drill="${esc(n.node)}">
      <td><strong>${esc(n.node)}</strong><div class="mono" style="color:var(--muted);">${esc(n.zone)} / ${esc(n.rack)}</div></td>
      <td><span class="badge" style="${isIb ? "background:rgba(124,58,237,0.14);color:#7c3aed;" : ""}">${esc(fmtNicBadge(ic))}</span><div class="mono" style="color:var(--muted);margin-top:2px;">${ic.observed ? "● Probed" : "○ Unprobed"}${ic.tx_gbps || ic.rx_gbps ? ` · ↑${esc(ic.tx_gbps ?? 0)}G ↓${esc(ic.rx_gbps ?? 0)}G` : ""}</div></td>
      <td><span class="mono">${esc(n.nvlink_fabric || "PCIe")}</span></td>
      <td class="mono">${esc(n.allocated_gpus)}/${esc(n.gpu_count)}</td>
      <td class="mono"><strong>${esc(n.avg_sm_util_pct)}%</strong></td>
      <td class="mono">${esc(n.avg_temp_c)}°C · ${(Number(n.total_power_watts || 0)/1000).toFixed(2)}kW</td>
      <td><span class="pill ${pillClass(n.status)}">${esc(n.status)}</span></td>
    </tr>`;
  }).join("");
}

function switchTopoView(view) {
  topoViewMode = view;
  document.querySelectorAll(".topo-view-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-tview") === view));
  $("topoView-graph").style.display = view === "graph" ? "" : "none";
  $("topoView-cards").style.display = view === "cards" ? "" : "none";
  $("topoView-matrix").style.display = view === "matrix" ? "" : "none";
  if (lastTopologyData) {
    if (view === "graph") renderVisualFabricSvg(lastTopologyData);
    if (view === "matrix") renderTopoMatrix(lastTopologyData);
  }
}

function renderVisualFabricSvg(topo) {
  const wrap = $("fabricSvgWrap");
  if (!wrap) return;
  const allNodes = (topo?.zones || []).flatMap((z) => z.nodes || []);
  const switches = topo?.fabric_switches || [];
  const links = topo?.inter_node_links || [];
  if (!allNodes.length) {
    wrap.innerHTML = '<div style="padding:24px;text-align:center;color:var(--muted);">No cluster nodes discovered yet. Streaming auto-bootstrap will populate nodes automatically, or click <strong>Sync K8s</strong>.</div>';
    return;
  }

  // Compute adaptive per-node widths so 6-GPU and 8-GPU nodes have generous room (never squished!)
  const nodeGap = 24, padX = 20;
  const nodeWidths = allNodes.map((n) => {
    const gc = (n.gpus || []).length;
    if (gc >= 5) return 388;
    if (gc >= 3) return 348;
    return 304;
  });
  const nodesTotalW = nodeWidths.reduce((a, b) => a + b, 0) + Math.max(0, allNodes.length - 1) * nodeGap;
  const totalW = Math.max(980, nodesTotalW + padX * 2);
  const maxRows = allNodes.reduce((mx, n) => {
    const gc = (n.gpus || []).length;
    return Math.max(mx, gc > 4 ? 2 : 1);
  }, 1);
  const swY = 18, swH = 58, nodeY = 160;
  const nodeH = maxRows === 2 ? 320 : 254;
  const totalH = nodeY + nodeH + 22;

  const swPos = {};
  const swW = 290;
  const swTotalW = switches.length * swW + Math.max(0, switches.length - 1) * 44;
  const swStartX = Math.max(padX, (totalW - swTotalW) / 2);
  switches.forEach((sw, i) => {
    const x = swStartX + i * (swW + 44);
    swPos[sw.id] = { x, y: swY, cx: x + swW / 2, bottomY: swY + swH, sw };
  });

  const nodePos = {};
  let curNodeX = Math.max(padX, (totalW - nodesTotalW) / 2);
  allNodes.forEach((n, i) => {
    const w = nodeWidths[i];
    nodePos[n.node] = { x: curNodeX, y: nodeY, w, cx: curNodeX + w / 2, topY: nodeY, node: n };
    curNodeX += w + nodeGap;
  });

  // 1) Draw Spine Switches
  const swSvg = switches.map((sw) => {
    const p = swPos[sw.id];
    const isIb = sw.rdma_enabled || String(sw.protocol || "").toUpperCase().includes("INFINIBAND");
    const stroke = isIb ? "#7c3aed" : "#0d9488";
    const fill = isIb ? "rgba(124,58,237,0.10)" : "rgba(13,148,136,0.10)";
    return `<g class="fabric-clickable" data-svg-switch="${esc(sw.id)}">
      <rect x="${p.x}" y="${p.y}" width="${swW}" height="${swH}" rx="11" fill="${fill}" stroke="${stroke}" stroke-width="2" />
      <text x="${p.cx}" y="${p.y + 22}" text-anchor="middle" fill="var(--text)" font-size="13" font-weight="700">${isIb ? "" : ""} ${esc(sw.name)}</text>
      <text x="${p.cx}" y="${p.y + 40}" text-anchor="middle" fill="${stroke}" font-size="11" font-weight="600">${esc(sw.protocol)}${Number(sw.max_port_gbps || 0) > 0 ? ` · ${esc(sw.max_port_gbps)} Gbps` : " · Unprobed"} · ${esc(sw.connected_nodes)} Nodes</text>
      <text x="${p.cx}" y="${p.y + 53}" text-anchor="middle" fill="var(--muted)" font-size="10">Aggregate: ↑${esc(sw.total_tx_gbps)} Gbps · ↓${esc(sw.total_rx_gbps)} Gbps</text>
    </g>`;
  }).join("");

  // 2) Draw Inter-Node Fabric Links (IB NDR vs Ethernet) with Bandwidth Pill Badges
  const linkSvg = links.map((lk) => {
    const s = swPos[lk.source], t = nodePos[lk.target];
    if (!s || !t) return "";
    const isIb = lk.rdma_enabled || String(lk.protocol || "").toUpperCase().includes("INFINIBAND");
    const color = isIb ? "#7c3aed" : "#0d9488";
    const dash = isIb ? "" : 'stroke-dasharray="7 5"';
    const width = isIb ? 3.4 : 2.2;
    const midY = (s.bottomY + t.topY) / 2;
    const midX = (s.cx + t.cx) / 2;
    const d = `M ${s.cx} ${s.bottomY} C ${s.cx} ${midY}, ${t.cx} ${midY}, ${t.cx} ${t.topY}`;
    const spdTxt = Number(lk.bandwidth_gbps || 0) > 0 ? `${lk.bandwidth_gbps}G` : "Unprobed";
    const ifaceTxt = lk.interface ? ` (${lk.interface})` : "";
    const label = `${isIb ? "IB/RDMA" : "Eth"}${ifaceTxt} ${spdTxt}` + ((lk.tx_gbps || lk.rx_gbps) ? ` · ↑${lk.tx_gbps}G ↓${lk.rx_gbps}G` : "");
    return `<g class="fabric-clickable" data-svg-link="${esc(lk.id)}">
      <path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" ${dash} />
      <circle cx="${s.cx}" cy="${s.bottomY}" r="3.5" fill="${color}" />
      <circle cx="${t.cx}" cy="${t.topY}" r="3.5" fill="${color}" />
      <rect x="${midX - 78}" y="${midY - 12}" width="156" height="22" rx="11" fill="var(--surface)" stroke="${color}" stroke-width="1.2" />
      <text x="${midX}" y="${midY + 3}" text-anchor="middle" fill="${color}" font-size="10" font-weight="700">${esc(label)}</text>
    </g>`;
  }).join("");

  // 3) Draw Structural Node Chassis + Clean GPU-to-GPU Interconnect Wiring + Minimal Click-to-Inspect Chips (v4.17.0)
  const nodesSvg = allNodes.map((n) => {
    const p = nodePos[n.node];
    const nodeW = p.w;
    const gpus = n.gpus || [];
    const intra = n.intra_topology || { mode: "pcie_dual_socket", links: [] };
    const mode = intra.mode || "pcie_dual_socket";
    const statusColor = n.ready ? "var(--ok)" : "var(--bad)";

    // Balanced grid: 1-4 GPUs -> 1 row; 5-6 GPUs -> 2x3; 7-8 GPUs -> 2x4
    const cols = gpus.length <= 4 ? Math.max(1, gpus.length) : Math.ceil(gpus.length / 2);
    const colGap = gpus.length >= 7 ? 10 : 12;
    const rowGap = 34; // clean vertical channel for GPU-to-GPU interconnect bridges & badges
    const chipW = Math.min(132, Math.floor((nodeW - 28 - (cols - 1) * colGap) / cols));
    const chipH = 54;
    const gridW = cols * chipW + (cols - 1) * colGap;
    const gridStartX = p.x + Math.floor((nodeW - gridW) / 2);
    const gpuTopY = p.y + 124;
    const gpuCenters = gpus.map((g, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      const gx = gridStartX + col * (chipW + colGap);
      const gy = gpuTopY + row * (chipH + rowGap);
      return { g, idx, row, col, x: gx, y: gy, cx: gx + chipW / 2, cy: gy + chipH / 2, topY: gy, bottomY: gy + chipH, leftX: gx, rightX: gx + chipW };
    });

    // Draw Intra-Node Interconnect Bus & Explicit GPU-to-GPU Links
    let wiringSvg = "";
    const busY = p.y + 76;
    if (gpus.length === 0) {
      wiringSvg += `<rect x="${p.x + 14}" y="${busY + 4}" width="${nodeW - 28}" height="${nodeH - 118}" rx="10" fill="var(--bg)" stroke="var(--border-strong)" stroke-dasharray="5 4" stroke-width="1.3" />`
        + `<text x="${p.cx}" y="${busY + 48}" text-anchor="middle" fill="var(--text)" font-size="12" font-weight="700">${esc(n.nvlink_fabric || "Control Plane / CPU Node")}</text>`
        + `<text x="${p.cx}" y="${busY + 70}" text-anchor="middle" fill="var(--muted)" font-size="10.5">CPU ${esc(n.cpu_cores || "-")} cores (${esc(n.cpu_util_pct)}%) · RAM ${esc(n.memory_gib || "-")} GiB (${esc(n.ram_util_pct)}%)</text>`
        + `<text x="${p.cx}" y="${busY + 94}" text-anchor="middle" fill="var(--ok)" font-size="10.5" font-weight="600">${esc((n.pods || []).length)} Running Pods (${esc(n.k8s_version || "K8s")})</text>`;
    } else if (gpus.length === 1) {
      const rawSwLbl = String((intra.switches && intra.switches[0]?.label) || n.nvlink_fabric || "PCIe GPU Bus")
        .replace(/Unified Memory Coherent Fabric \\(ATS[^)]*\\)/i, "Unified Memory Fabric (ATS)");
      const swLbl = rawSwLbl.length > 35 ? `${rawSwLbl.slice(0, 34)}…` : rawSwLbl;
      wiringSvg += `<rect x="${p.x + 14}" y="${busY}" width="${nodeW - 28}" height="24" rx="7" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.3" />`
        + `<text x="${p.cx}" y="${busY + 15}" text-anchor="middle" fill="var(--ok)" font-size="10" font-weight="700">${esc(swLbl)}</text>`
        + `<line x1="${gpuCenters[0].cx}" y1="${busY + 24}" x2="${gpuCenters[0].cx}" y2="${gpuCenters[0].topY}" stroke="var(--ok)" stroke-width="2.2" />`;
    } else if (mode === "nvlink_cube_mesh") {
      // NVIDIA DGX-1 Hybrid Cube-Mesh (8x V100-SXM2 NVLink 2.0 300 GB/s)
      wiringSvg += `<rect x="${p.x + 14}" y="${busY}" width="${nodeW - 28}" height="24" rx="7" fill="rgba(37,99,235,0.13)" stroke="#2563eb" stroke-width="1.5" />`
        + `<text x="${p.cx}" y="${busY + 15}" text-anchor="middle" fill="#2563eb" font-size="10.5" font-weight="700">NVLink 2.0 Hybrid Cube-Mesh · 300 GB/s</text>`;
      // Drop lines from crossbar to top row
      gpuCenters.filter((gc) => gc.row === 0).forEach((gc) => {
        wiringSvg += `<line x1="${gc.cx}" y1="${busY + 24}" x2="${gc.cx}" y2="${gc.topY}" stroke="#2563eb" stroke-width="2" />`;
      });
      // Horizontal NVLink intra-quad connectors within each row
      for (let r = 0; r < 2; r++) {
        const rowGpus = gpuCenters.filter((gc) => gc.row === r);
        for (let c = 0; c < rowGpus.length - 1; c++) {
          const a = rowGpus[c], b = rowGpus[c + 1];
          wiringSvg += `<line x1="${a.rightX}" y1="${a.cy}" x2="${b.leftX}" y2="${b.cy}" stroke="#2563eb" stroke-width="2.6" />`;
        }
      }
      // Vertical NVLink cross-quad bridges (0<->4, 1<->5, 2<->6, 3<->7) + centered pill badge
      const row0 = gpuCenters.filter((gc) => gc.row === 0);
      const row1 = gpuCenters.filter((gc) => gc.row === 1);
      for (let c = 0; c < Math.min(row0.length, row1.length); c++) {
        wiringSvg += `<line x1="${row0[c].cx}" y1="${row0[c].bottomY}" x2="${row1[c].cx}" y2="${row1[c].topY}" stroke="#7c3aed" stroke-width="2.2" />`;
      }
      if (row0.length && row1.length) {
        const midY = (row0[0].bottomY + row1[0].topY) / 2;
        wiringSvg += `<rect x="${p.cx - 86}" y="${midY - 9}" width="172" height="18" rx="9" fill="var(--surface)" stroke="#7c3aed" stroke-width="1.1" />`
          + `<text x="${p.cx}" y="${midY + 3}" text-anchor="middle" fill="#7c3aed" font-size="9" font-weight="700">NV2 100G (Quad) · NV1 50G (Cross)</text>`;
      }
    } else if (mode === "nvswitch_full_mesh") {
      wiringSvg += `<rect x="${p.x + 14}" y="${busY}" width="${nodeW - 28}" height="24" rx="7" fill="rgba(37,99,235,0.14)" stroke="#2563eb" stroke-width="1.6" />`
        + `<text x="${p.cx}" y="${busY + 15}" text-anchor="middle" fill="#2563eb" font-size="10.5" font-weight="700">${esc(n.nvlink_fabric || "NVSwitch Full-Mesh · 900 GB/s")}</text>`;
      const row0 = gpuCenters.filter((gc) => gc.row === 0);
      const row1 = gpuCenters.filter((gc) => gc.row === 1);
      row0.forEach((gc) => {
        wiringSvg += `<line x1="${gc.cx}" y1="${busY + 24}" x2="${gc.cx}" y2="${gc.topY}" stroke="#2563eb" stroke-width="2.2" />`;
      });
      if (row1.length) {
        const midY = (row0[0].bottomY + row1[0].topY) / 2;
        wiringSvg += `<line x1="${row0[0].cx}" y1="${midY}" x2="${row0[row0.length - 1].cx}" y2="${midY}" stroke="#2563eb" stroke-width="2.2" />`;
        row0.forEach((gc) => { wiringSvg += `<line x1="${gc.cx}" y1="${gc.bottomY}" x2="${gc.cx}" y2="${midY}" stroke="#2563eb" stroke-width="1.8" />`; });
        row1.forEach((gc) => { wiringSvg += `<line x1="${gc.cx}" y1="${midY}" x2="${gc.cx}" y2="${gc.topY}" stroke="#2563eb" stroke-width="1.8" />`; });
        wiringSvg += `<rect x="${p.cx - 66}" y="${midY - 9}" width="132" height="18" rx="9" fill="var(--surface)" stroke="#2563eb" stroke-width="1.1" />`
          + `<text x="${p.cx}" y="${midY + 3}" text-anchor="middle" fill="#2563eb" font-size="9" font-weight="700">NV18 All-to-All · 900 GB/s</text>`;
      }
    } else if (mode === "nvlink_pairwise") {
      wiringSvg += `<rect x="${p.x + 14}" y="${busY}" width="${nodeW - 28}" height="22" rx="6" fill="var(--bg)" stroke="var(--border-strong)" stroke-width="1.2" />`
        + `<text x="${p.cx}" y="${busY + 14}" text-anchor="middle" fill="var(--muted)" font-size="9.5" font-weight="600">PCIe Gen5 Cross-Bridge (PXB · 64 GB/s)</text>`;
      for (const gc of gpuCenters) {
        if (gc.row === 0) wiringSvg += `<line x1="${gc.cx}" y1="${busY + 22}" x2="${gc.cx}" y2="${gc.topY}" stroke="var(--border-strong)" stroke-width="1.4" stroke-dasharray="3 2" />`;
      }
      for (let pair = 0; pair < gpuCenters.length - 1; pair += 2) {
        const g1 = gpuCenters[pair], g2 = gpuCenters[pair + 1];
        if (g1.row === g2.row) {
          const midX = (g1.cx + g2.cx) / 2;
          const bY = g1.topY - 8;
          wiringSvg += `<path d="M ${g1.cx} ${g1.topY} Q ${midX} ${bY - 10}, ${g2.cx} ${g2.topY}" fill="none" stroke="#2563eb" stroke-width="2.6" />`
            + `<rect x="${midX - 36}" y="${bY - 15}" width="72" height="14" rx="7" fill="var(--surface)" stroke="#2563eb" stroke-width="1.1" />`
            + `<text x="${midX}" y="${bY - 5}" text-anchor="middle" fill="#2563eb" font-size="8.5" font-weight="700">NV4 600G</text>`;
        }
      }
    } else {
      // Multi-GPU PCIe Gen5 / DRA PCIe Root & NUMA Topology (e.g. blackwell 6x RTX PRO 6000)
      const isDra = intra.discovery_source === "k8s_dra_pcie_numa";
      const numaSet = [...new Set(gpus.map((g) => g.numa_node).filter((x) => x !== null && x !== undefined))];
      const draSwitches = (intra.switches || []).map((s) => String(s.label || s.id || "").replace("DRA PCIe Root ", "DRA ").replace(" (64 GB/s)", ""));
      const singleNuma = isDra && numaSet.length === 1;
      const singleRoot = singleNuma && draSwitches.length <= 1;
      const halfW = Math.floor((nodeW - 64) / 2);
      const s0X = p.x + 14, s1X = p.x + nodeW - 14 - halfW;
      const sysMidX = (s0X + halfW + s1X) / 2;
      if (singleRoot) {
        const rootLbl = draSwitches[0] ? `${draSwitches[0]} · NUMA ${numaSet[0]} (PIX 64G)` : `DRA PCIe5 Root · NUMA ${numaSet[0]} (PIX 64G)`;
        wiringSvg += `<rect x="${p.x + 14}" y="${busY}" width="${nodeW - 28}" height="24" rx="7" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.3" />`
          + `<text x="${p.cx}" y="${busY + 15}" text-anchor="middle" fill="var(--ok)" font-size="10" font-weight="700">${esc(rootLbl)}</text>`;
      } else {
        const leftLbl = singleNuma
          ? `${draSwitches[0] || "DRA Root 0"} · N${numaSet[0]} (PIX)`
          : `${isDra ? "DRA " : ""}NUMA ${numaSet[0] ?? 0} · PCIe5 (PIX 64G)`;
        const rightLbl = singleNuma
          ? `${draSwitches[1] || "DRA Root 1"} · N${numaSet[0]} (PIX)`
          : `${isDra ? "DRA " : ""}NUMA ${numaSet[1] ?? 1} · PCIe5 (PIX 64G)`;
        const bridgeLbl = singleNuma ? "PHB 48G" : "SYS 32G";
        wiringSvg += `<rect x="${s0X}" y="${busY}" width="${halfW}" height="24" rx="6" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.3" />`
          + `<text x="${s0X + halfW/2}" y="${busY + 15}" text-anchor="middle" fill="var(--ok)" font-size="9.5" font-weight="700">${esc(leftLbl)}</text>`
          + `<rect x="${s1X}" y="${busY}" width="${halfW}" height="24" rx="6" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.3" />`
          + `<text x="${s1X + halfW/2}" y="${busY + 15}" text-anchor="middle" fill="var(--ok)" font-size="9.5" font-weight="700">${esc(rightLbl)}</text>`
          + `<line x1="${s0X + halfW}" y1="${busY + 12}" x2="${s1X}" y2="${busY + 12}" stroke="#64748b" stroke-width="2" stroke-dasharray="3 2" />`
          + `<text x="${sysMidX}" y="${busY + 8}" text-anchor="middle" fill="var(--muted)" font-size="8" font-weight="700">${bridgeLbl}</text>`;
      }

      const row0 = gpuCenters.filter((gc) => gc.row === 0);
      const row1 = gpuCenters.filter((gc) => gc.row === 1);
      if (row1.length === 0) {
        // Single row: connect cleanly to root bus(es) + horizontal PIX/PHB links
        const half = Math.max(1, Math.floor(row0.length / 2));
        row0.forEach((gc, idx) => {
          const srcX = singleRoot ? gc.cx : (idx < half ? (s0X + halfW / 2) : (s1X + halfW / 2));
          wiringSvg += `<line x1="${srcX}" y1="${busY + 24}" x2="${gc.cx}" y2="${gc.topY}" stroke="${singleRoot ? "var(--ok)" : "#64748b"}" stroke-width="1.6" />`;
        });
        for (let c = 0; c < row0.length - 1; c++) {
          const sameDom = singleRoot || ((c < half) === (c + 1 < half));
          wiringSvg += `<line x1="${row0[c].rightX}" y1="${row0[c].cy}" x2="${row0[c + 1].leftX}" y2="${row0[c + 1].cy}" stroke="${sameDom ? "var(--ok)" : "#94a3b8"}" stroke-width="${sameDom ? 2 : 1.4}" ${sameDom ? "" : 'stroke-dasharray="3 2"'} />`;
        }
      } else {
        // 2 rows (e.g. 6 GPUs): clean bus trunks & honest peer badges
        row0.forEach((gc) => {
          wiringSvg += `<line x1="${gc.cx}" y1="${busY + 24}" x2="${gc.cx}" y2="${gc.topY}" stroke="var(--ok)" stroke-width="1.6" />`;
        });
        for (let c = 0; c < row0.length - 1; c++) {
          wiringSvg += `<line x1="${row0[c].rightX}" y1="${row0[c].cy}" x2="${row0[c + 1].leftX}" y2="${row0[c + 1].cy}" stroke="var(--ok)" stroke-width="2" />`;
        }
        for (let c = 0; c < row1.length - 1; c++) {
          wiringSvg += `<line x1="${row1[c].rightX}" y1="${row1[c].cy}" x2="${row1[c + 1].leftX}" y2="${row1[c + 1].cy}" stroke="var(--ok)" stroke-width="2" />`;
        }
        const midY = (row0[0].bottomY + row1[0].topY) / 2;
        for (let c = 0; c < Math.min(row0.length, row1.length); c++) {
          wiringSvg += `<line x1="${row0[c].cx}" y1="${row0[c].bottomY}" x2="${row1[c].cx}" y2="${row1[c].topY}" stroke="${singleRoot ? "var(--ok)" : "#94a3b8"}" stroke-width="1.5" ${singleRoot ? "" : 'stroke-dasharray="4 3"'} />`;
        }
        const peerBadge = singleRoot
          ? "Shared PCIe Root: PIX 64G (All Peers)"
          : (singleNuma ? "Same Root: PIX 64G · Host Bridge: PHB 48G" : "Intra-Group: PIX 64G · Cross: SYS 32G");
        const badgeW = singleRoot ? 186 : 196;
        wiringSvg += `<rect x="${p.cx - badgeW / 2}" y="${midY - 9}" width="${badgeW}" height="18" rx="9" fill="var(--surface)" stroke="var(--border-strong)" stroke-width="1.1" />`
          + `<text x="${p.cx}" y="${midY + 3}" text-anchor="middle" fill="var(--muted)" font-size="9" font-weight="700">${peerBadge}</text>`;
      }
    }

    // Minimal, Clean Architectural GPU Chips (NO noisy SM/VR/W bars — click any GPU to inspect full live metrics!)
    const chipsSvg = gpuCenters.map((gc) => {
      const g = gc.g;
      const isMig = !!g.mig_profile;
      const hColor = g.health_state === "Healthy" ? "var(--ok)" : (g.health_state === "CriticalFault" ? "var(--bad)" : (g.health_state === "IdleFree" ? "var(--border-strong)" : "var(--warn)"));
      const stateTxt = g.allocated ? "Active" : (isMig ? "MIG" : "Free");
      const stateFill = g.allocated ? "var(--accent)" : (isMig ? "#7c3aed" : "var(--ok)");
      const vramLbl = `${Number(g.vram_total_gib || 0).toFixed(Number(g.vram_total_gib || 0) % 1 ? 1 : 0)}G`;
      const numaLbl = g.numa_node !== null && g.numa_node !== undefined ? ` · N${g.numa_node}` : "";
      const chipAction = isMig ? "slice" : (chipW >= 104 ? "inspect ↗" : "↗");
      return `<g class="fabric-clickable" data-svg-node="${esc(n.node)}" data-svg-gpu="${esc(g.gpu_index)}">
        <title>Click to inspect ${esc(n.node)}/GPU ${esc(g.gpu_index)} (${esc(g.gpu_sku)}) — SM ${esc(g.sm_util_pct)}% · VRAM ${esc(g.vram_used_gib)}/${esc(g.vram_total_gib)}G · ${esc(g.temp_c)}°C · ${esc(g.power_w)}W</title>
        <rect x="${gc.x}" y="${gc.y}" width="${chipW}" height="${chipH}" rx="8" fill="var(--bg)" stroke="${g.allocated ? "var(--accent)" : "var(--border-strong)"}" stroke-width="${g.allocated ? 1.5 : 1.2}" />
        <rect x="${gc.x}" y="${gc.y}" width="${chipW}" height="4" rx="2" fill="${hColor}" />
        <text x="${gc.x + 7}" y="${gc.y + 21}" fill="var(--text)" font-size="11" font-weight="700">GPU ${esc(g.gpu_index)}</text>
        <text x="${gc.x + chipW - 7}" y="${gc.y + 21}" text-anchor="end" fill="${stateFill}" font-size="9" font-weight="700">● ${esc(stateTxt)}</text>
        <text x="${gc.x + 7}" y="${gc.y + 40}" fill="var(--muted)" font-size="9.5" font-weight="600">${esc(vramLbl)}${esc(numaLbl)}</text>
        <text x="${gc.x + chipW - 7}" y="${gc.y + 40}" text-anchor="end" fill="var(--muted)" font-size="8.5">${chipAction}</text>
      </g>`;
    }).join("");

    const ic = n.interconnect || {};
    const shortZone = String(n.zone || "cluster").slice(0, 14);
    const shortArch = String(n.arch || (String(n.rack || "").includes("arm64") ? "arm64" : (String(n.rack || "").includes("amd64") ? "amd64" : ""))).slice(0, 8);
    const rightMeta = shortArch ? `${shortZone} · ${shortArch}` : shortZone;
    const skuShort = String(n.gpu_sku || "CPU-Only").replace("NVIDIA-", "").replace("-Server-Edition", "");
    const clippedSku = skuShort.length > 26 ? skuShort.slice(0, 25) + "…" : skuShort;
    const footerHint = gpus.length > 0
      ? `Click any GPU for live SM/VRAM/Temp/Links · ${esc(n.nvlink_fabric || "PCIe")}`
      : `Click node to inspect ${esc((n.pods || []).length)} pods`;
    return `<g>
      <rect class="fabric-clickable" data-svg-node="${esc(n.node)}" x="${p.x}" y="${p.y}" width="${nodeW}" height="${nodeH}" rx="12" fill="var(--surface)" stroke="var(--border-strong)" stroke-width="1.6" />
      <circle cx="${p.x + 18}" cy="${p.y + 22}" r="4.5" fill="${statusColor}" />
      <text class="fabric-clickable" data-svg-node="${esc(n.node)}" x="${p.x + 28}" y="${p.y + 26}" fill="var(--text)" font-size="13" font-weight="700">${esc(String(n.node || "").slice(0, 18))}</text>
      <text x="${p.x + nodeW - 12}" y="${p.y + 25}" text-anchor="end" fill="var(--muted)" font-size="9.5" font-weight="600">${esc(rightMeta)}</text>
      <text x="${p.x + 14}" y="${p.y + 44}" fill="var(--muted)" font-size="10">CPU ${esc(n.cpu_cores || "-")}c (${esc(n.cpu_util_pct)}%) · RAM ${esc(n.memory_gib || "-")}G · ${esc(n.internal_ip || "")}</text>
      <text x="${p.x + 14}" y="${p.y + 60}" fill="var(--accent)" font-size="10" font-weight="600">${esc(clippedSku)} ×${esc(n.gpu_count)} · ${esc(fmtNicBadge(ic))}</text>
      ${wiringSvg}
      ${chipsSvg}
      <text x="${p.x + 14}" y="${p.y + nodeH - 12}" fill="var(--muted)" font-size="9">${footerHint}</text>
    </g>`;
  }).join("");

  wrap.innerHTML = `<svg class="fabric-svg" viewBox="0 0 ${totalW} ${totalH}" xmlns="http://www.w3.org/2000/svg">${swSvg}${linkSvg}${nodesSvg}</svg>`;

  // Wire click events for Switches, Links, Nodes & GPUs
  wrap.querySelectorAll("[data-svg-switch]").forEach((el) => {
    el.addEventListener("click", () => {
      const sw = switches.find((s) => s.id === el.getAttribute("data-svg-switch"));
      if (sw) showTopologyInspector("switch", sw, null);
    });
  });
  wrap.querySelectorAll("[data-svg-link]").forEach((el) => {
    el.addEventListener("click", () => {
      const lk = links.find((l) => l.id === el.getAttribute("data-svg-link"));
      if (lk) showTopologyInspector("link", lk, null);
    });
  });
  wrap.querySelectorAll("[data-svg-node]").forEach((el) => {
    el.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const nName = el.getAttribute("data-svg-node");
      const gIdx = el.getAttribute("data-svg-gpu");
      const nObj = allNodes.find((x) => x.node === nName);
      if (!nObj) return;
      if (gIdx !== null) {
        const gObj = (nObj.gpus || []).find((g) => String(g.gpu_index) === gIdx);
        showTopologyInspector("gpu", nObj, gObj);
      } else {
        showTopologyInspector("node", nObj, null);
      }
    });
  });
}

function renderTopoMatrix(topo) {
  const sel = $("topoMatrixNodeSelect");
  const wrap = $("topoMatrixWrap");
  if (!sel || !wrap) return;
  const allNodes = (topo?.zones || []).flatMap((z) => z.nodes || []);
  if (!allNodes.length) {
    wrap.innerHTML = '<div style="color:var(--muted);padding:12px;">No cluster nodes loaded.</div>';
    return;
  }
  const prev = sel.value;
  sel.innerHTML = allNodes.map((n) => `<option value="${esc(n.node)}" ${n.node === prev ? "selected" : ""}>${esc(n.node)} (${esc(n.nvlink_fabric)})</option>`).join("");
  const curNode = allNodes.find((n) => n.node === sel.value) || allNodes[0];
  const intra = curNode.intra_topology || {};
  const mat = intra.topo_matrix || [];
  const ic = curNode.interconnect || {};
  $("topoMatrixMeta").textContent = `Inter-Node: ${fmtNicBadge(ic)} · Intra-Node: ${curNode.nvlink_fabric}`;

  const hdr = "<tr><th>GPU</th>" + mat.map((_, j) => `<th>GPU${j}</th>`).join("") + "</tr>";
  const rows = mat.map((row, i) => `<tr><th>GPU${i}</th>` + row.map((cell) => `<td class="matrix-cell ${esc(cell)}">${esc(cell)}</td>`).join("") + "</tr>").join("");
  const leg = Object.entries(intra.legend || {}).map(([k, v]) => `<span class="badge" style="margin-right:6px;">${esc(k)} = ${esc(v)}</span>`).join("");
  wrap.innerHTML = `<table class="matrix-table"><thead>${hdr}</thead><tbody>${rows}</tbody></table><div style="margin-top:12px;display:flex;flex-wrap:wrap;gap:6px;">${leg}</div>`;
}

function showTopologyInspector(kind, objA, objB) {
  const box = $("topoInspector");
  box.classList.add("open");
  if (kind === "switch" && objA) {
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:6px;">
        <div><strong>Spine Switch Inspector: ${esc(objA.name)}</strong> <span class="badge">${esc(objA.protocol)}</span></div>
        <span class="pill ok">${objA.rdma_enabled ? "RDMA Enabled" : "Standard Eth"}</span>
      </div>
      <div class="topo-stats">
        <span>Switch ID: <strong class="mono">${esc(objA.id)}</strong></span>
        <span>Port Speed: <strong>${esc(objA.max_port_gbps)} Gbps</strong></span>
        <span>Connected Nodes: <strong>${esc(objA.connected_nodes)}</strong></span>
        <span>Aggregate TX: <strong>${esc(objA.total_tx_gbps)} Gbps</strong></span>
        <span>Aggregate RX: <strong>${esc(objA.total_rx_gbps)} Gbps</strong></span>
      </div>
    `;
  } else if (kind === "link" && objA) {
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:6px;">
        <div><strong>Fabric Link: ${esc(objA.source)} ↔ ${esc(objA.target)}</strong> <span class="badge">${esc(objA.protocol)}</span></div>
        <span class="pill ${objA.status === "Active" ? "ok" : "warn"}">${esc(objA.status)}</span>
      </div>
      <div class="topo-stats">
        <span>Link Capacity: <strong>${esc(objA.bandwidth_gbps)} Gbps (${esc(objA.rails)} rails)</strong></span>
        <span>RDMA: <strong>${objA.rdma_enabled ? "Yes (GPUDirect RDMA)" : "No"}</strong></span>
        <span>Live TX: <strong>${esc(objA.tx_gbps)} Gbps</strong></span>
        <span>Live RX: <strong>${esc(objA.rx_gbps)} Gbps</strong></span>
        <span>Link Util: <strong>${esc(objA.util_pct)}%</strong></span>
      </div>
    `;
  } else if (kind === "gpu" && objB) {
    const nodeObj = objA, gpuObj = objB;
    const vPct = gpuObj.vram_util_pct ?? 0;
    const peerLinks = ((nodeObj.intra_topology || {}).links || []).filter(
      (lk) => Number(lk.src_gpu) === Number(gpuObj.gpu_index) || Number(lk.dst_gpu) === Number(gpuObj.gpu_index)
    );
    const linksHtml = peerLinks.length
      ? `<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
          <span style="font-size:11px;font-weight:700;color:var(--muted);">GPU-to-GPU Links:</span>
          ${peerLinks.map((lk) => {
            const peer = Number(lk.src_gpu) === Number(gpuObj.gpu_index) ? lk.dst_gpu : lk.src_gpu;
            const isNv = String(lk.link_type || "").startsWith("NV");
            return `<span class="badge ${isNv ? "ok" : ""}" title="${esc(lk.protocol || "")}">↔ GPU ${esc(peer)} · <strong>${esc(lk.link_type)}</strong> (${esc(lk.bandwidth_gbps)} GB/s)</span>`;
          }).join("")}
        </div>`
      : "";
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
        <div><strong>GPU Inspector: ${esc(nodeObj.node)} / gpu-${esc(gpuObj.gpu_index)}</strong> <span class="badge">${esc(gpuObj.gpu_sku)}</span></div>
        <div style="display:flex;gap:6px;align-items:center;">
          <button type="button" class="secondary" style="padding:4px 9px;font-size:11px;" data-jump-drill="${esc(nodeObj.node)}" data-drill-gpu="${esc(gpuObj.gpu_index)}">View GPU History</button>
          <span class="pill ${gpuObj.health_state === "Healthy" ? "ok" : (gpuObj.health_state === "CriticalFault" ? "bad" : "warn")}">${esc(gpuObj.health_state)}</span>
        </div>
      </div>
      <div class="topo-stats">
        <span>SM Util: <strong>${esc(gpuObj.sm_util_pct)}%</strong></span>
        <span>VRAM: <strong>${esc(gpuObj.vram_used_gib)} / ${esc(gpuObj.vram_total_gib)} GiB (${esc(vPct)}%)</strong></span>
        <span>Compute: <strong>${esc(gpuObj.fp16_tflops ?? "-")} FP16 / ${esc(gpuObj.fp8_tflops ?? "-")} FP8 TF</strong></span>
        <span>Mem BW: <strong>${esc(gpuObj.mem_bw_gbps ?? "-")} GB/s</strong></span>
        <span>Temp: <strong>${esc(gpuObj.temp_c)}°C</strong></span>
        <span>Power: <strong>${esc(gpuObj.power_w)} / ${esc(gpuObj.tdp_w)}W</strong></span>
        ${gpuObj.architecture ? `<span>Arch: <strong>${esc(gpuObj.architecture)}</strong>${gpuObj.cuda_cc ? ` (CC ${esc(gpuObj.cuda_cc)})` : ""}</span>` : ""}
        ${gpuObj.addressing_mode ? `<span>Mem Mode: <strong>${esc(gpuObj.addressing_mode)}</strong></span>` : ""}
        ${gpuObj.driver_version ? `<span>Driver: <strong class="mono">${esc(gpuObj.driver_version)}</strong></span>` : ""}
        ${gpuObj.pcie_root || gpuObj.pci_bus_id ? `<span>PCIe: <strong class="mono">${esc(gpuObj.pcie_root || gpuObj.pci_bus_id)}</strong></span>` : ""}
        ${gpuObj.numa_node !== null && gpuObj.numa_node !== undefined ? `<span>NUMA: <strong>Node ${esc(gpuObj.numa_node)}</strong></span>` : ""}
      </div>
      ${linksHtml}
      <div class="page-sub" style="margin-top:8px;">
        Workload: <span class="mono">${esc(gpuObj.pod_name || "Unallocated (Available)")}</span>
        · Team: <span class="mono">${esc(gpuObj.team || "-")}</span>
        · Owner: <span class="mono">${esc(gpuObj.owner || "-")}</span>
        ${gpuObj.mig_profile ? ` · <span class="mig-chip">MIG ${esc(gpuObj.mig_profile)}</span>` : ""}
        ${gpuObj.smart_allocation_id ? ` · Smart Alloc: <span class="mono">${esc(gpuObj.smart_allocation_id)}</span>` : ""}
      </div>
    `;
  } else if (objA) {
    const nodeObj = objA;
    const ic = nodeObj.interconnect || {};
    const podsHtml = (nodeObj.pods || []).length
      ? nodeObj.pods.map((p) => `<span class="pod-chip">${esc(p.namespace || "default")}/${esc(p.name)} (${esc(p.phase)}, ${esc(p.gpus_requested || 0)} GPU)</span>`).join("")
      : '<span class="page-sub">No pods reported on this node.</span>';
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
        <div><strong>Node Inspector: ${esc(nodeObj.node)}</strong> <span class="badge">${esc(nodeObj.zone)} / ${esc(nodeObj.rack)}</span></div>
        <span class="pill ${pillClass(nodeObj.status)}">${esc(nodeObj.status)}</span>
      </div>
      <div class="topo-stats">
        <span>K8s: <strong>${esc(nodeObj.k8s_version || "-")}</strong></span>
        <span>IP: <strong class="mono">${esc(nodeObj.internal_ip || "-")}</strong></span>
        <span>CPU: <strong>${esc(nodeObj.cpu_cores || "-")}c (${esc(nodeObj.cpu_util_pct)}%)</strong></span>
        <span>RAM: <strong>${esc(nodeObj.memory_gib || "-")}G (${esc(nodeObj.ram_util_pct)}%)</strong></span>
        <span>Inter-Node: <strong>${esc(fmtNicBadge(ic))}${ic.observed ? " (● Probed)" : " (○ Unprobed)"}</strong></span>
        <span>Intra-Node: <strong>${esc(nodeObj.nvlink_fabric || "-")}</strong></span>
      </div>
      <div class="pod-strip">${podsHtml}</div>
    `;
  }
}

function renderOverviewTopologySummary(topo) {
  const c = topo?.cluster || {};
  const zones = topo?.zones || [];
  const allNodes = zones.flatMap((z) => z.nodes || []);
  $("ovTopoMeta").textContent = `Cluster: ${c.name || "kube-gpu-cloud"} · IB RDMA Nodes: ${c.rdma_nodes ?? 0}/${c.total_nodes ?? 0} · IB ${c.ib_tx_gbps ?? 0}↑/${c.ib_rx_gbps ?? 0}↓ Gbps · Active Smart Allocs: ${c.active_smart_allocations ?? 0}`;
  $("ovTopoNodes").textContent = `${c.ready_nodes ?? 0}/${c.total_nodes ?? 0}`;
  $("ovTopoGpus").textContent = `${c.allocated_gpus ?? 0}/${c.total_gpus ?? 0}`;
  $("ovTopoSm").textContent = `${c.avg_sm_util_pct ?? 0}%`;
  $("ovTopoVram").textContent = `${c.used_vram_gib ?? 0}/${c.total_vram_gib ?? 0}G`;
  $("ovTopoTherm").textContent = `${c.avg_temp_c ?? 0}°C · ${c.total_power_kw ?? 0}kW`;

  const wrap = $("ovMiniNodes");
  if (!allNodes.length) {
    wrap.innerHTML = '<div class="mini-node-card" style="color:var(--muted);">Connecting to live cluster telemetry stream…</div>';
    return;
  }
  wrap.innerHTML = allNodes.map((n) => {
    const ic = n.interconnect || {};
    return `
    <div class="mini-node-card" data-jump-topo="${esc(n.node)}">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong><span class="status-dot ${esc(n.status)}" style="margin-right:5px;"></span>${esc(n.node)}</strong>
        <span class="mono" style="color:var(--muted);">${esc(n.allocated_gpus)}/${esc(n.gpu_count)}</span>
      </div>
      <div style="color:var(--muted);font-size:11px;margin-top:2px;">${esc(fmtNicBadge(ic))} · ${esc(n.nvlink_fabric)}</div>
      <div class="mini-gpu-dots">
        ${(n.gpus || []).map((g) => `<span class="mini-gpu-dot ${esc(g.health_state || "IdleFree")}" title="gpu-${esc(g.gpu_index)} ${esc(g.gpu_sku)} (${esc(g.health_state)}, SM ${esc(g.sm_util_pct)}%)"></span>`).join("")}
      </div>
    </div>`;
  }).join("");
  wrap.querySelectorAll("[data-jump-topo]").forEach((el) => {
    el.addEventListener("click", () => navigateTo("topology"));
  });
}

function syncClusterSkusToSelects(allNodes) {
  const detected = [...new Set((allNodes || []).flatMap((n) => (n.gpus || []).map((g) => g.gpu_sku)).filter(Boolean))];
  if (!detected.length) return;
  ["v3Sku", "migSku", "calSku"].forEach((id) => {
    const sel = $(id);
    if (!sel) return;
    const prev = sel.value;
    const existing = [...sel.options].map((o) => o.value);
    const merged = [...detected, ...existing.filter((x) => !detected.includes(x))];
    sel.innerHTML = merged.map((sku) => {
      const isLive = detected.includes(sku);
      return `<option value="${esc(sku)}">${esc(sku)}${isLive ? " (cluster)" : ""}</option>`;
    }).join("");
    if (detected.includes(prev)) sel.value = prev;
    else sel.value = detected[0];
  });
}

function updateOverviewInfraStrip() {
  const c = lastTopologyData?.cluster || {};
  const ts = lastStorageData?.summary || {};
  const ss = lastServicesData?.summary || {};
  if ($("ovInfGpus") && c.total_nodes !== undefined) {
    $("ovInfGpus").textContent = `${c.ready_nodes ?? 0}/${c.total_nodes ?? 0} nodes · ${c.free_gpus ?? 0}/${c.total_gpus ?? 0} GPU free`;
  }
  if ($("ovInfNet") && c.total_nodes !== undefined) {
    const rdma = Number(c.rdma_nodes || 0);
    $("ovInfNet").textContent = rdma > 0 ? `${rdma} RDMA + LAN` : "Ethernet LAN (No IB)";
  }
  if ($("ovInfStorage") && ts.schedulable_available_gib !== undefined) {
    $("ovInfStorage").textContent = `${ts.schedulable_available_gib} / ${ts.total_storage_gib} GiB`;
  }
  if ($("ovInfPressure") && ts.disk_pressure_disks !== undefined) {
    const dp = Number(ts.disk_pressure_disks || 0);
    $("ovInfPressure").textContent = dp > 0 ? `${dp} disks` : "0 (OK)";
    $("ovInfPressurePill")?.classList.toggle("warn", dp > 0);
  }
  if ($("ovInfServices") && ss.active_workloads !== undefined) {
    $("ovInfServices").textContent = `${ss.active_workloads} running`;
  }
  if ($("ovInfSource") && c.source) {
    $("ovInfSource").textContent = c.source === "k8s_dra_dcgm_live" ? "● LIVE K8S + DRA + DCGM" : c.source;
  }
}

function renderClusterTopology(topo) {
  if (!topo) return;
  lastTopologyData = topo;
  const c = topo.cluster || {};
  const isSim = !!c.is_simulated || c.source === "simulated_demo";
  $("topoClusterName").textContent = c.name || "kube-gpu-cloud";
  const srcLabel = c.source === "k8s_dra_dcgm_live"
    ? "● LIVE K8S + DRA + DCGM"
    : (c.source === "k8s_live" ? "● LIVE K8S CLUSTER" : (isSim ? "SIMULATED DEMO" : (c.source || "streaming")));
  $("topoSourceBadge").textContent = srcLabel;
  $("topoSourceBadge").className = "badge " + (isSim ? "warn" : "ok");
  $("simModeBanner")?.classList.toggle("open", isSim);
  markChecklistStep("stream");
  $("topoStatNodes").textContent = `${c.ready_nodes ?? 0}/${c.total_nodes ?? 0}`;
  $("topoStatGpus").textContent = `${c.allocated_gpus ?? 0}/${c.total_gpus ?? 0} (${c.free_gpus ?? 0} free)`;
  $("topoStatSm").textContent = `${c.avg_sm_util_pct ?? 0}%`;
  $("topoStatVram").textContent = `${c.used_vram_gib ?? 0}/${c.total_vram_gib ?? 0} GiB`;
  $("topoStatPower").textContent = `${c.total_power_kw ?? 0} kW`;
  $("topoStatTemp").textContent = `${c.avg_temp_c ?? 0}°C`;
  if ($("topoStatIb")) $("topoStatIb").textContent = `${c.rdma_nodes ?? 0} Nodes (${c.ib_tx_gbps ?? 0}G↑)`;
  $("topoStatAllocs").textContent = String(c.active_smart_allocations ?? 0);

  const allNodes = (topo.zones || []).flatMap((z) => z.nodes || []);
  syncClusterSkusToSelects(allNodes);
  updateOverviewInfraStrip();
  const skus = [...new Set(allNodes.flatMap((n) => (n.gpus || []).map((g) => g.gpu_sku)).filter(Boolean))];
  const curSku = $("topoSkuFilter").value || "all";
  $("topoSkuFilter").innerHTML = '<option value="all">All SKUs</option>' + skus.map((s) => `<option value="${esc(s)}" ${s === curSku ? "selected" : ""}>${esc(s)}</option>`).join("");

  const statusFilter = $("topoStatusFilter").value || "all";
  const skuFilter = $("topoSkuFilter").value || "all";
  const diagram = $("topoDiagram");
  if (topo.empty_cluster_registry) {
    const emptyHtml = `<div class="mc-empty-card">
      <h4>No Kubernetes Cluster Registered Yet</h4>
      <div style="font-size:12.5px;margin-bottom:10px;">Upload or paste a cluster kubeconfig in <strong>Clusters (Kubeconfig)</strong> to start live telemetry &amp; topology monitoring.</div>
      <button type="button" data-jump="clusters">Register First Cluster</button>
    </div>`;
    diagram.innerHTML = emptyHtml;
    if ($("fabricSvgWrap")) $("fabricSvgWrap").innerHTML = emptyHtml;
    if ($("serverCardsGrid")) $("serverCardsGrid").innerHTML = emptyHtml;
    if ($("ovMiniNodes")) $("ovMiniNodes").innerHTML = emptyHtml;
    if ($("telemetryNodesBody")) $("telemetryNodesBody").innerHTML = '<tr><td colspan="7" style="color:var(--muted);">No cluster registered yet.</td></tr>';
    return;
  }
  if (topo.unreachable) {
    const unreachHtml = `<div class="mc-empty-card" style="border-color:rgba(220,38,38,0.45);">
      <h4 style="color:var(--bad);">Cluster Unreachable: ${esc(c.name || c.id || "Cluster")}</h4>
      <div class="mono" style="font-size:11.5px;margin-bottom:6px;">${esc(c.server || "")} — ${esc(topo.error || "Connection timed out")}</div>
      <div style="font-size:12px;margin-bottom:10px;">${esc(topo.hint || "Verify network routing, firewall, or kubeconfig credentials.")}</div>
      <button type="button" class="secondary" data-jump="clusters">Manage Clusters</button>
    </div>`;
    diagram.innerHTML = unreachHtml;
    if ($("fabricSvgWrap")) $("fabricSvgWrap").innerHTML = unreachHtml;
    if ($("serverCardsGrid")) $("serverCardsGrid").innerHTML = unreachHtml;
    if ($("ovMiniNodes")) $("ovMiniNodes").innerHTML = unreachHtml;
    if ($("telemetryNodesBody")) $("telemetryNodesBody").innerHTML = `<tr><td colspan="7" style="color:var(--bad);">Cluster unreachable: ${esc(topo.error || "timeout")}</td></tr>`;
    return;
  }
  if (!(topo.zones || []).length) {
    diagram.innerHTML = '<div style="padding:18px;text-align:center;color:var(--muted);border:1px dashed var(--border-strong);border-radius:10px;">No nodes reporting on this cluster yet.</div>';
  } else {
    diagram.innerHTML = "";
    for (const z of topo.zones) {
      const zDiv = document.createElement("div");
      zDiv.className = "topo-zone";
      zDiv.innerHTML = `
        <div class="topo-zone-head">
          <span>Zone / Availability Domain: ${esc(z.zone)}</span>
          <span>${esc(z.node_count)} Nodes · ${esc(z.allocated_gpus)}/${esc(z.total_gpus)} GPUs Allocated</span>
        </div>
        <div class="topo-nodes"></div>
      `;
      const nodesGrid = zDiv.querySelector(".topo-nodes");
      for (const n of z.nodes || []) {
        const ic = n.interconnect || {};
        const filteredGpus = (n.gpus || []).filter((g) => {
          if (skuFilter !== "all" && g.gpu_sku !== skuFilter) return false;
          if (statusFilter === "allocated" && !g.allocated) return false;
          if (statusFilter === "free" && g.allocated) return false;
          if (statusFilter === "warn" && !["IdleWarning", "ThermalWarning", "CriticalFault"].includes(g.health_state)) return false;
          return true;
        });
        const nCard = document.createElement("div");
        nCard.className = "topo-node";
        nCard.innerHTML = `
          <div class="topo-node-head">
            <div class="topo-node-title"><span class="status-dot ${esc(n.status)}"></span>${esc(n.node)}</div>
            <span class="pill ${pillClass(n.status)}">${esc(n.status)} · ${esc(n.rack)}</span>
          </div>
          <div class="topo-node-meta">
            <span>CPU ${esc(n.cpu_cores || "-")}c (${esc(n.cpu_util_pct)}%)</span>
            <span>RAM ${esc(n.memory_gib || "-")}G (${esc(n.ram_util_pct)}%)</span>
            <span>${esc(fmtNicBadge(ic))}</span>
          </div>
          <div class="fabric-bar">
            <span>${esc(n.nvlink_fabric || "PCIe")}</span>
            <span>${esc(n.allocated_gpus)}/${esc(n.gpu_count)} GPUs · ${esc(n.avg_temp_c)}°C · ${(Number(n.total_power_watts || 0)/1000).toFixed(2)}kW</span>
          </div>
          <div class="topo-gpu-grid"></div>
          ${(n.pods || []).length ? `<div class="pod-strip">${n.pods.slice(0, 4).map((p) => `<span class="pod-chip">⬢ ${esc(p.name)}</span>`).join("")}</div>` : ""}
        `;
        nCard.addEventListener("click", (ev) => {
          if (ev.target.closest(".topo-gpu")) return;
          showTopologyInspector("node", n, null);
        });
        const gpuGrid = nCard.querySelector(".topo-gpu-grid");
        if (!filteredGpus.length) {
          gpuGrid.innerHTML = '<div style="grid-column:1/-1;color:var(--muted);font-size:11px;padding:6px 0;">No GPUs match active filter.</div>';
        }
        for (const g of filteredGpus) {
          const gEl = document.createElement("div");
          gEl.className = `topo-gpu ${g.health_state || "IdleFree"}`;
          const smFillClass = g.health_state === "IdleWarning" ? "warn" : (g.health_state === "CriticalFault" ? "bad" : "");
          const shortSku = String(g.gpu_sku || "").replace("NVIDIA-", "");
          gEl.innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;font-weight:700;margin-bottom:3px;">
              <span class="mono">GPU ${esc(g.gpu_index)}</span>
              <span style="font-size:10px;color:var(--muted);">${esc(shortSku)}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:10px;"><span>SM</span><strong>${esc(g.sm_util_pct)}%</strong></div>
            <div class="mini-bar"><div class="mini-bar-fill ${smFillClass}" style="width:${Math.min(100, Math.max(0, Number(g.sm_util_pct || 0)))}%"></div></div>
            <div style="display:flex;justify-content:space-between;font-size:10px;"><span>VRAM</span><strong>${esc(g.vram_used_gib)}/${esc(g.vram_total_gib)}G</strong></div>
            <div class="mini-bar"><div class="mini-bar-fill vram" style="width:${Math.min(100, Math.max(0, Number(g.vram_util_pct || 0)))}%"></div></div>
            <div style="color:var(--muted);font-size:10px;">${esc(g.temp_c)}°C · ${esc(g.power_w)}W</div>
            ${g.mig_profile ? `<div class="mig-chip">MIG ${esc(g.mig_profile)}</div>` : ""}
            <div class="mono" style="margin-top:4px;font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:${g.allocated ? "var(--text)" : "var(--ok)"};">
              ${g.allocated ? `▶ ${esc(g.pod_name || "allocated")}` : "● Available"}
            </div>
          `;
          gEl.addEventListener("click", (ev) => {
            ev.stopPropagation();
            showTopologyInspector("gpu", n, g);
          });
          gpuGrid.appendChild(gEl);
        }
        nodesGrid.appendChild(nCard);
      }
      diagram.appendChild(zDiv);
    }
  }

  if (topoViewMode === "graph") renderVisualFabricSvg(topo);
  if (topoViewMode === "matrix") renderTopoMatrix(topo);
  renderOverviewTopologySummary(topo);
  renderMonitoringCharts(topo.history || telemetryHistory, c);
  renderServerCardsGrid(allNodes);
  renderTelemetryNodesTable(allNodes);
  const allGpus = allNodes.flatMap((n) => n.gpus || []);
  renderV34Heatmap(allGpus);
  renderV34Sparkline(topo.history || telemetryHistory);
  $("v34ClusterKpi").textContent = `Nodes:${c.ready_nodes ?? 0}/${c.total_nodes ?? 0} · GPUs:${c.allocated_gpus ?? 0}/${c.total_gpus ?? 0} · SM:${c.avg_sm_util_pct ?? 0}% · ${c.total_power_kw ?? 0}kW · Alerts:${c.active_alerts_count ?? 0}`;
}

function getSelectedClusterParam(prefix = "&") {
  const val = ($("globalClusterSelect")?.value || "").trim();
  if (!val) return "";
  return `${prefix}cluster_id=${encodeURIComponent(val)}`;
}

async function refreshClusterTopology(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return null; }
  try {
    const topo = await apiReq(
      "GET",
      `/api/v1/cluster-monitor/topology?include_k8s=true&auto_bootstrap=false&window=${encodeURIComponent(telemetryWindow)}${getSelectedClusterParam("&")}`,
      tok
    );
    if (topo && topo.unreachable && !silent) {
      showToast(`Cluster '${topo.cluster?.name || "remote"}' unreachable: ${topo.error || "timeout"} — ${topo.hint || ""}`, "warn", 6500);
    }
    if (Array.isArray(topo.history) && topo.history.length) telemetryHistory = topo.history.slice(-120);
    renderClusterTopology(topo);
    return topo;
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
    return null;
  }
}

async function syncClusterTopology(mode) {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  try {
    const topo = await apiReq("POST", "/api/v1/cluster-monitor/topology/sync", tok, {
      mode,
      seed_demo_if_empty: mode === "demo",
    });
    if (Array.isArray(topo.history) && topo.history.length) telemetryHistory = topo.history.slice(-120);
    renderClusterTopology(topo);
    const src = topo.sync_result?.synced_source || topo.cluster?.source || "ok";
    showToast(`Cluster topology synced (${src})`, "ok");
  } catch (err) {
    showToast(err.message, "bad");
  }
}

// --- Cluster Monitor Heatmap & Sparkline ---
function renderV34Heatmap(gpus) {
  const grid = $("v34GpuGrid");
  grid.innerHTML = "";
  for (const g of gpus || []) {
    const tile = document.createElement("div");
    tile.className = `gpu-tile ${g.health_state || "IdleFree"}`;
    tile.innerHTML = `
      <div style="display:flex;justify-content:space-between;font-weight:600;margin-bottom:4px;">
        <span class="mono">${esc(g.node)}/gpu-${esc(g.gpu_index)}</span>
        <span class="pill ${g.health_state === "Healthy" ? "ok" : (g.health_state === "CriticalFault" ? "bad" : "warn")}">${esc(g.health_state)}</span>
      </div>
      <div style="color:var(--muted);">SM ${esc(g.sm_util_pct)}% · ${esc(g.temp_c)}°C · ${esc(g.power_w)}W</div>
    `;
    grid.appendChild(tile);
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
  svg.innerHTML = `<polyline fill="none" stroke="var(--accent)" stroke-width="2.5" points="${coords}" />`;
}

async function refreshClusterMonitor() {
  await refreshClusterTopology(false);
  if (selectedDrillNode && $("gpuDrilldownPanel")?.classList.contains("open")) {
    await openServerGpuDrilldown(selectedDrillNode, selectedDrillGpu);
  }
}

async function ingestSampleClusterMon() {
  const res = await callAndLog("/api/v1/cluster-monitor/ingest", "POST", {
    pending_queue_depth: 2,
    nodes: [{
      node: "gpu-h100-01", zone: "zone-a", rack: "rack-a01", ready: true, cpu_cores: 128, memory_gib: 1024, cpu_util_pct: 52, ram_util_pct: 64,
      gpus: [
        { gpu_index: 0, gpu_sku: "NVIDIA-H100-80GB", temp_c: 64, power_w: 480, sm_util_pct: 91, vram_used_gib: 68, allocated: true, pod_name: "train-70b-0", team: "nlp" },
        { gpu_index: 1, gpu_sku: "NVIDIA-H100-80GB", temp_c: 41, power_w: 85, sm_util_pct: 1.5, vram_used_gib: 24, allocated: true, idle_minutes: 45, pod_name: "jupyter-zombie", team: "vision" },
        { gpu_index: 2, gpu_sku: "NVIDIA-H100-80GB", temp_c: 34, power_w: 65, sm_util_pct: 0, vram_used_gib: 0, allocated: false },
      ],
    }],
  }, "v34MonitorLog");
  if (res) { showToast("Sample cluster telemetry ingested.", "ok"); await refreshClusterMonitor(); }
}

function setNocAutoRefresh(seconds) {
  const sec = Number(seconds || 0);
  if (sec <= 0) {
    stopTelemetryStream();
    return;
  }
  startTelemetryStream();
}

function toggleNocLive() {
  if (telemetryAbort) {
    $("nocRefreshInterval").value = "0";
    stopTelemetryStream();
  } else {
    $("nocRefreshInterval").value = "3";
    startTelemetryStream();
  }
}

// --- Copilot Chat (Right Sidebar + Compute Panel) ---
async function askCopilot(queryText) {
  const q = (queryText || "").trim();
  if (!q) return;
  const feed = $("copilotChatFeed");
  const uMsg = document.createElement("div");
  uMsg.className = "chat-msg user";
  uMsg.textContent = q;
  feed.appendChild(uMsg);
  feed.scrollTop = feed.scrollHeight;

  const data = await callAndLog("/api/v1/copilot/query", "POST", { query: q }, "v36UxLog");
  const bMsg = document.createElement("div");
  bMsg.className = "chat-msg bot";
  if (data) {
    bMsg.innerHTML = `<strong>[${esc(data.intent)}]</strong> ${esc(data.summary || "")}` +
      (data.suggested_cli ? `<div class="chat-cli">${esc(data.suggested_cli)}</div>` : "");
  } else {
    bMsg.textContent = "Sign in first to query the Air-Gapped Copilot.";
  }
  feed.appendChild(bMsg);
  feed.scrollTop = feed.scrollHeight;
}

// --- Action Handlers ---
async function previewBlueprint() {
  const tok = getToken();
  if (!tok) { $("workloadActionMsg").textContent = "Enter Bearer token first."; openLoginModal(); return; }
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
    $("workloadActionMsg").textContent = `${p.blueprint.title}: Peak ${c.weekday_peak_microcredits.toLocaleString()} µC vs Off-Peak/Spot ${c.off_peak_spot_microcredits.toLocaleString()} µC (save ${c.savings_pct}%)`;
    showToast("Blueprint cost preview updated.", "ok");
  } catch (err) {
    $("workloadActionMsg").textContent = `Error: ${err.message}`;
  }
}

async function createScopedKey() {
  const tok = getToken();
  if (!tok) { $("newKeyOut").textContent = "Sign in first."; openLoginModal(); return; }
  try {
    const res = await apiReq("POST", "/api/v1/api-keys", tok, {
      name: $("apiKeyName").value.trim() || "console-key",
      scopes: [$("apiKeyScope").value],
      project_id: $("projectInput").value.trim() || null,
    });
    $("newKeyOut").textContent = `Copy once: ${res.api_key}`;
    if ($("copyKeyBtn")) {
      $("copyKeyBtn").style.display = "inline-flex";
      $("copyKeyBtn").dataset.keyVal = res.api_key || "";
    }
    markChecklistStep("team");
    showToast(`Created scoped key '${res.name}'`, "ok");
    const keys = await apiReq("GET", "/api/v1/api-keys", tok).catch(() => ({ items: [] }));
    renderKeysTable(keys.items || []);
  } catch (err) {
    $("newKeyOut").textContent = `Error: ${err.message}`;
    showToast(err.message, "bad");
  }
}

async function quoteMig() {
  const tok = getToken();
  if (!tok) { $("migQuoteMsg").textContent = "Sign in first."; openLoginModal(); return; }
  const raw = $("migProfile").value;
  const payload = { gpu_sku: $("migSku").value, duration_seconds: 3600 };
  if (raw.startsWith("frac:")) payload.fractional_share = Number(raw.slice(5));
  else payload.mig_profile = raw;
  try {
    const q = await apiReq("POST", "/api/v1/gpu/quote-slice", tok, payload);
    $("migQuoteMsg").textContent = `1hr estimate: ${q.estimated_microcredits.toLocaleString()} µC (full GPU: ${q.full_gpu_microcredits.toLocaleString()} µC)`;
  } catch (err) {
    $("migQuoteMsg").textContent = `Error: ${err.message}`;
  }
}

async function downloadChargebackCsv() {
  const tok = getToken();
  if (!tok) { $("chargebackMsg").textContent = "Sign in first."; openLoginModal(); return; }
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

async function launchWorkspace() {
  const tok = getToken();
  const projectId = $("projectInput").value.trim() || "default";
  if (!tok) { openLoginModal(); return; }
  try {
    const targetCid = ($("wsTargetCluster")?.value || $("globalClusterSelect")?.value || "").trim();
    const wsPayload = {
      project_id: projectId, ide: $("wsIde").value,
      gpus: Number($("wsGpus").value || 1), idle_timeout_minutes: Number($("wsIdle").value || 30),
    };
    if (targetCid) wsPayload.cluster_id = targetCid;
    const ws = await apiReq("POST", "/api/v1/workspaces", tok, wsPayload);
    $("wsActionMsg").textContent = `Launched ${ws.ide} (${ws.proxy_url})`;
    showToast(`Launched ${ws.ide} workspace`, "ok");
    const wsData = await apiReq("GET", "/api/v1/workspaces", tok).catch(() => ({ items: [] }));
    renderWorkspacesTable(wsData);
  } catch (err) {
    $("wsActionMsg").textContent = `Error: ${err.message}`;
  }
}

async function loadAuditChain() {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  try {
    const audit = await apiReq("GET", "/api/v1/audit/export?limit=25", tok);
    $("auditHeadText").textContent = `head=${String(audit.chain_head_sha256 || "").slice(0, 16)}…`;
    $("auditCountText").textContent = `${audit.count} hash-chained records verified`;
    const recs = (audit.records || []).slice(-25).reverse();
    $("auditBody").innerHTML = recs.length
      ? recs.map((r) => `<tr><td><span class="pill ok">${esc(r.event.action)}</span></td><td class="mono">${esc(r.event.actor_id)}</td><td class="mono">${esc(r.event.target_id)}</td><td class="mono">${esc(r.event.created_at)}</td><td class="mono">${esc(r.event_hash.slice(0, 16))}…</td></tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No audit records yet.</td></tr>';
  } catch (err) {
    $("auditCountText").textContent = `Error: ${err.message}`;
  }
}

async function toggleSse() {
  if (sseAbort) {
    sseAbort.abort(); sseAbort = null;
    $("sseBadge").textContent = "SSE: stopped";
    $("sseToggleBtn").textContent = "● Live SSE";
    return;
  }
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  sseAbort = new AbortController();
  $("sseBadge").textContent = "SSE: connecting…";
  $("sseToggleBtn").textContent = "■ Stop SSE";
  const proj = $("projectInput").value.trim();
  const url = "/api/v1/events/stream?interval_s=3&max_events=60" + (proj ? `&project_id=${encodeURIComponent(proj)}` : "");
  try {
    const res = await fetch(url, { headers: { Authorization: "Bearer " + tok }, signal: sseAbort.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    $("sseBadge").textContent = "SSE: live";
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const frames = buf.split("\\n\\n"); buf = frames.pop() || "";
      for (const frame of frames) {
        const line = frame.split("\\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        const ev = JSON.parse(line.slice(6));
        sseEvents += 1;
        $("sseCount").textContent = `${sseEvents} events`;
        if (ev.metrics) updateKpis(ev.metrics);
        $("sseLog").textContent = `[#${ev.seq}] active=${ev.metrics?.active_reservations} settled=${ev.metrics?.settled_groups} charged=${ev.metrics?.charged_microcredits}uC\\n` + $("sseLog").textContent.slice(0, 2000);
      }
    }
  } catch (err) {
    if (err.name !== "AbortError") $("sseLog").textContent = `SSE error: ${err.message}`;
  } finally {
    sseAbort = null;
    $("sseBadge").textContent = "SSE: idle";
    $("sseToggleBtn").textContent = "● Live SSE";
  }
}

// --- Command Palette (Arrow Keys + Quick Actions) & Persisted i18n (v4.4.0) ---
const I18N = {
  en: {
    title: "Kube GPU Cloud",
    langBtn: "EN",
    langTitle: "Current: English · Click to switch to 한국어",
    search: "Search or jump to…",
    grp_obs: "Observability", grp_compute: "Compute & AI", grp_sched: "Scheduling & FinOps", grp_sched_user: "Scheduling", grp_admin: "Administration",
    nav_overview: "Overview", nav_activity: "My Usage & Logs", nav_connect: "Connect AI Agent (MCP)", nav_telemetry: "Live Telemetry", nav_topology: "Fabric Topology", nav_services: "Services & Storage", nav_noc: "Alerts & Ops",
    nav_compute: "Smart GPU Allocator", nav_jobs: "Workloads & Jobs", nav_workspaces: "Workspaces & Apps",
    nav_llm: "LLM & Eval Lab", nav_scheduler: "Scheduler & Calendar", nav_equipment: "Equipment Logs & Tags", nav_finops: "FinOps & Billing",
    nav_clusters: "Clusters (Kubeconfig)", nav_users: "Users & Directory", nav_iam: "IAM, Keys & Audit",
    hdr_overview: "Cluster Overview", hdr_activity: "My Usage, Quotas & Activity Logs", hdr_equipment: "Node Tags & Equipment Usage Logs", hdr_smart_alloc: "Smart GPU Allocator & Workload Fit",
    hdr_compute_title: "Smart GPU Allocator", sub_compute: "Workload physics VRAM/TFLOPS/HBM matching, 5-dimension scoring & atomic GPU/MIG/NVLink claiming.",
    btn_view_jobs: "View Workloads & Jobs →", hdr_fleet_overview: "Multi-Cluster Fleet Overview", lbl_target_cluster: "Target Cluster", lbl_workload_type: "Workload Type", lbl_model_size: "Model Size (Billion Params)", lbl_req_storage: "Required Storage (GiB, optional)", lbl_objective: "Optimization Objective",
    kpi_active_gpus: "Active GPU Reservations", kpi_completed_sessions: "Completed GPU Sessions", kpi_charged_credits: "Total Charged Credits", kpi_pending_holds: "Pending Credit Holds", kpi_borrowable_gpus: "Borrowable Cluster GPUs",
    btn_match_gpu: "Auto-Match Best GPU", btn_alloc_gpu: "Allocate Live GPU", btn_refresh_allocs: "↻ Refresh Allocations",
    hdr_connect_title: "Connect AI Agent — Remote MCP URL, Personal API Key & CLI",
    sub_connect: "Generate a personal role-scoped API key (self-service for every user) and copy/download ready-to-paste MCP config for Antigravity, Cursor, Claude Desktop, Gemini CLI, or gpuctl.",
    hdr_mcp_step1: "Step 1 — Generate Your Personal AI Agent API Key", hdr_mcp_step2: "Step 2 — Copy or Download AI Agent MCP Configuration", hdr_my_keys: "My Active Personal API Keys",
    btn_gen_mcp_key: "Generate Agent API Key",
    hdr_users_title: "Users, Teams & Guardrails", sub_users: "Simple 3-layer governance: assign each user a Role, Team (monthly budget), Cluster Access & reusable OpenRouter-style Guardrail.", btn_create_user: "+ Create User",
    hdr_jobs_title: "Workloads, Blueprints, Checkpoints & Slurm Migration",
    hdr_telemetry_title: "Live Cluster Telemetry & Metrics Stream",
    hdr_topology_title: "Cluster Fabric & GPU Interconnect Topology",
    hdr_clusters_title: "Kubernetes Clusters & Kubeconfig Registration",
    hdr_server_gpus: "Servers & Per-GPU Status (Click any Server or GPU for Recent Util & VRAM)",
    hdr_services: "Cluster Services Placement & Storage",
    onboard_title: "Quickstart Onboarding Checklist",
    chk_auth: "1. Sign in / Admin Setup", chk_stream: "2. Register Cluster (Kubeconfig)",
    chk_topo: "3. Create Users & Roles", chk_team: "4. Connect AI Agent (Key & MCP)", chk_alloc: "5. Match or Allocate GPU",
  },
  ko: {
    title: "Kube GPU Cloud",
    langBtn: "한국어",
    langTitle: "현재: 한국어 · 클릭하여 English로 전환",
    search: "검색 · 빠른 실행 · 코파일럿…",
    grp_obs: "모니터링", grp_compute: "컴퓨트 · AI", grp_sched: "스케줄링 · 비용", grp_sched_user: "스케줄링", grp_admin: "관리 · 보안",
    nav_overview: "개요 대시보드", nav_activity: "내 사용량 · 로그", nav_connect: "AI 에이전트 연결 (MCP)", nav_telemetry: "실시간 텔레메트리", nav_topology: "패브릭 토폴로지", nav_services: "서비스 · 스토리지", nav_noc: "경보 · 운영",
    nav_compute: "스마트 GPU 할당", nav_jobs: "워크로드 & 작업", nav_workspaces: "워크스페이스 & 앱",
    nav_llm: "LLM & Eval 랩", nav_scheduler: "스케줄러 & 예약", nav_equipment: "장비일지 · 노드 태그", nav_finops: "FinOps & 정산",
    nav_clusters: "클러스터 등록 (Kubeconfig)", nav_users: "사용자 디렉터리", nav_iam: "권한(IAM) · 키 · 감사",
    hdr_overview: "클러스터 개요", hdr_activity: "내 사용량 · 쿼터 · 로그", hdr_equipment: "노드 태그 · 장비일지 관리", hdr_smart_alloc: "스마트 GPU 자동 추천 & 할당",
    hdr_compute_title: "스마트 GPU 자동 할당기", sub_compute: "모델 크기·워크로드 기반 VRAM/TFLOPS/스토리지 물리 계산 및 최적 GPU 자동 매칭·할당.",
    btn_view_jobs: "워크로드 & 작업 보기 →", hdr_fleet_overview: "멀티클러스터 통합 플릿 현황", lbl_target_cluster: "대상 클러스터", lbl_workload_type: "워크로드 유형", lbl_model_size: "모델 크기 (B 파라미터)", lbl_req_storage: "필요 스토리지 (GiB, 선택)", lbl_objective: "최적화 기준",
    kpi_active_gpus: "활성 GPU 점유", kpi_completed_sessions: "완료된 GPU 세션", kpi_charged_credits: "누적 과금 크레딧", kpi_pending_holds: "정산 대기 보류액", kpi_borrowable_gpus: "공유 가능 유휴 GPU",
    btn_match_gpu: "최적 GPU 자동 매칭", btn_alloc_gpu: "실시간 GPU 할당", btn_refresh_allocs: "↻ 할당 목록 새로고침",
    hdr_connect_title: "AI 에이전트 연결 — 원격 MCP URL · 개인 API 키 · CLI",
    sub_connect: "본인 권한 범위 내 개인 API 키를 발급받고 Antigravity · Cursor · Claude · Gemini CLI용 MCP 설정을 원클릭으로 복사하세요.",
    hdr_mcp_step1: "1단계 — 개인 AI 에이전트 API 키 발급", hdr_mcp_step2: "2단계 — AI 에이전트 MCP 설정 복사 / 다운로드", hdr_my_keys: "내 활성 개인 API 키 목록",
    btn_gen_mcp_key: "에이전트 API 키 발급",
    hdr_users_title: "사용자 · 팀 예산 · 가드레일 통합 관리", sub_users: "역할(Role) · 팀(월간 예산) · 멀티클러스터 접근 권한 · OpenRouter 스타일 가드레일을 한 곳에서 관리합니다.", btn_create_user: "+ 사용자 생성",
    hdr_jobs_title: "워크로드 · 블루프린트 · 체크포인트 · Slurm 변환",
    hdr_telemetry_title: "실시간 클러스터 텔레메트리 & 메트릭 스트림",
    hdr_topology_title: "클러스터 패브릭 & GPU 인터커넥트 토폴로지",
    hdr_clusters_title: "Kubernetes 클러스터 & Kubeconfig 등록",
    hdr_server_gpus: "서버별 GPU 사용 현황 (서버 또는 GPU 클릭 시 최근 Util·VRAM 그래프 표시)",
    hdr_services: "클러스터 서비스 배치도 · 스토리지 관제",
    onboard_title: "빠른 시작 온보딩 체크리스트",
    chk_auth: "1. 로그인 / 계정 확인", chk_stream: "2. 클러스터 등록 (Kubeconfig)",
    chk_topo: "3. 사용자 생성 및 권한 부여", chk_team: "4. AI 에이전트 연결 (키 & MCP)", chk_alloc: "5. 스마트 GPU 매칭 / 할당",
  },
};

function applyLanguage(lang) {
  curLang = lang === "ko" ? "ko" : "en";
  localStorage.setItem("gp_lang", curLang);
  const t = I18N[curLang];
  $("consoleTitle").textContent = t.title;
  const lb = $("langToggleBtn");
  if (lb) {
    lb.innerHTML = `<svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg><span>${esc(t.langBtn)}</span>`;
    lb.title = t.langTitle || t.langBtn;
  }
  $("searchPlaceholder").textContent = t.search;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.getAttribute("data-i18n");
    if (k && t[k]) el.textContent = t[k];
  });
  if ($("navSchedGrpLbl") && !currentUserIsAdmin) {
    $("navSchedGrpLbl").textContent = t.grp_sched_user || "Scheduling";
  }
  $("pageBreadcrumb").textContent = PAGE_TITLES[activePage][curLang];
  updateOnboardingChecklist();
}

function toggleLanguage() {
  applyLanguage(curLang === "en" ? "ko" : "en");
}

let palEntries = [];
let palActiveIdx = 0;

function getPaletteQuickActions() {
  const actions = [
    {
      label: curLang === "ko" ? "빠른 실행: AI 에이전트 연결 (MCP URL & 개인 키 발급)" : "Action: Connect AI Agent (MCP URL & Personal Key)",
      hint: "MCP",
      run: () => navigateTo("connect"),
    },
    {
      label: curLang === "ko" ? "빠른 실행: Kubeconfig 클러스터 등록" : "Action: Register Kubernetes Cluster (Kubeconfig)",
      hint: "Admin",
      adminOnly: true,
      run: () => navigateTo("clusters"),
    },
    {
      label: curLang === "ko" ? "빠른 실행: 내 계정 · 비밀번호 변경" : "Action: My Account & Change Password",
      hint: "Security",
      run: () => openAccountModal(),
    },
    {
      label: curLang === "ko" ? "빠른 실행: 실시간 GPU 워크스페이스 실행" : "Action: Launch Live GPU Workspace",
      hint: "IDE",
      run: () => navigateTo("workspaces"),
    },
    {
      label: curLang === "ko" ? "빠른 실행: 다크 / 라이트 테마 전환" : "Action: Toggle Dark / Light Theme",
      hint: "Theme",
      run: () => applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark"),
    },
    {
      label: curLang === "ko" ? "빠른 실행: 언어 전환 (현재: 한국어 → EN)" : "Action: Switch Language (Current: EN → 한국어)",
      hint: "i18n",
      run: () => toggleLanguage(),
    },
    {
      label: curLang === "ko" ? "빠른 실행: 좀비 GPU 탐지 스캔" : "Action: Scan Idle Zombie GPUs",
      hint: "Ops",
      adminOnly: true,
      run: () => { navigateTo("noc"); loadIdleRadarTable(false); },
    },
    {
      label: curLang === "ko" ? "빠른 실행: 스마트 GPU 최적 매칭" : "Action: Auto-Match Best GPU",
      hint: "Allocator",
      run: () => { navigateTo("compute"); $("v40MatchGpuBtn")?.click(); },
    },
  ];
  return currentUserIsAdmin ? actions : actions.filter((a) => !a.adminOnly);
}

function updatePaletteHighlight() {
  const nodes = $("cmdPaletteList").querySelectorAll(".pal-item");
  nodes.forEach((n, i) => {
    n.classList.toggle("active", i === palActiveIdx);
    if (i === palActiveIdx) n.scrollIntoView({ block: "nearest" });
  });
}

function renderPaletteItems(filterText) {
  const list = $("cmdPaletteList");
  list.innerHTML = "";
  palEntries = [];
  palActiveIdx = 0;
  const q = (filterText || "").trim().toLowerCase();

  for (const act of getPaletteQuickActions()) {
    if (!q || act.label.toLowerCase().includes(q) || act.hint.toLowerCase().includes(q)) {
      palEntries.push(act);
    }
  }
  for (const [pageId, labels] of Object.entries(PAGE_TITLES)) {
    if (!currentUserIsAdmin && ADMIN_ONLY_PAGES.has(pageId)) continue;
    const label = `${labels.en} · ${labels.ko}`;
    if (!q || label.toLowerCase().includes(q) || pageId.includes(q)) {
      palEntries.push({
        label,
        hint: "Page",
        run: () => navigateTo(pageId),
      });
    }
  }
  if (q) {
    palEntries.push({
      label: `Ask Air-Gapped Copilot: "${filterText}"`,
      hint: "Copilot",
      run: () => {
        $("rightSidebar").classList.remove("collapsed");
        switchRightTab("copilot");
        askCopilot(filterText);
      },
    });
  }

  palEntries.forEach((entry, idx) => {
    const item = document.createElement("div");
    item.className = "pal-item" + (idx === 0 ? " active" : "");
    item.innerHTML = `<span>${esc(entry.label)}</span><span class="mono" style="color:var(--muted);">${esc(entry.hint)}</span>`;
    item.addEventListener("mouseenter", () => { palActiveIdx = idx; updatePaletteHighlight(); });
    item.addEventListener("click", () => { closePalette(); entry.run(); });
    list.appendChild(item);
  });
}

function openPalette() {
  $("cmdPaletteOverlay").style.display = "flex";
  $("cmdPaletteInput").value = "";
  renderPaletteItems("");
  $("cmdPaletteInput").focus();
}
function closePalette() { $("cmdPaletteOverlay").style.display = "none"; }

function switchRightTab(tab) {
  document.querySelectorAll(".rtab").forEach((b) => b.classList.toggle("active", b.getAttribute("data-rtab") === tab));
  document.querySelectorAll(".right-pane").forEach((p) => p.classList.toggle("active", p.id === "rtab-" + tab));
}

// Persist & restore accordion group states and right drawer state
function saveNavCollapsedState() {
  const collapsed = [...document.querySelectorAll(".nav-group.collapsed")].map((g) => g.getAttribute("data-group")).filter(Boolean);
  localStorage.setItem("gp_nav_collapsed", JSON.stringify(collapsed));
}
try {
  const savedCollapsed = JSON.parse(localStorage.getItem("gp_nav_collapsed") || "[]");
  if (Array.isArray(savedCollapsed)) {
    savedCollapsed.forEach((gid) => document.querySelector(`.nav-group[data-group="${gid}"]`)?.classList.add("collapsed"));
  }
} catch (_) {}
if (localStorage.getItem("gp_right_collapsed") !== "0") {
  $("rightSidebar")?.classList.add("collapsed");
}
applyLanguage(localStorage.getItem("gp_lang") || "en");

// --- Wire Event Listeners ---
document.querySelectorAll("[data-toggle-group]").forEach((btn) => {
  btn.addEventListener("click", () => {
    btn.closest(".nav-group")?.classList.toggle("collapsed");
    saveNavCollapsedState();
  });
});
document.querySelectorAll("#leftNav .nav-item").forEach((btn) => {
  btn.addEventListener("click", () => navigateTo(btn.getAttribute("data-page")));
});
document.querySelectorAll("[data-jump]").forEach((btn) => {
  btn.addEventListener("click", () => navigateTo(btn.getAttribute("data-jump")));
});
document.querySelectorAll(".topo-view-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTopoView(btn.getAttribute("data-tview")));
});
document.querySelectorAll("#telemetryWindowPills .time-pill").forEach((btn) => {
  btn.addEventListener("click", () => {
    telemetryWindow = btn.getAttribute("data-win") || "1h";
    document.querySelectorAll("#telemetryWindowPills .time-pill").forEach((b) => b.classList.toggle("active", b === btn));
    if (lastTopologyData) renderMonitoringCharts(telemetryHistory, lastTopologyData.cluster);
    if (selectedDrillNode && $("gpuDrilldownPanel")?.classList.contains("open")) {
      openServerGpuDrilldown(selectedDrillNode, selectedDrillGpu);
    }
  });
});
$("closeDrilldownBtn")?.addEventListener("click", () => {
  $("gpuDrilldownPanel")?.classList.remove("open");
  selectedDrillNode = null;
  selectedDrillGpu = null;
});
$("globalClusterSelect").addEventListener("change", async () => {
  const activeCid = ($("globalClusterSelect").value || "").trim();
  const cname = $("globalClusterSelect").selectedOptions?.[0]?.textContent || activeCid;
  renderMultiClusterBar(lastFleetClusters, activeCid);
  const wt = showToast(`Loading cluster '${cname}'…`, "loading", 0);
  try {
    await Promise.allSettled([
      refreshClusterTopology(true),
      loadClusterServicesAndStorage(true),
      loadIdleRadarTable(true),
      loadFleetOverview(true),
      loadSmartAllocations(true),
      loadSchedulerQueue(true),
    ]);
    startTelemetryStream();
  } finally {
    if (wt) wt.remove();
  }
  showToast(`Switched active cluster to ${cname}`, "ok", 3500);
});
$("refreshFleetBtn")?.addEventListener("click", () => loadFleetOverview(false));
$("topoMatrixNodeSelect")?.addEventListener("change", () => {
  if (lastTopologyData) renderTopoMatrix(lastTopologyData);
});
document.querySelectorAll(".rtab").forEach((btn) => {
  btn.addEventListener("click", () => switchRightTab(btn.getAttribute("data-rtab")));
});
document.querySelectorAll(".modal-tab").forEach((btn) => {
  btn.addEventListener("click", () => switchLoginTab(btn.getAttribute("data-ltab")));
});

$("mobileMenuBtn").addEventListener("click", () => $("leftSidebar").classList.toggle("mobile-open"));
$("rightDrawerBtn").addEventListener("click", () => {
  const isCol = $("rightSidebar").classList.toggle("collapsed");
  localStorage.setItem("gp_right_collapsed", isCol ? "1" : "0");
});
$("dismissChecklistBtn")?.addEventListener("click", () => {
  localStorage.setItem("gp_checklist_dismissed", "1");
  if ($("onboardingChecklist")) $("onboardingChecklist").style.display = "none";
});
$("switchRealClusterBtn")?.addEventListener("click", () => syncClusterTopology("k8s"));
$("copyKeyBtn")?.addEventListener("click", () => {
  const val = $("copyKeyBtn").dataset.keyVal || "";
  if (val) { navigator.clipboard?.writeText(val); showToast("API key copied to clipboard!", "ok"); }
});
document.querySelectorAll("#v40PresetChips .preset-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll("#v40PresetChips .preset-chip").forEach((c) => c.classList.toggle("active", c === chip));
    if (chip.dataset.preset) {
      const [wt, pb, ob] = chip.dataset.preset.split(":");
      if (wt) $("v40WorkloadType").value = wt;
      if (pb) $("v40ParamsB").value = pb;
      if (ob) $("v40Objective").value = ob;
    } else {
      if (chip.dataset.wtype) $("v40WorkloadType").value = chip.dataset.wtype;
      if (chip.dataset.params) $("v40ParamsB").value = chip.dataset.params;
      if (chip.dataset.obj) $("v40Objective").value = chip.dataset.obj;
    }
    $("v40MatchGpuBtn")?.click();
  });
});
$("themeToggleBtn").addEventListener("click", () => applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark"));
$("langToggleBtn").addEventListener("click", toggleLanguage);
$("authOpenBtn").addEventListener("click", () => openLoginModal("local"));
$("sidebarLoginBtn").addEventListener("click", () => openLoginModal("local"));
$("sidebarLogoutBtn").addEventListener("click", doLogout);
$("closeLoginModalBtn").addEventListener("click", () => { sessionStorage.setItem("gp_guest_dismissed", "1"); closeLoginModal(); });
$("continueGuestBtn").addEventListener("click", () => { sessionStorage.setItem("gp_guest_dismissed", "1"); closeLoginModal(); });
$("localLoginSubmitBtn").addEventListener("click", () => doLocalAuth("/api/v1/auth/login"));
$("bootstrapAdminBtn").addEventListener("click", () => doLocalAuth("/api/v1/auth/bootstrap-admin"));
["loginUsername", "loginPassword", "loginPasswordConfirm", "loginEmail"].forEach((id) => {
  $(id)?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") doLocalAuth(isBootstrapMode ? "/api/v1/auth/bootstrap-admin" : "/api/v1/auth/login");
  });
});
$("oidcLoginBtn").addEventListener("click", startOidcLogin);
$("connectBtn").addEventListener("click", () => { setToken($("tokenInput").value); syncAuthenticatedData(); });

$("openPaletteBtn").addEventListener("click", openPalette);
$("closePaletteBtn").addEventListener("click", closePalette);
$("cmdPaletteInput").addEventListener("input", (e) => renderPaletteItems(e.target.value));
$("cmdPaletteInput").addEventListener("keydown", (e) => {
  if (e.key === "Escape") { closePalette(); return; }
  if (e.key === "ArrowDown") {
    e.preventDefault();
    if (palEntries.length) { palActiveIdx = (palActiveIdx + 1) % palEntries.length; updatePaletteHighlight(); }
    return;
  }
  if (e.key === "ArrowUp") {
    e.preventDefault();
    if (palEntries.length) { palActiveIdx = (palActiveIdx - 1 + palEntries.length) % palEntries.length; updatePaletteHighlight(); }
    return;
  }
  if (e.key === "Enter") {
    e.preventDefault();
    if (palEntries[palActiveIdx]) {
      const target = palEntries[palActiveIdx];
      closePalette();
      target.run();
    } else if (e.target.value.trim()) {
      const q = e.target.value.trim();
      closePalette();
      $("rightSidebar").classList.remove("collapsed");
      switchRightTab("copilot");
      askCopilot(q);
    }
  }
});
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); }
  if (e.key === "Escape") { closePalette(); closeLoginModal(); }
});

$("rightCopilotSendBtn").addEventListener("click", () => {
  const q = $("rightCopilotInput").value.trim();
  $("rightCopilotInput").value = "";
  askCopilot(q);
});
$("rightCopilotInput").addEventListener("keydown", (e) => { if (e.key === "Enter") $("rightCopilotSendBtn").click(); });
$("copyInspectorBtn").addEventListener("click", () => {
  navigator.clipboard?.writeText($("inspectorBody").textContent || "");
  showToast("Copied JSON to clipboard.", "ok");
});

// Core & Extension Action Buttons
$("refreshMetricsBtn").addEventListener("click", loadPublicStatus);
$("sseToggleBtn").addEventListener("click", toggleSse);
$("launchWsBtn").addEventListener("click", launchWorkspace);
$("downloadCsvBtn").addEventListener("click", downloadChargebackCsv);
$("quoteMigBtn").addEventListener("click", quoteMig);
$("createKeyBtn").addEventListener("click", createScopedKey);
$("previewBpBtn").addEventListener("click", previewBlueprint);
$("loadAuditBtn").addEventListener("click", loadAuditChain);
$("refreshUsersBtn").addEventListener("click", () => loadUsersDirectory(false));
$("createUserBtn").addEventListener("click", createUserAccount);

$("submitWorkloadBtn").addEventListener("click", async () => {
  const tok = getToken(); const pid = $("projectInput").value.trim();
  if (!tok || !pid) { $("workloadActionMsg").textContent = "Connect with token and Project UUID first."; return; }
  const res = await apiReq("POST", "/api/v1/workloads", tok, { project_id: pid }, "ui-submit").catch((e) => { showToast(e.message, "bad"); return null; });
  if (res) { $("workloadActionMsg").textContent = `Submitted workload ${res.workload_id || res.id || "ok"}`; await syncAuthenticatedData(); }
});
$("requestLeaseBtn").addEventListener("click", async () => {
  const tok = getToken(); const pid = $("projectInput").value.trim();
  if (!tok || !pid) { showToast("Connect with Project UUID first.", "bad"); return; }
  const res = await apiReq("POST", "/api/v1/access-leases", tok, { project_id: pid, profile: "read-only" }, "ui-lease").catch((e) => { showToast(e.message, "bad"); return null; });
  if (res) { showToast("Requested AccessLease.", "ok"); await syncAuthenticatedData(); }
});
$("bookCalBtn").addEventListener("click", async () => {
  initCalendarDefaults();
  const startRaw = $("calStartInput")?.value;
  const startDt = startRaw ? new Date(startRaw) : new Date(Date.now() + 3600000);
  const durHrs = Math.max(1, Number($("calDurationHrs")?.value || 2));
  const endDt = new Date(startDt.getTime() + durHrs * 3600000);
  const res = await callAndLog("/api/v1/reservations/calendar", "POST", {
    title: $("calTitle").value.trim() || "GPU Reservation",
    gpu_sku: $("calSku")?.value || "NVIDIA-H100-80GB",
    gpu_count: Number($("calGpus").value || 1),
    start_at: startDt.toISOString(),
    end_at: endDt.toISOString(),
  }, null);
  if (res) {
    $("calMsg").textContent = `Reserved ${res.id} (${res.gpu_count} GPUs · ${durHrs}h)`;
    showToast("Calendar slot reserved!", "ok");
    loadCalendarTable(true);
  }
});
$("calFindSlotsBtn")?.addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/reservations/calendar/find-slots", "POST", {
    gpu_sku: $("calSku")?.value || "NVIDIA-H100-80GB",
    gpu_count: Number($("calGpus")?.value || 1),
    duration_hours: Number($("calDurationHrs")?.value || 2),
  }, null);
  if (res) renderSmartSlotCards(res);
});
document.querySelectorAll("#calViewTabs .topo-view-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchCalView(btn.getAttribute("data-cview")));
});
$("calPrevBtn")?.addEventListener("click", () => {
  if (calViewMode === "month") calAnchorDate = new Date(calAnchorDate.getFullYear(), calAnchorDate.getMonth() - 1, 1);
  else calAnchorDate = new Date(calAnchorDate.getTime() - 7 * 86400000);
  renderVisualCalendar(lastCalendarItems);
});
$("calNextBtn")?.addEventListener("click", () => {
  if (calViewMode === "month") calAnchorDate = new Date(calAnchorDate.getFullYear(), calAnchorDate.getMonth() + 1, 1);
  else calAnchorDate = new Date(calAnchorDate.getTime() + 7 * 86400000);
  renderVisualCalendar(lastCalendarItems);
});
$("calTodayBtn")?.addEventListener("click", () => { calAnchorDate = new Date(); renderVisualCalendar(lastCalendarItems); });
$("refreshCalBtn")?.addEventListener("click", () => loadCalendarTable(false));
$("refreshQueueBtn")?.addEventListener("click", () => loadSchedulerQueue(false));
$("submitSchedJobBtn")?.addEventListener("click", async () => {
  const targetCid = ($("schedJobCluster")?.value || $("globalClusterSelect")?.value || "").trim();
  const gpusVal = Math.max(0, Number($("schedJobGpus")?.value ?? 1));
  const storageVal = Math.max(0, Number($("schedJobStorageGib")?.value || 0));
  const volsRaw = ($("schedJobVolumes")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
  const imgVal = ($("schedJobImage")?.value || "").trim();
  const payload = {
    name: $("schedJobName")?.value.trim() || "gpu-job-" + Date.now().toString().slice(-4),
    gpus: gpusVal,
    gpu_sku: gpusVal === 0 ? "CPU-ONLY" : ($("calSku")?.value || $("v3Sku")?.value || "NVIDIA-H100-80GB"),
    priority_tier: $("schedJobPriority")?.value || "normal",
    estimated_minutes: 60,
  };
  if (storageVal > 0) payload.storage_gib = storageVal;
  if (volsRaw.length) payload.volume_mounts = volsRaw;
  const tagsRawS = ($("schedJobNodeTags")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
  if (tagsRawS.length) payload.required_node_tags = tagsRawS;
  const gitRepoS = ($("schedJobGitRepo")?.value || "").trim();
  if (gitRepoS) payload.git_repo = gitRepoS;
  const grantCodeS = ($("schedJobGrantCode")?.value || "").trim();
  if (grantCodeS) payload.grant_code = grantCodeS;
  if (imgVal) payload.image = imgVal;
  if (targetCid) payload.cluster_id = targetCid;
  const res = await callAndLog("/api/v1/scheduler/jobs", "POST", payload, "v3ControlLog");
  if (res) {
    showToast(`Enqueued ${res.name} (${res.state})`, "ok");
    loadSchedulerQueue(true);
  }
});
$("refreshArtifactsBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/artifacts", "GET", undefined, null);
  if (res) {
    const items = res.items || [];
    $("artMsg").textContent = `${items.length} registered artifacts`;
    $("artBody").innerHTML = items.length
      ? items.map((a) => `<tr><td>${esc(a.name)}</td><td>${esc(a.kind)}</td><td class="mono">${esc(a.version)}</td><td>${esc(a.size_gb)}</td><td class="mono">${esc(String(a.sha256 || "").slice(0, 14))}…</td></tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No shared artifacts registered yet.</td></tr>';
  }
});
$("scanAnomaliesBtn").addEventListener("click", () => callAndLog("/api/v1/telemetry/evaluate-anomalies", "POST", {}, "v34MonitorLog"));

$("plan3dBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/training/plan-3d-parallel", "POST", { model_params_b: Number($("v3ParamsB").value || 70), nodes: Number($("v3Nodes").value || 2), gpu_sku: $("v3Sku").value }, "v3ControlLog");
  renderSchedVisual("3d", res);
});
$("planGrpoBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/ai-workloads/grpo-plan", "POST", { model_params_b: Number($("v3ParamsB").value || 70), nodes: Number($("v3Nodes").value || 2), gpu_sku: $("v3Sku").value }, "v3ControlLog");
  renderSchedVisual("grpo", res);
});
$("simSchedBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/scheduler/simulate", "POST", { cluster_gpus: 16, jobs: [{ id: "j1", gpus: 8, duration_hours: 4, priority: 10 }, { id: "j2", gpus: 2, duration_hours: 1, priority: 5 }] }, "v3ControlLog");
  renderSchedVisual("sim", res);
});
$("loadPartitionsBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/scheduler/partitions", "GET", undefined, "v3ControlLog");
  renderSchedVisual("partitions", res);
});
$("approveJobBtn").addEventListener("click", () => {
  const jid = $("approveJobId").value.trim();
  if (!jid) { showToast("Enter a PendingApproval job_id first.", "bad"); return; }
  callAndLog(`/api/v1/scheduler/jobs/${encodeURIComponent(jid)}/approval`, "POST", { approved: true, note: "Approved via Console" }, "v3ControlLog");
});

$("evalIamBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/iam/evaluate", "POST", {
    principals: [$("iamPrincipal").value.trim() || "user:alice"], extra_roles: [$("iamRole").value],
    action: $("iamAction").value.trim() || "jobs:submit", resource: "*", context: { gpus: 2, priority_tier: "normal" },
  }, "iamSimLog");
  renderIamVisual("eval", res);
});
$("loadIamRolesBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/iam/roles", "GET", undefined, "iamSimLog");
  renderIamVisual("roles", res);
});

$("hfDeployBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/quick/deploy-model", "POST", { model_ref: $("hfDeployRef").value.trim() || "hf://Qwen/Qwen2.5-72B-Instruct", gpu_sku: $("v3Sku").value }, "v31DxLog");
  renderLlmVisual("deploy", res);
});
$("pgAnthropicBtn").addEventListener("click", async () => {
  const res = await callAndLog("/v1/messages", "POST", { model: $("pgModel").value.trim() || "qwen2.5-72b-instruct", max_tokens: 128, messages: [{ role: "user", content: $("pgPrompt").value.trim() || "Hello" }] }, "v31DxLog");
  renderLlmVisual("messages", res);
});
$("pgRerankBtn").addEventListener("click", async () => {
  const res = await callAndLog("/v1/rerank", "POST", { model: "bge-reranker-v2-m3", query: $("pgPrompt").value.trim() || "H100 utilization", documents: ["H100 cluster average GPU utilization is 87%.", "Cafeteria menu for Friday."], top_n: 2 }, "v31DxLog");
  renderLlmVisual("rerank", res);
});
$("diagOomBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/diagnostics/analyze-failure", "POST", { job_id: "sample-train-job", exit_code: 137, log_lines: ["RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB"] }, "v31DxLog");
  renderLlmVisual("oom", res);
});

$("calcRoiBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/capacity/roi-plan", "POST", { gpu_sku: $("v3Sku").value, gpu_count: Number($("roiGpus").value || 8), expected_utilization_pct: Number($("roiUtil").value || 75) }, "v32GovLog");
  renderFinopsVisual("roi", res);
});
$("evalToolBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/guardrails/tools/evaluate", "POST", { tool_name: $("toolCheckName").value.trim() || "deploy_production", arguments: { target: "prod-cluster" } }, "v32GovLog");
  renderFinopsVisual("tool", res);
});
$("exportDrBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/dr/export", "POST", {}, "v32GovLog");
  renderFinopsVisual("dr", res);
});

$("refreshClusterMonBtn").addEventListener("click", refreshClusterMonitor);
$("sampleClusterMonBtn").addEventListener("click", ingestSampleClusterMon);
$("syncK8sTopoBtn").addEventListener("click", () => syncClusterTopology("k8s"));
$("syncDemoTopoBtn").addEventListener("click", () => syncClusterTopology("demo"));
$("ovSyncK8sBtn").addEventListener("click", () => syncClusterTopology("k8s"));
$("ovLoadDemoBtn").addEventListener("click", () => syncClusterTopology("demo"));
$("nocRefreshInterval").addEventListener("change", (e) => setNocAutoRefresh(e.target.value));
$("topoStatusFilter").addEventListener("change", () => renderClusterTopology(lastTopologyData));
$("topoSkuFilter").addEventListener("change", () => renderClusterTopology(lastTopologyData));
$("loadIdleRadarBtn").addEventListener("click", () => loadIdleRadarTable(false));
$("loadAlertsBtn").addEventListener("click", () => loadAlertsTable(false));
$("nocLiveToggleBtn").addEventListener("click", toggleNocLive);

function renderJobsVisual(kind, data) {
  const box = $("v36VisualArea");
  if (!box || !data) return;
  if (kind === "plan") {
    const opts = data.options || data.plans || [];
    box.innerHTML = opts.length
      ? `<div class="cal-smart-grid">${opts.map((o) => `<div class="cal-smart-card">
          <div style="display:flex;justify-content:space-between;"><strong>${esc(o.mode || o.name || "Plan")}</strong><span class="badge ok">${esc(o.estimated_microcredits ?? o.cost_microcredits ?? "-")} µC</span></div>
          <div style="font-size:11.5px;color:var(--muted);">Savings: ${esc(o.discount_pct ?? o.savings_pct ?? 0)}% · Wait: ${esc(o.estimated_wait_min ?? 0)}m</div>
        </div>`).join("")}</div>`
      : `<div class="verdict-banner allow"><div><strong>Smart Submit Plan Ready</strong><div class="mono" style="font-size:11px;">${esc(data.recommendation || JSON.stringify(data).slice(0, 140))}</div></div></div>`;
  } else if (kind === "ckpts") {
    const items = data.items || data.checkpoints || [];
    box.innerHTML = items.length
      ? `<table><thead><tr><th>Checkpoint</th><th>Job</th><th>Size</th><th>Status</th></tr></thead><tbody>${items.map((c) => `<tr><td class="mono">${esc(c.id || c.name)}</td><td>${esc(c.job_id || "-")}</td><td class="mono">${esc(c.size_gib ?? "-")} GiB</td><td><span class="pill ok">${esc(c.status || "Ready")}</span></td></tr>`).join("")}</tbody></table>`
      : '<div style="font-size:12px;color:var(--muted);">No checkpoints recorded yet in catalog.</div>';
  } else if (kind === "slurm") {
    const sp = data.workload_spec || data.converted || data;
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Slurm #SBATCH Converted</strong><div class="mono" style="font-size:11.5px;">Job: ${esc(sp.job_name || sp.name || "llama3-sft")} · GPUs: ${esc(sp.gpus ?? sp.gpu_count ?? 4)} · Partition: ${esc(sp.partition || "gpu")}</div></div><span class="badge ok">Ready to Submit</span></div>`;
  }
}

function renderFreedomVisual(kind, data) {
  const box = $("v37VisualArea");
  if (!box || !data) return;
  if (kind === "app") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Demo App Deployed: ${esc(data.name || "app")}</strong><div class="mono" style="font-size:11.5px;">URL: ${esc(data.url || data.proxy_url || "/apps/" + (data.id || ""))} · Scale-to-Zero: ${esc(data.scale_to_zero_idle_min ?? 15)}m</div></div><span class="badge ok">${esc(data.status || "Running")}</span></div>`;
  } else if (kind === "pack") {
    const bins = data.gpus || data.bins || data.placements || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Multi-Model Packing Result</strong><div class="mono" style="font-size:11.5px;">GPUs Needed: ${esc(data.gpus_required ?? bins.length)} · Savings: ${esc(data.gpu_savings_pct ?? data.savings_pct ?? 0)}% · SKU: ${esc(data.gpu_sku || "")}</div></div><span class="badge ok">Bin-Packed</span></div>`;
  } else if (kind === "slots") {
    const slots = data.recommended_slots || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Found ${slots.length} Conflict-Free Slots</strong><div class="mono" style="font-size:11.5px;">${slots[0] ? `${esc(String(slots[0].start_at).slice(0, 16))} (${esc(slots[0].estimated_microcredits)} µC)` : "See Scheduler Calendar for interactive booking"}</div></div><button type="button" class="secondary" data-jump="scheduler">Open Calendar ↗</button></div>`;
  } else if (kind === "invoice") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Official Invoice Issued: ${esc(data.invoice_id || data.id || "")}</strong><div class="mono" style="font-size:11.5px;">Total: ${esc(data.total_microcredits ?? "-")} µC · SHA-256: ${esc(String(data.sha256 || "").slice(0, 18))}…</div></div><span class="badge ok">Verified</span></div>`;
  } else if (kind === "auto") {
    const matched = data.triggered_rules || data.matched || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>IF-THEN Automation Evaluation</strong><div class="mono" style="font-size:11.5px;">Triggered: ${esc(Array.isArray(matched) ? matched.length : matched)} rules (dry-run)</div></div><span class="badge">Evaluated</span></div>`;
  } else if (kind === "ide") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Zero-SSH IDE Connect Profile</strong><div class="mono" style="font-size:11.5px;">IDE: ${esc(data.ide || "vscode")} · Local Port: ${esc(data.local_port || 8888)}</div></div><span class="badge ok">Profile Ready</span></div>`;
  }
}

function renderOpsVisual(kind, data) {
  const box = $("v35VisualArea");
  if (!box || !data) return;
  if (kind === "reap") {
    const cands = data.reaped || data.candidates || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Idle-GPU Auto-Reaper (${data.dry_run ? "Dry-Run" : "Applied"})</strong><div class="mono" style="font-size:11.5px;">Candidates: ${esc(Array.isArray(cands) ? cands.length : cands)} · Reclaimed GPUs: ${esc(data.reclaimed_gpus ?? 0)}</div></div><span class="badge">Auto-Reaper</span></div>`;
  } else if (kind === "digest") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Daily Ops Digest Generated</strong><div class="mono" style="font-size:11.5px;">${esc(data.headline || data.summary || "Cluster health, alerts & cost digest ready.")}</div></div><span class="badge ok">Digest</span></div>`;
  } else if (kind === "journal") {
    const items = data.items || data.entries || [];
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Zero-SSH K8s Actuator Journal</strong><div class="mono" style="font-size:11.5px;">${items.length} audit entries recorded</div></div><span class="badge">K8s Journal</span></div>`;
  } else if (kind === "storage") {
    box.innerHTML = `<div class="verdict-banner allow"><div><strong>Extension Storage &amp; GC Stats</strong><div class="mono" style="font-size:11.5px;">Backend: ${esc(data.backend || "postgres")} · Keys: ${esc(data.total_keys ?? data.count ?? "-")}</div></div><span class="badge ok">Healthy</span></div>`;
  }
}

$("reapIdleBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/cluster-monitor/reap-idle", "POST", { force: true, dry_run: true }, "v35OpsLog");
  renderOpsVisual("reap", res);
});
$("dailyDigestBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/cluster-monitor/daily-digest", "POST", { dispatch: false }, "v35OpsLog");
  renderOpsVisual("digest", res);
});
$("migrateSlurmBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/migrate/slurm", "POST", { script_text: "#!/bin/bash\\n#SBATCH --job-name=llama3-sft\\n#SBATCH --partition=gpu\\n#SBATCH --nodes=2\\n#SBATCH --gres=gpu:h100:4\\n#SBATCH --time=06:00:00\\nsrun torchrun train.py --epochs 3" }, "v36UxLog");
  renderJobsVisual("slurm", res);
});
$("runEvalAbBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/evals/runs", "POST", {
    name: "ui-ab-eval",
    candidates: [{ name: "base-8b", model: "llama-3-8b", cost_per_1k_microcredits: 60 }, { name: "ft-72b", model: "qwen2.5-72b-instruct:lora", cost_per_1k_microcredits: 180 }],
    cases: [{ id: "c1", prompt: "Return GPU status JSON", expected: "ok", expect_json: true }, { id: "c2", prompt: "Explain DRA scheduling", expected: "DRA scheduling", required_keywords: ["dra"] }],
  }, "v31DxLog");
  renderLlmVisual("eval", res);
});

$("askCopilotBtn").addEventListener("click", () => askCopilot($("copilotQueryInput").value));
$("estimatePlanBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/advisor/submit-plan", "POST", { gpu_sku: $("v3Sku")?.value || "NVIDIA-H100-80GB", gpus: 4, duration_hours: 6 }, "v36UxLog");
  renderJobsVisual("plan", res);
});
$("bootstrapTeamBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/onboarding/bootstrap-team", "POST", { team_name: "demo-lab-" + Date.now().toString().slice(-4), monthly_budget_microcredits: 250000, volume_size_gib: 100 }, "iamSimLog");
  if (res) showToast(`Bootstrapped team '${res.team?.name || "ok"}'`, "ok");
});
$("listCkptsBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/checkpoints/catalog", "GET", undefined, "v36UxLog");
  renderJobsVisual("ckpts", res);
});
$("genIdeConnectBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/workspaces/ws-demo-01/connect-profile", "POST", { ide: "vscode", local_port: 8888 }, "v37Log");
  renderFreedomVisual("ide", res);
});

$("v37PackBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/serving-fleet/pack", "POST", {
    gpu_sku: $("v3Sku")?.value || "NVIDIA-H100-80GB",
    models: [{ name: "llama3-8b", kind: "llm", vram_gib: 16, kv_cache_gib: 12 }, { name: "bge-m3", kind: "embedding", vram_gib: 4, kv_cache_gib: 2 }, { name: "bge-reranker", kind: "reranker", vram_gib: 4, kv_cache_gib: 1 }, { name: "whisper-v3-turbo", kind: "audio", vram_gib: 6, kv_cache_gib: 2 }],
  }, "v37Log");
  renderFreedomVisual("pack", res);
});
$("v37SlotsBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/reservations/calendar/find-slots", "POST", { gpu_sku: $("calSku")?.value || "NVIDIA-H100-80GB", gpu_count: 1, duration_hours: 4 }, "v37Log");
  renderFreedomVisual("slots", res);
});
$("v37DeployAppBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/apps", "POST", { name: "ui-gradio-demo", framework: "gradio", gpu_count: 1, scale_to_zero_idle_min: 15 }, "v37Log");
  renderFreedomVisual("app", res);
});
$("v37InvoiceBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/billing/invoices/generate", "POST", { team_id: "nlp-core", cost_center: "CC-2026-AI", grant_code: "KETI-RND-01", line_items: [{ description: "GPU Training", gpu_sku: $("v3Sku")?.value || "NVIDIA-H100-80GB", gpu_hours: 48, unit_microcredits: 3100 }] }, "v37Log");
  renderFreedomVisual("invoice", res);
});
$("finopsInvoiceBtn")?.addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/billing/invoices/generate", "POST", { team_id: "nlp-core", cost_center: "CC-2026-AI", grant_code: "KETI-RND-01", line_items: [{ description: "Monthly GPU Compute", gpu_sku: $("v3Sku")?.value || "NVIDIA-H100-80GB", gpu_hours: 48, unit_microcredits: 3100 }] }, "v32GovLog");
  if (res && $("finopsVisualArea")) {
    $("finopsVisualArea").innerHTML = `<div class="verdict-banner allow"><div><strong>Official Invoice Generated: ${esc(res.invoice_id || res.id || "")}</strong><div class="mono" style="font-size:11.5px;">Total: ${esc(res.total_microcredits ?? "-")} µC · SHA-256: ${esc(String(res.sha256 || "").slice(0, 20))}…</div></div><span class="badge ok">Verified</span></div>`;
  }
});
$("v37EvalAutoBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/automations/evaluate", "POST", { event_type: "gpu.telemetry", metrics: { gpu_temp_c: 86 }, dry_run: true }, "v37Log");
  renderFreedomVisual("auto", res);
});

$("v40MatchGpuBtn").addEventListener("click", async () => {
  const payload = {
    workload_type: $("v40WorkloadType").value,
    model_params_b: parseFloat($("v40ParamsB").value || "14"),
    objective: $("v40Objective").value,
    cluster_id: $("v40TargetCluster")?.value || "auto",
  };
  const stRaw = $("v40StorageGib")?.value?.trim();
  if (stRaw) payload.required_storage_gib = parseFloat(stRaw);
  const emRaw = $("v40EstMinutes")?.value?.trim();
  if (emRaw) payload.estimated_minutes = parseFloat(emRaw);
  const utRaw = $("v40ExpectedUtil")?.value?.trim();
  if (utRaw) payload.expected_sm_util_pct = parseFloat(utRaw);
  const tgRaw = ($("v40RequiredTags")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
  if (tgRaw.length) payload.required_node_tags = tgRaw;
  const data = await callAndLog("/api/v1/allocator/match", "POST", payload, "v40Log");
  renderAllocatorCard(data);
});
$("v40AllocGpuBtn").addEventListener("click", async () => {
  const payload = {
    workload_name: "ui-smart-alloc",
    workload_type: $("v40WorkloadType").value,
    model_params_b: parseFloat($("v40ParamsB").value || "14"),
    objective: $("v40Objective").value,
    cluster_id: $("v40TargetCluster")?.value || "auto",
  };
  const stRaw = $("v40StorageGib")?.value?.trim();
  if (stRaw) payload.required_storage_gib = parseFloat(stRaw);
  const emRaw2 = $("v40EstMinutes")?.value?.trim();
  if (emRaw2) payload.estimated_minutes = parseFloat(emRaw2);
  const utRaw2 = $("v40ExpectedUtil")?.value?.trim();
  if (utRaw2) payload.expected_sm_util_pct = parseFloat(utRaw2);
  const tgRaw2 = ($("v40RequiredTags")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
  if (tgRaw2.length) payload.required_node_tags = tgRaw2;
  const data = await callAndLog("/api/v1/allocator/allocate", "POST", payload, "v40Log");
  renderAllocatorCard(data);
  if (data && data.allocated) {
    showToast(`Allocated ${data.allocation.gpu_sku} on ${data.allocation.cluster_id || "cluster"} (${data.allocation.id})`, "ok");
    refreshClusterTopology(true);
    loadSmartAllocations(true);
    loadFleetOverview(true);
  }
});
$("v40ListAllocsBtn").addEventListener("click", () => loadSmartAllocations(false));
$("v40K8sJournalBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/execution/k8s/journal", "GET", undefined, "v35OpsLog");
  renderOpsVisual("journal", res);
});
$("v40StorageStatsBtn").addEventListener("click", async () => {
  const res = await callAndLog("/api/v1/ops/storage/stats", "GET", undefined, "v35OpsLog");
  renderOpsVisual("storage", res);
});

// Delegated actions (Password eye toggle, Stop WS, Revoke Key, Release GPU, Ack/Resolve Alert, Cancel Calendar, Workloads/Leases/Users)
document.body.addEventListener("click", async (e) => {
  const drillEl = e.target.closest("[data-open-drill], [data-jump-drill]");
  if (drillEl) {
    const targetNode = drillEl.dataset.openDrill || drillEl.dataset.jumpDrill;
    const targetGpu = drillEl.dataset.drillGpu !== undefined ? Number(drillEl.dataset.drillGpu) : null;
    if (drillEl.dataset.jumpDrill) navigateTo("telemetry");
    openServerGpuDrilldown(targetNode, targetGpu);
    return;
  }
  const btn = e.target.closest("button");
  if (!btn) return;
  if (btn.dataset.monitorCluster) {
    const cid = btn.dataset.monitorCluster;
    const sel = $("globalClusterSelect");
    if (sel) {
      if (![...sel.options].some((o) => o.value === cid)) {
        const opt = document.createElement("option");
        opt.value = cid;
        opt.textContent = `${cid}`;
        sel.appendChild(opt);
      }
      sel.value = cid;
      sel.dispatchEvent(new Event("change"));
    }
    navigateTo("telemetry");
    return;
  }
  if (btn.dataset.switchFleetCluster) {
    const cid = btn.dataset.switchFleetCluster;
    const sel = $("globalClusterSelect");
    if (sel) {
      if (![...sel.options].some((o) => o.value === cid)) {
        const opt = document.createElement("option");
        opt.value = cid;
        opt.textContent = `${cid}`;
        sel.appendChild(opt);
      }
      sel.value = cid;
      sel.dispatchEvent(new Event("change"));
    }
    return;
  }
  if (btn.dataset.togglePw) {
    const inp = $(btn.dataset.togglePw);
    if (inp) {
      const show = inp.type === "password";
      inp.type = show ? "text" : "password";
      btn.textContent = show ? "" : "";
    }
    return;
  }
  const tok = getToken();
  if (!tok) return;
  try {
    if (btn.dataset.releaseAlloc) {
      await apiReq("POST", `/api/v1/allocator/release/${encodeURIComponent(btn.dataset.releaseAlloc)}`, tok, {});
      showToast("Smart GPU allocation released.", "ok");
      await loadSmartAllocations(true);
      refreshClusterTopology(true);
    } else if (btn.dataset.ackAlert) {
      await apiReq("POST", `/api/v1/cluster-monitor/alerts/${encodeURIComponent(btn.dataset.ackAlert)}/ack`, tok, {});
      showToast("Alert acknowledged.", "ok");
      await loadAlertsTable(true);
    } else if (btn.dataset.resolveAlert) {
      await apiReq("POST", `/api/v1/cluster-monitor/alerts/${encodeURIComponent(btn.dataset.resolveAlert)}/resolve`, tok, {});
      showToast("Alert resolved.", "ok");
      await loadAlertsTable(true);
    } else if (btn.dataset.cancelCal) {
      await apiReq("POST", `/api/v1/reservations/calendar/${encodeURIComponent(btn.dataset.cancelCal)}/cancel`, tok, {});
      showToast("Calendar reservation cancelled.", "ok");
      await loadCalendarTable(true);
    } else if (btn.dataset.bookSmartStart) {
      const res = await apiReq("POST", "/api/v1/reservations/calendar", tok, {
        title: $("calTitle")?.value.trim() || "Smart Slot Reservation",
        gpu_sku: $("calSku")?.value || "NVIDIA-H100-80GB",
        gpu_count: Number($("calGpus")?.value || 1),
        start_at: btn.dataset.bookSmartStart,
        end_at: btn.dataset.bookSmartEnd,
      });
      if (res) {
        if ($("calStartInput") && btn.dataset.bookSmartLocal) $("calStartInput").value = btn.dataset.bookSmartLocal;
        showToast(`Booked smart slot (${res.id})!`, "ok");
        await loadCalendarTable(true);
      }
    } else if (btn.dataset.approveQjob) {
      await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(btn.dataset.approveQjob)}/approval`, tok, { approved: true, note: "1-Click Console Approval", force_admin: true });
      showToast("Job approved!", "ok");
      await loadSchedulerQueue(true);
    } else if (btn.dataset.rejectQjob) {
      await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(btn.dataset.rejectQjob)}/approval`, tok, { approved: false, note: "Rejected via Console", force_admin: true });
      showToast("Job rejected.", "ok");
      await loadSchedulerQueue(true);
    } else if (btn.dataset.expediteQjob) {
      await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(btn.dataset.expediteQjob)}/expedite`, tok, { reason: "Expedited via Console" });
      showToast("Job expedited to front of queue!", "ok");
      await loadSchedulerQueue(true);
    } else if (btn.dataset.viewPodLog) {
      const [ns, pod] = btn.dataset.viewPodLog.split("/");
      if (ns && pod) openPodLogModal(ns, pod);
    } else if (btn.dataset.revokeKey) {
      await apiReq("POST", `/api/v1/api-keys/${encodeURIComponent(btn.dataset.revokeKey)}/revoke`, tok, {});
      showToast("API key revoked.", "ok");
      const keys = await apiReq("GET", "/api/v1/api-keys", tok);
      renderKeysTable(keys.items || []);
    } else if (btn.dataset.stopWs) {
      await apiReq("POST", `/api/v1/workspaces/${encodeURIComponent(btn.dataset.stopWs)}/stop`, tok, {});
      showToast("Workspace stopped & snapshotted.", "ok");
      const wsData = await apiReq("GET", "/api/v1/workspaces", tok);
      renderWorkspacesTable(wsData);
    } else if (btn.dataset.cancelWorkload) {
      await apiReq("POST", `/api/v1/workloads/${encodeURIComponent(btn.dataset.cancelWorkload)}/cancel`, tok, {}, "ui-cancel");
      await syncAuthenticatedData();
    } else if (btn.dataset.approveLease) {
      await apiReq("POST", `/api/v1/access-leases/${encodeURIComponent(btn.dataset.approveLease)}/approve`, tok, {}, "ui-approve");
      await syncAuthenticatedData();
    } else if (btn.dataset.revokeLease) {
      await apiReq("POST", `/api/v1/access-leases/${encodeURIComponent(btn.dataset.revokeLease)}/revoke`, tok, {}, "ui-revoke");
      await syncAuthenticatedData();
    } else if (btn.dataset.toggleUser) {
      const nextSt = btn.dataset.curStatus === "Active" ? "Suspended" : "Active";
      await apiReq("PATCH", `/api/v1/users/${encodeURIComponent(btn.dataset.toggleUser)}`, tok, { status: nextSt });
      showToast(`User status updated to ${nextSt}.`, "ok");
      await loadUsersDirectory(true);
    } else if (btn.dataset.deleteUser) {
      await apiReq("DELETE", `/api/v1/users/${encodeURIComponent(btn.dataset.deleteUser)}`, tok);
      showToast("User deleted.", "ok");
      await loadUsersDirectory(true);
    }
  } catch (err) {
    showToast(err.message, "bad");
  }
});

// --- v4.6.0 Cluster Services Placement Map & Real Storage / DiskPressure ---
let lastServicesData = null;
let lastStorageData = null;
let svcCatFilter = "all";

function switchSvcView(view) {
  document.querySelectorAll("#svcViewTabs .topo-view-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-sview") === view));
  ["nodes", "list", "storage", "registries"].forEach((v) => {
    const el = $("svcView-" + v);
    if (el) el.style.display = v === view ? "" : "none";
  });
  if (view === "registries") loadContainerRegistries(true);
}

function showServiceInspector(svcId, targetElId = "svcInspector") {
  const box = $(targetElId);
  if (!box || !lastServicesData) return;
  const it = (lastServicesData.items || []).find((x) => x.id === svcId);
  if (!it) return;
  box.classList.add("open");
  const podsHtml = (it.pods || []).length
    ? `<table><thead><tr><th>Pod Name</th><th>Node</th><th>Pod IP</th><th>Phase</th><th>Restarts</th><th>Logs</th></tr></thead><tbody>${it.pods.map((p) => `<tr>
        <td class="mono">${esc(p.name)}</td><td class="mono"><strong>${esc(p.node || "-")}</strong></td>
        <td class="mono">${esc(p.pod_ip || "-")}</td><td><span class="pill ${p.ready ? "ok" : "warn"}">${esc(p.phase)}</span></td>
        <td class="mono">${esc(p.restarts)}</td>
        <td><button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-view-pod-log="${esc(it.namespace)}/${esc(p.name)}">Logs</button></td></tr>`).join("")}</tbody></table>`
    : '<div class="page-sub">No running pods matched this resource.</div>';
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
      <div><strong>${esc(it.name)}</strong> <span class="badge">${esc(it.kind)}</span> <span class="mono" style="color:var(--muted);">${esc(it.namespace)}</span></div>
      <span class="pill ${it.status === "Healthy" ? "ok" : (it.status === "Scaled0" ? "warn" : "bad")}">${esc(it.status)} (${esc(it.ready_replicas)}/${esc(it.desired_replicas)})</span>
    </div>
    <div class="topo-stats" style="margin-bottom:8px;">
      <span>Category: <strong>${esc(it.category_label)}</strong></span>
      <span>Nodes: <strong class="mono">${esc((it.nodes || []).join(", ") || "-")}</strong></span>
      <span>Service Type: <strong>${esc(it.service_type || "None")}</strong></span>
      <span>ClusterIP: <strong class="mono">${esc(it.cluster_ip || "-")}</strong></span>
      <span>Ports: <strong class="mono">${esc((it.ports || []).join(", ") || "-")}</strong></span>
    </div>
    ${(it.images || []).length ? `<div class="mono" style="font-size:11px;color:var(--muted);margin-bottom:8px;word-break:break-all;">Images: ${esc(it.images.join(" · "))}</div>` : ""}
    ${podsHtml}
  `;
}

function renderServicesPlacementBoard(svcData, storData) {
  const board = $("svcPlacementBoard");
  if (!board) return;
  const byNode = svcData?.by_node || {};
  const storByNode = {};
  for (const sn of storData?.nodes || []) storByNode[sn.node] = sn;
  const nodeNames = [...new Set([...Object.keys(byNode), ...Object.keys(storByNode)])].sort();
  if (svcData?.empty_cluster_registry || storData?.empty_cluster_registry) {
    board.innerHTML = `<div class="mc-empty-card" style="grid-column:1/-1;">
      <h4>No Kubernetes Cluster Registered Yet</h4>
      <div style="font-size:12.5px;margin-bottom:10px;">Register a cluster via kubeconfig in <strong>Clusters (Kubeconfig)</strong> to inspect services placement &amp; Longhorn/PVC storage.</div>
      <button type="button" data-jump="clusters">Register First Cluster</button>
    </div>`;
    return;
  }
  if (svcData?.unreachable || storData?.unreachable) {
    board.innerHTML = `<div class="mc-empty-card" style="grid-column:1/-1;border-color:rgba(220,38,38,0.45);">
      <h4 style="color:var(--bad);">Cluster Unreachable: ${esc(svcData?.cluster_name || storData?.cluster_name || "Cluster")}</h4>
      <div class="mono" style="font-size:11.5px;margin-bottom:6px;">${esc(svcData?.error || storData?.error || "Connection timed out")}</div>
      <div style="font-size:12px;">${esc(svcData?.hint || storData?.hint || "")}</div>
    </div>`;
    return;
  }
  if (!nodeNames.length) {
    board.innerHTML = '<div style="color:var(--muted);padding:12px;">No cluster services discovered on this cluster yet.</div>';
    return;
  }
  const catOrder = ["registry", "storage_db", "monitoring", "gpu_scheduler", "network_control", "workloads"];
  const catsMeta = svcData?.categories || {};
  board.innerHTML = nodeNames.map((nName) => {
    const svcs = (byNode[nName] || []).slice().sort((a, b) => catOrder.indexOf(a.category) - catOrder.indexOf(b.category) || a.name.localeCompare(b.name));
    const st = storByNode[nName];
    const diskBarHtml = st ? `
      <div style="padding:6px 8px;border-radius:7px;background:var(--surface);border:1px solid ${st.disk_pressure ? "rgba(220,38,38,0.45)" : "var(--border)"};font-size:11px;">
        <div style="display:flex;justify-content:space-between;">
          <span>Storage Free: <strong>${esc(st.schedulable_available_gib)} GiB</strong> / ${esc(st.total_gib)} GiB</span>
          ${st.disk_pressure ? '<span class="pill bad">DiskPressure</span>' : '<span class="pill ok">Disk OK</span>'}
        </div>
        <div class="mini-bar" style="margin-top:4px;"><div class="mini-bar-fill ${st.disk_pressure ? "bad" : ""}" style="width:${Math.min(100, Number(st.used_pct || 0))}%"></div></div>
      </div>` : "";
    const chipsHtml = svcs.length
      ? svcs.map((s) => {
          const ico = catsMeta[s.category]?.icon || "";
          const portTxt = (s.node_ports && s.node_ports.length) ? s.node_ports[0] : (s.ports && s.ports[0] ? s.ports[0] : s.kind);
          return `<button type="button" class="svc-chip cat-${esc(s.category)}" data-inspect-svc="${esc(s.id)}">
            <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${ico} <strong>${esc(s.name)}</strong> <span class="mono" style="color:var(--muted);">${esc(s.namespace)}</span></span>
            <span class="mono" style="white-space:nowrap;color:var(--muted);">${esc(portTxt)}</span>
          </button>`;
        }).join("")
      : '<div style="color:var(--muted);font-size:11px;">No active services scheduled on this node.</div>';
    return `<div class="svc-node-col">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-size:14px;">${esc(nName)}</strong>
        <span class="badge">${svcs.length} services</span>
      </div>
      ${diskBarHtml}
      <div class="svc-chip-list">${chipsHtml}</div>
    </div>`;
  }).join("");
}

function renderServicesTable() {
  const tb = $("svcTableBody");
  if (!tb || !lastServicesData) return;
  const nodeF = $("svcNodeFilter")?.value || "all";
  const q = ($("svcSearchInput")?.value || "").trim().toLowerCase();
  const items = (lastServicesData.items || []).filter((it) => {
    if (svcCatFilter !== "all" && it.category !== svcCatFilter) return false;
    if (nodeF !== "all" && !(it.nodes || []).includes(nodeF)) return false;
    if (q && !(it.name.toLowerCase().includes(q) || it.namespace.toLowerCase().includes(q) || (it.images || []).join(" ").toLowerCase().includes(q))) return false;
    return true;
  });
  if ($("svcListCount")) $("svcListCount").textContent = `${items.length} of ${(lastServicesData.items || []).length} items`;
  tb.innerHTML = items.length
    ? items.map((it) => `<tr style="cursor:pointer;" data-inspect-svc-list="${esc(it.id)}">
        <td><strong>${esc(it.name)}</strong><div class="mono" style="color:var(--muted);">${esc(it.kind)}</div></td>
        <td><span class="badge">${esc(it.category_label)}</span></td>
        <td class="mono">${esc(it.namespace)}</td>
        <td class="mono">${esc((it.nodes || []).join(", ") || "-")}</td>
        <td class="mono">${esc(it.cluster_ip || "-")} ${it.ports?.length ? `(${esc(it.ports.slice(0, 2).join(", "))})` : ""}</td>
        <td class="mono">${esc(it.ready_replicas)}/${esc(it.desired_replicas)}</td>
        <td><span class="pill ${it.status === "Healthy" ? "ok" : (it.status === "Scaled0" ? "warn" : "bad")}">${esc(it.status)}</span></td>
      </tr>`).join("")
    : '<tr><td colspan="7" style="color:var(--muted);">No services match the active filter.</td></tr>';
}

function renderStoragePanels(storData) {
  if (!storData) return;
  const scStrip = $("storageClassesStrip");
  if (scStrip) {
    scStrip.innerHTML = (storData.storage_classes || []).map((sc) =>
      `<span class="badge ${sc.is_default ? "ok" : ""}">${esc(sc.name)}${sc.is_default ? " (default)" : ""} · ${esc(sc.reclaim_policy)}</span>`
    ).join("");
  }
  const scDl = $("volScDatalist");
  if (scDl) {
    scDl.innerHTML = (storData.storage_classes || []).map((sc) => `<option value="${esc(sc.name)}"></option>`).join("");
    const defSc = (storData.storage_classes || []).find((sc) => sc.is_default) || (storData.storage_classes || [])[0];
    if (defSc && $("volScInput") && !$("volScInput").value) $("volScInput").value = defSc.name;
  }
  const grid = $("storageDisksGrid");
  if (grid) {
    const cards = [];
    for (const n of storData.nodes || []) {
      for (const d of n.disks || []) {
        cards.push(`<div class="disk-card ${d.disk_pressure ? "pressure" : ""}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
            <strong>${esc(n.node)} · ${esc(d.name)}</strong>
            <span class="pill ${d.disk_pressure ? "bad" : (d.schedulable ? "ok" : "warn")}">${d.disk_pressure ? "DiskPressure" : (d.schedulable ? "Schedulable" : "Unschedulable")}</span>
          </div>
          <div class="mono" style="color:var(--muted);font-size:11px;margin-bottom:6px;">${esc(d.path || "/")} (${esc(d.provider)}) · ${esc(d.replica_count || 0)} replicas</div>
          <div style="display:flex;justify-content:space-between;font-size:11.5px;">
            <span>Avail: <strong>${esc(d.available_gib)} GiB</strong> / ${esc(d.max_gib)} GiB</span>
            <strong>${esc(d.used_pct)}% used</strong>
          </div>
          <div class="mini-bar" style="margin:5px 0;"><div class="mini-bar-fill ${d.disk_pressure ? "bad" : ""}" style="width:${Math.min(100, Number(d.used_pct || 0))}%"></div></div>
          <div class="mono" style="font-size:10.5px;color:var(--muted);">Scheduled: ${esc(d.scheduled_gib)} GiB${d.reason ? ` · ${esc(d.reason)}` : ""}</div>
        </div>`);
      }
    }
    grid.innerHTML = cards.length ? cards.join("") : '<div style="color:var(--muted);padding:12px;">No physical disks discovered yet.</div>';
  }
  const nsRows = storData.pvc_by_namespace || [];
  if ($("pvcNsCount")) $("pvcNsCount").textContent = `${nsRows.length} namespaces`;
  if ($("pvcNsBody")) {
    $("pvcNsBody").innerHTML = nsRows.length
      ? nsRows.map((r) => `<tr><td class="mono"><strong>${esc(r.namespace)}</strong></td><td class="mono">${esc(r.pvc_count)}</td><td class="mono"><strong>${esc(r.total_gib)} GiB</strong></td><td class="mono">${esc((r.storage_classes || []).join(", "))}</td></tr>`).join("")
      : '<tr><td colspan="4" style="color:var(--muted);">No PersistentVolumeClaims found.</td></tr>';
  }
  const orphs = storData.orphan_pvs || [];
  if ($("orphanPvCount")) $("orphanPvCount").textContent = `${orphs.length} volumes`;
  if ($("orphanPvBody")) {
    $("orphanPvBody").innerHTML = orphs.length
      ? orphs.map((p) => `<tr><td class="mono">${esc(p.name)}</td><td><span class="pill warn">${esc(p.phase)}</span></td><td class="mono"><strong>${esc(p.capacity_gib)} GiB</strong></td><td class="mono">${esc(p.storage_class)}</td><td class="mono">${esc(p.former_claim || "-")}</td></tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--ok);">✓ No Released/Orphan PVs wasting space.</td></tr>';
  }
}

async function loadManagedVolumes(silent = false) {
  const tok = getToken();
  if (!tok) return;
  try {
    const cq = getSelectedClusterParam("?");
    const res = await apiReq("GET", `/api/v1/volumes${cq}`, tok);
    const items = res.items || [];
    const usage = res.usage || {};
    if ($("volQuotaSummaryBadge")) {
      $("volQuotaSummaryBadge").textContent = `${usage.volume_count ?? items.length} volumes · ${usage.persistent_gib ?? 0} GiB persistent`;
    }
    const tb = $("managedVolumesBody");
    if (!tb) return;
    if (!items.length) {
      tb.innerHTML = '<tr><td colspan="9" style="color:var(--muted);">No managed volumes registered yet. Click <strong>+ Create / Adopt Volume</strong> to provision a K8s PVC or attach S3/NFS storage.</td></tr>';
      return;
    }
    const tierBadge = {
      pvc_managed: '<span class="pill ok">K8s PVC</span>',
      pvc_existing: '<span class="pill">Adopted PVC</span>',
      object_s3: '<span class="pill warn">Object S3</span>',
      nfs: '<span class="pill">NFS</span>',
    };
    tb.innerHTML = items.map((v) => {
      const src = v.tier === "object_s3"
        ? (v.bucket_uri || "-")
        : (v.tier === "nfs" ? `${v.nfs_server || ""}:${v.nfs_path || ""}` : `${v.storage_class || "-"} (${v.namespace || "default"}/${v.k8s_pvc_name || "-"})`);
      const ph = v.k8s_phase || v.state || "Ready";
      const phCls = (ph === "Bound" || ph === "Ready") ? "ok" : (ph === "NotFoundInCluster" ? "bad" : "warn");
      const canSync = (v.tier === "pvc_managed" || v.tier === "pvc_existing");
      const canSyncS3Sec = (v.tier === "object_s3" && Boolean(v.secret_name));
      const snapCount = Array.isArray(v.snapshots) ? v.snapshots.length : 0;
      const ttlNote = v.expires_at ? `<div class="mono" style="font-size:10px;color:var(--warn);">TTL: ${esc(String(v.expires_at).slice(0, 10))}</div>` : "";
      return `<tr>
        <td><strong>${esc(v.name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(v.id)}${snapCount ? ` · ${snapCount} snap(s)` : ""}</div>${ttlNote}</td>
        <td>${tierBadge[v.tier] || esc(v.tier || "pvc_managed")}</td>
        <td class="mono">${esc(v.cluster_id || "all")}</td>
        <td class="mono" style="font-size:11.5px;">${esc(src)}</td>
        <td class="mono"><strong>${esc(v.size_gib)} GiB</strong></td>
        <td class="mono">${esc(v.access_mode || "RWX")}</td>
        <td class="mono">${esc(v.mount_path || "/mnt/shared")}</td>
        <td><span class="pill ${phCls}">${esc(ph)}</span></td>
        <td style="white-space:nowrap;">
          <button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="openVolumeFilesModal('${esc(v.id)}','${esc(v.name)}')">Files</button>
          ${canSync ? `<button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="syncManagedVolume('${esc(v.id)}')">Sync</button>` : ""}
          ${canSync ? `<button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="snapshotManagedVolume('${esc(v.id)}')">Snap</button>` : ""}
          ${canSyncS3Sec ? `<button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="syncVolumeS3Secret('${esc(v.id)}')">Sync Secret</button>` : ""}
          <button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="resizeManagedVolume('${esc(v.id)}',${Number(v.size_gib || 0)})">Resize</button>
          <button type="button" class="btn" style="padding:3px 7px;font-size:11px;color:var(--bad);" onclick="deleteManagedVolume('${esc(v.id)}','${esc(v.tier || "pvc_managed")}',${v.provisioned_live ? "true" : "false"})">Delete</button>
        </td>
      </tr>`;
    }).join("");
  } catch (err) {
    if (!silent) showToast(`Volume load error: ${err.message}`, "bad");
  }
}

function updateVolTierFields() {
  const t = $("volTierSelect") ? $("volTierSelect").value : "pvc_managed";
  const isPvc = (t === "pvc_managed" || t === "pvc_existing");
  document.querySelectorAll(".vol-field-pvc").forEach((el) => { el.style.display = isPvc ? "" : "none"; });
  document.querySelectorAll(".vol-field-existing").forEach((el) => { el.style.display = (t === "pvc_existing") ? "" : "none"; });
  document.querySelectorAll(".vol-field-s3").forEach((el) => { el.style.display = (t === "object_s3") ? "" : "none"; });
  document.querySelectorAll(".vol-field-nfs").forEach((el) => { el.style.display = (t === "nfs") ? "" : "none"; });
}

async function submitCreateManagedVolume() {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  const tier = $("volTierSelect").value;
  const payload = {
    name: ($("volNameInput").value || "").trim(),
    tier,
    size_gib: parseInt($("volSizeInput").value || "100", 10),
    access_mode: $("volAccessSelect").value,
    mount_path: ($("volMountInput").value || "/mnt/shared").trim(),
    namespace: ($("volNsInput").value || "default").trim(),
    storage_class: ($("volScInput").value || "longhorn").trim(),
    existing_pvc_name: ($("volExistingPvcInput").value || "").trim() || undefined,
    bucket_uri: ($("volBucketInput").value || "").trim() || undefined,
    endpoint_url: ($("volEndpointInput").value || "").trim() || undefined,
    secret_name: ($("volSecretInput").value || "").trim() || undefined,
    nfs_server: ($("volNfsServerInput").value || "").trim() || undefined,
    nfs_path: ($("volNfsPathInput").value || "").trim() || undefined,
    ttl_days: (() => { const n = parseInt($("volTtlInput")?.value || "0", 10); return n > 0 ? n : undefined; })(),
    provision_k8s: Boolean($("volProvisionLiveChk") && $("volProvisionLiveChk").checked),
  };
  const activeCid = ($("globalClusterSelect")?.value || "").trim();
  if (activeCid && (tier === "pvc_managed" || tier === "pvc_existing")) {
    payload.cluster_id = activeCid;
  }
  try {
    const rec = await apiReq("POST", "/api/v1/volumes", tok, payload);
    showToast(`Volume '${rec.name}' saved (${rec.k8s_phase || rec.state})`, "ok");
    if ($("volCreateBox")) $("volCreateBox").style.display = "none";
    if ($("volNameInput")) $("volNameInput").value = "";
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Create volume failed: ${err.message}`, "bad");
  }
}

async function syncManagedVolume(vid) {
  const tok = getToken();
  if (!tok) return;
  try {
    const rec = await apiReq("POST", `/api/v1/volumes/${encodeURIComponent(vid)}/sync`, tok, {});
    showToast(`Synced '${rec.name}': ${rec.k8s_phase}`, "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Sync failed: ${err.message}`, "bad");
  }
}

async function snapshotManagedVolume(vid) {
  const tok = getToken();
  if (!tok) return;
  const label = prompt("Snapshot label (optional):", `snap-${new Date().toISOString().slice(0, 10)}`);
  if (label === null) return;
  const live = confirm("Submit live Kubernetes CSI VolumeSnapshot to the cluster? (Cancel = manifest/catalog only)");
  try {
    const snap = await apiReq("POST", `/api/v1/volumes/${encodeURIComponent(vid)}/snapshots`, tok, { label: label.trim(), create_k8s_snapshot: live });
    showToast(`Snapshot '${snap.label}' created (${snap.k8s_status || "OK"})`, "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Snapshot failed: ${err.message}`, "bad");
  }
}

async function syncVolumeS3Secret(vid) {
  const tok = getToken();
  if (!tok) return;
  const cid = ($("globalClusterSelect")?.value || "").trim();
  const ns = prompt("Target Kubernetes namespace for S3 Secret sync:", "default");
  if (!ns) return;
  try {
    const res = await apiReq("POST", `/api/v1/volumes/${encodeURIComponent(vid)}/sync-secret`, tok, { cluster_id: cid, namespace: ns.trim(), dry_run: false });
    showToast(`Synced K8s Secret '${res.k8s_secret_name}' (${res.action || "ok"}) to ${res.namespace}`, "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`S3 Secret sync failed: ${err.message}`, "bad");
  }
}

async function resizeManagedVolume(vid, currentGib) {
  const tok = getToken();
  if (!tok) return;
  const raw = prompt(`Expand volume ${vid} (current: ${currentGib} GiB). Enter new size in GiB:`, String(Math.max(currentGib + 50, 100)));
  if (!raw) return;
  const newSize = parseInt(raw, 10);
  if (!Number.isFinite(newSize) || newSize <= currentGib) {
    showToast(`New size must be > ${currentGib} GiB (PVC shrink not supported).`, "bad");
    return;
  }
  try {
    const rec = await apiReq("POST", `/api/v1/volumes/${encodeURIComponent(vid)}/resize`, tok, { new_size_gib: newSize, patch_k8s: true });
    showToast(`Resized '${rec.name}' to ${rec.size_gib} GiB`, "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Resize failed: ${err.message}`, "bad");
  }
}

async function gcExpiredManagedVolumes() {
  const tok = getToken();
  if (!tok) return;
  try {
    const preview = await apiReq("POST", "/api/v1/volumes/gc", tok, { dry_run: true, delete_k8s_pvc: false });
    const count = preview.expired_count || 0;
    const skipped = (preview.skipped_in_use || []).length;
    if (count === 0) {
      showToast(skipped ? `0 reclaimable expired volumes (${skipped} expired still mounted by active jobs)` : "No TTL-expired volumes found.", "ok");
      return;
    }
    const ok = confirm(`Found ${count} TTL-expired unused volume(s) (${skipped} skipped in-use). Delete expired catalog entries now?`);
    if (!ok) return;
    const res = await apiReq("POST", "/api/v1/volumes/gc", tok, { dry_run: false, delete_k8s_pvc: false });
    showToast(`GC cleaned ${(res.deleted_ids || []).length} expired volume(s) (${res.reclaimable_or_reclaimed_gib || 0} GiB).`, "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Volume GC failed: ${err.message}`, "bad");
  }
}

async function deleteManagedVolume(vid, tier, isLive) {
  const tok = getToken();
  if (!tok) return;
  const delPvc = (tier === "pvc_managed" && isLive) ? confirm("Also delete the live Kubernetes PVC from the cluster?") : false;
  try {
    const res = await apiReq("DELETE", `/api/v1/volumes/${encodeURIComponent(vid)}${delPvc ? "?delete_k8s_pvc=true" : ""}`, tok);
    showToast(res.note || "Volume deleted", "ok");
    await loadManagedVolumes(true);
  } catch (err) {
    showToast(`Delete failed: ${err.message}`, "bad");
  }
}

if ($("btnGcExpiredVols")) {
  $("btnGcExpiredVols").addEventListener("click", gcExpiredManagedVolumes);
}

if ($("btnToggleCreateVol")) {
  $("btnToggleCreateVol").addEventListener("click", () => {
    const box = $("volCreateBox");
    if (box) box.style.display = (box.style.display === "none" ? "block" : "none");
    updateVolTierFields();
  });
}
if ($("btnCancelCreateVol")) {
  $("btnCancelCreateVol").addEventListener("click", () => {
    if ($("volCreateBox")) $("volCreateBox").style.display = "none";
  });
}
if ($("volTierSelect")) $("volTierSelect").addEventListener("change", updateVolTierFields);
if ($("btnSubmitCreateVol")) $("btnSubmitCreateVol").addEventListener("click", submitCreateManagedVolume);

async function loadContainerRegistries(silent = false) {
  const tok = getToken();
  if (!tok) return;
  try {
    const cq = getSelectedClusterParam("?");
    const res = await apiReq("GET", `/api/v1/registries${cq}`, tok);
    const items = res.items || [];
    if ($("regCountBadge")) $("regCountBadge").textContent = `${items.length} registries · ${(res.allowed_prefixes || []).length} allowed prefixes`;
    const tb = $("registriesTableBody");
    if (!tb) return;
    if (!items.length) {
      tb.innerHTML = '<tr><td colspan="7" style="color:var(--muted);">No custom registries registered yet. Click <strong>+ Register External / Cloud</strong> (AWS ECR, GCP GAR, Harbor, NGC) or <strong>Provision In-Cluster Registry</strong>.</td></tr>';
      return;
    }
    tb.innerHTML = items.map((r) => {
      const st = r.status || "Registered";
      const stCls = (st === "Connected" || st === "Running") ? "ok" : (st === "AuthFailed" || st === "Unreachable" ? "bad" : "warn");
      const synced = (r.synced_clusters || []).map((s) => `${s.cluster_id}/${s.namespace}`).join(", ") || "-";
      const isIc = r.provider === "in_cluster";
      const icLive = Boolean(r.in_cluster_spec && r.in_cluster_spec.provisioned_live);
      return `<tr>
        <td><strong>${esc(r.name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(r.id)}</div></td>
        <td><span class="pill ${isIc ? "ok" : ""}">${esc(r.provider)}</span></td>
        <td class="mono" style="font-size:11.5px;"><strong>${esc(r.endpoint)}</strong><div style="color:var(--muted);font-size:10.5px;">Allow: ${esc(r.image_prefix)}</div></td>
        <td class="mono">${esc(r.pull_secret_name || "-")}</td>
        <td class="mono" style="font-size:11px;">${esc(synced)}</td>
        <td><span class="pill ${stCls}">${esc(st)}</span></td>
        <td style="white-space:nowrap;">
          <button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="testSavedRegistry('${esc(r.id)}')">Test</button>
          ${!isIc ? `<button type="button" class="btn" style="padding:3px 7px;font-size:11px;" onclick="syncRegistryPullSecret('${esc(r.id)}')">Sync Secret</button>` : ""}
          <button type="button" class="btn" style="padding:3px 7px;font-size:11px;color:var(--bad);" onclick="deleteContainerRegistry('${esc(r.id)}',${icLive ? "true" : "false"})">Delete</button>
        </td>
      </tr>`;
    }).join("");
  } catch (err) {
    if (!silent) showToast(`Registry load error: ${err.message}`, "bad");
  }
}

function updateRegProviderFields() {
  const p = $("regExtProvider") ? $("regExtProvider").value : "aws_ecr";
  document.querySelectorAll(".reg-f-aws").forEach((el) => { el.style.display = (p === "aws_ecr") ? "" : "none"; });
  document.querySelectorAll(".reg-f-gcp").forEach((el) => { el.style.display = (p === "gcp_gar") ? "" : "none"; });
  document.querySelectorAll(".reg-f-basic").forEach((el) => { el.style.display = (p !== "aws_ecr" && p !== "gcp_gar") ? "" : "none"; });
}

async function submitRegisterExternalRegistry() {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  const provider = $("regExtProvider").value;
  const payload = {
    name: ($("regExtName").value || "").trim(),
    provider,
    endpoint: ($("regExtEndpoint").value || "").trim(),
    repository_prefix: ($("regExtPrefix").value || "").trim(),
    test_connection: Boolean($("regExtTestChk") && $("regExtTestChk").checked),
  };
  if (provider === "aws_ecr") {
    payload.aws_account_id = ($("regAwsAcct").value || "").trim();
    payload.aws_region = ($("regAwsRegion").value || "ap-northeast-2").trim();
    payload.aws_access_key_id = ($("regAwsKey").value || "").trim();
    payload.aws_secret_access_key = ($("regAwsSecret").value || "").trim();
  } else if (provider === "gcp_gar") {
    payload.gcp_location = ($("regGcpLoc").value || "asia-northeast3").trim();
    payload.service_account_json = ($("regGcpSaJson").value || "").trim();
  } else {
    payload.username = ($("regBasicUser").value || "").trim();
    payload.password = ($("regBasicPass").value || "").trim();
  }
  try {
    const rec = await apiReq("POST", "/api/v1/registries", tok, payload);
    showToast(`Registry '${rec.name}' saved (${rec.status})`, "ok");
    if ($("regExtBox")) $("regExtBox").style.display = "none";
    await loadContainerRegistries(true);
  } catch (err) {
    showToast(`Register registry failed: ${err.message}`, "bad");
  }
}

async function submitProvisionInClusterRegistry() {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  const activeCid = ($("globalClusterSelect")?.value || "").trim();
  const payload = {
    name: ($("regIcName").value || "local-oci").trim(),
    cluster_id: activeCid || "auto",
    engine: $("regIcEngine").value,
    namespace: ($("regIcNs").value || "gpu-platform-registry").trim(),
    storage_class: ($("regIcSc").value || "longhorn").trim(),
    size_gib: parseInt($("regIcSize").value || "200", 10),
    service_type: $("regIcSvcType").value,
    node_port: parseInt($("regIcPort").value || "31550", 10),
    pull_through_upstream: ($("regIcProxy").value || "").trim() || undefined,
    provision_k8s: Boolean($("regIcLiveChk") && $("regIcLiveChk").checked),
  };
  try {
    const rec = await apiReq("POST", "/api/v1/registries/provision-in-cluster", tok, payload);
    showToast(`In-cluster registry '${rec.name}' ready (${rec.status} · ${rec.endpoint})`, "ok");
    if ($("regInClusterBox")) $("regInClusterBox").style.display = "none";
    await loadContainerRegistries(true);
  } catch (err) {
    showToast(`Provision failed: ${err.message}`, "bad");
  }
}

async function testSavedRegistry(rid) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("POST", `/api/v1/registries/${encodeURIComponent(rid)}/test`, tok, {});
    const p = res.probe || {};
    showToast(`Probe ${p.status || "Done"}${p.latency_ms ? ` (${p.latency_ms}ms)` : ""}${p.error ? `: ${p.error}` : ""}`, p.ok ? "ok" : "warn");
    await loadContainerRegistries(true);
  } catch (err) {
    showToast(`Probe error: ${err.message}`, "bad");
  }
}

async function syncRegistryPullSecret(rid) {
  const tok = getToken();
  if (!tok) return;
  const activeCid = ($("globalClusterSelect")?.value || "").trim() || "auto";
  const ns = prompt("Target Kubernetes namespace for imagePullSecret:", "default");
  if (!ns) return;
  try {
    const res = await apiReq("POST", `/api/v1/registries/${encodeURIComponent(rid)}/sync-secret`, tok, { cluster_id: activeCid, namespace: ns.trim() });
    showToast(`Secret '${res.secret_name}' ${res.action} in ${res.cluster_id}/${res.namespace}`, "ok");
    await loadContainerRegistries(true);
  } catch (err) {
    showToast(`Sync secret failed: ${err.message}`, "bad");
  }
}

async function deleteContainerRegistry(rid, isLiveIc) {
  const tok = getToken();
  if (!tok) return;
  const delK8s = isLiveIc ? confirm("Also delete the in-cluster Registry Deployment & Service from Kubernetes?") : false;
  try {
    await apiReq("DELETE", `/api/v1/registries/${encodeURIComponent(rid)}${delK8s ? "?delete_k8s_resources=true" : ""}`, tok);
    showToast("Registry deleted", "ok");
    await loadContainerRegistries(true);
  } catch (err) {
    showToast(`Delete failed: ${err.message}`, "bad");
  }
}

if ($("btnToggleRegExt")) {
  $("btnToggleRegExt").addEventListener("click", () => {
    if ($("regInClusterBox")) $("regInClusterBox").style.display = "none";
    const b = $("regExtBox");
    if (b) b.style.display = (b.style.display === "none" ? "block" : "none");
    updateRegProviderFields();
  });
}
if ($("btnCancelRegExt")) $("btnCancelRegExt").addEventListener("click", () => { if ($("regExtBox")) $("regExtBox").style.display = "none"; });
if ($("regExtProvider")) $("regExtProvider").addEventListener("change", updateRegProviderFields);
if ($("btnSubmitRegExt")) $("btnSubmitRegExt").addEventListener("click", submitRegisterExternalRegistry);
if ($("btnToggleRegInCluster")) {
  $("btnToggleRegInCluster").addEventListener("click", () => {
    if ($("regExtBox")) $("regExtBox").style.display = "none";
    const b = $("regInClusterBox");
    if (b) b.style.display = (b.style.display === "none" ? "block" : "none");
  });
}
if ($("btnCancelRegIc")) $("btnCancelRegIc").addEventListener("click", () => { if ($("regInClusterBox")) $("regInClusterBox").style.display = "none"; });
if ($("btnSubmitRegIc")) $("btnSubmitRegIc").addEventListener("click", submitProvisionInClusterRegistry);

async function loadClusterServicesAndStorage(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const cq = getSelectedClusterParam("?");
    const [svc, stor] = await Promise.all([
      apiReq("GET", `/api/v1/cluster-monitor/services${cq}`, tok),
      apiReq("GET", `/api/v1/cluster-monitor/storage${cq}`, tok),
    ]);
    loadManagedVolumes(true);
    loadContainerRegistries(true);
    lastServicesData = svc;
    lastStorageData = stor;
    const ss = svc.summary || {};
    const ts = stor.summary || {};
    if ($("svcSourceBadge")) {
      const s1 = String(svc.source || "Live K8s");
      const s2 = String(stor.source || "");
      $("svcSourceBadge").textContent = (s2 && s2 !== s1) ? `${s1} · ${s2}` : s1;
    }
    if ($("svcKpiTotal")) $("svcKpiTotal").textContent = String(ss.active_workloads ?? 0);
    if ($("svcKpiHealth")) $("svcKpiHealth").textContent = `${ss.healthy_workloads ?? 0} healthy · ${ss.degraded_workloads ?? 0} degraded`;
    if ($("svcKpiStorFree")) $("svcKpiStorFree").textContent = `${ts.schedulable_available_gib ?? 0} GiB`;
    if ($("svcKpiStorTot")) $("svcKpiStorTot").textContent = `of ${ts.total_storage_gib ?? 0} GiB total (${ts.used_pct ?? 0}% used)`;
    if ($("svcKpiPressure")) {
      $("svcKpiPressure").textContent = String(ts.disk_pressure_disks ?? 0);
      $("svcKpiPressure").style.color = (ts.disk_pressure_disks || 0) > 0 ? "var(--bad)" : "var(--ok)";
    }
    if ($("svcKpiPvcs")) $("svcKpiPvcs").textContent = String(ts.bound_pvcs ?? 0);
    if ($("svcKpiPvcGib")) $("svcKpiPvcGib").textContent = `${ts.total_pvc_gib ?? 0} GiB claimed`;
    if ($("svcKpiOrphan")) $("svcKpiOrphan").textContent = String(ts.orphan_pv_count ?? 0);
    if ($("svcKpiOrphanGib")) $("svcKpiOrphanGib").textContent = `${ts.orphan_pv_gib ?? 0} GiB reclaimable`;

    const nodeSel = $("svcNodeFilter");
    if (nodeSel) {
      const curN = nodeSel.value || "all";
      const nList = Object.keys(svc.by_node || {}).sort();
      nodeSel.innerHTML = '<option value="all">All Nodes</option>' + nList.map((n) => `<option value="${esc(n)}" ${n === curN ? "selected" : ""}>${esc(n)}</option>`).join("");
    }
    renderServicesPlacementBoard(svc, stor);
    renderServicesTable();
    renderStoragePanels(stor);
    updateOverviewInfraStrip();
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

// --- v4.7.0 Zero-SSH Read-Only Pod Log Viewer + Calendar Slot Click ---
let curPodLogTarget = { ns: "", pod: "" };
let curPodLogRaw = "";

function renderFilteredPodLogs() {
  const pre = $("podLogPre");
  if (!pre) return;
  const q = ($("podLogSearch")?.value || "").trim().toLowerCase();
  if (!q) { pre.textContent = curPodLogRaw || "(empty log output)"; return; }
  const filtered = curPodLogRaw.split("\\n").filter((l) => l.toLowerCase().includes(q));
  pre.textContent = filtered.length ? filtered.join("\\n") : `(no log lines matching "${q}")`;
}

async function fetchPodLogs() {
  const tok = getToken();
  if (!tok || !curPodLogTarget.ns || !curPodLogTarget.pod) return;
  const tail = Number($("podLogTail")?.value || 120);
  if ($("podLogPre")) $("podLogPre").textContent = "Fetching live logs from Kubernetes API…";
  try {
    const res = await apiReq("GET", `/api/v1/cluster-monitor/pods/${encodeURIComponent(curPodLogTarget.ns)}/${encodeURIComponent(curPodLogTarget.pod)}/logs?tail_lines=${tail}${getSelectedClusterParam("&")}`, tok);
    curPodLogRaw = res.ok ? (res.logs || "") : `Error: ${res.error || "Unable to fetch pod logs"}`;
    if ($("podLogMeta")) {
      $("podLogMeta").textContent = res.ok
        ? `${res.namespace}/${res.pod} · ${res.line_count} lines · source: ${res.source}`
        : `${res.namespace}/${res.pod} · ${res.error || "unavailable"}`;
    }
    renderFilteredPodLogs();
  } catch (err) {
    curPodLogRaw = `Error fetching logs: ${err.message}`;
    renderFilteredPodLogs();
  }
}

function openPodLogModal(ns, pod) {
  curPodLogTarget = { ns, pod };
  if ($("podLogTitle")) $("podLogTitle").textContent = `${pod}`;
  if ($("podLogMeta")) $("podLogMeta").textContent = `Namespace: ${ns} · Loading…`;
  if ($("podLogSearch")) $("podLogSearch").value = "";
  $("podLogModal")?.classList.add("open");
  fetchPodLogs();
}

$("closePodLogBtn")?.addEventListener("click", () => $("podLogModal")?.classList.remove("open"));
$("podLogModal")?.addEventListener("click", (e) => { if (e.target === $("podLogModal")) $("podLogModal").classList.remove("open"); });
$("podLogTail")?.addEventListener("change", fetchPodLogs);
$("refreshPodLogBtn")?.addEventListener("click", fetchPodLogs);
$("podLogSearch")?.addEventListener("input", renderFilteredPodLogs);
$("copyPodLogBtn")?.addEventListener("click", () => {
  navigator.clipboard?.writeText($("podLogPre")?.textContent || "");
  showToast("Pod logs copied to clipboard.", "ok");
});

document.body.addEventListener("click", (e) => {
  const slot = e.target.closest("[data-cal-slot]");
  if (slot && $("calStartInput")) {
    $("calStartInput").value = slot.dataset.calSlot;
    $("calStartInput").focus();
    showToast(`Selected start time: ${slot.dataset.calSlot.replace("T", " ")}`, "ok");
    return;
  }
});

document.querySelectorAll("#svcViewTabs .topo-view-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchSvcView(btn.getAttribute("data-sview")));
});
document.querySelectorAll("#svcCategoryChips .preset-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    svcCatFilter = chip.getAttribute("data-svccat") || "all";
    document.querySelectorAll("#svcCategoryChips .preset-chip").forEach((c) => c.classList.toggle("active", c === chip));
    renderServicesTable();
  });
});
$("svcNodeFilter")?.addEventListener("change", renderServicesTable);
$("svcSearchInput")?.addEventListener("input", renderServicesTable);
$("refreshServicesBtn")?.addEventListener("click", () => loadClusterServicesAndStorage(false));
document.body.addEventListener("click", (e) => {
  const chip = e.target.closest("[data-inspect-svc]");
  if (chip) { showServiceInspector(chip.dataset.inspectSvc, "svcInspector"); return; }
  const row = e.target.closest("[data-inspect-svc-list]");
  if (row) { showServiceInspector(row.dataset.inspectSvcList, "svcListInspector"); return; }
});

// --- v4.8.0 Clusters (Kubeconfig) Management & AI Agent MCP Connect Hub ---
let issuedMcpKey = "";
let curMcpClientTab = "cursor";
let cachedMcpTools = [];

function getMcpEndpointUrl() {
  return window.location.origin.replace(/\\/$/, "") + "/mcp";
}

function getPlatformBaseUrl() {
  return window.location.origin.replace(/\\/$/, "");
}

function syncMcpScopeOptions() {
  const sel = $("mcpKeyScopeSelect");
  if (!sel) return;
  const role = lastAuthMe?.role || "Guest";
  const scopes = Array.isArray(lastAuthMe?.scopes) ? lastAuthMe.scopes : [];
  if ($("mcpAuthRoleBadge")) $("mcpAuthRoleBadge").textContent = lastAuthMe ? `Role: ${role}` : "Sign in to generate key";
  if ($("mcpUserRoleSummary")) {
    $("mcpUserRoleSummary").textContent = lastAuthMe
      ? `Signed in as ${lastAuthMe.username || lastAuthMe.id} (${role}) · Allowed scopes: ${scopes.join(", ") || "role default"}`
      : "Sign in with your account to generate a personal role-scoped API key for your AI Agent.";
  }
  const opts = [
    { v: "__role_all__", label: `All Scopes Allowed by ${role} (Recommended)` },
  ];
  const common = [
    ["workloads:submit,monitoring:read,inference:only", "Compute + Monitoring + Inference (Standard Agent)"],
    ["inference:only", "Inference Only (LLM Gateway)"],
    ["monitoring:read", "Read-Only Cluster Monitoring & Pod Logs"],
  ];
  const isAdmin = !!lastAuthMe?.is_admin || scopes.includes("*") || scopes.includes("ops:admin");
  for (const [val, label] of common) {
    const parts = val.split(",");
    if (!lastAuthMe || isAdmin || parts.every((p) => scopes.includes(p))) {
      opts.push({ v: val, label });
    }
  }
  sel.innerHTML = opts.map((o) => `<option value="${esc(o.v)}">${esc(o.label)}</option>`).join("");
}

function buildMcpConfigText(tab) {
  const mcpUrl = getMcpEndpointUrl();
  const baseUrl = getPlatformBaseUrl();
  const key = issuedMcpKey || "<YOUR_GP_SK_API_KEY>";
  if (tab === "cursor") {
    return JSON.stringify({
      mcpServers: {
        "kube-gpu-cloud": {
          url: mcpUrl,
          headers: { Authorization: `Bearer ${key}` },
        },
      },
    }, null, 2);
  }
  if (tab === "claude") {
    return JSON.stringify({
      mcpServers: {
        "kube-gpu-cloud": {
          transport: "streamable-http",
          url: mcpUrl,
          headers: { Authorization: `Bearer ${key}` },
        },
      },
    }, null, 2);
  }
  if (tab === "gemini") {
    return JSON.stringify({
      mcpServers: {
        "kube-gpu-cloud": {
          httpUrl: mcpUrl,
          headers: { Authorization: `Bearer ${key}` },
        },
      },
    }, null, 2);
  }
  if (tab === "stdio") {
    return JSON.stringify({
      mcpServers: {
        "kube-gpu-cloud": {
          command: "gpuctl",
          args: ["mcp-serve"],
          env: {
            GPU_PLATFORM_BASE_URL: baseUrl,
            GPU_PLATFORM_API_KEY: key,
          },
        },
      },
    }, null, 2);
  }
  return [
    `# 1) Test MCP initialize + tools/list over Streamable HTTP`,
    `curl -s ${mcpUrl} \\\\`,
    `  -H "Authorization: Bearer ${key}" \\\\`,
    `  -H "Content-Type: application/json" \\\\`,
    `  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'`,
    ``,
    `# 2) Python SDK (GpuCloud)`,
    `from gpu_platform_client import GpuCloud`,
    `with GpuCloud(base_url="${baseUrl}", api_key="${key}") as gpu:`,
    `    print(gpu.list_registered_clusters())`,
    `    print(gpu.match_gpu({"workload_type": "inference", "model_params_b": 14}))`,
  ].join("\\n");
}

function renderMcpConfigSnippet() {
  if ($("mcpRemoteUrlText")) $("mcpRemoteUrlText").textContent = getMcpEndpointUrl();
  if ($("mcpConfigCode")) $("mcpConfigCode").textContent = buildMcpConfigText(curMcpClientTab);
}

function renderMcpToolsTable() {
  const tb = $("mcpToolsTableBody");
  if (!tb) return;
  const q = ($("mcpToolSearch")?.value || "").trim().toLowerCase();
  const list = cachedMcpTools.filter((t) => !q || t.name.toLowerCase().includes(q) || (t.description || "").toLowerCase().includes(q));
  if ($("mcpToolsCount")) $("mcpToolsCount").textContent = `${list.length} of ${cachedMcpTools.length} tools`;
  tb.innerHTML = list.length
    ? list.map((t) => `<tr><td class="mono"><strong>${esc(t.name)}</strong></td><td style="font-size:12px;">${esc(t.description || "")}</td></tr>`).join("")
    : '<tr><td colspan="2" style="color:var(--muted);">No MCP tools matched your filter.</td></tr>';
}

async function loadMcpConnectHub(silent = false) {
  syncMcpScopeOptions();
  renderMcpConfigSnippet();
  loadMyMcpKeys(true);
  try {
    const r = await fetch("/mcp/info", { headers: { Accept: "application/json" } });
    if (r.ok) {
      const info = await r.json();
      cachedMcpTools = info.tools || [];
      renderMcpToolsTable();
    }
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

async function loadMyMcpKeys(silent = false) {
  const tok = getToken();
  const tb = $("myMcpKeysBody");
  if (!tb) return;
  if (!tok) {
    tb.innerHTML = '<tr><td colspan="6" style="color:var(--muted);">Sign in to view and manage your personal AI Agent API keys.</td></tr>';
    return;
  }
  try {
    const res = await apiReq("GET", "/api/v1/api-keys", tok);
    const showAll = !!$("showAllMcpKeysChk")?.checked;
    const items = (res.items || []).filter((k) => {
      const nm = String(k.name || "");
      const isSess = nm.startsWith("session:") || nm.startsWith("console-session:");
      if (!showAll && (isSess || k.revoked)) return false;
      return true;
    });
    tb.innerHTML = items.length
      ? items.map((k) => `<tr>
          <td><strong>${esc(k.name)}</strong></td>
          <td class="mono">${esc(k.prefix || "")}…</td>
          <td class="mono" style="font-size:11px;max-width:260px;overflow:hidden;text-overflow:ellipsis;">${esc((k.scopes || []).join(", "))}</td>
          <td class="mono" style="font-size:11px;white-space:nowrap;">${esc(String(k.expires_at || "").slice(0, 10))}</td>
          <td><span class="pill ${k.revoked ? "bad" : "ok"}">${k.revoked ? "Revoked" : "Active"}</span></td>
          <td style="white-space:nowrap;">
            ${!k.revoked ? `<div style="display:inline-flex;gap:5px;flex-wrap:nowrap;"><button type="button" class="secondary" style="padding:3px 7px;font-size:11px;" data-rotate-my-key="${esc(k.id)}">↻ Rotate</button><button type="button" class="danger" style="padding:3px 7px;font-size:11px;" data-revoke-my-key="${esc(k.id)}">Revoke</button></div>` : "-"}
          </td>
        </tr>`).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No active personal AI Agent API keys yet. Click "Generate Agent API Key" above to create one!</td></tr>';
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

// --- v4.9.0 Role-Aware Console UX, My Account & Password Change, Admin Welcome Kit ---
function applyRoleAwareUi(prof) {
  const banner = $("personaBanner");
  if (!prof || !prof.authenticated) {
    currentUserIsAdmin = true;
    document.querySelectorAll('[data-admin-only="1"]').forEach((el) => { el.style.display = ""; });
    if ($("navSchedGrpLbl")) $("navSchedGrpLbl").textContent = (I18N[curLang] || I18N.en).grp_sched;
    if (banner) banner.style.display = "none";
    return;
  }
  const isAdmin = !!prof.is_admin || (prof.scopes || []).includes("*") || (prof.scopes || []).includes("ops:admin");
  currentUserIsAdmin = isAdmin;
  // Cleanly separate Admin-only operational pages & controls from Researcher/User views
  document.querySelectorAll('[data-admin-only="1"]').forEach((el) => {
    el.style.display = isAdmin ? "" : "none";
  });
  if ($("navSchedGrpLbl")) {
    const t = I18N[curLang] || I18N.en;
    $("navSchedGrpLbl").textContent = isAdmin ? t.grp_sched : (t.grp_sched_user || "Scheduling");
  }
  if (!isAdmin && ADMIN_ONLY_PAGES.has(activePage)) {
    navigateTo("overview");
  }
  // Tailor Overview persona welcome banner & checklist steps to Admin Day-0 vs User Day-1
  if (banner) {
    banner.style.display = "flex";
    const uname = prof.display_name || prof.username || prof.id;
    if (isAdmin) {
      $("personaBannerTitle").textContent = curLang === "ko"
        ? `관리자 워크스페이스 — ${uname} (${prof.role || "Admin"})`
        : `Admin Control Workspace — ${uname} (${prof.role || "Admin"})`;
      $("personaBannerSub").textContent = curLang === "ko"
        ? "클러스터 등록, 팀·권한 관리, AI 에이전트 MCP 연동 및 예산 거버넌스"
        : "Register Kubernetes clusters, manage teams & guardrails, and configure AI agent MCP access.";
      $("personaBannerActions").innerHTML = `
        <button type="button" class="secondary" data-jump="clusters" style="padding:4.5px 10px;font-size:12px;">Register Cluster</button>
        <button type="button" class="secondary" data-jump="users" style="padding:4.5px 10px;font-size:12px;">Create User</button>
        <button type="button" class="secondary" data-jump="connect" style="padding:4.5px 10px;font-size:12px;">MCP Setup</button>`;
    } else {
      $("personaBannerTitle").textContent = curLang === "ko"
        ? `연구자 워크스페이스 — ${uname} (${prof.role || "User"})`
        : `Researcher Workspace — ${uname} (${prof.role || "User"})`;
      $("personaBannerSub").textContent = curLang === "ko"
        ? "개인 MCP 키 발급, 인터랙티브 GPU 워크스페이스 실행 및 사용량/로그 확인"
        : "Generate personal MCP keys, launch interactive GPU workspaces, and track live usage & loss curves.";
      $("personaBannerActions").innerHTML = `
        <button type="button" data-jump="connect" style="padding:4.5px 10px;font-size:12px;">Get MCP Key</button>
        <button type="button" class="secondary" data-jump="workspaces" style="padding:4.5px 10px;font-size:12px;">GPU Workspace</button>
        <button type="button" class="secondary" data-open-account="1" style="padding:4.5px 10px;font-size:12px;">Account</button>`;
      // Retarget checklist steps 2 & 3 for non-admin users so they never point to admin-only screens
      if ($("chkStream")) {
        $("chkStream").setAttribute("data-jump", "connect");
        const sp = $("chkStream").querySelector("[data-i18n]");
        if (sp) sp.textContent = curLang === "ko" ? "2. 개인 AI 에이전트 MCP 키 발급" : "2. Get Personal MCP Key & URL";
      }
      if ($("chkTopo")) {
        $("chkTopo").setAttribute("data-jump", "telemetry");
        const sp = $("chkTopo").querySelector("[data-i18n]");
        if (sp) sp.textContent = curLang === "ko" ? "3. 실시간 GPU · 스토리지 확인" : "3. Check Live GPUs & Storage";
      }
      if ($("chkTeam")) {
        $("chkTeam").setAttribute("data-jump", "scheduler");
        const sp = $("chkTeam").querySelector("[data-i18n]");
        if (sp) sp.textContent = curLang === "ko" ? "4. GPU 캘린더 예약 / 작업 등록" : "4. Reserve GPU Calendar / Queue";
      }
    }
  }
}

function openAccountModal() {
  const modal = $("accountModal");
  if (!modal) return;
  if (!getToken() || !lastAuthMe) {
    openLoginModal();
    return;
  }
  const p = lastAuthMe;
  const scopes = (p.scopes || []).map((s) => `<span class="badge" style="margin:2px 3px 2px 0;">${esc(s)}</span>`).join("");
  if ($("accountProfileSummary")) {
    $("accountProfileSummary").innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
        <strong>${esc(p.display_name || p.username || p.id)}</strong>
        <span class="badge ok">${esc(p.role || "User")}</span>
      </div>
      <div class="mono" style="font-size:11.5px;color:var(--muted);margin-bottom:6px;">@${esc(p.username || p.id)} · Team: ${esc(p.team_id || "default")} · Auth: ${esc(p.auth_type || "local")}</div>
      <div style="font-size:11px;color:var(--muted);margin-bottom:3px;">Permitted Scopes:</div>
      <div>${scopes || '<span class="mono">role default</span>'}</div>
    `;
  }
  const isLocal = p.auth_type === "local_user";
  if ($("accountChangePwForm")) $("accountChangePwForm").style.display = isLocal ? "" : "none";
  if ($("chgCurPw")) $("chgCurPw").value = "";
  if ($("chgNewPw")) $("chgNewPw").value = "";
  if ($("chgConfirmPw")) $("chgConfirmPw").value = "";
  if ($("changePwMsg")) $("changePwMsg").textContent = "";
  modal.classList.add("open");
}

$("openAccountModalBtn")?.addEventListener("click", openAccountModal);
$("closeAccountModalBtn")?.addEventListener("click", () => $("accountModal")?.classList.remove("open"));
$("accountModal")?.addEventListener("click", (e) => { if (e.target === $("accountModal")) $("accountModal").classList.remove("open"); });
$("accountJumpMcpBtn")?.addEventListener("click", () => { $("accountModal")?.classList.remove("open"); navigateTo("connect"); });
$("refreshMyKeysBtn")?.addEventListener("click", () => loadMyMcpKeys(false));
$("showAllMcpKeysChk")?.addEventListener("change", () => loadMyMcpKeys(true));

$("changePwSubmitBtn")?.addEventListener("click", async () => {
  const cur = $("chgCurPw")?.value || "";
  const nw = $("chgNewPw")?.value || "";
  const cf = $("chgConfirmPw")?.value || "";
  const msg = $("changePwMsg");
  if (nw.length < 8) { if (msg) { msg.style.color = "var(--bad)"; msg.textContent = "New password must be at least 8 characters."; } return; }
  if (nw !== cf) { if (msg) { msg.style.color = "var(--bad)"; msg.textContent = "New password confirmation does not match."; } return; }
  try {
    await apiReq("POST", "/api/v1/auth/change-password", getToken(), { current_password: cur, new_password: nw });
    if (msg) { msg.style.color = "var(--ok)"; msg.textContent = "✓ Password updated successfully!"; }
    showToast("Password updated successfully!", "ok");
    if ($("chgCurPw")) $("chgCurPw").value = "";
    if ($("chgNewPw")) $("chgNewPw").value = "";
    if ($("chgConfirmPw")) $("chgConfirmPw").value = "";
  } catch (err) {
    if (msg) { msg.style.color = "var(--bad)"; msg.textContent = err.message; }
    showToast(err.message, "bad");
  }
});

$("genUserPwBtn")?.addEventListener("click", () => {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%";
  const bytes = new Uint8Array(14);
  crypto.getRandomValues(bytes);
  const pw = Array.from(bytes, (b) => chars[b % chars.length]).join("");
  const inp = $("newUserPassword");
  if (inp) {
    inp.value = pw;
    inp.type = "text";
  }
  showToast("Generated strong 14-char temporary password.", "ok");
});

async function loadRegisteredClusters(silent = false) {
  const tok = getToken();
  if (!tok) { if (!silent) openLoginModal(); return; }
  try {
    const res = await apiReq("GET", "/api/v1/clusters", tok);
    const items = res.items || [];
    lastRegisteredClusters = items;
    if ($("clustersCount")) $("clustersCount").textContent = `${items.length} cluster${items.length === 1 ? "" : "s"}`;
    const tb = $("clustersTableBody");
    if (!tb) return;
    tb.innerHTML = items.length
      ? items.map((c) => {
          const okSt = String(c.status || "").toLowerCase().includes("connect") || String(c.status || "").toLowerCase().includes("ready");
          const nodesInfo = `${esc(c.k8s_version || "-")} · ${esc(c.node_count ?? 0)} nodes · ${esc(c.gpu_count ?? 0)} GPUs`;
          return `<tr>
            <td><strong>${esc(c.name)}</strong> ${c.is_default ? '<span class="badge ok">Default</span>' : ""}<div class="mono" style="color:var(--muted);font-size:11px;">${esc(c.id)}</div></td>
            <td class="mono" style="font-size:11.5px;">${esc(c.server)}${c.insecure_skip_tls_verify ? ' <span class="badge warn" title="TLS verify skipped">TLS-Skip</span>' : ""}<div style="color:var(--muted);">ctx: ${esc(c.context)}</div></td>
            <td><span class="badge">${esc(c.auth_mode || "none")}</span></td>
            <td class="mono" style="font-size:11.5px;">${nodesInfo}${c.latency_ms ? ` (${esc(c.latency_ms)}ms)` : ""}</td>
            <td><span class="pill ${okSt ? "ok" : "warn"}">${esc(c.status || "Registered")}</span>${c.last_error ? `<div style="font-size:10.5px;color:var(--bad);max-width:220px;overflow:hidden;text-overflow:ellipsis;" title="${esc(c.last_error)}">${esc(c.last_error)}</div>` : ""}</td>
            <td style="display:flex;gap:5px;flex-wrap:wrap;">
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-test-cluster="${esc(c.id)}">▶ Test</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-edit-cluster="${esc(c.id)}">✏ Edit</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-monitor-cluster="${esc(c.id)}">Monitor</button>
              ${!c.is_default ? `<button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-default-cluster="${esc(c.id)}">Default</button>` : ""}
              <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" data-delete-cluster="${esc(c.id)}">Remove</button>
            </td>
          </tr>`;
        }).join("")
      : '<tr><td colspan="6" style="color:var(--muted);padding:16px;text-align:center;">No Kubernetes clusters registered yet. Upload or paste your first kubeconfig below to connect a cluster.</td></tr>';
  } catch (err) {
    if (!silent) showToast(err.message, "bad");
  }
}

function extractServerFromKubeconfigText(txt) {
  const m = String(txt || "").match(/server\\s*:\\s*["']?(https?:\\/\\/[^\\s"']+)["']?/i);
  return m ? m[1].trim() : "";
}

function autoFillClusterServerPreview(txt) {
  const srv = extractServerFromKubeconfigText(txt);
  const inp = $("clusterServerOverrideInput");
  if (srv && inp && (!inp.value.trim() || inp.dataset.autoFilled === "1")) {
    inp.value = srv;
    inp.dataset.autoFilled = "1";
  }
}

$("clusterServerOverrideInput")?.addEventListener("input", () => {
  if ($("clusterServerOverrideInput")) $("clusterServerOverrideInput").dataset.autoFilled = "0";
});

$("kubeconfigInput")?.addEventListener("input", (e) => {
  autoFillClusterServerPreview(e.target.value);
});

$("kubeconfigFileInput")?.addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const text = await file.text();
  if ($("kubeconfigInput")) $("kubeconfigInput").value = text;
  if ($("clusterNameInput") && !$("clusterNameInput").value.trim()) {
    $("clusterNameInput").value = file.name.replace(/\\.(ya?ml|conf|kubeconfig|json|txt)$/i, "");
  }
  autoFillClusterServerPreview(text);
  showToast(`Loaded ${file.name} (${text.length} bytes)`, "ok");
});

$("testKubeconfigBtn")?.addEventListener("click", async () => {
  const kc = ($("kubeconfigInput")?.value || "").trim();
  if (!kc) { showToast("Paste or upload a kubeconfig file first.", "bad"); return; }
  await withBusyButton($("testKubeconfigBtn"), "Testing K8s connection…", async () => {
    const waitToast = showToast("Testing Kubernetes API connection…", "loading", 0);
    try {
      const srvOv = ($("clusterServerOverrideInput")?.value || "").trim();
      const res = await callAndLog("/api/v1/clusters/test", "POST", {
        kubeconfig: kc,
        context: ($("clusterContextInput")?.value || "").trim() || undefined,
        server_override: srvOv || undefined,
        insecure_skip_tls_verify: $("clusterInsecureTlsChk")?.checked ? true : undefined,
      }, null);
      if (waitToast) waitToast.remove();
      const box = $("clusterTestResult");
      if (box && res) {
        const ok = !!res.ok;
        box.innerHTML = `<div class="verdict-banner ${ok ? "allow" : "deny"}">
          <div><strong>${ok ? "✓ Connected to Kubernetes Cluster" : "✕ Connection Failed (" + esc(res.status || "Error") + ")"}</strong>
            <div class="mono" style="font-size:11.5px;">Server: ${esc(res.server || "-")} · Context: ${esc(res.context || "-")} · Auth: ${esc(res.auth_mode || "-")}${ok ? ` · K8s ${esc(res.k8s_version)} · ${esc(res.node_count)} nodes · ${esc(res.gpu_count)} GPUs (${esc(res.latency_ms)}ms)` : ` · ${esc(res.error || "")}`}</div>
          </div>
          <span class="badge ${ok ? "ok" : "bad"}">${ok ? "Reachable" : "Failed"}</span>
        </div>`;
        showToast(
          ok
            ? `Cluster reachable! K8s ${res.k8s_version} · ${res.node_count} nodes · ${res.gpu_count} GPUs (${res.latency_ms}ms)`
            : `Connection failed (${res.status || "Error"}): ${res.error || "Check network/firewall & Egress NetworkPolicy"}`,
          ok ? "ok" : "bad",
          6000
        );
      }
    } finally {
      if (waitToast) waitToast.remove();
    }
  });
});

$("registerClusterBtn")?.addEventListener("click", async () => {
  const kc = ($("kubeconfigInput")?.value || "").trim();
  if (!kc) { showToast("Paste or upload a kubeconfig file first.", "bad"); return; }
  await withBusyButton($("registerClusterBtn"), "Verifying & Registering…", async () => {
    const waitToast = showToast("Verifying kubeconfig & encrypting credentials…", "loading", 0);
    try {
      const srvOv = ($("clusterServerOverrideInput")?.value || "").trim();
      const res = await callAndLog("/api/v1/clusters", "POST", {
        name: ($("clusterNameInput")?.value || "").trim() || undefined,
        context: ($("clusterContextInput")?.value || "").trim() || undefined,
        description: ($("clusterDescInput")?.value || "").trim(),
        kubeconfig: kc,
        server_override: srvOv || undefined,
        insecure_skip_tls_verify: $("clusterInsecureTlsChk")?.checked ? true : undefined,
        verify_connection: !!$("clusterVerifyChk")?.checked,
        set_default: !!$("clusterDefaultChk")?.checked,
      }, null);
      if (waitToast) waitToast.remove();
      if (res && res.cluster) {
        const st = String(res.cluster.status || "Registered");
        const isConn = st.toLowerCase().includes("connect");
        showToast(
          isConn
            ? `Cluster '${res.cluster.name}' registered & connected (${res.cluster.node_count} nodes, ${res.cluster.gpu_count} GPUs)!`
            : `Cluster '${res.cluster.name}' saved (${st}${res.cluster.last_error ? ": " + res.cluster.last_error : ""}). Use ✏ Edit to update API Server URL or TLS.`,
          isConn ? "ok" : "warn",
          6500
        );
        if ($("kubeconfigInput")) $("kubeconfigInput").value = "";
        if ($("clusterNameInput")) $("clusterNameInput").value = "";
        if ($("clusterServerOverrideInput")) {
          $("clusterServerOverrideInput").value = "";
          $("clusterServerOverrideInput").dataset.autoFilled = "0";
        }
        if ($("clusterInsecureTlsChk")) $("clusterInsecureTlsChk").checked = false;
        await loadRegisteredClusters(true);
        await loadClusterList();
      }
    } finally {
      if (waitToast) waitToast.remove();
    }
  });
});
$("refreshClustersBtn")?.addEventListener("click", () => loadRegisteredClusters(false));

function openEditClusterModal(cid) {
  const c = (lastRegisteredClusters || []).find((x) => x.id === cid);
  if (!c) { showToast("Cluster not found — refreshing list.", "warn"); loadRegisteredClusters(true); return; }
  if ($("editClusterId")) $("editClusterId").value = c.id;
  if ($("editClusterModalTitle")) $("editClusterModalTitle").textContent = `Edit Cluster · ${c.name}`;
  if ($("editClusterName")) $("editClusterName").value = c.name || "";
  if ($("editClusterDesc")) $("editClusterDesc").value = c.description || "";
  if ($("editClusterServer")) $("editClusterServer").value = c.server || "";
  if ($("editClusterInsecureTls")) $("editClusterInsecureTls").checked = !!c.insecure_skip_tls_verify;
  if ($("editClusterDefault")) $("editClusterDefault").checked = !!c.is_default;
  if ($("editClusterKubeconfig")) $("editClusterKubeconfig").value = "";
  if ($("editClusterProbeBox")) $("editClusterProbeBox").innerHTML = "";
  $("editClusterModal")?.classList.add("open");
}

$("closeEditClusterModalBtn")?.addEventListener("click", () => $("editClusterModal")?.classList.remove("open"));
$("cancelEditClusterBtn")?.addEventListener("click", () => $("editClusterModal")?.classList.remove("open"));
$("editClusterModal")?.addEventListener("click", (e) => {
  if (e.target === $("editClusterModal")) $("editClusterModal").classList.remove("open");
});

$("saveEditClusterBtn")?.addEventListener("click", async () => {
  const cid = ($("editClusterId")?.value || "").trim();
  const srv = ($("editClusterServer")?.value || "").trim();
  if (!cid || !srv) { showToast("API Server URL is required.", "bad"); return; }
  await withBusyButton($("saveEditClusterBtn"), "Testing & Saving…", async () => {
    const wt = showToast("Updating cluster endpoint & verifying connection…", "loading", 0);
    try {
      const payload = {
        name: ($("editClusterName")?.value || "").trim() || undefined,
        description: ($("editClusterDesc")?.value || "").trim(),
        server: srv,
        insecure_skip_tls_verify: !!$("editClusterInsecureTls")?.checked,
        set_default: !!$("editClusterDefault")?.checked,
        verify_connection: true,
      };
      const replKc = ($("editClusterKubeconfig")?.value || "").trim();
      if (replKc) payload.kubeconfig = replKc;
      const res = await callAndLog(`/api/v1/clusters/${encodeURIComponent(cid)}`, "PATCH", payload, null);
      if (wt) wt.remove();
      if (res && res.cluster) {
        const ok = !!res.probe?.ok;
        if ($("editClusterProbeBox")) {
          $("editClusterProbeBox").innerHTML = `<div class="verdict-banner ${ok ? "allow" : "deny"}">
            <div><strong>${ok ? "✓ Saved & Connected" : "Saved, but Connection Failed (" + esc(res.cluster.status) + ")"}</strong>
              <div class="mono" style="font-size:11px;">${esc(res.cluster.server)}${ok ? ` · K8s ${esc(res.cluster.k8s_version)} · ${esc(res.cluster.node_count)} nodes · ${esc(res.cluster.gpu_count)} GPUs (${esc(res.cluster.latency_ms)}ms)` : ` · ${esc(res.cluster.last_error || "")}`}</div>
            </div>
          </div>`;
        }
        showToast(
          ok
            ? `Cluster '${res.cluster.name}' updated & connected (${res.cluster.node_count} nodes, ${res.cluster.gpu_count} GPUs)!`
            : `Cluster '${res.cluster.name}' updated (${res.cluster.status}: ${res.cluster.last_error || "unreachable"})`,
          ok ? "ok" : "warn",
          6000
        );
        await loadRegisteredClusters(true);
        await loadClusterList();
        if (ok) {
          $("editClusterModal")?.classList.remove("open");
          refreshClusterTopology(true);
        }
      }
    } finally {
      if (wt) wt.remove();
    }
  });
});

$("createMcpKeyBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  await withBusyButton($("createMcpKeyBtn"), "Generating key…", async () => {
    const selVal = $("mcpKeyScopeSelect")?.value || "__role_all__";
    const payload = {
      name: ($("mcpKeyName")?.value || "").trim() || "my-ai-agent-mcp",
      ttl_days: Number($("mcpKeyTtlDays")?.value || 90),
    };
    if (selVal !== "__role_all__") {
      payload.scopes = selVal.split(",").map((s) => s.trim()).filter(Boolean);
    }
    const res = await callAndLog("/api/v1/api-keys", "POST", payload, null);
    if (res && res.api_key) {
      issuedMcpKey = res.api_key;
      renderMcpConfigSnippet();
      if ($("mcpIssuedKeyBanner")) {
        $("mcpIssuedKeyBanner").innerHTML = `<div class="verdict-banner allow">
          <div style="overflow:hidden;"><strong>Personal Agent API Key Created (shown once &amp; injected into config below)</strong>
            <div class="mono" style="font-size:11.5px;word-break:break-all;margin-top:3px;">${esc(res.api_key)}</div>
            <div style="font-size:11px;color:var(--muted);margin-top:2px;">Scopes: ${esc((res.scopes || []).join(", "))}</div>
          </div>
          <button type="button" class="secondary" data-copy-text="${esc(res.api_key)}">Copy Key</button>
        </div>`;
      }
      showToast("Personal AI Agent API Key generated and applied to MCP config!", "ok");
      markChecklistStep("team");
      await loadMyMcpKeys(true);
    }
  });
});

document.querySelectorAll("#mcpClientTabs .topo-view-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    curMcpClientTab = btn.getAttribute("data-mcpclient") || "cursor";
    document.querySelectorAll("#mcpClientTabs .topo-view-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderMcpConfigSnippet();
  });
});
$("copyMcpUrlBtn")?.addEventListener("click", () => {
  navigator.clipboard?.writeText(getMcpEndpointUrl());
  showToast("Copied Remote MCP URL!", "ok");
});
$("copyMcpConfigBtn")?.addEventListener("click", () => {
  navigator.clipboard?.writeText($("mcpConfigCode")?.textContent || "");
  showToast("Copied MCP client configuration!", "ok");
});
$("downloadMcpConfigBtn")?.addEventListener("click", () => {
  const txt = $("mcpConfigCode")?.textContent || "";
  const isJson = curMcpClientTab !== "curl";
  const blob = new Blob([txt], { type: isJson ? "application/json" : "text/plain" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = isJson ? `kube-gpu-cloud-mcp-${curMcpClientTab}.json` : "kube-gpu-cloud-mcp-example.sh";
  a.click();
  URL.revokeObjectURL(a.href);
  showToast("Downloaded MCP configuration file!", "ok");
});
$("testLiveMcpBtn")?.addEventListener("click", async () => {
  const tok = issuedMcpKey || getToken();
  if (!tok) { openLoginModal(); return; }
  try {
    const r1 = await fetch("/mcp", {
      method: "POST",
      headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-03-26", clientInfo: { name: "console-tester", version: "4.8.0" } } }),
    });
    const d1 = await r1.json();
    const r2 = await fetch("/mcp", {
      method: "POST",
      headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list" }),
    });
    const d2 = await r2.json();
    const tcnt = (d2?.result?.tools || []).length;
    if ($("mcpLiveTestMsg")) {
      $("mcpLiveTestMsg").style.color = r1.ok && r2.ok ? "var(--ok)" : "var(--bad)";
      $("mcpLiveTestMsg").textContent = r1.ok && r2.ok
        ? `✓ Live POST /mcp OK · ${d1?.result?.serverInfo?.name} v${d1?.result?.serverInfo?.version} · ${tcnt} tools ready`
        : `✕ MCP test failed (HTTP ${r1.status}/${r2.status})`;
    }
    showToast(`Live POST /mcp verified (${tcnt} tools)!`, "ok");
  } catch (err) {
    showToast(err.message, "bad");
  }
});
$("mcpToolSearch")?.addEventListener("input", renderMcpToolsTable);

document.body.addEventListener("click", async (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  if (btn.dataset.copyText) {
    navigator.clipboard?.writeText(btn.dataset.copyText);
    showToast("Copied to clipboard!", "ok");
    return;
  }
  if (btn.dataset.openAccount) {
    openAccountModal();
    return;
  }
  const tok = getToken();
  if (!tok) return;
  try {
    if (btn.dataset.editCluster) {
      openEditClusterModal(btn.dataset.editCluster);
    } else if (btn.dataset.testCluster) {
      await withBusyButton(btn, "Testing…", async () => {
        const res = await apiReq("POST", `/api/v1/clusters/${encodeURIComponent(btn.dataset.testCluster)}/test`, tok, {});
        showToast(res.ok ? `Cluster reachable (${res.probe?.k8s_version || "OK"} · ${res.probe?.latency_ms || "-"}ms)` : `Cluster test failed: ${res.probe?.error || "unreachable"}${res.probe?.hint ? " — " + res.probe.hint : ""}`, res.ok ? "ok" : "bad", 6500);
        await loadRegisteredClusters(true);
        await loadClusterList();
      });
    } else if (btn.dataset.defaultCluster) {
      await apiReq("POST", `/api/v1/clusters/${encodeURIComponent(btn.dataset.defaultCluster)}/default`, tok, {});
      showToast("Updated default cluster.", "ok");
      await loadRegisteredClusters(true);
      await loadClusterList();
    } else if (btn.dataset.deleteCluster) {
      await apiReq("DELETE", `/api/v1/clusters/${encodeURIComponent(btn.dataset.deleteCluster)}`, tok);
      showToast("Cluster removed.", "ok");
      await loadRegisteredClusters(true);
      await loadClusterList();
    } else if (btn.dataset.rotateMyKey) {
      const res = await apiReq("POST", `/api/v1/api-keys/${encodeURIComponent(btn.dataset.rotateMyKey)}/rotate`, tok, {});
      if (res && res.api_key) {
        issuedMcpKey = res.api_key;
        renderMcpConfigSnippet();
        showToast("API key rotated & injected into MCP config!", "ok");
      }
      await loadMyMcpKeys(true);
    } else if (btn.dataset.revokeMyKey) {
      await apiReq("POST", `/api/v1/api-keys/${encodeURIComponent(btn.dataset.revokeMyKey)}/revoke`, tok, {});
      showToast("Personal API key revoked.", "ok");
      await loadMyMcpKeys(true);
    }
  } catch (err) {
    showToast(err.message, "bad");
  }
});

// --- v4.10.0 Users, Teams & Guardrails Modal Event Wiring ---
document.querySelectorAll("#utgTabs .topo-view-btn").forEach((b) => {
  b.addEventListener("click", () => switchUtgTab(b.getAttribute("data-utg")));
});
$("userSearchInput")?.addEventListener("input", renderUsersTable);
$("newUserRole")?.addEventListener("change", updateCreateUserRolePreview);
$("openCreateUserModalBtn")?.addEventListener("click", async () => {
  if (!getToken()) { openLoginModal(); return; }
  loadTeamsAndGuardrails(true);
  await ensureClustersLoadedForPickers();
  renderClusterAccessPicker("createUserClustersBox", [], {}, true);
  updateCreateUserRolePreview();
  $("createUserModal")?.classList.add("open");
  $("newUserUsername")?.focus();
});
["closeCreateUserModalBtn", "cancelCreateUserBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("createUserModal")?.classList.remove("open")));
$("createUserModal")?.addEventListener("click", (e) => { if (e.target === $("createUserModal")) $("createUserModal").classList.remove("open"); });

["closeEditUserModalBtn", "cancelEditUserBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("editUserModal")?.classList.remove("open")));
$("editUserModal")?.addEventListener("click", (e) => { if (e.target === $("editUserModal")) $("editUserModal").classList.remove("open"); });
$("saveEditUserBtn")?.addEventListener("click", async () => {
  const uid = $("editUserId")?.value;
  if (!uid) return;
  await withBusyButton($("saveEditUserBtn"), "Saving…", async () => {
    try {
      const clsPerm = readClusterAccessPicker("editUserClustersBox");
      await apiReq("PATCH", `/api/v1/users/${encodeURIComponent(uid)}`, getToken(), {
        role: $("editUserRole")?.value,
        team_id: $("editUserTeam")?.value.trim() || "default",
        guardrail_id: $("editUserGuardrail")?.value || "",
        monthly_budget_microcredits: Number($("editUserBudget")?.value || 0),
        allowed_clusters: clsPerm.allowed_clusters,
        cluster_roles: clsPerm.cluster_roles,
        status: $("editUserStatus")?.value,
      });
      $("editUserModal")?.classList.remove("open");
      showToast("User role, cluster access & guardrail updated!", "ok");
      await Promise.all([loadUsersDirectory(true), loadTeamsAndGuardrails(true)]);
    } catch (err) {
      showToast(err.message, "bad");
    }
  });
});

$("openTeamModalBtn")?.addEventListener("click", () => {
  if (!getToken()) { openLoginModal(); return; }
  syncGuardrailSelects();
  if ($("teamIdInput")) { $("teamIdInput").value = ""; $("teamIdInput").disabled = false; }
  if ($("teamNameInput")) $("teamNameInput").value = "";
  if ($("teamDescInput")) $("teamDescInput").value = "";
  if ($("teamBudgetInput")) $("teamBudgetInput").value = "250000";
  if ($("teamMaxConcurrentGpusInput")) $("teamMaxConcurrentGpusInput").value = "0";
  $("teamModal")?.classList.add("open");
});
["closeTeamModalBtn", "cancelTeamModalBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("teamModal")?.classList.remove("open")));
$("teamModal")?.addEventListener("click", (e) => { if (e.target === $("teamModal")) $("teamModal").classList.remove("open"); });
$("saveTeamBtn")?.addEventListener("click", async () => {
  await withBusyButton($("saveTeamBtn"), "Saving team…", async () => {
    try {
      await apiReq("POST", "/api/v1/teams/governance", getToken(), {
        team_id: $("teamIdInput")?.value.trim(),
        display_name: $("teamNameInput")?.value.trim(),
        description: $("teamDescInput")?.value.trim(),
        monthly_budget_microcredits: Number($("teamBudgetInput")?.value || 0),
        max_concurrent_gpus: Number($("teamMaxConcurrentGpusInput")?.value || 0),
        exceed_action: $("teamExceedInput")?.value || "block",
        default_guardrail_id: $("teamDefaultGuardrail")?.value || "gr-standard-researcher",
      });
      $("teamModal")?.classList.remove("open");
      showToast("Team budget, GPU quota & default guardrail saved!", "ok");
      await loadTeamsAndGuardrails(true);
    } catch (err) {
      showToast(err.message, "bad");
    }
  });
});

$("openGuardrailModalBtn")?.addEventListener("click", async () => {
  if (!getToken()) { openLoginModal(); return; }
  await ensureClustersLoadedForPickers();
  renderClusterAccessPicker("grAllowedClustersBox", [], {}, false);
  if ($("grEditId")) $("grEditId").value = "";
  if ($("guardrailModalTitle")) $("guardrailModalTitle").textContent = "Create Guardrail Profile";
  if ($("grNameInput")) $("grNameInput").value = "";
  if ($("grBadgeInput")) $("grBadgeInput").value = "Custom";
  if ($("grDescInput")) $("grDescInput").value = "";
  if ($("grMaxGpusJob")) $("grMaxGpusJob").value = "1";
  if ($("grMaxConcurrent")) $("grMaxConcurrent").value = "2";
  if ($("grMaxHours")) $("grMaxHours").value = "12";
  if ($("grMonthlyBudget")) $("grMonthlyBudget").value = "100000";
  if ($("grAllowedSkus")) $("grAllowedSkus").value = "";
  if ($("grMaxPersistStorage")) $("grMaxPersistStorage").value = "0";
  if ($("grMaxTeamPersistStorage")) $("grMaxTeamPersistStorage").value = "0";
  if ($("grMaxEphemeralStorage")) $("grMaxEphemeralStorage").value = "0";
  if ($("grBlockedTools")) $("grBlockedTools").value = "gpu_k8s_apply_manifest, gpu_reap_idle_gpus, gpu_bootstrap_team";
  if ($("grAllowUrgent")) $("grAllowUrgent").checked = false;
  $("guardrailModal")?.classList.add("open");
});
["closeGuardrailModalBtn", "cancelGuardrailModalBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("guardrailModal")?.classList.remove("open")));
$("guardrailModal")?.addEventListener("click", (e) => { if (e.target === $("guardrailModal")) $("guardrailModal").classList.remove("open"); });
$("saveGuardrailBtn")?.addEventListener("click", async () => {
  const editId = ($("grEditId")?.value || "").trim();
  const grCls = readClusterAccessPicker("grAllowedClustersBox");
  const payload = {
    name: $("grNameInput")?.value.trim(),
    badge: $("grBadgeInput")?.value.trim() || "Custom",
    description: $("grDescInput")?.value.trim() || "",
    max_gpus_per_job: Number($("grMaxGpusJob")?.value || 1),
    max_concurrent_gpus: Number($("grMaxConcurrent")?.value || 2),
    max_duration_hours: Number($("grMaxHours")?.value || 12),
    monthly_budget_microcredits: Number($("grMonthlyBudget")?.value || 0),
    max_persistent_storage_gib: Number($("grMaxPersistStorage")?.value || 0),
    max_team_persistent_storage_gib: Number($("grMaxTeamPersistStorage")?.value || 0),
    max_ephemeral_storage_gib: Number($("grMaxEphemeralStorage")?.value || 0),
    allowed_skus: ($("grAllowedSkus")?.value || "").split(",").map((s) => s.trim()).filter(Boolean),
    allowed_clusters: grCls.allowed_clusters,
    blocked_mcp_tools: ($("grBlockedTools")?.value || "").split(",").map((s) => s.trim()).filter(Boolean),
    allow_urgent_expedite: !!$("grAllowUrgent")?.checked,
  };
  await withBusyButton($("saveGuardrailBtn"), "Saving…", async () => {
    try {
      if (editId) await apiReq("PUT", `/api/v1/guardrails/profiles/${encodeURIComponent(editId)}`, getToken(), payload);
      else await apiReq("POST", "/api/v1/guardrails/profiles", getToken(), payload);
      $("guardrailModal")?.classList.remove("open");
      showToast("Guardrail profile saved!", "ok");
      await loadTeamsAndGuardrails(true);
    } catch (err) {
      showToast(err.message, "bad");
    }
  });
});

document.body.addEventListener("click", async (e) => {
  const btn = e.target.closest("button");
  if (!btn || !getToken()) return;
  try {
    if (btn.dataset.editUser) {
      const u = lastUsersList.find((x) => x.id === btn.dataset.editUser);
      if (!u) return;
      syncGuardrailSelects();
      await ensureClustersLoadedForPickers();
      renderClusterAccessPicker("editUserClustersBox", u.allowed_clusters || [], u.cluster_roles || {}, true);
      if ($("editUserId")) $("editUserId").value = u.id;
      if ($("editUserModalTitle")) $("editUserModalTitle").textContent = `Edit @${u.username}`;
      if ($("editUserRole")) $("editUserRole").value = u.role || "Researcher";
      if ($("editUserTeam")) $("editUserTeam").value = u.team_id || "default";
      if ($("editUserGuardrail")) $("editUserGuardrail").value = u.guardrail_id || "";
      if ($("editUserBudget")) $("editUserBudget").value = String(u.monthly_budget_microcredits || 0);
      if ($("editUserStatus")) $("editUserStatus").value = u.status || "Active";
      $("editUserModal")?.classList.add("open");
    } else if (btn.dataset.editTeam) {
      const t = lastTeamsGovList.find((x) => x.team_id === btn.dataset.editTeam);
      if (!t) return;
      syncGuardrailSelects();
      if ($("teamIdInput")) { $("teamIdInput").value = t.team_id; $("teamIdInput").disabled = true; }
      if ($("teamNameInput")) $("teamNameInput").value = t.display_name || t.team_id;
      if ($("teamDescInput")) $("teamDescInput").value = t.description || "";
      if ($("teamBudgetInput")) $("teamBudgetInput").value = String(t.monthly_budget_microcredits || 0);
      if ($("teamMaxConcurrentGpusInput")) $("teamMaxConcurrentGpusInput").value = String(t.max_concurrent_gpus || 0);
      if ($("teamExceedInput")) $("teamExceedInput").value = t.exceed_action || "block";
      if ($("teamDefaultGuardrail")) $("teamDefaultGuardrail").value = t.default_guardrail_id || "gr-standard-researcher";
      $("teamModal")?.classList.add("open");
    } else if (btn.dataset.deleteTeam) {
      await apiReq("DELETE", `/api/v1/teams/governance/${encodeURIComponent(btn.dataset.deleteTeam)}`, getToken());
      showToast("Team deleted.", "ok");
      await loadTeamsAndGuardrails(true);
    } else if (btn.dataset.editGuardrail) {
      const g = lastGuardrailsList.find((x) => x.id === btn.dataset.editGuardrail);
      if (!g) return;
      await ensureClustersLoadedForPickers();
      renderClusterAccessPicker("grAllowedClustersBox", g.allowed_clusters || [], {}, false);
      if ($("grEditId")) $("grEditId").value = g.id;
      if ($("guardrailModalTitle")) $("guardrailModalTitle").textContent = `Edit Guardrail: ${g.name}`;
      if ($("grNameInput")) $("grNameInput").value = g.name || "";
      if ($("grBadgeInput")) $("grBadgeInput").value = g.badge || "Custom";
      if ($("grDescInput")) $("grDescInput").value = g.description || "";
      if ($("grMaxGpusJob")) $("grMaxGpusJob").value = String(g.max_gpus_per_job || 1);
      if ($("grMaxConcurrent")) $("grMaxConcurrent").value = String(g.max_concurrent_gpus || 2);
      if ($("grMaxHours")) $("grMaxHours").value = String(g.max_duration_hours || 12);
      if ($("grMonthlyBudget")) $("grMonthlyBudget").value = String(g.monthly_budget_microcredits || 0);
      if ($("grMaxPersistStorage")) $("grMaxPersistStorage").value = String(g.max_persistent_storage_gib || 0);
      if ($("grMaxTeamPersistStorage")) $("grMaxTeamPersistStorage").value = String(g.max_team_persistent_storage_gib || 0);
      if ($("grMaxEphemeralStorage")) $("grMaxEphemeralStorage").value = String(g.max_ephemeral_storage_gib || 0);
      if ($("grAllowedSkus")) $("grAllowedSkus").value = (g.allowed_skus || []).join(", ");
      if ($("grBlockedTools")) $("grBlockedTools").value = (g.blocked_mcp_tools || []).join(", ");
      if ($("grAllowUrgent")) $("grAllowUrgent").checked = !!g.allow_urgent_expedite;
      $("guardrailModal")?.classList.add("open");
    } else if (btn.dataset.deleteGuardrail) {
      await apiReq("DELETE", `/api/v1/guardrails/profiles/${encodeURIComponent(btn.dataset.deleteGuardrail)}`, getToken());
      showToast("Guardrail profile deleted.", "ok");
      await loadTeamsAndGuardrails(true);
    }
  } catch (err) {
    showToast(err.message, "bad");
  }
});

// =========================================================================
// v4.32.0 OpenRouter-Style My Usage, Fancy SVG Charts, Terminal Log Viewer & Notifications
// =========================================================================
let actState = {
  scope: "me",
  days: 14,
  metric: "gpu_hours",
  chartType: "bar",
  donutMode: "sku",
  tab: "jobs",
  summary: null,
  items: [],
  activeLogJobId: null,
  activeLogRaw: "",
  logLevel: "all",
};

const OR_PALETTE = ["#6366f1", "#8b5cf6", "#10b981", "#0ea5e9", "#f59e0b", "#ec4899", "#14b8a6", "#f43f5e"];

function renderMiniSparkline(svgId, values, color) {
  const svg = $(svgId);
  if (!svg) return;
  const arr = (values || []).map((v) => Number(v || 0));
  if (!arr.length) { svg.innerHTML = ""; return; }
  const mx = Math.max(1e-6, ...arr);
  const W = 64, H = 22, pad = 2;
  const pts = arr.map((v, i) => {
    const x = arr.length === 1 ? W / 2 : pad + (i / (arr.length - 1)) * (W - pad * 2);
    const y = H - pad - (v / mx) * (H - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");
  const gradId = `sp_${svgId}`;
  svg.innerHTML = `<defs><linearGradient id="${gradId}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${color}" stop-opacity="0.35"/><stop offset="100%" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>`
    + `<polygon fill="url(#${gradId})" points="${pad},${H - pad} ${pts} ${W - pad},${H - pad}" />`
    + `<polyline fill="none" stroke="${color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" points="${pts}" />`;
}

function renderActivityMainChart() {
  const svg = $("actMainChartSvg");
  if (!svg || !actState.summary) return;
  const series = actState.summary.daily_series || [];
  const metric = actState.metric;
  const ctype = actState.chartType;
  const W = 680, H = 225, padL = 48, padR = 16, padT = 18, padB = 30;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const vals = series.map((d) => Number(d[metric] || 0));
  const rawMax = Math.max(0, ...vals);
  const maxY = rawMax > 0 ? rawMax * 1.18 : 1;
  const unitMap = { gpu_hours: "h", cpu_core_hours: "ch", jobs_count: "", spend_microcredits: "µC" };
  const colorMap = { gpu_hours: "#6366f1", cpu_core_hours: "#0ea5e9", jobs_count: "#10b981", spend_microcredits: "#8b5cf6" };
  const unit = unitMap[metric] || "";
  const col = colorMap[metric] || "#6366f1";

  const grid = [0, 0.25, 0.5, 0.75, 1.0].map((f) => {
    const y = (padT + plotH * (1 - f)).toFixed(1);
    const lbl = rawMax > 10 ? Math.round(maxY * f) : (maxY * f).toFixed(1);
    return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-width="1" stroke-dasharray="${f === 0 ? "0" : "3 4"}" />`
      + `<text x="${padL - 8}" y="${Number(y) + 3}" text-anchor="end" fill="var(--muted)" font-size="10">${lbl}${unit}</text>`;
  }).join("");

  const n = Math.max(1, series.length);
  const stepX = plotW / n;
  const xTicks = series.map((d, i) => {
    const stride = n > 20 ? 5 : (n > 10 ? 2 : 1);
    if (i % stride !== 0 && i !== n - 1) return "";
    const cx = padL + stepX * i + stepX / 2;
    return `<text x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle" fill="var(--muted)" font-size="9.5">${esc(String(d.date || "").slice(5))}</text>`;
  }).join("");

  let bodySvg = "";
  const defs = `<defs><linearGradient id="actBarGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${col}" stop-opacity="0.95"/><stop offset="100%" stop-color="#8b5cf6" stop-opacity="0.45"/></linearGradient>`
    + `<linearGradient id="actAreaGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${col}" stop-opacity="0.38"/><stop offset="100%" stop-color="${col}" stop-opacity="0.01"/></linearGradient></defs>`;

  if (ctype === "bar") {
    const barW = Math.max(6, Math.min(30, stepX * 0.62));
    bodySvg = series.map((d, i) => {
      const v = Number(d[metric] || 0);
      const bh = rawMax > 0 ? Math.max(v > 0 ? 4 : 0, (v / maxY) * plotH) : 0;
      const x = padL + stepX * i + (stepX - barW) / 2;
      const y = padT + plotH - bh;
      return `<rect class="act-bar-hit" data-idx="${i}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="5" fill="url(#actBarGrad)" style="cursor:pointer;transition:opacity 0.14s;" />`
        + `<rect class="act-bar-hit" data-idx="${i}" x="${(padL + stepX * i).toFixed(1)}" y="${padT}" width="${stepX.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:pointer;" />`;
    }).join("");
  } else {
    const coords = series.map((d, i) => {
      const x = padL + stepX * i + stepX / 2;
      const y = padT + plotH - (rawMax > 0 ? (Number(d[metric] || 0) / maxY) * plotH : 0);
      return [x, y];
    });
    let dStr = `M ${coords[0][0].toFixed(1)} ${coords[0][1].toFixed(1)}`;
    for (let i = 0; i < coords.length - 1; i++) {
      const p0 = coords[Math.max(0, i - 1)], p1 = coords[i], p2 = coords[i + 1], p3 = coords[Math.min(coords.length - 1, i + 2)];
      const c1x = p1[0] + (p2[0] - p0[0]) / 6;
      const c1y = Math.max(padT, Math.min(padT + plotH, p1[1] + (p2[1] - p0[1]) / 6));
      const c2x = p2[0] - (p3[0] - p1[0]) / 6;
      const c2y = Math.max(padT, Math.min(padT + plotH, p2[1] - (p3[1] - p1[1]) / 6));
      dStr += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
    }
    const areaD = `${dStr} L ${coords[coords.length - 1][0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${coords[0][0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;
    const dots = coords.map(([x, y], i) => `<circle class="act-bar-hit" data-idx="${i}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.5" fill="${col}" stroke="var(--surface)" stroke-width="1.5" style="cursor:pointer;" />`).join("");
    const hitCols = series.map((_, i) => `<rect class="act-bar-hit" data-idx="${i}" x="${(padL + stepX * i).toFixed(1)}" y="${padT}" width="${stepX.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:pointer;" />`).join("");
    bodySvg = `<path fill="url(#actAreaGrad)" d="${areaD}" /><path fill="none" stroke="${col}" stroke-width="2.6" stroke-linecap="round" d="${dStr}" />${dots}${hitCols}`;
  }
  svg.innerHTML = defs + grid + bodySvg + xTicks;
  svg.querySelectorAll(".act-bar-hit").forEach((el) => {
    el.addEventListener("mousemove", (ev) => {
      const d = series[Number(el.getAttribute("data-idx") || 0)];
      const tip = $("chartTooltip");
      if (!d || !tip) return;
      tip.innerHTML = `<div class="mono" style="color:var(--muted);margin-bottom:5px;font-weight:600;">${esc(d.date)}</div>`
        + `<div style="display:flex;justify-content:space-between;gap:14px;"><span style="color:var(--muted);">GPU Hours</span><strong>${esc(d.gpu_hours)} h</strong></div>`
        + `<div style="display:flex;justify-content:space-between;gap:14px;"><span style="color:var(--muted);">CPU Core-Hrs</span><strong>${esc(d.cpu_core_hours)} ch</strong></div>`
        + `<div style="display:flex;justify-content:space-between;gap:14px;"><span style="color:var(--muted);">RAM GiB-Hrs</span><strong>${esc(d.ram_gib_hours)} GiB-h</strong></div>`
        + `<div style="display:flex;justify-content:space-between;gap:14px;"><span style="color:var(--muted);">Jobs / Allocs</span><strong>${esc(d.jobs_count)} / ${esc(d.allocations_count)}</strong></div>`
        + `<div style="display:flex;justify-content:space-between;gap:14px;"><span style="color:var(--muted);">Est. Spend</span><strong>${Number(d.spend_microcredits || 0).toLocaleString()} µC</strong></div>`;
      tip.style.display = "block";
      tip.style.left = Math.min(window.innerWidth - 220, ev.clientX + 14) + "px";
      tip.style.top = Math.max(12, ev.clientY - 24) + "px";
    });
    el.addEventListener("mouseleave", () => { if ($("chartTooltip")) $("chartTooltip").style.display = "none"; });
  });
}

function renderActivityDonut() {
  const svg = $("actDonutSvg");
  const leg = $("actDonutLegend");
  if (!svg || !leg || !actState.summary) return;
  const bd = actState.summary.breakdowns || {};
  let segs = [];
  let centerLbl = "GPU hrs";
  if (actState.donutMode === "sku") {
    segs = (bd.by_gpu_sku || []).map((x) => ({ label: x.label, value: Number(x.value || 0) }));
    centerLbl = "GPU hrs";
  } else if (actState.donutMode === "cluster") {
    segs = (bd.by_cluster || []).map((x) => ({ label: x.label, value: Number(x.gpu_hours || x.jobs || 0) }));
    centerLbl = "By Cluster";
  } else {
    segs = (bd.by_job_state || []).map((x) => ({ label: x.label, value: Number(x.value || 0) }));
    centerLbl = "Jobs";
  }
  const total = segs.reduce((a, b) => a + b.value, 0);
  const cx = 80, cy = 80, r = 58, circ = 2 * Math.PI * r;
  if (!segs.length || total <= 0) {
    svg.innerHTML = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--border)" stroke-width="16" />`
      + `<text x="${cx}" y="${cy - 2}" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="800">0</text>`
      + `<text x="${cx}" y="${cy + 15}" text-anchor="middle" fill="var(--muted)" font-size="10">${esc(centerLbl)}</text>`;
    leg.innerHTML = '<div style="color:var(--muted);font-size:12px;">No recorded compute activity in this scope yet.</div>';
    return;
  }
  let offset = 0;
  const arcs = segs.slice(0, 6).map((s, idx) => {
    const frac = s.value / total;
    const dash = Math.max(2, frac * circ - 2);
    const col = OR_PALETTE[idx % OR_PALETTE.length];
    const arc = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${col}" stroke-width="16" stroke-dasharray="${dash.toFixed(2)} ${(circ - dash).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${cx} ${cy})" stroke-linecap="butt" />`;
    offset += frac * circ;
    return arc;
  }).join("");
  const centerVal = total >= 100 ? Math.round(total) : Number(total.toFixed(1));
  svg.innerHTML = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--surface-2)" stroke-width="16" />${arcs}`
    + `<text x="${cx}" y="${cy - 2}" text-anchor="middle" fill="var(--text)" font-size="19" font-weight="800">${centerVal}</text>`
    + `<text x="${cx}" y="${cy + 15}" text-anchor="middle" fill="var(--muted)" font-size="10">${esc(centerLbl)}</text>`;

  leg.innerHTML = segs.slice(0, 6).map((s, idx) => {
    const pct = Math.round((s.value / total) * 100);
    const col = OR_PALETTE[idx % OR_PALETTE.length];
    return `<div class="or-legend-row" style="flex-direction:column;align-items:stretch;gap:4px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
        <span style="display:flex;align-items:center;gap:6px;min-width:0;"><span class="or-legend-dot" style="background:${col};"></span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${esc(s.label)}">${esc(s.label)}</span></span>
        <strong class="mono">${pct}%</strong>
      </div>
      <div style="height:3px;border-radius:999px;background:var(--surface-2);overflow:hidden;"><div style="height:100%;width:${pct}%;background:${col};border-radius:999px;"></div></div>
    </div>`;
  }).join("");
}

function renderActivityNotifications(notifs) {
  const list = notifs || [];
  const badge = $("notifBadge");
  if (badge) {
    badge.textContent = String(list.length);
    badge.style.display = list.length > 0 ? "inline-flex" : "none";
  }
  const box = $("notifList");
  if (!box) return;
  if (!list.length) {
    box.innerHTML = '<div style="color:var(--ok);font-size:12px;padding:6px 4px;">✓ All clear — no failed jobs or quota warnings.</div>';
    return;
  }
  box.innerHTML = list.map((n) => {
    const dotCol = n.severity === "critical" ? "var(--bad)" : "var(--warn)";
    return `<div class="notif-item" onclick="$('notifPopover')?.classList.remove('open');navigateTo('${esc(n.target_page || "activity")}')"><span style="display:inline-block;width:6px;height:6px;border-radius:50%;background:${dotCol};margin-right:7px;vertical-align:1px;"></span><strong>${esc(n.title)}</strong></div>`;
  }).join("");
}

function renderTerminalLogs() {
  const body = $("actTermBody");
  if (!body) return;
  const raw = actState.activeLogRaw || "";
  if (!raw) return;
  const q = ($("actLogSearch")?.value || "").trim().toLowerCase();
  const lvl = actState.logLevel || "all";
  const lines = raw.replace(/\\r/g, "").split("\\n");
  const filtered = [];
  lines.forEach((ln, idx) => {
    const low = ln.toLowerCase();
    const isErr = /error|exception|traceback|oom|cuda|failed|fatal|killed/.test(low);
    const isWarn = !isErr && /warn|preempt|retry|timeout|pending/.test(low);
    if (lvl === "error" && !isErr) return;
    if (lvl === "warn" && !isWarn && !isErr) return;
    if (q && !low.includes(q)) return;
    const cls = isErr ? "or-log-err" : (isWarn ? "or-log-warn" : (/succeeded|completed|ready|pass|ok/.test(low) ? "or-log-ok" : ""));
    filtered.push(`<div class="or-log-line ${cls}"><span class="or-log-ln">${idx + 1}</span><span class="or-log-txt">${esc(ln)}</span></div>`);
  });
  body.innerHTML = filtered.length
    ? filtered.join("")
    : '<div class="or-log-line"><span class="or-log-ln">-</span><span class="or-log-txt" style="color:#64748b;">No log lines match current filter.</span></div>';
}

async function inspectActivityJobLogs(jobId, jobTitle) {
  const tok = getToken();
  if (!tok) return;
  actState.activeLogJobId = jobId;
  if ($("actTermTitle")) $("actTermTitle").textContent = `Loading logs for ${jobTitle || jobId}…`;
  try {
    const res = await apiReq("GET", `/api/v1/my/jobs/${encodeURIComponent(jobId)}/pod-logs?tail_lines=300`, tok);
    actState.activeLogRaw = res.logs || "[empty]";
    if ($("actTermTitle")) {
      $("actTermTitle").textContent = `${jobTitle || jobId} · ${res.pod_name ? `${res.namespace}/${res.pod_name}` : res.source} (${res.cluster_id || "-"})`;
    }
    if ($("actLogDownloadBtn")) $("actLogDownloadBtn").style.display = "";
    if ($("actLogDiagnoseBtn")) $("actLogDiagnoseBtn").style.display = "";
    renderTerminalLogs();
  } catch (err) {
    actState.activeLogRaw = `[error] ${err.message}`;
    renderTerminalLogs();
  }
}

async function showActivityJobManifest(jobId) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("GET", `/api/v1/scheduler/jobs/${encodeURIComponent(jobId)}/k8s-manifest`, tok);
    actState.activeLogJobId = jobId;
    actState.activeLogRaw = JSON.stringify(res, null, 2);
    if ($("actTermTitle")) $("actTermTitle").textContent = `K8s Manifest (${res.gpu_allocation_mode || "auto"}) — ${jobId}`;
    if ($("actLogDownloadBtn")) $("actLogDownloadBtn").style.display = "";
    renderTerminalLogs();
  } catch (err) {
    showToast(`Manifest load failed: ${err.message}`, "bad");
  }
}

async function replayActivityJob(jobId) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(jobId)}/replay`, tok, {});
    showToast(`Replayed job as ${res.id || res.name || "new job"}`, "ok");
    await loadMyActivityDashboard(true);
  } catch (err) {
    showToast(`Replay failed: ${err.message}`, "bad");
  }
}

function renderActivityTables() {
  const items = actState.items || [];
  const jobs = items.filter((x) => x.kind === "job");
  const jb = $("actJobsBody");
  if (jb) {
    jb.innerHTML = jobs.length
      ? jobs.map((j) => {
          const stCls = (j.status === "Completed" || j.status === "Running") ? "ok" : (j.status === "Failed" ? "bad" : "warn");
          return `<tr>
            <td><input type="checkbox" class="act-cmp-chk" data-cmp-job="${esc(j.id)}" title="Select for multi-run loss comparison" /></td>
            <td><strong>${esc(j.title)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);max-width:290px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(j.id)} · ${esc(j.cluster_id)}</div></td>
            <td class="mono" style="font-size:11.5px;">${esc(j.detail)}</td>
            <td><span class="pill ${stCls}">${esc(j.status)}</span></td>
            <td class="mono">${esc(j.duration_min)} min</td>
            <td style="white-space:nowrap;">
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="inspectActivityJobLogs('${esc(j.id)}','${esc(j.title)}')">Logs</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="inspectActivityJobLoss('${esc(j.id)}','${esc(j.title)}')">Loss</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="showActivityJobManifest('${esc(j.id)}')">Manifest</button>
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="replayActivityJob('${esc(j.id)}')">Replay</button>
            </td>
          </tr>`;
        }).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No jobs in this scope yet. Submit a job in Scheduler or Smart GPU Allocator to see live metrics &amp; logs here.</td></tr>';
  }
  const tb = $("actTimelineBody");
  if (tb) {
    tb.innerHTML = items.length
      ? items.map((it) => {
          const kBadge = it.kind === "job" ? "Job" : (it.kind === "allocation" ? "GPU Alloc" : "Volume");
          const stCls = (it.status === "Completed" || it.status === "Running" || it.status === "Bound" || it.status === "Active" || it.status === "Ready") ? "ok" : (it.status === "Failed" ? "bad" : "warn");
          return `<tr>
            <td class="mono" style="font-size:11px;color:var(--muted);">${esc(String(it.timestamp || "").replace("T", " ").slice(0, 19))}</td>
            <td><span class="badge">${kBadge}</span></td>
            <td><strong>${esc(it.title)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(it.owner)} · ${esc(it.team_id)}</div></td>
            <td class="mono">${esc(it.cluster_id)}</td>
            <td class="mono" style="font-size:11.5px;">${esc(it.detail)}</td>
            <td><span class="pill ${stCls}">${esc(it.status)}</span></td>
          </tr>`;
        }).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No activity events recorded yet.</td></tr>';
  }
}

async function loadMyActivityNotifications(silent = true) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("GET", "/api/v1/my/usage-summary?days=7&scope=me", tok);
    renderActivityNotifications(res.notifications || []);
  } catch (_e) { /* silent */ }
}

async function loadMyActivityDashboard(silent = false) {
  const tok = getToken();
  if (!tok) return;
  try {
    const cq = getSelectedClusterParam("&");
    const qStr = ($("actSearchInput")?.value || "").trim();
    const kVal = $("actKindFilter")?.value || "all";
    const [sum, feed] = await Promise.all([
      apiReq("GET", `/api/v1/my/usage-summary?days=${actState.days}&scope=${encodeURIComponent(actState.scope)}${cq}`, tok),
      apiReq("GET", `/api/v1/my/activity-log?limit=120&scope=${encodeURIComponent(actState.scope)}&kind=${encodeURIComponent(kVal)}${qStr ? `&q=${encodeURIComponent(qStr)}` : ""}`, tok),
    ]);
    actState.summary = sum;
    actState.items = feed.items || [];
    if ($("actScopeAllBtn")) $("actScopeAllBtn").style.display = sum.is_admin ? "" : "none";

    const k = sum.kpis || {};
    const gr = sum.guardrail || {};
    if ($("actKpiGpuHrs")) $("actKpiGpuHrs").textContent = `${Number(k.gpu_hours || 0).toFixed(1)} h`;
    if ($("actKpiGpuSub")) $("actKpiGpuSub").textContent = `${k.active_gpus || 0} active GPUs · ${k.total_allocations || 0} smart allocs`;
    if ($("actKpiCpuHrs")) $("actKpiCpuHrs").textContent = `${Number(k.cpu_core_hours || 0).toFixed(1)} ch`;
    if ($("actKpiRamSub")) $("actKpiRamSub").textContent = `${Number(k.ram_gib_hours || 0).toFixed(1)} GiB-h RAM · ${k.cpu_only_jobs || 0} CPU-only jobs`;

    const stUsed = Number(k.persistent_storage_gib || 0);
    const stCap = Number(gr.max_persistent_storage_gib || 0);
    const stPct = stCap > 0 ? Math.min(100, Math.round((stUsed / stCap) * 100)) : 0;
    if ($("actKpiStorageGib")) $("actKpiStorageGib").textContent = `${stUsed} GiB`;
    if ($("actStoragePctPill")) $("actStoragePctPill").textContent = stCap > 0 ? `${stPct}% of ${stCap}G` : "Unlimited";
    if ($("actStorageGauge")) {
      $("actStorageGauge").style.width = `${stCap > 0 ? stPct : Math.min(100, stUsed > 0 ? 25 : 0)}%`;
      $("actStorageGauge").className = `or-gauge-fill ${stPct >= 90 ? "bad" : (stPct >= 75 ? "warn" : "")}`;
    }
    if ($("actKpiStorageSub")) $("actKpiStorageSub").textContent = `${k.volume_count || 0} volumes (${k.snapshot_count || 0} snaps) · ${k.ephemeral_storage_gib_requested || 0} GiB NVMe`;

    const sp = Number(k.monthly_spend_microcredits || 0);
    const cap = Number(k.monthly_budget_microcredits || 0);
    const bp = Number(k.budget_used_pct || 0);
    if ($("actKpiSpend")) $("actKpiSpend").textContent = `${sp.toLocaleString()} µC`;
    if ($("actBudgetPctPill")) {
      $("actBudgetPctPill").textContent = cap > 0 ? `${bp}%` : "No Cap";
      $("actBudgetPctPill").className = `pill ${bp >= 95 ? "bad" : (bp >= 80 ? "warn" : "ok")}`;
    }
    if ($("actBudgetGauge")) {
      $("actBudgetGauge").style.width = `${cap > 0 ? bp : (sp > 0 ? 18 : 0)}%`;
      $("actBudgetGauge").className = `or-gauge-fill ${bp >= 95 ? "bad" : (bp >= 80 ? "warn" : "ok")}`;
    }
    if ($("actKpiBudgetSub")) $("actKpiBudgetSub").textContent = cap > 0 ? `Limit: ${cap.toLocaleString()} µC (${Math.max(0, cap - sp).toLocaleString()} left)` : "Limit: Unrestricted";

    if ($("actKpiJobs")) $("actKpiJobs").textContent = String(k.total_jobs || 0);
    if ($("actKpiJobsSub")) $("actKpiJobsSub").textContent = `${k.running_jobs || 0} running · ${k.completed_jobs || 0} ok · ${k.success_rate_pct ?? 100}% success`;

    const ds = sum.daily_series || [];
    renderMiniSparkline("actSparkGpu", ds.map((d) => d.gpu_hours), "#6366f1");
    renderMiniSparkline("actSparkCpu", ds.map((d) => d.cpu_core_hours), "#0ea5e9");
    renderMiniSparkline("actSparkJobs", ds.map((d) => d.jobs_count), "#10b981");

    if ($("actGuardrailBadge")) $("actGuardrailBadge").textContent = `${gr.name || "Standard"}`;
    if ($("actGuardrailGrid")) {
      const skus = (gr.allowed_skus || []).length ? gr.allowed_skus.join(", ") : "All GPU SKUs";
      const clss = (gr.allowed_clusters || []).length ? gr.allowed_clusters.join(", ") : "All Clusters";
      const blkd = (gr.blocked_mcp_tools || []).length ? `${gr.blocked_mcp_tools.length} restricted` : "None";
      const tq = sum.team_quota || {};
      const teamGpuTxt = tq.team_max_concurrent_gpus > 0 ? `${tq.team_active_gpus || 0} / ${tq.team_max_concurrent_gpus} GPUs` : "Unlimited";
      $("actGuardrailGrid").innerHTML = [
        ["Max GPUs / Job", gr.max_gpus_per_job ? `${gr.max_gpus_per_job} GPUs` : "Unlimited"],
        ["My Concurrent GPUs", gr.max_concurrent_gpus ? `${gr.max_concurrent_gpus} GPUs` : "Unlimited"],
        ["Team GPU Quota", teamGpuTxt],
        ["User / Team PVC Cap", `${gr.max_persistent_storage_gib || "∞"} / ${gr.max_team_persistent_storage_gib || "∞"} GiB`],
        ["Ephemeral NVMe / Job", gr.max_ephemeral_storage_gib ? `${gr.max_ephemeral_storage_gib} GiB` : "Unlimited"],
        ["Allowed GPU SKUs", skus],
        ["Allowed Clusters", clss],
        ["Blocked MCP Tools", blkd],
      ].map(([l, v]) => `<div class="or-limit-chip"><div class="or-limit-lbl">${esc(l)}</div><div class="or-limit-val" title="${esc(v)}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(v)}</div></div>`).join("");
    }

    renderActivityMainChart();
    renderActivityDonut();
    renderActivityTables();
    renderActivityNotifications(sum.notifications || []);
  } catch (err) {
    if (!silent) showToast(`Usage load error: ${err.message}`, "bad");
  }
}

document.querySelectorAll("#actScopeGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.scope = b.getAttribute("data-act-scope") || "me";
  document.querySelectorAll("#actScopeGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  loadMyActivityDashboard(false);
}));
document.querySelectorAll("#actDaysGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.days = Number(b.getAttribute("data-act-days") || 14);
  document.querySelectorAll("#actDaysGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  loadMyActivityDashboard(false);
}));
document.querySelectorAll("#actMetricGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.metric = b.getAttribute("data-act-metric") || "gpu_hours";
  document.querySelectorAll("#actMetricGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  renderActivityMainChart();
}));
document.querySelectorAll("#actChartTypeGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.chartType = b.getAttribute("data-act-ctype") || "bar";
  document.querySelectorAll("#actChartTypeGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  renderActivityMainChart();
}));
document.querySelectorAll("#actDonutModeGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.donutMode = b.getAttribute("data-act-donut") || "sku";
  document.querySelectorAll("#actDonutModeGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  renderActivityDonut();
}));
document.querySelectorAll("#actFeedTabs .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  const tab = b.getAttribute("data-act-tab") || "jobs";
  actState.tab = tab;
  document.querySelectorAll("#actFeedTabs .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  if ($("actTab-jobs")) $("actTab-jobs").style.display = tab === "jobs" ? "" : "none";
  if ($("actTab-timeline")) $("actTab-timeline").style.display = tab === "timeline" ? "" : "none";
  if ($("actKindFilter")) $("actKindFilter").style.display = tab === "timeline" ? "" : "none";
}));
document.querySelectorAll("#actLogLevelGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  actState.logLevel = b.getAttribute("data-log-lvl") || "all";
  document.querySelectorAll("#actLogLevelGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  renderTerminalLogs();
}));
$("actLogSearch")?.addEventListener("input", renderTerminalLogs);
$("actSearchInput")?.addEventListener("input", () => loadMyActivityDashboard(true));
$("actKindFilter")?.addEventListener("change", () => loadMyActivityDashboard(true));
$("actRefreshBtn")?.addEventListener("click", () => loadMyActivityDashboard(false));
$("actExportCsvBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await fetch(`/api/v1/my/activity-log?fmt=csv&limit=500&scope=${encodeURIComponent(actState.scope)}`, { headers: { Authorization: "Bearer " + tok } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `kube-gpu-cloud-activity-${actState.scope}.csv`;
    a.click();
    showToast("Exported activity CSV!", "ok");
  } catch (err) {
    showToast(`CSV export failed: ${err.message}`, "bad");
  }
});
$("actLogDownloadBtn")?.addEventListener("click", () => {
  if (!actState.activeLogRaw) return;
  const blob = new Blob([actState.activeLogRaw], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${actState.activeLogJobId || "job"}.log`;
  a.click();
});
$("actLogDiagnoseBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  if (!tok || !actState.activeLogJobId) return;
  try {
    const res = await apiReq("POST", "/api/v1/diagnostics/analyze-failure", tok, {
      job_id: actState.activeLogJobId,
      exit_code: 1,
      log_lines: (actState.activeLogRaw || "").split("\\n").slice(-80),
    });
    const diag = res.root_cause || res.category || JSON.stringify(res);
    showToast(`Diagnoser: ${diag}`, "ok");
    actState.activeLogRaw += `\\n\\n--- AUTO-DIAGNOSIS ---\\n${JSON.stringify(res, null, 2)}`;
    renderTerminalLogs();
  } catch (err) {
    showToast(`Diagnose failed: ${err.message}`, "bad");
  }
});
$("actRequestQuotaBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  const reason = prompt("Describe the GPU / Storage / Budget quota increase you need:", "Need +4 GPUs and +500 GiB persistent storage for model training");
  if (!reason) return;
  try {
    await apiReq("POST", "/api/v1/quota-requests", tok, { resource: "gpu_and_storage", requested_delta: 4, reason });
    showToast("Quota increase request submitted to platform admins!", "ok");
  } catch (err) {
    showToast(`Quota request failed: ${err.message}`, "bad");
  }
});
$("notifBellBtn")?.addEventListener("click", (ev) => {
  ev.stopPropagation();
  const pop = $("notifPopover");
  if (!pop) return;
  const open = !pop.classList.contains("open");
  pop.classList.toggle("open", open);
  if (open) loadMyActivityNotifications(true);
});
$("notifRefreshBtn")?.addEventListener("click", () => loadMyActivityNotifications(false));
document.addEventListener("click", (ev) => {
  if (!ev.target.closest(".notif-wrap")) $("notifPopover")?.classList.remove("open");
});

// ==================== v4.33.0 LIVE WORKSPACES, TRAINING LOSS TRACKER & PRE-SUBMIT COST PREVIEW ====================
let activeLossJobId = null;

function renderLossCurveSvg(data) {
  const svg = $("actLossChartSvg");
  if (!svg) return;
  const pts = (data && data.points) || [];
  const sum = (data && data.summary) || {};
  const alerts = (sum && sum.alerts) || (data && data.alerts) || [];
  const badge = $("actLossSummaryBadge");
  if (badge) {
    badge.textContent = pts.length
      ? `${pts.length} steps · min ${sum.min_loss ?? "-"} · latest ${sum.latest_loss ?? "-"} (${sum.loss_delta_pct != null ? `${sum.loss_delta_pct}%` : "-"})`
      : "No loss points recorded";
  }
  const ab = $("actLossAlertBanner");
  if (ab) {
    if (alerts.length) {
      ab.style.display = "";
      ab.innerHTML = alerts.map((a) => `<div class="verdict-banner ${a.severity === "critical" ? "deny" : "warn"}" style="margin-bottom:4px;padding:7px 11px;font-size:12px;"><span><strong>${esc(a.code || a.kind || "Alert")}</strong> — ${esc(a.message)}</span></div>`).join("");
    } else {
      ab.style.display = "none";
      ab.innerHTML = "";
    }
  }
  const W = 680, H = 175, padL = 44, padR = 16, padT = 14, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const validTrain = pts.filter((p) => p.loss != null && isFinite(Number(p.loss)));
  const validEval = pts.filter((p) => p.eval_loss != null && isFinite(Number(p.eval_loss)));
  if (!validTrain.length && !validEval.length) {
    svg.innerHTML = `<rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" rx="6" fill="var(--surface)" stroke="var(--border)" />`
      + `<text x="${W / 2}" y="${H / 2 + 4}" text-anchor="middle" fill="var(--muted)" font-size="12">Click "Loss" on any job row or "Plot Sample Curve" to visualize training &amp; eval loss</text>`;
    return;
  }
  const allSteps = pts.map((p) => Number(p.step || 0));
  const allVals = validTrain.map((p) => Number(p.loss)).concat(validEval.map((p) => Number(p.eval_loss)));
  const minS = Math.min(...allSteps), maxS = Math.max(minS + 1, ...allSteps);
  const minY = Math.max(0, Math.min(...allVals) * 0.9);
  const maxY = Math.max(minY + 0.1, Math.max(...allVals) * 1.08);
  const sx = (s) => padL + ((s - minS) / (maxS - minS)) * plotW;
  const sy = (v) => padT + plotH - ((v - minY) / (maxY - minY)) * plotH;

  const grid = [0, 0.33, 0.66, 1].map((f) => {
    const y = (padT + plotH * (1 - f)).toFixed(1);
    const val = (minY + (maxY - minY) * f).toFixed(2);
    return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${f === 0 ? "0" : "3 4"}" />`
      + `<text x="${padL - 7}" y="${Number(y) + 3}" text-anchor="end" fill="var(--muted)" font-size="9.5">${val}</text>`;
  }).join("");
  const xLabels = [0, 0.5, 1].map((f) => {
    const step = Math.round(minS + (maxS - minS) * f);
    const x = (padL + plotW * f).toFixed(1);
    return `<text x="${x}" y="${H - 6}" text-anchor="middle" fill="var(--muted)" font-size="9.5">step ${step}</text>`;
  }).join("");

  const smoothPath = (arr, getVal) => {
    const cs = arr.map((p) => [sx(Number(p.step)), sy(Number(getVal(p)))]);
    if (!cs.length) return { d: "", coords: [] };
    let d = `M ${cs[0][0].toFixed(1)} ${cs[0][1].toFixed(1)}`;
    for (let i = 0; i < cs.length - 1; i++) {
      const p0 = cs[Math.max(0, i - 1)], p1 = cs[i], p2 = cs[i + 1], p3 = cs[Math.min(cs.length - 1, i + 2)];
      const c1x = p1[0] + (p2[0] - p0[0]) / 6;
      const c1y = Math.max(padT, Math.min(padT + plotH, p1[1] + (p2[1] - p0[1]) / 6));
      const c2x = p2[0] - (p3[0] - p1[0]) / 6;
      const c2y = Math.max(padT, Math.min(padT + plotH, p2[1] - (p3[1] - p1[1]) / 6));
      d += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
    }
    return { d, coords: cs };
  };
  let paths = `<defs><linearGradient id="lossGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6366f1" stop-opacity="0.30"/><stop offset="100%" stop-color="#6366f1" stop-opacity="0"/></linearGradient></defs>`;
  if (validTrain.length) {
    const tr = smoothPath(validTrain, (p) => p.loss);
    const first = tr.coords[0], last = tr.coords[tr.coords.length - 1];
    paths += `<path fill="url(#lossGrad)" d="${tr.d} L ${last[0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${first[0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z" />`;
    paths += `<path fill="none" stroke="#818cf8" stroke-width="2.4" stroke-linecap="round" d="${tr.d}" />`;
    paths += tr.coords.map(([cx, cy]) => `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="3.2" fill="#818cf8" stroke="var(--surface)" stroke-width="1.5" />`).join("");
  }
  if (validEval.length) {
    const ev = smoothPath(validEval, (p) => p.eval_loss);
    paths += `<path fill="none" stroke="#34d399" stroke-width="2" stroke-dasharray="5 3" stroke-linecap="round" d="${ev.d}" />`;
  }
  const legend = `<text x="${W - padR}" y="${padT + 10}" text-anchor="end" fill="var(--muted)" font-size="10">`
    + `<tspan fill="#6366f1">● train loss</tspan>   <tspan fill="#10b981">● eval loss</tspan></text>`;
  svg.innerHTML = grid + paths + xLabels + legend;
}

async function inspectActivityJobLoss(jobId, jobTitle) {
  const tok = getToken();
  if (!tok) return;
  activeLossJobId = jobId;
  if ($("actLossTitle")) $("actLossTitle").textContent = `Training Loss Curve — ${jobTitle || jobId}`;
  try {
    const res = await apiReq("GET", `/api/v1/scheduler/jobs/${encodeURIComponent(jobId)}/metrics`, tok);
    renderLossCurveSvg(res);
  } catch (err) {
    showToast(`Metrics load failed: ${err.message}`, "bad");
  }
}

$("actLossParseLogsBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  const jid = activeLossJobId || actState.activeLogJobId || (actState.items.find((x) => x.kind === "job") || {}).id;
  if (!tok || !jid) { showToast("Select a job first to parse training logs.", "warn"); return; }
  const raw = actState.activeLogRaw || "";
  if (!raw) { showToast("Load job logs first, then click Parse From Terminal Logs.", "warn"); return; }
  try {
    const res = await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(jid)}/metrics`, tok, { log_text: raw });
    showToast(`Parsed ${res.ingested || 0} loss points from logs`, "ok");
    await inspectActivityJobLoss(jid, jid);
  } catch (err) {
    showToast(`Log parse failed: ${err.message}`, "bad");
  }
});

$("actLossSampleBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  const jid = activeLossJobId || actState.activeLogJobId || (actState.items.find((x) => x.kind === "job") || {}).id || "demo-loss-preview";
  if (!tok) return;
  try {
    await apiReq("POST", `/api/v1/scheduler/jobs/${encodeURIComponent(jid)}/metrics`, tok, {
      points: [
        { step: 100, loss: 2.84, eval_loss: 2.91, lr: 0.0002 },
        { step: 200, loss: 2.21, eval_loss: 2.34, lr: 0.00018 },
        { step: 300, loss: 1.78, eval_loss: 1.92, lr: 0.00015 },
        { step: 400, loss: 1.49, eval_loss: 1.66, lr: 0.00012 },
        { step: 500, loss: 1.24, eval_loss: 1.44, lr: 0.00009 },
        { step: 600, loss: 1.09, eval_loss: 1.31, lr: 0.00006 },
      ],
    });
    await inspectActivityJobLoss(jid, jid);
  } catch (err) {
    showToast(`Sample curve failed: ${err.message}`, "bad");
  }
});

// --- One-Click Live Interactive GPU Workspaces (v4.33.0) ---
function syncWsPresetCards(preset) {
  if ($("wsIde")) $("wsIde").value = preset;
  document.querySelectorAll("#wsPresetCards .ws-preset-card").forEach((c) => {
    c.classList.toggle("active", c.getAttribute("data-ws-preset") === preset);
  });
}
document.querySelectorAll("#wsPresetCards .ws-preset-card").forEach((c) => {
  c.addEventListener("click", () => syncWsPresetCards(c.getAttribute("data-ws-preset") || "jupyterlab"));
});
$("wsIde")?.addEventListener("change", () => syncWsPresetCards($("wsIde").value));

async function loadLiveWorkspaces(silent = true) {
  const tok = getToken();
  if (!tok) return;
  try {
    const [wsRes, volRes] = await Promise.all([
      apiReq("GET", "/api/v1/workspaces/live", tok),
      apiReq("GET", "/api/v1/volumes", tok).catch(() => ({ items: [] })),
    ]);
    const volSel = $("wsVolumeSelect");
    if (volSel) {
      const cur = volSel.value;
      const vols = volRes.items || [];
      volSel.innerHTML = '<option value="">No PVC Mount</option>'
        + vols.map((v) => `<option value="${esc(v.name || v.id)}">${esc(v.name || v.id)} (${esc(v.size_gib || 0)} GiB)</option>`).join("");
      if (cur) volSel.value = cur;
    }
    const items = wsRes.items || [];
    const active = items.filter((w) => w.status === "Running" || w.status === "ManifestReady").length;
    if ($("wsCount")) $("wsCount").textContent = `${active} active / ${items.length} total`;
    if ($("wsBody")) {
      $("wsBody").innerHTML = items.length
        ? items.map((w) => {
            const stCls = (w.status === "Running" || w.status === "ManifestReady") ? "ok" : (w.status === "Failed" ? "bad" : "warn");
            const pf = w.kubectl_port_forward || w.proxy_path || "-";
            return `<tr>
              <td><strong>${esc(w.name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(w.id)} · ${esc(w.cluster_id)}</div></td>
              <td><span class="badge">${esc(w.ide || w.preset)}</span></td>
              <td class="mono" style="font-size:11.5px;">${esc(w.gpus)} GPU (${esc(w.gpu_allocation_mode)}) ${w.pvc_name ? `· PVC ${esc(w.pvc_name)}` : ""}</td>
              <td><span class="pill ${stCls}">${esc(w.status)}</span></td>
              <td class="mono" style="font-size:11px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${esc(pf)}">${esc(pf)}</td>
              <td style="white-space:nowrap;">
                ${w.status !== "Terminated" ? `<button type="button" style="padding:3px 8px;font-size:11px;" onclick="openLiveWorkspaceIde('${esc(w.id)}')">Open IDE ↗</button>` : ""}
                <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="navigator.clipboard?.writeText('${esc(pf)}');showToast('Copied connect command','ok')">Copy Cmd</button>
                ${w.status !== "Terminated" ? `<button type="button" class="danger" style="padding:3px 8px;font-size:11px;" onclick="terminateLiveWorkspace('${esc(w.id)}')">Terminate</button>` : ""}
              </td>
            </tr>`;
          }).join("")
        : '<tr><td colspan="6" style="color:var(--muted);">No live workspaces launched yet. Choose JupyterLab, VS Code Web, or TensorBoard above.</td></tr>';
    }
  } catch (err) {
    if (!silent) showToast(`Workspaces load failed: ${err.message}`, "bad");
  }
}

async function launchLiveWorkspace(dryRun) {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  const btn = dryRun ? $("previewLiveWsBtn") : $("launchLiveWsBtn");
  await withBusyButton(btn, dryRun ? "Generating…" : "Launching…", async () => {
    const payload = {
      name: ($("wsNameInput")?.value || "").trim() || undefined,
      ide: $("wsIde")?.value || "jupyterlab",
      gpus: Math.max(0, Number($("wsGpus")?.value ?? 1)),
      idle_timeout_min: Math.max(5, Number($("wsIdle")?.value || 30)),
      cluster_id: ($("wsTargetCluster")?.value || $("globalClusterSelect")?.value || "").trim() || undefined,
      volume_name: ($("wsVolumeSelect")?.value || "").trim() || undefined,
      git_repo: ($("wsGitRepo")?.value || "").trim() || undefined,
      grant_code: ($("wsGrantCode")?.value || "").trim() || undefined,
      mount_shared_cache: Boolean($("wsSharedCache")?.checked ?? true),
      dry_run: Boolean(dryRun),
    };
    try {
      const res = await apiReq("POST", "/api/v1/workspaces/live", tok, payload);
      if ($("wsActionMsg")) $("wsActionMsg").textContent = `${res.name} (${res.status}) · Mode: ${res.gpu_allocation_mode} · ${res.kubectl_port_forward || res.proxy_path}`;
      if ($("liveWsManifestBox") && $("liveWsManifestLog") && res.manifests) {
        $("liveWsManifestBox").style.display = "";
        $("liveWsManifestBox").open = Boolean(dryRun);
        $("liveWsManifestLog").textContent = JSON.stringify(res.manifests, null, 2);
      }
      showToast(dryRun ? `Manifest ready for ${res.name} (${res.gpu_allocation_mode})` : `Launched ${res.name} (${res.status})`, "ok");
      await loadLiveWorkspaces(true);
    } catch (err) {
      showToast(`Workspace launch failed: ${err.message}`, "bad");
    }
  });
}

async function terminateLiveWorkspace(wsId) {
  const tok = getToken();
  if (!tok) return;
  try {
    await apiReq("DELETE", `/api/v1/workspaces/live/${encodeURIComponent(wsId)}?delete_k8s=true`, tok);
    showToast(`Terminated workspace ${wsId}`, "ok");
    await loadLiveWorkspaces(true);
  } catch (err) {
    showToast(`Terminate failed: ${err.message}`, "bad");
  }
}

$("launchLiveWsBtn")?.addEventListener("click", () => launchLiveWorkspace(false));
$("previewLiveWsBtn")?.addEventListener("click", () => launchLiveWorkspace(true));
$("refreshLiveWsBtn")?.addEventListener("click", () => loadLiveWorkspaces(false));

// --- Pre-Submit Cost & Wait-Time Preview (v4.33.0) ---
let costPreviewTimer = null;
function refreshSchedulerCostPreview() {
  clearTimeout(costPreviewTimer);
  costPreviewTimer = setTimeout(async () => {
    const tok = getToken();
    const box = $("schedCostPreview");
    if (!tok || !box) return;
    const gpus = Math.max(0, Number($("schedJobGpus")?.value ?? 1));
    const prio = $("schedJobPriority")?.value || "normal";
    const sku = gpus === 0 ? "CPU-ONLY" : ($("calSku")?.value || $("v3Sku")?.value || "NVIDIA-H100-80GB");
    const cid = ($("schedJobCluster")?.value || $("globalClusterSelect")?.value || "").trim();
    try {
      const qs = new URLSearchParams({ gpus: String(gpus), gpu_sku: sku, estimated_minutes: "60", priority_tier: prio });
      if (cid) qs.set("cluster_id", cid);
      const est = await apiReq("GET", `/api/v1/scheduler/estimate-cost?${qs.toString()}`, tok);
      if ($("schedEstCostVal")) {
        $("schedEstCostVal").textContent = `${Number(est.estimated_microcredits || 0).toLocaleString()} µC / 1h (${est.gpus} × ${est.gpu_sku})`;
      }
      if ($("schedEstMeta")) {
        const bTxt = est.monthly_budget_microcredits > 0 ? `${est.budget_impact_pct}% of budget` : "Unrestricted budget";
        const wTxt = `Est. wait: ${est.estimated_wait || "Immediate"}`;
        $("schedEstMeta").textContent = `${bTxt} · ${wTxt}${est.would_exceed_budget ? " · EXCEEDS MONTHLY BUDGET" : ""}`;
      }
      box.className = `cost-preview-strip ${est.would_exceed_budget ? "bad" : (est.budget_impact_pct >= 50 ? "warn" : "")}`;
    } catch (_e) { /* silent */ }
  }, 180);
}
["schedJobGpus", "schedJobPriority", "schedJobCluster", "calSku"].forEach((id) => {
  $(id)?.addEventListener("change", refreshSchedulerCostPreview);
  $(id)?.addEventListener("input", refreshSchedulerCostPreview);
});

// ==================== v4.34.0 NODE TAGS & EQUIPMENT USAGE LOGS (i-Tube & Custom Templates) ====================
let equipState = { templates: [], nodeGov: [], logs: [], scope: "me" };

function renderEquipLogDynamicForm(tplId) {
  const box = $("elDynamicFields");
  if (!box) return;
  const tpl = equipState.templates.find((t) => t.id === tplId) || equipState.templates[0];
  if (!tpl) { box.innerHTML = ""; return; }
  const fields = (tpl.fields || []).filter((f) => f.stage !== "auto_node");
  box.innerHTML = fields.map((f) => {
    const reqMark = f.required ? " *" : "";
    const fullRow = f.type === "textarea" ? "grid-column:1 / -1;" : "";
    let ctrl = "";
    if (f.type === "select" && (f.options || []).length) {
      ctrl = `<select data-elfield="${esc(f.key)}"><option value="">-- Select --</option>`
        + f.options.map((o) => `<option value="${esc(o)}" ${o === f.default ? "selected" : ""}>${esc(o)}</option>`).join("")
        + "</select>";
    } else if (f.type === "textarea") {
      ctrl = `<textarea data-elfield="${esc(f.key)}" rows="3" placeholder="${esc(f.placeholder || "")}">${esc(f.placeholder || "")}</textarea>`;
    } else {
      const itype = f.type === "date" ? "date" : (f.type === "number" ? "number" : "text");
      const defVal = f.default !== undefined ? String(f.default) : (f.key === "start_date" || f.key === "end_date" ? new Date().toISOString().slice(0, 10) : "");
      ctrl = `<input data-elfield="${esc(f.key)}" type="${itype}" value="${esc(defVal)}" placeholder="${esc(f.hint || "")}" />`;
    }
    return `<div class="field" style="${fullRow}margin-bottom:0;"><label>${esc(f.label || f.key)}${reqMark}</label>${ctrl}</div>`;
  }).join("");
}

function openNodeGovModal(cid, nodeName, existingRec) {
  const sel = $("ngTemplateSelect");
  if (sel) {
    sel.innerHTML = equipState.templates.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("");
  }
  const activeCid = cid || ($("globalClusterSelect")?.value || "in-cluster-local");
  if ($("ngClusterId")) $("ngClusterId").value = activeCid;
  if ($("ngNodeName")) $("ngNodeName").value = nodeName || "";
  if ($("ngTagsInput")) $("ngTagsInput").value = ((existingRec && existingRec.tags) || []).join(", ");
  if ($("ngEquipName")) $("ngEquipName").value = (existingRec && existingRec.equipment_name) || nodeName || "";
  if ($("ngEquipNumber")) $("ngEquipNumber").value = (existingRec && existingRec.equipment_number) || "";
  if ($("ngEquipType")) $("ngEquipType").value = (existingRec && existingRec.equipment_type) || "주장비";
  if ($("ngRequireLogChk")) $("ngRequireLogChk").checked = Boolean(existingRec && existingRec.require_equipment_log);
  if ($("ngSyncK8sChk")) $("ngSyncK8sChk").checked = false;
  if (sel && existingRec && existingRec.log_template_id) sel.value = existingRec.log_template_id;
  $("nodeGovModal")?.classList.add("open");
}

async function finalizeEquipmentLog(logId) {
  const tok = getToken();
  if (!tok) return;
  try {
    await apiReq("POST", `/api/v1/equipment-logs/${encodeURIComponent(logId)}/finalize`, tok, {});
    showToast(`Equipment log ${logId} finalized with end date & usage hours!`, "ok");
    await loadEquipmentLogsPage(true);
  } catch (err) {
    showToast(`Finalize failed: ${err.message}`, "bad");
  }
}

async function loadEquipmentLogsPage(silent = true) {
  const tok = getToken();
  if (!tok) return;
  try {
    if (!lastTopologyData) {
      await refreshClusterTopology(true).catch(() => {});
    }
    const cid = ($("globalClusterSelect")?.value || "").trim();
    const tplFilter = ($("equipLogTemplateFilter")?.value || "").trim();
    const [tplRes, nodeRes, logRes] = await Promise.all([
      apiReq("GET", "/api/v1/equipment-logs/templates", tok),
      apiReq("GET", `/api/v1/nodes/tags${cid ? `?cluster_id=${encodeURIComponent(cid)}` : ""}`, tok),
      apiReq("GET", `/api/v1/equipment-logs?scope=${encodeURIComponent(equipState.scope)}${tplFilter ? `&template_id=${encodeURIComponent(tplFilter)}` : ""}`, tok),
    ]);
    loadEquipmentDefaults(true);
    loadResearchGrants(true);
    equipState.templates = tplRes.items || [];
    equipState.nodeGov = nodeRes.items || [];
    equipState.logs = logRes.items || [];

    if ($("elogScopeAllBtn")) $("elogScopeAllBtn").style.display = logRes.is_admin ? "" : "none";
    const tfSel = $("equipLogTemplateFilter");
    if (tfSel) {
      const prev = tfSel.value;
      tfSel.innerHTML = '<option value="">All Templates</option>'
        + equipState.templates.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("");
      if (prev) tfSel.value = prev;
    }

    // Merge live discovered topology nodes with persisted node governance records
    const mergedNodesMap = new Map();
    for (const r of equipState.nodeGov) {
      mergedNodesMap.set(`${r.cluster_id}::${r.node_name}`, r);
    }
    const topoNodes = (lastTopologyData && lastTopologyData.nodes) || [];
    const activeCid = cid || "in-cluster-local";
    for (const tn of topoNodes) {
      const nn = String(tn.node || tn.name || "");
      if (nn && !mergedNodesMap.has(`${activeCid}::${nn}`)) {
        mergedNodesMap.set(`${activeCid}::${nn}`, {
          cluster_id: activeCid,
          node_name: nn,
          tags: [],
          equipment_name: nn,
          equipment_number: "",
          equipment_type: "주장비",
          require_equipment_log: false,
          log_template_id: null,
        });
      }
    }
    const mergedNodes = [...mergedNodesMap.values()];
    if ($("nodeGovCount")) $("nodeGovCount").textContent = `${mergedNodes.length} node(s)`;
    const dTags = nodeRes.distinct_tags || [];
    if ($("distinctTagsBar")) {
      $("distinctTagsBar").innerHTML = dTags.length
        ? `<span style="font-size:11.5px;color:var(--muted);margin-right:4px;">Active Tags:</span>`
          + dTags.map((tg) => `<span class="sku-chip">#${esc(tg)}</span>`).join("")
        : '<span style="font-size:11.5px;color:var(--muted);">No custom node tags assigned yet — admins can tag nodes (e.g. benchmark, itube-tracked) to pin experiments.</span>';
    }
    const ngBody = $("nodeGovBody");
    if (ngBody) {
      ngBody.innerHTML = mergedNodes.length
        ? mergedNodes.map((n) => {
            const tagsHtml = (n.tags || []).length
              ? n.tags.map((t) => `<span class="sku-chip">#${esc(t)}</span>`).join(" ")
              : '<span style="color:var(--muted);font-size:11.5px;">No tags</span>';
            const polHtml = n.require_equipment_log
              ? `<span class="pill warn">Required · ${esc(n.log_template_id || "tpl-itube-v1")}</span>`
              : '<span class="pill">Optional</span>';
            const cfgBtn = currentUserIsAdmin
              ? `<button type="button" class="secondary" style="padding:3px 9px;font-size:11px;" data-cfg-node="${esc(n.cluster_id)}::${esc(n.node_name)}">Configure</button>`
              : "-";
            return `<tr>
              <td><strong>${esc(n.node_name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(n.cluster_id)}</div></td>
              <td>${tagsHtml}</td>
              <td class="mono" style="font-size:11.5px;">${esc(n.equipment_name || n.node_name)}${n.equipment_number ? ` · ${esc(n.equipment_number)}` : ""} <span class="badge" style="font-size:10px;">${esc(n.equipment_type || "주장비")}</span></td>
              <td>${polHtml}</td>
              <td data-admin-only="1" style="${currentUserIsAdmin ? "" : "display:none;"}">${cfgBtn}</td>
            </tr>`;
          }).join("")
        : '<tr><td colspan="5" style="color:var(--muted);">No nodes registered yet. Click "+ Configure Node Tag / Policy" to tag a node.</td></tr>';
      ngBody.querySelectorAll("button[data-cfg-node]").forEach((b) => {
        b.addEventListener("click", () => {
          const [c, nn] = (b.getAttribute("data-cfg-node") || "").split("::");
          const rec = mergedNodesMap.get(`${c}::${nn}`);
          openNodeGovModal(c, nn, rec);
        });
      });
    }

    // Render Equipment Logs Table
    const elBody = $("equipLogsBody");
    if (elBody) {
      elBody.innerHTML = equipState.logs.length
        ? equipState.logs.map((r) => {
            const v = r.values || {};
            const stCls = r.status === "Completed" ? "ok" : "warn";
            const refTxt = r.job_id || r.allocation_id || r.workspace_id || "manual";
            return `<tr>
              <td class="mono" style="font-size:11.5px;">${esc(v.start_date || "-")} → ${esc(v.end_date || "InProgress")}<div style="color:var(--muted);">${v.usage_hours != null ? `${esc(v.usage_hours)} h` : "running…"}</div></td>
              <td><strong>${esc(v.equipment_name || r.node_name || "-")}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(r.node_name || r.cluster_id)} · ${esc(r.owner)}</div></td>
              <td><span class="badge">${esc(v.usage_purpose || "-")}</span> <span class="mono" style="font-size:11px;color:var(--muted);">${esc(v.usage_type || "")}</span></td>
              <td style="max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${esc(v.detail_content || "")}">${esc(v.detail_content || "-")}</td>
              <td class="mono" style="font-size:11px;color:var(--muted);">${esc(refTxt)}</td>
              <td><span class="pill ${stCls}">${esc(r.status)}</span></td>
              <td>${r.status === "InProgress" ? `<button type="button" class="okbtn" style="padding:3px 9px;font-size:11px;" onclick="finalizeEquipmentLog('${esc(r.id)}')">Finalize</button>` : `<span class="mono" style="font-size:11px;color:var(--muted);">${esc(r.template_id)}</span>`}</td>
            </tr>`;
          }).join("")
        : '<tr><td colspan="7" style="color:var(--muted);">No equipment usage logs recorded yet. Click "+ Write Equipment Log" or submit a job on a tracked node.</td></tr>';
    }

    // Render Templates Gallery
    if ($("equipTemplatesCount")) $("equipTemplatesCount").textContent = `${equipState.templates.length} templates`;
    if ($("equipTemplatesGrid")) {
      $("equipTemplatesGrid").innerHTML = equipState.templates.map((t) => `
        <div class="fleet-card">
          <div class="fleet-card-head">
            <div class="fleet-card-title">${esc(t.name)}</div>
            <span class="badge">${t.builtin ? "Built-in" : "Custom"}</span>
          </div>
          <div style="font-size:12px;color:var(--muted);">${esc(t.description || "")}</div>
          <div class="fleet-card-foot">
            <span class="mono">${esc(t.id)} · ${(t.fields || []).length} fields</span>
            <button type="button" class="secondary" style="padding:3px 9px;font-size:11px;" onclick="openEquipLogModal('${esc(t.id)}')">Use Template</button>
          </div>
        </div>
      `).join("");
    }
  } catch (err) {
    if (!silent) showToast(`Equipment logs load error: ${err.message}`, "bad");
  }
}

function openEquipLogModal(presetTplId) {
  const sel = $("elTemplateSelect");
  if (sel) {
    sel.innerHTML = equipState.templates.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("");
    if (presetTplId) sel.value = presetTplId;
  }
  renderEquipLogDynamicForm(sel ? sel.value : "tpl-itube-v1");
  $("equipLogModal")?.classList.add("open");
}

$("refreshEquipPageBtn")?.addEventListener("click", () => loadEquipmentLogsPage(false));
$("openAddNodeGovBtn")?.addEventListener("click", () => openNodeGovModal("", "", null));
$("openNewEquipLogBtn")?.addEventListener("click", () => openEquipLogModal("tpl-itube-v1"));
$("elTemplateSelect")?.addEventListener("change", () => renderEquipLogDynamicForm($("elTemplateSelect").value));
$("equipLogTemplateFilter")?.addEventListener("change", () => loadEquipmentLogsPage(true));
document.querySelectorAll("#equipLogScopeGroup .or-pill-btn").forEach((b) => b.addEventListener("click", () => {
  equipState.scope = b.getAttribute("data-elog-scope") || "me";
  document.querySelectorAll("#equipLogScopeGroup .or-pill-btn").forEach((x) => x.classList.toggle("active", x === b));
  loadEquipmentLogsPage(false);
}));
["closeNodeGovModalBtn", "cancelNodeGovModalBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("nodeGovModal")?.classList.remove("open")));
["closeEquipLogModalBtn", "cancelEquipLogModalBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("equipLogModal")?.classList.remove("open")));

$("saveNodeGovBtn")?.addEventListener("click", async () => {
  const cid = ($("ngClusterId")?.value || "").trim() || "in-cluster-local";
  const nn = ($("ngNodeName")?.value || "").trim();
  if (!nn) { showToast("Node Name is required", "warn"); return; }
  await withBusyButton($("saveNodeGovBtn"), "Saving…", async () => {
    try {
      await apiReq("PUT", `/api/v1/clusters/${encodeURIComponent(cid)}/nodes/${encodeURIComponent(nn)}/governance`, getToken(), {
        tags: ($("ngTagsInput")?.value || "").split(",").map((s) => s.trim()).filter(Boolean),
        equipment_name: ($("ngEquipName")?.value || "").trim(),
        equipment_number: ($("ngEquipNumber")?.value || "").trim(),
        equipment_type: $("ngEquipType")?.value || "주장비",
        require_equipment_log: Boolean($("ngRequireLogChk")?.checked),
        log_template_id: $("ngTemplateSelect")?.value || "tpl-itube-v1",
        sync_k8s_labels: Boolean($("ngSyncK8sChk")?.checked),
      });
      $("nodeGovModal")?.classList.remove("open");
      showToast(`Saved node tags & equipment log policy for ${nn}`, "ok");
      await loadEquipmentLogsPage(true);
    } catch (err) {
      showToast(`Save failed: ${err.message}`, "bad");
    }
  });
});

$("submitEquipLogBtn")?.addEventListener("click", async () => {
  const tplId = $("elTemplateSelect")?.value || "tpl-itube-v1";
  const vals = {};
  document.querySelectorAll("#elDynamicFields [data-elfield]").forEach((el) => {
    const k = el.getAttribute("data-elfield");
    if (k && el.value !== "") vals[k] = el.value;
  });
  await withBusyButton($("submitEquipLogBtn"), "Submitting…", async () => {
    try {
      await apiReq("POST", "/api/v1/equipment-logs", getToken(), {
        template_id: tplId,
        cluster_id: ($("globalClusterSelect")?.value || "in-cluster-local"),
        node_name: ($("elNodeInput")?.value || "").trim(),
        status: $("elStatusSelect")?.value || "Completed",
        values: vals,
      });
      $("equipLogModal")?.classList.remove("open");
      showToast("Equipment usage log submitted!", "ok");
      await loadEquipmentLogsPage(true);
    } catch (err) {
      showToast(`Validation error: ${err.message}`, "bad");
    }
  });
});

async function downloadEquipmentLogsExport(fmt) {
  const tok = getToken();
  if (!tok) return;
  const tplId = ($("equipLogTemplateFilter")?.value || "tpl-itube-v1").trim() || "tpl-itube-v1";
  try {
    const res = await fetch(`/api/v1/equipment-logs/export?template_id=${encodeURIComponent(tplId)}&fmt=${encodeURIComponent(fmt)}&scope=${encodeURIComponent(equipState.scope)}`, {
      headers: { Authorization: "Bearer " + tok },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `itube-equipment-logs-${tplId}.${fmt}`;
    a.click();
    showToast(`Downloaded ${fmt.toUpperCase()} equipment logs!`, "ok");
  } catch (err) {
    showToast(`Export failed: ${err.message}`, "bad");
  }
}
$("exportItubeXlsxBtn")?.addEventListener("click", () => downloadEquipmentLogsExport("xlsx"));
$("exportItubeCsvBtn")?.addEventListener("click", () => downloadEquipmentLogsExport("csv"));

// ==================== v4.35.0 ADOPTION & ADMIN OPS STABILITY SUITE ====================

// 1) 1-Click Browser Open for Live Workspaces (Zero-kubectl + HttpOnly Cookie + WebSocket Tunnel Ready)
async function openLiveWorkspaceIde(wsId) {
  const tok = getToken();
  if (!tok) { openLoginModal(); return; }
  try {
    await fetch(`/api/v1/workspaces/live/${encodeURIComponent(wsId)}/session-cookie`, {
      method: "POST",
      headers: { Authorization: "Bearer " + tok },
      credentials: "same-origin",
    });
    const win = window.open(`/api/v1/workspaces/live/${encodeURIComponent(wsId)}/open/`, "_blank");
    if (!win) {
      showToast("Popup blocked — allow popups for 1-click IDE open", "warn");
    }
  } catch (err) {
    showToast(`Open IDE failed: ${err.message}`, "bad");
  }
}

// 2) Multi-Run Experiment Loss Curve Comparison
async function compareSelectedActivityRuns() {
  const tok = getToken();
  if (!tok) return;
  const checked = [...document.querySelectorAll(".act-cmp-chk:checked")].map((el) => el.getAttribute("data-cmp-job")).filter(Boolean);
  if (checked.length < 2) {
    showToast("Select at least 2 jobs using the checkboxes to compare runs.", "warn");
    return;
  }
  const metric = $("actCompareMetric")?.value || "loss";
  try {
    const res = await apiReq("POST", "/api/v1/scheduler/metrics/compare", tok, { job_ids: checked.slice(0, 8), metric });
    const panel = $("actComparePanel");
    if (panel) panel.style.display = "";
    const series = res.series || [];
    if ($("actCompareBadge")) $("actCompareBadge").textContent = `${series.length} runs · ${metric}`;
    const palette = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#06b6d4", "#a855f7", "#ef4444", "#84cc16"];
    if ($("actCompareLegend")) {
      $("actCompareLegend").innerHTML = series.map((s, idx) => {
        const col = palette[idx % palette.length];
        const latest = s.latest != null ? Number(s.latest).toFixed(4) : "no pts";
        return `<span style="display:inline-flex;align-items:center;gap:5px;"><span style="width:9px;height:9px;border-radius:50%;background:${col};display:inline-block;"></span><span class="mono">${esc(s.job_id.slice(0, 14))}</span><strong>${esc(latest)}</strong></span>`;
      }).join("");
    }
    const svg = $("actCompareChartSvg");
    if (!svg) return;
    const allPts = series.flatMap((s) => (s.points || []).filter((p) => p.value != null));
    if (!allPts.length) {
      svg.innerHTML = '<text x="340" y="95" text-anchor="middle" fill="#71717a" font-size="12">No metric points logged for selected runs yet. Click "Plot Sample Curve" or ingest training logs first.</text>';
      return;
    }
    const minStep = Math.min(...allPts.map((p) => Number(p.step || 0)));
    const maxStep = Math.max(minStep + 1, ...allPts.map((p) => Number(p.step || 0)));
    const minVal = Math.min(...allPts.map((p) => Number(p.value)));
    const maxVal = Math.max(minVal + 0.001, ...allPts.map((p) => Number(p.value)));
    const padL = 44, padR = 16, padT = 14, padB = 26, W = 680, H = 185;
    const sx = (st) => padL + ((Number(st) - minStep) / (maxStep - minStep)) * (W - padL - padR);
    const sy = (v) => H - padB - ((Number(v) - minVal) / (maxVal - minVal)) * (H - padT - padB);
    let out = "";
    for (let g = 0; g <= 3; g++) {
      const y = padT + (g / 3) * (H - padT - padB);
      const val = maxVal - (g / 3) * (maxVal - minVal);
      out += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="rgba(148,163,184,0.18)" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 6}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="#71717a" font-size="10">${val.toFixed(2)}</text>`;
    }
    series.forEach((s, idx) => {
      const col = palette[idx % palette.length];
      const pts = (s.points || []).filter((p) => p.value != null);
      if (!pts.length) return;
      const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.step).toFixed(1)},${sy(p.value).toFixed(1)}`).join(" ");
      out += `<path d="${d}" fill="none" stroke="${col}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />`;
      const last = pts[pts.length - 1];
      out += `<circle cx="${sx(last.step).toFixed(1)}" cy="${sy(last.value).toFixed(1)}" r="3.5" fill="${col}" />`;
    });
    out += `<text x="${padL}" y="${H - 6}" fill="#71717a" font-size="10">Step ${minStep}</text>`;
    out += `<text x="${W - padR}" y="${H - 6}" text-anchor="end" fill="#71717a" font-size="10">Step ${maxStep}</text>`;
    svg.innerHTML = out;
  } catch (err) {
    showToast(`Comparison failed: ${err.message}`, "bad");
  }
}
$("actCompareSelectedBtn")?.addEventListener("click", compareSelectedActivityRuns);

// 3) Zero-SSH Managed Volume File Browser
async function loadVolumeFiles(volId) {
  const tok = getToken();
  if (!tok || !volId) return;
  try {
    const res = await apiReq("GET", `/api/v1/volumes/${encodeURIComponent(volId)}/files`, tok);
    const files = res.files || [];
    const tb = $("volFilesTableBody");
    if (!tb) return;
    tb.innerHTML = files.length
      ? files.map((f) => `<tr>
          <td class="mono" style="font-size:12px;"><strong>${esc(f.path)}</strong></td>
          <td class="mono" style="font-size:11.5px;">${esc(f.size_bytes)} B</td>
          <td class="mono" style="font-size:11px;color:var(--muted);">${esc(String(f.updated_at || "").slice(0, 19).replace("T", " "))}</td>
          <td style="white-space:nowrap;">
            <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="viewVolumeFile('${esc(volId)}','${esc(f.path)}')">Open</button>
            <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" onclick="deleteVolumeFile('${esc(volId)}','${esc(f.path)}')">Delete</button>
          </td>
        </tr>`).join("")
      : '<tr><td colspan="4" style="color:var(--muted);">No files uploaded to this volume yet.</td></tr>';
  } catch (err) {
    showToast(`Load volume files failed: ${err.message}`, "bad");
  }
}

function openVolumeFilesModal(volId, volName) {
  if ($("volFilesCurrentId")) $("volFilesCurrentId").value = volId;
  if ($("volFilesModalTitle")) $("volFilesModalTitle").textContent = `Volume Files — ${volName || volId}`;
  if ($("volFilePathInput")) $("volFilePathInput").value = "";
  if ($("volFileContentInput")) $("volFileContentInput").value = "";
  $("volFilesModal")?.classList.add("open");
  loadVolumeFiles(volId);
}

async function viewVolumeFile(volId, relPath) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("GET", `/api/v1/volumes/${encodeURIComponent(volId)}/files?path=${encodeURIComponent(relPath)}`, tok);
    if ($("volFilePathInput")) $("volFilePathInput").value = res.path || relPath;
    if ($("volFileContentInput")) $("volFileContentInput").value = res.content_text ?? "";
    showToast(`Loaded ${relPath} (${res.size_bytes} B)`, "ok");
  } catch (err) {
    showToast(`Read file failed: ${err.message}`, "bad");
  }
}

async function deleteVolumeFile(volId, relPath) {
  const tok = getToken();
  if (!tok) return;
  try {
    await apiReq("DELETE", `/api/v1/volumes/${encodeURIComponent(volId)}/files?path=${encodeURIComponent(relPath)}`, tok);
    showToast(`Deleted ${relPath}`, "ok");
    await loadVolumeFiles(volId);
  } catch (err) {
    showToast(`Delete failed: ${err.message}`, "bad");
  }
}

$("closeVolFilesModalBtn")?.addEventListener("click", () => $("volFilesModal")?.classList.remove("open"));
$("uploadVolFileBtn")?.addEventListener("click", async () => {
  const volId = ($("volFilesCurrentId")?.value || "").trim();
  const relPath = ($("volFilePathInput")?.value || "").trim();
  const content = $("volFileContentInput")?.value || "";
  if (!volId || !relPath) { showToast("Enter a relative file path (e.g. train.py)", "warn"); return; }
  await withBusyButton($("uploadVolFileBtn"), "Saving…", async () => {
    try {
      await apiReq("POST", `/api/v1/volumes/${encodeURIComponent(volId)}/files`, getToken(), { path: relPath, content });
      showToast(`Saved ${relPath} to volume`, "ok");
      await loadVolumeFiles(volId);
    } catch (err) {
      showToast(`Upload failed: ${err.message}`, "bad");
    }
  });
});

// 4) Equipment Log Default Profile & Research Grants (과제)
async function loadEquipmentDefaults(silent = true) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("GET", "/api/v1/equipment-logs/defaults", tok);
    const vals = res.values || {};
    if ($("eqDefUserName") && vals.user_name) $("eqDefUserName").value = vals.user_name;
    if ($("eqDefUsagePurpose") && vals.usage_purpose) $("eqDefUsagePurpose").value = vals.usage_purpose;
    if ($("eqDefUsageType") && vals.usage_type) $("eqDefUsageType").value = vals.usage_type;
    if ($("eqDefDisclosure") && vals.disclosure) $("eqDefDisclosure").value = vals.disclosure;
    if ($("eqDefGrantCode") && (res.grant_code || res.default_grant_code)) $("eqDefGrantCode").value = res.grant_code || res.default_grant_code;
  } catch (err) {
    if (!silent) showToast(`Defaults load failed: ${err.message}`, "bad");
  }
}

$("saveEquipDefaultsBtn")?.addEventListener("click", async () => {
  const tok = getToken();
  if (!tok) return;
  await withBusyButton($("saveEquipDefaultsBtn"), "Saving…", async () => {
    try {
      await apiReq("PUT", "/api/v1/equipment-logs/defaults", tok, {
        grant_code: ($("eqDefGrantCode")?.value || "").trim(),
        values: {
          user_name: ($("eqDefUserName")?.value || "").trim(),
          usage_purpose: $("eqDefUsagePurpose")?.value || "시험",
          usage_type: $("eqDefUsageType")?.value || "내부",
          disclosure: $("eqDefDisclosure")?.value || "Y",
        },
      });
      showToast("Saved Equipment Log Default Profile — future jobs will auto-fill!", "ok");
    } catch (err) {
      showToast(`Save defaults failed: ${err.message}`, "bad");
    }
  });
});

async function loadResearchGrants(silent = true) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("GET", "/api/v1/grants", tok);
    const grants = res.grants || [];
    if ($("grantsCount")) $("grantsCount").textContent = `${grants.length} grant(s)`;
    const tb = $("grantsBody");
    if (!tb) return;
    tb.innerHTML = grants.length
      ? grants.map((g) => `<tr>
          <td><strong>${esc(g.grant_code)}</strong><div style="font-size:11.5px;color:var(--muted);">${esc(g.title)}</div></td>
          <td class="mono" style="font-size:11.5px;">${esc(g.funding_agency || "IITP")} · ${esc(g.pi_name || "-")}</td>
          <td class="mono" style="font-size:11.5px;">${Number(g.budget_microcredits || 0).toLocaleString()} uC · ${esc(g.gpu_hours_quota || 0)} GPU-h</td>
          <td class="mono" style="font-size:11px;color:var(--muted);">${esc(g.start_date || "-")} ~ ${esc(g.end_date || "-")}</td>
          <td style="white-space:nowrap;">
            <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="downloadGrantReport('${esc(g.grant_code)}','xlsx')">Report .xlsx</button>
            <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" onclick="downloadGrantReport('${esc(g.grant_code)}','csv')">CSV</button>
          </td>
        </tr>`).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">No research grants registered yet. Click "+ Register Grant" to track GPU-hrs and compliance logs per project.</td></tr>';
  } catch (err) {
    if (!silent) showToast(`Load grants failed: ${err.message}`, "bad");
  }
}

async function downloadGrantReport(grantCode, fmt) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await fetch(`/api/v1/grants/${encodeURIComponent(grantCode)}/report?fmt=${encodeURIComponent(fmt)}`, {
      headers: { Authorization: "Bearer " + tok },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `grant_${grantCode}_report.${fmt}`;
    a.click();
    showToast(`Downloaded ${grantCode} ${fmt.toUpperCase()} report!`, "ok");
  } catch (err) {
    showToast(`Grant report failed: ${err.message}`, "bad");
  }
}

$("openNewGrantModalBtn")?.addEventListener("click", () => $("grantModal")?.classList.add("open"));
["closeGrantModalBtn", "cancelGrantModalBtn"].forEach((id) => $(id)?.addEventListener("click", () => $("grantModal")?.classList.remove("open")));
$("saveGrantModalBtn")?.addEventListener("click", async () => {
  const code = ($("grCodeInput")?.value || "").trim();
  const title = ($("grTitleInput")?.value || "").trim();
  if (!code || !title) { showToast("Grant Code and Title are required", "warn"); return; }
  await withBusyButton($("saveGrantModalBtn"), "Saving…", async () => {
    try {
      await apiReq("POST", "/api/v1/grants", getToken(), {
        grant_code: code,
        title,
        funding_agency: ($("grAgencyInput")?.value || "IITP").trim(),
        pi_name: ($("grPiInput")?.value || "").trim(),
        gpu_hours_quota: Number($("grGpuQuotaInput")?.value || 0),
        budget_microcredits: Number($("grBudgetInput")?.value || 0),
        start_date: ($("grStartInput")?.value || "").trim(),
        end_date: ($("grEndInput")?.value || "").trim(),
      });
      $("grantModal")?.classList.remove("open");
      showToast(`Registered grant ${code}`, "ok");
      await loadResearchGrants(true);
    } catch (err) {
      showToast(`Save grant failed: ${err.message}`, "bad");
    }
  });
});

// 5) Admin Operational Stability Suite (Inbox, Node Maintenance, Cert Expiry, 2-Stage Zombie Reaper)
async function loadAdminInbox(silent = true) {
  const tok = getToken();
  if (!tok || !currentUserIsAdmin) return;
  try {
    const res = await apiReq("GET", "/api/v1/admin/inbox", tok);
    const items = res.items || [];
    const total = (res.counts && res.counts.total) ?? items.length;
    if ($("adminInboxBadge")) $("adminInboxBadge").textContent = `${total} pending`;
    const tb = $("adminInboxBody");
    if (!tb) return;
    tb.innerHTML = items.length
      ? items.map((it) => `<tr>
          <td><span class="badge">${esc(String(it.kind || "").toUpperCase())}</span></td>
          <td><strong>${esc(it.title)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(it.item_id)}</div></td>
          <td class="mono" style="font-size:11.5px;">${esc(it.requester)}</td>
          <td style="font-size:12px;color:var(--muted);">${esc(it.summary)}</td>
          <td class="mono" style="font-size:11px;color:var(--muted);">${esc(String(it.created_at || "").slice(0, 19).replace("T", " "))}</td>
          <td style="white-space:nowrap;">
            <button type="button" class="okbtn" style="padding:3px 8px;font-size:11px;" onclick="decideAdminInboxItem('${esc(it.kind)}','${esc(it.item_id)}','approve')">Approve</button>
            <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" onclick="decideAdminInboxItem('${esc(it.kind)}','${esc(it.item_id)}','reject')">Reject</button>
          </td>
        </tr>`).join("")
      : '<tr><td colspan="6" style="color:var(--muted);">No pending approvals — inbox clear.</td></tr>';
  } catch (err) {
    if (!silent) showToast(`Inbox load failed: ${err.message}`, "bad");
  }
}

async function decideAdminInboxItem(kind, itemId, decision) {
  const tok = getToken();
  if (!tok) return;
  try {
    await apiReq("POST", `/api/v1/admin/inbox/${encodeURIComponent(kind)}/${encodeURIComponent(itemId)}/decide`, tok, { decision, force_admin: true });
    showToast(`${decision === "approve" ? "Approved" : "Rejected"} ${kind} ${itemId}`, "ok");
    await loadAdminInbox(true);
  } catch (err) {
    showToast(`Decision failed: ${err.message}`, "bad");
  }
}

async function loadNodeMaintenance(silent = true) {
  const tok = getToken();
  if (!tok || !currentUserIsAdmin) return;
  try {
    const cid = ($("maintClusterInput")?.value || $("globalClusterSelect")?.value || "in-cluster-local").trim();
    const res = await apiReq("GET", `/api/v1/clusters/${encodeURIComponent(cid)}/nodes/maintenance`, tok);
    const nodes = res.nodes || [];
    const tb = $("nodeMaintBody");
    if (!tb) return;
    tb.innerHTML = nodes.length
      ? nodes.map((n) => {
          const cls = n.cordoned ? "warn" : "ok";
          return `<tr>
            <td><strong>${esc(n.node_name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${esc(n.cluster_id)}</div></td>
            <td><span class="pill ${cls}">${esc(n.status)}</span></td>
            <td class="mono" style="font-size:11px;">${esc(n.k8s_sync || "-")}</td>
            <td class="mono" style="font-size:11px;">${(n.evacuated_job_ids || []).length} job(s)</td>
            <td style="font-size:11.5px;color:var(--muted);">${esc(n.reason || "-")} · ${esc(String(n.updated_at || "").slice(0, 19).replace("T", " "))}</td>
          </tr>`;
        }).join("")
      : '<tr><td colspan="5" style="color:var(--muted);">All cluster nodes are currently schedulable.</td></tr>';
  } catch (err) {
    if (!silent) showToast(`Node maintenance load failed: ${err.message}`, "bad");
  }
}

async function runNodeMaintenance(action) {
  const tok = getToken();
  if (!tok) return;
  const cid = ($("maintClusterInput")?.value || $("globalClusterSelect")?.value || "in-cluster-local").trim();
  const nodeName = ($("maintNodeInput")?.value || "").trim();
  if (!nodeName) { showToast("Enter a target Node Name first", "warn"); return; }
  const reason = ($("maintReasonInput")?.value || "").trim();
  try {
    const res = await apiReq("POST", `/api/v1/clusters/${encodeURIComponent(cid)}/nodes/${encodeURIComponent(nodeName)}/maintenance`, tok, { action, reason });
    if ($("nodeMaintStatusMsg")) $("nodeMaintStatusMsg").textContent = `${res.node_name}: ${res.status} (${res.k8s_sync})`;
    showToast(`Node ${nodeName} -> ${res.status} (evacuated ${(res.evacuated_job_ids || []).length} job(s))`, "ok");
    await loadNodeMaintenance(true);
  } catch (err) {
    showToast(`Maintenance failed: ${err.message}`, "bad");
  }
}

async function loadZombieReaperPolicy(silent = true) {
  const tok = getToken();
  if (!tok || !currentUserIsAdmin) return;
  try {
    const p = await apiReq("GET", "/api/v1/ops/zombie-reaper/policy", tok);
    if ($("zreapWarnMin")) $("zreapWarnMin").value = p.warn_idle_minutes ?? 30;
    if ($("zreapReclaimMin")) $("zreapReclaimMin").value = p.reclaim_idle_minutes ?? 60;
    if ($("zreapSmPct")) $("zreapSmPct").value = p.sm_threshold_pct ?? 5;
    if ($("zreapExemptTags")) $("zreapExemptTags").value = (p.exempt_tags || []).join(", ");
  } catch (err) {
    if (!silent) showToast(`Zombie policy load failed: ${err.message}`, "bad");
  }
}

async function runZombieReaper(dryRun) {
  const tok = getToken();
  if (!tok) return;
  try {
    const res = await apiReq("POST", "/api/v1/ops/zombie-reaper/run", tok, { dry_run: Boolean(dryRun) });
    const msg = `${dryRun ? "[Dry-Run]" : "[Executed]"} Scanned ${res.scanned_count} · Stage-1 Warned ${res.warned_count} · Stage-2 Reclaimed ${res.reclaimed_count} (${res.reclaimed_gpus} GPU) · Exempt ${res.exempted_count}`;
    if ($("zreapRunSummary")) $("zreapRunSummary").textContent = msg;
    showToast(msg, "ok");
  } catch (err) {
    showToast(`Zombie reaper failed: ${err.message}`, "bad");
  }
}

async function loadClusterCertExpiry(silent = true) {
  const tok = getToken();
  if (!tok || !currentUserIsAdmin) return;
  try {
    const res = await apiReq("GET", "/api/v1/clusters/cert-expiry", tok);
    const strip = $("certExpiryStrip");
    if (!strip) return;
    const items = res.items || [];
    strip.innerHTML = items.length
      ? items.map((c) => {
          const cls = c.severity === "ok" || c.severity === "token_auth" ? "ok" : (c.severity === "warn" ? "warn" : "bad");
          const daysTxt = c.days_remaining != null ? `D-${c.days_remaining}` : c.severity;
          return `<span class="pill ${cls}" title="${esc(c.message || "")}"><strong>${esc(c.cluster_name)}</strong> · ${esc(daysTxt)}</span>`;
        }).join("")
      : '<span style="color:var(--muted);">No external clusters registered yet.</span>';
  } catch (err) {
    if (!silent) showToast(`Cert expiry check failed: ${err.message}`, "bad");
  }
}

function loadAdminOpsPanels(silent = true) {
  loadAdminInbox(silent);
  loadNodeMaintenance(silent);
  loadZombieReaperPolicy(silent);
}

$("refreshAdminInboxBtn")?.addEventListener("click", () => loadAdminInbox(false));
$("maintCordonBtn")?.addEventListener("click", () => runNodeMaintenance("cordon"));
$("maintDrainBtn")?.addEventListener("click", () => runNodeMaintenance("safe_drain"));
$("maintUncordonBtn")?.addEventListener("click", () => runNodeMaintenance("uncordon"));
$("saveZombiePolicyBtn")?.addEventListener("click", async () => {
  try {
    await apiReq("PUT", "/api/v1/ops/zombie-reaper/policy", getToken(), {
      warn_idle_minutes: Number($("zreapWarnMin")?.value || 30),
      reclaim_idle_minutes: Number($("zreapReclaimMin")?.value || 60),
      sm_threshold_pct: Number($("zreapSmPct")?.value || 5),
      exempt_tags: ($("zreapExemptTags")?.value || "").split(",").map((s) => s.trim()).filter(Boolean),
    });
    showToast("Saved 2-Stage Zombie GPU Auto-Reaper policy!", "ok");
  } catch (err) {
    showToast(`Save policy failed: ${err.message}`, "bad");
  }
});
$("runZombieDryBtn")?.addEventListener("click", () => runZombieReaper(true));
$("runZombieApplyBtn")?.addEventListener("click", () => runZombieReaper(false));
$("refreshCertExpiryBtn")?.addEventListener("click", () => loadClusterCertExpiry(false));

// Boot sequence: load public status, initialize OIDC, and run Auto-Onboarding / Login Gate
initCalendarDefaults();
loadPublicStatus();
initOidcSso();
bootAuthGate();
</script>
<script src="/ui/assets/v436-ops-module.js" defer></script>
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
    connect = "'self' ws: wss:"
    if cfg.get("enabled"):
        parsed = urllib.parse.urlparse(str(cfg["issuer"]))
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            connect = f"'self' ws: wss: {parsed.scheme}://{parsed.netloc}"
    return (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "script-src 'self' 'unsafe-inline'; "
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

    @app.get("/ui/assets/v436-ops-module.js", include_in_schema=False)
    async def dashboard_v436_ops_module_js():
        js_path = Path(__file__).resolve().with_name("v436_ops_module.js")
        content = js_path.read_text(encoding="utf-8") if js_path.is_file() else ""
        return Response(
            content=content,
            media_type="application/javascript; charset=utf-8",
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )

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
