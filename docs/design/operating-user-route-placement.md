# 완료된 scope 재확인 뒤의 공식 route·배치 연결

2026-10-30 · 기준 `d421228d` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-user-route-placement-2026-10-30.json) ·
[원래 Ready5 scope](operating-user-scope-acceptance.md) · [현재 상태](status.md).

## 연결을 막던 실제 결함과 보정

같은 실제 Ready5 scope와 원래 owner receipt를 기존 DB 역할로 읽었을 때
`ServingScopeOperatorSuperseded`가 재현됐다. 정상 완료된 후속 Reconcile도 최초 생성 명령의 실행 재생 방지와
같이 취급해, 그 이후의 권한 연결용 조회까지 막았다. 새PG 시험1실패로도 같은 원인을 재현했다.

생성/실행의 supersession 검사는 그대로 유지했다. 내부 접근용 `_worker_access_snapshot`만
명시적으로 완료된 생성 기록을 참조하도록 분리했다. 현재 Ready·원래 Apply/Done·같은 불변 계획/owner/객체·
현재 승인자/TTL 검사를 유지하고, 후속 명령이 비자동 Apply-goal/Reconcile 종류일 때만 허용한다.
후속 Ready/Claimed·Delete·새 Apply·자동 명령은 거절하고, 마지막 재확인은 반드시 Done이어야 한다.
중간 Failed 재확인은 삭제/정산하지 않는다. 뒤의 완전한 현재 재확인이 같은 UID/형태를 검증한 경우에만 이어갈 수 있다.
옛 owner prepare/execute는 후속 명령이 있으면 여전히 거절·새 permission/lease/상태 권위를 발급하지 않는다.
repo의 SELECT와 기존 owner helper만 바꿨으며 schema/회계/원장/Credit/Unknown 처리 경로는 변경하지 않았다.

신규16개는 완료 재확인 뒤 catalog prepare/install/replay·worker-access 읽기,
옛 실행 재생 금지·후속8조합·Failed 이력 보존 후 정상 복구·만료/철회/UID/형태 변경·조회 중 새 명령 경쟁을 확인한다.
외부 양성은 TEST다. 실제 중앙 image는 이번 조회 코드 보정으로 rollout하지 않았다.
실제 관리 도구는 개발 호스트의 보정된 공식 source를 사용했으며 설치된 중앙/host와 검증 수준을 구분한다.

## 같은 설치에서 실제 완료한 연결

같은 v0829 프로젝트·Ready5 scope/Draft1/정책2/source4 revision2를 유지했다.
실제 route SA `4b566cb1-8147-4c09-ba88-7b23265ae5c4`, 두 node/RuntimeClass/DNS/컨트롤러4/LWS webhook2 UID로
기존 canonical v2 renderer와 `serving_catalog_scope_access.py prepare→execute`를 사용했다.
**RBAC10 POST10/DELETE0**·같은 원래 계획의 execute 재확인 **POST0/DELETE0**를 수용했다.
지정 실행 namespace의 LWS get/create/delete와 제한 읽기, 지정 cluster 의존성 GET만 연결했다.
Secret read/Pod exec/node patch/namespace·RBAC write나 광역 CREATE는 부여하지 않았다.

원래 API와 user-serving-worker Pod 각각의 자기 projected token으로
**GET16 UID+baseline LIST1, SSR1, SSAR5허용5거절**을 확인했다.
두 Pod 합계 SSR2/SSAR10허용10거절·별도 관리자 읽기의 RBAC10 UID/원래 계약 대조다.
Pod exec는 resource/subresource를 분리했으며 token을 밖으로 내보내거나 관리자 token을 Pod에 전달하지 않았다.
이 조회/권한 검사는 actual allocation/fence/반환 증거가 아니다.

공식 installed CLI로 원래 Draft1에 profile `5a927f28-1957-48b3-a0cc-3f5eb5dc7ac6` generation1을 게시했다.
profile.revision은 다음 Reserved2를 대상으로 하고 publication CAS는 registry generation0→1이다.
원래 body/key 재전송은 정확히 같은 record를 반환했다. 가짜 attempt/deadline은 만들지 않았다.
운영자 `placement-check --revision 1 --generation 1`이 실제 의존성 조회를 통과했고,
응답의 `reservation_created/execution_enabled/admission_authorized`는 모두 false다.
만료는 기존 정책/scope 이하인 `2026-10-31T10:49:42.432676Z`·실제 입장 시 다시 검사한다.

실제 installed gpuctl **21호출 중20exit0**다. 첫 placement-check를 일반 사용자로 호출한1건은
운영자 전용 계약의 Forbidden/exit3으로 거절됐다. 권한을 늘리거나 재게시하지 않고 원래 운영자 자격으로 확인했다.
원래 Draft/정책/Ready5 scope·quota/Credit은 동일·실행 namespace Pod/LWS0·예약/hold/GPU/NRI/S1/정산/claim0이다.
정상 profile/감사 쓰기 외 직접 SQL·과거 Unknown 해제·새 회계기·source/epoch/키·host/driver 변경은 없다.

## 실패 기록·자격·시험·보존

처음의 Volcano webhook 단일 가정은 실제 여러 객체 때문에 읽기 준비에서 거절됐다.
실제 LWS mutating/validating 두 개를 확인해 선택했으며 cluster 변경 전이었다.
renderer의 기존 `/tmp` 출력 계약도 유지·새 private stage의 공개3파일을 backup에 보존한 뒤 사용했다.
scope 원문/owner receipt나 완료 RBAC를 새로 만들거나 기존 검사를 느슨하게 바꾸지 않았다.
각 원래 단기 loopback DB 전달을 종료했고 같은 `gp_serving_scope_worker`/verify-full TLS만 사용했다.
자기 임시 token2/DSN5를 inode 확인 후 정리·원래 bundle 자격과 실제 RBAC/profile은 보존했다.

같은4559 source SHA의 관련11전체파일 **197수집/197실행/197통과(신규16)**다.
실패/오류/skip0·경고2·pytest/runner exit0·새TMP PG pidfile0이다. 예비16통과/재현1실패/실제CLI는 가산하지 않는다.
전체 **32,545는 수집만**·기존32,529 ID 유지+신규16·전수 실행/통과0이다.
Ruff check/format4파일·mypy2모듈·diff·기존 historical receipt 검증을 통과했다.
개발927 payload는 `a6199cec`로 바뀌었으나 실제 host927/`18c45577`·중앙927/`41b8353f`는 유지했다.
이번 wheel 재빌드/노드 설치/중앙 rollout0·SQL001..066/uv.lock·원본11/동결45 보존·보존35DB 미접촉이다.
감사172참조 SHA는 `38b8906d1f4b72b83083566ede0e499bf364bb5ff4fdcaaec27248a05e03ae61`다.

## 다음 필수 P1-O3/R2

완료한 scope/route 설치와 조회 검증을 반복하지 않는다. 같은 프로젝트/실행영역/source4를 유지한다.
현재 profile은 **gateway=null인 위치 승인**이며 검증 프로그램은 plain HTTP다.
이 상태를 사용자 API 추론 수용으로 표시하지 않는다. 기존 공식 gateway/TLS 경로와 프로그램의 TLS 수신을 먼저 연결한다.
필수 사용자 명세 변경이 필요하면 미예약 초안 원문을 보존한 불변 새 버전으로 추적하며 과거 Unknown을 우회하지 않는다.
원래 두 host bootstrap/FD custody·grant 전 운영 policy/pin·NRI 준비 후 같은 실제 GPU/LWS의
두 S1/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 원자 정산/정산 뒤 claim·지원 다중노드를 수용한다.
이어 동일P2 사용자/제한 자격/복구→P3 배포/장애/복구/RPO-RTO/RC·최종 고정 전수다. 첫 배포판 미완료다.
