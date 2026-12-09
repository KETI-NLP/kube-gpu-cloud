/**
 * Zero-dependency TypeScript SDK for Kube GPU Cloud v3.2.0+.
 * Uses native Fetch API (Node 20+, Deno, Bun, Edge runtimes).
 */

export interface KubeGpuCloudOptions {
  baseUrl: string;
  apiKey?: string;
}

export class KubeGpuCloud {
  private readonly baseUrl: string;
  private readonly apiKey: string;

  constructor(options: KubeGpuCloudOptions) {
    this.baseUrl = options.baseUrl.replace(/\/+$/, "");
    this.apiKey = (options.apiKey ?? "").trim();
  }

  private async request<T = Record<string, unknown>>(
    method: string,
    path: string,
    body?: unknown
  ): Promise<T> {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (this.apiKey) headers["Authorization"] = `Bearer ${this.apiKey}`;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const text = await res.text();
    const data = text ? (JSON.parse(text) as T) : ({} as T);
    if (!res.ok) {
      throw new Error(`KubeGpuCloud HTTP ${res.status}: ${text}`);
    }
    return data;
  }

  version() {
    return this.request("GET", "/version");
  }

  status() {
    return this.request("GET", "/status");
  }

  deployHfModel(modelRef: string, gpuSku = "NVIDIA-H100-80GB") {
    return this.request("POST", "/api/v1/quick/deploy-model", {
      model_ref: modelRef,
      gpu_sku: gpuSku,
    });
  }

  createResponse(spec: Record<string, unknown>) {
    return this.request("POST", "/v1/responses", spec);
  }

  anthropicMessages(spec: Record<string, unknown>) {
    return this.request("POST", "/v1/messages", spec);
  }

  rerank(query: string, documents: string[], topN?: number) {
    return this.request("POST", "/v1/rerank", {
      query,
      documents,
      ...(topN !== undefined ? { top_n: topN } : {}),
    });
  }

  exportFlywheelDataset(format: "sft" | "dpo" | "grpo" = "dpo") {
    return this.request("POST", "/api/v1/llmops/flywheel/export-dataset", { format });
  }

  evaluateToolGuardrail(toolName: string, args: Record<string, unknown> = {}) {
    return this.request("POST", "/api/v1/guardrails/tools/evaluate", {
      tool_name: toolName,
      arguments: args,
    });
  }

  auditDataset(datasetName: string, records: string[]) {
    return this.request("POST", "/api/v1/datasets/audit", {
      dataset_name: datasetName,
      records,
    });
  }

  planCapacityRoi(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/capacity/roi-plan", spec);
  }

  clusterMonitorOverview() {
    return this.request("GET", "/api/v1/cluster-monitor/overview");
  }

  clusterIdleRadar() {
    return this.request("GET", "/api/v1/cluster-monitor/idle-radar");
  }

  clusterMonitorAlerts() {
    return this.request("GET", "/api/v1/cluster-monitor/alerts");
  }

  ingestClusterTelemetry(snapshot: Record<string, unknown>) {
    return this.request("POST", "/api/v1/cluster-monitor/ingest", snapshot);
  }

  reapIdleGpus(dryRun = true, force = true) {
    return this.request("POST", "/api/v1/cluster-monitor/reap-idle", {
      dry_run: dryRun,
      force,
    });
  }

  dailyClusterDigest(dispatch = false) {
    return this.request("POST", "/api/v1/cluster-monitor/daily-digest", { dispatch });
  }

  migrateSlurmScript(scriptText: string, autoSubmit = false) {
    return this.request("POST", "/api/v1/migrate/slurm", {
      script_text: scriptText,
      auto_submit: autoSubmit,
    });
  }

  runModelEval(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/evals/runs", spec);
  }

  askCopilot(query: string) {
    return this.request("POST", "/api/v1/copilot/query", { query });
  }

  smartSubmitAdvisor(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/advisor/submit-plan", spec);
  }

  workspaceConnectProfile(workspaceId: string, ide = "vscode", localPort = 8888) {
    return this.request("POST", `/api/v1/workspaces/${workspaceId}/connect-profile`, {
      ide,
      local_port: localPort,
    });
  }

  bootstrapTeam(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/onboarding/bootstrap-team", spec);
  }

  deployApp(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/apps", spec);
  }

  packServingModels(models: Array<Record<string, unknown>>, gpuSku = "NVIDIA-H100-80GB") {
    return this.request("POST", "/api/v1/serving-fleet/pack", { models, gpu_sku: gpuSku });
  }

  findCalendarSlots(gpuSku = "NVIDIA-H100-80GB", gpuCount = 4, durationHours = 4) {
    return this.request("POST", "/api/v1/reservations/calendar/find-slots", {
      gpu_sku: gpuSku,
      gpu_count: gpuCount,
      duration_hours: durationHours,
    });
  }

  generateInvoice(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/billing/invoices/generate", spec);
  }

  matchGpu(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/allocator/match", spec);
  }

  allocateGpu(spec: Record<string, unknown>) {
    return this.request("POST", "/api/v1/allocator/allocate", spec);
  }

  releaseGpuAllocation(allocationId: string) {
    return this.request("POST", `/api/v1/allocator/release/${allocationId}`, {});
  }

  k8sApplyManifest(manifest: Record<string, unknown>, namespace = "default", dryRun = true) {
    return this.request("POST", "/api/v1/execution/k8s/apply", {
      manifest,
      namespace,
      dry_run: dryRun,
    });
  }

  storageStats() {
    return this.request("GET", "/api/v1/ops/storage/stats");
  }
}
