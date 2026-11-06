# 원문 유실 사고의 최종 결정과 중앙 처리

현재 기동 전 중단 분기: [source 검증과 완전한 원래 자료](incident-pre-native-probe.md) ·
[검증](../evidence/incident-pre-native-resolution-2026-11-06.json).
기존 최종 소비자와 같은 공식 API/CLI에 제한된 pre-native 비취득 판정을 연결했다.
원래 S1/ready/종료 bytes·현재 원래 루트/파일 차단·자기 context 결과를 모두 검증하며,
기존 3기록·Pod 부재·서명만으로 결정하지 않는다. 이미 실행/사용량/호출 근거가 있으면 이 분기를 거절한다.
기존 Credit/quota·감사 원자 transaction은 재사용하며 kernel-transition을 위조하지 않는다.
이번은 로컬/TEST 수용이고 새 실제 source 판정·사고 결정은 아직0이다. 아래 실제 종결은 이전 다른 사고의 이력이다.

2026-11-04 · 기반 `56ba0651` · schema068 추가. [현재 상태](status.md).
이는 운영 측이 미측정 사고를 부담하는 별도 복구 계약이다. 정상 측정 정산이나 과거 GPU 물리 반환 증명이 아니다.
후속 [실제 중앙 공급·격리 복원·현재성 조회](incident-disposition-supply.md)에서 schema068을 공급했다.
11월6일 지정 개발 계정의 명시 승인·공식 연결 후 원래 사고의 예약/Credit 반환까지 실제 적용했다.
이는 독립된 사람이 수행한 심사를 뜻하지 않는다. 아래 구현 시험과 실제 적용을 구분한다.

## 실제 원래 사고 처리

2026-11-06 · [실제 검증](../evidence/development-incident-disposition-2026-11-06.json).
원래 개발 클러스터·설치·프로젝트를 유지한 채, 지정 개발 계정의 공식 결속과 명시적 관리자 CAS 뒤
현재 source/driver cut·원래 node boot/UID를 재검사했다. 공식 `incident-resolve`로 사고 한 건을
`ResolvedOperatorBorneUnmeasured`로 처리하고 같은 요청/key를 별도 CLI 프로세스로 재생했다.
공식 조회에서 같은 불변 영수증, 원래 실행 retirement 유지와 해당 node 사고 quarantine 해소를 확인했다.

gp_api의 verify-full TLS·REPEATABLE READ/READ ONLY로 처리 전·후·재생 후 24테이블을 비교했다.
원래 GPU2 예약과 hold180만 Released, 연결 quota6개는 GPU2/CPU2000/메모리2147483648씩 반환됐다.
사고 event·기존 Credit의 `IncidentDisposition` 비청구 표식·감사가 각1건 추가됐다.
표식은 `incident_position`으로 원래 사고 event에 연결하며 inference 호출의 `group_id`는 NULL이다.
기존 18테이블과 다른 실행·과거 행은 그대로이고 재생 후 전체 스냅샷도 같았다.
Unknown 사용량·운영 손실/상한 NULL·과거 attempt/workload·원래 retirement를 유지했다.
정상 settlement/사용량·ledger 구간을 만들거나 측정0으로 바꾸지 않았다.

공식 CLI16개 중14성공·예상401/403 각1개, DB-owner 결속1개를 확인했다. 신규 pytest/전체 수집·실행0이다.
제품2,455 SHA는 직전 통과 소스와 같으며 이전 통과 수를 더하지 않았다. 비공개 감사55참조를 보존했다.
운영 wrapper의 CLI 오류 envelope·Decimal 직렬화·posting 연결 필드 단언 보정은 제품 실패나 성공 시험 수로 계산하지 않는다.
기존 guard2 UID·중앙3 Ready/사용자 worker0·Secret/Deployment·node boot는 유지했다. host/driver/GPU/reset/reboot/source 변경0이다.

이제 같은 GPU의 새 실행에서 reserve 전 이미지/static/접근·용량과 기존 시작 창을 대조하고,
원래 내구 bootstrap journal/live port를 유지한 채 유지보수 인계·기동 전 운영 pin·계산·종료/반환·비영 정산을 잇는다.
완료된 사고 결정이나 source 회전을 반복하지 않는다. 옛 FD/실행을 새 소유자로 채택하지 않으며
실제 normal P1/지원 다중노드·동일P2·P3/RC는 별도로 남아 있다.

## 최종 결정의 근거와 현재성

다음 kernel-transition 조건은 기존 유지보수 분기다. 현재 기동 전 분기는 위 링크의 완전한 원문과
비취득 검증을 사용하고 `kernel_transition_verified=false`로 구분한다. 독립 심사·현재 신원·재무 CAS와
아래 기존 원자 회계 조건은 두 분기에 동일하게 적용한다.

기존 사고 접수·원래 실행 영구 retirement·서명된 Before/Dispatch/After 유지보수·source 전환·
자기 context driver probe의 중앙 보존을 재사용한다. 고정된 운영자 transport에서 cluster/namespace/node UID,
현재 boot와 architecture를 읽고 원래 장치 범위 및 서명 After와 대조한다. 결정 직전에 두 번 대조하고
60초를 넘긴 트랜잭션은 거절한다. 이 GET 응답은 현재 신원 확인이지 종료·할당·fence 증명이 아니다.
원래 커널의 종료 근거와 새 커널의 제한된 재수용 기록을 API404·관측 누락·timeout으로 대체하지 않는다.
보존된 driver 기록에 임의 만료 시각을 붙여 같은 GPU 진단·재부팅을 반복하지 않는다.

최종 심사자는 현재 활성 상태인 **플랫폼 관리자**여야 하며, 제출자·사고 접수자·source 등록자·
관측 source 소유자·backend 승인 등 실행 근거 기여자와 달라야 한다. Rancher·Linux 관리자나
더 높은 kubeconfig를 뜻하지 않는다. 단순 심사만 수행한 독립 관리자는 최종 심사도 할 수 있으며
세 번째 관리자까지 요구하지 않는다. 등록 자체는 역할·OIDC 결속·자격 발급이나 심사 성공이 아니다.
현재 권한은 멱등 재생 전에도 재검사한다. 합성 TEST fixture를 실제 권한으로 사용하지 않는다.
전용 개발 클러스터에서 사용자가 명시 승인한 개발 계정의 실제 등록·결속·관리자 부여는 위 실제 적용 범위이며,
계정 분리를 독립된 사람의 심사로 표시하지 않는다.

## 기존 회계와 원자성

기존 `Credits.price`로 이미 닫힌 실제 ledger 구간만 가격화한다. 미측정 열린 구간의 종료 시각이나
사용량을 만들지 않는다. 기존 `credit_postings`에 `IncidentDisposition` 비청구 표식과 사고 journal
참조를 추가한다. 표식의 amount 0은 측정 사용량 0·운영 손실 0·예산 보조금이 아니다.
미측정량은 Unknown, 운영 손실과 상한은 NULL로 보존한다. 기존 hold의 최초 금액을 손실 상한으로 쓰지 않는다.
이미 확정된 실제 청구는 유지하고 해당 원래 attempt의 나머지 hold와 예약만 명시적으로 반환한다.

원래 group journal·Credit·quota 예약·해당 호출 slot·감사·멱등 응답을 기존 잠금 순서 아래 한 트랜잭션으로
처리한다. schema068의 deferred constraint는 최종 event, 현재 관리자 revision, 대상, 비청구 표식,
Released hold/예약, slot 부재와 동일 결정의 감사를 함께 검사한다. 일부만 커밋하거나 감사를 누락하면 rollback한다.
기존 SQL001..067은 바꾸지 않는다. 별도 회계 테이블이나 SQL 강제 해제 도구는 만들지 않는다.

정상 정산이 먼저 끝나면 사고 접수가 거절된다. 사고 접수가 먼저면 늦은 정상 정산·새 관측 회계 변경은
거절하고 기존 조회·멱등 재생·폐기 경로는 유지한다. 사고 처리 이후 늦은 성공 응답으로 원래 호출 결과를
덮거나 slot을 되살릴 수 없다. 응답 유실 후에는 같은 요청으로 기존 영수증을 받는다.

## 이력과 새 실행의 경계

원래 workload/attempt의 Unknown, 사용량 Gap, 원래 invocation의 Issued/Unknown/Withheld 결과는
그대로 둔다. 정상 `SettlementApproved`·위조 termination 영수증을 생성하지 않는다.
group 조회에는 별도 `incident_resolution`과 `reservation_released=true`를 표시하되
`release_verified=false`를 유지한다. 원래 실행은 계속 영구 retirement 상태다.
원래 사고의 node quarantine만 해결하며 다른 사고·Unknown·tenant 예산 보호는 해제하지 않는다.
같은 프로젝트·같은 원래 node 범위에 새 group을 준비할 수 있다는 로컬 시험은 실제 GPU 실행 수용을 뜻하지 않는다.

호출 slot은 원래 backend와 LWS/cluster/namespace 결속, node 범위 또는 기존 공식 사용자 leader witness가
원래 사고 범위를 덮는 경우에만 함께 처리한다. 범위 밖 외부 engine이나 backend 없는 slot은 이 사고 근거로
반환하지 않으며 기존 별도 termination 절차를 따른다.

## 공식 도구와 배포

계획 조회: `gpuctl serving incident-resolution DEPLOYMENT_ID`.
최종 결정: `gpuctl serving incident-resolve DEPLOYMENT_ID decision.json --revision REV --key UNIQUE_KEY`.
대문자 값은 설명용 자리표시자다. 결정 파일은 조회한 `incident_id`, `plan_sha256`, `resolution_sha256`,
고정 policy `operator-borne-unmeasured-usage/v1`, `reason`만 가진다. authority/fence boolean은 받지 않는다.
HTTP는 기존 `/api/v1/user-serving-deployments/{id}/incident/resolution` GET과
`/api/v1/user-serving-deployments/{id}/incident:resolve` POST다. 기존 If-Match·Idempotency-Key 및
비공개 응답 `no-store` 계약을 유지한다.

설치/check/backup/restore의 현재 schema는 068이다. 격리 복원 upgrade는 053/062/066/067에서 068을
검사하고 기존 데이터 비교 시 새 nullable `incident_position`만 구분한다. 복원 quarantine은 유지한다.
시험용 과거 schema helper는 새 `/tmp/gputest-*` DB로 제한하며 운영 downgrade 도구가 아니다.

## 검증과 다음 작업

[검증 기록](../evidence/incident-disposition-2026-11-04.json)에 최종 관련 회귀와 전체 수집을 구분한다.
새 /tmp PostgreSQL에서 공식 API/client/CLI, 실제 DB 제약과 가격화·정산 경쟁·감사 실패·응답 유실·
재시작·권한 철회·boot/source/재무 cut 변경을 시험한다. host/CUDA/cluster 및 서명자는 TEST다.
다른 제품 소스의 이전 실행과 미수용 예비 결과는 최종 통과에 합산하지 않는다.
같은 소스의 유효한 고유 사례는 SHA를 대조해 보존하고 재실행 결과와 중복 계산하지 않는다.

관련36전체파일의 최종 고유1,267사례가 모두 통과했다. 신규 사고40와 기존 migration 매트릭스068
사례1을 포함하며 전체35,570은 수집만 했다. 이전35,529 중35,517 ID는 같고 버전 매개변수12 변경은
명시 대조했다. 초기 설치 거절 시험의 구버전 매개변수3파일을 보정해 해당 설치 묶음 전체를 재실행했다.
제품과 나머지 통과 시험 소스는 같았다. CLI 자식 프로세스의 repo/tests 경로, TLS client 도구와
private umask 누락으로 실패·skip한 사례는 환경을 보완해 다시 실행했다. 최종 실패/오류/skip/중복은0이다.
2,452 SHA, Ruff/format41파일·mypy18소스, 비공개 감사66참조를 대조했다. 기존 측정 청구 보존과
사고 종결 뒤 source 폐기도 검증했지만 실제 pilot 계정·회계·GPU는 변경하지 않았다.

중앙 schema068 공급·격리 복원과 지정 개발 계정의 원래 사고 결정은 위 후속에서 완료했다.
다음은 같은 GPU의 새 정상 실행이다. 완료된 node 설치·source 회전·Before/reboot/reset/driver 진단을 반복하지 않는다.
이후 같은 GPU의 새 정상 실행으로 비영 측정 정산·다중 노드 P1, 같은 설치의 P2 사용자 여정,
장애·복원·고정 후보 전체 회귀 P3/RC를 수용해야 첫 배포 완료다.
