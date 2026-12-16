# ML Researcher Guide

> **Language**: **English** · [한국어 (Korean)](../ko/researcher-guide.md)

Everything a researcher needs to find optimal GPUs, launch interactive JupyterLab/VS Code workspaces, manage datasets Zero-SSH, track training loss curves, and submit equipment logs effortlessly.

---

## 1. Smart GPU Allocator (Physics-Based Matching)

Open **Compute & AI → Smart GPU Allocator** (or call `gpu_smart_match_gpu` / `gpu_smart_allocate_gpu` via MCP):
- Choose a preset (`Llama-3 70B Full Train`, `Qwen 14B LoRA`, `DeepSeek-R1 32B Serving`, `BGE-M3 Embedding`, `Vision Batch`) or enter your model size in billions of parameters.
- The allocator computes physics-based VRAM, TFLOPS, HBM bandwidth, and NVMe scratch space requirements, then scores every eligible node across your allowed clusters using **APEX v5**.
- Pin experiments to specific servers via **Required Node Tags** (e.g. `benchmark`, `blackwell-lab`).

---

## 2. One-Click Live Interactive GPU Workspaces

Open **Compute & AI → Workspaces & Apps**:
- Select **JupyterLab GPU** (port 8888), **VS Code Web** (port 8080), or **TensorBoard** (port 6006).
- Optionally attach a **Managed PVC Volume**, enter a **Git Repo URL** (auto-cloned into `/workspace` via `initContainer`), attach a **Grant Code**, and keep **Shared HF/Pip Cache** checked (`/root/.cache`).
- Click **Open IDE ↗** on any launched workspace: the Control Plane issues an `HttpOnly` session cookie (`POST /session-cookie`) and proxies both HTTP and **bidirectional WebSocket** traffic (`/api/v1/workspaces/live/{ws_id}/open/ws`) — zero `kubectl port-forward` required.

---

## 3. Zero-SSH Storage: File Browser, Resumable Chunked Upload & SigV4 Presigned URLs

- **Managed PVC File Browser**: Upload, view, edit, download, or delete training scripts and YAML configs directly on any managed volume (`GET/POST/DELETE /api/v1/volumes/{vol_id}/files`).
- **Large Dataset / Checkpoint Resumable Chunked Upload**:
  1. `POST /api/v1/volumes/{vol_id}/uploads/init` (`path`, `total_size_bytes`, `chunk_size_bytes`)
  2. `PUT /api/v1/volumes/{vol_id}/uploads/{upload_id}/chunk?index=N&sha256=...` (per-chunk SHA-256 verification)
  3. `POST /api/v1/volumes/{vol_id}/uploads/{upload_id}/complete`
- **Direct S3/MinIO Presigned Transfer & PVC Gateway**: `POST /api/v1/volumes/{vol_id}/presigned-url` returns an AWS SigV4 presigned PUT/GET URL plus a ready-to-run PVC Transfer Gateway Pod manifest.

---

## 4. Training Loss Curve Tracker & Multi-Run Comparison

Open **My Usage & Logs**:
- Inspect live personal/team GPU-hrs, CPU-hrs, storage GiB, budget usage, and effective Guardrail quotas.
- Click **Logs** on any job to view real Kubernetes Pod stdout/stderr with search, level filters, and 1-click Auto-Diagnose.
- Click **Loss** to inspect parsed training loss curves with automatic NaN / >3× spike divergence alerts.
- Check **2 to 8 jobs** and click **Compare Selected Runs** (`POST /api/v1/scheduler/metrics/compare`) to overlay `loss`, `eval_loss`, `accuracy`, or `lr` curves side-by-side.
