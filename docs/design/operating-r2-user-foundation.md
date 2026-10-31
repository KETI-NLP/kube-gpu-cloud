# 같은 R2의 사용자 TLS 초안·실제 실행영역과 제한 worker 수용

2026-10-31 · 기준 `f0be778f` / v0.829 후속 / schema066.
[검증](../evidence/operating-r2-user-foundation-2026-10-31.json) ·
[직전 실제 rollout](operating-r2-current-rollout.md).

## 이번 실제 진척

새 설치를 반복하지 않고 **gpu-platform-pilot-release-v0829-r2**의 기존 tenant/project/pool을 사용했다.
공식 installed gpuctl로 현재 운영자/사용자 신원·정책·quota·Credit과 빈 Draft/scope 목록을 읽은 뒤,
정책 CAS1→2·사용자 TLS Draft1·원래 scope 계획을 기록했다.
기존 자원 상한/quota/Credit은 늘리지 않았다. 정책은 고정 nvcr.io 이미지와 amd64/arm64를 허용하고,
옛 2099 만료를 현재부터24시간으로 줄였다. 실제 GPU 실행/예약/hold는 아직 없다.

- project: `13be347a-2db3-466e-b022-12c1f1a77752`.
- Draft: `63059bb3-4799-4db3-a885-647352aa2fb1`, **Draft/revision1/미예약**.
- scope: `c8829f0a-56fe-4346-a130-13df5c426e74`, 최종 **Ready/revision15**.
- 실행 namespace: `gpu-platform-p-13be347a-c8829f0a56fe`, UID `bef57105-0173-4fe6-b595-2c02867a0148`.
- 다음 연결할 gateway namespace: `gpu-platform-serving-gateway-v0829-r2`; **이번 생성0**.

Draft는 현재 `pilot_user_lws_program.py`의 리더 HTTPS/내부 등록 분리 코드를 사용한다.
기존 캐시의 아키텍처별 immutable PyTorch 이미지·서로 다른 두 노드·rank당 GPU1/1000m/1Gi·최대60초다.
scope v2는 GPU2/2000m/2Gi·ephemeral1Gi·Pod4/group1과 GPU0인 기본 요청을 명시했다.
이 설정/프로그램 저장은 실제 CUDA·다중노드 추론 성공이 아니다.

## 실제 생성·상시 제한 worker

원래 scope worker 하나만 Scale의 **UID/RV/전체 spec CAS**, server dry-run 후 replica1→0으로 바꿨다.
공식 owner prepare/execute/verify와 기존 내구 command journal을 사용해 원래 scope11객체를 생성했다.
별도 임의 SQL·새 scope·수동 객체 채택·새 회계기를 사용하지 않았다.
owner의 최종 receipt는 **13turn/GET14/POST11/DELETE0·Done/Ready13/accepted**다.
namespace/quota/LimitRange/default-deny/SA2/제한 Role·Binding/Volcano Queue/identity ClusterRole·Binding이다.
Ready는 소유 객체 구성 수용이며 allocation/fence·GPU 반환 권한이 아니다.

worker는 원래 Deployment UID `45b124f8-30f7-4071-a737-87de09f3e52c`/전체 spec/replica1로 복구했다.
generation2→3→4, 새 worker Pod `be08f7be-aa66-470b-aa4e-3fc9ff91ab0e` Ready/restart0이다.
API/나머지 worker2의 UID/spec/이미지/Ready 및 DB/PVC/OIDC/node/helper/boot는 유지했다.
이후 검증은 합법적인 generation4를 기준으로 하며 옛 generation2를 요구해 재설치하지 않는다.

기존 `worker-access`와 `scope_worker_reconcile_access.py prepare→execute→verify`로 named RBAC4를 설치했다.
해당 scope11객체 GET/DELETE와 kube-system GET만 부여했고 namespace/RBAC CREATE·Secret GET·Pod exec·node PATCH는 부여하지 않았다.
실제 worker Pod 내부의 자기 projected token으로 **SSR1/SSAR10: 4허용·6거절**을 확인했다.
토큰은 Pod 밖으로 출력/전달하지 않았다. RBAC 설치 receipt 자체를 현재 권한이나 실행/정산 권위로 쓰지 않는다.
공식 `scope-reconcile --revision13` 후 **실제 상시 worker가 Ready15**로 완료했다.
독립 GET로 scope11/RBAC4의 UID·소유 projection을 대조했다. 각 create_attempts1·실행 Pod/LWS0이다.

## 최초 실패와 같은 scope 복구

첫 owner prepare는 `ServingScopeCommandAmbiguous`/exit2로 안전 거절됐다.
원래 Apply 직후 cluster identity 단계의 `Problem`으로9회 처리된 내구 이력이 있었고,
CREATE 발행0인 채 command가 Failed/ReconcileExhausted·scope Unknown11이 됐다.
이 실패를 숨기거나 같은 Apply를 재전송하지 않았다.

초기 유지보수 장벽은 Deployment의 replica/ready 상태만 확인했다. 실제 Killing event는06:56:37Z,
ApplyRequested는06:56:58.468Z로 Scale 응답 뒤 **20.745초**, Pod 종료유예30초 안이었다.
따라서 이 장벽만으로 소비 worker가 사라졌다고 판단한 것이 불충분했다.
정확한 소비 프로세스/PID는 당시 기록되지 않았으므로 그것까지 확정한 원인이라고 주장하지 않는다.
후속 읽기로 해당 worker Pod 부재·DB 동일 역할의 자기 진단 연결 외 소비 연결0·active command0을 확인했다.
앞으로 owner로 최초 생성을 넘길 때는 controller replica0뿐 아니라 **원래 worker Pod 종료 및 해당 DB 소비 연결 부재**를 확인한다.
이는 scope command 경쟁 방지이며 GPU 물리 반환 판단과 무관하다. timeout만으로 Unknown을 지우지 않는다.

같은 scope/계획의 **공식 명시적 reconcile CAS11→12**를 등록하고 owner가 실제 GET 후 소유 객체 부재를 확인해
원래11객체를 생성했다. 원래 실패 이력12개는 그대로이며 정상 복구 이력이 이어졌다.
기존 v0829의 **GPU/Credit Unknown180과는 다른 scope 구성 상태**다. 과거 예약/hold는 해제하지 않았다.
별도 공식 GET5로 기존 ExecutionUnknown6/ApiAbsent·예약 active/미반환 검증·Unknown180/정산0·6quota GPU2/2를 확인했다.

실제 진단 래퍼의 잘못된 `ns` 인자와 옛 GET 래퍼의 누락 import도 보존했다.
전자는 원래 DB 읽기 뒤/객체 변경 전, 후자는 자격 발급·cluster IO 전에 끝났다.
원래 process terminal/자기 loopback forward 종료와 자기 임시 DSN/CA inode 확인 후 정리를 검증했다.
원래 private bundle/키/DB/원문은 보존했고 비밀 출력·커밋은 없다.

## 로컬 회귀와 보존

실제 실패를 재현하는 TEST2를 `test_serving_scope_operator.py`에 추가했다.
생성 전 identity 실패9회→Unknown·옛 prepare/Apply 거절·현재 권한/오래된 CAS 거절→동일 scope의 명시적 reconcile·
멱등 재호출·같은 descriptor 재시작·생성 응답 유실/재조회·각11개 한 번 생성·이력 보존·원장/예약0을 확인한다.
fixture의 Kubernetes/권위는 TEST이며 새 `/tmp` PostgreSQL만 사용했다. 제품/운영 도구/SQL 변경0이다.

관련 전체7파일 최종 **146수집/146실행/146통과**, 실패/오류/skip/잔여 TMP PG0·동일4,678 source SHA다.
최초144통과는 새 TEST 전의 별도 이력으로 최종146에 더하지 않는다.
최신 전체 **33,759는 수집만/전수 실행·통과0**이며 이전33,757 ID를 모두 유지하고 TEST2만 추가했다.
실제 installed R2 CLI20exit0/기존 pilot GET5exit0/공식 owner CLI7exit0/SSAR는 pytest 수가 아니다.
새 제품 type 변경0이므로 새 제품 mypy는 실행하지 않았다. Ruff/format1/diff를 확인했다.

SQL001..066/uv.lock·원본11/동결45·보존35DB를 유지했다. 실제 중앙933/3ab·node933/ceaac/FIRST/cache는 재설치하지 않았다.
비공개 `.local/regression-evidence/operating-r2-user-foundation-20261031/`의 원래 command/receipt/시험을 보존한다.
audit255참조 SHA는 `ab930524d7afec1231f01302056bab4e5daca2da4ef12c67ad357cecc84c7812`이며 직전295참조 SHA도 확인했다.

## 다음 필수 P1-O3/R2

**같은 Ready15 scope/Draft1/정책2**를 재사용한다. 정책/범위 TTL과 현재 의존성·권한을 확인하고,
전용 gateway·기존 canonical route RBAC/catalog/placement·제한 executor와 새 실행의 source/pin/자격 목적지를 R2에 연결한다.
그 다음 실제 원래 양 노드 NRI/raw/archive/headACK/current·유실/재전송/재시작·GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/지원 다중노드 → 동일P2 공식 사용자/제한 자격/복구 → P3 배포/장애/복구/RC·최종 고정 전수다.
기존 Unknown·옛 S1/닫힌 FD의 소급 채택·SQL/timeout 해제·완료 준비 반복·선택 연구 gate 추가는 없다.
**첫 배포판 미완료**다.
