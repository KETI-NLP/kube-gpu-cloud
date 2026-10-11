# 취소된 Unknown의 공식 cleanup UID 복구 — v0.576

기준 `056f2ee` / schema062. [직전 실제 Create·CPU 보정](user-serving-actual-create-cpu-projection-v0575.md)의 실행 `92406351-09d3-45b1-8cc7-f41553574e29`를 재예약하지 않는다. [증거](../evidence/user-serving-cleanup-object-recovery-v0576-2026-10-12.json)는 로컬 합성 Kubernetes와 실제 pilot의 READ ONLY 상태를 구분한다. 실제 제품 image523·host570/source13·4는 아직 변경하지 않았다. 첫 배포판/실제 GPU·반환·비영 정산은 미완료다.

## 계약과 기존 경로 재사용

`POST /api/v1/user-serving-deployments/{id}:recover-object`와 `gpuctl serving recover-object`를 추가했다. 입력은 원래 `command_id`·`lease_epoch`·사유뿐이다. 서버/CA/token/URL/LWS UID·allocation/fence/환불을 caller body로 선택하지 못한다. 현재 관리자 권한, If-Match revision과 Idempotency-Key를 검사한다.

대상은 **취소 의향이 있는 ExecutionUnknown/group Unknown·LWS UID null·동일 Unknown Create/lease**다. Running Unknown을 자동 취소하거나 Submitted/launch로 승격하지 않는다. 만료 route/placement·철회된 owner의 새 submit 조건을 cleanup에 요구하지 않되, 호출 관리자의 현재 권한은 GET 전후와 replay에서도 재검사한다.

고정 catalog의 원래 route/binding/compiled manifest/hash와 cluster/namespace UID·scope 소유권을 검사한다. LWS 두 번의 GET은 같은 UID/generation/spec/labels/annotations/owners여야 하고 원래 manifest와 대응해야 한다. CPU 표기 보정만 직전 공통 비교기로 수용한다. 잘못된 UID·누락·API404·삭제 중 객체·명세/권한/command/catalog 경쟁·응답 유실은 UID를 bind하지 않는다. status만 변한 resourceVersion은 Ready/물리 증거가 아니므로 UID/명세가 같으면 거절 사유로 삼지 않는다. DB transaction을 네트워크 I/O 동안 유지하지 않는다.

두 번째 transaction에서 현재 관리자·deployment/group/workload·원래 명령/lease/route·catalog 객체/transport와 descriptor를 재검사한다. 기존 `bind_uid`·`stop_group`를 사용해 같은 UID의 Delete만 발행하고 `ObjectUidRecovered` 불변 event·감사·멱등 response를 원자 저장한다. **Create는 Unknown 그대로**, 예약/hold도 Unknown 그대로다. 새 회계기·Source/session/epoch·SQL migration/직접 수정·timeout 해제0이다. SQL001..062·중앙 usage/release/원장/Credit를 변경하지 않았다.

기존 worker는 만료 launch 조건에 관계없이 원래 UID 조건부 Delete를 수행할 수 있다. 그 API absence는 ApiAbsent일 뿐 GPU 물리 반환·fence·정산이 아니다. 같은 key/body의 응답 유실·새 service 재시작·동시 요청은 하나의 UID event/Delete로 합쳐지고 replay가 새 GET/POST를 만들지 않는다. 다른 body/key·현재 권한 철회는 거절한다. 감사 실패는 UID/명령/event 전체를 rollback한다.

## 검증 수준과 현재 실제 실행

새 /tmp PostgreSQL의 API/CLI/worker/원자 감사·실패/경쟁/재시작을 시험한다. Kubernetes UID/manifest·삭제·API absence 양성은 합성이고 allocation/fence 권위가 아니다. 최종 관련/전체 수집·실행·통과 수는 최신 status와 증거에서 별도로 기록한다. 초기20의18 통과/TEST2 실패(권한 철회 fixture와 Client transport)·예비26의25 통과/TEST import1 실패와 source drift·오류 파일명을 지정한 관련 exit4/실행0은 모두 보존하고 최종 합산0이다.

현재 보호된 kubeconfig로 같은 cluster/node boot/helper·제품4 spec/Ready·API/DB Pod/Secret·실행 namespace를 GET-only 재검사했다. 실제 API/events/Credit와 gp_api native TLS REPEATABLE READ READ ONLY에서 기존 ExecutionUnknown4/group Unknown/LWS UID null, Create Unknown1/Cancelled1, reservation/hold 각각 Unknown1/Released3·authority/usage/ledger0을 확인했다. 실제 LWS UID와 Pending Pod는 직전부터 남은 실행 객체이며 이번에 새 recovery를 실행했다고 주장하지 않는다. 닫힌 원래 owner를 채택하거나 과거 Gap을 새 source로 덮지 않는다.

안정화한 source의 wheel7을 offline hatchling으로 준비했다. 새 venv에서 제품 module7/CLI27을 설치·검사하되 개발 dependency-site bridge를 쓴 검증은 완전 wheelhouse/pilot 수용이 아니다. 이미지 공급은 고정 commit의 wheel/current payload·검토된 base/layer prefix·network-none build·runtime smoke·TLS 전송/원래 import journal·노드 ref/content·image-only CAS/같은 Secret의 release manifest·Ready를 한 묶음으로 검증한다. DB PVC/자격/OIDC/CA/catalog·host/source/Unknown 회계는 보존한다.

## 다음 실제 수용과 미완료 조건

최종 관련12파일379 수집/실행/통과·신규29·JUnit601.460초·동일 source/collection-JUnit exact·fail/error/skip0·경고2다. 전체581파일16,702는 수집만이며 전수 실행0이다. 새 /tmp PG 종료·직전44증거/private7,662·source1,536/native70/보호 자료·wheel7/payload708을 대조했다.

관련 시험 종료/소스 고정 후 같은 설치의 offline API/worker image를 공급한다. 기존 실제 Unknown의 **공식 API/CLI recover-object→원래 UID Delete/관측→replay/현재 권한 거절**을 수용하고 Unknown reservation/hold 및 이력을 다시 대조한다. private DB bind/개인 driver/새 Draft로 우회하지 않는다.

그 뒤 동일 실행의 독립 allocation/fence/raw/headACK/재전송/current·적격 물리 반환과 기존 비영 정산을 수용해야 한다. 현재 권위가 충족된 이후에만 새 실제 Submitted member→original checked/fresh/whole/GPU 및 다중 노드 학습·추론으로 진행한다. 이 cleanup용 UID는 GPU 수용·재실행 차단이나 반환 권위가 아니다. 이어 같은 설치 P2 공식 API/CLI/worker·자격/복구→P3 지원 범위·운영/RC·최종 전수를 수행한다. 같은 승인 범위 재질의·선택 UI/HA/지원 확대0이다.
