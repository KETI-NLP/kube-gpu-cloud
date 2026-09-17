# 다음 세션 인계 상태 — v0.8 실제 CPU Job 검증

2026-09-17. 사용자는 별도 작업 디렉토리·Git 초기화·설계 보완과 개발, 지정 test cluster의 다음 단계 진행을 승인했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 원본·재개 순서

제품 저장소 `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit `6c41598`(v0.7), 이번 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이고 이 제품 저장소가 현재 원본이다. handoff11개 원본·요구사항267행을 보존했다.

[README](../../README.md) → [v0.8 실제 시험·실패·후속 티켓](cpu-cluster-validation.md) → [CPU Job 계약](cpu-job-contract.md) → [agent 계약](agent-transport-contract.md) → [개발 증거](development-evidence.md) → [구현 계획](implementation-plan.md). 공통 규칙은 [구현](implementation-contract.md), [quota·회계](quota-accounting-contract.md), [권한·진단](identity-diagnostics-contract.md)에 있다.

## 구현과 이번 변경

- Python3.12 workspace server/agent/client/CLI/training SDK. UI 없이 API/CLI/worker/agent. PostgreSQL UoW·outbox·개발 신원/객체 권한·멱등성·cursor·ETag/operation.
- tenant/principal/team/project/pool/physical GPU·CPU·RAM quota·시간 제한. 정렬 bucket lock·reservation/grant/Authorize·정수 자원시간·월 분할 append-only ledger. 관측 단절/반환 미확인 시 예약 유지.
- principal/membership 관리·내구 revocation fence·감사/진단. project별 고정 agent binding·명령/source/seq/hash·연속 ACK·SQLite single-writer journal/spool·Stop tombstone. v0.6 spool 호환 보존.
- CPU `cpu-smoke`: GPU0/1 node/250m/256Mi/최대60초, physical cap500m/512Mi. CPU runtime과 GPU fake profile 교차 사용 거절. 명시 HTTPS/CA hash/SA token·cluster/namespace/node UID·SelfSubjectReview 확인. image digest 고정, ambient kubeconfig/proxy/redirect/TLS 우회 없음.
- create intent→I/O→관측 내구 경계, 응답 유실 뒤 같은 Job GET 복구, POST 시도 뒤404 재생성 금지. UID/spec/모든 Pod terminal 증거 뒤 반환. 자연 완료·취소·CPU/RAM 회계.
- **v0.8 시각 수정:** 원격 I/O 완료 후 로컬 clock으로 observed_at 기록. 실제 PodScheduled가 호출 전 시각보다 늦어 worker가 회계 검증에서 중단되던 결함을 회귀 시험으로 고정했다.
- **v0.8 증거 보존:** 새 Pod template에 `gpu-platform.dev/terminal-evidence` finalizer. 전체 종료 증거를 journal에 commit한 뒤 cleanup에서 소유 UID·terminal 상태를 확인하고 JSON Patch UID/resourceVersion/finalizer test로 자신의 finalizer만 제거한다. 자기 namespace pods/patch 권한 추가. 부모가 먼저 사라졌어도 저장한 full proof가 있어야 알려진 terminal Pod를 정리한다.

capability는 `cpu_job_adapter=experimental-cpu-smoke-tested`, `kubernetes/gpu_execution/offline_deadline=false`다. 한정된 테스트 이력이며 자동 cluster readiness/운영 지원 선언이 아니다.

## 실제 검증·실패 이력

첨부 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`의 **local** context를 명시했다. cluster/node/CA 식별값은 [보고서](cpu-cluster-validation.md), 정확한 UID·시각·image·회계는 [증거 JSON](../evidence/cpu-cluster-2026-09-17.json)에 있다. workstation1 / amd64 / v1.35.5+rke2r2에서 03:05:00Z~03:13:57Z에 총5 Job을 순차 실행했다. GPU는 실행하지 않았다.

1. 최초 Job은 컨테이너 정상 완료했지만 관측 시각 오류로 worker 중단. 재시작 시 StartWindowExpired Stop이 먼저 적용되어 플랫폼 Cancelled/ReleaseVerified, 실제28초 정산.
2. 시각 수정 후 정상 완료: Succeeded/ReleaseVerified,21초·CPU5,250,000 millicore-ms, 예약0.
3. 기존 취소 방식은 controller의 Pod 삭제로 종료 시각 유실. **Stopping/Unknown/ReleaseUnknown, CPU250m·256Mi 예약 유지**. 종료 시각/실제 총사용량은 미확정이다.
4. finalizer 수정 후 실제 취소: Cancelled/ReleaseVerified,9초 정산·예약0·Job/Pod0.
5. 실제 create 응답 유실 주입 + worker 재시작 + journal reopen: 동일 UID·성공 create1회, Succeeded/ReleaseVerified,22초 정산·예약0·Job/Pod0.

SA의 Rancher·직접 API 인증, SSAR13개 allow/deny, 실제 Secrets403·타 namespace Job dry-run403, restricted Pod 허용/privileged Pod PSA403 확인. 실제 이미지 pull·digest·non-root·token 미마운트 확인. NetworkPolicy 설치만 확인했고 data plane 차단은 미검증이다. token은900초 발급·만료 시각 확인 후 SA 삭제로401 검증했으며 실제 시간 만료·회전 시험은 아니다.

실제 agent는 제품 Journal/cycle/Transport를 harness에서 호출하고 매 cycle journal을 재열었다. 실제 agent OS process kill·API process restart는 별도 수용 증거가 아니다. 기존 로컬 simulator의 subprocess 시험과 혼동하지 않는다.

## 검증과 종료 상태

최종 **90 passed, 경고2개,85.95초**. ruff73개 파일, mypy58개 source, OpenAPI snapshot·문서/원본 검사. 추가4개는 I/O 시각 경합·취소 증거 보존/cleanup 재시작·finalizer 유실 거절·parent 선삭제 cleanup이다. parent 선삭제 분기는 fixture 검증이며 실제 시험은 아니다. 의존성/uv.lock·migration 변경 없음.

두 전용 namespace `gpu-platform-dev-p-cpu`, `gpu-platform-dev-p-cpu-retained`와 bootstrap20개를 소유 annotation·UID/resourceVersion 조건부로 삭제했다. 03:14:25Z까지 Job/Pod/namespace/ClusterRole/Binding 잔여 없음, 두 SA 토큰401과 로컬 SA token 파일 삭제 확인. 최초 실패 Job은 Failed/active0/terminating0·빈 Pod 목록·Ready node를 별도 기록한 뒤 시험 환경 운영자 정리로 객체만 제거했다. **제품 반환 증거로 인정하거나 quota를 해제한 것이 아니다.**

원래 `.local/postgres`는 변경하지 않았다. 별도 `.local/cpu-live/postgres`와 `agent`, `agent-retained` journal 및 조사 자료는 Git 제외 상태로 보존했다. DB/API/worker 상주 프로세스는 종료했다. 단기 cluster SA token 파일은 제거했다. 개발 전용 API/agent credential은 owner-only 조사 디렉토리에 있다.

실패 workload `be7a9e87-a61e-49ae-a622-d96917cd53a2`, attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`의 Unknown 예약250m/256Mi와 open interval은 시험 DB에 남는다. alice 확정 CPU12,250,000, bob7,750,000 millicore-ms(총4 ledger행), GPU0. 미확정 provisional 시간은 조회 시 늘어나므로 실제 실행시간/확정 과금으로 제시하지 않는다. 새 namespace UID/token으로 기존 journal config를 덮어쓰거나 DB를 초기화해 실패 이력을 지우지 않는다.

## 다음 작업

**먼저 T-08d-1 관측 오류 격리와 T-08d-2 미확정 회계 조사 경로를 설계·구현한다.** 잘못된 remote evidence가 worker 전체를 죽이지 않도록 attempt 단위로 격리하고 감사/진단·예약 유지·다른 project 계속 실행을 시험한다. 실제 실패를 fixture로 보존하여 자원 해제 판단과 누락된 사용량 정정을 분리한다. 404/빈 목록만으로 자동 반환하거나 끝 시각을 추측하지 않는다.

그다음 실제 agent/API 장애·clock skew·token 만료/회전·노드 단절·finalizer backlog/중간 실패·미스케줄/이미지 pull 실패 반환 모델, NetworkPolicy 차단·quota 초과·전체 RBAC·독립 deadline gate를 검증한다. T-08c는 부분 완료, T-07/08 전체와 P0는 미완료다. GPU 시험으로 바로 건너뛰지 않는다.

이후 제한 단일 GPU → 실제 멀티노드 학습 → report/ETA/checkpoint → 추론·AccessLease/kubeconfig 순서를 유지한다. 운영 OIDC/remote agent TLS, CSI/PVC HA·restore/dispatch epoch·멀티 replica, 신원/agent 교체·조직 CRUD, 기간 예산·선택 UI는 남아 있다. GPU 자원/시간·통신/이미지 입력은 실행 전에 확인한다. 이미 확정한 test cluster 대상 자체를 다시 묻지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침과 docs/design/status.md → cpu-cluster-validation.md →
cpu-job-contract.md → agent-transport-contract.md와 공통 quota/권한 계약을 읽어라.
사용자는 개발과 지정 test cluster의 다음 단계 진행을 승인했다.
v0.8의 실제 CPU 정상 완료·취소·create 응답 유실 복구 및90 tests를 보존하라.
시각 경합과 Pod 삭제 전 증거 보존 결함을 수정했지만 실제 실패1건의
Unknown250m/256Mi 예약·open interval은 .local/cpu-live의 격리 시험 DB에 남아 있다.
시험 cluster 자원/SA는 모두 정리되어 기존 UID/token 설정을 바로 재사용할 수 없다.
다음은 T-08d-1 잘못된 관측의 attempt 격리와 T-08d-2 미확정 회계 조사/정정 경로다.
노드 종료·시각을 추측하지 말고 자원 해제 판단과 누락 사용량 정정을 분리하라.
90 tests·Unknown 보류·내구 철회·고정 binding·v0.6 spool 호환을 보존하라.
실제 cluster 재시험은 명시한 첨부/local context와 식별값을 재확인하고
필요한 전용 자원만 생성해 소유 UID로 정리하라. GPU/멀티노드 gate는 아직 미완료다.
코드/시험/실제 증거/미확인/다음 티켓과 인계를 함께 갱신하라.
```
