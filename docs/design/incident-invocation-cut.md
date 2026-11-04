# 사고 계획의 미확정 호출 slot 고정

2026-11-04 · 기반 `2298fa3f` · v0.829 후속 / schema067 유지.
[사고 접수](lost-evidence-incident-intake.md) · [유지보수](incident-maintenance-history.md) ·
[자체 driver 검증](incident-driver-probe.md).

사고 계획의 원래 예약·Credit·명령 snapshot에 미확정 추론 호출의 slot을 포함했다.
늦은 결과 확정이나 독립 종료로 실행 대상이 바뀌면 plan SHA와 현재성이 바뀐다.
실행 신원을 바꾸지 않는 응답 철회·backend의 사후 철회만으로 유지보수를 다시 요구하지 않는다.
이 조회는 slot을 해제하지 않고 과거 Unknown을 정상 결과로 바꾸지 않는다.

## 고정하는 호출 신원

`target.invocation_exposure`는 `incident-invocation-exposure/v1`이며, 현재 점유 slot이 없으면
`slot=null`이다. 점유 중에는 호출 ID·caller ID·저장된 state·생성/기한/확정 시각·요청 SHA·
engine witness SHA와 원래 backend ID/generation/descriptor SHA·승인자 revision을 고정한다.
현재 latest backend가 아니라 그 호출의 불변 backend binding을 사용한다.
원래 backend binding이 없는 legacy intent도 slot을 유지한 채 `backend=null`로 표시한다.

요청 payload·request key·성공 출력·engine 원문·주소·token이나 그 hash는 이 호출 snapshot에 싣지 않는다.
점유 intent 조회의 SELECT도 성공 출력/원문 payload를 선택하지 않는다. 이미 끝난 성공 호출의
출력을 계획에 포함하거나 출력 삭제 이력을 GPU 반환 근거로 만들지 않는다.
`slot=null`은 현재 중앙 호출 slot이 없다는 뜻이지 engine·GPU 종료 인증이 아니다.

기한이 지났더라도 저장된 Issued를 Unknown/종료로 합성하지 않는다. 호출 철회는 응답 전달을
막는 동작이며 engine 종료나 slot 반환을 뜻하지 않는다. 이미 Unknown인 호출의 응답 철회 시각과
backend의 사후 철회 시각은 이 실행 cut에서 제외한다. 이로 인해 원래 실행 신원이나 현재 권한
검사를 생략하는 것은 아니다. 실제 반환은 기존 독립 종료 계약이나 후속 명시적 사고 종결이
별도 근거·현재 권한·심사를 대조해야 한다.

## 잠금과 현재성

사고 서비스의 기존 principal·tenant Credit·deployment/group·workload·예약 잠금 안에서
점유 intent를 먼저 잠그고 원래 backend를 그 뒤 SHARE로 잠근다. slot부터 잠그지 않으므로
intent를 잡고 slot을 삭제하는 기존 finish/독립 종료의 순서와 역전시키지 않는다.

첫 slot 읽기 뒤 intent 잠금을 기다리는 동안 독립 종료가 commit될 수 있다. READ COMMITTED에서
intent 잠금 뒤 slot을 다시 읽어 이미 반환된 slot을 현재 대상으로 돌려주지 않는다. 다른 호출 ID·
tenant/group나 Succeeded가 점유 중인 비정상 조합은 거절한다. 빈 slot 뒤 새 issue는 이미 가진
공식 deployment/group 잠금과 Cancel/ApiAbsent 상태가 막는다. 이는 DB 현재 cut이며 분산 fence는 아니다.

접수·같은 사고 재계획·유지보수·driver probe의 현재성 비교가 같은 snapshot을 재사용한다.
기존 receipt의 멱등 replay는 계속 과거 결과일 뿐 새 실행/정리 권한이 아니다. 실제 slot 상태가
바뀐 뒤의 옛 snapshot을 최신 증거로 승격하지 않는다. 응답 정책만 바뀌면 원래 유지보수 입력은
계속 유효하며 불변 원문을 수정하거나 새로운 유지보수 주기를 만들 필요가 없다.
유지보수 시작 전 재계획의 기존 CAS·감사·기여자 규칙을 유지하고, 시작 후 현재성 변경을 임의 SQL로
지우거나 오래된 원문을 수정해 우회하지 않는다.

## 사용자 추론 API의 캐시 금지

예비 HTTP 시험에서 `/api/v1/user-serving-deployments/`가 기존 공통 private header 경로에
누락된 것을 재현했다. 해당 prefix를 기존 미들웨어에 추가해 사고·유지보수·driver·invoke 등을
성공/오류 응답 모두 `Cache-Control: no-store`, `Pragma: no-cache`로 처리한다.
body buffering이나 선행 읽기를 추가하지 않는다. 기존 legacy 경로와 자격·감사 규칙은 그대로다.

## 시험 수준

[검증 기록](../evidence/incident-invocation-cut-2026-11-04.json)에 고정 소스의 정확 ID/JUnit·종료·
보존 검사를 기록한다. 새 `/tmp` PostgreSQL과 공식 API/기존 서명 검증기·실제 행 잠금을 사용한다.
외부 engine·유지보수·독립 종료의 장치 증거는 합성 fixture이며 실제 GPU 반환 수용이 아니다.
실제 cluster 조회/설치·host 서비스·GPU/reboot·제품 회계 변경은 없다.

고정 관련12전체파일 **311수집/실행/통과**·신규20(호출16/헤더4)·실패/오류/skip/중복0이다.
세 pytest 묶음71/120/120의 정확 수집/JUnit ID·각 exit0·전후2,306 SHA 불변을 확인했다.
Ruff/format5·mypy3을 통과했다. 전체 **35,270수집만/전수 실행·통과0**·이전35,250 ID 보존이다.
no-store 누락의 예비9통과/1실패·보정 예비30통과와 계약 수정으로 중단한 첫 관련 실행,
최종 의미 예비16통과는 가산하지 않는다. 원래92 SHA쌍·SQL001..067/lock·원본11/동결45·
보존35DB 비기동/잔여 임시PG0을 감사했다.

## 다음 필수 연결

현재 실제 guard·구세대 발행 명령/host 경로·유지보수 신원·driver probe를 장치 재수용에 결합하고,
이 호출 cut까지 고정한 독립 최종 심사·기존 중앙 운영 부담/hold·quota·호출 slot 원자 사고 종결을
완성한다. 호출 slot만 미리 풀거나 가짜 정상 사용량을 만들지 않는다. 필요한 공급·내구 key·
보존 DB/원문 복구와 영향·기존 승인 대조 후 같은 장치 실제 복구·새 GPU 비영 정상 정산/다중노드 →
동일 P2 → P3/RC를 수용한다. 완료한 조사/공급/전수나 routine 승인을 새 gate로 반복하지 않는다.
