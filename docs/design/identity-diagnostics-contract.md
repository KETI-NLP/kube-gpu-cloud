# v0.5 권한 관리·감사·진단 계약

2026-11-04 후속: [관리자 전용 신원 등록과 별도 심사자 연결](principal-registration.md)을 추가했다.
새 등록은 자격/역할/membership을 자동 발급하지 않는다. 아래 생성 미지원 표기는 v0.5 이력이다.

2026-09-17. T-03/04/06의 로컬 구현이다. 신원 제공자는 기존 개발 token이며 운영 OIDC·클러스터 접근 credential은 발급하지 않는다.

## 범위와 권한

기존 principal의 disabled/policy_admin, 기존 프로젝트 membership의 researcher/manager와 active를 관리한다. tenant policy_admin만 관리 API와 tenant 감사 조회를 사용한다. project manager는 해당 project의 감사 조회, 모든 현재 project member는 workload 이벤트/진단을 조회한다. ordinary API의 프로젝트 membership 검사는 관리자에게도 유지한다. 타 tenant 대상은 404다. principal 생성/token 발급·회전·policy_admin 자기 변경은 지원하지 않는다. 조직/팀 CRUD와 커스텀 역할은 후속이다.

관리 mutation은 reason, If-Match, Idempotency-Key 필수다. tenant FOR UPDATE → actor/target principal → team/project guard → membership → command/audit 순서로 처리한다. tenant 단위 관리 쓰기를 직렬화하고 admission/read는 기존 FOR SHARE를 유지한다. 같은 key 재시도도 현재 인가를 다시 확인한다. 관리 멱등 기록은 project가 없는 principal 변경도 지원하는 별도 admin_commands 테이블이다. 변경·revision·철회 fence·멱등 결과·감사를 한 transaction에 저장한다. 자기 변경과 마지막 활성 관리자의 제거는 거절한다.

## 철회와 복구

신원 비활성 또는 멤버십 비활성 시 append-only revocation fence를 저장한다. workload는 제출 당시 principal/membership revision을 저장한다. fence보다 오래된 해당 workload는 다시 활성화해도 재승인하지 않는다. 이후 새 제출은 새 revision을 갖는다. 관리자 역할만 낮추는 경우 researcher의 기존 submit 권한은 계속 유효하다.

worker는 매 cycle 최대 50개 철회 대상에 Stop을 내구 저장하며, admission과 active 관측도 fence를 확인한다. 이 경로는 API 성공 직후 worker가 죽거나 복구가 먼저 일어나도 철회를 잃지 않는다. API 200은 권한 변경의 commit이며 실행 종료 완료가 아니다. 이미 전달 중인 명령의 순간 실행까지 막는 독립 fencing은 실제 agent gate다. 예약은 전체 반환 확인 전까지 유지한다. Stop의 최초 사유와 완료 후 terminal 상태를 보존한다. 복구는 기존 작업의 부활/자동 재개가 아니다.

## 조회·CLI

- GET/PATCH `/api/v1/principals/{id}`, GET `/api/v1/principals`: tenant admin 전용, credential/hash 미노출. 목록은 limit 1~200, after_id UUID keyset.
- GET `/api/v1/projects/{id}/memberships`, PUT `/api/v1/projects/{id}/memberships/{principal}`: admin 전용. 신규 relation은 If-Match `"0"`, 수정은 현재 revision. 신규 principal은 별도 bootstrap 대상이다. project별 목록은 after_id UUID keyset.
- GET `/api/v1/audit?project_id=...`: admin은 tenant 또는 지정 project, manager는 지정 project만. 시간/ID keyset, 서명 cursor는 actor/tenant/project/filter/endpoint와 15분 만료에 묶인다. 페이지마다 현재 인가 확인. 감사는 삭제·수정하지 않는다.
- GET `/api/v1/workloads/{id}/events`: 해당 workload의 submit/admit/cancel/system-stop/runtime 적용 감사. 전체 runtime telemetry stream은 아니다.
- GET `/api/v1/workloads/{id}/diagnostics`: 저장된 wait/release/권한 철회 상태, 최근 명령 최대 20개와 전체 상태별 수, 예약 상태. raw payload·credential·token hash 미노출. ETA/worker liveness는 unknown으로 명시하고 추정하지 않는다.
- CLI principal list/show/set, membership list/set, audit list, workload events/diagnostics. mutation은 revision/key/reason 명시. 웹 UI 의존성 없음.

## 운영 인증 경계

향후 OIDC adapter는 서명·issuer/audience·expiry·허용 알고리즘·키 회전 검증 후 `(issuer,subject)`라는 외부 신원을 반환하는 verifier port를 구현한다. 외부 group claim을 즉시 policy_admin으로 승격하지 않는다. 중앙 tenant/principal mapping과 비활성·membership 정책은 별도 인가 단계다. 검증 실패/IdP key 미확인은 거절하며 개발 token으로 fallback하지 않는다. 이 단계는 port/연결 계약만 제공하고 JWT verifier를 구현하거나 production profile을 활성화하지 않는다. OIDC ID Token의 검증·issuer/subject 규칙은 [공식 Core 규격](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation)을 따른다. 로그인 token exchange와 API용 access token의 유형·대상 검증은 구분하며 ID Token을 그대로 API bearer로 받지 않는다.

## 검증 기준

관리자/manager/researcher·타 tenant 경계, stale revision·동일 key/다른 payload·철회 후 cache 차단, 감사와 mutation rollback, 실제 API writer 대 admission 잠금 경합, disable→restore 사이 worker 중단에도 old workload Stop·new workload 허용, membership 신규/복구·역할 하향 반영, signed audit cursor 변조/교차 scope 거절, 진단에 secret 미노출, 실제 HTTP/CLI 왕복과 migration 003 재실행. 실제 GPU·운영 OIDC·사용자 kubeconfig 발급은 이 증거에 포함하지 않는다.

감사 목록은 현재 commit된 기록의 keyset 조회이며 lossless stream/고정 시점 export가 아니다. 동시 transaction의 늦은 commit은 과거 정렬 위치에 추가될 수 있으므로 완전한 감사 추출은 쓰기 정지 또는 별도 snapshot export가 필요하다. 영구 보존/외부 export/retention은 후속이다. 진단은 workload lock 아래 command/reservation 한 MVCC snapshot과 현재 권한을 결합하지만 외부 runtime·worker liveness의 실시간 보장은 하지 않는다.
