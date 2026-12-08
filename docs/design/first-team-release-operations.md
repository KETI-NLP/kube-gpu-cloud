# 공용 GPU 플랫폼 첫 팀 배포판 운영·사용자 가이드 및 지원 매트릭스

이 문서는 공용 GPU 플랫폼 첫 팀 배포판(2026-12-07 검증 기준)의 지원 환경, 운영자 배포·정산·복구 절차, 연구자 공식 CLI 사용 흐름, 그리고 알려진 제한 사항을 정리합니다. 모든 정상 운영과 해제·정산 경로는 SSH, `sudo`, 노드 재부팅 없이 **Kubernetes API와 Helm**으로만 수행합니다.

---

## 1. 지원 매트릭스 (Verified Support Matrix)

### 1.1 클러스터 및 노드 구성
| 역할 | 노드 | 아키텍처 | GPU / 런타임 | 비고 |
|---|---|---|---|---|
| 컨트롤 플레인 | `workstation2` | `linux/amd64` | CPU 전용 | API/Worker/Postgres/OIDC/Gateway 호스팅 |
| GPU 워커 1 | `workstation1` | `linux/amd64` | NVIDIA TITAN RTX (1 GPU), `RuntimeClass: nvidia` | NVIDIA DRA 드라이버 `gp-dra-meter-amd64` |
| GPU 워커 2 | `spark-6bd6` | `linux/arm64` | NVIDIA GB10 (1 GPU), `RuntimeClass: nvidia` | NVIDIA DRA 드라이버 `gp-dra-meter-arm64` |

### 1.2 플랫폼 스택 및 검증 버전
- **Kubernetes**: v1.35 (RKE2 / Canal CNI)
- **다중 노드 추론 스케줄러**: LeaderWorkerSet (LWS) + `gp-runtime-controller` + `gp-dra-meter`
- **다중 노드 학습 스케줄러**: Volcano (`Job`, `Queue`, gang scheduling, Gloo/PyTorch 분산 학습)
- **GPU 할당·반환 계층**: Kubernetes Dynamic Resource Allocation (`resource.k8s.io/v1` `ResourceClaim`) + NVIDIA GPU Operator `v26.3.2` + Container Toolkit `v1.19.1` + DCGM Exporter `4.5.3-4.8.2`
- **스토리지**: Longhorn (`ws1-hdd-dev` 등 — 캐시/아카이브 PVC는 퇴역 시 반드시 회수하여 디스크 잔여 용량을 유지)
- **데이터베이스**: PostgreSQL 16 (`docker.io/library/postgres:16-alpine`), 스키마 마이그레이션 `001`–`068` (68개 적용)

### 1.3 검증된 실환경 컨테이너 이미지 다이제스트 (2026-12-07)
| 컴포넌트 | 네임스페이스 | 이미지 및 다이제스트 |
|---|---|---|
| Control API / Worker / Scope Worker (`v2.1.0`) | `gpu-platform-pilot-release-v0829-r2` | `127.0.0.1:31547/gpu-platform/pilot-runtime@sha256:647cc6fe124e91bbc21ddb15e3b2fd82324406699aaea40f7aeda77e42070cc1` (`release.json` `sha256:3ce5fa79330f011783a97541bf9573c6327a97051573c6b5c57129d01f2b05a4`, CAS 롤아웃 영수증 `c156836f57ec20abaa6ba61ca4ce6cde7af31b0660a60ad2dcda4a2c5744cc41`, `platform_ext.kv_records` PostgreSQL 영속화 활성; 직전 `v2.0.0` `sha256:a842d5c9...`) |
| Pilot OIDC Issuer | `gpu-platform-pilot-release-v0829-r2` | `docker.io/library/gpu-platform-pilot-runtime:local-v0829-operating-ceaac8780d3a` (`sha256:d87aaa67dabfc7c95638880599953053cb85282cf866c4f4b5d93e5d6a021cb8`) |
| PostgreSQL 16 | `gpu-platform-pilot-release-v0829-r2` | `docker.io/library/postgres:16-alpine` (`sha256:fff3594bf464bea0f502788874403882d8bbbe618b3250f8649e7e42fd118020`) |
| Serving Gateway / User Serving Worker | `gpu-platform-serving-gateway-v0829-r2` | `docker.io/library/gpu-platform-pilot-runtime:local-v0829-terminal-loss-67e6b3277a95` (`sha256:f4005f7c46327377e00556e0e982f467c0870728a0e92b937cb446da884bf3d2`) |
| DRA Lifecycle Plugin (`amd64`) | `gpu-operator` | `127.0.0.1:31547/gpu-platform/dra-lifecycle@sha256:4a7285a55a10ca18d912d862b6eabcbefcf9628ed53ddc28067fdf6f0042d375` |
| DRA Lifecycle Plugin (`arm64`) | `gpu-operator` | `127.0.0.1:31547/gpu-platform/dra-lifecycle@sha256:aae9e536d0e0a32120c9df8f105180134efb34c4ef5611d4d97b380c395a04e4` |
| Runtime Relay (`amd64` / `arm64`) | `gpu-platform-pilot-system-v0201` | `docker.io/library/python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b` |

### 1.4 동시성, 속도 제한, 관측성 및 운영 자동화 (`v1.0.0` GA)
- **2-노드 이기종 실클러스터**: `workstation1` + `spark-6bd6` 동시 GPU 할당 최대 2 GPU (노드당 1 GPU).
- **80-GPU(10노드 × 8-GPU) 부하 벤치마크 검증**: 16 스레드 100건 동시 제출 시 `reserved=80/80`, `queued=20` (`QuotaUnavailable`), `5xx=0`, `wall=1.02s`, `p50=150.6ms`, `p95=249.3ms` (`tests/test_platform_v2_usability_and_scale.py`).
- **네이티브 Prometheus `/metrics`(TTL 캐시·선택적 인증), W3C 분산 추적 및 분산 Rate Limiter**:
  - `GET /metrics`는 기본 5초 TTL 캐시(`GPU_PLATFORM_METRICS_CACHE_TTL_S`, `gpu_platform_db_scrape_cached`)로 Primary DB 스크래프 부하를 방지하며, `GPU_PLATFORM_METRICS_TOKEN` 설정 시 Bearer 토큰 인증을 강제합니다.
  - W3C `traceparent` / `X-Trace-Id` 전파(`TracingMiddleware`)로 모든 응답과 `Problem.correlation_id`를 1:1 상관시키고, `OTEL_EXPORTER_OTLP_ENDPOINT` 설정 시 비동기 OTLP/HTTP JSON 스팬 익스포트 및 구조화 JSON 로그(`GPU_PLATFORM_STRUCTURED_LOGS=true`)를 제공합니다.
  - 전역 속도 제한(`GPU_PLATFORM_RATE_LIMIT_RPM=600`, `GPU_PLATFORM_RATE_LIMIT_BURST=120`)은 `GPU_PLATFORM_RATE_LIMIT_REDIS_URL` 지정 시 무의존 RESP2 `RedisRateLimiter`로 다중 레플리카 간 원자적 공유 제한(장애 시 로컬 자동 폴백)을 수행합니다.
- **변조 방지 해시체인 SIEM 감사 내보내기 · 체크포인트 안전 선점 · 멀티클러스터 플릿 CLI**:
  - 운영자 전용 `GET /api/v1/audit/export` (`json`/`ndjson`, `X-Audit-Chain-Head`) 및 `deliver_siem_batch`(HMAC-SHA256 서명 웹훅/append-only NDJSON)로 감사 무결성을 검증·전달합니다.
  - `packages/server/src/gpu_platform/application/preemption.py`는 `Complete` 체크포인트가 확인된 워크로드만 표준 펜스 `Scheduler.stop()`으로 안전 선점해 계산 손실·중복 과금을 방지합니다.
  - `gpuctl cluster fleet --target <kc>::<ctx>`로 여러 클러스터의 GPU 준비 상태·총 용량을 통합 집계하고 최적 배치 클러스터를 추천합니다.
- **인터랙티브 `/ui` 콘솔(브라우저 OIDC PKCE SSO), SSE 스트림 및 `gpuctl login`**:
  - `gpuctl login --issuer <url> --client-id <id> --flow device|pkce`로 표준 OIDC 로그인 후 `0600` 토큰 파일에 안전 저장합니다.
  - `https://<api>/ui`는 `GPU_PLATFORM_UI_OIDC_ISSUER`/`CLIENT_ID` 설정 시 브라우저 네이티브 WebCrypto S256 PKCE SSO와 동적 CSP를 활성화하며, 작업 제출/취소, `AccessLease` 요청/승인/폐기, 운영자 해시체인 감사 조회, 인증된 실시간 SSE(`GET /api/v1/events/stream`)를 지원합니다.
- **엔터프라이즈 Helm 운영 번들 (`deploy/gpu-platform/`) 및 공급망 서명**:
  - `PrometheusRule`(DB 스크래프 실패·Unknown 보류·5xx 급증·429 급증 경보), Grafana 대시보드 `ConfigMap`(`observability.grafanaDashboard.enabled`), 퇴역 PVC 자동 회수 `CronJob`(`maintenance.retiredPvcCleanup.enabled`), CNPG 3-노드 HA + `ScheduledBackup`(WAL PITR) + PgBouncer `Pooler`, `cert-manager` API/DB 자동 TLS 회전, CI Sigstore Cosign 무키 서명·CycloneDX SBOM·Build Provenance(`.github/workflows/release-images.yml`)를 제공합니다.
- **추론 정산 승인 창**: 생성 시점으로부터 최대 10분 (`control.serving_settlements`).
- **범위 한정 클러스터 접근 리스(`AccessLease`)**: 60초–3,600초 TTL, 프로필 `workload-observer` / `project-observer`, 취소 시 `revocation_generation` 증가로 즉시 재발급 차단.

---

## 2. 운영자 표준 절차 (Operator Runbooks)

### 2.0 임의 클러스터 온보딩 (`gpuctl cluster preflight` / `bootstrap`)
새로운 Kubernetes 클러스터(RKE2, K3s, kubeadm, EKS, GKE, AKS 등)에 온보딩할 때는 `kubeconfig`만으로 사전 진단과 배포용 `values.json` 자동 생성을 수행할 수 있습니다.
1. **클러스터 전제조건 검사 및 환경 자동 감지 (읽기 전용)**
   ```bash
   gpuctl cluster preflight --kubeconfig /path/to/kubeconfig --write-values cluster-values.json
   ```
   - Kubernetes >= v1.34, `resource.k8s.io/v1` (DRA), `admissionregistration.k8s.io/v1` (VAP), LeaderWorkerSet, Volcano, `gpu.nvidia.com` DeviceClass, `nvidia` RuntimeClass, GPU 노드(단일·멀티-GPU `gpu-0..gpu-N` `ResourceSlice`), StorageClass, CRI 소켓(`/run/containerd/containerd.sock` / `/run/k3s/containerd/containerd.sock` / `/run/crio/crio.sock`), DNS Pod 라벨, API 엔드포인트를 자동 판별합니다.
   - 부족한 애드온이 있으면 `missing_prerequisites`와 설치 명령을 안내하고 종료 코드 `2`를 반환합니다.
2. **범용 통합 Helm 차트 (`deploy/gpu-platform/`) 드라이런 및 설치**
   ```bash
   # 드라이런 (기본값, 클러스터 변경 0)
   gpuctl cluster bootstrap --kubeconfig /path/to/kubeconfig \
     --namespace gpu-platform \
     --image-repository ghcr.io/your-org/gpu-platform-runtime \
     --image-digest sha256:<digest> \
     --image-pull-secret regcred

   # 실제 설치 (`--apply`, 최초 설치 시 `--init-secrets --release-manifest <release.json>`로 TLS·DB 역할·설정 시크릿 자동 멱등 생성 및 68개 DB 마이그레이션 Hook Job 자동 실행)
   gpuctl cluster bootstrap --kubeconfig /path/to/kubeconfig \
     --namespace gpu-platform \
     --init-secrets --release-manifest /path/to/release.json \
     --apply
   ```
   - 프로덕션 확장 옵션: `deploy/gpu-platform/values.yaml`에서 `tls.certManager.enabled=true`(자동 TLS 인증서 회전), `ha.pdb.enabled=true` / `ha.hpa.enabled=true`(다중 레플리카 고가용성), `observability.serviceMonitor.enabled=true` / `observability.prometheusRule.enabled=true`(Prometheus 메트릭·알림), `database.bundled=false` + `externalDsnSecret` 및 `oidc.issuerUrl`(외부 관리형 DB/IdP)을 지원합니다.
   - 멀티아키텍처(`linux/amd64`, `linux/arm64`) 표준 OCI 이미지는 `deploy/gpu-platform/Containerfile`과 `.github/workflows/release-images.yml`로 빌드·배포합니다.

### 2.1 Helm 릴리스 및 사전 게이트 검증
1. **계측기 준비 Job 사전 검증 (`scripts/verify_meter_workload_gate.py`)**
   - 예약 생성 전에 반드시 실행하여 (a) 노드 ServiceAccount에 시스템 네임스페이스 `pods`/`jobs` 생성 권한이 0건임을 `SubjectAccessReview`로 확인하고, (b) 실제 설치 ServiceAccount(`gp-meter-installer-*`)로 승인된 stage Job은 통과(dry-run 허용), 범위 밖 Job·파라미터 누락·위조 요청은 거절(dry-run HTTP 403/422)됨을 입증합니다.
   - `deploy/runtime-observer-installer/templates/workload-access.yaml`은 Kubernetes v1.35 `ValidatingAdmissionPolicy`에서 `v1/PodTemplate` 앵커(`gp-meter-s1-<requestUID>`)를 `paramKind`로 사용하여 `parameterNotFoundAction: Deny`와 `failurePolicy: Fail`을 유지합니다.
   - `deploy/runtime-observer-installer/templates/installer-network.yaml`은 Canal/Calico post-DNAT 환경에서 `default/kubernetes` `Endpoints`를 Helm `lookup`으로 동적 해석(오프라인 렌더링 시 `installerAccess.apiEndpoints` 폴백 지원)하여 승인된 `nri-s1-<sourceHex>-session` Pod만 API 엔드포인트로 통신하도록 최소 범위 `NetworkPolicy`를 배포합니다.

2. **중앙 복구 API 패키징 (`scripts/package_central_recovery_chart.py`)**
   - `deploy/central-recovery/templates/api.yaml`은 64개 Python 런타임 모듈(`gp-central-recovery-*`)과 사고 심사 번들(`gp-central-reviews-*`)을 별도 불변 ConfigMap으로 분리하여 Kubernetes ConfigMap 1 MiB 한도(HTTP 413)를 방지합니다.

3. **예산·쿼터·역할 및 정책 창 관리**
   - 예산 부여(`credit grant`), 쿼터 조회(`quota show`), 정책 창 개폐는 중앙 API 관리자/운영자 역할을 통해서만 수행하며, 연구자 역할의 권한 외 호출은 HTTP 403(`Forbidden`)으로 거절됩니다.

### 2.2 다중 노드 추론 DRA 반환 및 공식 정산
1. 사용자 추론 종료 요청 후 `ResourceClaim` 상태가 `ApiAbsent`로 전환되고 양쪽 노드(`workstation1`, `spark-6bd6`) DRA 드라이버가 `Prepared` -> `Unprepared` 서명 이벤트를 생성합니다.
2. `gp-dra-<short>-writer`가 각 노드의 `ResourceClaim` 반환을 완료하고 불변 반환 영수증 ConfigMap(`gp-dra-return-<claimUID>`)을 기록합니다.
3. 폐쇄 사용량 보고(`sequence: 2`)를 게시합니다. 동일 보고 재전송 시 사전 정산 단계에서는 `AlreadyReported`/멱등 응답, 사후 정산 단계에서는 HTTP 412 `RevisionMismatch`로 중복 차감이 차단됩니다.
4. 공식 CLI로 DRA 드라이버 서명 기반 정산 증거를 제출하고 독립 승인자가 승인합니다:
   ```bash
   gpu-platform serving settlement-attest-dra \
     --deployment-id <deployment-id> \
     --settlement-id <settlement-id> \
     --evidence-file <dra-evidence.json>
   ```
5. 승인 후 그룹 상태가 `Settled`, `release_verified=true`, 신용 보류(`CreditHold`)가 `Released` (`unconsumed=0`, `provisional=0`, `finalized=<실사용 차감액>`)로 확정되고 잔여 GPU 예약이 0으로 반환됩니다.

### 2.3 실행 종료 후 클러스터 기준선 복원 체크리스트
실행·정산 완료 후 다음 항목을 확인합니다:
- `gp-runtime-controller` 일시 중지(대기) 상태
- `gp-dra-*-writer` Helm 릴리스 철회 및 `gp-dra-*` `ValidatingAdmissionPolicyBinding` 0건
- `gpu-platform-pilot-system-v0201`의 `bounded` `ResourceQuota` 기준선(`pods=6`, `limits.cpu=5`) 복원
- 임시 관측기(`gp-meter-*`, `gp-observe-*`) 제거 및 `boundary-observer-*` / `nri-s1-*` ServiceAccount 0건
- `gp-dra-meter-{amd64,arm64}` 드라이버를 대기 슬롯으로 복귀, 게이트웨이 및 정책 창 기준선 복원
- 퇴역한 캐시/아카이브 PVC는 공식 회수 스크립트(`scripts/cleanup_retired_serving_pvcs.py`, 기본 dry-run / `--apply` 삭제, `Settled`/`Stopped`/`Retired` 및 미마운트·활성 LWS 0건 확인 후 삭제)로 정리하며 활성 `LeaderWorkerSet` 0건을 확인합니다.

### 2.4 장애 복구 및 사고 처리
- **제어면 워커 재시작**: `gpu-platform-worker` Pod를 정확한 UID/RV로 삭제·재시작해도 멱등 상태 머신과 append-only 원장 제약으로 중복 차감이 발생하지 않습니다.
- **미실행/중단 사고**: 중앙 독립 재입장 심사(`serving-readmission-review`)와 `cancel-unallocated` / `returned` 경로를 통해 GPU 풀 예약만 안전하게 복구하고, 기존 미정산 사고의 `Unknown` 신용 보류는 공식 사고 처분 전까지 임의 SQL로 수정·해제하지 않습니다.

### 2.5 PostgreSQL 백업 및 격리 복원 검증 절차
1. **온라인 일관성 백업 (RPO: 스냅샷 시점 0 델타)**
   ```bash
   kubectl -n gpu-platform-pilot-release-v0829-r2 exec postgres-0 -c postgres -- \
     sh -c 'pg_dump -U "${POSTGRES_USER:-postgres}" -d gpu_platform_pilot -Fc' > pilot-backup.dump
   sha256sum pilot-backup.dump
   ```
2. **격리된 일회용 인스턴스 복원 (운영 DB 및 보존 백업 DB 미접촉)**
   - `/tmp` 하위 `0700` 전용 디렉터리에 일회용 PostgreSQL 인스턴스를 기동하고 `pg_restore --no-owner --no-privileges`로 복원합니다.
   - `default_transaction_read_only=on`으로 읽기 전용 검증을 수행하여 스키마 마이그레이션 수, 정산 완료 그룹, 원장(`control.ledger`), 차감(`control.credit_postings`), 보류(`control.credit_holds`), 활성 예약(`control.reservations`), 폐기된 `AccessLease` 상태, 감사 로그(`control.audit`) 행 수가 라이브 DB와 100% 일치함을 확인합니다.
   - 2026-12-07 실측 결과: 백업 `1.553s` (`6,426,477` bytes), 복원 RTO `4.070s`, 전 항목 100% 일치.

---

## 3. 연구자 공식 CLI 사용 흐름 (Researcher Workflows)

연구자는 개별 노드에 SSH로 접속하지 않고 공식 `gpu-platform` CLI와 OIDC 인증만으로 전체 작업을 수행합니다.

1. **신원 및 예산/쿼터 조회**
   ```bash
   gpu-platform whoami
   gpu-platform credit balance --project-id <project-id>
   gpu-platform credit entries --project-id <project-id>
   gpu-platform quota show --project-id <project-id> --pool-id <pool-id>
   gpu-platform usage --project-id <project-id>
   ```
2. **다중 노드 학습 작업 제출·시작·진행률/ETA·중지 (Volcano)**
   ```bash
   gpu-platform user-workload submit ...
   gpu-platform user-workload start --submission-id <id>
   gpu-platform user-workload status --submission-id <id>
   gpu-platform user-workload progress --submission-id <id>   # SDK 보고 기반 step/ETA 조회
   gpu-platform user-workload cancel --submission-id <id>
   ```
3. **추론 배포 조회·호출·계측 확인**
   ```bash
   gpu-platform serving get --deployment-id <deployment-id>
   gpu-platform serving group --group-id <group-id>
   gpu-platform serving metering --group-id <group-id>
   ```
4. **범위 한정 클러스터 로그·상태 조회 (`AccessLease`)**
   ```bash
   gpu-platform cluster access request --project-id <project-id> --profile workload-observer --ttl-seconds 300 --reason "..."
   # 운영자 승인 후
   gpu-platform cluster access read --lease-id <lease-id> ...
   gpu-platform cluster access logs --lease-id <lease-id> ...
   # 완료 또는 회수 시
   gpu-platform cluster access revoke --lease-id <lease-id> --reason "..."
   ```

---

## 4. 알려진 제한 사항 및 후속 과제 (Known Limitations)

1. **보류 중인 과거 사고 신용 보류 (의도적 유지)**
   - 원래 4건의 사고 보류(`db5774bb`, `312c9ed2`, `2809c9ab`, `1f2b89c1` = **4,080 µC**, `Unknown`, `finalized=0`)와 미호출/사전연결 재입장 사고 5건(`5,100 µC`, 합계 `9,180 µC`)은 공식 사고 처분 결정 전까지 정책에 따라 의도적으로 유지됩니다. GPU 물리 예약은 재입장 심사를 통해 해제되어 신규 배치에 영향이 없습니다.
2. **로컬 환경 및 호스트 커널 연구 테스트 제약**
   - 워크스테이션의 `.venv`(conda Python 3.12)는 `os.pidfd_open`/`os.memfd_create`를 미포함하므로 호스트 커널 회귀 실행 시 Ubuntu 시스템 Python 3.12가 필요하며, 저장소 전체 1,241개 파일 중 호스트 연구용 저수준 커널/RM/Go-fixture 테스트 약 990개 파일은 별도 오프라인 `GOMODCACHE` 및 호스트 커널 환경에서 실행해야 합니다.
3. **Longhorn 캐시 디스크 용량 관리 (`ws1-hdd-dev`)**
   - `workstation1`의 로컬 Longhorn 저장소 여유 공간이 제한적이므로, 정산 완료 후 `scripts/cleanup_retired_serving_pvcs.py`를 통해 퇴역 배포의 `gp-node-archives-*` 및 `gp-node-prep-*` PVC를 주기적으로 회수해야 합니다.
4. **멀티노드 Serving Gateway / OIDC 운영 확장**
   - `AccessLease` 단기 세션 프로비저닝(`validate_cluster_sessions_live.py`, TTL ≤ 60초, 폐기 시 403/401 무효화)과 `v1.0.0-rc1` 런타임 롤아웃(`EntryView IncidentDisposition` 네이티브 지원 포함)은 실클러스터에서 검증 완료되었으며, 프로덕션 팀 확장 시 외부 IdP(OIDC) 연동 및 다중 레플리카 HA 구성을 추가합니다.
