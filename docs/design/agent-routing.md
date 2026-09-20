# v0.75 — 프로젝트 안의 명시적 CPU route와 기존 Volcano agent 공존

기반 `85a984e`, 2026-09-20. UW-02b/03b3-routing의 첫 실행 범위다. [기존 CPU 참조 계약](user-cpu-references.md)과 [현재 상태](status.md)를 함께 읽는다. 일반 사용자 torchrun/LWS 실행을 활성화한 것은 아니다.

## 등록·선택·API/CLI

기존 프로젝트당 agent1개 제한을 **암묵적 legacy agent1개 + 명시적 사용자 CPU route 여러 개**로 바꾼다. 기존 Volcano/DDP/CPU 시험 또는 simulator 등록은 routing=null이며 기존 동작을 유지한다. `cluster_uid, namespace`의 전역 유일성은 유지하므로 서로 다른 agent가 같은 물리 namespace를 소유할 수 없다.

`POST /api/v1/agents`에 선택 필드 `routing`을 추가했다. 기존 관리자 권한·Idempotency-Key·등록/비활성 revision·감사 규칙을 유지한다. Python client의 register_agent와 `gpuctl agent register ... --routing route.json`이 같은 계약을 사용한다. 등록 route는 GET agent로 조회한다. 사용자 작업에는 agent ID나 임의 cluster/namespace를 받지 않는다.

| route 필드 | 의미 |
|---|---|
| contract | user-cpu-route-v1; runtime은 kubernetes-user-cpu-experimental만 허용 |
| pool_id / architecture | 명세의 pool과 이미지 아키텍처에 맞는 후보 |
| scope_id / namespace_uid | 운영자가 승인한 실행 범위의 식별자 |
| configuration_sha256 | CPU agent 설정의 canonical JSON 전체 SHA-256 |
| valid_until | timezone을 포함한 유효 기한; 등록 시 미래이며 시작 grant의 start_before 이상이어야 함 |
| storage_grants / secret_grants | 논리 storage ID의 writable 및 secret ID/key 목록; 실제 UID 매핑은 해시에 고정한 agent config에 존재 |

route의 참조 권한은 서버 프로젝트 정책과 별도로 검사한다. route에 writable=true여도 프로젝트 정책이 허용하지 않으면 쓰기를 승인하지 않는다. route는 운영자 선언이며 live readiness/현재 Secret 접근 성공의 증거가 아니다.

시작 시 프로젝트 등록과 선택을 같은 project row lock으로 직렬화한다. disabled=false이고 pool·architecture·기한·필요한 참조 권한이 모두 맞는 후보를 찾는다. 후보0개는 UserExecutionAgentUnavailable409, 2개 이상은 UserExecutionRouteAmbiguous409이며 workload/outbox/hold를 새로 만들지 않는다. 명시적 CPU route가 하나라도 등록된 프로젝트는 후보가 없거나 모두 비활성이라도 기존 implicit CPU agent로 자동 fallback하지 않는다. 명시적 CPU route가 없으면 기존 단일 legacy CPU 등록의 호환 경로를 유지한다.

## 운영자 route 초안 생성

설정 내용을 수작업으로 중복 입력하지 않도록 다음 오프라인 명령을 제공한다.

```bash
python -m gpu_platform_agent.user_cpu_route \
  --config /absolute/operator/user-cpu-config.json \
  --valid-until '2030-01-01T00:00:00Z' \
  --output /absolute/operator/route.json

gpuctl agent register /absolute/agent-directory \
  --project PROJECT_UUID --cluster-uid CLUSTER_UID --namespace DEDICATED_NAMESPACE \
  --routing /absolute/operator/route.json --key UNIQUE_KEY --reason 'approved CPU scope'
```

위 기한은 구문 예시이며 운영자는 실제 승인 기간을 정해야 한다. 도구는 UserCpuConfig/참조 설정을 검증하고 config hash·pool/scope/namespace UID·아키텍처·참조 권한을 그대로 도출한다. 설정에 적힌 credential 파일은 열지 않고 네트워크 요청도 하지 않는다. 출력은 신규0600 파일만 허용하며 기존 파일/심볼릭 링크를 덮어쓰지 않는다. 결과의 registered=false/live_verified=false를 등록 또는 실제 검증 성공으로 해석하지 않는다. API credential은 기존 CLI 연결 설정을 따른다.

## 데이터·원자 admission·복구

migration045는 agents.routing JSONB, legacy project 부분 유일 인덱스, 명시 route 조회 인덱스와 불변 보호를 추가한다. 기존044까지는 수정하지 않는다. 기존 row는 routing=null만 추가되고 등록 영수증/원장/attempt는 다시 쓰지 않는다. 등록된 route의 pool·신원·configuration hash·권한·기한은 변경할 수 없으며 기존 disable/revision/ACK/last_seen 필드만 갱신한다. legacy 등록을 사후에 route로 변환하지 않는다.

선택한 agent ID를 Workloads.create에 명시적으로 전달하고 같은 트랜잭션에서 attempt·user_workload_executions·quota/Credit·Authorize/outbox를 고정한다. 사용자 CPU attempt의 agent_id는 DB에서도 불변이다. grant에는 불변 route 복사본을 포함한다. agent는 설정 hash·scope·namespace UID·architecture·참조/기한을 대조한 후에만 생성 intent를 기록한다. 설정과 route가 다르면 외부 Job 생성 없이 거절하고, 미실행 반환 증거 전에는 hold를 유지한다.

dispatch 직전과 scheduler 권한 재검사에서는 **이미 선택한 agent 한 개만** 검증한다. 후보 전체를 다시 선택하지 않으므로 다른 route가 추가되어도 기존 작업은 이동하지 않는다. 이 재검사는 project 전체 등록 lock 대신 선택된 agent row만 조회·잠근다. 새 admission의 등록/선택 경합과 기존 작업 관측 비용을 구분한다.

route 만료/비활성은 보수적으로 PermissionRevoked 중지를 요청한다. disabled agent는 polling/전달이 차단되므로 Stop 완료를 추정하거나 대체 agent에 보내지 않는다. 필요한 경우 운영자가 같은 신원을 다시 활성화해 journal을 복구해야 한다. 반환 증거가 없으면 기존 Unknown/hold 규칙을 유지한다. 만료는 이미 전달된 Job의 즉시 물리 fencing이 아니며 짧은 grant·agent deadline과 scheduler 중지가 적용된다.

route 갱신 API와 같은 namespace 재등록/소유권 이전은 제공하지 않는다. 변경은 기존 실행 종료·반환 확인 후 새 전용 scope/등록으로 처리한다. 기존 기록을 삭제해 물리 scope 유일성을 우회하지 않는다. 장기 운영용 갱신·폐기·인계 절차는 후속 설계다.

## legacy 호환과 Volcano 범위

legacy 정책 검증과 batch 생성은 routing=null인 기존 agent만 선택한다. 사용자 CPU route를 고정 시험의 runtime으로 오인하지 않는다. 같은 프로젝트에서 Volcano trial workload와 일반 CPU workload의 attempt/명령은 각각의 agent로 전달된다. 과거 비등록 simulator 시도 역시 등록 후 다른 runtime으로 바뀌지 않는다.

이번 route 계약은 container-v1 CPU에 한정한다. 기존 Volcano 멀티노드 학습 시험 runtime 자체는 그대로 존재한다. 사용자 정의 torchrun을 실행하는 다음 단계에서는 독립적인 route capability·Queue/rank/node 신원·참조·SDK/checkpoint 계약을 추가해야 한다. Volcano를 추론 전용으로 취급하지 않는다.

## 실제 환경 관측과 storage 수용 조건

이번에 읽은 테스트 클러스터는 노드3개 Ready, workstation1 워커의 Disk/Memory/PIDPressure=false, PV0개, Longhorn StorageClass2개였다. Longhorn은 workstation1에 RequiredPackages=false/PackagesNotInstalled, NFSClientInstalled·KernelModulesLoaded=false/CheckKernelConfigFailed를 보고했다. spark-6bd6에도 MultipathdIsRunning 및 KernelModulesNotLoaded 상태가 있다. 이는 controller 관측이며 실제 OS 패키지/커널 원인을 독립적으로 진단한 결과는 아니다.

workstation1의 Longhorn 디스크 여유는98,671,001,600바이트로 관측됐지만 과거 SSD 오류 해결 증거는 아니다. 노드 Ready만으로 PVC mount 수용을 진행했다고 표시하지 않는다. 이번 세션은 노드·StorageClass·PV·Longhorn 노드 메타데이터 GET만 수행했다. 설치·PV/PVC/Secret 생성·이미지 다운로드·GPU 실행·기존 데이터 변경은 하지 않았다.

storage 실측은 필요한 host/storage 조건을 확인한 뒤 전용 임시 볼륨·최소 get/resourceNames RBAC·non-root 쓰기 권한·RO 거절·Secret 비노출·출력 보존·UID cleanup을 묶어 진행한다. 파일시스템 복구나 기존 경로 chmod를 시험 준비로 임의 수행하지 않는다.

## 검증·요구사항·다음 구현

[route 통합 시험](../../tests/test_agent_routes.py), [legacy Volcano 공존](../../tests/test_agent_routes_coexistence.py), [044→045 업그레이드](../../tests/test_agent_routes_upgrade.py), [오프라인 도구](../../tests/test_agent_route_draft.py)는 실제 임시 PostgreSQL/API/SQLite journal 및 주입 Kubernetes API로 검증한다. 원격 scheduler·실제 GPU 수용 증거는 아니다. 최종 수량과 초기 실패/수정 이력은 [검증 JSON](../evidence/agent-routing-2026-09-20.json)을 따른다.

FR-02/03/07/14/15/16/20/21/24/29/49/50/87, NFR-01/03, UR-02의 agent 선택·권한·회계/복구 부분 증거다. 원본268개 요구사항의 완료 판정은 유지한다.

다음 구현 티켓은 UW-02b/03b3-training이다. 사용자 torchrun 명세를 기존 Volcano Queue/PodGroup·rank Job/Service·조건부 활성화·전체 rank 취소/기한/정산과 연결한다. 다중 후보/다른 pool·부분 생성·응답 유실·worker 소실·늦은 활성화·rank 일부 종료만으로 환급 금지를 함께 검증한다. 실제 storage 수용과 GPU/LWS·독립 fence·OIDC/HA/ETA 운영 수용은 별도로 남는다.
