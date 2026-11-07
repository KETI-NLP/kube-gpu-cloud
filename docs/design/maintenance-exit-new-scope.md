# 임시 GPU 차단 철회와 새 실행 구역 수용

2026-11-07 · 기반 `015a9e36` · 중앙 `3e2de0ec` / schema068 유지.
[현재 상태](status.md) · [검증](../evidence/maintenance-exit-new-scope-2026-11-07.json).
후속 [만료된 구역의 gateway 인계](gateway-closed-scope-successor.md)에서 인계 구현·새 목적지3개 설치를 완료했다.
아래 수치와 작업 순서는 이 앞선 수용의 기록이다. 실제 CPU gateway 전환은 후속의 남은 작업을 따른다.

원래 임시 GPU/scoped admission 차단2개를 공식 원장·현재 권한·UID/RV로 철회했고,
원래 삭제 영수증 기반 종료 확인과 서버 dry-run4개를 수용했다. 만료된 사용자 실행 구역은
과거 계획/UID/이력을 보존한 채 공식 새 scope로 이어갔다. 제품 코드·schema·이미지 공급은 변경하지 않았다.
이는 실제 사용자 GPU 계산·종료/fence·비영 중앙 정산의 수용이 아니다.

## 원래 차단의 공식 종료

사용자는 정확한 두 객체와 전역 GPU/scoped Pod admission 영향을 설명받은 뒤 진행을 확인했다.
원래 생성 원장의 세 metadata 파일 SHA를 대조해 새 내구 작업 디렉터리로 복사했고,
공식 `pilot_maintenance_admission verify/remove/verify-removed/probe-open`을 사용했다.
원본 metadata는 바꾸지 않았다. 철회 대상은 다음 두 객체뿐이다.

- Policy `gpu-platform-maintenance-eb8d43f5daff453eaaf421aef5585e7f`, UID `1f2b104d-9fa8-4f59-831c-6b3e8e1bb79a`.
- Binding `gpu-platform-maintenance-eb8d43f5daff453eaaf421aef5585e7f-bind`, UID `2e27c009-e8ac-45df-b83e-72b46f54875e`.

Binding→Policy 순서의 현재 UID/RV 조건부 DELETE와 각 absent 영수증을 확인했다.
CPU·GPU·scoped·init-GPU Pod의 서버 dry-run4개는 모두 허용됐다. 실제 probe Pod는 생성하지 않았다.
기존 RBAC·quota·Credit·원래 attempt의 영구 retirement는 이 철회로 변경되지 않았다.
철회 전후 선택35테이블은 동일하다. 차단 종료나 API 부재를 GPU 반환/정산 권한으로 쓰지 않는다.

## 만료된 실행 구역의 현재 상태

최초 읽기 점검은 기존 사용자 namespace에서 NotFound로 멈췄다. 인증·현재 세 노드 Ready·
제품 namespace·기존 설치는 정상이었다. DB 이력에서11월6일23:08 UTC의 승인 TTL 만료와
자동 정리 명령 `425ea07f-416a-4b62-acf8-ae1cd4275789/Done`을 확인했다.
기존 scope `3a782eca-9c7a-46f7-9ed7-f19b078d6199`는 **Absent97**이다.

직전 기록과의 변경은 scope4테이블뿐이고 나머지31테이블은 동일했다. 정리 이벤트147개는
기존 이벤트 뒤에 추가됐으며 원래11객체의 desired body·SHA·관측 UID·생성 횟수를 보존했다.
namespace 부재나 TTL 만료로 Unknown·예약·Credit을 반환하지 않았다.

Absent 구역을 Ready로 덮어쓰거나 옛 TTL/서명/원래 실행을 연장하지 않았다.
공식 `scope-plan`으로 같은 프로젝트·두 노드·GPU2/CPU2000m/2Gi·Pod4·group1·default-deny와
같은 제한 실행 정책의 새23시간 scope를 생성했다. 새 신원은
`348e6215-b094-4c3d-860c-e1594dd46e07`이며 namespace는 `gpu-platform-p-13be347a-348e6215b094`다.

## 공식 설치와 제한 worker 복귀

첫 `scope-apply`는 기존 정리 전용 worker의 Namespace CREATE 권한이 없어 Failed3으로 끝났다.
이를 더 높은 자격 요구나 광역 CREATE 권한 추가로 해결하지 않았다. 기존 one-shot owner 설치 경로를 사용했다.
이 Failed 명령과 거절 이력도 보존했다.

1. 기존 CPU scope-worker 두 컨테이너를 현재 이미지·Pod/node UID·boot·CRI 신원으로 고정하고,
   기존 승인 helper의 공개 읽기 전용 pidfd 관찰을 시작했다.
2. 같은 Deployment의 UID/RV/spec CAS로 replicas1→0을 수행했다. 실제 pidfd2개 종료와
   원래 `gp_serving_scope_worker` 역할의 verify-full/READ ONLY DB 연결0·진행 명령0을 확인했다.
3. 공식 `scope-reconcile`의 CAS3→4로 정확한 새 명령 하나를 접수하고,
   `run_release_pilot_scope_operator prepare/execute`로 불변 계획과 현재 승인자를 재검사했다.
   owner GET14/POST11/DELETE0으로 **Ready5**를 수용했다.
4. 같은 공식 renderer와 `scope_worker_reconcile_access`로 새 scope에 한정된 GET/DELETE
   권한4개만 설치했다. worker에는 CREATE·bind/escalate·GPU 실행 권한을 주지 않았다.
   별도 정확 재생에서 POST/DELETE0과 같은4 UID를 확인했다.
5. 원래 Deployment spec을 현재 UID/RV CAS로 복귀했다. 같은 이미지의 새 Pod
   `97240c8b-132a-4852-989f-602e55b3d307`는 두 컨테이너 Ready/restart0이다.
   마지막으로 새 scope11개의 실제 UID/body projection과 권한4 UID를 독립 조회로 대조했다.

새 구역의 LWS/Pod는0이고 예약·사용량·Credit posting도 추가되지 않았다.
이후 설치에서는 정리 전용 worker와 최초 생성 owner의 역할을 구분해 worker 중지/현재 명령 접수와
owner 설치를 순서대로 수행한다. CREATE 거절을 반복하는 절차로 만들지 않는다.

## 검증과 보존

관련5전체파일은 **164수집/164실행/164통과·신규0**, 실패/오류/skip/중복0·경고2다.
로컬 회귀는 새 `/tmp` PostgreSQL과 TEST Kubernetes/host를 사용했다. 전체 저장소 수집/전수는0이다.
제품2,490 SHA와 실행 전후 Python/SQL/config 부분집합2,369 SHA가 동일하다. 새 fixture는 종료됐다.

최종35테이블 중29개는 동일하다. 변경은 새 scope의4테이블과 추가 audit/idempotency뿐이며
과거 scope·객체·명령·이벤트 행은 그대로다. 기존 사고 결정·Unknown·retirement·grant·예약·
Credit·quota·원장을 바꾸지 않았다. 두 실제 helper의 읽기 전용 SHA 검사로 원래 source119파일도 대조했다.
SQL001..068·uv.lock·원본11·동결45·내구92·원래 guard metadata와 보존35DB 비기동을 확인했다.
driver·BPF·reset/reboot·host 쓰기·실제 GPU 호출·DB migration은0이다.

첫 읽기 점검과 사적 어댑터의 변경 테이블 수 단언/모듈 이름 충돌은 각각 효과 전에 중단했고,
원래 출력을 보존한 채 원인을 대조했다. 이미 발행된 DELETE/CAS/CREATE를 자동 재전송하지 않았다.
이 사적 진단과 실제 제한 worker의 CREATE 거절을 회귀 시험 실패0에 숨기거나 전체 성공으로 바꾸지 않는다.
비공개 감사151참조의 SHA는 공개 검증 기록에 연결했다.

## 다음 필수 개발과 시험

기존 gateway는 이전 scope에 연결된 상태다. 후속에서 정상 계보·CPU 중지/복귀 코드를 구현하고
새 목적지3개 설치·동일 TLS를 수용했다. 다음은 실제 CPU 중지/종료 확인·제한 catalog 접근·복귀/seal과
현재 사용자 정책·새 Draft/placement를 한 원래 관측/실행 수명에 연결하는 것이다.
옛 기동 전 사고의 attempt를 재사용하지 않는다. 새 정책/placement 조회를 실제 GPU 수용으로 표시하지 않는다.

이어서 같은 새 실행의 GPU 계산→내구 원문/head/ACK→실제 종료·재실행 차단→기존 중앙 비영 정산·반환,
지원 다중노드/진척·ETA/기한/실패·재시작 P1을 검증한다. 같은 설치 P2 offline/TLS/분리 역할·공식 여정과
P3 비영 원장·외부 source/key/epoch 복원·운영 runbook·고정RC/전체 회귀는 그대로 남아 있다.
완료한 사고 종결·차단 철회·source 회전이나 driver/reset/reboot를 다음 작업으로 반복하지 않는다.
