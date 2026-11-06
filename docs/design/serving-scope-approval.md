# 기존 실행 범위의 명시적 재승인

2026-11-06 · 기반 `0e05bb82` · schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/normal-p1-readmission-2026-11-06.json).

실제 후속 `f6f4b9d8`/schema068: [같은 설치의 공급과 재승인](../evidence/scope-readmission-supply-2026-11-06.json)을 수용했다.
설치본105통과와 TLS import/CPU smoke 뒤 원래 Secret/Deployment4 UID·scope11 UID를 유지했다.
scope-worker를 중지해 만료 정리를 막고 새 API에서 공식 scope CAS3→4를 발급한 후 새 worker만 복귀시켰다.
33테이블 중29개는 그대로이고 원래 SQL 행의 revision/updated_at 외에는 계획·만료·승인자·객체가 바뀌지 않았다.
기존 journal·감사·멱등 각1개, 같은 키 재생/worker 복귀 뒤 전체 불변과 현재 승인/승인자를 확인했다.
중앙3 Ready/사용자 worker0이며 실제 GPU·비영 정상 정산은 다음 필수 수용이다.

후속 [같은 scope의 owner와 gateway 검증](../evidence/normal-p1-owner-gateway-2026-11-06.json)에서는
기존 `scope-reconcile`을 CAS4→5로 접수하고 공식 owner 도구로 원래 11개 UID/spec을 다시 확인했다.
GET23·POST/DELETE0으로 같은 scope가 Ready6이 됐다. 최초 계획·현재 승인·11개 객체와 회계를 보존하고
원래 scope-worker만 같은 UID/spec으로 복귀했다. 사용자 worker와 gateway는 아직 중지 상태다.

기존 namespace·권한·원문을 보존한 채 만료된 Ready 실행 범위를 현재 관리자가 재승인한다.
최초 계획을 수정하거나 새 namespace/source로 과거 Unknown을 우회하는 기능이 아니다.
실제 개발 설치에서 11월2일에 만료된 사용자 정책과 scope 승인을 확인했다. 정책 갱신 경로는 있었지만
scope는 불변 계획 생성·적용·조사·삭제만 제공해, 같은 설치의 다음 정상 실행에 필요한 재승인이 빠져 있었다.

## API와 승인 경계

`POST /api/v1/projects/{project_id}/serving-scopes/{scope_id}:renew`는 현재 동일 tenant 관리자,
`If-Match`와 `Idempotency-Key`를 요구한다. 입력은 timezone을 가진 `expires_at`과 `reason`뿐이다.
CLI는 `gpuctl serving scope-renew PROJECT_ID SCOPE_ID approval.json --revision REV --key KEY`다.
대문자는 실제 값이 아닌 설명용 자리표시자다.

진행 중인 command가 없는 Ready scope만 재승인한다. 원래 계획을 재렌더해 hash·객체 본문을 대조하고,
모든 원래 객체가 Ready이며 UID가 확정돼 있어야 한다. Unknown·삭제/적용 중인 범위를 승격하거나
객체 누락을 보충하지 않는다. 이 DB 검사는 실제 cluster의 현재 UID/spec 검사를 대체하지 않는다.
새 만료는 현재부터 60초~24시간이며 현재 승인보다 뒤여야 한다. 자동 갱신이나 무기한 승인은 없다.

SQL056의 최초 plan·hash·ownership token·namespace/queue·원래 승인자/만료는 불변으로 남는다.
기존 scope journal에 `ApprovalRenewed`를 추가하고 scope revision만 CAS로 증가시킨다.
event에는 같은 계획 hash, 이전 승인, 새 승인자 revision/만료와 사유를 보존한다.
event·CAS·기존 불변 감사·멱등 응답은 한 트랜잭션으로 처리하며 별도 회계기·수집 DB·새 migration은 없다.

GET/list·owner snapshot과 worker는 최신 재승인을 현재 승인으로 읽는다. 최초 SQL 행을 직접 읽은 값은
현재 승인 조회의 대체물이 아니다. 새 승인자의 활성 관리자 상태/revision은 기존 effect-time 검사로 재확인한다.
조회 응답의 `plan_expires_at`은 최초 계획의 시각 표현을 그대로 보존하며, `expires_at`은 현재 승인 만료다.
기존 gateway/owner 재렌더는 전자를 사용하고 현재성은 후자로 검사한다. 시각의 timezone 표현 차이도
원래 계획 hash를 바꾸는 데 사용하지 않는다. 원래 시각을 변조하면 같은 hash/본문 대조에서 거절한다.
잘못된 scope/계획/승인 revision·naive 시각 등 불일치 event는 현재 승인으로 수용하지 않는다.
같은 키 재생은 원래 응답일 뿐 새 만료 연장이 아니며, 현재 관리자 검사는 재생보다 먼저 수행한다.

## 기존 실행과 만료 정리

재승인은 기존 group binding·grant·실행/정리 deadline·자격·예약·Credit·slot을 수정하지 않는다.
과거 Unknown/Gap·사고 retirement와 정상 사용량 심사도 그대로다. 새 scope 승인으로 과거 실행을 되살리거나
할당/종료/반환·fence 권위를 만들지 않는다. 새 정상 실행은 현재 사용자 정책·placement와 별도 admission이 필요하다.

기존 owner descriptor는 이전 승인 만료에 묶여 있으므로 재승인 뒤 현재 권한으로 재사용하지 않는다.
같은 원래 계획과 객체 UID를 현재 승인으로 다시 검토하고, 필요한 경우 기존 명시적 reconcile/owner 도구로
현재 descriptor를 준비한다. 과거 생성 journal이나 소실 FD를 새 소유권으로 복원하지 않는다.

### 재승인 이후의 기존 gateway 이력

gateway에 저장된 handoff·CREATE journal·TLS를 새 승인으로 덮어쓰지 않는다.
`pilot_gateway_scope_destinations.current_owner_snapshot`은 먼저 기존 strict owner 검사를 수행한다.
계획 변경으로 거절된 경우에만 같은 원래 command의 현재 DB snapshot을 읽는다. 이후 만료·scope revision·event head가
모두 증가했고 불변 plan·ownership token·command·객체가 같아야 명시적 재승인 후보를 수용한다.
그 후보를 다시 strict owner 검사에 넣어 현재 승인자·TTL·원래 11개 UID를 확인한다. 사이에 승인/권한/command가
변하면 자동 재시도하지 않는다. 일반 owner 경로의 과거 descriptor 거절은 그대로다.

비교 함수 `compatible`은 승인자·만료·revision/head의 명시적 증가만 정규화하며 다른 custody 변경을 거절한다.
이 비교나 저장 파일만으로 승인을 증명하지 않는다. 실제 효과마다 DB 현재성·원래 생성 이력·live UID/spec을 재검사한다.
옛 조회에 없던 `plan_expires_at`은 최초 만료로만 보충하고 같은 계획 hash를 검증한다.
원래 engine Secret/Role/Binding 3개의 본문·TLS·UID는 바뀌지 않는다.

실제 원래 DB의 READ ONLY 조회에서 현재 handoff 연결과 35테이블 불변을 확인했다.
이는 CPU gateway 복귀·새 placement 승인·GPU admission이나 종료/fence/정산 수용이 아니다.
다음은 같은 설치의 현재 CPU 이미지/peer와 원래 유지보수 journal을 연결하고, 새 Pod의 현재 binding으로 배치를 승인하는 것이다.

자동 TTL 정리는 최신 재승인의 만료를 사용한다. row lock을 얻은 뒤 승인 이력을 다시 읽어 경쟁 중의
이전 시각으로 새 승인을 삭제하지 않는다. 정리가 먼저 Deleting을 확정하면 재승인은 거절하고,
재승인이 먼저 끝나면 새 만료 전에는 자동 정리를 발행하지 않는다. 어느 쪽도 예약/회계를 해제하지 않는다.

## 공급과 실제 적용 순서

신규 경로는 먼저 API·scope-worker와 필요한 owner 도구에 같은 후보를 공급해야 한다.
이전 worker는 재승인 event를 해석하지 않으므로 새 승인 발급 전 기존 worker 교체 완료를 확인한다.
재승인 후 그 event를 모르는 이전 worker로의 downgrade는 지원하지 않는다.
schema068이 같다는 사실만으로 이 기능의 worker 호환성이 증명되는 것은 아니다.

실제 적용은 현재 정책 갱신·시작 창 예산 설정→동일 후보 공급 확인→현재 scope revision/UID 재검토·명시 재승인→
현재 owner/placement와 유지보수 인계→reserve 전 이미지/static·접근·용량 준비→새 원래 수명의 admission 순서다.
성공한 사전 검사는 실제 GPU 실행이나 비영 정산 수용이 아니다.

이번 실제 설정은 같은 프로젝트의 정책3→4, `user-lws` 가격 binding1→2/시작 창30→300초,
같은 프로그램의 새 미예약 Draft다. 원래 단가·자원·이미지/명령·정리 여유는 그대로다.
새 시작 창은 새 grant의 최악 노출 비용 예약에 포함되며 기존 grant를 연장하지 않는다.
scope 재승인의 실제 공급·실행은 후속 공급 기록으로 확인하며, GPU 정상 수용과는 구분한다.

## 초기 검증과 후속 연결

고정 source의12전체파일 고유295수집/실행/통과·신규40·최종 실패/오류/skip0이다.
현재 역할/tenant/CAS·동일 키 다른 입력·8중복/경쟁·응답 유실 뒤 새 service 재시작·감사 실패 rollback,
잘못된 이력·과거 owner descriptor 거절·원래 plan 시각 위조·자동 만료 정리와의 경쟁을 검증했다.
최초 시각을 current 승인으로 재렌더하던 실제 연결 결손은 별도 실패1로 재현한 뒤 보정했다.
예비 TEST의 ISO 문자열/timezone 비교 실패1과 중간 통과는 최종에 더하지 않는다.

전체35,631은 수집만이며 이전35,591 ID를 유지했다. 고정 작업 트리의7wheel/31의존·972파일을 offline 빌드·설치한
별도78사례도 통과했다. 제품 source bridge는 없지만 owner script는 명시적 저장소 도구다.
같은78 ID를295에 더하지 않으며 커밋 전 TEST 빌드·합성 Kubernetes/host를 RC 또는 실제 GPU 수용으로 표시하지 않는다.

실제 공식 CLI18호출 중16성공·예비 wrapper 인자 오류2개를 보존했다. gp_api verify-full TLS/READ ONLY의
29테이블 전후 대조에서22개는 그대로이고 정책/가격·미예약 초안·감사/멱등 기록만 바뀌었다.
같은 key3개 재생 후 전체 스냅샷이 같았다. node/worker/Secret/Deployment/guard·원래 Unknown/원장/Credit은 보존했다.

추가 실제 READ ONLY에서 기존 `ServingScopes.active_group`가 이미 공식 사고 종결되고 예약/보류가 Released인
원래 ApiAbsent group까지 활성으로 세는 것을 확인했다. 후속 [사고 종결 활동 분류](incident-scope-activity.md)는
이 gateway/정리 분류를 원래 불변 사고 결정과 맞춘다. 공급 전 만료된 scope-worker의 일시 중지 순서도 따른다.
미종결 Unknown을 전역 무시하거나 단순 Pod 부재·ApiAbsent만으로 안전/반환을 추정하지 않는다.
후속에서 후보 공급·명시 재승인은 완료했다. 다음은 현재 owner 연결과 같은 GPU 정상 비영 정산·다중노드P1→동일P2→P3/RC다.
