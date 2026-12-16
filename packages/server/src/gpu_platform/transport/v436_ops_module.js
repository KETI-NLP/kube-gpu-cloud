// Kube GPU Cloud v4.36.0 — Modular Frontend Ops, Distributed Training, XID Self-Heal & Multi-Tenancy Controller
(function () {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const escHtml = (v) =>
    typeof window.esc === "function"
      ? window.esc(v)
      : String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function tok() {
    return typeof window.getToken === "function" ? window.getToken() : "";
  }

  function toast(msg, kind) {
    if (typeof window.showToast === "function") window.showToast(msg, kind || "ok");
  }

  async function reqJson(method, url, body) {
    const t = tok();
    if (!t) throw new Error("Sign in required");
    if (typeof window.apiReq === "function") {
      return await window.apiReq(method, url, t, body);
    }
    const res = await fetch(url, {
      method,
      headers: { Authorization: "Bearer " + t, "Content-Type": "application/json" },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  // ── 1) Autonomous Background Reconciler Panel ─────────────────────────
  async function loadReconcilerPanel(silent = true) {
    if (!tok()) return;
    try {
      const st = await reqJson("GET", "/api/v1/ops/reconciler/status");
      const badge = byId("reconcilerStateBadge");
      if (badge) {
        badge.textContent = st.daemon_running ? "Daemon Running" : "Standby";
        badge.className = "pill " + (st.daemon_running ? "ok" : "warn");
      }
      const cfg = st.config || {};
      if (byId("reconcilerIntervalInput")) byId("reconcilerIntervalInput").value = cfg.interval_seconds || 60;
      const meta = byId("reconcilerMetaSummary");
      if (meta) {
        meta.textContent = `Total ticks: ${st.total_ticks ?? 0} · Last tick: ${st.last_tick_at ? String(st.last_tick_at).slice(0, 19).replace("T", " ") : "Never"} · Interval: ${cfg.interval_seconds || 60}s`;
      }
      const tb = byId("reconcilerTicksBody");
      const ticks = st.recent_ticks || [];
      if (tb) {
        tb.innerHTML = ticks.length
          ? ticks.slice(0, 5).map((tk) => {
              const a = tk.actions || {};
              const zr = a.zombie_reaper || {};
              const vg = a.volume_gc || {};
              return `<tr>
                <td class="mono" style="font-size:11px;">${escHtml(String(tk.executed_at || "").slice(0, 19).replace("T", " "))}</td>
                <td class="mono" style="font-size:11px;">${escHtml(tk.actor || "daemon")} ${tk.dry_run ? "(dry)" : ""}</td>
                <td class="mono" style="font-size:11px;">Zombies: W${zr.warned ?? 0}/R${zr.reclaimed ?? 0} · VolGC: ${vg.deleted_count ?? 0} · Alerts: ${a.alerts_sent ?? 0}</td>
                <td class="mono" style="font-size:11px;">${escHtml(tk.duration_ms ?? 0)} ms</td>
              </tr>`;
            }).join("")
          : '<tr><td colspan="4" style="color:var(--muted);">No reconciler ticks recorded yet. Click "Run Tick Now" to execute immediately.</td></tr>';
      }
    } catch (err) {
      if (!silent) toast(`Reconciler status error: ${err.message}`, "bad");
    }
  }

  // ── 2) Outbound Alert Channels (Slack / Discord / Webhook) ────────────
  async function loadAlertChannelsPanel(silent = true) {
    if (!tok()) return;
    try {
      const res = await reqJson("GET", "/api/v1/ops/alert-channels");
      const items = res.channels || [];
      const tb = byId("alertChannelsBody");
      if (!tb) return;
      tb.innerHTML = items.length
        ? items.map((c) => `<tr>
            <td><strong>${escHtml(c.name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${escHtml(c.id)}</div></td>
            <td><span class="badge">${escHtml(String(c.channel_type || "").toUpperCase())}</span></td>
            <td class="mono" style="font-size:11px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(c.webhook_url)}</td>
            <td class="mono" style="font-size:11px;">${escHtml((c.events || ["*"]).join(", "))}</td>
            <td style="white-space:nowrap;">
              <button type="button" class="secondary" style="padding:3px 8px;font-size:11px;" data-test-ach="${escHtml(c.id)}">Test</button>
              <button type="button" class="danger" style="padding:3px 8px;font-size:11px;" data-del-ach="${escHtml(c.id)}">Delete</button>
            </td>
          </tr>`).join("")
        : '<tr><td colspan="5" style="color:var(--muted);">No outbound Slack / Discord / Webhook alert channels configured yet.</td></tr>';
      tb.querySelectorAll("[data-test-ach]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const cid = btn.getAttribute("data-test-ach");
          try {
            const dlv = await reqJson("POST", `/api/v1/ops/alert-channels/${encodeURIComponent(cid)}/test`, { dry_run: true });
            toast(`Test alert ${dlv.delivered ? "succeeded" : "failed"} (${dlv.channel_type})`, dlv.delivered ? "ok" : "warn");
          } catch (e) {
            toast(`Test failed: ${e.message}`, "bad");
          }
        });
      });
      tb.querySelectorAll("[data-del-ach]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const cid = btn.getAttribute("data-del-ach");
          try {
            await reqJson("DELETE", `/api/v1/ops/alert-channels/${encodeURIComponent(cid)}`);
            toast("Deleted alert channel", "ok");
            loadAlertChannelsPanel(true);
          } catch (e) {
            toast(`Delete failed: ${e.message}`, "bad");
          }
        });
      });
    } catch (err) {
      if (!silent) toast(`Alert channels error: ${err.message}`, "bad");
    }
  }

  // ── 3) DCGM XID Hardware Self-Healing Panel ───────────────────────────
  async function loadXidEventsPanel(silent = true) {
    if (!tok()) return;
    try {
      const res = await reqJson("GET", "/api/v1/ops/xid-events?limit=15");
      const items = res.events || [];
      const tb = byId("xidEventsBody");
      if (!tb) return;
      tb.innerHTML = items.length
        ? items.map((e) => {
            const cls = e.severity === "fatal" ? "bad" : (e.severity === "degraded" ? "warn" : "ok");
            return `<tr>
              <td class="mono" style="font-size:11px;">${escHtml(String(e.created_at || "").slice(0, 19).replace("T", " "))}</td>
              <td><strong>${escHtml(e.node_name)}</strong> <span class="mono" style="color:var(--muted);">GPU ${escHtml(e.gpu_index)}</span></td>
              <td><span class="pill ${cls}">XID ${escHtml(e.xid_code)} · ${escHtml(e.severity)}</span></td>
              <td style="font-size:11.5px;">${escHtml(e.description)}</td>
              <td class="mono" style="font-size:11px;">${e.auto_healed ? `Auto-Drained · Requeued ${(e.requeued_job_ids || []).length}` : "Logged"}</td>
            </tr>`;
          }).join("")
        : '<tr><td colspan="5" style="color:var(--muted);">No DCGM XID hardware faults detected — all GPUs healthy.</td></tr>';
    } catch (err) {
      if (!silent) toast(`XID load error: ${err.message}`, "bad");
    }
  }

  // ── 4) Multi-Node Distributed Training Panel ──────────────────────────
  async function loadDistributedJobsPanel(silent = true) {
    if (!tok()) return;
    try {
      const res = await reqJson("GET", "/api/v1/distributed/jobs");
      const jobs = res.jobs || [];
      const tb = byId("distJobsBody");
      if (!tb) return;
      tb.innerHTML = jobs.length
        ? jobs.map((j) => `<tr>
            <td><strong>${escHtml(j.name)}</strong><div class="mono" style="font-size:10.5px;color:var(--muted);">${escHtml(j.id)} · ${escHtml(j.backend)} · ${escHtml(j.framework)}</div></td>
            <td class="mono" style="font-size:11.5px;">${escHtml(j.nnodes)} nodes × ${escHtml(j.gpus_per_node)} GPU = <strong>${escHtml(j.total_gpus)} GPUs</strong></td>
            <td class="mono" style="font-size:11px;">${escHtml(j.interconnect)} · Restarts ${escHtml(j.restart_generation)}/${escHtml(j.max_restarts)}</td>
            <td><span class="pill ok">${escHtml(j.status)}</span></td>
            <td class="mono" style="font-size:10.5px;color:var(--muted);">${escHtml(j.k8s_apply_status)}</td>
          </tr>`).join("")
        : '<tr><td colspan="5" style="color:var(--muted);">No multi-node distributed jobs launched yet. Preview or launch a PyTorchJob / VolcanoJob / IndexedJob above.</td></tr>';
    } catch (err) {
      if (!silent) toast(`Distributed jobs error: ${err.message}`, "bad");
    }
  }

  // ── 5) Event Wiring ───────────────────────────────────────────────────
  function bindEvents() {
    byId("reconcilerRunTickBtn")?.addEventListener("click", async () => {
      try {
        const res = await reqJson("POST", "/api/v1/ops/reconciler/tick", { dry_run: true });
        toast(`Reconciler tick completed in ${res.duration_ms}ms`, "ok");
        loadReconcilerPanel(true);
      } catch (e) {
        toast(`Tick failed: ${e.message}`, "bad");
      }
    });

    byId("downloadBackupSnapBtn")?.addEventListener("click", async () => {
      try {
        const snap = await reqJson("GET", "/api/v1/ops/backup/snapshot");
        const blob = new Blob([JSON.stringify(snap, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `kube-gpu-cloud-backup-${String(snap.exported_at || "").slice(0, 10)}.json`;
        a.click();
        toast(`Exported signed backup snapshot (${snap.total_records} records, SHA-256 ${String(snap.sha256 || "").slice(0, 10)}...)`, "ok");
      } catch (e) {
        toast(`Backup export failed: ${e.message}`, "bad");
      }
    });

    byId("addAlertChannelBtn")?.addEventListener("click", async () => {
      const name = (byId("achNameInput")?.value || "").trim();
      const channel_type = byId("achTypeSelect")?.value || "slack";
      const webhook_url = (byId("achUrlInput")?.value || "").trim();
      if (!name || !webhook_url) { toast("Enter channel name and webhook URL", "warn"); return; }
      try {
        await reqJson("POST", "/api/v1/ops/alert-channels", { name, channel_type, webhook_url, events: ["*"] });
        if (byId("achNameInput")) byId("achNameInput").value = "";
        if (byId("achUrlInput")) byId("achUrlInput").value = "";
        toast(`Added ${channel_type.toUpperCase()} alert channel '${name}'`, "ok");
        loadAlertChannelsPanel(true);
      } catch (e) {
        toast(`Add channel failed: ${e.message}`, "bad");
      }
    });

    byId("launchDistJobBtn")?.addEventListener("click", async () => {
      try {
        const payload = {
          name: (byId("distJobNameInput")?.value || "fsdp-70b-run").trim(),
          backend: byId("distBackendSelect")?.value || "pytorchjob",
          framework: byId("distFrameworkSelect")?.value || "torchrun_fsdp",
          nnodes: Number(byId("distNodesInput")?.value || 2),
          gpus_per_node: Number(byId("distGpusPerNodeInput")?.value || 4),
          interconnect: byId("distInterconnectSelect")?.value || "ethernet",
          entrypoint: (byId("distEntrypointInput")?.value || "train.py --epochs 3").trim(),
          dry_run: true,
        };
        const res = await reqJson("POST", "/api/v1/distributed/jobs", payload);
        if (byId("distManifestBox") && byId("distManifestPre")) {
          byId("distManifestBox").style.display = "";
          byId("distManifestBox").open = true;
          byId("distManifestPre").textContent = JSON.stringify(res.manifests, null, 2);
        }
        toast(`Generated ${res.backend} (${res.nnodes}x${res.gpus_per_node}=${res.total_gpus} GPUs)`, "ok");
        loadDistributedJobsPanel(true);
      } catch (e) {
        toast(`Distributed job failed: ${e.message}`, "bad");
      }
    });

    byId("provisionTeamIsoBtn")?.addEventListener("click", async () => {
      const teamId = (byId("isoTeamIdInput")?.value || "").trim();
      if (!teamId) { toast("Enter a Team ID to isolate", "warn"); return; }
      try {
        const res = await reqJson("POST", `/api/v1/teams/${encodeURIComponent(teamId)}/k8s-isolation`, {
          max_gpus: Number(byId("isoMaxGpusInput")?.value || 8),
          max_cpu_cores: Number(byId("isoMaxCpuInput")?.value || 64),
          max_storage_gib: Number(byId("isoMaxStorageInput")?.value || 2000),
          pod_security_level: byId("isoPssSelect")?.value || "baseline",
          apply_live: false,
        });
        if (byId("isoManifestOut")) {
          byId("isoManifestOut").style.display = "";
          byId("isoManifestOut").textContent = `Namespace: ${res.namespace} | NetworkPolicy + ResourceQuota + LimitRange ready (${res.pod_security_level})\n` + JSON.stringify(res.manifests, null, 2);
        }
        toast(`Generated 4-object Hard Multi-Tenancy K8s Bundle for team '${teamId}'`, "ok");
      } catch (e) {
        toast(`Isolation bundle failed: ${e.message}`, "bad");
      }
    });

    byId("genVolPresignedBtn")?.addEventListener("click", async () => {
      const vid = (byId("volFilesCurrentId")?.value || "").trim();
      const rel = (byId("volFilePathInput")?.value || "dataset.tar.gz").trim();
      if (!vid) { toast("Open a volume first", "warn"); return; }
      try {
        const res = await reqJson("POST", `/api/v1/volumes/${encodeURIComponent(vid)}/presigned-url`, { path: rel, method: "PUT" });
        const box = byId("volPresignedOut");
        if (box) {
          box.style.display = "";
          box.textContent = `Presigned PUT (${res.presigned.expires_seconds}s): ${res.presigned.url}`;
        }
        toast("Generated SigV4 Presigned PUT URL & PVC Gateway manifest!", "ok");
      } catch (e) {
        toast(`Presigned URL failed: ${e.message}`, "bad");
      }
    });
  }

  window.v436OpsModule = {
    loadReconcilerPanel,
    loadAlertChannelsPanel,
    loadXidEventsPanel,
    loadDistributedJobsPanel,
    loadNocV436Panels: function (silent) {
      loadReconcilerPanel(silent);
      loadAlertChannelsPanel(silent);
      loadXidEventsPanel(silent);
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindEvents);
  } else {
    bindEvents();
  }
})();
