# ML 연구자 가이드

> **언어 선택**: [English](../guide/researcher-guide.md) · **한국어**

연구자가 최적의 GPU를 찾고, JupyterLab/VS Code 워크스페이스를 띄우고, 데이터셋을 SSH 없이 업로드하며, 여러 실험의 Loss 곡선을 비교하는 전 과정을 안내합니다.

---

## 1. 스마트 GPU 자동 할당기 (Smart GPU Allocator)

**컴퓨트 · AI → 스마트 GPU 할당** (또는 MCP `gpu_smart_match_gpu` / `gpu_smart_allocate_gpu`):
- 프리셋(`Llama-3 70B Full Train`, `Qwen 14B LoRA`, `DeepSeek-R1 32B Serving`, `BGE-M3 Embedding`, `Vision Batch`)을 선택하거나 모델 파라미터 크기(B)를 입력합니다.
- VRAM·TFLOPS·HBM 대역폭·필요 NVMe 용량을 물리 기반으로 자동 계산하여 접근 가능한 멀티 클러스터 중 최적 노드/GPU를 추천·할당합니다.
- 특정 장비 실험이 필요하면 **Required Node Tags**(예: `benchmark`, `blackwell-lab`)를 지정하세요.

---

## 2. 원클릭 Live GPU 워크스페이스 (WebSocket IDE · Git 자동 클론)

**컴퓨트 · AI → 워크스페이스 & 앱**:
- **JupyterLab GPU**(8888), **VS Code Web**(8080), **TensorBoard**(6006) 중 선택합니다.
- 선택 사항으로 **Managed PVC 볼륨**, **Git Repo URL**(`initContainer`로 `/workspace`에 자동 클론), **Grant Code(과제번호)**, **공용 HF/Pip 캐시(`/root/.cache`)** 를 지정합니다.
- 실행 후 **Open IDE ↗** 버튼을 클릭하면 `HttpOnly` 세션 쿠키(`POST /session-cookie`) 발급 후 HTTP 및 **양방향 WebSocket 터널**(`/api/v1/workspaces/live/{ws_id}/open/ws`)로 `kubectl` 없이 바로 IDE에 접속됩니다.

---

## 3. Zero-SSH 스토리지: 파일 브라우저 · 청크 업로드 · SigV4 Presigned URL

- **Managed PVC 파일 브라우저**: 학습 스크립트·YAML 설정을 웹/API로 즉시 업로드·조회·다운로드·삭제 (`GET/POST/DELETE /api/v1/volumes/{vol_id}/files`).
- **대용량 Resumable 청크 업로드**:
  1. `POST /api/v1/volumes/{vol_id}/uploads/init`
  2. `PUT /api/v1/volumes/{vol_id}/uploads/{upload_id}/chunk?index=N&sha256=...` (청크별 SHA-256 검증)
  3. `POST /api/v1/volumes/{vol_id}/uploads/{upload_id}/complete`
- **S3/MinIO 직접 업로드 & PVC 게이트웨이**: `POST /api/v1/volumes/{vol_id}/presigned-url`로 AWS SigV4 Presigned PUT/GET URL과 Zero-SSH PVC Transfer Gateway Pod 매니페스트를 발급받을 수 있습니다.

---

## 4. 학습 Loss Curve 추적 & Multi-Run 비교

**내 사용량 · 로그** 화면에서:
- 개인/팀별 GPU-hr, CPU-hr, 스토리지, 월간 예산 및 적용 중인 가드레일 상한을 확인합니다.
- 작업 행의 **Logs** 버튼으로 실제 Kubernetes Pod 표준출력을 검색·필터링하고 **Auto-Diagnose**로 OOM/NCCL 오류 원인을 자동 진단합니다.
- **2~8개 작업을 체크**하고 **Compare Selected Runs**(`POST /api/v1/scheduler/metrics/compare`)를 누르면 `loss`, `eval_loss`, `accuracy`, `lr` 곡선을 한 차트에 겹쳐 비교합니다.
